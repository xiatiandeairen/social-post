#!/usr/bin/env python3
"""Where the skills' data lives, and saving it.

  data.py dir                print the data directory
  data.py save -m MESSAGE    commit every change in it and push

The data directory is $SOCIAL_POST_DATA, else $XDG_DATA_HOME/social-post (default ~/.local/share/social-post).
It is its own git repo with a private remote, kept out of this public repo. Layout: one folder per platform (x/, reddit/); each skill reads its own (see its SKILL.md).
save prints one JSON line: {"data", "committed", "push": "ok" | "failed" | "no-remote" | "nothing"}.
A failed push keeps the local commit; the next save pushes it too.
Exit codes: 0 ok (including a failed push), 2 the directory is not a git repo.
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
    git(d, "add", "-A")
    committed = git(d, "diff", "--cached", "--quiet").returncode != 0
    if committed:
        r = git(d, "commit", "-q", "-m", message)
        if r.returncode != 0:
            raise RuntimeError(f"commit failed: {r.stderr.strip() or r.stdout.strip()}")
    if not git(d, "remote").stdout.strip():
        push = "no-remote"
    elif not committed and not git(d, "log", "--oneline", "@{u}..HEAD").stdout.strip():
        push = "nothing"
    else:
        push = "ok" if git(d, "push", "-q").returncode == 0 else "failed"
    return {"data": str(d), "committed": committed, "push": push}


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
    if not (d / ".git").exists():
        print(f"{d} is not a git repo: clone your data repo there (see README)", file=sys.stderr)
        return 2
    print(json.dumps(save(d, a.message), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
