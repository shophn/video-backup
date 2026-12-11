#!/usr/bin/env python3
"""Automatic QA gate for a finished film or episode (FFmpeg only, no network).

  python3 -I qa_film.py FILM.mp4 [--expect 57.0] [--tol 0.05] [--lufs -14] [--allow-black 2.0] [--allow-still 4.0] [--tail 3]
                           [--no-subs] [--json out.json]

Checks, each PASS or FAIL:
  duration      within ±tol of --expect (skipped when --expect is not given)
  video         has a video stream, even width/height, ≥ 24 fps
  audio         has an audio stream at 44.1 or 48 kHz
  loudness      integrated loudness within ±1 LU of --lufs (default −14)
  true_peak     ≤ −1.0 dBTP
  black         no stretch longer than --allow-black s (default 2) where 99.9 % of the picture is near black
                (a dark background with text on it is not black)
  frozen        no picture held still longer than --allow-still s (default 4: explainers hold a frame for 2–3 s
                while the voice talks; a broken render freezes far longer)
  silence       no silence longer than 3 s inside the film
  subtitles     a subtitle stream is present (soft subtitles), or --no-subs was given
The last --tail seconds (default 3; set it to the end card's length) are left out of the black, frozen and silence
checks, because an end card may be still and quiet.
Writes a JSON report next to the film (FILM.qa.json) unless --json says where, prints a table, and exits 0 when every
check passes, 1 otherwise. Things only a person can judge (spelling on screen, facts, licence credits) are listed
as reminders in the report, not checked.
"""
import argparse, json, re, subprocess, sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    if r.returncode:
        sys.exit(f"ffprobe failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def fps(s):
    a, _, b = (s.get("avg_frame_rate") or "0/1").partition("/")
    return float(a) / float(b or 1) if float(b or 1) else 0.0


def stretches(log, start_key, end_key):
    starts = [float(x) for x in re.findall(start_key + r":\s*([\d.]+)", log)]
    ends = [float(x) for x in re.findall(end_key + r":\s*([\d.]+)", log)]
    return list(zip(starts, ends + [None] * (len(starts) - len(ends))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("--expect", type=float)
    ap.add_argument("--tol", type=float, default=0.05)
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--allow-black", type=float, default=2.0)
    ap.add_argument("--allow-still", type=float, default=4.0)
    ap.add_argument("--tail", type=float, default=3.0)
    ap.add_argument("--no-subs", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()

    info = probe(a.film)
    dur = float(info["format"]["duration"])
    vs = [s for s in info["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")]
    au = [s for s in info["streams"] if s["codec_type"] == "audio"]
    sub = [s for s in info["streams"] if s["codec_type"] == "subtitle"]
    checks = {}

    def put(name, ok, value, want):
        checks[name] = {"result": "PASS" if ok else "FAIL", "value": value, "want": want}

    if a.expect:
        put("duration", abs(dur - a.expect) <= a.expect * a.tol, round(dur, 3), f"{a.expect} s ±{a.tol:.0%}")
    else:
        checks["duration"] = {"result": "INFO", "value": round(dur, 3), "want": "-"}
    if vs:
        v = vs[0]
        ok = v["width"] % 2 == 0 and v["height"] % 2 == 0 and fps(v) >= 23.9
        put("video", ok, f"{v['codec_name']} {v['width']}x{v['height']} {fps(v):.2f} fps", "even size, ≥ 24 fps")
    else:
        put("video", False, "none", "a video stream")
    if au:
        sr = int(au[0].get("sample_rate", 0))
        put("audio", sr in (44100, 48000), f"{au[0]['codec_name']} {sr} Hz {au[0].get('channels')} ch", "44.1/48 kHz")
    else:
        put("audio", False, "none", "an audio stream")

    if au:
        r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.film, "-map", "0:a:0", "-af", "ebur128=peak=true",
                 "-f", "null", "-"])
        tail = r.stderr[r.stderr.rfind("Summary:"):]
        m_i = re.search(r"I:\s*(-?[\d.]+) LUFS", tail)
        m_p = re.search(r"Peak:\s*(-?[\d.]+) dBFS", tail)
        li = float(m_i.group(1)) if m_i else None
        tp = float(m_p.group(1)) if m_p else None
        put("loudness", li is not None and abs(li - a.lufs) <= 1.0, li, f"{a.lufs} ±1 LUFS")
        put("true_peak", tp is not None and tp <= -1.0, tp, "≤ −1.0 dBTP")
        r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.film, "-map", "0:a:0",
                 "-af", "silencedetect=noise=-50dB:d=3", "-f", "null", "-"])
        sil = [(s, e) for s, e in stretches(r.stderr, "silence_start", "silence_end") if s < dur - a.tail]
        put("silence", not sil, [[round(s, 2), round(e, 2) if e else None] for s, e in sil] or "none", "no gap > 3 s")

    if vs:
        r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.film, "-map", "0:v:0", "-vf",
                 f"blackdetect=d={a.allow_black}:pic_th=0.999:pix_th=0.05,freezedetect=n=0.001:d={a.allow_still}",
                 "-f", "null", "-"])
        blk = [(s, e) for s, e in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
               if float(s) < dur - a.tail]
        put("black", not blk, [[float(s), float(e)] for s, e in blk] or "none", f"no black > {a.allow_black} s")
        frz = [(s, e) for s, e in stretches(r.stderr, "lavfi.freezedetect.freeze_start",
                                             "lavfi.freezedetect.freeze_end") if s < dur - a.tail]
        put("frozen", not frz, [[round(s, 2), round(e, 2) if e else None] for s, e in frz] or "none",
            f"no still picture > {a.allow_still} s")

    if a.no_subs:
        checks["subtitles"] = {"result": "INFO", "value": len(sub), "want": "not required"}
    else:
        put("subtitles", bool(sub), [s.get("tags", {}).get("language", s["codec_name"]) for s in sub] or "none",
            "a soft subtitle stream")

    failed = [k for k, c in checks.items() if c["result"] == "FAIL"]
    report = {"film": a.film, "result": "FAIL" if failed else "PASS", "failed": failed, "checks": checks,
              "reminders": ["Vietnamese text on screen spelt right", "facts and dates checked",
                            "credits line for models, voices and music (each skill's NOTICE.md)",
                            "YouTube 'altered or synthetic content' box when a generated scene looks real"]}
    out = a.json or re.sub(r"\.[^.]+$", "", a.film) + ".qa.json"
    json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, c in checks.items():
        print(f"{c['result']:5} {k:10} {c['value']}  (want {c['want']})")
    print(f"{report['result']}: {a.film}  report: {out}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
