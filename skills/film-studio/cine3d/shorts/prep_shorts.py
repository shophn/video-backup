#!/usr/bin/env python3
"""Timeline for one 3D Short (1080×1920, 30 fps, 40–55 s) from script.json and the voiced lines.

  prep_shorts.py lines    SCRIPT.json LINES.json                 vntts lines.json (one voice per role, from the series pack)
  prep_shorts.py timeline SCRIPT.json VOICE_DIR FILM_DIR         -> timeline.json, subtitles_vi.srt, voice/<id>.wav

Blocking: the cast on screen (one to three people) stands on a shallow arc facing each other, cheated toward the
camera. Shots: a hook dolly on the hero over the title, then a medium close-up of whoever speaks (seen from the side of
the person spoken to), the narrator over a wide, two-shot or an insert of the prop, a slow push-in on the punch line,
and a wide end card. Cuts sit on frame boundaries; every shot is at least 0.9 s.
"""
import argparse, json, math, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, MIN_S, MAX_S = 30, 40.0, 55.0


def pack(sc):
    return json.load(open(os.path.join(HERE, "series", f"{sc['series']}.json"), encoding="utf-8"))


def cmd_lines(a):
    sc = json.load(open(a.script, encoding="utf-8")); P = pack(sc)
    voice = lambda s: P["narrator"] if s == "narrator" else P["cast"][s]["voice"]
    out = [{"id": f"L{i + 1:02d}", "text": L["text"], "voice": voice(L["speaker"])} for i, L in enumerate(sc["lines"])]
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(out)} lines -> {a.out}")


def envelope(path, fps):
    import numpy as np, soundfile as sf
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    x = x.mean(1); hop = sr / fps; n = int(np.ceil(len(x) / hop))
    rms = np.array([np.sqrt(np.mean(x[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-12) for i in range(n)])
    ref = float(np.percentile(rms, 92)) or 1.0
    env = np.clip(rms / ref, 0, 1)
    env = np.where(env < .08, 0, env)
    return [round(float(v), 3) for v in env], len(x) / sr


def snap(t):
    return round(round(t * FPS) / FPS, 6)


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def blocking(cast, hero):
    """Positions on a shallow arc (x across, z toward camera) and yaw facing the others, cheated 0.35 rad to camera."""
    n = len(cast)
    order = list(cast)
    if n == 3 and hero in order:                                   # hero in the middle of three
        order.remove(hero); order.insert(1, hero)
    spots = {1: [(0, 0)], 2: [(-.42, 0), (.42, 0)], 3: [(-.78, .18), (0, -.28), (.78, .18)]}[n]
    out = {}
    for k, (x, z) in zip(order, spots):
        others = [s for s in spots if s != (x, z)] or [(0, 1.5)]
        cx = sum(o[0] for o in others) / len(others); cz = sum(o[1] for o in others) / len(others)
        yaw = math.atan2(cx - x, cz - z)
        cheat = math.atan2(0 - x, 3 - z)                         # toward the camera side
        out[k] = {"p": [round(x, 3), 0, round(z, 3)], "yaw": round(yaw + .38 * math.sin(cheat - yaw), 4)}
    return out


def atempo(path, f):
    tmp = path + ".tmp.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-af", f"atempo={f:.4f}", tmp], check=True)
    os.replace(tmp, path)


def cmd_timeline(a):
    sc = json.load(open(a.script, encoding="utf-8")); P = pack(sc)
    os.makedirs(os.path.join(a.film, "voice"), exist_ok=True)
    for i in range(len(sc["lines"])):
        shutil.copy(os.path.join(a.voice, f"L{i + 1:02d}.wav"), os.path.join(a.film, "voice", f"L{i + 1:02d}.wav"))
    lines = []
    for i, L in enumerate(sc["lines"]):
        lid = f"L{i + 1:02d}"; env, d = envelope(os.path.join(a.film, "voice", f"{lid}.wav"), FPS)
        lines.append({**L, "id": lid, "dur": round(d, 3), "lip": {"fps": FPS, "env": env}})

    start0, tail = .12, 1.6
    def lay(g_same, g_change):
        t = start0
        for k, L in enumerate(lines):
            if k:
                t += g_change if L["speaker"] != lines[k - 1]["speaker"] else g_same
            L["t0"] = t; L["t1"] = t + L["dur"]; t = L["t1"]
        return t + tail
    need = lay(.2, .3)
    if need > MAX_S - .3:                                     # too long: tighter pauses, then speed the voices up a little
        need = lay(.1, .16)
        if need > MAX_S - .3:
            f = min(1.15, (need - tail) / (MAX_S - .6 - tail))
            for L in lines:
                atempo(os.path.join(a.film, "voice", f"{L['id']}.wav"), f)
                L["lip"]["env"], L["dur"] = envelope(os.path.join(a.film, "voice", f"{L['id']}.wav"), FPS)
            need = lay(.1, .16)
            print(f"prep_shorts: voices sped up ×{f:.3f}", file=sys.stderr)
    if need < MIN_S + .5 and len(lines) > 1:                  # too short: longer pauses (≤ 0.55 s more), then a longer end card
        per = min(.55, (MIN_S + .5 - need) / (len(lines) - 1))
        need = lay(.2 + per, .3 + per)
    dur = snap(max(need, MIN_S + .5))
    if dur > MAX_S + .01:
        sys.exit(f"prep_shorts: the lines need {dur:.2f} s, more than {MAX_S} s — shorten the script")
    for L in lines:
        L["t0"], L["t1"] = round(L["t0"], 3), round(L["t1"], 3)

    cast = sc["cast"]; hero = next((k for k in cast if P["cast"][k].get("hero")), cast[0])
    block = blocking(cast, hero)
    phys = [L for L in lines if L["speaker"] != "narrator"]
    punch = phys[-1]["id"] if phys else lines[-1]["id"]

    # —— shots ——
    cuts = [(0.0, f"hook:{lines[0]['speaker'] if lines[0]['speaker'] != 'narrator' else hero}")]
    held = {}                                                  # prop -> holder so far
    alt = 0
    for k, L in enumerate(lines):
        if L["prop"] != "none" and L["speaker"] != "narrator":
            held[L["prop"]] = L["speaker"]
        if k == 0:
            continue
        t = snap(max(L["t0"] - .1, cuts[-1][0] + .9))
        if L["speaker"] != "narrator":
            kind = (f"push:{L['speaker']}" if L["id"] == punch else f"mcu:{L['speaker']}")
        elif L["prop"] != "none" and L["prop"] in held:
            kind = f"insert:{L['prop']}"
        else:
            alt += 1
            kind = ("wide" if alt % 2 else ("two" if len(cast) > 1 else f"mcu:{hero}"))
        if kind != cuts[-1][1] and t < L["t1"] - .5:
            cuts.append((t, kind))
        # a reaction shot in the second half of a long character line
        if L["speaker"] != "narrator" and L["dur"] > 4.6 and L["listener"] in cast and L["id"] != punch:
            cuts.append((snap(L["t0"] + L["dur"] * .58), f"mcu:{L['listener']}"))
    t_end = snap(lines[-1]["t1"] + .25)
    if dur - t_end >= .8:
        cuts.append((t_end, "end"))
    shots = []
    for k, (t, kind) in enumerate(cuts):
        t1 = cuts[k + 1][0] if k + 1 < len(cuts) else dur
        if t1 - t < .5 and shots:
            continue
        if shots and shots[-1]["cam"] == kind:
            continue
        shots.append({"id": f"S{len(shots) + 1:02d}", "t0": t, "t1": t1, "cam": kind})
    for k, s in enumerate(shots):
        s["t1"] = shots[k + 1]["t0"] if k + 1 < len(shots) else dur

    # —— subtitles: ≥ max(1.6 s, line + 0.4 s), never overlapping; SRT names the character ——
    subs = []
    for k, L in enumerate(lines):
        t1 = max(L["t1"] + .25, L["t0"] + min(1.6, L["dur"] + .4))
        if k + 1 < len(lines):
            t1 = min(t1, lines[k + 1]["t0"] - .04)
        subs.append({"t0": L["t0"], "t1": round(min(t1, dur - .05), 3), "text": L["text"],
                     "who": "" if L["speaker"] == "narrator" else P["cast"][L["speaker"]]["name"]})
    with open(os.path.join(a.film, "subtitles_vi.srt"), "w", encoding="utf-8") as f:
        for k, s in enumerate(subs, 1):
            f.write(f"{k}\n{srt_time(s['t0'])} --> {srt_time(s['t1'])}\n{(s['who'] + ': ') if s['who'] else ''}{s['text']}\n\n")

    # —— sound cues ——
    ev = [{"t": .02, "kind": "whoosh"}]
    for L in lines:
        if L["action"] in ("bow", "offer", "take", "shocked", "angry", "laugh", "shrug", "proud", "whisper"):
            ev.append({"t": round(max(.1, L["t0"] - .06), 3), "kind": "cloth"})
        if L["action"] == "shocked" or L["face"] == "stunned":
            ev.append({"t": round(L["t0"], 3), "kind": "boing"})
        if L["id"] == punch:
            ev.append({"t": round(L["t1"] + .05, 3), "kind": "sting"})
    for s in shots:
        if s["cam"] == "end":
            ev.append({"t": s["t0"], "kind": "whoosh"})

    tl = {"fps": FPS, "dur": dur, "w": 1080, "h": 1920, "style": a.style, "series": sc["series"], "series_name": P["name"],
          "kicker": P["kicker"], "accent": P["accent"], "set": P["set"], "time": P["time"], "ambience": P["set"],
          "title": sc["title"], "hook": sc["hook_overlay"], "id": sc["id"], "hero": hero, "punch": punch,
          "cast": {k: {**P["cast"][k], **block[k]} for k in cast}, "lines": lines, "shots": shots, "subs": subs, "ev": ev,
          "poster_cam": f"mcu:{hero}"}
    json.dump(tl, open(os.path.join(a.film, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"timeline: {sc['id']} {dur} s · {len(lines)} câu · {len(shots)} shot · cast {cast} (hero {hero})")
    for s in shots:
        print(f"  {s['id']} {s['t0']:6.3f}–{s['t1']:6.3f} {s['cam']}")


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("lines"); p.add_argument("script"); p.add_argument("out")
    p = sub.add_parser("timeline"); p.add_argument("script"); p.add_argument("voice"); p.add_argument("film")
    p.add_argument("--style", default="stylized")
    a = ap.parse_args()
    cmd_lines(a) if a.cmd == "lines" else cmd_timeline(a)


if __name__ == "__main__":
    main()
