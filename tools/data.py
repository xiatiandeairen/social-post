#!/usr/bin/env python3
"""Where the skills' data lives, and saving it.

  data.py dir                print the data directory
  data.py save -m MESSAGE    commit every change in it to its local git repo, creating the repo if there is none
      --only FOLDER          commit only that folder, so work another session has not finished stays out
  data.py due [--only FOLDER]
                             published posts whose numbers are still to be recorded, and records that cannot be read

The data directory is $SOCIAL_POST_DATA, else $XDG_DATA_HOME/social-post (default ~/.local/share/social-post).
It is kept out of this public repo. Layout: one folder per platform (x/, reddit/, youtube/, xiaohongshu/) and deputy/ for the skill that works across them; each skill reads its own (see its SKILL.md).
save prints one JSON line: {"data", "committed"}; committed is false when there is nothing left to commit.
save also adds "bad" when a posts.jsonl it covers has lines that cannot be read; they are saved as they are.
due prints one JSON object and changes nothing:
  due  [{"file", "line", "post", "posted_at", "age_h", "missing", "review"}], oldest first. missing is metrics_24h from 24 to 72 hours
       after posting; from 72 hours on metrics_72h, or review when only that is absent. review is what the line says there: numbers read
       late may already be in it, the caller decides whether they are enough.
  bad  [{"file", "line", "why"}]: not JSON, or posted_at absent, in the future or not readable as a time.
posted_at is ISO 8601 with a time zone. When only the day is known write the day: age_h then counts from the end of that day
here, so it is the least the age can be. youtube/ keeps no numbers: only its JSON is checked.
When another save is running it waits for it, up to 10 seconds. Sound and film files in youtube/ are never committed.
Exit codes: 0 ok, also when there is something due or bad; 1 the changes are not saved, or due was given a folder that is not there (the error is printed).
"""
import argparse
import datetime
import json
import os
import re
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
    if only is not None and not a_folder(d, only):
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


def posted(value: object) -> datetime.datetime:
    """When a post went out; the end of the day when only the day is known."""
    s = str(value)
    if re.fullmatch(r"\d{4}-\d\d-\d\d", s):
        return (datetime.datetime.fromisoformat(s) + datetime.timedelta(days=1)).astimezone()
    at = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if at.tzinfo is None:
        raise ValueError
    return at


def a_folder(d: Path, only: str) -> bool:
    # Compared with the names on disk: macOS would accept Xiaohongshu/ for xiaohongshu/, git would then find nothing to save.
    return only in [p.name for p in d.glob("*") if p.is_dir()]


def records(d: Path, now: datetime.datetime, only: str | None = None) -> dict:
    due, bad = [], []
    top = only or "*"
    for f in sorted([*d.glob(f"{top}/posts.jsonl"), *d.glob(f"{top}/accounts/*/posts.jsonl")]):
        name = f.relative_to(d).as_posix()
        for n, line in enumerate(f.read_bytes().split(b"\n"), 1):  # not splitlines: a post's text may hold U+2028
            if not line.strip():
                continue
            where = {"file": name, "line": n}
            try:
                row = json.loads(line)
            except ValueError as e:
                bad.append(where | {"why": f"not JSON: {e}"})
                continue
            if not isinstance(row, dict):
                bad.append(where | {"why": "not a JSON object"})
                continue
            if name.startswith("youtube/"):
                continue
            try:
                hours = (now - posted(row.get("posted_at"))).total_seconds() / 3600
            except (ValueError, OverflowError):
                bad.append(where | {"why": f"posted_at is not a time with a zone, or a day: {row.get('posted_at')!r}"})
                continue
            if hours < -24:  # a day that is not over yet counts from its end
                bad.append(where | {"why": f"posted_at is in the future: {row['posted_at']}"})
                continue
            missing = None
            if hours >= 72:
                missing = "metrics_72h" if not row.get("metrics_72h") else "review" if not row.get("review") else None
            elif hours >= 24 and not row.get("metrics_24h"):
                missing = "metrics_24h"
            if missing:
                post = row.get("url") or row.get("dir") or str(row.get("text") or "")[:60]
                due.append(where | {"post": post, "posted_at": row["posted_at"], "age_h": int(hours), "missing": missing,
                                    "review": row.get("review")})
    return {"due": sorted(due, key=lambda r: -r["age_h"]), "bad": bad}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dir")
    s = sub.add_parser("save")
    s.add_argument("-m", "--message", required=True)
    s.add_argument("--only", metavar="FOLDER")
    u = sub.add_parser("due")
    u.add_argument("--only", metavar="FOLDER")
    a = ap.parse_args(argv)
    d = data_dir()
    now = datetime.datetime.now(datetime.timezone.utc)
    if a.cmd == "dir":
        print(d)
        return 0
    if a.cmd == "due":
        if a.only is not None and not a_folder(d, a.only):
            print(f"--only takes the name of one folder in {d}, got {a.only!r}", file=sys.stderr)
            return 1
        print(json.dumps(records(d, now, a.only), ensure_ascii=False, indent=1))
        return 0
    try:
        out = save(d, a.message, a.only)
        if bad := records(d, now, a.only)["bad"]:
            out["bad"] = bad
        print(json.dumps(out, ensure_ascii=False))
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
