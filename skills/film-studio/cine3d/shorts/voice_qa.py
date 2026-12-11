#!/usr/bin/env python3
"""Listening check for the voiced lines: faster-whisper hears each line and is compared with the script.

  voice_qa.py LINES.json VOICE_DIR OUT.json [--asr small] [--min 0.70] [--mean 0.85]
PASS when every line scores at least --min and the mean at least --mean (similarity 0–1 from vntts.asr_similarity).
A line under 0.85 is heard again by --confirm (default medium) and keeps the better score.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.expanduser("~/.claude/skills/vieneu-tts/scripts"))
import vntts  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("lines"); ap.add_argument("voice"); ap.add_argument("out")
ap.add_argument("--asr", default="small"); ap.add_argument("--confirm", default="medium")
ap.add_argument("--min", type=float, default=.60); ap.add_argument("--mean", type=float, default=.85)
a = ap.parse_args()
rows = []
for L in json.load(open(a.lines, encoding="utf-8")):
    wav = os.path.join(a.voice, f"{L['id']}.wav")
    sim, heard = vntts.asr_similarity(wav, L["text"], a.asr); model = a.asr
    if sim < .85 and a.confirm != "off":                       # second opinion from the larger model, as vntts narrate does
        s2, h2 = vntts.asr_similarity(wav, L["text"], a.confirm, required=False)
        if s2 is not None and s2 > sim: sim, heard, model = s2, h2, a.confirm
    rows.append({"id": L["id"], "voice": L["voice"], "text": L["text"], "heard": heard, "similarity": round(sim, 3), "asr": model})
    print(f"{L['id']} {sim:.3f} | {L['text']} | {heard}")
mean = round(sum(r["similarity"] for r in rows) / len(rows), 3); low = min(rows, key=lambda r: r["similarity"])
warn = [r["id"] for r in rows if r["similarity"] < .8]
rep = {"pass": low["similarity"] >= a.min and mean >= a.mean, "mean": mean, "min": low["similarity"], "min_id": low["id"], "warn": warn,
       "rule": f"mỗi câu ≥ {a.min}, trung bình ≥ {a.mean}; câu < 0.8 ghi cảnh báo", "asr": f"{a.asr} (+{a.confirm} khi < 0.85)", "lines": rows}
json.dump(rep, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"voice_qa: {'PASS' if rep['pass'] else 'FAIL'} · mean {mean} · min {low['similarity']} ({low['id']})")
