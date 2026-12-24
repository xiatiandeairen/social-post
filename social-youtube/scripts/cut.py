#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy"]
# ///
"""Lay the voice on a timeline, draw film/ to it and make the video.

  cut.py VIDEO                                   write VIDEO/final.mp4 and VIDEO/final.srt
  cut.py VIDEO --at T [T ...]                    only draw these seconds, to look at before a full render
  cut.py VIDEO --out TRY.mp4 [--to T] [--voice NAME]   a try: the first T seconds, or another voice; final.mp4 stays

Every run draws in a new folder (printed as "run"): ../assets (parts.js, parts.css), then film/, which must have film.html;
takes/*.json as TAKES; the timeline as TL (id, scene, a, b in seconds) and TOTAL.
film/sound.json, optional: [[line id, seconds after it starts, "pop"|"ring"|"click"|"thud", loudness 0-1], ...].
A film is only put in place when it is as long as the timeline; until then the earlier one stays. Loudness target -14.5 LUFS.
Prints one JSON line: seconds, run, files. The run folder of a finished film is removed; stills and failed runs are kept two days.
Exit codes: 0 ok, 1 nothing was written: a clip is missing (run say.py), drawing failed or the film came out short. 2 wrong arguments.
"""
import argparse
import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import wave
from pathlib import Path

import common

HERE = Path(__file__).resolve().parent
XTERM = ("https://registry.npmjs.org/@xterm/xterm/-/xterm-6.0.0.tgz",
         "TQwDdQGtwwDt+2cgKDLn0IRaSxYu1tSUjgKarSDkUM0ZNiSRXFpjxEsvc/Zgc5kq5omJ+V0a8/kIM2WD3sMOYg==")
PARTS, FPS = 4, 30
SOUNDS = ("pop", "ring", "click", "thud")


def timeline(script: dict, seconds: list[float]) -> tuple[list[dict], float]:
    """When each line is said, from how long its clip is."""
    t, rows, prev = 0.4, [], None
    for x, d in zip(script["lines"], seconds, strict=True):
        if prev is not None:
            t += x.get("gap", script["gap"] if x["scene"] == prev else script["scene_gap"])
        prev = x["scene"]
        rows.append({"id": x["id"], "scene": prev, "text": x.get("show", x["say"]), "a": round(t, 3), "b": round(t + d, 3)})
        t += d
    return rows, round(t + script["tail"], 2)


def srt(rows: list[dict]) -> str:
    def at(s):
        ms = round(s * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    return "\n".join(f"{i}\n{at(r['a'])} --> {at(r['b'])}\n{r['text']}\n" for i, r in enumerate(rows, 1))


def effect(kind: str, rng):
    import numpy as np
    R = 48000
    t = lambda s: np.arange(int(R * s)) / R  # noqa: E731
    if kind == "pop":
        x = t(0.12)
        return np.sin(2 * np.pi * 330 * x * (1 + 2.5 * x)) * np.exp(-x * 42)
    if kind == "thud":
        x = t(0.12)
        return np.sin(2 * np.pi * 150 * x * (1 + 2.5 * x)) * np.exp(-x * 42)
    if kind == "ring":
        x = t(1.2)
        return (np.sin(2 * np.pi * 2350 * x) + 0.6 * np.sin(2 * np.pi * 3720 * x)) * np.exp(-x * 5)
    if kind == "click":
        x = t(0.02)
        n = rng.normal(0, 1, len(x)) * np.exp(-x * 260)
        return n - np.convolve(n, np.ones(9) / 9, "same")


def check_sounds(sounds: list, rows: list[dict]) -> None:
    ids = {r["id"] for r in rows}
    for line, _, kind, _ in sounds:
        if line not in ids or kind not in SOUNDS:
            raise SystemExit("film/sound.json: " + (f"no line has the id {line!r}" if line not in ids else f"unknown sound {kind!r}"))


def mix(clips: list[Path], rows: list[dict], total: float, sounds: list, to: Path) -> None:
    import numpy as np
    R, k = 48000, 48000 // common.RATE
    start = {r["id"]: r["a"] for r in rows}
    out, rng = np.zeros((int(total * common.RATE) + 1) * k), np.random.default_rng(3)
    for p, r in zip(clips, rows):
        with wave.open(str(p)) as w:
            v = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
        v = np.interp(np.arange(len(v) * k) / k, np.arange(len(v)), v)
        i = int(r["a"] * common.RATE) * k
        out[i:i + len(v)] += v[:len(out) - i]
    for line, after, kind, loud in sounds:
        x, i = effect(kind, rng) * loud, max(0, int((start[line] + after) * R))
        x = x[:max(0, len(out) - i)]
        out[i:i + len(x)] += x
    if sounds:
        out = np.tanh(out * 0.95) * 0.93
    with wave.open(str(to), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())


def terminal(run: Path) -> None:
    """xterm.js replays the takes; fetched once, at a pinned version."""
    keep = common.cache_dir() / "xterm-6.0.0"
    if not keep.exists():
        data = urllib.request.urlopen(XTERM[0], timeout=60).read()
        if base64.b64encode(hashlib.sha512(data).digest()).decode() != XTERM[1]:
            raise SystemExit("xterm.js: the download does not match its checksum")
        part = Path(tempfile.mkdtemp(dir=common.cache_dir()))
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            for name in ("lib/xterm.js", "css/xterm.css"):
                (part / Path(name).name).write_bytes(t.extractfile(f"package/{name}").read())
        try:
            part.rename(keep)
        except OSError:  # another run was first
            shutil.rmtree(part)
    for f in ("xterm.js", "xterm.css"):
        shutil.copy(keep / f, run)


def deliver(made: Path, to: Path, seconds: float) -> None:
    """Put a finished film in place, unless its picture or sound is not as long as it should be."""
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", made], capture_output=True, text=True)
    streams = json.loads(p.stdout or "{}").get("streams", [])
    if not streams or any(abs(float(s["duration"]) - seconds) > 0.15 for s in streams):
        got = ", ".join(f"{s['codec_type']} {float(s['duration']):.2f} s" for s in streams) or "nothing readable"
        raise SystemExit(f"the film came out as {got} instead of {seconds:.2f} s; it is in {made}, {to.name} is unchanged")
    part = to.with_name(f".{to.name}.{os.getpid()}")
    shutil.copy(made, part)
    part.replace(to)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--voice", metavar="NAME")
    ap.add_argument("--at", type=float, nargs="+", metavar="T")
    ap.add_argument("--to", type=float, metavar="T")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.to is not None and a.to <= 0:
        ap.error("--to must be more than 0")
    if (a.to or a.voice) and not (a.out or a.at):
        ap.error("--to and --voice are for a try and need --out; the film's own voice is in lines.json")
    out = (a.out or a.video / "final.mp4").resolve()
    if a.out and (out.suffix != ".mp4" or not out.parent.is_dir()):
        ap.error("--out must be an .mp4 in a folder that exists")
    if a.out and out == (a.video / "final.mp4").resolve():
        ap.error("--out is for a try and must not be final.mp4; leave it out to make the film")
    video, script = a.video.resolve(), common.script(a.video, a.voice)
    if not (video / "film/film.html").exists():
        print(f"{video}/film/film.html is missing", file=sys.stderr)
        return 1
    clips = {x["id"]: common.clip(video, script["voice"], x["say"]) for x in script["lines"]}
    if missing := [i for i, p in clips.items() if not p.exists()]:
        print(f"no clip in voice {script['voice']} for {', '.join(missing)}: run say.py", file=sys.stderr)
        return 1
    seconds = []
    for p in clips.values():
        with wave.open(str(p)) as w:
            seconds.append(w.getnframes() / w.getframerate())
    rows, total = timeline(script, seconds)
    sound = video / "film/sound.json"
    sounds = json.loads(sound.read_text()) if sound.exists() else []
    check_sounds(sounds, rows)
    run = common.run_dir(video)
    shutil.copytree(HERE.parent / "assets", run, dirs_exist_ok=True)
    shutil.copytree(video / "film", run, dirs_exist_ok=True)
    terminal(run)
    takes = {p.stem: {k: v for k, v in json.loads(p.read_text()).items() if k in ("cols", "rows", "events")} for p in sorted((video / "takes").glob("*.json"))}
    lines = [{k: r[k] for k in ("id", "scene", "a", "b")} for r in rows]
    (run / "data.js").write_text(f"const TAKES={json.dumps(takes)},TL={json.dumps(lines)},TOTAL={total};")
    if a.at:
        times = [f"{t:g}" for t in sorted(a.at)]  # a terminal take only runs forward
        if subprocess.run(["node", HERE / "render.mjs", "s", *times], cwd=run).returncode:
            return 1
        print(json.dumps({"seconds": total, "run": str(run), "files": [str(run / f"s_{t}.jpg") for t in times]}))
        return 0
    mix(list(clips.values()), rows, total, sounds, run / "mix.wav")
    n = round(FPS * min(a.to or total, total))
    cuts = [n * k // PARTS for k in range(PARTS + 1)]
    jobs = [subprocess.Popen(["node", HERE / "render.mjs", "v", str(cuts[k]), str(cuts[k + 1]), f"part{k}.mp4"], cwd=run) for k in range(PARTS)]
    if any([j.wait() for j in jobs]):
        print(f"drawing failed; the run is in {run}", file=sys.stderr)
        return 1
    (run / "parts.txt").write_text("".join(f"file 'part{k}.mp4'\n" for k in range(PARTS)))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-i", "parts.txt", "-i", "mix.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "loudnorm=I=-14.5:TP=-3:LRA=11,aresample=48000,alimiter=limit=0.72:level=false",
                    "-c:a", "aac", "-b:a", "224k", "-t", f"{n / FPS:.3f}", "-movflags", "+faststart", "joined.mp4"], cwd=run, check=True)
    deliver(run / "joined.mp4", out, n / FPS)
    words = out.with_suffix(".srt")
    words.write_text(srt([r for r in rows if r["a"] < n / FPS]))
    shutil.rmtree(run)
    print(json.dumps({"seconds": round(n / FPS, 2), "run": None, "files": [str(out), str(words)]}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
