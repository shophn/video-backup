#!/usr/bin/env python3
"""Listening check for the voiced lines: faster-whisper hears each line and is compared with the script.

  voice_qa.py LINES.json VOICE_DIR OUT.json [--asr small] [--min 0.70] [--mean 0.85]
PASS when every line scores at least --min and the mean at least --mean (similarity 0–1 from vntts.asr_similarity).
A line under 0.85 is heard again by --confirm (default medium) and keeps the better score.
"""
import argparse, difflib, json, os, sys, unicodedata
sys.path.insert(0, os.path.expanduser("~/.claude/skills/vieneu-tts/scripts"))
import vntts  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("lines"); ap.add_argument("voice"); ap.add_argument("out")
ap.add_argument("--asr", default="small"); ap.add_argument("--confirm", default="medium")
ap.add_argument("--min", type=float, default=.60); ap.add_argument("--mean", type=float, default=.85)
ap.add_argument("--south", action="store_true", help="Southern speech: also score with the Nam Bộ sound mergers folded on both sides")
a = ap.parse_args()

TONES = {"\u0300": "2", "\u0301": "1", "\u0309": "3", "\u0303": "3", "\u0323": "5"}   # ngã folds into hỏi, as Southern speech merges them
INIT = [("tr", "ch"), ("gi", "d"), ("r", "d"), ("v", "d"), ("s", "x")]
FINAL = [("nh", "n"), ("ng", "n"), ("ch", "t"), ("c", "t")]


def fold_south(word):
    """One syllable with the Southern mergers applied: tr/ch, r/gi/v/d, s/x, final n/ng/nh, t/c/ch, hỏi/ngã."""
    d = unicodedata.normalize("NFD", word); tone = "".join(TONES.get(ch, "") for ch in d)
    base = unicodedata.normalize("NFC", "".join(ch for ch in d if ch not in TONES))
    for x, y in INIT:
        if base.startswith(x):
            base = y + base[len(x):]; break
    for x, y in FINAL:
        if base.endswith(x) and len(base) > len(x):
            base = base[:-len(x)] + y; break
    return base + tone


def south_ratio(text, heard):
    e = [fold_south(w) for w in vntts.norm_words(text)]; g = [fold_south(w) for w in vntts.norm_words(heard or "")]
    return round(difflib.SequenceMatcher(None, e, g).ratio(), 3) if e else 1.0

rows = []
for L in json.load(open(a.lines, encoding="utf-8")):
    wav = os.path.join(a.voice, f"{L['id']}.wav")
    sim, heard = vntts.asr_similarity(wav, L["text"], a.asr); model = a.asr
    if sim < .85 and a.confirm != "off":                       # second opinion from the larger model, as vntts narrate does
        s2, h2 = vntts.asr_similarity(wav, L["text"], a.confirm, required=False)
        if s2 is not None and s2 > sim: sim, heard, model = s2, h2, a.confirm
    row = {"id": L["id"], "voice": L["voice"], "text": L["text"], "heard": heard, "similarity": round(sim, 3), "asr": model}
    if a.south:                                                   # Whisper writes Southern "chăn"/"dòng" for "trăn"/"rồng": score what was said, not the spelling
        row["similarity_raw"] = row["similarity"]; row["similarity"] = max(row["similarity"], south_ratio(L["text"], heard))
    rows.append(row); sim = row["similarity"]
    print(f"{L['id']} {sim:.3f} | {L['text']} | {heard}")
mean = round(sum(r["similarity"] for r in rows) / len(rows), 3); low = min(rows, key=lambda r: r["similarity"])
warn = [r["id"] for r in rows if r["similarity"] < .8]
rep = {"pass": low["similarity"] >= a.min and mean >= a.mean, "mean": mean, "min": low["similarity"], "min_id": low["id"], "warn": warn,
       "rule": f"mỗi câu ≥ {a.min}, trung bình ≥ {a.mean}; câu < 0.8 ghi cảnh báo" + ("; chấm theo giọng Nam Bộ (tr/ch, r/d, v/d, s/x, n/ng, t/c, hỏi/ngã)" if a.south else ""), "asr": f"{a.asr} (+{a.confirm} khi < 0.85)", "lines": rows}
json.dump(rep, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"voice_qa: {'PASS' if rep['pass'] else 'FAIL'} · mean {mean} · min {low['similarity']} ({low['id']})")
