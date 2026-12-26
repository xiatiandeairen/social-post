#!/usr/bin/env python3
"""Count a post the way X does: a link counts 23, CJK and full-width characters count 2, the rest 1.

  xlen.py FILE...      one post per file
  xlen.py < post.txt   one post from stdin
Prints "<count>/280 <file>" per post; over 280 means it must be cut or split into a thread.
Exit codes: 0 counted, whatever the length; 1 a file could not be read, 2 wrong arguments.
"""
import argparse
import re
import sys
from pathlib import Path

LIMIT = 280
URL = re.compile(r"(https?://\S+)")
WIDE = ((0x1100, 0x115F), (0x2E80, 0xA4CF), (0xAC00, 0xD7A3), (0xF900, 0xFAFF), (0xFE30, 0xFE4F),
        (0xFF00, 0xFF60), (0xFFE0, 0xFFE6), (0x1F300, 0x1FAFF))


def weighted_len(text: str) -> int:
    n = 0
    for part in URL.split(text.strip()):
        if URL.fullmatch(part or ""):
            n += 23
            continue
        n += sum(2 if any(a <= ord(ch) <= b for a, b in WIDE) else 1 for ch in part)
    return n


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", metavar="FILE")
    files = ap.parse_args(argv).files
    if not files:
        print(f"{weighted_len(sys.stdin.read())}/{LIMIT} -")
    for f in files:
        print(f"{weighted_len(Path(f).read_text())}/{LIMIT} {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
