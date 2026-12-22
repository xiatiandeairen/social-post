#!/usr/bin/env python3
"""Read X as facts: which recent posts are growing, and how single posts are doing. It only reads.

  xread.py hot  [--feed] [--list ID]... [--users a,b]... [--hours 48] [--lang en] [--top 40] [-n 60]
      Posts from the for-you timeline, X Lists and accounts, fastest growing first. Goes through the logged-in
      `twitter` CLI: every --list, every user and --feed is one CLI call, at most 4 at a time.
  xread.py post LINK_OR_ID... [--replies N]
      Views, author's followers, media and up to N existing replies of each post, through api.fxtwitter.com:
      a third party that needs no login and is sent only the post id.

Prints one JSON object per post, then one summary object {"posts", "read", "failed"}; "read" (hot only) is how many
posts each source returned before filtering, so a source that is broken or filtered to nothing is visible. views_per_h divides by at least half an
hour, so a post a minute old is not inflated. Ads are not marked by X's data and are not removed here.
Exit codes: 0 at least one source was read, 1 none was (the reasons are in "failed").
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UTC = datetime.timezone.utc
FX = "https://api.fxtwitter.com/2/conversation/"
X_EPOCH_MS = 1288834974657  # an X post id carries its creation time


def sources(feed: bool, lists: list[str], users: list[str], n: int) -> list[list[str]]:
    cmds = [["feed", "-t", "for-you", "-n", str(n)]] if feed else []
    cmds += [["list", i, "-n", str(n)] for i in lists]
    return cmds + [["user-posts", u.lstrip("@"), "-n", "10"] for u in users]


def cli(args: list[str]) -> list[dict]:
    r = subprocess.run(["twitter", *args, "--json"], capture_output=True, text=True, timeout=60)
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise RuntimeError((r.stderr.strip() or "no JSON output")[-200:]) from None
    if not out.get("ok") or not isinstance(out.get("data"), list):
        raise RuntimeError(str(out.get("error") or "unexpected output")[:200])
    return out["data"]


def attempt(fn, arg):
    try:
        return fn(arg), None
    except Exception as e:  # one unreadable source must not hide the others; it is reported by name
        return None, str(e) or type(e).__name__


def collect(cmds: list[list[str]], fetch=cli) -> tuple[list[dict], dict[str, int], dict[str, str]]:
    posts, got, failed = [], {}, {}
    with ThreadPoolExecutor(4) as pool:
        for cmd, (data, error) in zip(cmds, pool.map(lambda c: attempt(fetch, c), cmds)):
            name = "feed" if cmd[0] == "feed" else " ".join(cmd[:2])
            if error:
                failed[name] = error
            else:
                got[name] = len(data)
                posts += data
    return posts, got, failed


def rank(posts: list[dict], now: datetime.datetime, hours: float, lang: str | None) -> list[dict]:
    rows = {}
    for p in posts:
        if p.get("isRetweet") or p["text"].startswith("@") or (lang and p.get("lang") != lang):
            continue
        age = (now - datetime.datetime.fromisoformat(p["createdAtISO"])).total_seconds() / 3600
        if age > hours:
            continue
        views = p["metrics"].get("views") or 0
        rows[p["id"]] = {
            "id": p["id"], "url": f"https://x.com/{p['author']['screenName']}/status/{p['id']}",
            "author": p["author"]["screenName"], "lang": p.get("lang"), "age_h": round(age, 1), "views": views,
            "views_per_h": round(views / max(age, 0.5)), "likes": p["metrics"].get("likes"),
            "replies": p["metrics"].get("replies"), "media": [m["type"] for m in p.get("media") or []],
            "text": p["text"][:280],
        }
    return sorted(rows.values(), key=lambda r: -r["views_per_h"])


def post_id(ref: str) -> str:
    m = re.fullmatch(r"\d+", ref) or re.search(r"/status/(\d+)", ref)
    if not m:
        raise ValueError(f"not a post link or id: {ref}")
    return m.group(m.lastindex or 0)


def posted_at(id: str) -> datetime.datetime:
    return datetime.datetime.fromtimestamp(((int(id) >> 22) + X_EPOCH_MS) / 1000, UTC)


def facts(raw: dict, replies: int) -> dict:
    def one(s: dict) -> dict:
        return {"id": s["id"], "author": s["author"]["screen_name"], "followers": s["author"].get("followers"),
                "posted_at": posted_at(s["id"]).strftime("%Y-%m-%dT%H:%M:%SZ"), "lang": s.get("lang"),
                "views": s.get("views"), "likes": s.get("likes"), "replies": s.get("replies"),
                "reposts": s.get("reposts"), "media": [k for k in s.get("media") or {} if k != "all"], "text": s["text"]}
    out = one(raw["status"])
    if replies:
        out["reply_list"] = [one(r) for r in (raw.get("replies") or [])[:replies]]
    return out


def fetch_post(ref: str) -> dict:
    req = urllib.request.Request(FX + post_id(ref), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = json.load(r)
    if not raw.get("status"):
        raise RuntimeError(f"no post in the response (code {raw.get('code')})")
    return raw


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    hot = sub.add_parser("hot")
    hot.add_argument("--feed", action="store_true")
    hot.add_argument("--list", action="append", default=[])
    hot.add_argument("--users", action="append", default=[])
    hot.add_argument("--hours", type=float, default=48)
    hot.add_argument("--lang")
    hot.add_argument("--top", type=int, default=40)
    hot.add_argument("-n", type=int, default=60)
    post = sub.add_parser("post")
    post.add_argument("refs", nargs="+")
    post.add_argument("--replies", type=int, default=0)
    a = ap.parse_args(argv)
    if a.cmd == "hot":
        cmds = sources(a.feed, a.list, [u for g in a.users for u in g.split(",") if u], a.n)
        if not cmds:
            ap.error("hot needs --feed, --list or --users")
        posts, got, failed = collect(cmds)
        rows, ok = rank(posts, datetime.datetime.now(UTC), a.hours, a.lang)[:a.top], len(got)
        summary = {"posts": len(rows), "read": got, "failed": failed}
    else:
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda r: attempt(fetch_post, r), a.refs))
        rows = [facts(raw, a.replies) for raw, error in results if not error]
        ok = len(rows)
        summary = {"posts": ok, "failed": {ref: error for ref, (_, error) in zip(a.refs, results) if error}}
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
