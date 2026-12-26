import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


xlen = load("social-x/scripts/xlen.py")
xread = load("social-x/scripts/xread.py")
rw = load("tools/recent_work.py")
data = load("tools/data.py")


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, check=True,
                   capture_output=True)


class XLen(unittest.TestCase):
    def test_counts_cjk_double_link_23(self):
        self.assertEqual(xlen.weighted_len("ab"), 2)
        self.assertEqual(xlen.weighted_len("中文"), 4)
        self.assertEqual(xlen.weighted_len("看 https://example.com/very/long/path"), 2 + 1 + 23)

    def test_help_is_not_taken_for_a_file(self):
        r = subprocess.run([sys.executable, ROOT / "social-x/scripts/xlen.py", "--help"], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertIn("a link counts 23", r.stdout)


NOW = datetime.datetime(2026, 1, 2, 12, 0, tzinfo=datetime.timezone.utc)


def tweet(id, hours, views, lang="en", **extra):
    at = (NOW - datetime.timedelta(hours=hours)).isoformat()
    return {"id": id, "text": "hi\nthere", "author": {"screenName": "a", "verified": False}, "lang": lang,
            "metrics": {"views": views, "likes": 1, "replies": 2}, "createdAtISO": at, "media": [], "isRetweet": False} | extra


class XReadHot(unittest.TestCase):
    def test_sorts_by_growth_and_drops_old_retweets_replies_and_other_languages(self):
        posts = [tweet("1", 10, 1000), tweet("2", 1, 500), tweet("3", 60, 10**6), tweet("4", 1, 900, lang="zh"),
                 tweet("5", 1, 900, isRetweet=True), tweet("6", 1, 900, text="@b yes"), tweet("2", 1, 500)]
        rows = xread.rank(posts, NOW, hours=48, lang="en")
        self.assertEqual([r["id"] for r in rows], ["2", "1"])
        self.assertEqual((rows[0]["views_per_h"], rows[1]["views_per_h"]), (500, 100))

    def test_a_minutes_old_post_does_not_get_an_inflated_rate(self):
        self.assertEqual(xread.rank([tweet("1", 0.01, 50)], NOW, 48, None)[0]["views_per_h"], 100)

    def test_failed_sources_are_named_and_never_look_like_an_empty_result(self):
        def fetch(args):
            if "bad" in args:
                raise RuntimeError("404")
            return [tweet("1", 1, 10)]
        posts, got, failed = xread.collect([["user-posts", "ok"], ["user-posts", "bad"]], fetch)
        self.assertEqual(len(posts), 1)
        self.assertEqual(got, {"user-posts ok": 1})
        self.assertEqual(failed, {"user-posts bad": "404"})

    def test_only_read_commands_are_built(self):
        cmds = xread.sources(feed=True, lists=["9"], users=["a", "b"], n=20)
        self.assertEqual({c[0] for c in cmds}, {"feed", "list", "user-posts"})


class XReadPost(unittest.TestCase):
    def test_id_from_link_or_bare_id(self):
        self.assertEqual(xread.post_id("https://x.com/a/status/2135343051778543977?s=20"), "2135343051778543977")
        self.assertEqual(xread.post_id("2135343051778543977"), "2135343051778543977")
        with self.assertRaises(ValueError):
            xread.post_id("https://x.com/a")

    def test_age_comes_from_the_id(self):
        self.assertEqual(xread.posted_at("2135343051778543977").strftime("%Y-%m-%dT%H:%M"), "2026-12-22T11:53")

    def test_facts_keep_views_followers_and_existing_replies(self):
        author = {"screen_name": "a", "followers": 7}
        raw = {"code": 200, "status": {"id": "2135343051778543977", "text": "t", "author": author, "views": 3, "likes": 0,
                                       "replies": 1, "reposts": 0, "lang": "en", "media": {"videos": [{}]}},
               "replies": [{"id": "2135343051778543978", "text": "r", "author": author, "views": None, "likes": 0,
                            "replies": 0, "reposts": 0, "lang": "en"}]}
        out = xread.facts(raw, replies=5)
        self.assertEqual((out["views"], out["followers"], out["media"]), (3, 7, ["videos"]))
        self.assertEqual(out["reply_list"][0]["text"], "r")
        self.assertIsNone(out["reply_list"][0]["views"])


class RecentWork(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.origin = self.tmp / "origin.git"
        git(self.tmp, "init", "--bare", "-q", str(self.origin))
        self.repo = self.tmp / "work" / "proj"
        self.repo.mkdir(parents=True)
        git(self.repo, "init", "-q")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "pushed change")
        git(self.repo, "remote", "add", "origin", str(self.origin))
        git(self.repo, "push", "-q", "origin", "HEAD:main")
        git(self.repo, "fetch", "-q", "origin")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "local only")

    def test_marks_unpushed_commits_and_non_github_remote(self):
        r = rw.local_repo(self.repo, "2000-01-01T00:00:00Z", lambda name: "public")
        self.assertEqual(r["visibility"], "non-github")
        pushed = {c["subject"]: c["pushed"] for c in r["commits"]}
        self.assertEqual(pushed, {"local only": False, "pushed change": True})

    def test_github_remote_uses_visibility_lookup(self):
        git(self.repo, "remote", "set-url", "origin", "git@github.com:someone/proj.git")
        r = rw.local_repo(self.repo, "2000-01-01T00:00:00Z", lambda name: f"private:{name}")
        self.assertEqual(r["visibility"], "private:someone/proj")

    def test_finds_nested_repos(self):
        self.assertEqual(rw.find_repos(self.tmp / "work"), [self.repo])

    def test_finds_repos_inside_a_repo(self):
        inner = self.repo / "sub" / "inner"
        inner.mkdir(parents=True)
        git(inner, "init", "-q")
        self.assertEqual(rw.find_repos(self.repo), [self.repo, inner])


class Repo(unittest.TestCase):
    PERSONAL = {"profile.md", "posts.jsonl", "drafts.md", "materials.md", "followers.jsonl", "ideas.md",
                "preferences.md", "voices.json", "about.md", "topics.md", "script.zh.md", "lines.json", "ref.wav",
                "post.md", "checks.md", "settings.md", "playbook.md", "source.md"}

    def test_every_skill_is_manual_only_and_named_after_its_folder(self):
        skills = sorted(ROOT.glob("social-*/SKILL.md"))
        self.assertEqual(len(skills), 10)
        for f in skills:
            head = f.read_text().split("---")[1]
            self.assertIn(f"name: {f.parent.name}\n", head)
            self.assertIn("disable-model-invocation: true", head)
            self.assertIn("allow_implicit_invocation: false", (f.parent / "agents/openai.yaml").read_text())

    def test_every_skill_saves_only_its_own_folder(self):
        """Without --only, a save also commits files another session has not finished."""
        texts = [f for f in ROOT.glob("social-*/**/*.md") if "evals" not in f.parts]
        commands = [(f.relative_to(ROOT), c) for f in texts for c in re.findall(r"data\.py save [^`]*", f.read_text())]
        self.assertGreaterEqual(len(commands), 4)
        for f, c in commands:
            with self.subTest(str(f)):
                self.assertIn(f"--only {f.parts[0].split('-')[1]} ", c)

    def test_no_personal_data_file_is_in_the_repo(self):
        files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, check=True, capture_output=True, text=True).stdout
        self.assertEqual({Path(f).name for f in files.splitlines()} & self.PERSONAL, set())
        # Samples are named after the platform, like the standards in references/, so only their folder gives them away.
        self.assertEqual([f for f in files.splitlines() if {"samples", "sources", "deputy"} & set(Path(f).parts[:-1]) and not f.startswith(".agents/")], [])


class Data(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.d = self.tmp / "data"
        self.env = unittest.mock.patch.dict("os.environ", {
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
            "GIT_CONFIG_GLOBAL": "/dev/null"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_dir_honours_env(self):
        with unittest.mock.patch.dict("os.environ", {"SOCIAL_POST_DATA": str(self.d)}):
            self.assertEqual(data.data_dir(), self.d)
        with unittest.mock.patch.dict("os.environ", {"XDG_DATA_HOME": "/xdg"}, clear=True):
            self.assertEqual(data.data_dir(), Path("/xdg/social-post"))

    def test_save_creates_the_repo_and_commits_then_reports_nothing(self):
        (self.d / "x").mkdir(parents=True)
        (self.d / "x" / "posts.jsonl").write_text("{}\n")
        self.assertEqual(data.save(self.d, "chore: log post"), {"data": str(self.d), "committed": True})
        self.assertEqual(data.git(self.d, "log", "--format=%s").stdout.strip(), "chore: log post")
        self.assertEqual(data.save(self.d, "chore: noop"), {"data": str(self.d), "committed": False})

    def rows(self, folder, *rows):
        (self.d / folder).mkdir(parents=True, exist_ok=True)
        (self.d / folder / "posts.jsonl").write_text("".join((r if isinstance(r, str) else json.dumps(r)) + "\n" for r in rows))

    def test_due_lists_posts_past_a_mark_without_its_numbers(self):
        def at(hours, **more):
            return {"url": f"u{hours}", "posted_at": (NOW - datetime.timedelta(hours=hours)).isoformat()} | more
        self.rows("x/accounts/me", at(23), at(24), at(30, metrics_24h={"views": 1}), at(71), at(72, metrics_24h={"views": 1}),
                  at(90, metrics_72h={"views": 1}, review="ok"), at(91, metrics_72h={"views": 1}), at(400, review="read at 31 h"))
        got = data.records(self.d, NOW)
        self.assertEqual([(r["post"], r["line"], r["missing"], r["review"]) for r in got["due"]],
                         [("u400", 8, "metrics_72h", "read at 31 h"), ("u91", 7, "review", None), ("u72", 5, "metrics_72h", None),
                          ("u71", 4, "metrics_24h", None), ("u24", 2, "metrics_24h", None)])
        self.assertEqual(got["bad"], [])

    def test_due_with_only_the_day_never_calls_a_post_due_early(self):
        day = datetime.datetime(2026, 1, 1).astimezone()
        self.rows("reddit/accounts/me", {"text": "hi", "posted_at": "2026-01-01"})
        for hours, n in ((47, 0), (48, 1)):
            self.assertEqual(len(data.records(self.d, day + datetime.timedelta(hours=hours))["due"]), n, hours)

    def test_unreadable_records_are_named_and_the_rest_still_read(self):
        self.rows("xiaohongshu", "{broken", "[]", {"dir": "a"}, {"dir": "b", "posted_at": "yesterday"}, {"dir": "c", "posted_at": "2025-12-01T10:00:00"},
                  "", {"dir": "d", "posted_at": "2025-12-01T10:00:00Z"})
        self.rows("youtube", {"date": "2025-12-01", "title": "t"}, "{broken")
        got = data.records(self.d, NOW)
        self.assertEqual([(r["file"], r["line"]) for r in got["bad"]], [*(("xiaohongshu/posts.jsonl", n) for n in range(1, 6)), ("youtube/posts.jsonl", 2)])
        self.assertEqual([r["post"] for r in got["due"]], ["d"])
        self.assertEqual(data.records(self.d, NOW, "youtube")["bad"], [{"file": "youtube/posts.jsonl", "line": 2, "why": got["bad"][-1]["why"]}])

    def test_odd_but_real_text_and_times_break_nothing(self):
        self.rows("x/accounts/me", json.dumps({"url": "a", "text": "one\u2028two\u0085", "posted_at": "2025-12-01T10:00:00Z"}, ensure_ascii=False),
                  {"url": "b", "posted_at": "9999-12-31"}, {"url": "c", "posted_at": "2027-01-01T00:00:00Z"})
        with (self.d / "x/accounts/me/posts.jsonl").open("ab") as f:
            f.write(b'{"text": "\xff"}\n')
        self.rows("x/trend/a", "not a record")
        got = data.records(self.d, NOW)
        self.assertEqual(([r["post"] for r in got["due"]], [r["line"] for r in got["bad"]]), (["a"], [2, 3, 4]))

    def test_due_takes_only_a_folder_name(self):
        self.rows("x/accounts/me", "{broken")
        for wrong in ("..", "X", "x/accounts", ""):
            r = subprocess.run([sys.executable, ROOT / "tools/data.py", "due", "--only", wrong], capture_output=True, text=True,
                               env={**os.environ, "SOCIAL_POST_DATA": str(self.d)})
            self.assertEqual((r.returncode, r.stdout), (1, ""), wrong)

    def test_save_names_unreadable_records_and_saves_them_anyway(self):
        self.rows("x/accounts/me", "{broken")
        r = subprocess.run([sys.executable, ROOT / "tools/data.py", "save", "--only", "x", "-m", "chore: x"], capture_output=True, text=True,
                           env={**os.environ, "SOCIAL_POST_DATA": str(self.d)})
        out = json.loads(r.stdout)
        self.assertEqual((r.returncode, out["committed"], out["bad"][0]["line"]), (0, True, 1))

    def test_failed_commit_raises(self):
        (self.d / "x").mkdir(parents=True)
        (self.d / "x" / "posts.jsonl").write_text("{}\n")
        hooks = self.tmp / "hooks"
        hooks.mkdir()
        (hooks / "pre-commit").write_text("#!/bin/sh\nexit 1\n")
        (hooks / "pre-commit").chmod(0o755)
        git(self.tmp, "init", "-q", str(self.d))
        git(self.d, "config", "core.hooksPath", str(hooks))
        with self.assertRaises(RuntimeError):
            data.save(self.d, "chore: log post")

    def test_save_only_one_platform_leaves_the_rest_alone(self):
        for f in ("xiaohongshu/ideas.md", "youtube/notes.md", "x/posts.jsonl"):
            (self.d / f).parent.mkdir(parents=True, exist_ok=True)
            (self.d / f).write_text("1\n")
        data.git(self.d.parent, "init", "-q", str(self.d))
        data.git(self.d, "add", "x")
        self.assertTrue(data.save(self.d, "chore: ideas", "xiaohongshu")["committed"])
        self.assertEqual(data.git(self.d, "show", "--name-only", "--format=").stdout.split(), ["xiaohongshu/ideas.md"])
        self.assertIn("A  x/posts.jsonl", data.git(self.d, "status", "--short").stdout)
        self.assertFalse(data.save(self.d, "chore: noop", "xiaohongshu")["committed"])
        for wrong in ("xiaohongsu", "Xiaohongshu", "", ".", "*", "x/a"):
            with self.subTest(wrong), self.assertRaises(RuntimeError):
                data.save(self.d, "chore: typo", wrong)

    def test_another_save_commits_our_files_first(self):
        """git's words when ours are already committed; the last two appear when other folders still have unsaved files."""
        for said in ("nothing to commit, working tree clean", "nothing added to commit but untracked files present", "no changes added to commit"):
            with self.subTest(said), unittest.mock.patch.object(data, "commit", side_effect=[(False, said), (False, "")]):
                self.assertFalse(data.save(self.d, "chore: x")["committed"])

    def test_saves_at_the_same_time_keep_everything_apart(self):
        names = [f"p{i}" for i in range(6)]
        for n in names:
            (self.d / n).mkdir(parents=True)
            (self.d / n / "a.md").write_text(n)
        data.git(self.d.parent, "init", "-q", str(self.d))
        runs = [subprocess.Popen([sys.executable, ROOT / "tools/data.py", "save", "--only", n, "-m", f"chore: {n}"],
                                 env={**os.environ, "SOCIAL_POST_DATA": str(self.d)}, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for n in names]
        for r in runs:
            out, err = r.communicate(timeout=60)
            self.assertEqual(r.returncode, 0, err)
            self.assertTrue(json.loads(out)["committed"])
        log = data.git(self.d, "log", "--name-only", "--format=>%s").stdout.split("\n")
        got = {line[1:]: log[i + 2] for i, line in enumerate(log) if line.startswith(">")}
        self.assertEqual(got, {f"chore: {n}": f"{n}/a.md" for n in names})


if __name__ == "__main__":
    unittest.main()
