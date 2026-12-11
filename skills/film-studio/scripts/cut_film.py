#!/usr/bin/env python3
"""cut_film.py: turn a director's plan, its narration and its pictures into camera-move parts and an effects list.

  cut_film.py PLAN_DIR VOICE_DIR IMG_DIR OUT_DIR [--size 1920x1080] [--end-card 4.5] [--total-only]

PLAN_DIR   plan.json from api_director.py (paragraph -> scene, camera move, sound effect; end card text)
VOICE_DIR  vieneu-tts narrate output (segments.json: start/end of every sentence and its paragraph)
IMG_DIR    <scene id>.png for every scene used, and char.png (the character sheet, used under the end card)
OUT_DIR    parts/pNN.mp4, parts.txt (for assemble.sh), sfx.json (for sfx_track.py), film.json (total length)

Each paragraph is one shot: it starts in the pause just before its first word and runs to the next paragraph, a long
shot is split into two moves so the picture never holds still, then an end card with the title over the character.
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEAD = 0.35          # a cut lands this long before the next paragraph's first word
AFTER = 0.6          # picture kept after the last word, before the end card
MAX_SHOT = 16.0      # longer shots are split into two camera moves
SFX_DB = {"page": -4, "bell": -3, "chime": -10, "brush": 2, "whoosh": -8, "pop": -6, "thud": -4}
NEXT = {"in": "right", "out": "left", "left": "in", "right": "out"}
FONTS = [("/usr/share/fonts/opentype/inter/Inter-Black.otf", "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"),
         ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"cut_film: {' '.join(cmd[:3])} failed:\n{r.stderr[-800:]}")


def kenburns(img, sec, out, move, size):
    run(["bash", os.path.join(HERE, "kenburns.sh"), img, f"{sec:.3f}", out, move, "30", size])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("plan"); ap.add_argument("voice"); ap.add_argument("img"); ap.add_argument("out")
    ap.add_argument("--size", default="1920x1080"); ap.add_argument("--end-card", type=float, default=4.5)
    ap.add_argument("--total-only", action="store_true", help="print the film length (for the music) and stop")
    a = ap.parse_args()
    plan = json.load(open(os.path.join(a.plan, "plan.json")))
    segs = json.load(open(os.path.join(a.voice, "segments.json")))
    paras = plan["paragraphs"]
    order = sorted({s["para"] for s in segs})
    starts = [min(s["start"] for s in segs if s["para"] == p) for p in order]
    voice_end = max(s["end"] for s in segs)
    if len(order) != len(paras):
        sys.exit(f"cut_film: narration has {len(order)} paragraphs, plan has {len(paras)}")
    cuts = [0.0]
    for st in starts[1:]:
        cuts.append(max(cuts[-1] + 1.0, st - LEAD))
    cuts.append(voice_end + AFTER)
    if a.total_only:
        print(round(cuts[-1] + a.end_card, 2))
        return
    os.makedirs(os.path.join(a.out, "parts"), exist_ok=True)
    scenes = plan["scenes"]
    parts, sfx, n = [], [], 0
    for k, p in enumerate(paras):
        img = os.path.join(a.img, f"{scenes[p['scene']]['id']}.png")
        if not os.path.isfile(img):
            sys.exit(f"cut_film: missing picture {img}")
        dur, move = cuts[k + 1] - cuts[k], p["move"]
        pieces = [dur] if dur <= MAX_SHOT else [round(dur / 2, 3), dur - round(dur / 2, 3)]
        for i, d in enumerate(pieces):
            n += 1
            f = os.path.join(a.out, "parts", f"p{n:02d}.mp4")
            kenburns(img, d, f, move if i == 0 else NEXT[move], a.size)
            parts.append(f)
        if p["sfx"] != "none":
            sfx.append({"t": round(max(0.15, cuts[k]), 2), "sfx": p["sfx"], "db": SFX_DB.get(p["sfx"], -6)})
    # end card: the character sheet with the title and a goodbye line
    n += 1
    raw, card = os.path.join(a.out, "parts", "end_raw.mp4"), os.path.join(a.out, "parts", f"p{n:02d}.mp4")
    kenburns(os.path.join(a.img, "char.png"), a.end_card, raw, "out", a.size)
    big, small = next(f for f in FONTS if os.path.isfile(f[0]))
    for key in ("title", "subtitle"):
        open(os.path.join(a.out, f"card_{key}.txt"), "w").write(plan["end_card"][key].strip())
    W, H = map(int, a.size.split("x"))
    band, t1, t2 = int(H * 0.23), int(H * 0.085), int(H * 0.048)
    vf = (f"drawbox=x=0:y=ih-{band}:w=iw:h={band}:color=0x1F2937@0.88:t=fill,"
          f"drawtext=fontfile={big}:textfile={a.out}/card_title.txt:fontcolor=white:fontsize={t1}:"
          f"x=(w-tw)/2:y=h-{int(band * 0.9)},"
          f"drawtext=fontfile={small}:textfile={a.out}/card_subtitle.txt:fontcolor=0xF59E0B:fontsize={t2}:"
          f"x=(w-tw)/2:y=h-{int(band * 0.43)}")
    run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", "30", card])
    os.remove(raw)
    parts.append(card)
    sfx.append({"t": round(cuts[-1], 2), "sfx": "chime", "db": -10})
    total = round(cuts[-1] + a.end_card, 2)
    open(os.path.join(a.out, "parts.txt"), "w").write("\n".join(parts) + "\n")
    json.dump(sfx, open(os.path.join(a.out, "sfx.json"), "w"), indent=1)
    film = {"total_s": total, "voice_end_s": round(voice_end, 2), "shots": n, "cuts": [round(c, 2) for c in cuts]}
    json.dump(film, open(os.path.join(a.out, "film.json"), "w"), indent=1)
    print(json.dumps(film))


if __name__ == "__main__":
    main()
