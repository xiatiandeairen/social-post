#!/usr/bin/env python3
"""Where the skills' data lives, and saving it.

  data.py dir                print the data directory
  data.py save -m MESSAGE    commit every change in it to its local git repo, creating the repo if there is none

The data directory is $SOCIAL_POST_DATA, else $XDG_DATA_HOME/social-post (default ~/.local/share/social-post).
It is kept out of this public repo. Layout: one folder per platform (x/, reddit/); each skill reads its own (see its SKILL.md).
save prints one JSON line: {"data", "committed"}; committed is false when nothing changed.
Exit codes: 0 ok, 1 the commit failed (the error is printed).
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def data_dir() -> Path:
    if custom := os.environ.get("SOCIAL_POST_DATA"):
        return Path(custom).expanduser()
    return Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "social-post"


def git(d: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(d), *args], capture_output=True, text=True, timeout=120)


def save(d: Path, message: str) -> dict:
    if not (d / ".git").exists():
        d.mkdir(parents=True, exist_ok=True)
        git(d, "init", "-q")
    git(d, "add", "-A")
    committed = git(d, "diff", "--cached", "--quiet").returncode != 0
    if committed:
        r = git(d, "commit", "-q", "-m", message)
        if r.returncode != 0:
            raise RuntimeError(f"commit failed: {r.stderr.strip() or r.stdout.strip()}")
    return {"data": str(d), "committed": committed}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dir")
    s = sub.add_parser("save")
    s.add_argument("-m", "--message", required=True)
    a = ap.parse_args(argv)
    d = data_dir()
    if a.cmd == "dir":
        print(d)
        return 0
    try:
        print(json.dumps(save(d, a.message), ensure_ascii=False))
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
