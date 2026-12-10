import importlib.util
import json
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
lib = load("social-x/scripts/validate_library.py")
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


class Library(unittest.TestCase):
    def test_reports_missing_fields_and_duplicates(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            f.write(json.dumps({"id": "a"}) + "\n" + json.dumps({"id": "a"}) + "\n")
        problems = lib.validate(Path(f.name))
        self.assertTrue(any("missing" in p for p in problems))
        self.assertTrue(any("duplicate" in p for p in problems))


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
        self.remote = self.tmp / "remote.git"
        git(self.tmp, "init", "--bare", "-q", str(self.remote))
        self.d = self.tmp / "data"
        self.d.mkdir()
        git(self.d, "init", "-q", "-b", "main")
        for k in ("user.name", "user.email"):
            git(self.d, "config", k, "t")
        git(self.d, "config", "core.hooksPath", "/dev/null")
        git(self.d, "remote", "add", "origin", str(self.remote))
        (self.d / "x").mkdir()
        (self.d / "x" / "posts.jsonl").write_text("{}\n")
        git(self.d, "add", "-A")
        git(self.d, "commit", "-q", "-m", "init")
        git(self.d, "push", "-q", "-u", "origin", "main")

    def test_dir_honours_env(self):
        with unittest.mock.patch.dict("os.environ", {"SOCIAL_POST_DATA": str(self.d)}):
            self.assertEqual(data.data_dir(), self.d)
        with unittest.mock.patch.dict("os.environ", {"XDG_DATA_HOME": "/xdg"}, clear=True):
            self.assertEqual(data.data_dir(), Path("/xdg/social-post"))

    def test_save_commits_and_pushes_then_reports_nothing(self):
        (self.d / "x" / "posts.jsonl").write_text("{}\n{}\n")
        self.assertEqual(data.save(self.d, "chore: log post"), {"data": str(self.d), "committed": True, "push": "ok"})
        self.assertEqual(data.save(self.d, "chore: noop")["push"], "nothing")

    def test_failed_push_keeps_commit_and_next_save_pushes_it(self):
        git(self.d, "remote", "set-url", "origin", str(self.tmp / "missing.git"))
        (self.d / "x" / "posts.jsonl").write_text("{}\n{}\n")
        self.assertEqual(data.save(self.d, "chore: log post")["push"], "failed")
        git(self.d, "remote", "set-url", "origin", str(self.remote))
        self.assertEqual(data.save(self.d, "chore: retry")["push"], "ok")


if __name__ == "__main__":
    unittest.main()
