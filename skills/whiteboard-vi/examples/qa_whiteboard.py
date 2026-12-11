"""Automatic QA for the whiteboard videos: durations, A/V alignment, first frame clean,
each scene fully drawn at its end (SSIM vs the scene PNG), loudness, subtitles."""
import json, re, subprocess, sys
W = sys.argv[1]
def sh(*a): return subprocess.run(a, capture_output=True, text=True).stdout + subprocess.run(a, capture_output=True, text=True).stderr if False else subprocess.run(a, capture_output=True, text=True)
def probe(f, entries):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", entries, "-of", "json", f], capture_output=True, text=True); return json.loads(r.stdout)
def ink_coverage(video, t, png, w, h):
    """Share of the artwork's ink pixels (luma < 150 in the PNG) that are also inked in the video frame."""
    import numpy as np
    def gray(args):
        r = subprocess.run(["ffmpeg", "-v", "error"] + args + ["-frames:v", "1", "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True)
        return np.frombuffer(r.stdout, np.uint8).reshape(h, w)
    art, fr = gray(["-i", png]), gray(["-ss", f"{t:.3f}", "-i", video])
    ink = art < 150
    return round(float(((fr < 170) & ink).sum() / ink.sum()), 4)
def ssim(video, t, png, w, h):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{t:.3f}", "-i", video, "-i", png, "-frames:v", "1", "-filter_complex",
                        f"[0:v]scale={w}:{h},format=gray[a];[1:v]scale={w}:{h},format=gray[b];[a][b]ssim", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"All:([\d.]+)", r.stderr); return float(m.group(1)) if m else None
def frame_std(video, t, crop=None):
    vf = (f"crop={crop[0]}:{crop[1]}:0:0," if crop else "") + "format=gray,signalstats,metadata=print"  # 9:16: skip the burned-subtitle band
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", vf, "-f", "null", "-"], capture_output=True, text=True)
    lo = float(re.search(r"YMIN=([\d.]+)", r.stderr).group(1)); hi = float(re.search(r"YMAX=([\d.]+)", r.stderr).group(1)); return lo, hi
def loud(f):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    s = r.stderr[r.stderr.rfind("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+)", s).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+)", s).group(1))
narr = float(probe(f"{W}/voice/narration.wav", "format=duration")["format"]["duration"])
bounds = json.load(open(f"{W}/scenes-16x9/bounds.json"))
names = ["scene-01-anh-sang-mat-troi", "scene-02-tan-xa-rayleigh", "scene-03-bau-troi-xanh-hoang-hon"]
checks, report = [], {}
for o, f, (w, h) in [("16x9", "final/bau-troi-xanh_whiteboard_16x9.mp4", (960, 540)), ("9x16", "final/bau-troi-xanh_whiteboard_9x16_shorts.mp4", (540, 960))]:
    f = f"{W}/{f}"
    st = probe(f, "stream=codec_type,codec_name,width,height,r_frame_rate,duration:format=duration")
    v = [s for s in st["streams"] if s["codec_type"] == "video"][0]; a = [s for s in st["streams"] if s["codec_type"] == "audio"][0]
    subs = [s for s in st["streams"] if s["codec_type"] == "subtitle"]
    dur = float(st["format"]["duration"]); vd = float(v["duration"]); ad = float(a["duration"])
    lo, hi = frame_std(f, 0.0, (w * 2, int(h * 2 * 1500 / 1920)) if o == "9x16" else None)
    I, P = loud(f)
    sc = [ssim(f, b[1] - 0.12, f"{W}/scenes-{o}/{n}.png", w, h) for b, n in zip(bounds, names)]
    cov = [ink_coverage(f, b[1] - 0.12, f"{W}/scenes-{o}/{n}.png", w, h) for b, n in zip(bounds, names)]
    r = {"size": f"{v['width']}x{v['height']}", "fps": v["r_frame_rate"], "video_s": vd, "audio_s": ad, "narration_s": narr,
         "first_frame_luma_min_max": [lo, hi], "scene_end_ssim_vs_artwork": sc, "scene_end_ink_coverage": cov, "lufs": I, "peak_dbfs": P, "soft_subtitle_streams": len(subs)}
    report[o] = r
    checks += [(f"{o}: duration 30-60 s", 30 <= dur <= 60), (f"{o}: |video-narration| < 0.1 s", abs(vd - narr) < 0.1),
               (f"{o}: audio covers narration", ad >= narr - 0.02), (f"{o}: first frame is blank paper", hi - lo < 40),
               (f"{o}: every scene fully drawn at its end (ink coverage >= 0.99)", all(x >= 0.99 for x in cov)),
               (f"{o}: loudness -14 +/-1 LUFS", abs(I + 14) <= 1), (f"{o}: peak <= -1 dBFS", P <= -1.0)]
checks.append(("16x9: soft Vietnamese subtitle track", report["16x9"]["soft_subtitle_streams"] == 1))
cues = open(f"{W}/voice/narration.srt", encoding="utf-8").read().strip().split("\n\n")
segs = json.load(open(f"{W}/voice/segments.json"))
def ts(x): h, m, r = x.split(":"); s_, ms = r.split(","); return int(h) * 3600 + int(m) * 60 + int(s_) + int(ms) / 1000
spans = [tuple(ts(x) for x in c.splitlines()[1].split(" --> ")) for c in cues]
inside = all(any(sg["start"] - 0.05 <= a and b <= sg["end"] + 0.05 for sg in segs) for a, b in spans)
checks.append((f"SRT: {len(cues)} cues, each inside one of the {len(segs)} spoken segments", inside and len(cues) >= len(segs)))
checks.append(("SRT: cues in order, no overlap", all(spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1))))
for k, ok in checks: print(("PASS " if ok else "FAIL ") + k)
json.dump({"report": report, "checks": [[k, ok] for k, ok in checks]}, open(f"{W}/qa/qa_whiteboard.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(report, ensure_ascii=False, indent=1))
sys.exit(0 if all(ok for _, ok in checks) else 1)
