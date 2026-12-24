#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["mlx-audio==0.6.7", "misaki[en]==0.9.4", "mlx-whisper==0.4.3", "torch==2.15.0", "spacy==3.8.18", "numpy",
#   "en-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"]
# ///
"""Say a video's lines in one voice on this Mac (Apple Silicon), then listen back to each with speech recognition.

  say.py VIDEO [--voice NAME] [--redo ID ...]   say the lines that have no clip in this voice yet; --redo says these again
  say.py --voices                               the voices there are

The voice is the one in lines.json; --voice tries another without changing it. Files and voices.json: see common.py.
Each voice keeps its own clips, so switching back and forth costs nothing.
One JSON line per line: id, seconds, same, say, heard. same false: the recogniser heard other words. That can be a
misread word or only spelling (two/too, 8/eight); the caller decides.
say.py.lock pins every package: a newer torch cannot load these models. The first run downloads several GB with the models;
an interrupted download starts over, so do not put a short time limit on it.
Exit codes: 0 every line has a clip, 1 not.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import common

CLONE_MODEL = "Qwen3-TTS-12Hz-1.7B-Base-8bit"
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence="
CLEAN = f"{TRIM}0.06,areverse,{TRIM}0.12,areverse,loudnorm=I=-18:TP=-2"


def words(s: str) -> list[str]:
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("-", " ")).split()


def speaker(cfg: dict):
    import numpy as np
    from mlx_audio.tts.utils import load_model
    if cfg["engine"] == "clone":
        local = Path.home() / ".cache/voice-models" / CLONE_MODEL
        model = load_model(local if local.exists() else f"mlx-community/{CLONE_MODEL}")
        # Timbre only: passing the reference's words too also copies its accent and slurs.
        opts = {"ref_audio": str(common.reference(cfg)), "lang_code": "english"}
    else:
        model = load_model("prince-canuma/Kokoro-82M")
        opts = {"voice": cfg["voice"], "lang_code": "a", "speed": cfg.get("speed", 1.0)}

    def say(text: str, to: Path) -> None:
        parts = list(model.generate(text=text, **opts))
        x = np.concatenate([np.array(p.audio).reshape(-1) for p in parts])
        raw, part = (to.with_name(f".{to.stem}.{os.getpid()}.{x}.wav") for x in ("raw", "part"))
        with wave.open(str(raw), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(getattr(parts[0], "sample_rate", None) or model.sample_rate)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af", CLEAN, "-ar", str(common.RATE), part], check=True)
        raw.unlink()
        to.with_suffix(".txt").unlink(missing_ok=True)
        part.replace(to)
    return say


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path, nargs="?")
    ap.add_argument("--voice")
    ap.add_argument("--redo", nargs="+", default=[], metavar="ID")
    ap.add_argument("--voices", action="store_true")
    a = ap.parse_args(argv)
    if a.voices:
        for name, cfg in common.voices().items():
            print(json.dumps({"name": name} | cfg, ensure_ascii=False))
        return 0
    if not a.video:
        ap.error("give VIDEO")
    script = common.script(a.video, a.voice)
    lines = script["lines"]
    if unknown := set(a.redo) - {x["id"] for x in lines}:
        ap.error(f"no line has the id {', '.join(sorted(unknown))}; there are: {', '.join(x['id'] for x in lines)}")
    clips = [common.clip(a.video, script["voice"], x["say"]) for x in lines]
    clips[0].parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    todo = {p: x["say"] for p, x in zip(clips, lines) if x["id"] in a.redo or not p.exists()}
    if todo:
        say = speaker(common.voice(script["voice"]))
        for p, text in todo.items():
            say(text, p)
    import mlx_whisper
    for p, x in zip(clips, lines):
        note = p.with_suffix(".txt")
        if not note.exists():
            note.write_text(mlx_whisper.transcribe(str(p), path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="en")["text"].strip())
        with wave.open(str(p)) as w:
            seconds = round(w.getnframes() / w.getframerate(), 2)
        heard = note.read_text()
        print(json.dumps({"id": x["id"], "seconds": seconds, "same": words(heard) == words(x["say"]), "say": x["say"], "heard": heard}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
