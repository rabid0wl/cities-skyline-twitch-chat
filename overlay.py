"""overlay.py — tkinter UI for CS2 Chat Sim.

Two display modes:
  - windowed: dark-theme window with status bar, chat area, and optional mod entry.
  - overlay: transparent click-through overlay with per-line fade/expiry.
"""

from __future__ import annotations

import queue
import sys
import time
import tkinter as tk
from typing import TYPE_CHECKING

import config

if TYPE_CHECKING:
    from chat_engine import ChatEngine


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BG_ROOT       = "#0e0e0e"
BG_CHAT       = "#141414"
FG_DEFAULT    = "#e8e8e8"
FG_STATUS     = "#888888"
FG_SEPARATOR  = "#444444"
TRANSPARENT_KEY = "#fe00fe"   # magenta chroma-key for overlay mode

FONT_MONO     = ("Consolas", 10)
FONT_MONO_BOLD = ("Consolas", 10, "bold")


class ChatOverlay:
    def __init__(
        self,
        engine: "ChatEngine",
        mode: str = "windowed",
        show_mod_input: bool = True,
    ) -> None:
        self._engine = engine
        self._mode = mode
        # Overlay is always click-through — no entry box possible
        self._show_mod_input = show_mod_input and (mode == "windowed")

        self._mark_counter = 0          # for unique text-widget mark names
        self._fade_lines: list[tuple[str, str, float]] = []  # (start_mark, end_mark, expiry)

        self._root = tk.Tk()
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = self._root

        if self._mode == "overlay":
            self._build_overlay(root)
        else:
            self._build_windowed(root)

        # Queue drain — runs every 50ms in both modes
        root.after(50, self._drain_queue)

    def _build_windowed(self, root: tk.Tk) -> None:
        root.title("CS2 Chat Sim")
        root.configure(bg=BG_ROOT)
        root.geometry(f"{config.WINDOW_WIDTH}x{config.WINDOW_HEIGHT}")
        root.wm_attributes("-topmost", True)

        # Status header
        self._status_var = tk.StringVar(value="connecting…")
        status_lbl = tk.Label(
            root,
            textvariable=self._status_var,
            bg=BG_ROOT,
            fg=FG_STATUS,
            font=("Consolas", 9),
            anchor="w",
            padx=6,
            pady=2,
        )
        status_lbl.pack(fill="x", side="top")

        # Chat area (fills remaining space)
        self._text = self._make_chat_widget(root)
        self._text.pack(fill="both", expand=True, side="top")

        # Moderator entry at bottom
        if self._show_mod_input:
            self._build_entry(root)

        # Refresh status counter every 1s
        root.after(1000, self._refresh_status)

    def _build_overlay(self, root: tk.Tk) -> None:
        root.overrideredirect(True)

        # Position at top-right of primary screen
        sw = root.winfo_screenwidth()
        root.geometry(
            f"{config.WINDOW_WIDTH}x{config.WINDOW_HEIGHT}"
            f"+{sw - config.WINDOW_WIDTH}+0"
        )
        root.wm_attributes("-topmost", True)
        root.configure(bg=TRANSPARENT_KEY)
        root.wm_attributes("-transparentcolor", TRANSPARENT_KEY)

        # Transparent outer frame (invisible bg)
        outer = tk.Frame(root, bg=TRANSPARENT_KEY)
        outer.pack(fill="both", expand=True)

        # Compact counter label in top-right corner
        self._status_var = tk.StringVar(value="")
        tk.Label(
            outer,
            textvariable=self._status_var,
            bg=TRANSPARENT_KEY,
            fg=FG_STATUS,
            font=("Consolas", 8),
            anchor="e",
        ).pack(fill="x", side="top")

        self._text = self._make_chat_widget(outer)
        self._text.pack(fill="both", expand=True, side="top")

        # Apply click-through after the window is realized
        root.after(100, self._apply_click_through)

        # Per-line fade cleanup tick (1 Hz)
        root.after(1000, self._cleanup_faded_lines)
        root.after(1000, self._refresh_status)

    def _make_chat_widget(self, parent: tk.Widget) -> tk.Text:
        """Create the scrollable chat Text widget with tag configuration."""
        frame = tk.Frame(parent, bg=BG_ROOT)
        frame.pack(fill="both", expand=True)

        scrollbar = tk.Scrollbar(frame, bg=BG_ROOT, troughcolor=BG_ROOT)
        scrollbar.pack(side="right", fill="y")

        text = tk.Text(
            frame,
            bg=BG_CHAT,
            fg=FG_DEFAULT,
            font=FONT_MONO,
            state="disabled",
            wrap="word",
            bd=0,
            padx=6,
            pady=4,
            yscrollcommand=scrollbar.set,
            insertbackground=FG_DEFAULT,
        )
        text.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=text.yview)

        # Pre-configure reusable tags
        text.tag_config("status", foreground=FG_STATUS, font=("Consolas", 10, "italic"))
        text.tag_config("separator", foreground=FG_SEPARATOR)
        text.tag_config("advisor_prefix", foreground=config.ADVISOR_COLOR, font=FONT_MONO_BOLD)
        text.tag_config("advisor_body", foreground="#FFE8A0")  # warm off-white for advisor body
        text.tag_config("body", foreground=FG_DEFAULT)

        return text

    def _build_entry(self, parent: tk.Widget) -> None:
        """Entry box for moderator input (windowed mode only)."""
        frame = tk.Frame(parent, bg=BG_ROOT, pady=4, padx=4)
        frame.pack(fill="x", side="bottom")

        entry = tk.Entry(
            frame,
            bg="#1e1e1e",
            fg=FG_DEFAULT,
            insertbackground=FG_DEFAULT,
            relief="flat",
            font=FONT_MONO,
        )
        entry.pack(fill="x")
        entry.bind("<Return>", self._on_mod_submit)
        self._entry = entry

    # ------------------------------------------------------------------
    # Win32 click-through (overlay mode)
    # ------------------------------------------------------------------

    def _apply_click_through(self) -> None:
        """Set WS_EX_LAYERED | WS_EX_TRANSPARENT via Win32 so the overlay passes clicks through."""
        try:
            if sys.platform != "win32":
                return
            from ctypes import windll
            WS_EX_LAYERED     = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            GWL_EXSTYLE       = -20

            self._root.update()
            # winfo_id() on Windows returns a child HWND; GetParent gives the real top-level HWND
            hwnd = windll.user32.GetParent(self._root.winfo_id())
            style = windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT)
        except Exception:
            pass  # non-Windows or permission denied — silently skip

    # ------------------------------------------------------------------
    # Queue drain
    # ------------------------------------------------------------------

    def _drain_queue(self) -> None:
        """Pull up to 50 messages from the engine queue and dispatch them."""
        q = self._engine.ui_queue
        for _ in range(50):
            try:
                msg = q.get_nowait()
            except queue.Empty:
                break
            kind = msg[0]
            if kind == "chat":
                _, source, prefix, color, line = msg
                self._append_chat(source, prefix, color, line)
            elif kind == "status":
                self._append_status(msg[1])
            elif kind == "clear":
                self._clear_chat()

        self._root.after(50, self._drain_queue)

    # ------------------------------------------------------------------
    # Chat rendering
    # ------------------------------------------------------------------

    def _append_chat(self, source: str, prefix: str, color: str, line: str) -> None:
        text = self._text
        is_advisor = (source == "advisor")

        # Check scroll position before inserting; preserve if user scrolled up
        at_bottom = text.yview()[1] >= 1.0

        text.config(state="normal")

        start_index: str | None = None
        end_index: str | None = None

        if self._mode == "overlay":
            # Mark the start of this line for fade tracking
            start_mark, end_mark = self._next_marks()
            text.mark_set(start_mark, "end-1c")
            text.mark_gravity(start_mark, "left")

        if is_advisor:
            # Faint separator line above advisor messages
            text.insert("end", "─────\n", "separator")

        # Build prefix tag — unique per message so each gets its own color
        prefix_tag = f"prefix_{self._mark_counter}"
        text.tag_config(prefix_tag, foreground=color,
                        font=FONT_MONO_BOLD if is_advisor else FONT_MONO)

        body_tag = "advisor_body" if is_advisor else "body"

        text.insert("end", f"{prefix}: ", prefix_tag)
        text.insert("end", f"{line}\n", body_tag)

        if self._mode == "overlay":
            text.mark_set(end_mark, "end-1c")
            text.mark_gravity(end_mark, "right")
            expiry = (
                time.monotonic() + config.ADVISOR_FADE_SEC
                if is_advisor
                else time.monotonic() + config.CHATTER_FADE_SEC
            )
            self._fade_lines.append((start_mark, end_mark, expiry))

        text.config(state="disabled")

        if at_bottom:
            text.see("end")

    def _append_status(self, msg: str) -> None:
        text = self._text
        at_bottom = text.yview()[1] >= 1.0

        text.config(state="normal")

        if self._mode == "overlay":
            start_mark, end_mark = self._next_marks()
            text.mark_set(start_mark, "end-1c")
            text.mark_gravity(start_mark, "left")

        text.insert("end", f"· {msg}\n", "status")

        if self._mode == "overlay":
            text.mark_set(end_mark, "end-1c")
            text.mark_gravity(end_mark, "right")
            # Status messages fade with chatter cadence
            expiry = time.monotonic() + config.CHATTER_FADE_SEC
            self._fade_lines.append((start_mark, end_mark, expiry))

        text.config(state="disabled")

        if at_bottom:
            text.see("end")

    def _clear_chat(self) -> None:
        text = self._text
        text.config(state="normal")
        text.delete("1.0", "end")
        text.config(state="disabled")
        # Drop all fade entries too
        for start_mark, end_mark, _ in self._fade_lines:
            try:
                text.mark_unset(start_mark)
                text.mark_unset(end_mark)
            except Exception:
                pass
        self._fade_lines.clear()

    # ------------------------------------------------------------------
    # Overlay fade / expiry
    # ------------------------------------------------------------------

    def _cleanup_faded_lines(self) -> None:
        """Delete chat lines whose expiry has passed (overlay mode only)."""
        now = time.monotonic()
        remaining: list[tuple[str, str, float]] = []
        text = self._text

        text.config(state="normal")
        for start_mark, end_mark, expiry in self._fade_lines:
            if now >= expiry:
                try:
                    # Delete from start mark to end mark (inclusive of trailing newline)
                    text.delete(start_mark, end_mark)
                    text.mark_unset(start_mark)
                    text.mark_unset(end_mark)
                except Exception:
                    pass  # mark may already be gone after a clear
            else:
                remaining.append((start_mark, end_mark, expiry))
        text.config(state="disabled")

        self._fade_lines = remaining
        self._root.after(1000, self._cleanup_faded_lines)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _next_marks(self) -> tuple[str, str]:
        self._mark_counter += 1
        return f"m_{self._mark_counter}_start", f"m_{self._mark_counter}_end"

    def _on_mod_submit(self, _event: tk.Event) -> None:
        value = self._entry.get().strip()
        self._entry.delete(0, "end")
        if not value:
            return
        self._engine.submit_moderator_input(value)

    def _refresh_status(self) -> None:
        """Update the status header/counter label every 1s."""
        try:
            safe_str = "ON" if config.SAFE_MODE else "OFF"
            if self._engine.advisor_paused:
                advisor_str = "paused"
            else:
                mins = int(self._engine.advisor_periodic_sec // 60)
                advisor_str = f"every {mins}m"

            if self._mode == "windowed":
                self._status_var.set(
                    f"chatter {self._engine.chatter_calls}/{config.CHATTER_DAILY_CAP}"
                    f" · advisor {self._engine.advisor_calls}/{config.ADVISOR_DAILY_CAP}"
                    f" · safe {safe_str}"
                    f" · advisor {advisor_str}"
                )
            else:
                # Compact single-line for overlay corner
                self._status_var.set(
                    f"c:{self._engine.chatter_calls} a:{self._engine.advisor_calls}"
                )
        except Exception:
            pass
        self._root.after(1000, self._refresh_status)

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Blocking call — runs the Tk mainloop."""
        self._root.mainloop()


# ---------------------------------------------------------------------------
# __main__ — smoke-test with a fake engine (no API key needed)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import threading

    class _FakeEngine:
        """Minimal stand-in for ChatEngine for UI development."""
        def __init__(self) -> None:
            self.ui_queue: queue.Queue = queue.Queue()
            self.chatter_calls: int = 3
            self.advisor_calls: int = 1
            self.advisor_paused: bool = False
            self.advisor_periodic_sec: float = float(config.ADVISOR_PERIODIC_SEC)

        def submit_moderator_input(self, text: str) -> None:
            print(f"[mod input] {text!r}")
            self.ui_queue.put(("status", f"mod: {text}"))

    SAMPLE_MESSAGES: list[tuple] = [
        ("chat", "chatter", "RoundaboutGremlin42", "#FF6B6B", "this traffic is genuinely cooked"),
        ("chat", "chatter", "ZoningSicko7",        "#9D4EDD", "rezone everything high density. NOW."),
        (
            "chat",
            "advisor",
            "🏛️ ADVISOR",
            "#FFD166",
            "Your industrial district drives 40% of downtown congestion. "
            "Add a rail freight bypass on the east side.",
        ),
        ("chat", "chatter", "advisor_skeptic_22", "#1B98E0", "source: trust me bro"),
        ("status", "advisor: question queued"),
    ]

    engine = _FakeEngine()

    def _push_samples() -> None:
        for msg in SAMPLE_MESSAGES:
            time.sleep(0.5)
            engine.ui_queue.put(msg)

    threading.Thread(target=_push_samples, daemon=True).start()

    overlay = ChatOverlay(engine, mode="windowed", show_mod_input=True)
    overlay.run()
