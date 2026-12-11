// Bạch Tuyết — cảnh 3D ngắn dựng từ timeline.json (prep3d.py --story stories/bach-tuyet): trang sách mở đầu, lật sang
// buổi sáng trong rừng trước nhà tranh, cạnh cây táo; bà lão (hoàng hậu cải trang) mời Bạch Tuyết quả táo đỏ.
// Tạo hình riêng của kênh (không theo phim hoạt hình có bản quyền). Chỉ dùng hàm của kit cine3d/opus3d (_kit).
// Hợp đồng Lemo-Opuscar: window.DUR, window.render(t), window.READY, window.EV, window.TEXTS; URL: style, q=draft, from, to, cam.
import * as THREE from 'three';
import { createStudio } from './_kit/engine/studio.js';
import { makeAdult, ADULT_FACES as FX, mixFace, AP } from './_kit/engine/kit/adult.js';
import { makeTerrain, makeHut, makeFruitTree, makeGrass, makeHills, makeClouds, makeFence, makeRocks } from './_kit/engine/kit/sets.js';
import { blinkAt, talkFromEnv } from './_kit/engine/kit/motion.js';

const q = new URLSearchParams(location.search);
const TL = await (await fetch('timeline.json')).json();
const FROM = +(q.get('from') ?? 0), TO = +(q.get('to') ?? TL.dur);
const S = await createStudio({ style: q.get('style') || TL.style || 'stylized', kit: '_kit/', quality: q.get('q') === 'draft' ? 'draft' : 'final' });
const { scene, M, G, mk, group } = S;
const V = (...a) => new THREE.Vector3(...a);
const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const add = x => { for (const o of [x.group, x.mesh]) if (o && !o.parent) scene.add(o); return x; };

// —— bối cảnh: rừng buổi sáng, nắng xiên từ phải, trời xanh nhạt ——
S.light({ sunDir: V(.7, .75, .55), sunColor: '#fff0d2', sunI: 1.35, hemiSky: '#cfe4f6', hemiGround: '#55703a', hemiI: .8,
  fillDir: V(-.6, .35, .8), fillColor: '#e8f0ff', fillI: .5, rimDir: V(-.3, .6, -1), rimColor: '#fff0c8', rimI: .8,
  fog: { color: '#d8e6ea', near: 16, far: 80 }, zenith: '#86b4e0', horizon: '#e6eff0', glow: .18,
  shadow: { center: V(.1, 0, -1), radius: 5 } });
const ter = add(makeTerrain(S, { flatR: 12, grass: '#6f9e3e', grass2: '#8db04c', dirt: '#a8865a' }));
add(makeHut(S, { p: [.2, 0, -3.3] }));
const tree = add(makeFruitTree(S, { p: [-3.1, 0, -1.3], ry: .6, seed: 11, fruits: 30 }));
tree.group.scale.setScalar(.72);
const appleGeo = G.sphere(.11, 18, 14), appleM = M('fruit', '#c81e2a');
for (const f of tree.fruits.concat(tree.perchFruit)) { f.m.geometry = appleGeo; f.m.material = appleM; f.m.scale.setScalar(1); }
const tree2 = add(makeFruitTree(S, { p: [4.2, 0, -5.5], ry: -1.2, seed: 5, fruits: 0 })); tree2.group.scale.setScalar(.8);
makeGrass(S, { n: 1400, rMin: 1.2, rMax: 22, height: ter.height, avoid: [[.2, -3.3, 2.4], [-.45, -1.05, .5], [.5, -.5, .5]] });
add(makeFence(S, [[2.2, -1.6], [2.9, -.6], [3.4, .6]]));
add(makeRocks(S, [[1.7, .9, .22], [-1.6, .6, .16]]));
add(makeHills(S, {})); const clouds = add(makeClouds(S, {}));

// —— quả táo (một quả, chuyền từ tay bà lão sang tay Bạch Tuyết) ——
const apple = group({ name: 'apple' });
mk(G.sphere(.042, 24, 18), M('fruit', '#c8142a'), { s: [1, .92, 1], parent: apple });
mk(G.cyl(.003, .004, .03, 6), M('bark', '#4a2e1a'), { p: [0, .045, 0], r: [0, 0, .25], parent: apple, outline: false });
mk(G.sphere(.016, 10, 6), M('leaf', '#4f9a3a'), { p: [.014, .05, 0], s: [1.3, .25, .6], r: [0, 0, -.5], parent: apple, outline: false });

// —— nhân vật: Bạch Tuyết (da trắng, môi đỏ, má hồng, tóc đen dài), bà lão lưng còng trùm khăn ——
const BT = V(-.45, 0, -1.05), BL = V(.5, 0, -.5);
const bt = makeAdult(S, { role: 'coDiem', name: 'bachtuyet', colors: {
  skin: '#f6d8c6', hair: '#0d0a0b', robe: '#ebe4d8', robePattern: null, inner: '#efe8dc', belt: 'sash', sashCol: '#b81f2e',
  hat: 'none', hatCol: '#0d0a0b', shoe: '#8a1c26', height: .93, lip: '#cf2438' } });
bt.root.position.copy(BT); bt.root.rotation.y = Math.atan2(BL.x - BT.x, BL.z - BT.z) - .35; scene.add(bt.root);
{ // tóc dài sau lưng, mái thưa, hoa đỏ cài tóc, má hồng
  const hair = M('hair', '#0d0a0b'), H = bt.J.head;
  mk(G.box(.16, .44, .06, { round: .5 }), hair, { p: [0, -.05, -.088], r: [.08, 0, 0], parent: H });
  for (const sx of [-1, 1]) mk(G.box(.045, .3, .05, { round: .6 }), hair, { p: [sx * .075, .0, -.045], r: [.05, 0, sx * .06], parent: H });
  const fl = group({ p: [.068, .175, -.02], parent: H });
  for (let k = 0; k < 5; k++) mk(G.sphere(.014, 10, 8), M('cloth', '#d8243a'), { p: [Math.cos(k * 1.256) * .014, Math.sin(k * 1.256) * .014, 0], s: [1, 1, .5], parent: fl, outline: false });
  mk(G.sphere(.008, 8, 6), M('gold', '#f2c84a'), { p: [0, 0, .006], parent: fl, outline: false });
  const blush = M('skin', '#ff98a4');
  for (const sx of [-1, 1]) mk(G.sphere(.015, 12, 8), blush, { p: [sx * .042, .088, .084], s: [1.1, .6, .3], r: [0, sx * .5, 0], parent: H, outline: false, cast: false });
  for (const ir of bt.F.eyes) ir.parent.scale.setScalar(1.22);           // mắt to hơn, hiền hơn
  for (const b of bt.F.brows) b.g.scale.set(.95, .5, 1);                  // mày thanh mảnh
}
const bl = makeAdult(S, { role: 'dan', name: 'balao', colors: {
  skin: '#cba287', hair: '#d6d2ca', robe: '#2c2234', inner: '#4a3c4c', belt: 'sash', sashCol: '#1a141c', hat: 'khan', hatCol: '#3b2a44',
  shoe: '#1e1a1c', height: .86, heavy: 1.06, female: true, lip: '#8a5a52', age: .6 } });
bl.root.position.copy(BL); bl.root.rotation.y = Math.atan2(BT.x - BL.x, BT.z - BL.z) + .2; scene.add(bl.root);

// —— góc máy (lý do trong ghi chú) ——
const CAMS = {
  wide:  { a: [-.3, 1.55, 4.4], b: [-.2, 1.48, 3.8], t: [-.1, 1.15, -1.6], fov: 38, focus: 4.6, aper: 1.2 },     // mở truyện: nhà tranh, cây táo, hai người
  btMCU: { a: [.42, 1.4, .02], b: [.36, 1.4, -.08], t: [-.45, 1.36, -1.05], fov: 27, focus: 1.3, aper: 3 },       // Bạch Tuyết nói: từ phía bà lão, ngang tầm mắt
  blMCU: { a: [-.66, 1.38, -.52], b: [-.58, 1.36, -.58], t: [.5, 1.16, -.5], fov: 30, focus: 1.15, aper: 3 },       // bà lão nói: từ phía Bạch Tuyết, hơi cao, bà ngước lên
  apple: { off: [.4, .16, .6], off2: [.33, .14, .5], up: .08, fov: 32, focus: .62, aper: 4 },                          // dẫn chuyện: cận quả táo
  two:   { a: [-.05, 1.42, 1.25], b: [.05, 1.46, 1.55], t: [.02, 1.08, -.8], fov: 34, focus: 2.2, aper: 1.5 },       // kết: hai người, nhà tranh phía sau
};

// —— trang sách mở đầu ——
const css = document.createElement('style');
css.textContent = `
.tq-page{position:fixed;inset:0;transform-origin:0 50%;backface-visibility:hidden;z-index:5;
  background:radial-gradient(ellipse at 50% 45%,#f6eedc 0%,#ecdcbc 60%,#d2bc94 100%);box-shadow:inset 0 0 ${innerHeight * .12}px rgba(80,50,20,.4);}
.tq-page .in{position:absolute;inset:6% 9%;border:${innerHeight * .004}px solid #7a1e26;outline:${innerHeight * .0015}px solid #7a1e26;outline-offset:${innerHeight * .008}px;
  display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#2a1a10;font-family:'CormorantGaramond',serif;}
.tq-page .k{font-family:'BeVietnamPro',sans-serif;font-weight:600;letter-spacing:.35em;font-size:${innerHeight * .026}px;color:#8a1e2a;text-transform:uppercase}
.tq-page .t{font-weight:700;font-size:${innerHeight * .1}px;line-height:1.05;margin:${innerHeight * .025}px 0}
.tq-page .s{font-style:italic;font-size:${innerHeight * .038}px;max-width:70%;line-height:1.35}
.tq-page .seal{margin-top:${innerHeight * .045}px;width:${innerHeight * .07}px;height:${innerHeight * .066}px;border-radius:48% 48% 52% 52%;position:relative;
  background:radial-gradient(circle at 35% 35%,#ff6a6a 0%,#c8142a 45%,#7a0a16 100%)}
.tq-page .seal:before{content:'';position:absolute;left:47%;top:-18%;width:6%;height:26%;background:#4a2e1a;border-radius:2px;transform:rotate(12deg)}
.tq-page .seal:after{content:'';position:absolute;left:52%;top:-16%;width:34%;height:18%;background:#4f9a3a;border-radius:0 80% 0 80%;transform:rotate(-18deg)}
.tq-shade{position:fixed;inset:0;z-index:4;pointer-events:none;background:linear-gradient(90deg,rgba(0,0,0,.55),rgba(0,0,0,0) 60%)}
.tq-black{position:fixed;inset:0;z-index:6;background:#000;opacity:0}
.o3-layer{z-index:7}`;
document.head.appendChild(css);
const page = document.createElement('div'); page.className = 'tq-page';
const [kicker, ...rest] = String(TL.title).split(':');
page.innerHTML = `<div class="in"><div class="k">${TL.page_kicker || 'Truyện cổ Grimm'}</div><div class="t">${rest.length ? kicker.trim() : 'Bạch Tuyết'}</div>`
  + `<div class="s">${rest.length ? rest.join(':').trim() : TL.title}</div><div class="seal"></div></div>`;
const shade = document.createElement('div'); shade.className = 'tq-shade';
const black = document.createElement('div'); black.className = 'tq-black';
document.body.append(shade, page, black);
const pin = page.querySelector('.in'), seal = page.querySelector('.seal');

// —— quả táo chuyền tay: khi Bạch Tuyết "take" được nửa giây thì táo sang tay cô ——
const firstTake = TL.lines.find(L => L.speaker === 'bachtuyet' && (L.action === 'take' || L.action === 'admire'));
const handoff = firstTake ? firstTake.t0 + (firstTake.action === 'take' ? .55 : 0) : 1e9;
function placeApple(T) {
  if (T < handoff) bl.hold(apple, 'R', { p: [0, -.075, .045], r: [0, 0, 0] });
  else bt.hold(apple, 'R', { p: [0, -.075, .045], r: [0, 0, 0] });
}

// —— diễn xuất theo câu thoại ——
const lineAt = T => TL.lines.find(L => T >= L.t0 - .05 && T <= L.t1 + .05);
const lastOf = (T, who) => [...TL.lines].reverse().find(L => L.t0 <= T && L.speaker === who);
const lastLine = T => [...TL.lines].reverse().find(L => L.t0 <= T) || TL.lines[0];
const ladyHands = { ikL: [.05, -.16, .17], ikR: [-.05, -.16, .17], poleL: [.6, -1, -.2], poleR: [-.6, -1, -.2], curlL: .45, curlR: .45 };
function btPose(T, act, k) {
  const st = AP.merge(AP.stand(T), ladyHands, { head: [.03 + .02 * Math.sin(T * .6), .03 * Math.sin(T * .27), .06] });
  const hasApple = T >= handoff;
  if (act === 'wave' && !hasApple) return AP.mix(st, AP.merge(st, { ikR: [-.2 + .05 * Math.sin(T * 9), .34, .2], poleR: [-.6, -.4, -.4], curlR: .1, head: [-.02, 0, .1] }), k);
  const reach = AP.merge(st, { ikR: [-.1, .04, .44], poleR: [-.6, -1, -.2], curlR: .3, spine: [.07, .05, 0], head: [.1, 0, .04] });
  if (act === 'take' && !hasApple) return AP.mix(st, reach, k);
  if (hasApple) {   // vừa nhận: tay rút về trước ngực (0,6 s) rồi nâng táo lên ngắm, không giật
    const hold = AP.merge(st, { ikR: [-.03, .02, .24], poleR: [-.6, -1, -.2], curlR: .6 });
    const gaze = AP.merge(st, { ikR: [-.02, .16, .26], poleR: [-.6, -1, -.2], curlR: .6, head: [.16, -.05, .1] });
    const back = ease((T - handoff) / .6), look = ease((T - handoff - .4) / .9);
    return AP.mix(act === 'take' ? reach : st, AP.mix(hold, gaze, look), back);
  }
  return st;
}
function blPose(T, act, k) {
  const st = AP.merge(AP.stand(T), { spine: [.26, 0, 0], chest: [.1, 0, 0], neck: [-.12, 0, 0], head: [-.16, 0, 0], ikL: [.05, -.12, .2], poleL: [.6, -1, -.2], curlL: .5 });
  const holdOut = T < handoff, drop = ease((T - handoff) / .7);     // trao xong: tay hạ dần trong 0,7 s
  const armOut = AP.merge(AP.offerR, { shR: [.55, -.15, .25], elR: [.9] }), armDown = { shR: [.12, 0, .12], elR: [.55], wrR: [0, .3, 0], curlR: .45, thumbR: .3 };
  const arm = holdOut ? armOut : AP.mix(AP.merge(armOut, { wrR: armOut.wrR }), armDown, drop);
  if (act === 'offer' && holdOut) return AP.mix(AP.merge(st, arm), AP.merge(st, AP.offerR, { spine: [.32, -.05, 0] }), k);
  if (act === 'lean') return AP.mix(AP.merge(st, arm), AP.merge(st, arm, { spine: [.4, .08, 0], head: [-.25, .1, .06] }), k);
  return AP.merge(st, arm);
}
function actorsAt(T) {
  const L = lineAt(T), P = lastLine(T);
  const pb = lastOf(T, 'bachtuyet'), pl = lastOf(T, 'balao');
  const kb = pb ? ease((T - pb.t0 + .15) / .45) * (pb === P ? 1 : 1 - ease((T - pb.t1 - .6) / .5)) : 0;
  const kl = pl ? ease((T - pl.t0 + .15) / .45) * (pl === P ? 1 : 1 - ease((T - pl.t1 - .6) / .5)) : 0;
  placeApple(T);
  bt.pose(btPose(T, pb ? pb.action : 'stand', kb));
  bl.pose(blPose(T, pl ? pl.action : 'stand', kl));
  const talkB = L && L.speaker === 'bachtuyet' ? talkFromEnv(L.lip, T, L.t0) : 0, talkL = L && L.speaker === 'balao' ? talkFromEnv(L.lip, T, L.t0) : 0;
  const fB = P.speaker === 'bachtuyet' ? FX[P.face] : FX[P.react] || FX.curious, fL = P.speaker === 'balao' ? FX[P.face] : FX[P.react] || FX.sly;
  bt.face({ ...mixFace(FX.curious, fB, ease((T - P.t0 + .2) / .4)), talk: talkB, blink: blinkAt(T, 3), lookX: .5, lookY: -.2 });
  bl.face({ ...mixFace(FX.sly, fL, ease((T - P.t0 + .2) / .4)), talk: talkL, blink: blinkAt(T, 7), lookX: -.4, lookY: .35 });
}

const shotAt = T => TL.shots.find(s => T >= s.t0 && T < s.t1) || TL.shots[TL.shots.length - 1];
const subAt = T => TL.subs.find(s => T >= s.t0 && T < s.t1);
const tmp = new THREE.Vector3();

window.DUR = +(TO - FROM).toFixed(6);
window.EV = TL.ev.filter(e => e.t >= FROM && e.t < TO).map(e => ({ ...e, t: e.t - FROM }));
window.TEXTS = [TL.title, ...TL.lines.map(L => L.text)];
window.render = t => {
  const T = FROM + t, sh = shotAt(T), name = q.get('cam') || sh.cam, C = CAMS[name] || CAMS.wide, u = ease((T - sh.t0) / Math.max(.5, sh.t1 - sh.t0));
  actorsAt(T);
  tree.sway?.(T, .6); tree2.sway?.(T, .6); clouds.drift?.(T);
  if (name === 'apple') {   // máy bám quả táo ở thời điểm đầu shot (khung ổn định), dịch nhẹ vào gần
    scene.updateMatrixWorld(true); apple.getWorldPosition(tmp); const p = tmp.toArray();
    S.cam({ pos: p.map((v, i) => v + lerp(C.off[i], C.off2[i], u)), target: [p[0], p[1] + C.up, p[2]], fov: C.fov, focus: C.focus, aper: C.aper });
  } else S.cam({ pos: C.a.map((v, i) => lerp(v, C.b[i], u)), target: C.t, fov: C.fov, focus: C.focus, aper: C.aper });
  const pt = ease((T - TL.page.turn0) / (TL.page.turn1 - TL.page.turn0));
  page.style.display = pt >= 1 ? 'none' : 'block';
  page.style.transform = `perspective(${innerWidth * 1.4}px) rotateY(${-pt * 100}deg)`;
  page.style.filter = `brightness(${1 - pt * .45})`;
  pin.style.transform = `scale(${1 + .06 * ease(T / TL.page.turn1)})`;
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
