"""Entry point for CS2 Chat Sim.

Usage:
    python main.py                                # windowed mode
    python main.py --mode overlay                 # transparent OBS-friendly overlay
    python main.py --journal-name my-session.md   # resume a named journal
    python main.py --debug-screenshot             # one-shot capture diagnostic
    python main.py --no-mod-input                 # hide the moderator entry box
"""

from __future__ import annotations

import argparse
import base64
import sys
from datetime import datetime
from pathlib import Path

import config


def _diagnostic_capture() -> int:
    """Take one screenshot, save it, print dHash, exit. No engine, no UI."""
    import capture

    b64, dhash = capture.capture_primary()
    out = Path("debug_screenshot.png")
    out.write_bytes(base64.b64decode(b64))
    print(f"saved {out.resolve()} ({len(b64)} b64 bytes)")
    print(f"dhash=0x{dhash:016x}")
    return 0


def _resolve_journal_path(name: str | None) -> Path:
    """Build the journal path. Default: session-{YYYY-MM-DD}.md under config.JOURNAL_DIR."""
    if name:
        # If user passes a bare filename, drop it under JOURNAL_DIR; absolute paths pass through.
        p = Path(name)
        if not p.is_absolute():
            p = config.JOURNAL_DIR / p
        return p
    return config.JOURNAL_DIR / f"session-{datetime.now():%Y-%m-%d}.md"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cs2-chat-sim",
        description="Twitch-chat-style co-pilot for Cities Skylines 2.",
    )
    parser.add_argument("--mode", choices=["windowed", "overlay"], default=config.UI_MODE)
    parser.add_argument(
        "--no-mod-input",
        action="store_true",
        help="Hide the moderator entry box (windowed mode only).",
    )
    parser.add_argument(
        "--debug-screenshot",
        action="store_true",
        help="Take one screenshot, save to debug_screenshot.png, and exit.",
    )
    parser.add_argument(
        "--journal-name",
        default=None,
        help="Resume an existing journal by name (default: session-{today}.md).",
    )
    args = parser.parse_args(argv)

    if args.debug_screenshot:
        return _diagnostic_capture()

    # Defer heavy imports until we know we're actually running the engine.
    import queue

    from chat_engine import ChatEngine
    from overlay import ChatOverlay

    journal_path = _resolve_journal_path(args.journal_name)
    print(f"journal: {journal_path}")

    ui_queue: queue.Queue = queue.Queue()
    engine = ChatEngine(ui_queue, journal_path)

    overlay_obj = ChatOverlay(
        engine,
        mode=args.mode,
        show_mod_input=not args.no_mod_input,
    )

    engine.start()
    try:
        overlay_obj.run()
    finally:
        engine.stop()

    return 0


if __name__ == "__main__":
    sys.exit(main())
