"""小红书两个脚本的测试：shoot 要真 Chrome；to-photos 只对着假的"照片"跑，绝不碰用户的图库。"""
import json
import os
import shutil
import signal
import struct
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "social-xiaohongshu-post" / "scripts"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PAGE = """<!doctype html><meta charset="utf-8"><style>
body{{margin:0}} .p{{position:relative;width:1080px;height:1440px;overflow:hidden;font-family:"Noto Sans SC"}}</style>{}"""
RED, BLUE = (3, 0, 0), (0, 0, 3)


def png_size(path):
    return struct.unpack(">II", path.read_bytes()[16:24])


def colour(path, x, y, *seek):
    """一个点的颜色，粗分成 0～3 档：视频和 JPEG 的颜色不精确。"""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", *seek, "-i", path, "-vf", f"crop=2:2:{x}:{y},scale=1:1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return tuple(round(c / 85) for c in raw[-3:])


@unittest.skipUnless(CHROME.exists() and shutil.which("node") and shutil.which("ffmpeg"), "要 Chrome、node 和 ffmpeg")
class Shoot(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.out = self.d / "out"

    def shoot(self, body, *args):
        page = self.d / "页.html"
        page.write_text(PAGE.format(body))
        r = subprocess.run([SCRIPTS / "shoot", page, "-o", self.out, *args], capture_output=True, text=True, timeout=90)
        return r, {p["id"]: p for p in map(json.loads, filter(None, r.stdout.splitlines()))}

    def test_each_page_becomes_its_own_picture_with_its_text(self):
        r, pages = self.shoot('<div class="p" id="1-封面" style="background:#f00"><h1>负责＝活都我干了</h1></div>'
                              '<div class="p" id="2-对照" style="background:#00f">第二张</div>')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(png_size(self.out / "1-封面.png"), (2160, 2880))
        self.assertEqual([colour(self.out / f"{n}.png", 1000, 2000) for n in ("1-封面", "2-对照")], [RED, BLUE])
        self.assertEqual([pages["1-封面"]["text"], pages["2-对照"]["text"]], ["负责＝活都我干了", "第二张"])
        self.assertEqual(pages["1-封面"]["cut"], [])
        self.assertEqual(pages["1-封面"]["fonts"], ["Noto Sans SC"])

    def test_reports_text_outside_the_page_or_cut_by_its_box(self):
        _, pages = self.shoot('<div class="p" id="a"><p style="position:absolute;top:1430px">掉出页面</p>'
                              '<div style="width:200px;height:40px;overflow:hidden;font-size:40px;line-height:60px">装不下的一长句话</div>'
                              '<p>好好的一句</p></div>')
        self.assertEqual(sorted(pages["a"]["cut"]), sorted(["掉出页面", "装不下的一长句话"]))

    def test_reports_the_font_actually_used(self):
        _, pages = self.shoot('<div class="p" id="a" style="font-family:PingFang SC">苹方</div>')
        self.assertEqual(pages["a"]["fonts"], ["PingFang SC"])

    def test_refuses_and_leaves_nothing(self):
        for body, word in (('<div class="p" id="a" style="height:900px">矮</div>', "1080×1440"), ("<div>没有页</div>", 'class="p"'),
                           ('<div class="p" id="a">x<img src="涨薪100%.png"></div>', "涨薪100%"),
                           ('<div class="p" id="a">x</div><script>undefinedCall()</script>', "undefinedCall"),
                           ('<div class="p" id="a">x</div><div class="p" id="a">y</div>', "重复")):
            with self.subTest(word):
                r, _ = self.shoot(body)
                self.assertEqual(r.returncode, 1)
                self.assertIn(word, r.stderr)
                self.assertFalse(self.out.exists() and any(self.out.iterdir()))

    def test_picture_is_the_last_moment_of_the_video_and_never_pairs_with_an_old_one(self):
        body = ('<div class="p" id="3-动图" data-seconds="0.5"><b id="n">0</b></div><script>function draw(t,id){n.textContent=t.toFixed(2);'
                'document.getElementById(id).style.background=t<.45?"#f00":"#00f"}</script>')
        r, pages = self.shoot(body, "--video")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(pages["3-动图"]["text"], "0.50")
        clip = self.out / "3-动图.mp4"
        probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_frames", "-show_entries",
                                "stream=width,height,nb_read_frames", "-of", "csv=p=0", clip], capture_output=True, text=True).stdout.strip()
        self.assertEqual(probe, "1080,1440,16")
        self.assertEqual(colour(clip, 500, 900, "-t", "0.03"), RED)
        self.assertEqual(colour(clip, 500, 900), BLUE)
        self.assertEqual(colour(self.out / "3-动图.png", 1000, 1800), BLUE)
        (self.out / "3-动图.MOV").write_bytes(b"not ours")
        r, pages = self.shoot(body)
        self.assertFalse(clip.exists(), "改了图没重录，旧视频不能留着配新图")
        self.assertTrue((self.out / "3-动图.MOV").exists(), "不是 shoot 录的不删")
        self.assertIn("3-动图.MOV", r.stderr)
        self.assertNotIn("video", pages["3-动图"])

    def test_nothing_is_left_running_after_an_interrupt(self):
        page = self.d / "页.html"
        page.write_text(PAGE.format('<div class="p" id="a">x</div><script>while(true);</script>'))
        for sig in (signal.SIGTERM, signal.SIGHUP):
            with self.subTest(sig):
                run = subprocess.Popen([SCRIPTS / "shoot", page, "-o", self.out], env={**os.environ, "TMPDIR": str(self.d)},
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.assertTrue(self.wait_for(lambda: self.chromes() > 2))
                run.send_signal(sig)
                self.assertEqual(run.wait(20), 1)
                self.assertTrue(self.wait_for(lambda: self.chromes() == 0))
                self.assertEqual(list(self.d.glob("shoot-*")), [])

    def chromes(self):
        """只数这条测试自己起的 Chrome。"""
        return subprocess.run(["ps", "-axo", "command="], capture_output=True, text=True).stdout.count(f"--user-data-dir={self.d}")

    def wait_for(self, done):
        end = time.monotonic() + 20
        while time.monotonic() < end:
            if done():
                return True
            time.sleep(0.1)
        return False

    def test_preview_makes_one_picture(self):
        self.shoot('<div class="p" id="1-封面">封面</div><div class="p" id="2-对照">对照</div>')
        text = self.d / "正文.txt"
        text.write_text("第一行\n第二行 <b>不是标签</b>")
        pics = [self.out / "1-封面.png", self.out / "2-对照.png"]
        for extra in ([], ["--title", "标题", "--body", text]):
            r = subprocess.run([SCRIPTS / "shoot", "--preview", *pics, *extra, "-o", self.d / "看.png"], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertGreater(png_size(self.d / "看.png")[0], 700)


# 造一张带拍摄位置和城市名的图
LOCATED = """import Foundation
import ImageIO
let a = CommandLine.arguments
let out = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[2]) as CFURL, a[3] as CFString, 1, nil)!
CGImageDestinationAddImageFromSource(out, CGImageSourceCreateWithURL(URL(fileURLWithPath: a[1]) as CFURL, nil)!, 0, [
  kCGImagePropertyGPSDictionary: a[4] == "code" ? kCFNull! as Any : [kCGImagePropertyGPSLatitude: 1.23, kCGImagePropertyGPSLatitudeRef: "N",
                                  kCGImagePropertyGPSLongitude: 4.56, kCGImagePropertyGPSLongitudeRef: "E"],
  kCGImagePropertyIPTCDictionary: a[4] == "code" ? [kCGImagePropertyIPTCCountryPrimaryLocationCode: "CHN"] : [kCGImagePropertyIPTCCity: "Shanghai"]] as CFDictionary)
exit(CGImageDestinationFinalize(out) ? 0 : 1)
"""
# 打出图里所有的附加信息
SHOW = """import Foundation
import ImageIO
for f in CommandLine.arguments.dropFirst() {
  let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: f) as CFURL, nil)!
  print(CGImageSourceCopyPropertiesAtIndex(s, 0, nil)!, CGImageSourceCopyMetadataAtIndex(s, 0, nil).map { "\\($0)" } ?? "")
}
"""
# 假的 osascript：记下被调用，把要导入的文件留一份，按 PHOTOS 决定怎么回答
FAKE = """#!/bin/sh
echo call >> "$LOG/calls"
case "$2" in
  *"exists album"*) [ "$PHOTOS" = taken ] && echo true || echo false ;;
  *) [ "$PHOTOS" = broken ] && { echo "import failed" >&2; exit 1; }
     shift 3; for f in "$@"; do cp "$f" "$LOG/"; case "$f" in *.MOV) ;; *) basename "$f" ;; esac; done ;;
esac
"""


@unittest.skipUnless(shutil.which("swift") and shutil.which("ffmpeg"), "要 swift 和 ffmpeg")
class ToPhotos(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.log = self.d / "log"
        self.log.mkdir()
        fake = self.d / "bin" / "osascript"
        fake.parent.mkdir()
        fake.write_text(FAKE)
        fake.chmod(0o755)
        self.env = {**os.environ, "OSASCRIPT": str(fake), "LOG": str(self.log)}
        # 先证明脚本真的走假的（"相簿已经有了"只有假的会这么答），否则后面的测试会往真图库里导
        probe = self.d / "probe.png"
        probe.write_bytes(b"not a picture")
        r = self.run_it(probe, photos="taken")
        self.assertIn("已经有了", r.stderr)
        self.assertEqual((self.log / "calls").read_text(), "call\n")
        (self.log / "calls").unlink()

    def run_it(self, *pictures, photos="empty"):
        return subprocess.run([SCRIPTS / "to-photos", "测试", *pictures], capture_output=True, text=True, timeout=120, env={**self.env, "PHOTOS": photos})

    def swift(self, code, *args):
        (self.d / "x.swift").write_text(code)
        return subprocess.run(["swift", "-suppress-warnings", self.d / "x.swift", *args], capture_output=True, text=True, check=True, timeout=120).stdout

    def picture(self, name, kind="public.jpeg", place="all"):
        plain = self.d / "plain.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=64x64", "-frames:v", "1", plain], check=True)
        self.swift(LOCATED, plain, self.d / name, kind, place)
        return self.d / name

    def test_location_is_gone_from_every_format_and_from_live_pictures(self):
        pictures = [self.picture("1-a.jpg"), self.picture("2-b.heic", "public.heic"), self.picture("3-c.png", "public.png"), self.picture("4-d.jpg"), self.picture("5-e.jpg", place="code")]
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=64x64:d=0.5:r=30", "-pix_fmt", "yuv420p", self.d / "4-d.mp4"], check=True)
        self.assertIn("Shanghai", self.swift(SHOW, pictures[1]))
        self.assertIn("CHN", self.swift(SHOW, pictures[4]))
        r = self.run_it(*pictures)
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout)
        self.assertEqual(sorted(got["location_removed"]), ["1-a.jpg", "2-b.heic", "3-c.png", "4-d.jpg", "5-e.jpg"])
        self.assertEqual(got["live"], ["4-d"])
        sent = sorted(p for p in self.log.iterdir() if p.suffix.lower() in (".jpg", ".heic", ".png"))
        self.assertEqual(len(sent), 5)
        seen = self.swift(SHOW, *sent)
        for trace in ("GPS", "Latitude", "Shanghai", "CHN"):
            self.assertNotIn(trace, seen)
        tags = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags", self.log / "4-d.MOV"], capture_output=True, text=True).stdout
        self.assertIn(tags.split("content.identifier=")[1].split()[0], self.swift(SHOW, self.log / "4-d.JPG"))

    def test_stops_before_touching_photos_or_an_album_that_exists(self):
        r = self.run_it("/没有/这张.png")
        self.assertEqual(r.returncode, 1)
        self.assertIn("没有这张图", r.stderr)
        self.assertFalse((self.log / "calls").exists())
        r = self.run_it(self.picture("1-a.jpg"), photos="taken")
        self.assertEqual(r.returncode, 1)
        self.assertEqual((self.log / "calls").read_text(), "call\n")

    def test_a_failed_import_says_the_album_may_be_incomplete(self):
        r = self.run_it(self.picture("1-a.jpg"), photos="broken")
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("可能不全", r.stderr)


if __name__ == "__main__":
    unittest.main()
