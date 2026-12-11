"""Build SVG line art + annotation.json for the 3 whiteboard scenes, in 16:9 and 9:16, from voice/segments.json.
Style follows srt-whiteboard-animation's visual spec: paper #F5EBD7, dark grey sketch lines, only red/orange/blue accents, no text."""
import json, math, os, sys

W_DIR = sys.argv[1]
segs = json.load(open(os.path.join(W_DIR, "voice/segments.json"), encoding="utf-8"))
total = json.load(open(os.path.join(W_DIR, "voice/run.json")))["audio_s"]
PAPER, INK, RED, ORANGE, BLUE = "#F5EBD7", "#3B3B3B", "#D9483B", "#F08A24", "#2F6FD6"
SW = 6
FO85 = 'fill-opacity="0.85"'
FO25 = 'fill-opacity="0.25"'
def DASH(a, b): return f'stroke-dasharray="{a} {b}"'

def stroke(c=INK, w=SW, fill="none", extra=""):
    return f'fill="{fill}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {extra}'

# ---------- elements: each returns (svg at local origin, w, h)
def person(scale=1.0):
    s = scale
    g = f'''<g transform="scale({s})">
<circle cx="60" cy="50" r="34" {stroke()}/>
<path d="M60 84 L60 190 M60 110 L20 160 M60 110 L110 70 M60 190 L28 270 M60 190 L95 270" {stroke()}/>
<path d="M70 38 q10 -8 18 0" {stroke(w=4)}/></g>'''
    return g, 130 * s, 280 * s

def cloud(scale=1.0):
    s = scale
    return (f'<g transform="scale({s})"><path d="M20 90 q-20 -40 25 -45 q10 -40 55 -30 q30 -30 65 5 q45 -5 40 40 q15 30 -20 35 L35 96 q-25 0 -15 -6 z" {stroke()}/></g>', 220 * s, 110 * s)

def sun(r=90):
    rays = "".join(f'<path d="M{r+20+math.cos(a)*(r+18):.0f} {r+20+math.sin(a)*(r+18):.0f} L{r+20+math.cos(a)*(r+50):.0f} {r+20+math.sin(a)*(r+50):.0f}" {stroke(ORANGE)}/>'
                   for a in [i * math.pi / 6 for i in range(12)])
    c = r + 20
    # padding so rays fit
    g = f'<g transform="translate(30 30)"><circle cx="{c}" cy="{c}" r="{r}" {stroke(INK, fill=ORANGE, extra=FO85)}/>{rays}</g>'
    return g, 2 * c + 60, 2 * c + 60

def beam(length=420, h=90):
    return (f'<path d="M0 {h/2-25} L{length} 0 M0 {h/2+25} L{length} {h} M{length} 0 L{length} {h}" {stroke()}/>'
            f'<path d="M30 {h/2} L{length-40} {h/2}" {stroke(w=4, extra=DASH(14, 14))}/>', length, h)

def prism_fan(size=300):
    tri = f'<path d="M20 {size-20} L{size*0.42:.0f} 20 L{size*0.84:.0f} {size-20} Z" {stroke()}/>'
    fan = ""
    for i, col in enumerate([RED, ORANGE, INK, BLUE]):
        y = size * 0.25 + i * size * 0.18
        fan += f'<path d="M{size*0.6:.0f} {size*0.55:.0f} L{size*1.55:.0f} {y:.0f}" {stroke(col, w=7)}/>'
    return tri + fan, size * 1.6, size

def waves(w=520, h=260):
    def sine(y0, amp, period, col):
        pts = " ".join(f"{x:.0f},{y0 + amp*math.sin(2*math.pi*x/period):.1f}" for x in range(0, w + 1, 6))
        return f'<polyline points="{pts}" {stroke(col, w=7)}/>'
    return sine(h * 0.28, 38, 260, RED) + sine(h * 0.75, 30, 70, BLUE), w, h

def atmosphere(w=760, h=300):
    return (f'<path d="M0 {h} Q{w/2} {h*0.35} {w} {h}" {stroke()}/>'
            f'<path d="M0 {h*0.55} Q{w/2} {-h*0.15} {w} {h*0.55}" {stroke(BLUE, w=5, extra=DASH(18, 16))}/>', w, h)

def molecules(w=520, h=200):
    import random
    random.seed(7)
    out = ""
    for _ in range(14):
        x, y, r = random.uniform(20, w - 20), random.uniform(20, h - 20), random.uniform(9, 16)
        out += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" {stroke(w=4)}/>'
    return out, w, h

def scatter(size=380):
    c = size / 2
    out = f'<path d="M0 {c} L{c-26} {c}" {stroke(w=6)}/><circle cx="{c}" cy="{c}" r="24" {stroke(fill=BLUE, extra=FO25)}/>'
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        x1, y1 = c + math.cos(a) * 42, c + math.sin(a) * 42
        x2, y2 = c + math.cos(a) * (c - 18), c + math.sin(a) * (c - 18)
        hx, hy = math.cos(a + 2.6) * 22, math.sin(a + 2.6) * 22
        hx2, hy2 = math.cos(a - 2.6) * 22, math.sin(a - 2.6) * 22
        out += f'<path d="M{x1:.0f} {y1:.0f} L{x2:.0f} {y2:.0f} M{x2:.0f} {y2:.0f} l{hx:.0f} {hy:.0f} M{x2:.0f} {y2:.0f} l{hx2:.0f} {hy2:.0f}" {stroke(BLUE, w=6)}/>'
    return out, size, size

def straight_red(w=520, h=80):
    return (f'<path d="M10 {h/2} L{w-20} {h/2} M{w-20} {h/2} l-30 -24 M{w-20} {h/2} l-30 24" {stroke(RED, w=8)}/>'
            f'<circle cx="{w*0.45:.0f}" cy="{h/2}" r="18" {stroke(w=4)}/>', w, h)

def sky_dome_eye(w=620, h=420):
    dome = f'<path d="M20 {h-40} Q{w/2} {-h*0.25} {w-20} {h-40}" {stroke(BLUE, w=7)}/>'
    arrows = ""
    for k in range(7):
        a = math.pi * (0.15 + 0.7 * k / 6)
        sx, sy = w / 2 + math.cos(a) * w * 0.38, h - 60 - math.sin(a) * h * 0.62
        ex, ey = w / 2 + math.cos(a) * 70, h - 60 - math.sin(a) * 70
        arrows += f'<path d="M{sx:.0f} {sy:.0f} L{ex:.0f} {ey:.0f}" {stroke(BLUE, w=5, extra=DASH(12, 10))}/>'
    eye = (f'<path d="M{w/2-60} {h-60} Q{w/2} {h-110} {w/2+60} {h-60} Q{w/2} {h-10} {w/2-60} {h-60} Z" {stroke()}/>'
           f'<circle cx="{w/2}" cy="{h-60}" r="18" {stroke(fill=INK)}/>')
    return dome + arrows + eye, w, h

def sunset(w=640, h=360):
    hz = h * 0.72
    layers = "".join(f'<path d="M0 {hz - 40 - i*34} Q{w/2} {hz - 90 - i*34} {w} {hz - 40 - i*34}" {stroke(w=4, extra=DASH(22, 14))}/>' for i in range(3))
    return (f'<path d="M0 {hz} L{w} {hz}" {stroke()}/>'
            f'<path d="M{w*0.7-70} {hz} A70 70 0 0 1 {w*0.7+70} {hz}" {stroke(fill=ORANGE)}/>'
            f'<path d="M{w*0.62} {hz-20} L{w*0.08} {hz-150}" {stroke(RED, w=8)}/>' + layers, w, h)

# ---------- scenes: (element fn, cue indices it illustrates, landscape xy, portrait xy, label, role)
SCENES = [
    ("scene-01-anh-sang-mat-troi", 0, [
        (lambda: person(0.9), "Người nhìn lên bầu trời", "Câu hỏi mở đầu", (120, 640), (120, 1190)),
        (lambda: cloud(1.0), "Đám mây", "Bối cảnh bầu trời", (110, 420), (600, 1330)),
        (lambda: sun(95), "Mặt Trời", "Nguồn ánh sáng", (430, 120), (90, 120)),
        (lambda: beam(420, 90), "Chùm sáng trắng", "Ánh sáng trông có vẻ trắng", (760, 300), (500, 280)),
        (lambda: prism_fan(300), "Lăng kính tách màu", "Hỗn hợp bảy sắc cầu vồng", (1200, 160), (150, 520)),
        (lambda: waves(560, 260), "Sóng dài đỏ, sóng ngắn xanh", "Mỗi màu một bước sóng", (1000, 620), (260, 930)),
    ]),
    ("scene-02-tan-xa-rayleigh", 1, [
        (lambda: atmosphere(820, 320), "Bầu khí quyển", "Ánh sáng đi vào khí quyển", (550, 700), (130, 1130)),
        (lambda: molecules(560, 220), "Phân tử khí", "Vô số phân tử nhỏ li ti", (680, 380), (260, 860)),
        (lambda: scatter(400), "Ánh sáng xanh tán xạ", "Bị hắt đi khắp mọi hướng", (130, 160), (340, 140)),
        (lambda: straight_red(560, 90), "Ánh sáng đỏ đi thẳng", "Bước sóng dài gần như đi thẳng", (1240, 230), (260, 640)),
    ]),
    ("scene-03-bau-troi-xanh-hoang-hon", 2, [
        (lambda: sky_dome_eye(680, 460), "Mắt nhìn bầu trời xanh", "Mọi hướng đều nhận ánh sáng xanh", (130, 300), (200, 140)),
        (lambda: sunset(700, 380), "Hoàng hôn", "Lớp khí dày, còn lại cam đỏ", (1060, 380), (190, 960)),
    ]),
]

paras = sorted({s["para"] for s in segs})
def para_span(pi):
    ss = [s for s in segs if s["para"] == pi]
    return ss[0]["start"], ss[-1]["end"], ss

def build(orient):
    W, H = (1920, 1080) if orient == "16x9" else (1080, 1920)
    out_dir = os.path.join(W_DIR, f"scenes-{orient}"); os.makedirs(out_dir, exist_ok=True)
    bounds = []
    for k, (name, pidx, elements) in enumerate(SCENES):
        p0, p1, ss = para_span(paras[pidx])
        # scene window: from the midpoint of the gap before this paragraph to the midpoint after it (first starts at 0, last ends at total)
        prev_end = para_span(paras[pidx - 1])[1] if pidx > 0 else 0.0
        next_start = para_span(paras[pidx + 1])[0] if pidx + 1 < len(paras) else total
        t0 = 0.0 if pidx == 0 else (prev_end + p0) / 2
        t1 = total if pidx + 1 == len(paras) else (p1 + next_start) / 2
        bounds.append((t0, t1))
        scene_ms = int(round((t1 - t0) * 1000))
        # distribute element draws across the spoken segments of the paragraph, in order
        n = len(elements)
        speak0, speak1 = (p0 - t0) * 1000, (p1 - t0) * 1000
        span = min(speak1, scene_ms - 800) - speak0  # renderer holds the full image >=0.5 s at the end
        svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="{PAPER}"/>']
        els = []
        cur = max(200, int(speak0))
        for i, (fn, label, role, lxy, pxy) in enumerate(elements):
            g, ew, eh = fn()
            x, y = lxy if orient == "16x9" else pxy
            sc = 1.0 if orient == "16x9" else min(1.0, (W - x - 40) / ew)
            svg.append(f'<g transform="translate({x} {y}) scale({sc:.3f})">{g}</g>')
            rx, ry, rw, rh = int(x - 24), int(y - 24), int(ew * sc + 48), int(eh * sc + 48)
            rw, rh = min(rw, W - rx), min(rh, H - ry)
            dur = int(span / n) - 150
            # subtitle text: the segment(s) overlapping this element's window
            win0, win1 = t0 + cur / 1000, t0 + (cur + dur) / 1000
            sub = " ".join(s["text"] for s in ss if s["end"] > win0 and s["start"] < win1)
            els.append({"id": f"e{i+1}", "label": label, "sequence": i + 1, "narrativeRole": role, "subtitle": sub, "type": "element",
                        "region": {"x": max(0, rx), "y": max(0, ry), "width": rw, "height": rh},
                        "reveal": {"direction": "left_to_right", "startMs": cur, "durationMs": dur, "maskPaddingPx": 16, "protectedRegions": []},
                        "handPath": {"start": [rx, ry + rh // 2], "end": [rx + rw, ry + rh // 2], "easing": "easeInOut"}})
            cur += dur + 150
        svg.append("</svg>")
        open(os.path.join(out_dir, f"{name}.svg"), "w", encoding="utf-8").write("\n".join(svg))
        ann = {"sceneId": name[:8], "canvas": {"width": W, "height": H}, "storyBasis": " ".join(s["text"] for s in ss),
               "sceneDurationMs": scene_ms, "sceneStartS": round(t0, 3), "sceneEndS": round(t1, 3), "elements": els}
        json.dump(ann, open(os.path.join(out_dir, f"{name}.annotation.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(bounds, open(os.path.join(out_dir, "bounds.json"), "w"))
    print(orient, [(round(a, 2), round(b, 2)) for a, b in bounds])

build("16x9"); build("9x16")
