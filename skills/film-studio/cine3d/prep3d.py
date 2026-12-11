#!/usr/bin/env python3
"""Turn script.json + the voiced lines into the film's timeline (shots on frame boundaries, mouth movement, subtitles,
sound cues).

  prep3d.py lines    SCRIPT.json LINES.json                write vntts' lines.json (one voice per role)
  prep3d.py timeline SCRIPT.json VOICE_DIR FILM_DIR [--seconds 15] [--fps 24] [--style stylized]
       -> FILM_DIR/timeline.json, FILM_DIR/subtitles_vi.srt, FILM_DIR/voice/<id>.wav (copied)

Opening: the story is a page of a book; the narrator reads it, the page turns and the scene plays in 3D.
Shots are picked by who speaks: chúa -> medium close-up from Quỳnh's side, Quỳnh -> from chúa's side,
narrator -> the tray (or the wide shot at the start), last beat -> two-shot. Each shot is one render job.
"""
import argparse, json, os, shutil, sys

VOICES = {"narrator": "Thiện Minh", "chua": "Thiền Tâm Đức", "quynh": "Hải Đăng"}
NAMES = {"narrator": "", "chua": "Chúa", "quynh": "Quỳnh"}
SHOT_OF = {"chua": "chuaMCU", "quynh": "quynhMCU", "narrator": "tray"}
STORY = None


def load_story(path):
    """Another story pack (stories/<name>/story.json): voices, names, shots and sound cues."""
    global VOICES, NAMES, SHOT_OF, STORY
    if not path:
        return
    STORY = json.load(open(os.path.join(path, "story.json"), encoding="utf-8"))
    VOICES, NAMES, SHOT_OF = STORY["voices"], STORY["names"], STORY["shot_of"]


def cmd_lines(a):
    sc = json.load(open(a.script, encoding="utf-8"))
    out = [{"id": f"L{i + 1:02d}", "text": L["text"], "voice": VOICES[L["speaker"]]} for i, L in enumerate(sc["lines"])]
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(out)} lines -> {a.out}")


def envelope(path, fps):
    import numpy as np, soundfile as sf
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    x = x.mean(1); hop = sr / fps; n = int(np.ceil(len(x) / hop))
    rms = np.array([np.sqrt(np.mean(x[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-12) for i in range(n)])
    ref = float(np.percentile(rms, 92)) or 1.0
    env = np.clip(rms / ref, 0, 1)
    env = np.where(env < .08, 0, env)                       # closed mouth in the gaps between words
    return [round(float(v), 3) for v in env], len(x) / sr


def snap(t, fps):
    return round(round(t * fps) / fps, 6)


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def cmd_timeline(a):
    sc = json.load(open(a.script, encoding="utf-8"))
    fps, target = a.fps, a.seconds
    os.makedirs(os.path.join(a.film, "voice"), exist_ok=True)
    lines = []
    for i, L in enumerate(sc["lines"]):
        lid = f"L{i + 1:02d}"; src = os.path.join(a.voice, f"{lid}.wav")
        env, d = envelope(src, fps)
        shutil.copy(src, os.path.join(a.film, "voice", f"{lid}.wav"))
        lines.append({**L, "id": lid, "dur": round(d, 3), "lip": {"fps": fps, "env": env}})

    # —— timing: first line over the book page, then the lines one after another ——
    start0, tail, page_min = .45, 1.1, 1.7
    def lay(gap_same, gap_change):
        t = start0
        for k, L in enumerate(lines):
            if k:
                t += gap_change if L["speaker"] != lines[k - 1]["speaker"] else gap_same
            L["t0"] = t; L["t1"] = t + L["dur"]; t = L["t1"]
        return t + tail
    need = lay(.22, .32)
    if need > target:
        need = lay(.1, .16)
    dur = max(target, snap(need + .5 / fps, fps)) if need > target else target
    spare = dur - need
    if spare > 0 and len(lines) > 1:                         # spread the slack over the pauses, a little more on the tail
        per = min(.45, spare * .7 / (len(lines) - 1))
        need = lay(.22 + per, .32 + per)
    for L in lines:
        L["t0"], L["t1"] = round(L["t0"], 3), round(L["t1"], 3)
    dur = snap(dur, fps)

    first = lines[0]
    turn0 = snap(max(page_min, first["t1"] - .55 if first["speaker"] == "narrator" else page_min), fps)
    turn1 = snap(turn0 + .9, fps)

    # —— shots: cut a little before each new speaker; first shot holds the page and the wide view ——
    cuts = [(0.0, "wide")]
    for k, L in enumerate(lines):
        if k == 0:
            continue
        kind = SHOT_OF[L["speaker"]]
        t = snap(max(turn1 + .4, L["t0"] - .12), fps)
        if kind == cuts[-1][1] or t - cuts[-1][0] < .7:
            continue
        cuts.append((t, kind))
    end_two = snap(lines[-1]["t1"] + .15, fps)
    if dur - end_two >= .6 and cuts[-1][1] != "two":
        cuts.append((end_two, "two"))
    shots = []
    for k, (t, kind) in enumerate(cuts):
        t1 = cuts[k + 1][0] if k + 1 < len(cuts) else dur
        if t1 - t < 1 / fps:
            continue
        shots.append({"id": f"S{len(shots) + 1}", "t0": t, "t1": t1, "cam": kind})

    # —— subtitles: on screen at least max(1.8 s, line + 0.6 s), never overlapping ——
    subs = []
    for k, L in enumerate(lines):
        t1 = max(L["t1"] + .3, L["t0"] + min(1.8, L["dur"] + .6))
        if k + 1 < len(lines):
            t1 = min(t1, lines[k + 1]["t0"] - .04)
        t1 = min(t1, dur - .05)
        name = NAMES[L["speaker"]]
        subs.append({"t0": L["t0"], "t1": round(t1, 3), "text": L["text"], "who": name})
    with open(os.path.join(a.film, "subtitles_vi.srt"), "w", encoding="utf-8") as f:
        for k, s in enumerate(subs, 1):
            f.write(f"{k}\n{srt_time(s['t0'])} --> {srt_time(s['t1'])}\n{(s['who'] + ': ') if s['who'] else ''}{s['text']}\n\n")

    # —— sound cues for the foley track ——
    ev = [{"t": round(turn0 + .05, 3), "kind": "page"}]
    for L in (lines if STORY else []):
        if L["action"] in STORY.get("cloth_actions", []):
            ev.append({"t": round(L["t0"] - .05, 3), "kind": "cloth"})
    for L in ([] if STORY else lines):
        if L["speaker"] == "chua" and L["action"] == "eat":
            ev.append({"t": round(L["t0"] - .1, 3), "kind": "bowl"})
            t = L["t0"] + .2
            while t < L["t1"] - .2:
                ev.append({"t": round(t, 3), "kind": "chopsticks"}); t += .62
        elif L["action"] in ("bow", "offer", "lean"):
            ev.append({"t": round(L["t0"] - .05, 3), "kind": "cloth"})
            if L["speaker"] == "chua":
                ev.append({"t": round(L["t0"], 3), "kind": "creak"})
    for s in shots[1:]:
        if s["cam"] == "two":
            ev.append({"t": s["t0"], "kind": "sting"})

    tl = {"fps": fps, "dur": dur, "style": a.style, "title": sc["title"], "story": sc.get("story", ""),
          "story_id": STORY["name"] if STORY else "trang-quynh", "poster_cam": STORY.get("poster_cam", "chuaMCU") if STORY else "chuaMCU",
          "page_kicker": (STORY or {}).get("page", {}).get("kicker", ""), "page_seal": (STORY or {}).get("page", {}).get("seal", ""),
          "page": {"turn0": turn0, "turn1": turn1}, "lines": lines, "shots": shots, "subs": subs, "ev": ev}
    json.dump(tl, open(os.path.join(a.film, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"timeline: {dur} s · {len(lines)} câu · {len(shots)} shot · trang sách lật {turn0}–{turn1} s")
    for s in shots:
        print(f"  {s['id']} {s['t0']:6.3f}–{s['t1']:6.3f} {s['cam']}")
    if dur > target + .01:
        print(f"note: the lines need {need:.2f} s, longer than {target} s; the film is {dur} s", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("lines"); p.add_argument("script"); p.add_argument("out"); p.add_argument("--story", default="")
    p = sub.add_parser("timeline"); p.add_argument("script"); p.add_argument("voice"); p.add_argument("film")
    p.add_argument("--seconds", type=float, default=15.0); p.add_argument("--fps", type=int, default=24)
    p.add_argument("--style", default="stylized"); p.add_argument("--story", default="")
    a = ap.parse_args()
    load_story(a.story)
    cmd_lines(a) if a.cmd == "lines" else cmd_timeline(a)


if __name__ == "__main__":
    main()
