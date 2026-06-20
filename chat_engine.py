"""chat_engine.py — threading orchestrator for the CS2 chat sim.

Three daemon threads share a single ui_queue:
  - capture loop: ticks every TICK_SEC, stores latest screenshot + dHash
  - chatter loop: scene-change + interval gating, calls chatter.generate_chatter_line
  - advisor loop: periodic + on-demand, calls advisor.generate_advisor_line

All queue messages are tuples; callers (overlay.py) switch on the first element:
  ("chat",   source, prefix, color, line)
  ("status", message_str)
  ("clear",)
"""

from __future__ import annotations

import collections
import queue
import threading
import time
from pathlib import Path

import advisor
import capture
import chatter
import config
import usernames
from journal import Journal


class ChatEngine:
    def __init__(self, ui_queue: queue.Queue, journal_path: Path) -> None:
        self.ui_queue = ui_queue
        self.journal = Journal(journal_path)

        # Shared capture state — guarded by _cap_lock
        self._last_capture_b64: str | None = None
        self._last_hash: int = 0
        self._cap_lock = threading.Lock()

        # History deque — appended from chatter and advisor threads; guarded by _hist_lock
        self.history: collections.deque[str] = collections.deque(maxlen=config.HISTORY_LEN)
        self._hist_lock = threading.Lock()

        # Chatter state — written only by _chatter_loop
        self._last_chatter_time: float = 0.0
        self._last_chatter_hash: int = 0

        # Advisor state — written only by _advisor_loop (except _pending_question / _force_advisor)
        self._last_advisor_time: float = 0.0
        self.advisor_periodic_sec: float = float(config.ADVISOR_PERIODIC_SEC)
        self.advisor_paused: bool = False

        # Cross-thread flags for moderator input — guarded by _advisor_flag_lock
        self._pending_question: str | None = None
        self._force_advisor: bool = False
        self._advisor_flag_lock = threading.Lock()

        # Public counters (read by UI, written by their respective threads — GIL-safe for int)
        self.chatter_calls: int = 0
        self.advisor_calls: int = 0

        # One-time cap-hit notices so we don't spam the status bar
        self._chatter_cap_notified: bool = False
        self._advisor_cap_notified: bool = False

        self._running = threading.Event()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        self._running.set()
        threading.Thread(target=self._capture_loop, daemon=True, name="capture").start()
        threading.Thread(target=self._chatter_loop, daemon=True, name="chatter").start()
        threading.Thread(target=self._advisor_loop, daemon=True, name="advisor").start()

    def stop(self) -> None:
        self._running.clear()

    # ------------------------------------------------------------------
    # Moderator input / slash commands
    # ------------------------------------------------------------------

    def submit_moderator_input(self, text: str) -> None:
        text = text.strip()
        if not text.startswith("/"):
            # Plain text → queue a question for the advisor
            with self._advisor_flag_lock:
                self._pending_question = text
            self._push_status("advisor: question queued")
            return

        # Strip the leading slash and split
        parts = text[1:].split(None, 1)
        cmd = parts[0].lower() if parts else ""
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd == "advisor":
            if arg == "":
                with self._advisor_flag_lock:
                    self._force_advisor = True
                self._push_status("advisor: forced next call")
            elif arg == "pause":
                self.advisor_paused = True
                self._push_status("advisor: paused")
            elif arg == "resume":
                self.advisor_paused = False
                self._push_status("advisor: resumed")
            else:
                try:
                    minutes = int(arg)
                    self.advisor_periodic_sec = minutes * 60.0
                    self._push_status(f"advisor: periodic interval set to {minutes} min")
                except ValueError:
                    self._push_status(f"unknown command: {text}")
        elif cmd == "safe":
            if arg == "on":
                config.SAFE_MODE = True
                self._push_status("safe mode: on")
            elif arg == "off":
                config.SAFE_MODE = False
                self._push_status("safe mode: off")
            else:
                self._push_status(f"unknown command: {text}")
        elif cmd == "clear":
            self.ui_queue.put(("clear",))
        else:
            self._push_status(f"unknown command: {text}")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _push_status(self, msg: str) -> None:
        self.ui_queue.put(("status", msg))

    def _append_history(self, line: str) -> None:
        with self._hist_lock:
            self.history.append(line)

    # ------------------------------------------------------------------
    # Worker threads
    # ------------------------------------------------------------------

    def _capture_loop(self) -> None:
        while self._running.is_set():
            try:
                b64, dhash = capture.capture_primary()
                with self._cap_lock:
                    self._last_capture_b64 = b64
                    self._last_hash = dhash
            except Exception as e:
                self._push_status(f"capture error: {e}")
            self._running.wait(timeout=config.TICK_SEC)

    def _chatter_loop(self) -> None:
        while self._running.is_set():
            self._running.wait(timeout=0.5)

            # Daily cap — one-time notice
            if self.chatter_calls >= config.CHATTER_DAILY_CAP:
                if not self._chatter_cap_notified:
                    self._push_status("chatter: daily cap reached")
                    self._chatter_cap_notified = True
                continue

            # Need at least one capture before generating
            with self._cap_lock:
                b64 = self._last_capture_b64
                current_hash = self._last_hash

            if b64 is None:
                continue

            now = time.monotonic()
            elapsed = now - self._last_chatter_time

            if elapsed < config.CHATTER_MIN_INTERVAL_SEC:
                continue

            scene_changed = (
                capture.hamming(current_hash, self._last_chatter_hash) > config.DHASH_THRESHOLD
            )

            if not scene_changed and elapsed < config.CHATTER_MAX_QUIET_SEC:
                continue

            # Snapshot history outside the generator call
            with self._hist_lock:
                history_snap = list(self.history)

            try:
                personality_key, line = chatter.generate_chatter_line(b64, history_snap)
            except Exception as e:
                self._push_status(f"chatter error: {e}")
                continue

            self.chatter_calls += 1
            self._last_chatter_time = time.monotonic()
            self._last_chatter_hash = current_hash

            username = usernames.random_username()
            color = usernames.random_color()

            self._append_history(f"{username}: {line}")
            self.ui_queue.put(("chat", "chatter", username, color, line))

    def _advisor_loop(self) -> None:
        while self._running.is_set():
            self._running.wait(timeout=1.0)

            if self.advisor_paused:
                continue

            # Daily cap — one-time notice
            if self.advisor_calls >= config.ADVISOR_DAILY_CAP:
                if not self._advisor_cap_notified:
                    self._push_status("advisor: daily cap reached")
                    self._advisor_cap_notified = True
                continue

            with self._cap_lock:
                b64 = self._last_capture_b64

            if b64 is None:
                continue

            now = time.monotonic()

            # Capture and clear flags atomically before deciding to call
            with self._advisor_flag_lock:
                question = self._pending_question
                force = self._force_advisor
                self._pending_question = None
                self._force_advisor = False

            periodic_due = (now - self._last_advisor_time) >= self.advisor_periodic_sec

            if not (question is not None or force or periodic_due):
                # Nothing pending and not due yet — put flags back if they somehow raced
                continue

            with self._hist_lock:
                history_snap = list(self.history)

            try:
                line = advisor.generate_advisor_line(
                    b64,
                    self.journal,
                    history_snap,
                    on_demand_question=question,
                )
            except Exception as e:
                self._push_status(f"advisor error: {e}")
                continue

            self.advisor_calls += 1
            self._last_advisor_time = time.monotonic()

            self._append_history(f"[ADVISOR]: {line}")
            self.ui_queue.put(
                ("chat", "advisor", config.ADVISOR_PREFIX, config.ADVISOR_COLOR, line)
            )


# ------------------------------------------------------------------
# Smoke test
# ------------------------------------------------------------------

if __name__ == "__main__":
    import tempfile

    try:
        q: queue.Queue = queue.Queue()
        with tempfile.TemporaryDirectory() as td:
            journal_path = Path(td) / "journal" / "session.md"
            engine = ChatEngine(q, journal_path)
            engine.start()
            print("engine started — running capture loop for 5s …")
            time.sleep(5)
            engine.stop()

        # Drain and print whatever arrived
        msgs = []
        while not q.empty():
            msgs.append(q.get_nowait())

        if msgs:
            for m in msgs:
                print(m)
        else:
            print("(no messages — API key not set, capture loop may still have run)")

    except Exception as exc:
        print(f"error: {exc}")
