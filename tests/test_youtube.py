import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import unittest.mock
import wave
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "social-youtube/scripts"
sys.path.insert(0, str(SCRIPTS))

import common  # noqa: E402
import cut  # noqa: E402
import data  # noqa: E402  (tools/data.py, through common)
import record  # noqa: E402
import say  # noqa: E402


class Fixture(unittest.TestCase):
    """Data, config and cache in a temporary folder; two voices, one video."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        env = unittest.mock.patch.dict(os.environ, {
            "SOCIAL_POST_DATA": str(self.tmp / "data"), "XDG_CONFIG_HOME": str(self.tmp / "config"), "XDG_CACHE_HOME": str(self.tmp / "cache"),
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_GLOBAL": "/dev/null"})
        env.start()
        self.addCleanup(env.stop)
        ref = self.tmp / "data/youtube/voices/me/ref.wav"
        ref.parent.mkdir(parents=True)
        ref.write_bytes(b"my voice")
        self.voices({"me": {"engine": "clone", "ref": "me/ref.wav"}, "ai": {"engine": "kokoro", "voice": "am_michael", "speed": 1.08}})
        self.video = self.make("003-a", [{"id": "hi", "scene": "a", "say": "Hello."}, {"id": "bye", "scene": "b", "say": "Bye."}])

    def voices(self, v):
        p = self.tmp / "config/social-post/youtube/voices.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(v))

    def make(self, name, lines, **more):
        d = self.tmp / "data/youtube" / name
        d.mkdir(parents=True)
        (d / "lines.json").write_text(json.dumps({"voice": "me", "lines": lines} | more))
        return d


class Voices(Fixture):
    def clips(self, voice=None):
        s = common.script(self.video, voice)
        return [common.clip(self.video, s["voice"], x["say"]) for x in s["lines"]]

    def test_switching_voice_and_back_finds_the_same_clips(self):
        mine, ai = self.clips(), self.clips("ai")
        self.assertFalse(set(mine) & set(ai))
        self.assertEqual(self.clips(), mine)

    def test_a_note_or_a_moved_recording_does_not_make_old_clips_useless(self):
        mine = self.clips()
        new = self.tmp / "data/youtube/voices/moved.wav"
        shutil.move(self.tmp / "data/youtube/voices/me/ref.wav", new)
        self.voices({"me": {"engine": "clone", "ref": "moved.wav", "note": "quiet room"}})
        self.assertEqual(self.clips(), mine)

    def test_a_new_recording_or_other_words_need_a_new_clip(self):
        mine = self.clips()
        (self.tmp / "data/youtube/voices/me/ref.wav").write_bytes(b"recorded again")
        self.assertFalse(set(self.clips()) & set(mine))

    def test_each_video_keeps_its_own_voice(self):
        other = self.make("004-b", [{"id": "a", "scene": "a", "say": "x"}], voice="ai")
        self.assertEqual([common.script(v)["voice"] for v in (self.video, other)], ["me", "ai"])
        common.script(self.video, "ai")  # a try
        self.assertEqual(json.loads((self.video / "lines.json").read_text())["voice"], "me")

    def test_only_lines_without_a_clip_are_said(self):
        said = []

        def speak(text, to):
            said.append(text)
            with wave.open(str(to), "wb") as w:
                w.setparams((1, 2, common.RATE, 0, "NONE", ""))
                w.writeframes(b"\0\0" * common.RATE)
        ear = types.SimpleNamespace(transcribe=lambda *a, **k: {"text": "Hello."})
        with unittest.mock.patch.object(say, "speaker", lambda cfg: speak), unittest.mock.patch.dict(sys.modules, mlx_whisper=ear), unittest.mock.patch("builtins.print"):
            for args, want in (([], ["Hello.", "Bye."]), ([], []), (["--voice", "ai"], ["Hello.", "Bye."]), ([], []), (["--redo", "bye"], ["Bye."])):
                said.clear()
                self.assertEqual(say.main([str(self.video), *args]), 0)
                self.assertEqual(said, want, args)

    def test_unusable_lines_are_refused_by_name(self):
        for lines, says in ([{"scene": "a", "say": "x"}], "id"), ([{"id": "a", "scene": "a", "say": "x"}] * 2, "'a'"), ([], "no lines"):
            (self.video / "lines.json").write_text(json.dumps({"voice": "me", "lines": lines}))
            with self.assertRaisesRegex(SystemExit, says):
                common.script(self.video)
        (self.video / "lines.json").write_text(json.dumps({"voice": "nobody", "lines": [{"id": "a", "scene": "a", "say": "x"}]}))
        with self.assertRaisesRegex(SystemExit, "nobody.*ai, me"):
            common.script(self.video)

    def test_sound_and_film_files_never_reach_git(self):
        for f in ("003-a/voice/me/x.wav", "003-a/voice/me/x.txt", "003-a/final.mp4", "voices/me/ref.wav", "003-a/film/me.mov", "003-a/film/b.webm"):
            p = self.tmp / "data/youtube" / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"x")
        data.save(self.tmp / "data", "chore: t")
        files = data.git(self.tmp / "data", "ls-files").stdout.split()
        self.assertEqual(sorted(files), ["youtube/003-a/lines.json"])


class Timeline(Fixture):
    def test_lines_are_found_by_id_after_one_is_put_in_between(self):
        script = common.script(self.video)
        rows, total = cut.timeline(script, [1.0, 2.0])
        self.assertEqual([(r["id"], r["a"], r["b"]) for r in rows], [("hi", 0.4, 1.4), ("bye", 2.1, 4.1)])
        self.assertEqual(total, 6.1)
        script["lines"].insert(1, {"id": "new", "scene": "a", "say": "New.", "gap": 0.1})
        rows, _ = cut.timeline(script, [1.0, 1.0, 2.0])
        self.assertEqual({r["id"]: r["a"] for r in rows}, {"hi": 0.4, "new": 1.5, "bye": 3.2})

    def test_captions_show_what_is_written_not_what_is_said(self):
        s = {"gap": 0.4, "scene_gap": 0.7, "tail": 1, "lines": [{"id": "a", "scene": "a", "say": "A G B", "show": "agb"}]}
        self.assertEqual(cut.srt(cut.timeline(s, [1.0])[0]), "1\n00:00:00,400 --> 00:00:01,400\nagb\n")

    def test_a_sound_for_a_line_that_is_gone_is_refused(self):
        with self.assertRaisesRegex(SystemExit, "gone"):
            cut.check_sounds([["gone", 0, "pop", 0.2]], [{"id": "hi", "a": 0.4, "b": 1}])
        with self.assertRaisesRegex(SystemExit, "boom"):
            cut.check_sounds([["hi", 0, "boom", 0.2]], [{"id": "hi", "a": 0.4, "b": 1}])


class Cutting(Fixture):
    def test_every_run_has_its_own_folder_even_for_folders_with_the_same_name(self):
        other = self.tmp / "elsewhere/003-a"
        other.mkdir(parents=True)
        dirs = {common.run_dir(self.video), common.run_dir(self.video), common.run_dir(other)}
        self.assertEqual(len(dirs), 3)

    def run_cut(self, *args):
        with unittest.mock.patch("sys.stderr"):
            return cut.main([str(self.video), *args])

    def test_a_try_never_replaces_the_film(self):
        for args in (["--voice", "ai"], ["--to", "5"], ["--to", "0", "--out", "x.mp4"], ["--to", "1", "--out", str(self.video / "final.mp4")]):
            with self.assertRaises(SystemExit):
                self.run_cut(*args)

    def test_a_part_that_could_not_be_drawn_stops_the_film(self):
        for x in common.script(self.video)["lines"]:
            p = common.clip(self.video, "me", x["say"])
            p.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(p), "wb") as w:
                w.setparams((1, 2, common.RATE, 0, "NONE", ""))
                w.writeframes(b"\0\0" * common.RATE)
        (self.video / "film").mkdir()
        (self.video / "film/film.html").write_text("")
        (self.video / "final.mp4").write_text("the approved one")
        node = self.tmp / "bin/node"  # draws three of the four parts
        node.parent.mkdir()
        node.write_text('#!/bin/sh\n[ "$5" != part2.mp4 ]\n')
        node.chmod(0o755)
        with unittest.mock.patch.dict(os.environ, {"PATH": f"{node.parent}:{os.environ['PATH']}"}), unittest.mock.patch.object(cut, "terminal"), \
                unittest.mock.patch.object(cut, "mix"):
            self.assertEqual(self.run_cut(), 1)
        self.assertEqual((self.video / "final.mp4").read_text(), "the approved one")

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
    def test_a_film_that_came_out_short_is_not_accepted(self):
        f = self.tmp / "short.mp4"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=64x36:r=30:d=1", f], check=True)
        with self.assertRaisesRegex(SystemExit, "1.0.*3"):
            cut.deliver(f, self.tmp / "final.mp4", 3.0)
        self.assertFalse((self.tmp / "final.mp4").exists())
        (self.tmp / "final.mp4").write_text("the approved one")
        with self.assertRaises(SystemExit):
            cut.deliver(f, self.tmp / "final.mp4", 3.0)
        self.assertEqual((self.tmp / "final.mp4").read_text(), "the approved one")
        cut.deliver(f, self.tmp / "final.mp4", 1.0)
        self.assertGreater((self.tmp / "final.mp4").stat().st_size, 100)


class Record(Fixture):
    def setUp(self):
        super().setUp()
        self.history = self.tmp / "home/.bash_history"
        self.history.parent.mkdir()
        self.history.write_text("".join(f"echo secret{i}\n" for i in range(900)))
        home = unittest.mock.patch.dict(os.environ, {"HOME": str(self.history.parent)})
        home.start()
        self.addCleanup(home.stop)

    def test_the_owners_command_history_is_neither_read_nor_changed(self):
        before = self.history.read_text()
        code, said = self.run_record("--type", "echo 'wow!echo'; false")
        self.assertEqual((code, said["exit_code"]), (0, 1))
        self.assertEqual(self.history.read_text(), before)
        self.assertNotIn("secret", self.out.read_text())

    def test_a_command_that_closes_the_shell_is_a_take(self):
        code, said = self.run_record("--type", "echo bye; exit 3")
        self.assertEqual((code, said["exit_code"], said["finished"]), (0, 3, True))

    def test_the_user_name_is_seen_where_a_long_command_wraps(self):
        name = record.getpass.getuser()
        code, said = self.run_record("--type", "echo " + "x" * (91 - len(name)) + " " + name)
        self.assertEqual(code, 0)
        self.assertGreaterEqual(len(said["private"]), 2, said)

    def run_record(self, *args):
        self.out = self.tmp / "take.json"
        r = subprocess.run([sys.executable, SCRIPTS / "record.py", self.out, *args], capture_output=True, text=True)
        return r.returncode, json.loads(r.stdout) if r.stdout.startswith("{") else r.stderr

    def test_the_take_says_where_it_came_from(self):
        code, said = self.run_record("--type", "echo 42; false", "--cwd", str(self.tmp))
        take = json.loads(self.out.read_text())
        self.assertEqual((code, said["exit_code"], take["exit_code"], take["command"]), (0, 1, 1, "echo 42; false"))
        self.assertIn("42", "".join(e[1] for e in take["events"]))
        self.assertTrue(take["recorded_at"] and take["cwd"])

    def test_a_bad_take_leaves_the_good_one_alone(self):
        self.assertEqual(self.run_record("--type", "echo good")[0], 0)
        good = self.out.read_text()
        for args in (["--type", "sleep 9", "--max", "1.5"], ["--type", "cd /\necho half"], ["--type", "ls", "--cwd", "/no/such"],
                     ["--seconds", "1", "--", "/no/such"]):
            self.assertNotEqual(self.run_record(*args)[0], 0, args)
            self.assertEqual(self.out.read_text(), good, args)

    def test_the_home_folder_is_seen_behind_a_terminal_link(self):
        for end in ("\x07", "\x1b\\"):
            home = str(Path.home())
            text = f"\x1b]8;;http://a{end}link\n{home}/x\n\x1b]133;D;0\x07"
            self.assertEqual(record.private([[1.5, text[:9]], [2.5, text[9:]]]), [[2.5, f"{home}/x"]])
        self.assertEqual(record.private([[0, "nothing here\n"]]), [])


class Saving(Fixture):
    def test_other_platforms_are_saved_as_before(self):
        for f in ("x/trend/a/clip.mp4", "x/write/voices/mine.md"):
            p = self.tmp / "data" / f
            p.parent.mkdir(parents=True)
            p.write_text("x")
        data.save(self.tmp / "data", "chore: t")
        self.assertEqual([x for x in data.git(self.tmp / "data", "ls-files").stdout.split() if x.startswith("x/")], ["x/trend/a/clip.mp4", "x/write/voices/mine.md"])

    def test_a_save_that_meets_another_waits_for_it(self):
        d = self.tmp / "data"
        data.save(d, "chore: first")
        (d / "new.md").write_text("x")
        lock = d / ".git/index.lock"
        lock.touch()
        threading.Timer(0.6, lock.unlink).start()
        self.assertTrue(data.save(d, "chore: second")["committed"])

    def test_a_save_that_cannot_get_through_says_so(self):
        d = self.tmp / "data"
        data.save(d, "chore: first")
        (d / "new.md").write_text("x")
        (d / ".git/index.lock").touch()
        with unittest.mock.patch.object(data, "WAIT_S", 0.3), self.assertRaisesRegex(RuntimeError, "index.lock"):
            data.save(d, "chore: second")


# Run by uv with numpy. 0-4 s a moving block, 4-6 s an empty dark scene, 6-14 s letters that only come closer slowly, as parts.js
# shows them; sound for the first 4 s of 10, though the picture lasts 14.
WATCH = """
import json, pathlib, subprocess, sys
import numpy as np
import watch
f = pathlib.Path(sys.argv[1])
def cover(n, a, b):  # how much of each pixel lies between a and b
    x = np.arange(n)
    return np.clip(np.minimum(x + 1, b) - np.maximum(x, a), 0, 1)
def frame(t):
    p = np.full((540, 960), 18.)
    if t < 4:
        p += 230 * np.outer(cover(540, 200, 300), cover(960, t * 200, t * 200 + 100))
    elif t >= 6:
        k = 1 + .045 * (t - 6) / 8
        at = lambda v, c: (v - c) * k + c
        for row in range(4):
            for i in range(30):
                x, y = 80 + i * 27, 90 + row * 100
                p += 230 * np.outer(cover(540, at(y, 243), at(y + 60 - 9 * (i % 3), 243)), cover(960, at(x, 441.6), at(x + 9, 441.6)))
    return p.astype(np.uint8).tobytes()
ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "960x540", "-r", "8", "-i", "-", "-f", "lavfi", "-i",
                       "sine=440:d=4,apad=whole_dur=10", "-pix_fmt", "yuv420p", f], stdin=subprocess.PIPE)
for i in range(14 * 8):
    ff.stdin.write(frame(i / 8))
ff.stdin.close()
assert ff.wait() == 0
short = f.with_name("short.mp4")
subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:d=3", "-f", "lavfi", "-i", "sine=440:d=6", short], check=True)
print(json.dumps(watch.look(f, 14) | watch.listen(f, 14) | {"no_picture": watch.look(short, 6)["empty"]}))
"""


@unittest.skipUnless(shutil.which("uv") and shutil.which("ffmpeg"), "needs uv and ffmpeg")
class Watch(Fixture):
    def near(self, seen, want):
        self.assertEqual(len(seen), len(want), seen)
        for x, y in zip(sum(seen, []), sum(want, [])):
            self.assertAlmostEqual(x, y, delta=0.6, msg=seen)

    def test_faults_in_pictures_of_our_own_kind_are_found(self):
        # Only the measuring part: the words need several GB of speech models.
        r = subprocess.run(["uv", "run", "--no-project", "--with", "numpy", "python", "-c", WATCH, self.tmp / "bad.mp4"], capture_output=True, text=True, cwd=SCRIPTS)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        seen = json.loads(r.stdout)
        self.near(seen["empty"], [[4, 6]])
        self.near(seen["still"], [[6, 14]])
        self.near(seen["silent"], [[4, 14]])
        self.near(seen["no_picture"], [[3, 6]])


if __name__ == "__main__":
    unittest.main()
