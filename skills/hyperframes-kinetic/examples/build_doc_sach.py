"""Hand-made example: write kinetic-vi/index.html timed to voice/segments.json (run with -I), then run
scripts/vendor.sh kinetic-vi for GSAP and the fonts. For most videos use scripts/kinetic.py instead."""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "kinetic-vi")
seg = json.load(open(os.path.join(HERE, "voice", "segments.json"), encoding="utf-8"))
S, seen = [], set()
for s in seg:  # one beat per paragraph: the start of its first sentence
    if s["para"] not in seen:
        seen.add(s["para"]); S.append(s["start"])
assert len(S) == 5, f"the script needs 5 paragraphs, got {len(S)}"
END = round(seg[-1]["end"] + 0.6, 3)
os.makedirs(os.path.join(P, "assets"), exist_ok=True)
for f in ["Inter-Regular.otf", "Inter-SemiBold.otf", "Inter-ExtraBold.otf", "Inter-Black.otf"]:
    shutil.copy("/usr/share/fonts/opentype/inter/" + f, os.path.join(P, "assets", f))
shutil.copy(os.path.join(HERE, "voice", "narration.wav"), os.path.join(P, "assets", "narration.wav"))
d = [round((S[i + 1] if i + 1 < len(S) else END) - S[i], 3) for i in range(len(S))]

html = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1920, height=1080" />
<script src="assets/gsap.min.js"></script>
<style>
@font-face {{ font-family: "InterV"; src: url("assets/Inter-Regular.otf"); font-weight: 400; }}
@font-face {{ font-family: "InterV"; src: url("assets/Inter-SemiBold.otf"); font-weight: 600; }}
@font-face {{ font-family: "InterV"; src: url("assets/Inter-ExtraBold.otf"); font-weight: 800; }}
@font-face {{ font-family: "InterV"; src: url("assets/Inter-Black.otf"); font-weight: 900; }}
:root {{ --ground:#F5EFE3; --ink:#1F2937; --accent:#E4572E; --blue:#2E86AB; --soft:#D9CBB3; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1920px; height:1080px; overflow:hidden; background:var(--ground); font-family:"InterV", sans-serif; color:var(--ink); }}
#root {{ position:relative; width:1920px; height:1080px; }}
.clip {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; }}
.big {{ font-weight:900; letter-spacing:-0.04em; line-height:0.95; }}
.word {{ display:inline-block; margin:0 18px; }}
.num {{ position:absolute; left:130px; top:120px; font-size:300px; font-weight:900; color:var(--accent); opacity:.95; }}
.head {{ font-size:120px; font-weight:800; letter-spacing:-0.03em; }}
.sub {{ font-size:54px; font-weight:600; color:#4B5563; margin-top:36px; }}
.pill {{ display:inline-block; padding:16px 38px; border-radius:60px; background:var(--ink); color:var(--ground); font-size:46px; font-weight:600; margin:0 16px; }}
.counter {{ font-size:260px; font-weight:900; color:var(--blue); font-variant-numeric:tabular-nums; }}
.bar {{ width:900px; height:28px; border-radius:14px; background:var(--soft); margin-top:40px; overflow:hidden; }}
.bar i {{ display:block; width:100%; height:100%; background:var(--accent); transform-origin:left center; transform:scaleX(0); }}
.book {{ width:120px; height:170px; border-radius:10px 16px 16px 10px; background:var(--blue); border-left:18px solid #1F5F7A; margin:0 14px; display:inline-block; }}
.shelf {{ width:760px; height:22px; background:var(--ink); border-radius:6px; margin-top:-4px; }}
.bell {{ position:relative; width:220px; height:220px; }}
.bell b {{ position:absolute; left:40px; top:20px; width:140px; height:150px; background:var(--ink); border-radius:70px 70px 20px 20px; }}
.bell s {{ position:absolute; left:-10px; top:100px; width:240px; height:22px; background:var(--accent); border-radius:11px; }}
.bell i {{ position:absolute; left:88px; top:170px; width:44px; height:44px; border-radius:22px; background:var(--ink); }}
.bell u {{ position:absolute; left:98px; top:0px; width:24px; height:30px; border-radius:12px; background:var(--ink); }}
.row {{ display:flex; align-items:center; gap:70px; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{END}" data-width="1920" data-height="1080">
  <audio id="vo" src="assets/narration.wav" data-start="0" data-duration="{round(seg[-1]['end'], 3)}" data-track-index="9"></audio>

  <div id="s1" class="clip" data-start="{S[0]}" data-duration="{d[0]}" data-track-index="0">
    <div class="big" style="font-size:150px"><span class="word">ĐỌC</span><span class="word">SÁCH</span></div>
    <div class="big" style="font-size:150px;color:var(--accent)"><span class="word w2">MỖI</span><span class="word w2">NGÀY?</span></div>
    <div id="s1b" class="sub"><span class="pill">3 thói quen nhỏ</span></div>
  </div>

  <div id="s2" class="clip" data-start="{S[1]}" data-duration="{d[1]}" data-track-index="0">
    <div class="num">1</div>
    <div class="row"><div id="c10" class="counter">0</div><div class="head">trang<br/>mỗi tối</div></div>
    <div id="s2b" class="sub">Đều đặn &gt; số lượng</div>
  </div>

  <div id="s3" class="clip" data-start="{S[2]}" data-duration="{d[2]}" data-track-index="0">
    <div class="num">2</div>
    <div class="head">Đặt sách nơi dễ thấy</div>
    <div style="margin-top:50px"><span class="book b1"></span><span class="book b2" style="background:var(--accent);border-left-color:#A63D20"></span><span class="book b3" style="background:#6A994E;border-left-color:#3F6630"></span></div>
    <div class="shelf"></div>
    <div id="s3b" style="margin-top:44px"><span class="pill">đầu giường</span><span class="pill">bàn làm việc</span></div>
  </div>

  <div id="s4" class="clip" data-start="{S[3]}" data-duration="{d[3]}" data-track-index="0">
    <div class="num">3</div>
    <div class="row"><div class="bell"><u></u><b></b><i></i><s id="cross"></s></div><div class="head">Tắt<br/>thông báo</div></div>
    <div id="s4b" class="sub">20 phút tập trung</div>
    <div class="bar"><i id="t20"></i></div>
  </div>

  <div id="s5" class="clip" data-start="{S[4]}" data-duration="{d[4]}" data-track-index="0">
    <div class="sub" style="margin:0 0 10px">Sau 1 tháng</div>
    <div class="row"><div id="c300" class="counter">0</div><div class="head">trang</div></div>
    <div id="go" class="big" style="font-size:110px;color:var(--accent);margin-top:30px">Bắt đầu tối nay!</div>
  </div>
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
const S = {json.dumps(S)}, D = {json.dumps(d)};
// 1. hook: words pop, then the pill
tl.fromTo("#s1 .big", {{ scale: 1.08 }}, {{ scale: 1, duration: 0.8, ease: "power2.out" }}, S[0]);  // visible at 0 s (thumbnail)
tl.from("#s1 .w2", {{ y: 80, opacity: 0, duration: 0.35, stagger: 0.16, ease: "back.out(2)" }}, S[0] + 0.5);
tl.from("#s1b", {{ scale: 0.6, opacity: 0, duration: 0.4, ease: "back.out(2)" }}, S[0] + 1.9);
// 2. ten pages: counter
const c10 = {{ v: 0 }};
tl.from("#s2 .num", {{ x: -120, opacity: 0, duration: 0.4, ease: "power3.out" }}, S[1]);
tl.from("#s2 .row", {{ y: 60, opacity: 0, duration: 0.4, ease: "power3.out" }}, S[1] + 0.15);
tl.to(c10, {{ v: 10, duration: 1.2, ease: "power1.out", onUpdate: () => {{ document.getElementById("c10").textContent = Math.round(c10.v); }} }}, S[1] + 0.3);
tl.from("#s2b", {{ y: 30, opacity: 0, duration: 0.4 }}, S[1] + D[1] * 0.55);
// 3. books drop onto the shelf
tl.from("#s3 .num", {{ x: -120, opacity: 0, duration: 0.4, ease: "power3.out" }}, S[2]);
tl.from("#s3 .head", {{ y: 50, opacity: 0, duration: 0.4 }}, S[2] + 0.1);
tl.from("#s3 .book", {{ y: -260, opacity: 0, duration: 0.45, stagger: 0.18, ease: "bounce.out" }}, S[2] + 0.5);
tl.from("#s3b .pill", {{ scale: 0.5, opacity: 0, duration: 0.35, stagger: 0.5, ease: "back.out(2)" }}, S[2] + D[2] * 0.5);
// 4. bell crossed out, 20-minute bar
tl.from("#s4 .num", {{ x: -120, opacity: 0, duration: 0.4, ease: "power3.out" }}, S[3]);
tl.from("#s4 .row", {{ y: 50, opacity: 0, duration: 0.4 }}, S[3] + 0.1);
gsap.set("#cross", {{ rotation: -38, scaleX: 0, transformOrigin: "50% 50%" }});
tl.to("#cross", {{ scaleX: 1, duration: 0.35, ease: "power2.out" }}, S[3] + 0.9);
tl.from("#s4b", {{ y: 30, opacity: 0, duration: 0.4 }}, S[3] + D[3] * 0.5);
tl.to("#t20", {{ scaleX: 1, duration: D[3] * 0.45, ease: "none" }}, S[3] + D[3] * 0.5);
// 5. three hundred pages, call to action
const c300 = {{ v: 0 }};
tl.from("#s5 .row", {{ scale: 0.8, opacity: 0, duration: 0.4 }}, S[4] + 0.1);
tl.to(c300, {{ v: 300, duration: 1.6, ease: "power2.out", onUpdate: () => {{ document.getElementById("c300").textContent = Math.round(c300.v); }} }}, S[4] + 0.3);
tl.from("#go", {{ scale: 0.4, opacity: 0, duration: 0.45, ease: "back.out(2.5)" }}, S[4] + D[4] * 0.55);
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
"""
open(os.path.join(P, "index.html"), "w", encoding="utf-8").write(html)
print("wrote", os.path.join(P, "index.html"), "duration", END, "starts", S)
