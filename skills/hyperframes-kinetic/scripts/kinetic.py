"""kinetic.py: build a HyperFrames kinetic-text video project from a vieneu-tts narration.

One scene per paragraph of the script, timed to the narration (segments.json): a kicker, a big headline revealed
word by word, an optional counter, a sub line and pills that appear as the matching sentence is spoken, and a
progress bar. Without --scenes the text is taken from the narration itself; with --scenes you write it per scene.

  python3 -I kinetic.py --voice VOICE_DIR --out PROJECT_DIR [--scenes scenes.json] [--aspect 16:9|9:16]
                        [--theme paper|night|bold]

scenes.json: a list, one object per paragraph, every key optional:
  {"kicker": "Bí quyết 1", "head": "Đọc 10 trang mỗi tối", "sub": "Đều đặn hơn số lượng",
   "count": 300, "count_label": "trang", "pills": ["đầu giường", "bàn làm việc"]}
Then render: scripts/vendor.sh PROJECT_DIR && scripts/hf.sh check PROJECT_DIR && scripts/hf.sh render PROJECT_DIR ...
"""
import argparse, html, json, os, re, shutil, sys

THEMES = {
    "paper": dict(ground="#F5EFE3", ink="#1F2937", muted="#4B5563", accent="#E4572E", second="#2E86AB", soft="#D9CBB3"),
    "night": dict(ground="#0F172A", ink="#F8FAFC", muted="#CBD5E1", accent="#F59E0B", second="#38BDF8", soft="#334155"),
    "bold": dict(ground="#FFD23F", ink="#111827", muted="#374151", accent="#D7263D", second="#1B998B", soft="#F4B400"),
}
SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920)}


def short(text, words):
    """A sentence cut to a headline: before the first colon/comma if that is short enough, else the first words."""
    t = text.strip().rstrip(".!?…")
    for sep in (":", ","):
        part = t.split(sep)[0].strip()
        if 2 <= len(part.split()) <= words:
            return part
    w = t.split()
    return t if len(w) <= words else " ".join(w[:words]) + "…"


def fit(text, width, lines, big):
    """Font size (px) so that text fills at most `lines` lines of `width` px (Inter Black ~0.56 em per char)."""
    n = max(len(text), 1)
    return int(max(48, min(big, width * lines / (n * 0.56))))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--voice", required=True, help="vieneu-tts narrate output dir (segments.json, narration.wav)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--scenes")
    ap.add_argument("--aspect", choices=SIZES, default="16:9")
    ap.add_argument("--theme", choices=THEMES, default="paper")
    a = ap.parse_args()

    seg = json.load(open(os.path.join(a.voice, "segments.json"), encoding="utf-8"))
    paras = []
    for s in seg:
        if not paras or paras[-1]["para"] != s["para"]:
            paras.append({"para": s["para"], "sents": []})
        paras[-1]["sents"].append(s)
    scenes = json.load(open(a.scenes, encoding="utf-8")) if a.scenes else [{} for _ in paras]
    if len(scenes) != len(paras):
        sys.exit(f"scenes.json has {len(scenes)} scenes, the narration has {len(paras)} paragraphs")

    W, H = SIZES[a.aspect]; tall = H > W; th = THEMES[a.theme]
    # 9:16: keep text inside the area TikTok, Reels and Shorts all leave clear (HyperFrames outside_safe_zone):
    # y 288-1248, x 120-888, narrowing to x <= 780 below y 840 (action rail). Text is centred in x 130-770.
    pad = (300, 310, 680, 130) if tall else (0, 160, 0, 160)  # top, right, bottom, left
    usable = W - pad[1] - pad[3]
    S = [p["sents"][0]["start"] for p in paras]
    END = round(seg[-1]["end"] + 0.6, 3)
    D = [round((S[i + 1] if i + 1 < len(S) else END) - S[i], 3) for i in range(len(S))]

    os.makedirs(os.path.join(a.out, "assets"), exist_ok=True)
    shutil.copy(os.path.join(a.voice, "narration.wav"), os.path.join(a.out, "assets", "narration.wav"))
    json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
               "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
               "media": {"autoProxy": True}}, open(os.path.join(a.out, "hyperframes.json"), "w"), indent=2)
    name = os.path.basename(os.path.abspath(a.out))
    json.dump({"id": name, "name": name}, open(os.path.join(a.out, "meta.json"), "w"), indent=2)

    clips, js = [], []
    for i, (p, sc) in enumerate(zip(paras, scenes)):
        sents = p["sents"]; s0, d = S[i], D[i]
        first = sents[0]["text"].strip()
        label, _, rest = first.partition(":")
        auto_kicker = ""
        if rest.strip() and len(label.split()) <= 3:  # "Một: chỉ cần ..." -> kicker "Một", headline the rest
            auto_kicker, first = label.strip(), rest.strip()
        head = sc.get("head") or short(first[:1].upper() + first[1:], 6 if tall else 8)
        sub = sc.get("sub") if "sub" in sc else (short(sents[1]["text"], 9) if len(sents) > 1 else "")
        kicker = sc.get("kicker", auto_kicker if "head" not in sc else "")
        pills = sc.get("pills", [])
        t_sub = sents[1]["start"] if len(sents) > 1 else s0 + d * 0.45
        t_pill = sents[2]["start"] if len(sents) > 2 else s0 + d * 0.6
        hs = fit(head, usable, 3, 110 if tall else 160)
        words = "".join(f'<span class="w">{html.escape(w)}</span> ' for w in head.split())
        parts = [f'<div class="clip" id="s{i}" data-start="{s0}" data-duration="{d}" data-track-index="0">',
                 '<div class="stage">']
        if kicker:
            parts.append(f'<div class="kicker">{html.escape(kicker)}</div>')
        if "count" in sc:
            parts.append(f'<div class="row"><div class="counter" id="c{i}">0</div>'
                         f'<div class="clabel">{html.escape(str(sc.get("count_label", "")))}</div></div>')
        parts.append(f'<div class="head" style="font-size:{hs}px">{words}</div>')
        if sub:
            parts.append(f'<div class="sub">{html.escape(sub)}</div>')
        if pills:
            parts.append('<div class="pills">' + "".join(f'<span class="pill">{html.escape(x)}</span>' for x in pills) + "</div>")
        parts.append("</div></div>")
        clips.append("\n    ".join(parts))

        q = f"#s{i}"
        # a slow push for the whole scene: the picture never stands still while the voice talks (a held frame of
        # 4 s or more reads as frozen and loses Shorts viewers); 4 % keeps the text inside the safe area
        js.append(f'tl.fromTo("{q} .stage", {{scale:1}}, {{scale:1.04, duration:{d}, ease:"none"}}, {s0});')
        if i == 0:  # visible at 0 s, so the first frame (thumbnail) is never empty
            js.append(f'tl.fromTo("{q} .head", {{scale:1.08}}, {{scale:1, duration:0.8, ease:"power2.out"}}, {s0});')
        else:
            js.append(f'tl.from("{q} .w", {{y:70, opacity:0, duration:0.35, stagger:0.1, ease:"back.out(2)"}}, {s0 + 0.15});')
        if kicker:
            js.append(f'tl.from("{q} .kicker", {{x:-80, opacity:0, duration:0.4, ease:"power3.out"}}, {s0});')
        if "count" in sc:
            js.append(f'(() => {{ const o = {{v:0}}; tl.to(o, {{v:{float(sc["count"])}, duration:{min(1.6, d * 0.4):.2f}, '
                      f'ease:"power2.out", onUpdate:() => {{ document.getElementById("c{i}").textContent = '
                      f'Math.round(o.v).toLocaleString("vi-VN"); }}}}, {s0 + 0.3}); }})();')
        if sub:
            js.append(f'tl.from("{q} .sub", {{y:30, opacity:0, duration:0.4}}, {min(t_sub, s0 + d - 0.6):.3f});')
        if pills:
            js.append(f'tl.from("{q} .pill", {{scale:0.5, opacity:0, duration:0.35, stagger:0.4, ease:"back.out(2)"}}, '
                      f'{min(t_pill, s0 + d - 0.8):.3f});')

    fonts = "".join(f'@font-face {{ font-family:"InterV"; src:url("assets/Inter-{n}.otf"); font-weight:{w}; }}\n'
                    for n, w in (("Regular", 400), ("SemiBold", 600), ("ExtraBold", 800), ("Black", 900)))
    k = 1.0 if not tall else 0.8
    doc = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<script src="assets/gsap.min.js"></script>
<style>
{fonts}* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:{W}px; height:{H}px; overflow:hidden; background:{th['ground']}; font-family:"InterV", sans-serif; color:{th['ink']}; }}
#root {{ position:relative; width:{W}px; height:{H}px; }}
.clip {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; padding:{pad[0]}px {pad[1]}px {pad[2]}px {pad[3]}px; text-align:center; }}
.stage {{ display:flex; flex-direction:column; align-items:center; justify-content:center; width:100%; }}
.kicker {{ font-size:{int(44 * k)}px; font-weight:800; color:{th['accent']}; letter-spacing:0.06em; text-transform:uppercase; margin-bottom:28px; }}
.head {{ font-weight:900; letter-spacing:-0.03em; line-height:1.02; }}
.w {{ display:inline-block; }}
.sub {{ font-size:{int(52 * k)}px; font-weight:600; color:{th['muted']}; margin-top:40px; line-height:1.25; }}
.pills {{ margin-top:44px; display:flex; flex-wrap:wrap; justify-content:center; gap:20px; }}
.pill {{ display:inline-block; padding:14px 36px; border-radius:60px; background:{th['ink']}; color:{th['ground']}; font-size:{int(44 * k)}px; font-weight:600; }}
.row {{ display:flex; align-items:baseline; gap:36px; margin-bottom:20px; }}
.counter {{ font-size:{int(240 * k)}px; font-weight:900; color:{th['second']}; font-variant-numeric:tabular-nums; line-height:1; }}
.clabel {{ font-size:{int(90 * k)}px; font-weight:800; }}
#bar {{ position:absolute; left:0; bottom:0; width:{W}px; height:12px; background:{th['accent']}; transform-origin:left center; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{END}" data-width="{W}" data-height="{H}">
    <audio id="vo" src="assets/narration.wav" data-start="0" data-duration="{round(seg[-1]['end'], 3)}" data-track-index="9"></audio>
    {chr(10).join("    " + c for c in clips).strip()}
    <div class="clip" id="progress" style="padding:0" data-start="0" data-duration="{END}" data-track-index="1"><div id="bar"></div></div>
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
tl.fromTo("#bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {END}, ease: "none" }}, 0);
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
"""
    open(os.path.join(a.out, "index.html"), "w", encoding="utf-8").write(doc)
    print(f"wrote {a.out}/index.html: {len(paras)} scenes, {W}x{H}, {END} s, theme {a.theme}")
    print("next: vendor.sh, then hf.sh check, then hf.sh render (see SKILL.md)")


if __name__ == "__main__":
    main()
