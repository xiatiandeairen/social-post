#!/usr/bin/env python3
"""List recent work as raw material for posts, with where each item comes from.

  recent_work.py local --root DIR [--root DIR ...] [--days N]
  recent_work.py remote [--owner LOGIN] [--days N]

local:  every git repo under each root (up to 3 levels deep, nested repos included) with commits in the window.
remote: every GitHub repo of the owner (default: the gh login) pushed in the window.

Prints one JSON array. Each repo:
  repo, path (local only), url, github ("owner/name" or null),
  visibility: public | private | internal | non-github | no-remote | unknown
  commits: [{sha, date, subject, pushed}]   pushed=false means it exists only on this machine
  tags (local) / releases (remote): [{name, date}]
Facts only: whether an item may be posted is the caller's decision.
Exit codes: 0 ok, 2 usage error or gh unavailable for remote mode.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

GITHUB = re.compile(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$")


def run(cmd: list[str], cwd: str | None = None) -> str | None:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def find_repos(root: Path, depth: int = 3) -> list[Path]:
    found = [root] if (root / ".git").exists() else []
    if depth == 0:
        return found
    try:
        children = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    except OSError:
        return []
    for child in children:
        found += find_repos(child, depth - 1)
    return found


def github_name(url: str | None) -> str | None:
    m = GITHUB.search(url or "")
    return f"{m.group(1)}/{m.group(2)}" if m else None


def make_visibility_lookup():
    cache: dict[str, str] = {}

    def lookup(name: str) -> str:
        if name not in cache:
            out = run(["gh", "repo", "view", name, "--json", "visibility", "-q", ".visibility"])
            cache[name] = out.strip().lower() if out else "unknown"
        return cache[name]

    return lookup


def local_repo(path: Path, since: str, visibility) -> dict | None:
    log = run(["git", "log", f"--since={since}", "--format=%H%x09%cI%x09%s", "HEAD"], cwd=str(path))
    if not log:
        return None
    unpushed = set((run(["git", "rev-list", "HEAD", "--not", "--remotes"], cwd=str(path)) or "").split())
    url = (run(["git", "remote", "get-url", "origin"], cwd=str(path)) or "").strip() or None
    name = github_name(url)
    if name:
        vis = visibility(name)
    else:
        vis = "non-github" if url else "no-remote"
    commits = []
    for line in log.splitlines():
        sha, date, subject = line.split("\t", 2)
        commits.append({"sha": sha[:10], "date": date, "subject": subject, "pushed": sha not in unpushed})
    tags = []
    for line in (run(["git", "for-each-ref", "--sort=-creatordate", "--format=%(refname:short)%09%(creatordate:iso-strict)",
                      "refs/tags"], cwd=str(path)) or "").splitlines():
        tag, date = line.split("\t", 1)
        if date and datetime.fromisoformat(date) >= datetime.fromisoformat(since):
            tags.append({"name": tag, "date": date})
    return {"repo": path.name, "path": str(path), "url": url, "github": name,
            "visibility": vis, "commits": commits, "tags": tags}


def remote_repos(owner: str, since: str) -> list[dict]:
    out = run(["gh", "repo", "list", owner, "--limit", "300",
               "--json", "nameWithOwner,visibility,pushedAt,url"])
    repos = []
    for r in json.loads(out or "[]"):
        if (r.get("pushedAt") or "") < since:
            continue
        name = r["nameWithOwner"]
        commits = json.loads(run(["gh", "api", f"repos/{name}/commits?since={since}&per_page=30"]) or "[]")
        releases = json.loads(run(["gh", "api", f"repos/{name}/releases?per_page=10"]) or "[]")
        repos.append({
            "repo": name.split("/", 1)[1], "url": r["url"], "github": name,
            "visibility": r["visibility"].lower(),
            "commits": [{"sha": c["sha"][:10], "date": c["commit"]["committer"]["date"],
                         "subject": c["commit"]["message"].splitlines()[0], "pushed": True} for c in commits],
            "releases": [{"name": x["tag_name"], "date": x["published_at"]} for x in releases
                         if (x.get("published_at") or "") >= since],
        })
    return repos


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["local", "remote"])
    ap.add_argument("--root", action="append", default=[], help="local mode: directory to scan (repeatable)")
    ap.add_argument("--owner", help="remote mode: GitHub login (default: the gh login)")
    ap.add_argument("--days", type=int, default=14)
    a = ap.parse_args(argv)
    since = (datetime.now(timezone.utc) - timedelta(days=a.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    if a.mode == "local":
        if not a.root:
            ap.error("local mode needs at least one --root")
        lookup = make_visibility_lookup()
        repos = [r for root in a.root for p in find_repos(Path(root).expanduser().resolve())
                 if (r := local_repo(p, since, lookup))]
    else:
        owner = a.owner or (run(["gh", "api", "user", "-q", ".login"]) or "").strip()
        if not owner:
            print("remote mode needs gh logged in, or --owner", file=sys.stderr)
            return 2
        repos = remote_repos(owner, since)
    print(json.dumps(repos, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
