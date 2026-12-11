import importlib.util
import subprocess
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


if __name__ == "__main__":
    unittest.main()
