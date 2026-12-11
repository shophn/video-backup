"""music.py: an instrumental music bed for a video, offline on CPU with ACE-Step 1.5 (acestep.cpp, MIT).

  python3 music.py --check
  python3 music.py "calm lo-fi piano and nylon guitar, hopeful" --duration 60 --out bed.wav
                   [--bpm 80] [--key "C major"] [--seed 42] [--steps 8] [--lm] [--lufs -18]

Default is the DiT alone (fast, same seed = same music). --lm first runs the 0.6B planner, which can give a
better song structure but is random every time. Always instrumental: the bed sits under Vietnamese narration.
Writes a 48 kHz stereo WAV with a short fade in, a fade out and loudness set to --lufs, plus OUT.json (settings,
model, licence, timing). Exit codes: 0 ok, 2 QA failed (silent or wrong length), 4 not installed / bad input.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.environ.get("ACESTEP_ROOT", os.path.expanduser("~/.local/share/acestep"))
SRC = os.path.join(ROOT, "src"); MODELS = os.path.join(SRC, "models"); BUILD = os.path.join(SRC, "build")
LM, DIT = "acestep-5Hz-lm-0.6B-Q8_0.gguf", "acestep-v15-turbo-Q8_0.gguf"
NEED = [LM, DIT, "Qwen3-Embedding-0.6B-Q8_0.gguf", "vae-BF16.gguf"]
INSTALL = "bash ~/.claude/skills/acestep-music/scripts/install.sh"


def check(quiet=False):
    miss = [b for b in ("ace-lm", "ace-synth") if not os.access(os.path.join(BUILD, b), os.X_OK)]
    miss += [m for m in NEED if not os.path.isfile(os.path.join(MODELS, m))]
    if not shutil.which("ffmpeg"):
        miss.append("ffmpeg")
    if miss:
        print("✗ not ready, missing: " + ", ".join(miss) + f". Run `{INSTALL}`.", file=sys.stderr)
        return 4
    if not quiet:
        print("✓ acestep.cpp with ACE-Step 1.5 turbo Q8_0 + 0.6B LM, offline on CPU. MIT, commercial use allowed.")
    return 0


def physical_cores():
    """Cores this process may use, one thread per physical core (acestep.cpp's own guess halves them)."""
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 2)
    try:
        out = subprocess.run(["lscpu"], capture_output=True, text=True).stdout
        tpc = int([l.split(":")[1] for l in out.splitlines() if l.startswith("Thread(s) per core")][0])
    except Exception:
        tpc = 2
    return max(1, n // max(1, tpc))


def run(cmd, log):
    env = dict(os.environ)
    env.setdefault("ACESTEP_THREADS", str(physical_cores()))
    with open(log, "a") as f:
        return subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env).returncode


def measure(path):
    p = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true,volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    def last(key):
        v = [l.split(key)[1].split()[0] for l in p.splitlines() if key in l]
        return float(v[-1]) if v else None
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout.strip() or 0)
    return dur, last("I:"), last("Peak:"), last("mean_volume:")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("caption", nargs="?")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--duration", type=float, default=60)
    ap.add_argument("--out", default="bed.wav")
    ap.add_argument("--bpm", type=int)
    ap.add_argument("--key", help='e.g. "C major", "A minor"')
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--lm", action="store_true", help="plan with the 0.6B LM first (random structure)")
    ap.add_argument("--lufs", type=float, default=-18)
    a = ap.parse_args()
    if a.check:
        return check()
    if not a.caption:
        ap.error("give a caption (style, instruments, mood), or --check")
    if check(quiet=True):
        return 4
    if not 10 <= a.duration <= 240:
        print("--duration must be 10–240 s; for a longer film make several beds and cross-fade them", file=sys.stderr)
        return 4

    caption = a.caption.rstrip(". ")
    if "instrumental" not in caption.lower():
        caption += ", instrumental, no vocals"
    req = {"synth_model": DIT, "caption": caption, "lyrics": "[Instrumental]", "duration": round(a.duration + 2),
           "timesignature": "4", "vocal_language": "unknown", "inference_steps": a.steps, "guidance_scale": 1.0,
           "shift": 3.0, "seed": a.seed, "output_format": "wav16"}
    if a.bpm:
        req["bpm"] = a.bpm
    if a.key:
        req["keyscale"] = a.key
    if a.lm:
        req["lm_model"] = LM

    out = os.path.abspath(a.out); t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        log = os.path.join(tmp, "ace.log"); rq = os.path.join(tmp, "bed.json")
        json.dump(req, open(rq, "w"), ensure_ascii=False, indent=1)
        if a.lm:
            if run([os.path.join(BUILD, "ace-lm"), "--models", MODELS, "--request", rq], log):
                print("ace-lm failed:\n" + open(log).read()[-800:], file=sys.stderr); return 2
            rq = os.path.join(tmp, "bed0.json")
        if run([os.path.join(BUILD, "ace-synth"), "--models", MODELS, "--request", rq], log):
            print("ace-synth failed:\n" + open(log).read()[-800:], file=sys.stderr); return 2
        raw = rq[:-5] + "0.wav"
        if not os.path.isfile(raw):
            print("no audio from ace-synth:\n" + open(log).read()[-800:], file=sys.stderr); return 2
        d = a.duration; fo = min(3.0, d / 6)
        af = (f"atrim=0:{d},afade=t=in:d=0.5,afade=t=out:st={d - fo}:d={fo},"
              f"loudnorm=I={a.lufs}:TP=-2:LRA=11,aresample=48000")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af, "-ac", "2", "-c:a", "pcm_s16le", out],
                       check=True)
    wall = round(time.time() - t0, 1)
    dur, lufs, peak, mean = measure(out)
    ok = abs(dur - a.duration) < 0.5 and mean is not None and mean > -50
    meta = {"file": os.path.basename(out), "caption": caption, "duration_s": round(dur, 3), "seed": a.seed,
            "steps": a.steps, "planner_lm": LM if a.lm else None, "dit": DIT, "engine": "acestep.cpp 973517b",
            "licence": "ACE-Step 1.5 weights MIT; acestep.cpp MIT; output may be used commercially",
            "lufs": lufs, "true_peak_dbfs": peak, "mean_volume_db": mean, "wall_s": wall, "qa": "PASS" if ok else "FAIL"}
    json.dump(meta, open(out + ".json", "w"), ensure_ascii=False, indent=1)
    print(f"{'✓' if ok else '✗'} {out}  {dur:.2f} s  {lufs} LUFS  peak {peak} dBFS  mean {mean} dB  ({wall} s)")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
