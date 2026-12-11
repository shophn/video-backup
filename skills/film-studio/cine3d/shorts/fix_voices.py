#!/usr/bin/env python3
"""Re-voice the lines the listening check heard badly, keeping each character's voice.

  fix_voices.py LINES.json VOICE_DIR VOICE_QA.json [--target 0.8] [--asr small] [--confirm medium]

For every line under --target: try two fresh takes of the same text (VieNeu samples differently per take) and one take
with gentler punctuation (! -> ., an extra comma at the clause break), score each with faster-whisper (small, then medium
under 0.85) and keep the best take if it beats the current one. The subtitles keep the script's text.
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.expanduser("~/.claude/skills/vieneu-tts/scripts"))
import vntts  # noqa: E402


def variants(t):
    soft = re.sub(r"!+", ".", t)
    words = soft.split()
    if len(words) >= 7 and "," not in soft:
        k = len(words) // 2
        soft = " ".join(words[:k]) + ", " + " ".join(words[k:])
    return soft


def score(wav, text, a):
    s, h = vntts.asr_similarity(wav, text, a.asr)
    if s < .85 and a.confirm != "off":
        s2, h2 = vntts.asr_similarity(wav, text, a.confirm, required=False)
        if s2 is not None and s2 > s:
            s, h = s2, h2
    return s, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lines"); ap.add_argument("voice"); ap.add_argument("qa")
    ap.add_argument("--target", type=float, default=.8); ap.add_argument("--asr", default="small"); ap.add_argument("--confirm", default="medium")
    a = ap.parse_args()
    lines = {L["id"]: L for L in json.load(open(a.lines, encoding="utf-8"))}
    qa = json.load(open(a.qa, encoding="utf-8"))
    bad = [r for r in qa["lines"] if r["similarity"] < a.target]
    if not bad:
        print("fix_voices: nothing to fix"); return
    tts = vntts.engine("auto", 0)
    lex = vntts.load_lexicon([os.path.join(vntts.SKILL, "lexicon.vi.json"), None])
    cache = os.path.join(a.voice, ".cache"); os.makedirs(cache, exist_ok=True)
    tmp = os.path.join(a.voice, ".try.wav")
    for r in bad:
        L = lines[r["id"]]; best = (r["similarity"], None, r["heard"])
        for text, take in ((L["text"], 1), (L["text"], 2), (variants(L["text"]), 3)):
            audio, _, _ = vntts.synth(tts, vntts.apply_lexicon(text, lex), L["voice"], cache, retries=take)
            vntts.sf().write(tmp, audio, vntts.SR, subtype="PCM_16")
            s, h = score(tmp, L["text"], a)
            print(f"  {r['id']} take {take}: {s:.3f} | {h}")
            if s > best[0]:
                best = (s, audio, h)
            if s >= .92:
                break
        if best[1] is not None:
            vntts.sf().write(os.path.join(a.voice, f"{r['id']}.wav"), best[1], vntts.SR, subtype="PCM_16")
        print(f"fix_voices: {r['id']} {r['similarity']} -> {best[0]:.3f} · {L['text']} | {best[2]}")
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main()
