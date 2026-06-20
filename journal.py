"""Session journal: persistent markdown file the advisor reads at the start
of every call and appends to at the end.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path


class Journal:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(
                f"# Session journal {datetime.now():%Y-%m-%d}\n\n",
                encoding="utf-8",
            )

    def read(self) -> str:
        return self.path.read_text(encoding="utf-8")

    def append(self, entry: str) -> None:
        ts = datetime.now().strftime("%H:%M")
        with self.path.open("a", encoding="utf-8") as f:
            f.write(f"\n## {ts}\n{entry.strip()}\n")


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        j = Journal(Path(td) / "sub" / "test.md")
        j.append("First observation. Heavy traffic on east arterial.")
        j.append("Second observation. Deathcare backlog growing.")
        print(j.read())
