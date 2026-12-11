"""Fair per-criterion comparison of narrate outputs: whisper-medium on every segment, syllable error rate,
tone accuracy, pauses at commas, speech rate, pitch range. Usage: compare_voice.py OUT.json DIR [DIR...]"""
import sys, os, json, re, difflib, unicodedata
os.environ.setdefault("HF_HUB_OFFLINE", "1")
sys.path.insert(0, os.path.expanduser("~/.claude/skills/vieneu-tts/scripts"))
import vntts, numpy as np, soundfile as sf, librosa, soxr
from faster_whisper import WhisperModel
M = WhisperModel("medium", device="cpu", compute_type="int8")
TONES = {"̀": "huyền", "́": "sắc", "̃": "ngã", "̉": "hỏi", "̣": "nặng"}
def split_tone(w):
    d = unicodedata.normalize("NFD", w); tone = "ngang"; base = []
    for ch in d:
        if ch in TONES: tone = TONES[ch]
        else: base.append(ch)
    return unicodedata.normalize("NFC", "".join(base)), tone
def words(t):  # normalised syllables WITHOUT initial folding (tones and consonants must be judged as heard)
    from sea_g2p import Normalizer
    global N
    try: N
    except NameError: N = Normalizer()
    t = re.sub(r"</?en>", " ", N.normalize(vntts.CUE_RE.sub(" ", t)))
    t = unicodedata.normalize("NFC", t.lower()); t = re.sub(r"[^\w\s]", " ", t)
    return t.split()
def pauses(a, sr, min_s=0.06, rel_db=-40):
    w = int(0.01 * sr); f = len(a) // w
    rms = np.sqrt((a[: f * w].reshape(f, w) ** 2).mean(1) + 1e-12); thr = rms.max() * 10 ** (rel_db / 20)
    sil = rms < thr; out = []; run = 0
    for i, q in enumerate(sil):
        if q: run += 1
        else:
            if run and run * 0.01 >= min_s and (i - run) > 5: out.append(run * 0.01)
            run = 0
    return out
res = {}
for d in sys.argv[2:]:
    segs = json.load(open(os.path.join(d, "segments.json"), encoding="utf-8"))
    E = H = S = I = D = tone_n = tone_ok = 0; errs = []; commas = 0; comma_pauses = []; f0s = []; rates = []
    for s in segs:
        a, sr = sf.read(os.path.join(d, s["wav"]), dtype="float32")
        x = soxr.resample(np.concatenate([np.zeros(int(.6 * sr), "float32"), a, np.zeros(int(.6 * sr), "float32")]), sr, 16000)
        heard = " ".join(z.text for z in M.transcribe(x, language="vi", beam_size=5, condition_on_previous_text=False)[0])
        e, h = words(s["tts_text"]), words(heard); E += len(e)
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, e, h, autojunk=False).get_opcodes():
            if op == "equal":
                tone_n += i2 - i1; tone_ok += i2 - i1
            elif op == "replace":
                for k in range(min(i2 - i1, j2 - j1)):
                    (be, te), (bh, th) = split_tone(e[i1 + k]), split_tone(h[j1 + k])
                    if be == bh:
                        tone_n += 1; errs.append(f"{e[i1+k]}→{h[j1+k]} (thanh)")
                    else: errs.append(f"{e[i1+k]}→{h[j1+k]}")
                S += max(i2 - i1, j2 - j1)
            elif op == "delete": D += i2 - i1; errs += [f"{w}→∅" for w in e[i1:i2]]
            elif op == "insert": I += j2 - j1
        n_comma = len(re.findall(r"[,;:]", s["text"])); commas += n_comma
        ps = sorted(pauses(a, sr), reverse=True)[:n_comma]; comma_pauses += ps
        f0, vf, _ = librosa.pyin(librosa.resample(a, orig_sr=sr, target_sr=16000), fmin=70, fmax=500, sr=16000, frame_length=1024)
        f0 = f0[~np.isnan(f0)]
        if len(f0) > 10: f0s.append(12 * np.log2(f0 / np.median(f0)))
        rates.append(s["sylls_per_s"])
    st = np.concatenate(f0s)
    res[os.path.basename(d)] = {
        "syllables": E, "SER_%": round(100 * (S + D + I) / E, 1), "tone_acc_%": round(100 * tone_ok / tone_n, 1) if tone_n else None,
        "commas": commas, "comma_pauses_found": len(comma_pauses), "comma_pause_median_ms": int(1000 * np.median(comma_pauses)) if comma_pauses else 0,
        "rate_syll_s": round(float(np.mean(rates)), 2), "pitch_range_st_p5_p95": round(float(np.percentile(st, 95) - np.percentile(st, 5)), 1),
        "pitch_sd_st": round(float(st.std()), 2), "errors": errs}
    print(os.path.basename(d), {k: v for k, v in res[os.path.basename(d)].items() if k != "errors"}, flush=True)
json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
