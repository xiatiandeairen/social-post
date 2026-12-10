#!/usr/bin/env python3
"""Check library/samples.jsonl for missing fields, duplicate ids and incomplete tags.

  validate_library.py [PATH]   default: ../library/samples.jsonl next to this script
Exit codes: 0 ok, 1 problems found (one per line).
"""
import json
import sys
from pathlib import Path

NEED = {"id", "author", "captured", "text", "metrics", "tags"}
TAGS = {"hook", "structure", "emotion", "cta", "media", "topic"}


def validate(path: Path) -> list[str]:
    problems, ids = [], set()
    for i, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            s = json.loads(line)
        except json.JSONDecodeError as e:
            problems.append(f"line {i}: not JSON: {e}")
            continue
        sid = s.get("id", f"line {i}")
        if missing := NEED - s.keys():
            problems.append(f"{sid}: missing {sorted(missing)}")
        if sid in ids:
            problems.append(f"{sid}: duplicate id")
        ids.add(sid)
        if missing_tags := TAGS - set(s.get("tags", {})):
            problems.append(f"{sid}: missing tags {sorted(missing_tags)}")
        if "views" not in s.get("metrics", {}):
            problems.append(f"{sid}: no views in metrics")
    return problems


def main(argv: list[str]) -> int:
    path = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent / "library" / "samples.jsonl"
    problems = validate(path)
    print("\n".join(problems) if problems else "library ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
