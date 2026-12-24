#!/usr/bin/env python3
"""Where the skills' data lives, and saving it.

  data.py dir                print the data directory
  data.py save -m MESSAGE    commit every change in it to its local git repo, creating the repo if there is none
      --only FOLDER          commit only that folder, so work another session has not finished stays out

The data directory is $SOCIAL_POST_DATA, else $XDG_DATA_HOME/social-post (default ~/.local/share/social-post).
It is kept out of this public repo. Layout: one folder per platform (x/, reddit/, youtube/, xiaohongshu/) and deputy/ for the skill that works across them; each skill reads its own (see its SKILL.md).
save prints one JSON line: {"data", "committed"}; committed is false when there is nothing left to commit.
When another save is running it waits for it, up to 10 seconds. Sound and film files in youtube/ are never committed.
Exit codes: 0 ok, 1 the changes are not saved (the error is printed).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

WAIT_S = 10
# Another save is between two of its steps. git has three ways to say our files are already committed.
BUSY = (".lock", "cannot lock", "nothing to commit", "nothing added to commit", "no changes added to commit", "not a git repository")
NOT_IN_GIT = ("youtube/voices/", "youtube/**/voice/", *(f"youtube/**/*.{x}" for x in ("mp4", "mov", "mkv", "webm", "wav", "mp3", "m4a", "aiff", "flac")))


def data_dir() -> Path:
    if custom := os.environ.get("SOCIAL_POST_DATA"):
        return Path(custom).expanduser()
    return Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "social-post"


def git(d: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(d), *args], capture_output=True, text=True, timeout=120,
                          env=os.environ | {"LANGUAGE": "en"})  # BUSY is matched in English


def commit(d: Path, message: str, only: str | None = None) -> tuple[bool, str]:
    """Commit every change, or only those in one folder: (made a commit, error)."""
    where = ("--", only) if only else ()
    if (r := git(d, "add", "-A", *where)).returncode:
        return False, r.stderr.strip()
    if (r := git(d, "diff", "--cached", "--quiet", *where)).returncode != 1:
        return False, r.stderr.strip()
    r = git(d, "commit", "-q", "-m", message, *where)
    return r.returncode == 0, "" if r.returncode == 0 else r.stderr.strip() or r.stdout.strip() or "git commit failed"


def leave_out(d: Path) -> None:
    f = d / ".git/info/exclude"
    have = f.read_text().splitlines() if f.exists() else []
    if missing := [x for x in NOT_IN_GIT if x not in have]:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(have + missing) + "\n")


def save(d: Path, message: str, only: str | None = None) -> dict:
    # Compared with the names on disk: macOS would accept Xiaohongshu/ for xiaohongshu/, git would then find nothing to save.
    if only is not None and only not in [p.name for p in d.glob("*") if p.is_dir()]:
        raise RuntimeError(f"not saved: --only takes the name of one folder in {d}, got {only!r}")
    if not (d / ".git").exists():
        d.mkdir(parents=True, exist_ok=True)
        git(d, "init", "-q")
    leave_out(d)
    end = time.monotonic() + WAIT_S
    committed, error = commit(d, message, only)
    while error and any(x in error for x in BUSY) and time.monotonic() < end:
        time.sleep(0.2)
        committed, error = commit(d, message, only)
    if error:
        raise RuntimeError(f"not saved: {error}")
    return {"data": str(d), "committed": committed}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dir")
    s = sub.add_parser("save")
    s.add_argument("-m", "--message", required=True)
    s.add_argument("--only", metavar="FOLDER")
    a = ap.parse_args(argv)
    d = data_dir()
    if a.cmd == "dir":
        print(d)
        return 0
    try:
        print(json.dumps(save(d, a.message, a.only), ensure_ascii=False))
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
