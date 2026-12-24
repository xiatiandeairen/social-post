"""Where a video's files live; shared by the scripts here.

Everything is under social-post/youtube/ in three places:
  data    <tools/data.py dir>/youtube/   one folder per video; voices/ holds the owner's reference recordings
  config  $XDG_CONFIG_HOME (~/.config)   voices.json, preferences
  cache   $XDG_CACHE_HOME (~/.cache)     one folder per run; may be deleted at any time

A video folder: lines.json, takes/*.json (record.py), film/ (film.html, film.js, pictures, sound.json), voice/<voice>/ (say.py).
lines.json: {"voice": "me", "gap": 0.4, "scene_gap": 0.7, "tail": 2.0,
             "lines": [{"id": "hook", "scene": "a", "say": "...", "show": "...", "gap": 0.1}]}
  voice: this video's own; changing the default in the preferences does not touch it. id: how film.js and sound.json name a line.
  gap: pause before a line; scene_gap: the same when the scene changes; a line's own gap wins. Needed: voice, id, scene, say.
voices.json: {"me": {"engine": "clone", "ref": "me/ref.wav"},                         ref: inside <data>/voices/; timbre only
              "ai": {"engine": "kokoro", "voice": "am_michael", "speed": 1.08}}        a stock AI voice
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "tools"))
from data import data_dir  # noqa: E402

RATE = 24000
OLD_RUN_S = 2 * 86400


def youtube_dir() -> Path:
    return data_dir() / "youtube"


def config_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or "~/.config").expanduser() / "social-post/youtube"


def cache_dir() -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME") or "~/.cache").expanduser() / "social-post/youtube"


def run_dir(video: Path) -> Path:
    """A new folder for this run, so two runs never share files. This video's runs older than two days are removed."""
    video = video.resolve()
    home = cache_dir() / f"{video.name}-{hashlib.sha1(str(video).encode()).hexdigest()[:6]}"
    home.mkdir(parents=True, exist_ok=True)
    for old in home.iterdir():
        try:
            if time.time() - old.stat().st_mtime > OLD_RUN_S:
                shutil.rmtree(old, ignore_errors=True)
        except FileNotFoundError:  # another run removed it
            pass
    return Path(tempfile.mkdtemp(prefix=time.strftime("%m%d-%H%M%S-"), dir=home))


def voices() -> dict[str, dict]:
    f = config_dir() / "voices.json"
    return json.loads(f.read_text()) if f.exists() else {}


def voice(name: str) -> dict:
    known = voices()
    if name not in known:
        raise SystemExit(f"no voice {name!r}; there are: {', '.join(sorted(known)) or 'none'} (in {config_dir() / 'voices.json'})")
    cfg = known[name]
    needs = {"clone": "ref", "kokoro": "voice"}.get(cfg.get("engine"))
    if not needs or not cfg.get(needs):
        raise SystemExit(f"voice {name!r}: needs engine clone with ref, or engine kokoro with voice")
    return cfg


def reference(cfg: dict) -> Path:
    return youtube_dir() / "voices" / cfg["ref"]


def script(video: Path, voice_name: str | None = None) -> dict:
    f = video / "lines.json"
    s = {"gap": 0.4, "scene_gap": 0.7, "tail": 2.0} | json.loads(f.read_text())
    s["voice"] = voice_name or s.get("voice") or ""
    if not s.get("lines"):
        raise SystemExit(f"{f}: no lines")
    seen = set()
    for i, x in enumerate(s["lines"]):
        if gone := [k for k in ("id", "scene", "say") if not x.get(k)]:
            raise SystemExit(f"{f}: line {i} has no {', '.join(gone)}")
        if x["id"] in seen:
            raise SystemExit(f"{f}: two lines have the id {x['id']!r}")
        seen.add(x["id"])
    voice(s["voice"])
    return s


def clip(video: Path, name: str, text: str) -> Path:
    """One file per (sound of the voice, words): switching voices or moving lines never says a line again or plays an old one."""
    cfg = voice(name)
    if cfg["engine"] == "clone":
        mark = ["clone", hashlib.sha1(reference(cfg).read_bytes()).hexdigest()]
    else:
        mark = [cfg["engine"], cfg["voice"], cfg.get("speed", 1.0)]
    return video / "voice" / name / (hashlib.sha1(json.dumps([*mark, text]).encode()).hexdigest()[:12] + ".wav")
