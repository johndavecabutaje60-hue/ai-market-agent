"""Append a research finding to .tmp/research/<slug>/notes.md, or list saved notes.

Usage:
    .venv\\Scripts\\python.exe tools\\save_note.py --project <slug> --source <url> --note "<finding>"
    .venv\\Scripts\\python.exe tools\\save_note.py --project <slug> --list
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--source", help="URL the finding came from")
    parser.add_argument("--note", help="the finding, one fact or claim")
    parser.add_argument("--list", action="store_true", help="print all notes for this project")
    args = parser.parse_args()

    notes_file = ROOT / ".tmp" / "research" / args.project / "notes.md"

    if args.list:
        print(notes_file.read_text(encoding="utf-8") if notes_file.exists() else "(no notes yet)")
        return

    if not args.note or not args.source:
        sys.exit("--note and --source are both required (every finding needs a source).")

    notes_file.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    with notes_file.open("a", encoding="utf-8") as f:
        f.write(f"- [{stamp}] {args.note.strip()}\n  Source: {args.source}\n")
    print(f"Saved note to {notes_file}")


if __name__ == "__main__":
    main()
