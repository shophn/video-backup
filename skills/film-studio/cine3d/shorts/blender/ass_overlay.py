#!/usr/bin/env python3
"""Titles, subtitles and end card of the 3D Shorts as an ASS file, the same layout as scene.js draws in the browser path.

  ass_overlay.py FILM_DIR [--fonts KIT_FONTS_DIR]   → FILM_DIR/overlay.ass (1080×1920, film time) and FILM_DIR/fonts/

Burn it after the frames are joined:  ffmpeg -i video.mp4 -vf "ass=FILM_DIR/overlay.ass:fontsdir=FILM_DIR/fonts" ...
Fonts (kit assets/fonts, OFL): Be Vietnam Pro SemiBold / ExtraBold, Cormorant Garamond. libass does not pick a weight out of
the variable Cormorant file, so --fonts writes a static Bold instance with fontTools (`fonttools varLib.instancer`).
"""
import json, os, shutil, subprocess, sys

W, H = 1080, 1920


def ts(t):
    t = max(0.0, t); cs = int(round(t * 100)); h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def bgr(hexcol, alpha=0):
    h = hexcol.lstrip("#"); r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def esc(s):
    return s.replace("\\", "\\\\").replace("{", "(").replace("}", ")").replace("\n", "\\N")


def fonts(kit, out):
    os.makedirs(out, exist_ok=True)
    for f in ("BeVietnamPro-SemiBold.ttf", "BeVietnamPro-ExtraBold.ttf"): shutil.copy(os.path.join(kit, f), out)
    tool = shutil.which("fonttools") or os.environ.get("FONTTOOLS", "")
    subprocess.run([tool, "varLib.instancer", os.path.join(kit, "CormorantGaramond.ttf"), "wght=700", "--update-name-table",
                    "-o", os.path.join(out, "CormorantGaramond-Bold.ttf")], check=True, capture_output=True)


def main():
    film = sys.argv[1]
    if "--fonts" in sys.argv: fonts(sys.argv[sys.argv.index("--fonts") + 1], os.path.join(film, "fonts"))
    tl = json.load(open(os.path.join(film, "timeline.json"), encoding="utf-8"))
    acc = tl.get("accent", "#6f8f3a"); dur = tl["dur"]
    end = next((s for s in tl["shots"] if s.get("cam") == "end"), None)
    # ASS font size is the font's whole line box (OS/2 winAscent + winDescent), CSS font-size is one em.
    # Scale so the burned text matches the three.js pipeline's CSS sizes: Be Vietnam Pro 1.526 em, Cormorant 1.38 em.
    BV, CG = 1.526, 1.38
    sub_fs, k_fs, t_fs, h_fs = round(W * .058 * BV), round(W * .032 * BV), round(W * .105 * CG), round(W * .052 * BV)
    out = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Sub,Be Vietnam Pro SemiBold,{sub_fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,4.5,2,2,{round(W * .07)},{round(W * .07)},{round(H * .2)},1",
        f"Style: Kicker,Be Vietnam Pro ExtraBold,{k_fs},&H00FFFFFF,&H00FFFFFF,{bgr(acc)},{bgr(acc)},0,0,0,0,100,100,{round(k_fs * .22)},0,3,{round(W * .016)},0,8,0,0,{round(H * .085)},1",
        f"Style: Title,Cormorant Garamond,{t_fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,2.5,6,8,{round(W * .06)},{round(W * .06)},{round(H * .085 + k_fs * 1.4)},1",
        f"Style: Hook,Be Vietnam Pro ExtraBold,{h_fs},{bgr('#1a1208')},&H00FFFFFF,{bgr('#ffd24a')},{bgr('#ffd24a')},0,0,0,0,100,100,0,0,3,{round(W * .016)},0,8,0,0,0,1",
        f"Style: End1,Cormorant Garamond,{round(W * .16 * CG)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,{round(W * .16 * CG * .06)},0,1,2,4,5,0,0,0,1",
        f"Style: End2,Be Vietnam Pro ExtraBold,{round(W * .05 * BV)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2,3,5,{round(W * .07)},{round(W * .07)},0,1",
        f"Style: End3,Be Vietnam Pro SemiBold,{round(W * .032 * BV)},&H26FFFFFF,&H26FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,1.5,2,5,0,0,0,1",
        "Style: Box,Be Vietnam Pro SemiBold,10,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1", "",
        "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    ev = out.append
    # hook title: in at once, out by 2.85 s; the title settles from 112 %, the hook pops in
    title_lines = max(1, round(len(tl["title"]) / 16 + .4))
    hook_y = round(H * .085 + k_fs * 2.1 + t_fs * 1.02 * title_lines + W * .045)
    ev(f"Dialogue: 3,{ts(0)},{ts(2.85)},Kicker,,0,0,0,,{{\\fad(250,350)}}{esc(tl.get('kicker', ''))}")
    ev(f"Dialogue: 3,{ts(0)},{ts(2.85)},Title,,0,0,0,,{{\\fad(250,350)\\fscx112\\fscy112\\t(0,600,0.5,\\fscx100\\fscy100)}}{esc(tl['title'])}")
    ev(f"Dialogue: 3,{ts(.2)},{ts(2.85)},Hook,,0,0,0,,{{\\an8\\pos({W // 2},{hook_y})\\frz2\\fad(150,350)\\fscx60\\fscy60\\t(50,350,\\fscx100\\fscy100)}}{esc(tl.get('hook', ''))}")
    # subtitles until the end card covers them
    cut = (end["t0"] + .175) if end else dur
    for s in tl["subs"]:
        if s["t0"] >= cut: continue
        ev(f"Dialogue: 2,{ts(s['t0'])},{ts(min(s['t1'], cut))},Sub,,0,0,0,,{esc(s['text'])}")
    if end:
        t0 = end["t0"]
        ev(f"Dialogue: 1,{ts(t0)},{ts(dur)},Box,,0,0,0,,{{\\fad(350,0)\\1c&H000000&\\1a&H50&\\p1}}m 0 0 l {W} 0 {W} {H} 0 {H}{{\\p0}}")
        ev(f"Dialogue: 3,{ts(t0)},{ts(dur)},End1,,0,0,0,,{{\\fad(350,0)\\pos({W // 2},{round(H * .42)})}}HẾT")
        ev(f"Dialogue: 3,{ts(t0)},{ts(dur)},End2,,0,0,0,,{{\\fad(350,0)\\pos({W // 2},{round(H * .52)})}}{esc(tl['title'])}")
        ev(f"Dialogue: 3,{ts(t0)},{ts(dur)},End3,,0,0,0,,{{\\fad(350,0)\\pos({W // 2},{round(H * .6)})}}"
           f"{esc(tl.get('series_name', ''))} · Truyện cười dân gian Việt Nam\\NPhim hoạt hình 3D có dùng công cụ AI")
    ev(f"Dialogue: 9,{ts(dur - .3)},{ts(dur + .1)},Box,,0,0,0,,{{\\1c&H000000&\\1a&HFF&\\t(0,300,\\1a&H00&)\\p1}}m 0 0 l {W} 0 {W} {H} 0 {H}{{\\p0}}")
    open(os.path.join(film, "overlay.ass"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"overlay.ass: {len(tl['subs'])} subtitles, end card at {end['t0'] if end else '-'} s")


if __name__ == "__main__":
    main()
