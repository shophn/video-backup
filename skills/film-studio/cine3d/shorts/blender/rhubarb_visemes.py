#!/usr/bin/env python3
"""Mouth cues for every spoken line with Rhubarb Lip Sync (MIT), phonetic recogniser (works for Vietnamese).

  rhubarb_visemes.py FILM_DIR [--rhubarb PATH] [--jobs N]

Reads FILM_DIR/timeline.json and FILM_DIR/voice/<line id>.wav, writes FILM_DIR/visemes.json:
{"L01": [{"start": 0.0, "end": 0.12, "value": "X"}, ...], ...} with times relative to the line's start.
Narrator lines are skipped (no one on screen speaks them).
"""
import argparse, json, os, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor

DEFAULT = os.path.expanduser("~/.local/share/rhubarb/rhubarb")


def cues(rh, wav):
    with tempfile.TemporaryDirectory() as d:
        w16, js = os.path.join(d, "a.wav"), os.path.join(d, "a.json")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", w16], check=True)
        subprocess.run([rh, "-r", "phonetic", "-f", "json", "-q", "--extendedShapes", "GHX", "-o", js, w16], check=True)
        return json.load(open(js))["mouthCues"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film"); ap.add_argument("--rhubarb", default=os.environ.get("RHUBARB", DEFAULT))
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    rh = a.rhubarb if os.path.exists(a.rhubarb) else shutil.which("rhubarb")
    if not rh: raise SystemExit("rhubarb not found: run setup_blender.sh or pass --rhubarb")
    tl = json.load(open(os.path.join(a.film, "timeline.json"), encoding="utf-8"))
    todo = [L for L in tl["lines"] if L["speaker"] != "narrator" and os.path.exists(os.path.join(a.film, "voice", f"{L['id']}.wav"))]
    with ThreadPoolExecutor(a.jobs) as ex:
        res = dict(zip([L["id"] for L in todo], ex.map(lambda L: cues(rh, os.path.join(a.film, "voice", f"{L['id']}.wav")), todo)))
    json.dump(res, open(os.path.join(a.film, "visemes.json"), "w"), indent=0)
    n = sum(len(v) for v in res.values())
    print(f"visemes.json: {len(res)} lines, {n} mouth cues")


if __name__ == "__main__":
    main()
