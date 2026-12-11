// Trạng Quỳnh — cảnh 3D ngắn dựng từ timeline.json (prep3d.py): trang sách mở đầu, lật sang cảnh 3D ở gian giữa nhà Trạng,
// chúa ngồi sập ăn cơm, Quỳnh đứng hầu. Chỉ dùng hàm của kit cine3d/opus3d (_kit → cine3d/opus3d).
// Hợp đồng Lemo-Opuscar: window.DUR, window.render(t), window.READY, window.EV, window.TEXTS; URL: style, q=draft, from, to.
import * as THREE from 'three';
import { createStudio } from './_kit/engine/studio.js';
import { makeAdult, ADULT_FACES as FX, mixFace, AP } from './_kit/engine/kit/adult.js';
import { makeSet } from './_kit/engine/kit/court.js';
import { blinkAt, talkFromEnv } from './_kit/engine/kit/motion.js';

const q = new URLSearchParams(location.search);
const TL = await (await fetch('timeline.json')).json();
const FROM = +(q.get('from') ?? 0), TO = +(q.get('to') ?? TL.dur);
const S = await createStudio({ style: q.get('style') || TL.style || 'stylized', kit: '_kit/', quality: q.get('q') === 'draft' ? 'draft' : 'final' });
const { scene } = S;
const V = (...a) => new THREE.Vector3(...a);
const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };

// —— bối cảnh và ánh sáng: nắng chiều từ sân (phía +x) rọi vào gian giữa ——
const set = makeSet(S, { railGap: false, skyCol: '#e9d7b4' });
S.light({ sunDir: V(1, .55, .35), sunColor: '#ffd9a0', sunI: 1.25, hemiSky: '#f3dcb8', hemiGround: '#5a3a26', hemiI: .75,
  fillDir: V(-.5, .35, .9), fillColor: '#ffe6c8', fillI: .55, rimDir: V(-.4, .6, -1), rimColor: '#ffc27a', rimI: .9,
  fog: { color: '#2a1a12', near: 9, far: 30 }, zenith: '#e8d2a8', horizon: '#f2e2c2', glow: .25,
  shadow: { center: V(.3, 0, -.6), radius: 4.2 } });
set.riceBowl.visible = false; set.chopsTray.visible = false;   // chúa cầm bát và đũa trên tay

// —— nhân vật ——
const chua = makeAdult(S, { role: 'chua', seated: true, seatY: .507, name: 'chua' });
chua.root.position.set(0, 0, -1.38); chua.root.rotation.y = .22; scene.add(chua.root);
chua.hold(set.handBowl, 'L', { p: [0, -.05, .035], r: [Math.PI / 2, 0, 0] });
chua.hold(set.chopsticks, 'R', { p: [0, -.04, .03], r: [.3, 0, -.2] });
const QP = V(.95, 0, .3);
const quynh = makeAdult(S, { role: 'quynh', name: 'quynh' });
quynh.root.position.copy(QP); quynh.root.rotation.y = Math.atan2(0 - QP.x, -1.38 - QP.z) + .25; scene.add(quynh.root);

// —— góc máy (lý do trong ghi chú) ——
const CAMS = {
  wide:     { a: [-.7, 1.7, 3.7], b: [-.5, 1.58, 3.05], t: [.3, .85, -.85], fov: 36, focus: 4.2, aper: 1.2 },   // toàn cảnh mở truyện: nhà, sập, hai người
  chuaMCU:  { a: [.82, 1.22, .2],  b: [.72, 1.2, .02], t: [0, 1.05, -1.32], fov: 30, focus: 1.6, aper: 3 },      // chúa nói: nhìn từ phía Quỳnh, ngang tầm người ngồi
  quynhMCU: { a: [-.42, 1.14, -1.08], b: [-.3, 1.16, -.9], t: [.95, 1.34, .3], fov: 30, focus: 1.9, aper: 3 },     // Quỳnh nói: từ chỗ chúa ngước lên
  tray:     { a: [.5, .98, -.02], b: [.42, .92, -.12], t: [-.02, .66, -.62], fov: 32, focus: .72, aper: 4 },      // dẫn chuyện: mâm cơm, lọ tương "大風"
  two:      { a: [-1.35, 1.3, 1.15], b: [-1.6, 1.36, 1.4], t: [.45, .98, -.55], fov: 36, focus: 2.4, aper: 1.5 },   // kết: cả hai trong khung, khoảng thở
};

// —— trang sách mở đầu (DOM, chụp cùng khung hình) ——
const css = document.createElement('style');
css.textContent = `
.tq-page{position:fixed;inset:0;transform-origin:0 50%;backface-visibility:hidden;z-index:5;
  background:radial-gradient(ellipse at 50% 45%,#f4e8cc 0%,#ead9b2 60%,#cdb488 100%);box-shadow:inset 0 0 ${innerHeight * .12}px rgba(80,50,20,.45);}
.tq-page .in{position:absolute;inset:6% 9%;border:${innerHeight * .004}px solid #6b2a18;outline:${innerHeight * .0015}px solid #6b2a18;outline-offset:${innerHeight * .008}px;
  display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#2a1a10;font-family:'CormorantGaramond',serif;}
.tq-page .k{font-family:'BeVietnamPro',sans-serif;font-weight:600;letter-spacing:.35em;font-size:${innerHeight * .026}px;color:#7a2a18;text-transform:uppercase}
.tq-page .t{font-weight:700;font-size:${innerHeight * .1}px;line-height:1.05;margin:${innerHeight * .025}px 0}
.tq-page .s{font-style:italic;font-size:${innerHeight * .038}px;max-width:70%;line-height:1.35}
.tq-page .seal{margin-top:${innerHeight * .04}px;width:${innerHeight * .07}px;height:${innerHeight * .07}px;background:#a3261a;color:#f4e8cc;
  font:700 ${innerHeight * .036}px 'Noto Serif CJK TC',serif;display:flex;align-items:center;justify-content:center;border-radius:6%}
.tq-shade{position:fixed;inset:0;z-index:4;pointer-events:none;background:linear-gradient(90deg,rgba(0,0,0,.55),rgba(0,0,0,0) 60%)}
.tq-black{position:fixed;inset:0;z-index:6;background:#000;opacity:0}
.o3-layer{z-index:7}`;
document.head.appendChild(css);
const page = document.createElement('div'); page.className = 'tq-page';
const [kicker, ...rest] = String(TL.title).split(':');
page.innerHTML = `<div class="in"><div class="k">Truyện dân gian Việt Nam</div><div class="t">${rest.length ? kicker.trim() : 'Trạng Quỳnh'}</div>`
  + `<div class="s">${rest.length ? rest.join(':').trim() : TL.title}</div><div class="seal">狀</div></div>`;
const shade = document.createElement('div'); shade.className = 'tq-shade';
const black = document.createElement('div'); black.className = 'tq-black';
document.body.append(shade, page, black);
const pin = page.querySelector('.in'), seal = page.querySelector('.seal');

// —— diễn xuất theo câu thoại ——
const lineAt = T => TL.lines.find(L => T >= L.t0 - .05 && T <= L.t1 + .05);
const lastLine = T => [...TL.lines].reverse().find(L => L.t0 <= T) || TL.lines[0];
function chuaPose(T, act, k) {
  const base = { ...AP.seatRest, head: [.05, -.12, 0] };
  const bowlL = { ikL: [.07, .06, .3], poleL: [.6, -1, -.2] };
  const rest = { ...bowlL, ikR: [-.1, .1, .3], poleR: [-.6, -1, -.2] };
  if (act === 'eat') {   // gắp từ bát lên miệng, nhịp ~0,62 s
    const c = .5 - .5 * Math.cos(T / .62 * Math.PI * 2);
    return AP.mix(AP.merge(base, rest), AP.merge(base, bowlL, { ikR: [lerp(-.06, -.03, c), lerp(.1, .3, c), lerp(.3, .2, c)], poleR: [-.6, -1, -.2],
      head: [lerp(.05, -.05, c), -.12, 0], spine: [.04, 0, 0] }), k);
  }
  if (act === 'lean') return AP.mix(AP.merge(base, rest), AP.merge(base, rest, { spine: [.16, .1, 0], head: [.12, .05, .04] }), k);
  return AP.merge(base, rest);
}
function quynhPose(T, act, k) {
  const st = AP.stand(T);
  if (act === 'bow') return AP.mix(st, AP.merge(st, { ikL: [.035, -.04, .21], ikR: [-.035, -.04, .21], poleL: [.5, -1, -.3], poleR: [-.5, -1, -.3], curlL: .55, curlR: .55,
    spine: [.3, 0, 0], chest: [.08, 0, 0], head: [.2, 0, 0] }), k);
  if (act === 'offer') return AP.mix(st, AP.merge(st, AP.offerR, { spine: [.08, -.06, 0] }), k);
  if (act === 'lean') return AP.mix(st, AP.merge(st, { ikL: [.035, -.04, .21], ikR: [-.035, -.04, .21], poleL: [.5, -1, -.3], poleR: [-.5, -1, -.3], curlL: .55, curlR: .55,
    spine: [.12, .05, .03], head: [.06, .1, .08] }), k);
  return st;
}
function actorsAt(T) {
  const L = lineAt(T), P = lastLine(T);
  const k = ease((T - P.t0 + .15) / .45) * (1 - ease((T - P.t1 - .6) / .5));
  const cAct = P.speaker === 'chua' ? P.action : 'eat', qAct = P.speaker === 'quynh' ? P.action : 'stand';
  chua.pose(chuaPose(T, cAct, P.speaker === 'chua' ? k : 1));
  quynh.pose(quynhPose(T, qAct, k));
  const talkC = L && L.speaker === 'chua' ? talkFromEnv(L.lip, T, L.t0) : 0, talkQ = L && L.speaker === 'quynh' ? talkFromEnv(L.lip, T, L.t0) : 0;
  const fC = P.speaker === 'chua' ? FX[P.face] : FX[P.react] || FX.savor, fQ = P.speaker === 'quynh' ? FX[P.face] : FX[P.react] || FX.sly;
  chua.face({ ...mixFace(FX.savor, fC, ease((T - P.t0 + .2) / .4)), talk: talkC, blink: blinkAt(T, 2), lookX: .6, lookY: .15 });
  quynh.face({ ...mixFace(FX.humble, fQ, ease((T - P.t0 + .2) / .4)), talk: talkQ, blink: blinkAt(T, 5), lookX: -.4, lookY: -.3 });
}

const shotAt = T => TL.shots.find(s => T >= s.t0 && T < s.t1) || TL.shots[TL.shots.length - 1];
const subAt = T => TL.subs.find(s => T >= s.t0 && T < s.t1);

window.DUR = +(TO - FROM).toFixed(6);
window.EV = TL.ev.filter(e => e.t >= FROM && e.t < TO).map(e => ({ ...e, t: e.t - FROM }));
window.TEXTS = [TL.title, ...TL.lines.map(L => L.text)];
window.render = t => {
  const T = FROM + t, sh = shotAt(T), C = CAMS[q.get('cam') || sh.cam] || CAMS.wide, u = ease((T - sh.t0) / Math.max(.5, sh.t1 - sh.t0));
  actorsAt(T);
  set.smoke?.(T, S.camera);
  S.cam({ pos: C.a.map((v, i) => lerp(v, C.b[i], u)), target: C.t, fov: C.fov, focus: C.focus, aper: C.aper });
  // trang sách: đứng yên, rồi lật sang trái như giở trang, để lộ cảnh 3D
  const pt = ease((T - TL.page.turn0) / (TL.page.turn1 - TL.page.turn0));
  page.style.display = pt >= 1 ? 'none' : 'block';
  page.style.transform = `perspective(${innerWidth * 1.4}px) rotateY(${-pt * 100}deg)`;
  page.style.filter = `brightness(${1 - pt * .45})`;
  pin.style.transform = `scale(${1 + .06 * ease(T / TL.page.turn1)})`;     // trang sách tiến chậm vào máy (không đứng hình)
  pin.style.opacity = .35 + .65 * ease(T / .5);
  seal.style.transform = `scale(${lerp(1.8, 1, ease((T - .7) / .25))}) rotate(${lerp(-12, -4, ease((T - .7) / .25))}deg)`;
  seal.style.opacity = ease((T - .7) / .12);
  shade.style.opacity = pt > 0 && pt < 1 ? Math.sin(pt * Math.PI) : 0;
  const s = subAt(T); S.ui.sub(s ? s.text : '');
  black.style.opacity = clamp((T - (TL.dur - .5)) / .5);
  S.frame();
};
await S.ready();
window.render(0);
{ const gl = S.renderer.getContext(), px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }   // chờ SwiftShader dịch shader xong
window.READY = true;
