"""sfx_track.py cues.json DURATION out.wav [--kit DIR]: one sound-effect stem for a whole film.

cues.json: [{"t": 7.0, "sfx": "bell", "db": -4}, {"t": 32.2, "sfx": "brush"}]  (t in seconds on the film's
timeline; sfx is a kit name from sfx_synth.sh or a path to any WAV you have the rights to; db is a gain, default 0).
Put effects in the pauses between sentences when they would cover a word. The stem is mixed after the music ducking,
so effects are never ducked (assemble.sh's 7th argument)."""
import argparse, json, os, subprocess, sys
ap = argparse.ArgumentParser(); ap.add_argument("cues"); ap.add_argument("duration", type=float); ap.add_argument("out")
ap.add_argument("--kit", default=os.path.expanduser("~/.cache/film-studio/sfx"))
a = ap.parse_args()
if not os.path.isfile(os.path.join(a.kit, "bell.wav")):
    subprocess.run(["bash", os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx_synth.sh"), a.kit], check=True,
                   stdout=subprocess.DEVNULL)
cues = json.load(open(a.cues, encoding="utf-8"))
ins, fl = ["-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={a.duration}"], []
for i, c in enumerate(cues, start=1):
    f = c["sfx"] if os.path.isfile(c["sfx"]) else os.path.join(a.kit, c["sfx"] + ".wav")
    if not os.path.isfile(f):
        sys.exit(f"unknown sfx {c['sfx']!r}: not a kit name ({', '.join(sorted(x[:-4] for x in os.listdir(a.kit)))}) or a file")
    ins += ["-i", f]
    ms = int(round(c["t"] * 1000))
    fl.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={c.get('db', 0)}dB,adelay={ms}|{ms}[s{i}]")
mix = "".join(f"[s{i}]" for i in range(1, len(cues) + 1))
fl.append(f"[0:a]{mix}amix=inputs={len(cues) + 1}:duration=first:normalize=0[o]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fl), "-map", "[o]", "-t", str(a.duration),
                "-c:a", "pcm_s16le", a.out], check=True)
print(f"{a.out}: {len(cues)} effects over {a.duration} s")
