// 3D Shorts (9:16, 30 fps): one scene for every series, driven by timeline.json (prep_shorts.py).
// Set by series (court, village, mekong, street, coast), cast from the series pack, acting from each line's action/face/prop,
// cameras worked out from where people stand. Only the cine3d/opus3d kit (_kit) and three.js.
// Lemo-Opuscar contract: window.DUR, window.render(t), window.READY, window.EV, window.TEXTS; URL: style, q=draft, from, to, cam.
import * as THREE from 'three';
import { createStudio } from './_kit/engine/studio.js';
import { makeAdult, ADULT_FACES as FX, mixFace, AP } from './_kit/engine/kit/adult.js';
import { makeSet } from './_kit/engine/kit/court.js';
import { makeTerrain, makeHut, makeFruitTree, makeBamboo, makeHaystack, makeFence, makeRocks, makeGrass, makeHills, makeClouds, makeSea } from './_kit/engine/kit/sets.js';
import { blinkAt, talkFromEnv } from './_kit/engine/kit/motion.js';

const q = new URLSearchParams(location.search);
const TL = await (await fetch('timeline.json')).json();
const FROM = +(q.get('from') ?? 0), TO = +(q.get('to') ?? TL.dur);
const S = await createStudio({ style: q.get('style') || TL.style || 'stylized', kit: '_kit/', quality: q.get('q') === 'draft' ? 'draft' : 'final' });
const { scene, M, G, mk, group } = S;
const V = (...a) => new THREE.Vector3(...a);
const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const add = x => { for (const o of [x?.group, x?.mesh, x?.root]) if (o && !o.parent) scene.add(o); return x; };
const W = innerWidth, H = innerHeight;

// —— light by time of day ——
const LIGHT = {
  afternoon: { sunDir: V(1, .55, .35), sunColor: '#ffd9a0', sunI: 1.25, hemiSky: '#f3dcb8', hemiGround: '#5a3a26', hemiI: .75, fillDir: V(-.5, .35, .9),
    fillColor: '#ffe6c8', fillI: .55, rimDir: V(-.4, .6, -1), rimColor: '#ffc27a', rimI: .9, zenith: '#e8d2a8', horizon: '#f2e2c2', glow: .25 },
  noon: { sunDir: V(.45, .9, .4), sunColor: '#fff4dc', sunI: 1.35, hemiSky: '#d6e8f6', hemiGround: '#6a6a3a', hemiI: .85, fillDir: V(-.6, .4, .8),
    fillColor: '#eef4ff', fillI: .5, rimDir: V(-.3, .6, -1), rimColor: '#fff2d0', rimI: .7, zenith: '#7eb0de', horizon: '#e4eef2', glow: .15 },
  golden: { sunDir: V(-.9, .32, -.35), sunColor: '#ffb066', sunI: 1.45, hemiSky: '#f2c8a0', hemiGround: '#4a3a22', hemiI: .7, fillDir: V(.6, .35, .9),
    fillColor: '#ffd8b8', fillI: .5, rimDir: V(-.8, .4, -1), rimColor: '#ff9a4a', rimI: 1.2, zenith: '#7a8ec2', horizon: '#ffc48a', glow: .45 },
  morning: { sunDir: V(.7, .6, .6), sunColor: '#fff0dc', sunI: 1.2, hemiSky: '#d8e8f2', hemiGround: '#5a5a4a', hemiI: .85, fillDir: V(-.6, .35, .8),
    fillColor: '#e8f0ff', fillI: .55, rimDir: V(-.3, .6, -1), rimColor: '#fff0c8', rimI: .8, zenith: '#8ab8e2', horizon: '#eaf2f2', glow: .2 },
}[TL.time] || {};
S.light({ ...LIGHT, exposure: 1.12, fillI: (LIGHT.fillI || .5) * 1.35, fog: { color: TL.set === 'court' ? '#2a1a12' : '#d8e2e6', near: TL.set === 'court' ? 9 : 18, far: TL.set === 'court' ? 30 : 90 },
  shadow: { center: V(0, 0, 0), radius: 4.5 } });

// —— sets ——
let C0 = V(0, 0, 0);                         // where the cast stands
const anim = [];
function ground(col, w, d, z) { return mk(G.box(w, .3, d, { sharp: true }), M('stone', col, { noTex: true }), { p: [0, -.15, z], cast: false, outline: false }); }
function boat(p, ry, col = '#5a3a22') {
  const g = group({ p, r: [0, ry, 0] }); scene.add(g);
  mk(G.box(2.6, .22, .62, { round: .4 }), M('wood', col), { p: [0, .08, 0], parent: g });
  mk(G.box(2.3, .06, .5, { sharp: true }), M('wood', '#3a2416'), { p: [0, .2, 0], parent: g, outline: false });
  return g;
}
if (TL.set === 'court') {
  const set = makeSet(S, { railGap: false, skyCol: '#e9d7b4' });
  for (const k of ['riceBowl', 'chopsTray', 'handBowl', 'chopsticks', 'jar', 'label']) if (set[k]) set[k].visible = false;
  C0 = V(.15, 0, .25); anim.push(T => set.smoke?.(T, S.camera));
} else if (TL.set === 'village') {
  const ter = add(makeTerrain(S, { flatR: 12, grass: '#7aa046', grass2: '#94b456', dirt: '#b08a5a' }));
  add(makeHut(S, { p: [.8, 0, -3.8], ry: -.15 }));
  add(makeHaystack(S, { p: [-2.6, 0, -2.9] })); add(makeHaystack(S, { p: [-3.4, 0, -3.8] }));
  add(makeBamboo(S, { p: [-4.6, 0, -6], n: 12, seed: 4 })); add(makeBamboo(S, { p: [4.6, 0, -5.2], n: 10, seed: 9 }));
  add(makeFence(S, [[-1.6, -2.4], [-.2, -2.7], [1.4, -2.5]]));
  add(makeFruitTree(S, { p: [3.4, 0, -2.2], ry: .4, seed: 7, fruits: 0 })).group.scale.setScalar(.8);
  makeGrass(S, { n: 1100, rMin: 1.6, rMax: 20, height: ter.height, avoid: [[.8, -3.8, 2.4], [0, 0, 1.6]] });
  add(makeHills(S, {})); anim.push(add(makeClouds(S, {})).update || (() => {}));
} else if (TL.set === 'mekong') {
  ground('#6f7440', 16, 6, 1.6);
  const sea = add(makeSea(S, { p: [0, -.38, 0], color: '#5a6a3c', size: 120 })); anim.push(T => sea.update?.(T));
  mk(G.box(30, .5, 6, { sharp: true }), M('stone', '#4a5a2a', { noTex: true }), { p: [0, -.1, -13], cast: false, outline: false });
  for (const [x, z, s] of [[-6, -12, 3], [-2, -13, 5], [3, -12.5, 8], [7, -13, 11], [11, -12, 2], [-10, -12.5, 6]])
    add(makeBamboo(S, { p: [x, 0, z], n: 7, seed: s, color: '#8a7a5a', leaf: '#4a6a2a' }));
  add(makeHut(S, { p: [-3.2, 0, .2], ry: .9 }));
  boat([1.9, -.3, -2.6], .15);
  add(makeFruitTree(S, { p: [3.6, 0, -1.4], ry: .2, seed: 3, fruits: 0 })).group.scale.setScalar(.7);
  add(makeRocks(S, [[1.6, -1.1, .18], [-1, -1.2, .14]]));
  anim.push(add(makeClouds(S, {})).update || (() => {}));
} else if (TL.set === 'street') {
  ground('#9a8a76', 20, 12, -1);
  const walls = ['#d8b25e', '#c89a6a', '#e0cfa0', '#b8865a', '#d6c08a', '#c4a878'];
  for (let i = -4; i <= 4; i++) {
    const x = i * 2.25, h = 2.9 + (i % 2 ? .5 : 0), g = group({ p: [x, 0, -3.4] }); scene.add(g);
    mk(G.box(2.15, h, 1.8, { round: .04 }), M('stone', walls[(i + 4) % walls.length]), { p: [0, h / 2, 0], parent: g });
    mk(G.box(2.4, .16, 2.3, { round: .2 }), M('ceramic', '#7a3a26'), { p: [0, h + .08, .1], r: [.08, 0, 0], parent: g });
    mk(G.box(.9, 1.7, .06, { sharp: true }), M('wood', '#4a2a18'), { p: [-.3, .85, .91], parent: g, outline: false });
    mk(G.box(.5, .55, .05, { sharp: true }), M('wood', '#2f4a3a'), { p: [.55, h - .9, .91], parent: g, outline: false });
    mk(G.box(2.2, .06, .7, { sharp: true }), M('cloth', ['#8a2a22', '#2a4a6a', '#6a5a2a'][(i + 9) % 3]), { p: [0, 2.05, 1.2], r: [-.35, 0, 0], parent: g, outline: false });
  }
  const st = group({ p: [-1.9, 0, -1.4], r: [0, .3, 0] }); scene.add(st);
  mk(G.box(1.4, .08, .7), M('wood', '#6a4a2a'), { p: [0, .72, 0], parent: st });
  for (const sx of [-.6, .6]) mk(G.box(.06, .72, .6, { sharp: true }), M('wood', '#4a301a'), { p: [sx, .36, 0], parent: st, outline: false });
  for (let k = 0; k < 4; k++) mk(G.cyl(.16, .12, .14, 16), M('wood', '#b08a4a'), { p: [-.45 + k * .3, .83, 0], parent: st });
  add(makeFruitTree(S, { p: [3.2, 0, -2.2], ry: .4, seed: 5, fruits: 0 })).group.scale.setScalar(.75);
  C0 = V(.35, 0, .2);
} else if (TL.set === 'coast') {
  ground('#c9b282', 24, 8, 1.2);
  const sea = add(makeSea(S, { p: [0, -.4, 0], color: '#2a8aa0', size: 300 })); anim.push(T => sea.update?.(T));
  add(makeHut(S, { p: [-2.6, 0, -1.8], ry: .5 }));
  boat([1.8, 0, -1.6], -.4, '#2a4a6a'); boat([3.6, -.32, -4.2], .3, '#7a3a2a');
  add(makeFruitTree(S, { p: [-4.2, 0, -.6], ry: .2, seed: 8, fruits: 0 })).group.scale.setScalar(.85);
  add(makeRocks(S, [[2.6, -1.2, .2], [-1.2, -2.4, .16]]));
  add(makeHills(S, {})); anim.push(add(makeClouds(S, {})).update || (() => {}));
}

// —— props (small, held in the right hand) ——
const PROP = {
  jar: () => { const g = group(); mk(G.lathe([[0, 0], [.05, .005], [.065, .05], [.06, .1], [.035, .125], [.04, .14], [0, .14]], 20), M('ceramic', '#6a3a22'), { parent: g }); return g; },
  bowl: () => { const g = group(); mk(G.lathe([[0, 0], [.03, 0], [.06, .03], [.07, .055], [.064, .056], [.05, .03], [0, .012]], 20), M('ceramic', '#e8e2d2'), { parent: g }); return g; },
  cup: () => { const g = group(); mk(G.cyl(.028, .02, .045, 16), M('ceramic', '#e8e2d2'), { p: [0, .022, 0], parent: g }); return g; },
  scroll: () => { const g = group(); mk(G.box(.16, .2, .006, { sharp: true }), M('cloth', '#efe4c8'), { p: [0, .02, 0], parent: g, outline: false });
    for (const y of [-.08, .12]) mk(G.cyl(.008, .008, .19, 8), M('wood', '#5a3a1a'), { p: [0, y, 0], r: [0, 0, Math.PI / 2], parent: g }); return g; },
  purse: () => { const g = group(); mk(G.sphere(.05, 14, 10), M('cloth', '#8a2a22'), { s: [1, .8, .8], parent: g }); mk(G.torus(.02, .006, 6, 12), M('gold', '#c9a24a'), { p: [0, .04, 0], parent: g }); return g; },
  fish: () => { const g = group(); mk(G.sphere(.05, 14, 10), M('fruit', '#8a9aa0'), { s: [2.2, .8, .45], parent: g }); mk(G.cone(.035, .06, 8), M('fruit', '#7a8a90'), { p: [-.13, 0, 0], r: [0, 0, Math.PI / 2], s: [1, 1, .3], parent: g }); return g; },
  basket: () => { const g = group(); mk(G.lathe([[0, 0], [.08, .005], [.11, .08], [.1, .085], [.075, .01], [0, .01]], 18), M('wood', '#b08a4a'), { p: [0, -.08, 0], parent: g }); return g; },
  fruit: () => { const g = group(); mk(G.sphere(.04, 16, 12), M('fruit', '#d8402a'), { parent: g }); return g; },
  stick: () => { const g = group(); mk(G.cyl(.01, .012, .9, 8), M('wood', '#6a4a2a'), { p: [0, .2, 0], parent: g }); return g; },
  fan: () => { const g = group(); mk(G.cyl(.14, .14, .006, 20, { thetaLength: 2 }), M('cloth', '#e8d6a0'), { p: [0, .1, 0], r: [Math.PI / 2, 0, 0], parent: g, outline: false }); return g; },
  rope: () => { const g = group(); mk(G.torus(.06, .012, 8, 20), M('wood', '#a88a5a'), { parent: g }); return g; },
  bottle: () => { const g = group(); mk(G.lathe([[0, 0], [.04, 0], [.045, .06], [.03, .1], [.012, .14], [.014, .17], [0, .17]], 16), M('ceramic', '#3a5a4a'), { p: [0, -.06, 0], parent: g }); return g; },
};

// —— cast ——
const CAST = {};
for (const [key, c] of Object.entries(TL.cast)) {
  const female = c.role === 'coDiem' || c.colors?.female;
  const a = makeAdult(S, { role: c.role, name: key, colors: c.colors || {} });
  a.root.position.set(C0.x + c.p[0], 0, C0.z + c.p[2]); a.root.rotation.y = c.yaw; scene.add(a.root);
  a.root.traverse(o => {                                        // open cones (conical hats) show their inside from a low camera
    if (o.isMesh && !o.material.isShaderMaterial && o.geometry?.parameters?.openEnded) { o.material = o.material.clone(); o.material.side = THREE.DoubleSide; }
  });
  if (c.hero || c.pretty) {                                     // the leads look their best: bigger, softer eyes; fine brows; a touch of colour
    for (const ir of a.F.eyes) ir.parent.scale.setScalar(female ? 1.2 : 1.1);
    if (female) {
      for (const b of a.F.brows) b.g.scale.set(.95, .55, 1);
      const blush = M('skin', '#ff9aa4');
      for (const sx of [-1, 1]) mk(G.sphere(.015, 12, 8), blush, { p: [sx * .042, .088, .084], s: [1.1, .6, .3], parent: a.J.head, outline: false, cast: false });
    }
  }
  CAST[key] = { a, c, female, home: a.root.position.clone(), yaw: c.yaw, h: (c.colors?.height ?? 1) };
}
const keys = Object.keys(CAST);
const headOf = k => CAST[k].home.clone().add(V(0, 1.6 * CAST[k].h, 0));

// props: visible from their first mention; held by the last character who had it (narrator mentions keep it where it is)
const props = {};
for (const L of TL.lines) if (L.prop !== 'none' && PROP[L.prop] && !props[L.prop]) props[L.prop] = { obj: PROP[L.prop](), first: L.t0 - .3 };
const rest = V(C0.x, .02, C0.z + .55);
function placeProps(T) {
  for (const [name, p] of Object.entries(props)) {
    const owner = [...TL.lines].reverse().find(L => L.t0 - .15 <= T && L.prop === name && L.speaker !== 'narrator');
    p.obj.visible = T >= p.first;
    if (owner && CAST[owner.speaker]) { if (p.owner !== owner.speaker) { CAST[owner.speaker].a.hold(p.obj, 'R', { p: [0, -.075, .045], r: [0, 0, 0] }); p.owner = owner.speaker; } }
    else if (p.owner !== '_rest') { scene.add(p.obj); p.obj.position.copy(rest); p.obj.rotation.set(0, 0, 0); p.owner = '_rest'; }
  }
}

// —— acting ——
const lineAt = T => TL.lines.find(L => T >= L.t0 - .05 && T <= L.t1 + .05);
const lastBy = (T, who) => [...TL.lines].reverse().find(L => L.t0 - .2 <= T && L.speaker === who);
const lastLine = T => [...TL.lines].reverse().find(L => L.t0 <= T) || TL.lines[0];
const lady = { ikL: [.05, -.16, .17], ikR: [-.05, -.16, .17], poleL: [.6, -1, -.2], poleR: [-.6, -1, -.2], curlL: .45, curlR: .45 };
function gesture(T, act, who) {
  const s = Math.sin, base = AP.merge(AP.stand(T + who.length), who.female ? lady : {});
  switch (act) {
    case 'talk': return AP.merge(base, { ikR: [-.13 + .03 * s(T * 2.3), -.06 + .06 * s(T * 3.1), .27], poleR: [-.6, -1, -.2], curlR: .25,
      ikL: [.11, -.1 + .03 * s(T * 2.1 + 1), .22], poleL: [.6, -1, -.2], curlL: .3, head: [.03 * s(T * 2.6), .06 * s(T * .9), .03 * s(T * 1.7)] });
    case 'point': return AP.merge(base, { ikR: [-.18, .12, .5], poleR: [-.6, -.6, -.3], curlR: .7, spine: [.05, -.1, 0], head: [-.04, -.08, 0] });
    case 'bow': return AP.merge(base, { ikL: [.035, -.04, .21], ikR: [-.035, -.04, .21], poleL: [.5, -1, -.3], poleR: [-.5, -1, -.3], curlL: .55, curlR: .55,
      spine: [.2 + .03 * s(T * 3), 0, 0], chest: [.05, 0, 0], head: [-.12, 0, 0] });     // bow from the waist, face still up to the lens
    case 'offer': return AP.merge(base, AP.offerR, { spine: [.08, -.06, 0], head: [.06, 0, 0] });
    case 'take': return AP.merge(base, { ikR: [-.08, .02, .42], ikL: [.08, .0, .4], poleR: [-.6, -1, -.2], poleL: [.6, -1, -.2], curlR: .3, curlL: .3, spine: [.1, 0, 0] });
    case 'laugh': return AP.merge(base, { ikL: [.07, -.16, .2], ikR: [-.07, -.16, .2], poleL: [.6, -1, -.2], poleR: [-.6, -1, -.2], curlL: .5, curlR: .5,
      spine: [-.08 + .05 * s(T * 15), 0, 0], chest: [-.06, 0, 0], head: [-.18 + .04 * s(T * 15), 0, .05] });
    case 'shocked': return AP.merge(base, { ikL: [.16, .18, .22], ikR: [-.16, .18, .22], poleL: [.6, -.5, -.2], poleR: [-.6, -.5, -.2], curlL: .05, curlR: .05,
      spine: [-.12, 0, 0], head: [-.14, 0, 0] });
    case 'think': return AP.merge(base, { ikR: [-.03, .27, .17], poleR: [-.6, -1, .1], curlR: .6, ikL: [0, -.02, .2], poleL: [.6, -1, -.2], curlL: .5,
      head: [.06, .12, .12 + .03 * s(T * 1.3)] });
    case 'angry': return AP.merge(base, { ikL: [.13, -.06, .3], ikR: [-.13, -.06, .3], poleL: [.6, -1, -.2], poleR: [-.6, -1, -.2], curlL: 1, curlR: 1,
      spine: [.16 + .02 * s(T * 9), 0, 0], head: [.04 + .03 * s(T * 9), 0, 0] });
    case 'shrug': return AP.merge(base, { ikL: [.27, -.04, .24], ikR: [-.27, -.04, .24], poleL: [1, -1, -.2], poleR: [-1, -1, -.2], curlL: .05, curlR: .05,
      head: [.0, 0, .14], spine: [-.03, 0, 0] });
    case 'wave': return AP.merge(base, { ikR: [-.22 + .05 * s(T * 9), .36, .2], poleR: [-.6, -.4, -.4], curlR: .1 });
    case 'proud': return AP.merge(base, { ikL: [.21, -.16, -.02], ikR: [-.21, -.16, -.02], poleL: [1, -.2, .4], poleR: [-1, -.2, .4], curlL: .8, curlR: .8,
      spine: [-.07, 0, 0], chest: [-.05, 0, 0], head: [-.1, 0, 0] });
    case 'whisper': return AP.merge(base, { ikR: [-.04, .3, .22], poleR: [-.6, -1, .1], curlR: .2, spine: [.16, 0, .08], head: [.08, 0, .1] });
    default: return base;
  }
}
const REACT = { stunned: 'shocked', impatient: 'angry', savor: 'laugh', sheepish: 'shrug' };
function actorsAt(T) {
  const L = lineAt(T), P = lastLine(T);
  for (const k of keys) {
    const X = CAST[k], my = lastBy(T, k);
    const speaking = P.speaker === k;
    let act = 'stand', face = X.c.hero ? FX.sly : FX.neutral, k1 = 1;
    if (my && T <= my.t1 + .7) {
      act = my.action; face = FX[my.face] || face;
      k1 = ease((T - my.t0 + .2) / .45) * (1 - ease((T - my.t1 - .25) / .45));
    } else if (P.listener === k || (P.speaker !== k && P.speaker !== 'narrator')) {
      face = FX[P.face === 'stunned' ? 'stunned' : P.face === 'sly' ? 'curious' : 'curious'] || face;
      if (P.id === TL.punch && T > P.t1 - .2) { act = REACT[P.face] && P.speaker !== k ? 'shocked' : 'stand'; face = FX.stunned; k1 = ease((T - P.t1 + .2) / .4); }
    }
    let pose = AP.mix(gesture(T, 'stand', k), gesture(T, act, k), k1);
    // head turns toward whoever is speaking (or the one they speak to)
    const tgt = speaking ? (P.listener && CAST[P.listener] ? P.listener : null) : (CAST[P.speaker] ? P.speaker : null);
    if (tgt) {
      const d = CAST[tgt].home.clone().sub(X.home), yaw = Math.atan2(d.x, d.z) - X.yaw;
      const rel = Math.atan2(Math.sin(yaw), Math.cos(yaw));
      const h = pose.head || [0, 0, 0]; pose = AP.merge(pose, { head: [h[0], (h[1] || 0) + clamp(rel, -.7, .7) * .6, h[2] || 0] });
    }
    X.a.pose(pose);
    const talk = L && L.speaker === k ? talkFromEnv(L.lip, T, L.t0) : 0;
    X.a.face({ ...mixFace(X.c.hero ? FX.sly : FX.neutral, face, ease((T - (my?.t0 ?? 0) + .2) / .4)), talk, blink: blinkAt(T, k.length + 2), lookX: 0, lookY: .05 });
  }
}

// —— cameras ——
const shotAt = T => TL.shots.find(s => T >= s.t0 && T < s.t1) || TL.shots[TL.shots.length - 1];
const center = keys.reduce((c, k) => c.add(CAST[k].home), V(0, 0, 0)).multiplyScalar(1 / Math.max(1, keys.length));
function partnerOf(k, T) {
  const P = lastLine(T);
  if (P.speaker === k && CAST[P.listener]) return P.listener;
  return keys.filter(x => x !== k).sort((a, b) => CAST[a].home.distanceTo(CAST[k].home) - CAST[b].home.distanceTo(CAST[k].home))[0];
}
function mcu(k, T, dist, u, low = 0, up = 0) {
  const X = CAST[k], head = headOf(k), p = partnerOf(k, T);
  let dir;
  if (p) { dir = CAST[p].home.clone().sub(X.home).setY(0).normalize(); }
  else dir = V(Math.sin(X.yaw), 0, Math.cos(X.yaw));
  const side = Math.sign(V(0, 1, 0).cross(dir).z || 1);           // swing toward the camera side (+z)
  // swing further until nobody else stands between the lens and the face (a body is ~0.45 m wide with its arms)
  const blocked = c => keys.some(o => {
    if (o === k) return false;
    const q = CAST[o].home, ax = c.x - X.home.x, az = c.z - X.home.z, L2 = ax * ax + az * az;
    const t = Math.max(0, Math.min(1, ((q.x - X.home.x) * ax + (q.z - X.home.z) * az) / L2));
    if (t * Math.sqrt(L2) < .3) return false;                     // beside or behind the subject: not in the way
    return Math.hypot(q.x - (X.home.x + t * ax), q.z - (X.home.z + t * az)) < .48;
  });
  let pos;
  for (const a of [.5, .7, .9, 1.1, 1.3, 1.5]) {
    const d = dir.clone().applyAxisAngle(V(0, 1, 0), side * a).normalize();
    pos = X.home.clone().addScaledVector(d, dist).setY(head.y - .04 - low);
    if (!blocked(pos)) break;
  }
  const tgt = head.clone().add(V(0, -.1 + up, 0));
  return { pos: pos.toArray(), target: tgt.toArray(), fov: 30, focus: dist, aper: 3 };
}
function camFor(kind, T, sh) {
  const u = ease((T - sh.t0) / Math.max(.6, sh.t1 - sh.t0));
  const [type, who] = kind.split(':');
  if ((type === 'mcu' || type === 'push' || type === 'hook') && CAST[who]) {
    if (type === 'hook') { const k = 1 - Math.pow(1 - clamp((T - sh.t0) / 2.4), 3); return mcu(who, T, lerp(3.2, 1.6, k), u, lerp(.3, .05, k), lerp(.28, .12, k)); }
    if (type === 'push') return mcu(who, T, lerp(1.75, 1.2, u), u);
    return mcu(who, T, lerp(1.65, 1.52, u), u);
  }
  if (type === 'insert' && props[who]) {
    const p = new THREE.Vector3(); props[who].obj.getWorldPosition(p);
    const pos = p.clone().add(V(.18 + .05 * u, .14, .55 - .08 * u));
    return { pos: pos.toArray(), target: p.toArray(), fov: 30, focus: .6, aper: 4 };
  }
  if (type === 'two' && keys.length > 1) {
    const P = lastLine(T); const a = CAST[P.speaker] ? P.speaker : keys[0], b = partnerOf(a, T);
    const A = CAST[a].home, B = CAST[b].home, mid = A.clone().add(B).multiplyScalar(.5);
    const ax = B.clone().sub(A).setY(0); const sep = ax.length(); const n = V(-ax.z, 0, ax.x).normalize(); if (n.z < 0) n.negate();
    n.applyAxisAngle(V(0, 1, 0), (ax.x > 0 ? -1 : 1) * .75);          // oblique: the two overlap in depth and fill the tall frame
    const dist = 2.2 + .9 * sep - .2 * u;
    return { pos: mid.clone().addScaledVector(n, dist).add(V(0, 1.45, 0)).toArray(), target: mid.clone().add(V(0, 1.18, 0)).toArray(), fov: 36, focus: dist, aper: 1.6 };
  }
  // wide / end: whole group and the set
  const end = type === 'end', dist = (end ? 4.6 : 3.9) + (end ? .5 * u : 0);
  return { pos: [center.x + (end ? 0 : lerp(-.4, .4, u)), end ? 2.0 : 1.62, center.z + dist], target: [center.x, 1.08, center.z - .2], fov: 42, focus: dist, aper: 1.2 };
}

// —— overlays: hook title, vertical subtitles, end card ——
const css = document.createElement('style');
css.textContent = `
.o3-sub{left:7%!important;right:7%!important;bottom:${Math.round(H * .2)}px!important;font-size:${Math.round(W * .058)}px!important;line-height:1.25!important;
  text-shadow:0 0 ${W * .01}px #000,0 0 ${W * .004}px #000!important}
.sh-top{position:fixed;left:0;right:0;top:${H * .085}px;text-align:center;z-index:6;color:#fff;font-family:'BeVietnamPro',sans-serif}
.sh-k{display:inline-block;font-weight:700;letter-spacing:.22em;font-size:${W * .032}px;padding:${W * .012}px ${W * .03}px;background:${TL.accent};border-radius:${W * .01}px}
.sh-t{font-family:'CormorantGaramond',serif;font-weight:700;font-size:${W * .105}px;line-height:1.02;margin:${W * .025}px ${W * .06}px 0;
  text-shadow:0 ${W * .006}px ${W * .02}px rgba(0,0,0,.75),0 0 ${W * .004}px #000}
.sh-h{display:inline-block;margin-top:${W * .03}px;font-weight:800;font-size:${W * .052}px;color:#1a1208;background:#ffd24a;padding:${W * .012}px ${W * .03}px;
  border-radius:${W * .012}px;transform:rotate(-2deg)}
.sh-end{position:fixed;inset:0;z-index:6;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#fff;
  font-family:'BeVietnamPro',sans-serif;background:radial-gradient(ellipse at 50% 45%,rgba(0,0,0,.25),rgba(0,0,0,.72))}
.sh-end .e1{font-family:'CormorantGaramond',serif;font-weight:700;font-size:${W * .16}px;letter-spacing:.06em}
.sh-end .e2{font-size:${W * .05}px;font-weight:700;margin-top:${W * .02}px;max-width:86%}
.sh-end .e3{font-size:${W * .032}px;opacity:.85;margin-top:${W * .05}px}
.sh-black{position:fixed;inset:0;z-index:8;background:#000;opacity:0}
.o3-layer{z-index:7}`;
document.head.appendChild(css);
const top = document.createElement('div'); top.className = 'sh-top';
top.innerHTML = `<div class="sh-k">${TL.kicker}</div><div class="sh-t">${TL.title}</div><div class="sh-h">${TL.hook}</div>`;
const endc = document.createElement('div'); endc.className = 'sh-end';
endc.innerHTML = `<div class="e1">HẾT</div><div class="e2">${TL.title}</div><div class="e3">${TL.series_name} · Truyện cười dân gian Việt Nam<br>Phim hoạt hình 3D có dùng công cụ AI</div>`;
const black = document.createElement('div'); black.className = 'sh-black';
document.body.append(top, endc, black);
const [tk, tt, th] = top.children;
const endShot = TL.shots.find(s => s.cam === 'end');
const subAt = T => TL.subs.find(s => T >= s.t0 && T < s.t1);

window.DUR = +(TO - FROM).toFixed(6);
window.EV = TL.ev.filter(e => e.t >= FROM && e.t < TO).map(e => ({ ...e, t: e.t - FROM }));
window.TEXTS = [TL.title, TL.hook, ...TL.lines.map(L => L.text)];
window.render = t => {
  const T = FROM + t, sh = shotAt(T);
  placeProps(T); actorsAt(T); for (const f of anim) f(T);
  const C = camFor(q.get('cam') || sh.cam, T, sh);
  S.cam(C);
  // hook title: in at once, out by 2.8 s
  const a = clamp(T / .25) * (1 - ease((T - 2.5) / .35));
  top.style.opacity = a; top.style.display = a > 0 ? 'block' : 'none';
  tt.style.transform = `scale(${lerp(1.12, 1, ease(T / .6))})`;
  th.style.transform = `rotate(-2deg) scale(${lerp(.6, 1, ease((T - .25) / .3))})`;
  th.style.opacity = ease((T - .2) / .15);
  const e = endShot ? ease((T - endShot.t0) / .35) : 0;
  endc.style.opacity = e; endc.style.display = e > 0 ? 'flex' : 'none';
  const s = subAt(T); S.ui.sub(s && e < .5 ? s.text : '');
  black.style.opacity = clamp((T - (TL.dur - .3)) / .3);
  S.frame();
};
await S.ready();
window.render(0);
{ const gl = S.renderer.getContext(), px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }   // wait for SwiftShader to compile the shaders
window.READY = true;
