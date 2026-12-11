#!/usr/bin/env python3
"""Film sound for the 3D scene: dialogue, music bed ducked under the lines, synthesized foley and room tone.

  mix3d.py FILM_DIR OUT.wav [--music bed.wav] [--duck 10]

Reads FILM_DIR/timeline.json (lines with t0, sound cues in "ev") and FILM_DIR/voice/<id>.wav. Every effect is made
here from noise and sine partials (no samples, nothing to license). Output: 48 kHz stereo float WAV, not yet at its
final loudness (finish3d.sh masters it to -14 LUFS / -1.5 dBTP).
"""
import argparse, json, os
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
rng = np.random.default_rng(11)


def t_(d): return np.arange(int(round(d * SR))) / SR
def env(d, tau): return np.exp(-t_(d) / tau)
def noise(d): return rng.standard_normal(int(round(d * SR)))
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def norm(x, p=1.0): m = np.abs(x).max(); return x * (p / m) if m > 0 else x
def db(v): return 10 ** (v / 20)


def page():           # a paper page turning: soft swoosh with a crackle at the start
    d = .7; tt = t_(d); a = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 1.5
    sw = bp(noise(d), 700, 5200) * a
    cr = hp(noise(d), 3500) * env(d, .03) * (rng.random(len(tt)) > .995) * 6
    return norm(sw + cr * .5) * .5


def chopsticks():     # two bamboo chopsticks tapping a porcelain rim
    d = .12; tt = t_(d); out = np.zeros(len(tt))
    for k, f in enumerate((3300, 4100)):
        o = int(k * .018 * SR); n = len(tt) - o
        out[o:] += (np.sin(2 * np.pi * f * tt[:n]) * env(d, .012)[:n] + hp(noise(d), 2500)[:n] * env(d, .003)[:n] * .6)
    return norm(out) * .35


def bowl():           # porcelain bowl set down: inharmonic partials, fast decay
    d = .9; tt = t_(d)
    x = sum(a * np.sin(2 * np.pi * f * tt + rng.random() * 6) * env(d, tau)
            for f, a, tau in ((1420, 1, .25), (3870, .5, .12), (6120, .3, .06), (980, .25, .3)))
    return norm(x + hp(noise(d), 1500) * env(d, .004) * .8) * .4


def cloth():          # silk sleeves moving
    d = .5; tt = t_(d); a = np.sin(np.pi * tt / d) ** 2
    return norm(bp(noise(d), 1200, 6500) * a * (1 + .4 * np.sin(2 * np.pi * 9 * tt))) * .22


def creak():          # old wooden bed taking weight
    d = .45; tt = t_(d); f0 = 160 + 40 * np.sin(2 * np.pi * 2 * tt)
    saw = ((np.cumsum(f0) / SR) % 1.0) * 2 - 1
    return norm(bp(saw * np.sin(np.pi * tt / d), 300, 2400)) * .16


def sting():          # small temple gong for the punch line
    d = 2.6; tt = t_(d)
    x = sum(a * np.sin(2 * np.pi * f * tt * (1 - .004 * tt) + rng.random() * 6) * env(d, tau)
            for f, a, tau in ((196, 1, 1.4), (247, .55, 1.1), (393, .45, .8), (589, .3, .5), (881, .15, .3)))
    return norm(x * (1 - np.exp(-tt / .004))) * .45


def room(d):          # quiet house in the afternoon: low air, a few birds from the yard
    air = lp(np.cumsum(noise(d)) / 300, 400); air = norm(air - np.convolve(air, np.ones(4800) / 4800, "same")) * db(-44)
    tt = t_(d); birds = np.zeros(len(tt))
    for t0 in np.arange(1.5, d - 1, 2.7) + rng.random(int(np.ceil((d - 2.5) / 2.7))) * 1.2:
        for k in range(rng.integers(2, 4)):
            s = t0 + k * .13; n = int(.09 * SR); i = int(s * SR)
            if i + n >= len(tt): break
            ft = 3200 + 900 * np.sin(np.linspace(0, np.pi, n)); ph = np.cumsum(ft) / SR
            birds[i:i + n] += np.sin(2 * np.pi * ph) * np.sin(np.linspace(0, np.pi, n)) ** 2
    return air + lp(birds, 6000) * db(-40)


def whoosh():         # title swoosh: band of noise sweeping up
    d = .55; tt = t_(d); a = np.sin(np.pi * tt / d) ** 2
    lo = bp(noise(d), 400, 1600); hi = bp(noise(d), 1600, 6000)
    return norm(lo * a * (1 - tt / d) + hi * a * (tt / d)) * .3


def boing():          # comic spring for a double take
    d = .55; tt = t_(d); f = 220 * (1 + .35 * np.sin(2 * np.pi * 11 * tt) * np.exp(-tt / .25)) * (1 + .6 * np.exp(-tt / .05))
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, .18)) * .22


def outdoor(d, kind):  # ambience by set: village birds, Mekong insects and water, street murmur, sea
    tt = t_(d); base = room(d) if kind == "village" else np.zeros(len(tt))
    if kind == "mekong":
        chirp = np.sin(2 * np.pi * 4700 * tt) * (np.sin(2 * np.pi * 28 * tt) > .6) * (.5 + .5 * np.sin(2 * np.pi * .23 * tt))
        lap = lp(noise(d), 500) * (.6 + .4 * np.sin(2 * np.pi * .4 * tt))
        return base + norm(chirp) * db(-46) + norm(lap) * db(-42)
    if kind == "street":
        mur = bp(noise(d), 250, 1400) * (.6 + .4 * np.sin(2 * np.pi * .17 * tt) * np.sin(2 * np.pi * .41 * tt))
        return norm(mur) * db(-40)
    if kind == "coast":
        sw = lp(noise(d), 900) * (.35 + .65 * np.clip(np.sin(2 * np.pi * .11 * tt), 0, 1) ** 2)
        return norm(sw) * db(-36)
    return base


FOLEY = {"page": page, "chopsticks": chopsticks, "bowl": bowl, "cloth": cloth, "creak": creak, "sting": sting,
         "whoosh": whoosh, "boing": boing}


def place(buf, x, t, gain=1.0, pan=0.0):
    i = int(round(t * SR))
    if i >= buf.shape[0] or i + len(x) <= 0:
        return
    j = max(0, -i); x = x[j:]; i = max(0, i); n = min(len(x), buf.shape[0] - i)
    buf[i:i + n, 0] += x[:n] * gain * np.sqrt((1 - pan) / 2) * 1.41
    buf[i:i + n, 1] += x[:n] * gain * np.sqrt((1 + pan) / 2) * 1.41


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film"); ap.add_argument("out"); ap.add_argument("--music"); ap.add_argument("--duck", type=float, default=10)
    ap.add_argument("--music-db", type=float, default=-4)
    a = ap.parse_args()
    tl = json.load(open(os.path.join(a.film, "timeline.json"), encoding="utf-8"))
    n = int(round(tl["dur"] * SR)); dlg = np.zeros((n, 2)); fx = np.zeros((n, 2)); speech = np.zeros(n)
    for L in tl["lines"]:
        v, sr = sf.read(os.path.join(a.film, "voice", f"{L['id']}.wav"), dtype="float64", always_2d=True)
        assert sr == SR, f"{L['id']}: {sr} Hz"
        v = v.mean(1)
        pan = {"chua": -.12, "quynh": .12}.get(L["speaker"], 0.0)
        place(dlg, v, L["t0"], 1.0, pan)
        i0, i1 = int(L["t0"] * SR), min(n, int(L["t0"] * SR) + len(v)); speech[i0:i1] = 1
    for e in tl["ev"]:
        if e["kind"] in FOLEY:
            place(fx, FOLEY[e["kind"]](), e["t"], 1.0, {"chopsticks": -.25, "bowl": -.2, "creak": -.3, "cloth": .2}.get(e["kind"], 0))
    amb = tl.get("ambience", "")
    r = outdoor(tl["dur"], amb) if amb in ("village", "mekong", "street", "coast") else room(tl["dur"])
    fx[:, 0] += r; fx[:, 1] += np.roll(r, 977)
    mus = np.zeros((n, 2))
    if a.music and os.path.exists(a.music):
        m, sr = sf.read(a.music, dtype="float64", always_2d=True)
        assert sr == SR, f"music: {sr} Hz"
        if m.shape[1] == 1: m = np.repeat(m, 2, 1)
        k = min(n, len(m)); mus[:k] = m[:k]
        fade = int(.8 * SR); mus[n - fade:] *= np.linspace(1, 0, fade)[:, None]
    # ducking: music down by --duck dB while anyone speaks (attack 80 ms, release 400 ms)
    g = np.where(speech > 0, db(-a.duck), 1.0)
    out = np.empty(n); att, rel = 1 - np.exp(-1 / (.08 * SR)), 1 - np.exp(-1 / (.4 * SR)); y = 1.0
    for i in range(n):
        c = att if g[i] < y else rel; y += (g[i] - y) * c; out[i] = y
    mix = dlg + fx + mus * db(a.music_db) * out[:, None]
    sf.write(a.out, mix.astype("float32"), SR, subtype="FLOAT")
    print(f"mix3d: {tl['dur']} s · {len(tl['lines'])} câu · {sum(e['kind'] in FOLEY for e in tl['ev'])} tiếng động · "
          f"nhạc {'có' if a.music and os.path.exists(a.music) else 'không'} · duck {a.duck} dB -> {a.out}")


if __name__ == "__main__":
    main()
