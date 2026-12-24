#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["pillow", "numpy", "mlx-whisper==0.4.3", "torch==2.15.0"]
# ///
"""Watch a video for someone without a player: pictures with their time, the words, and what a viewer would notice as broken.

  watch.py FILE OUTDIR [--every S]    default: about 40 pictures over the whole video, at most one a second

Writes OUTDIR/s01.jpg, s02.jpg ... (2 x 4 pictures each, the time above each) and OUTDIR/words.txt (from-to, words; empty when
there is no speech). The words come from speech recognition: names may be wrong, and it can invent words over silence.
Prints one JSON line: seconds, width, height, fps, sheets, and [[from, to], ...] in seconds for
  empty   the picture is one flat colour, any colour, for 0.5 s or more, or has ended before the sound
  still   nothing changes for 3 s or more; a slow camera move over one picture counts as still, and so may a few letters being typed
  silent  no sound for 2 s or more
and lufs, peak_db (null when there is no sound at all). Times are right to within a second.
Facts only: which of them matter is the caller's decision. Movement and sound quality cannot be judged from these.
Exit codes: 0 watched, 1 the file could not be read, or it has no picture.
"""
import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LOOKS_PER_S, W, H = 4, 480, 270
FLAT = 12  # grey levels of 255: the spread of a flat picture
# The most a block may differ when nothing changed. Measured on two of our films, one second apart and softened: slow camera
# moves over real text stay under 6.1, real changes start at 11.9.
SAME = 9


def spans(flags: list[bool], least: float, end: float) -> list[list[float]]:
    out, start = [], None
    for i, on in enumerate([*flags, False]):
        if on and start is None:
            start = i
        elif not on and start is not None:
            if (i - start) / LOOKS_PER_S >= least:
                out.append([start / LOOKS_PER_S, round(min(i / LOOKS_PER_S, end), 2)])
            start = None
    return out


def moved_in(np, picture, k: float):
    """The picture as our slow camera move would show it k times larger."""
    y, x = np.mgrid[0:H, 0:W]
    y, x = (y - .45 * H) / k + .45 * H, (x - .46 * W) / k + .46 * W
    y0, x0 = np.clip(y.astype(int), 0, H - 2), np.clip(x.astype(int), 0, W - 2)
    fy, fx = y - y0, x - x0
    return (picture[y0, x0] * (1 - fy) + picture[y0 + 1, x0] * fy) * (1 - fx) + (picture[y0, x0 + 1] * (1 - fy) + picture[y0 + 1, x0 + 1] * fy) * fx


def soften(np, shots):
    """Letters shimmer when the camera moves; a 5 x 5 blur takes that out and leaves real changes."""
    for axis in (1, 2):
        shots = sum(np.roll(shots, k, axis) for k in range(-2, 3)) / 5
    return shots


def look(f: Path, end: float) -> dict:
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-an", "-vf", f"fps={LOOKS_PER_S}:round=up:start_time=0,scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    shots = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
    empty = [float(np.percentile(s, 99.95) - np.percentile(s, .05)) < FLAT for s in shots]

    soft = soften(np, shots)

    def differ(a, b):  # the block of 10 x 10 that changed most
        return float(np.abs(a - b).reshape(H // 10, 10, W // 10, 10).mean((1, 3)).max())
    same = []
    for i in range(len(shots) - LOOKS_PER_S):  # one second apart
        a, b = soft[i], soft[i + LOOKS_PER_S]
        same.append(not empty[i] and not empty[i + LOOKS_PER_S] and
                    any(differ(a if k == 1 else moved_in(np, a, k), b) < SAME for k in (1, 1.002, 1.004, 1.006, 1.009, 1.012, 1.015)))
    still = [any(same[max(0, i - LOOKS_PER_S):i + 1]) for i in range(len(shots))]
    gone = [[len(shots) / LOOKS_PER_S, round(end, 2)]] if end - len(shots) / LOOKS_PER_S > .5 else []
    return {"empty": spans(empty, .5, end) + gone, "still": spans(still, 3, end)}


def listen(f: Path, end: float) -> dict:
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", f], capture_output=True, text=True)
    heard = float(p.stdout.strip()) if re.fullmatch(r"[\d.]+\s*", p.stdout) else end  # the sound can be shorter than the picture
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-vn", "-af", "ebur128=peak=true,silencedetect=n=-50dB:d=2", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    last = log[log.rfind("Summary:"):]
    level = [float(re.search(rf"{x}:\s+(-?[\d.]+|-inf|nan)", last)[1]) for x in ("I", "Peak")]
    starts, ends = ([float(x) for x in re.findall(rf"silence_{x}: ?(-?[\d.]+)", log)] for x in ("start", "end"))
    silent = [[round(max(a, 0), 2), round(b, 2)] for a, b in zip(starts, ends + [heard] * (len(starts) - len(ends)))]
    if silent and heard - silent[-1][1] < .1:
        silent[-1][1] = round(end, 2)
    elif end - heard >= 2:
        silent.append([round(heard, 2), round(end, 2)])
    return {"silent": silent,
            "lufs": level[0] if math.isfinite(level[0]) and level[0] > -70 else None, "peak_db": level[1] if math.isfinite(level[1]) else None}


def sheets(f: Path, to: Path, end: float, every: float) -> int:
    from PIL import Image, ImageDraw, ImageFont
    font, n = ImageFont.load_default(30), 0
    with tempfile.TemporaryDirectory() as tmp:
        times = [every * i for i in range(int(end / every) + 1) if every * i < end - .05]
        subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-vf", f"fps=1/{every}:round=up:start_time=0,scale=800:-2", "-frames:v", str(len(times)), f"{tmp}/%04d.jpg"], check=True)
        shots = [Image.open(x) for x in sorted(Path(tmp).glob("*.jpg"))]
        for i in range(0, len(shots), 8):
            w, h = shots[0].size
            page = Image.new("RGB", (w * 2 + 6, (h + 40) * 4))
            draw = ImageDraw.Draw(page)
            for k, (shot, t) in enumerate(zip(shots[i:i + 8], times[i:i + 8])):
                x, y = k % 2 * (w + 6), k // 2 * (h + 40)
                page.paste(shot, (x, y + 40))
                draw.text((x + 8, y + 2), f"{int(t // 60)}:{t % 60:04.1f}", fill="yellow", font=font)
            n += 1
            page.save(to / f"s{n:02d}.jpg", quality=88)
    return n


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--every", type=float)
    a = ap.parse_args(argv)
    if a.every is not None and a.every <= 0:
        ap.error("--every must be more than 0")
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,avg_frame_rate", "-of", "json", a.file],
                       capture_output=True, text=True)
    info = json.loads(p.stdout or "{}")
    kinds = {s["codec_type"]: s for s in info.get("streams", [])}
    if p.returncode or "video" not in kinds:
        print(p.stderr.strip() or f"{a.file} has no picture", file=sys.stderr)
        return 1
    end, v = float(info["format"]["duration"]), kinds["video"]
    num, den = map(int, v["avg_frame_rate"].split("/"))
    a.outdir.mkdir(parents=True, exist_ok=True)
    for old in [*a.outdir.glob("s[0-9][0-9].jpg"), *a.outdir.glob("words.txt")]:
        old.unlink()
    said = {"seconds": round(end, 2), "width": v["width"], "height": v["height"], "fps": round(num / den, 2) if den else None,
            "sheets": sheets(a.file, a.outdir, end, a.every or max(1.0, round(end / 40, 1)))} | look(a.file, end)
    said |= listen(a.file, end) if "audio" in kinds else {"silent": [[0, round(end, 2)]], "lufs": None, "peak_db": None}
    words = []
    if said["lufs"] is not None:
        import mlx_whisper
        words = mlx_whisper.transcribe(str(a.file), path_or_hf_repo="mlx-community/whisper-large-v3-turbo", condition_on_previous_text=False)["segments"]
    (a.outdir / "words.txt").write_text("".join(f"{s['start']:.1f}-{s['end']:.1f} {s['text'].strip()}\n" for s in words))
    print(json.dumps(said))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
