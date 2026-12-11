#!/usr/bin/env python3
"""vntts.py: Vietnamese narration with VieNeu-TTS v3 Turbo, offline on CPU.

  vntts.py voices                               list preset voices (name | gender · region · style)
  vntts.py narrate SCRIPT OUT_DIR [options]     long script -> narration.wav/.mp3, segments.json, narration.srt,
                                                remotion.json, qa_report.json/.md
  vntts.py lines LINES.json OUT_DIR [options]   Lemo-Opuscar contract: OUT_DIR/<id>.wav + dur.json
  vntts.py qa OUT_DIR [--asr small|off]          re-run QA on an existing narrate output
  vntts.py revoice VIDEO OLD_DIR NEW_DIR OUT.mp4 [--music BED]
                                                swap the voice of a finished video: video stream copied bit for bit,
                                                each new line starts where the old one did, subtitles rebuilt

Voices: the VieNeu v3 Turbo presets, plus "VAIS-1000" (Piper vi_VN-vais1000-medium via sherpa-onnx, offline, ~7x faster;
draft/timing use only: clearer consonants and licence still to be settled, see NOTICE.md).

Script format (UTF-8 .txt/.md):
  blank line            = new paragraph (longer pause)
  # heading             = skipped (not read)
  [giọng: Hải Đăng]     = switch narrator voice from here on
  [vai: Bé An = Ngọc Huyền]  then  "Bé An: lời thoại"  = dialogue line read by that voice
  [nghỉ: 1.5]           = explicit pause in seconds
  [cười] [thở dài] [hắng giọng]  = VieNeu emotion cues (experimental), kept in the TTS text, dropped from subtitles

Licence guard: only mode v3turbo and its preset voices (Apache-2.0, speakers consented). The v2 voice pack
(Binh, Tuyen, Vinh, Doan, Ly, Ngoc) is CC BY-NC 4.0 and is refused.
"""
import argparse, difflib, hashlib, json, os, re, subprocess, sys, time, unicodedata

os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
os.environ.setdefault("DO_NOT_TRACK", "1")
_HF = os.path.join(os.environ.get("HF_HOME", os.path.expanduser("~/.cache/huggingface")), "hub")
if os.environ.get("VNTTS_ONLINE") != "1" and os.path.isdir(os.path.join(_HF, "models--pnnbao-ump--VieNeu-TTS-v3-Turbo")):
    os.environ.setdefault("HF_HUB_OFFLINE", "1")      # model already cached: never touch the network

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SR = 48000
ENGINE_TAG = "vieneu-3.8.7-v3turbo"
NC_VOICES = {"Binh", "Tuyen", "Vinh", "Doan", "Ly", "Ngoc"}       # v2 pack, CC BY-NC 4.0: never use
CUE_RE = re.compile(r"\[(cười|thở dài|hắng giọng)\]", re.I)
DIRECTIVE_RE = re.compile(r"^\[(giọng|vai|nghỉ)\s*:\s*(.+?)\]\s*$", re.I)
GAP = {"minor": 0.15, "sentence": 0.32, "question": 0.38, "para": 0.70, "speaker": 0.45}

_np = _sf = None
def np():
    global _np
    if _np is None:
        import numpy; _np = numpy
    return _np
def sf():
    global _sf
    if _sf is None:
        import soundfile; _sf = soundfile
    return _sf

def log(*a): print(*a, file=sys.stderr, flush=True)

# ---------------------------------------------------------------- engine
_ENGINE = None
def has_vnni():
    try:
        flags = open("/proc/cpuinfo").read()
        return "avx512_vnni" in flags or "avx_vnni" in flags
    except OSError:
        return False

class Engines:
    """Routes each voice to its engine: VieNeu v3 Turbo presets, or a Piper voice run by sherpa-onnx (PIPER_VOICES).
    Each engine loads on first use, so a Piper-only script never loads VieNeu and the reverse."""
    def __init__(self, precision="auto", threads=0):
        self.precision = ("int8" if has_vnni() else "fp32") if precision == "auto" else precision
        self.threads, self._v, self._p = threads, None, None
    def vieneu(self):
        if self._v is None:
            from vieneu import Vieneu
            t = time.time()
            self._v = Vieneu(mode="v3turbo", precision=self.precision, threads=self.threads)
            log(f"[vntts] engine v3turbo precision={self.precision} loaded in {time.time()-t:.1f}s")
        return self._v
    def piper(self):
        if self._p is None:
            self._p = PiperVoice(self.threads)
        return self._p
    def tag(self, voice):
        return f"{PIPER_TAG}|{sorted(PIPER_TUNE.items())}" if voice in PIPER_VOICES else f"{ENGINE_TAG}|{self.precision}"
    def list_preset_voices(self):
        return list(self.vieneu().list_preset_voices()) + [(PIPER_LABEL, v) for v in PIPER_VOICES]
    def infer(self, text, voice):
        if voice in PIPER_VOICES:
            return self.piper().infer(text)
        return self.vieneu().infer(text, voice=voice)

def engine(precision="auto", threads=0):
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = Engines(precision, threads)
    return _ENGINE

def preset_names(tts):
    return [vid for _, vid in tts.vieneu().list_preset_voices()]

def check_voice(tts, voice):
    if voice in NC_VOICES:
        sys.exit(f"vntts: voice '{voice}' belongs to the v2 pack (CC BY-NC 4.0, non-commercial). Use a v3 Turbo preset.")
    if voice in PIPER_VOICES:
        piper_files()            # exits with the install hint when the model is missing
        return
    names = preset_names(tts)
    if voice not in names:
        sys.exit(f"vntts: unknown voice '{voice}'. Available: {', '.join(names + list(PIPER_VOICES))}")

# ---------------------------------------------------------------- Piper voice (sherpa-onnx, lexicon mode)
PIPER_DIR = os.environ.get("VNTTS_PIPER_DIR", os.path.expanduser("~/.local/share/sherpa-tts/models"))
PIPER_VOICES = {"VAIS-1000": "vits-piper-vi_VN-vais1000-medium"}
PIPER_TAG = "piper-vi_VN-vais1000-medium|sherpa-onnx-2.0.4|lexicon"
PIPER_LABEL = "Nữ · miền Bắc · Piper VAIS-1000 (sherpa-onnx, xem NOTICE về giấy phép)"
_PIPER_WORDS = None
PIPER_TUNE = {k: float(os.environ.get(f"VNTTS_PIPER_{k.upper()}", v))            # model-card defaults
              for k, v in (("noise", 0.667), ("noise_w", 0.8), ("length", 1.0))}

def piper_files(name="vits-piper-vi_VN-vais1000-medium"):
    d = os.path.join(PIPER_DIR, name)
    f = {"model": os.path.join(d, "vi_VN-vais1000-medium.onnx"), "tokens": os.path.join(d, "tokens.txt"),
         "lexicon": os.path.join(PIPER_DIR, "lexicon-vi.txt"), "fst": os.path.join(PIPER_DIR, "vietnamese-tn", "vietnamese_tn.fst")}
    missing = [p for p in f.values() if not os.path.exists(p)]
    if missing:
        sys.exit(f"vntts: Piper voice files missing ({', '.join(missing)}). Run: bash {os.path.join(HERE, 'install.sh')} --piper")
    return f

def piper_words():
    global _PIPER_WORDS
    if _PIPER_WORDS is None:
        _PIPER_WORDS = {l.split("||", 1)[0].strip() for l in open(piper_files()["lexicon"], encoding="utf-8")
                        if "||" in l and not l.startswith("#")}
    return _PIPER_WORDS

def piper_segment(w, words, max_parts=4):
    """Split an unknown word into the fewest known syllables ('nitơ' -> 'ni tơ'); None when impossible."""
    best = [None] * (len(w) + 1); best[0] = []
    for i in range(1, len(w) + 1):
        for j in range(max(0, i - 7), i):
            if best[j] is not None and w[j:i] in words and (best[i] is None or len(best[j]) + 1 < len(best[i])):
                best[i] = best[j] + [w[j:i]]
    return best[-1] if best[-1] and len(best[-1]) <= max_parts else None

def piper_respell(text):
    """The lexicon frontend silently DROPS any word it does not know. Make every word speakable:
    hyphens become spaces, unknown words are split into known syllables; the rest are returned as unknown."""
    words, unknown = piper_words(), []
    text = re.sub(r"(?<=\w)[-‑](?=\w)", " ", unicodedata.normalize("NFC", text))
    def fix(m):
        w = m.group(0)
        if w.lower() in words:
            return w
        parts = piper_segment(w.lower(), words)
        if parts:
            return " ".join(parts)
        unknown.append(w)
        return w
    return re.sub(r"(?<!\w)[^\W\d_]+(?!\w)", fix, text), unknown

class PiperVoice:
    def __init__(self, threads=0):
        import sherpa_onnx
        self.so, f, t = sherpa_onnx, piper_files(), time.time()
        cfg = sherpa_onnx.OfflineTtsConfig(
            model=sherpa_onnx.OfflineTtsModelConfig(
                vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=f["model"], tokens=f["tokens"], lexicon=f["lexicon"],
                                                     noise_scale=PIPER_TUNE["noise"], noise_scale_w=PIPER_TUNE["noise_w"],
                                                     length_scale=PIPER_TUNE["length"]),
                num_threads=threads or min(4, os.cpu_count() or 1), provider="cpu"),
            rule_fsts=f["fst"])
        self.tts = sherpa_onnx.OfflineTts(cfg)
        log(f"[vntts] engine piper VAIS-1000 (sherpa-onnx) loaded in {time.time()-t:.1f}s")
    def infer(self, text):
        t, unknown = piper_respell(text)
        if unknown:
            log(f"[vntts] piper: không có trong từ điển, sẽ bị BỎ QUA khi đọc: {unknown}. Thêm cách đọc vào --lexicon.")
        g = self.so.GenerationConfig(); g.sid = 0; g.speed = 1.0
        out = self.tts.generate(t, g)
        a = np().asarray(out.samples, dtype="float32")
        if out.sample_rate != SR:
            import soxr
            a = soxr.resample(a, out.sample_rate, SR).astype("float32")
        return a

# ---------------------------------------------------------------- text
def load_lexicon(paths):
    lex = {}
    for p in paths:
        if p and os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
            lex.update({k: v for k, v in d.items() if not k.startswith("_")})
    return lex

def apply_lexicon(text, lex):
    for k in sorted(lex, key=len, reverse=True):
        text = re.sub(r"(?<![\w.])" + re.escape(k) + r"(?![\w])", lex[k], text)
    return text

ABBR = ("TP.", "Tp.", "v.v.", "TS.", "PGS.", "GS.", "ThS.", "BS.", "St.", "Mr.", "Mrs.", "Dr.", "No.")
def split_sentences(par):
    """Split a paragraph into sentences, keeping abbreviations and decimals together."""
    protected = par
    for i, a in enumerate(ABBR):
        protected = protected.replace(a, a.replace(".", f"\u0000{i}\u0000"))
    parts = re.split(r"(?<=[.!?…])[\"”»)]*\s+(?=[\"“«(]?[A-ZÀ-Ỹ0-9\[])", protected)
    out = []
    for p in parts:
        for i, a in enumerate(ABBR):
            p = p.replace(f"\u0000{i}\u0000", ".")
        p = p.strip()
        if p:
            out.append(p)
    return out

def split_long(sentence, max_chars):
    """Split an over-long sentence at , ; : — keeping pieces <= max_chars where possible."""
    if len(sentence) <= max_chars:
        return [sentence]
    bits = re.split(r"(?<=[,;:—–])\s+", sentence)
    out, cur = [], ""
    for b in bits:
        if cur and len(cur) + 1 + len(b) > max_chars:
            out.append(cur); cur = b
        else:
            cur = f"{cur} {b}".strip()
    if cur:
        out.append(cur)
    final = []
    for piece in out:                       # still too long: split on spaces
        while len(piece) > max_chars:
            cut = piece.rfind(" ", 0, max_chars)
            cut = cut if cut > max_chars // 2 else max_chars
            final.append(piece[:cut].strip()); piece = piece[cut:].strip()
        if piece:
            final.append(piece)
    return final

def subtitle_text(t):
    return re.sub(r"\s{2,}", " ", CUE_RE.sub("", t)).strip()

def parse_script(raw, default_voice, max_chars):
    """-> list of items: {'kind':'speech','voice','text','para','gap_before'} or {'kind':'pause','sec'}"""
    voice, cast, items = default_voice, {}, []
    paras = re.split(r"\n\s*\n", raw.replace("\r\n", "\n"))

    def gap_for(pi, v, minor):
        prev = next((x for x in reversed(items) if x["kind"] == "speech"), None)
        if prev is None:
            return 0.0
        if prev["para"] != pi:
            return GAP["para"]
        if prev["voice"] != v:
            return GAP["speaker"]
        if minor:
            return GAP["minor"]
        return GAP["question"] if prev["text"].rstrip("\"”»)").endswith(("?", "!")) else GAP["sentence"]

    for pi, para in enumerate(paras):
        lines = [l.strip() for l in para.split("\n") if l.strip()]
        buf, buf_voice = [], voice

        def flush():
            text = " ".join(buf).strip()
            buf.clear()
            if not text:
                return
            for s in split_sentences(text):
                for ki, piece in enumerate(split_long(s, max_chars)):
                    items.append({"kind": "speech", "voice": buf_voice, "text": piece, "para": pi,
                                  "gap_before": gap_for(pi, buf_voice, ki > 0)})
        for line in lines:
            if line.startswith("#"):
                continue
            m = DIRECTIVE_RE.match(line)
            if m:
                flush()
                key, val = m.group(1).lower(), m.group(2).strip()
                if key == "giọng":
                    voice = buf_voice = val
                elif key == "vai":
                    if "=" not in val:
                        sys.exit(f"vntts: [vai: ...] needs 'Tên = Giọng', got '{val}'")
                    name, v = [x.strip() for x in val.split("=", 1)]
                    cast[name] = v
                elif key == "nghỉ":
                    items.append({"kind": "pause", "sec": float(val.replace(",", "."))})
                continue
            dm = re.match(r"^([^:]{1,40}):\s+(.+)$", line)
            if dm and dm.group(1).strip() in cast:
                flush()
                buf_voice = cast[dm.group(1).strip()]
                buf.append(dm.group(2)); flush()
                buf_voice = voice
                continue
            buf.append(line)
        flush()
    return items, cast

# ---------------------------------------------------------------- audio
def trim(a, rel=0.02, head=0.03, tail=0.08):
    n = np()
    if not len(a):
        return a
    nz = n.where(n.abs(a) > n.abs(a).max() * rel)[0]
    if not len(nz):
        return a
    return a[max(0, nz[0] - int(head * SR)): nz[-1] + int(tail * SR)]

def longest_silence(a, rel_db=-45.0, win=0.02):
    n = np()
    if not len(a):
        return 0.0
    w = int(win * SR)
    frames = len(a) // w
    if frames == 0:
        return 0.0
    rms = n.sqrt((a[: frames * w].reshape(frames, w) ** 2).mean(axis=1) + 1e-12)
    thr = rms.max() * (10 ** (rel_db / 20))
    best = cur = 0
    for q in rms < thr:
        cur = cur + 1 if q else 0
        best = max(best, cur)
    return best * win

def synth(tts, text, voice, cache_dir, retries=0):
    key = hashlib.sha1(f"{tts.tag(voice)}|{voice}|{retries}|{text}".encode()).hexdigest()[:20]
    path = os.path.join(cache_dir, key + ".wav")
    if os.path.exists(path):
        a, _ = sf().read(path, dtype="float32")
        return a, True, path
    a = np().asarray(tts.infer(text, voice), dtype="float32").reshape(-1)
    a = trim(a)
    sf().write(path, a, SR, subtype="FLOAT")
    return a, False, path

def ffmpeg_loudnorm(src, dst_wav, dst_mp3, lufs, tp=-1.5, compress=True):
    pre = "acompressor=threshold=-21dB:ratio=2.5:attack=8:release=120:makeup=1," if compress else ""
    p1 = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", src, "-af",
                         f"{pre}loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError("loudnorm pass 1 failed: " + p1.stderr[-400:])
    j = json.loads(m.group(0))
    af = (f"{pre}loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,"
          f"aresample={SR}")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-af", af,
                    "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", dst_wav], check=True)
    if dst_mp3:
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dst_wav,
                        "-c:a", "libmp3lame", "-b:a", "192k", dst_mp3], check=True)

def measure_loudness(path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    tail = p.stderr[p.stderr.rfind("Summary:"):]
    I = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    TP = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    return (float(I.group(1)) if I else None), (float(TP.group(1)) if TP else None)

def ffprobe_dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out) if out else None

# ---------------------------------------------------------------- subtitles / remotion
def fmt_ts(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def wrap2(text, width=42):
    if len(text) <= width:
        return text
    mid = len(text) // 2
    cands = [i for i, c in enumerate(text) if c == " "]
    if not cands:
        return text
    cut = min(cands, key=lambda i: abs(i - mid))
    return text[:cut] + "\n" + text[cut + 1:]

def make_cues(segments, max_chars=84):
    cues = []
    for s in segments:
        t = subtitle_text(s["text"])
        if not t:
            continue
        if len(t) <= max_chars:
            cues.append((s["start"], s["end"], t)); continue
        words = t.split()
        k = -(-len(t) // max_chars)                      # number of cues, then fill each to an even share
        target = len(t) / k
        parts, cur = [], ""
        for w in words:
            if cur and len(parts) < k - 1 and len(cur) + 1 + len(w) / 2 > target:
                parts.append(cur); cur = w
            else:
                cur = f"{cur} {w}".strip()
        parts.append(cur)
        total = sum(len(p) for p in parts); t0 = s["start"]; span = s["end"] - s["start"]
        for p in parts:
            t1 = t0 + span * len(p) / total
            cues.append((t0, t1, p)); t0 = t1
    return cues

def write_srt(cues, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, (a, b, t) in enumerate(cues, 1):
            f.write(f"{i}\n{fmt_ts(a)} --> {fmt_ts(b)}\n{wrap2(t)}\n\n")

# ---------------------------------------------------------------- QA
def norm_words(text):
    from sea_g2p import Normalizer
    global _NORM
    try:
        _NORM
    except NameError:
        _NORM = Normalizer()
    t = CUE_RE.sub(" ", text)
    t = _NORM.normalize(t)
    t = re.sub(r"</?en>", " ", t)
    t = unicodedata.normalize("NFC", t.lower())
    t = re.sub(r"[^\w\s]", " ", t)
    return [fold_initial(w) for w in t.split()]

def fold_initial(w):
    """Northern-accent mergers that ASR writes either way: r/d/gi -> d, s -> x, tr -> ch."""
    for a, b in (("gi", "d"), ("tr", "ch"), ("r", "d"), ("s", "x")):
        if w.startswith(a):
            return b + w[len(a):]
    return w

_ASR = {}
def asr_model(size, required=True):
    if size not in _ASR:
        from faster_whisper import WhisperModel
        try:
            _ASR[size] = WhisperModel(size, device="cpu", compute_type="int8")
        except Exception as e:
            if not required:
                log(f"[vntts] second-opinion model '{size}' unavailable ({e.__class__.__name__}); skipped")
                _ASR[size] = None
                return None
            sys.exit(f"vntts: cannot load faster-whisper '{size}' ({e.__class__.__name__}). First run needs the network once: "
                     f"VNTTS_ONLINE=1 vntts.py qa OUT_DIR, or pass --asr off")
    return _ASR[size]

def asr_similarity(wav_path, expected_text, size, required=True):
    model = asr_model(size, required)
    if model is None:
        return None, None
    n = np()
    a, sr = sf().read(wav_path, dtype="float32")
    pad = n.zeros(int(0.6 * sr), dtype="float32")
    a = n.concatenate([pad, a, pad])
    if sr != 16000:
        import soxr
        a = soxr.resample(a, sr, 16000)
    segs, _ = model.transcribe(a, language="vi", beam_size=5, vad_filter=False, condition_on_previous_text=False)
    heard = " ".join(s.text for s in segs).strip()
    exp, got = norm_words(expected_text), norm_words(heard)
    ratio = difflib.SequenceMatcher(None, exp, got).ratio() if exp else 1.0
    return round(ratio, 3), heard

def qa_segments(segments, out_dir, asr, asr_min, rate_bounds=(2.5, 8.5), confirm="medium"):
    issues = []
    for s in segments:
        p = os.path.join(out_dir, s["wav"])
        a, _ = sf().read(p, dtype="float32")
        dur = len(a) / SR
        sylls = len(norm_words(s["tts_text"]))
        s["sylls_per_s"] = round(sylls / dur, 2) if dur else 0
        s["peak"] = round(float(np().abs(a).max()) if len(a) else 0.0, 4)
        s["max_internal_silence_s"] = round(longest_silence(a), 2)
        flags = []
        if s["voice"] in PIPER_VOICES:                      # words the Piper lexicon would silently skip
            unknown = piper_respell(s["tts_text"])[1]
            if unknown: flags.append("oov_" + ",".join(unknown))
        if dur < 0.2: flags.append("empty_or_too_short")
        if not (rate_bounds[0] <= s["sylls_per_s"] <= rate_bounds[1]): flags.append(f"speech_rate_{s['sylls_per_s']}")
        if s["peak"] >= 0.999: flags.append("clipping")
        if s["max_internal_silence_s"] > 1.2: flags.append(f"internal_silence_{s['max_internal_silence_s']}s")
        if asr != "off":
            s["asr_similarity"], s["asr_heard"] = asr_similarity(p, s["tts_text"], asr)
            if s["asr_similarity"] < asr_min and confirm and confirm != "off" and confirm != asr:
                sim2, heard2 = asr_similarity(p, s["tts_text"], confirm, required=False)      # second opinion from a larger model
                s["asr_confirm"] = {"model": confirm, "similarity": sim2, "heard": heard2}
                if sim2 is not None and sim2 > s["asr_similarity"]:
                    s["asr_similarity"], s["asr_heard"] = sim2, heard2
            if s["asr_similarity"] < asr_min: flags.append(f"asr_{s['asr_similarity']}")
        s["qa_flags"] = flags
        if flags:
            issues.append({"i": s["i"], "text": s["text"][:80], "flags": flags})
    return issues

def write_qa(out_dir, report):
    json.dump(report, open(os.path.join(out_dir, "qa_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = [f"# QA giọng đọc: {'PASS' if report['pass'] else 'FAIL'}", "",
         f"- Thời lượng: {report['duration_s']} s · {report['segments']} đoạn · giọng: {', '.join(report['voices'])}",
         f"- Loudness: {report['lufs']} LUFS (mục tiêu {report['target_lufs']}) · True peak: {report['true_peak_db']} dBFS",
         f"- Tổng hợp: {report['synth_s']} s · RTF {report['rtf']} · precision {report['precision']} · cache dùng lại {report['cache_hits']}",
         f"- ASR: {report['asr']} · tương đồng trung bình {report.get('asr_mean')}", ""]
    for c in report["checks"]:
        L.append(f"- [{'x' if c['ok'] else ' '}] {c['name']}: {c['detail']}")
    if report.get("first_pass_flags"):
        L += ["", f"Lần đầu gắn cờ {len(report['first_pass_flags'])} đoạn, đã tạo lại: {report.get('regenerated')}"]
    if report["issues"]:
        L += ["", "## Đoạn cần nghe lại", ""] + [f"- #{x['i']} {x['flags']}: {x['text']}" for x in report["issues"]]
    open(os.path.join(out_dir, "qa_report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

# ---------------------------------------------------------------- commands
def cmd_voices(args):
    tts = engine(args.precision)
    for label, vid in tts.list_preset_voices():
        print(f"{vid}\t{label}")

def cmd_narrate(args):
    raw = open(args.script, encoding="utf-8").read()
    os.makedirs(args.out, exist_ok=True)
    seg_dir = os.path.join(args.out, "segments"); os.makedirs(seg_dir, exist_ok=True)
    cache = os.path.join(args.out, ".cache"); os.makedirs(cache, exist_ok=True)
    lex = load_lexicon([os.path.join(SKILL, "lexicon.vi.json"), args.lexicon])
    items, cast = parse_script(raw, args.voice, args.max_chars)
    tts = engine(args.precision, args.threads)
    for v in {x["voice"] for x in items if x["kind"] == "speech"} | set(cast.values()):
        check_voice(tts, v)
    oov = sorted({w for x in items if x["kind"] == "speech" and x["voice"] in PIPER_VOICES
                  for w in piper_respell(apply_lexicon(x["text"], lex))[1]})
    if oov:
        log(f"[vntts] CẢNH BÁO Piper: {len(oov)} từ không có trong từ điển sẽ bị bỏ qua: {oov}. "
            f"Thêm cách đọc vào --lexicon (vd. {{\"{oov[0]}\": \"...\"}}); QA sẽ gắn cờ oov_ cho các đoạn này.")
    n = np()
    pieces, segments, t, synth_s, hits, pending_pause = [], [], 0.0, 0.0, 0, 0.0
    speech = [x for x in items if x["kind"] == "speech"]
    log(f"[vntts] {len(speech)} segments, voices: {sorted({x['voice'] for x in speech})}")
    idx = 0
    for it in items:
        if it["kind"] == "pause":
            pending_pause += it["sec"]; continue
        idx += 1
        tts_text = apply_lexicon(it["text"], lex)
        t0 = time.time()
        a, hit, _ = synth(tts, tts_text, it["voice"], cache)
        synth_s += 0 if hit else time.time() - t0; hits += hit
        gap = it["gap_before"] + pending_pause; pending_pause = 0.0
        if gap > 0:
            pieces.append(n.zeros(int(round(gap * SR)), dtype="float32")); t += gap
        wav = f"segments/{idx:04d}.wav"
        sf().write(os.path.join(args.out, wav), a, SR, subtype="PCM_16")
        dur = len(a) / SR
        segments.append({"i": idx, "voice": it["voice"], "para": it["para"], "text": it["text"], "tts_text": tts_text,
                         "gap_before": round(gap, 3), "start": round(t, 3), "end": round(t + dur, 3), "wav": wav})
        pieces.append(a); t += dur
        if idx % 10 == 0:
            log(f"[vntts] {idx}/{len(speech)} · audio {t:.1f}s · synth {synth_s:.1f}s")
    pieces.append(n.zeros(int(0.3 * SR), dtype="float32")); t += 0.3
    full = n.concatenate(pieces) if pieces else n.zeros(1, dtype="float32")
    raw_path = os.path.join(args.out, ".narration_raw.wav")
    sf().write(raw_path, full, SR, subtype="FLOAT")
    wav_out, mp3_out = os.path.join(args.out, "narration.wav"), (os.path.join(args.out, "narration.mp3") if args.mp3 else None)
    ffmpeg_loudnorm(raw_path, wav_out, mp3_out, args.lufs)
    os.remove(raw_path)
    run = {"engine": sorted({tts.tag(s["voice"]) for s in segments}), "precision": tts.precision, "synth_s": round(synth_s, 1), "cache_hits": hits,
           "audio_s": round(t, 3), "target_lufs": args.lufs, "fps": args.fps, "voices": sorted({s['voice'] for s in segments})}
    write_timeline(args.out, segments, run)
    json.dump(run, open(os.path.join(args.out, "run.json"), "w"), indent=1)
    rc = run_qa(args.out, args.asr, args.asr_min, args.retry, tts, lex, args.asr_confirm)
    sys.exit(rc)

def run_qa(out_dir, asr, asr_min, retry=0, tts=None, lex=None, confirm="medium"):
    segments = json.load(open(os.path.join(out_dir, "segments.json"), encoding="utf-8"))
    run = json.load(open(os.path.join(out_dir, "run.json")))
    issues = qa_segments(segments, out_dir, asr, asr_min, confirm=confirm)
    first_pass = [dict(x) for x in issues]
    if issues and retry and tts is not None:
        log(f"[vntts] {len(issues)} segment(s) flagged; regenerating up to {retry}x")
        for k in range(1, retry + 1):
            fixed = False
            for iss in list(issues):
                s = next(x for x in segments if x["i"] == iss["i"])
                if not any(f.startswith(("asr_", "speech_rate", "internal_silence", "empty")) for f in iss["flags"]):
                    continue
                t0 = time.time()
                a, _, _ = synth(tts, s["tts_text"], s["voice"], os.path.join(out_dir, ".cache"), retries=k)
                run["synth_s"] = round(run["synth_s"] + time.time() - t0, 1)
                sf().write(os.path.join(out_dir, s["wav"]), a, SR, subtype="PCM_16"); fixed = True
                s.setdefault("regenerated", 0); s["regenerated"] += 1
            if fixed:
                rebuild_full(out_dir, segments, run)
                issues = qa_segments(segments, out_dir, asr, asr_min, confirm=confirm)
            if not issues:
                break
    wav = os.path.join(out_dir, "narration.wav")
    lufs, tp = measure_loudness(wav)
    dur = ffprobe_dur(wav)
    checks = [
        {"name": "Đủ đoạn, không đoạn rỗng", "ok": all(s["end"] > s["start"] for s in segments), "detail": f"{len(segments)} đoạn"},
        {"name": "Thời lượng khớp timeline", "ok": dur is not None and abs(dur - run["audio_s"]) < 0.06,
         "detail": f"ffprobe {dur} s / timeline {run['audio_s']} s"},
        {"name": "Loudness đúng mục tiêu ±1 LU", "ok": lufs is not None and abs(lufs - run["target_lufs"]) <= 1.0, "detail": f"{lufs} LUFS"},
        {"name": "True peak ≤ -1 dBFS", "ok": tp is not None and tp <= -1.0, "detail": f"{tp} dBFS"},
        {"name": "Không đoạn bị gắn cờ", "ok": not issues, "detail": f"{len(issues)} đoạn cần nghe lại"},
        {"name": "Giấy phép: không dùng giọng phi thương mại (v2 pack)", "ok": not ({s['voice'] for s in segments} & NC_VOICES),
         "detail": ", ".join(run["engine"]) if isinstance(run["engine"], list) else run["engine"]},
    ]
    sims = [s["asr_similarity"] for s in segments if "asr_similarity" in s]
    report = {"pass": all(c["ok"] for c in checks), "duration_s": dur, "segments": len(segments), "voices": run["voices"],
              "lufs": lufs, "true_peak_db": tp, "target_lufs": run["target_lufs"], "synth_s": run["synth_s"],
              "rtf": round(run["synth_s"] / run["audio_s"], 3) if run["audio_s"] else None, "precision": run["precision"],
              "cache_hits": run["cache_hits"], "asr": asr, "asr_mean": round(sum(sims) / len(sims), 3) if sims else None,
              "checks": checks, "issues": issues, "first_pass_flags": first_pass,
              "regenerated": [s["i"] for s in segments if s.get("regenerated")]}
    json.dump(segments, open(os.path.join(out_dir, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_qa(out_dir, report)
    log(f"[vntts] QA {'PASS' if report['pass'] else 'FAIL'} · {dur}s · {lufs} LUFS · TP {tp} · issues {len(issues)} · ASR mean {report['asr_mean']}")
    return 0 if report["pass"] else 1

def rebuild_full(out_dir, segments, run):
    """Re-join the segment WAVs after a regeneration and recompute every start/end, the SRT and remotion.json."""
    n = np(); pieces, t = [], 0.0
    for s in segments:
        a, _ = sf().read(os.path.join(out_dir, s["wav"]), dtype="float32")
        g = s.get("gap_before", 0.0)
        if g > 0:
            pieces.append(n.zeros(int(round(g * SR)), dtype="float32")); t += g
        s["start"] = round(t, 3); t += len(a) / SR; s["end"] = round(t, 3)
        pieces.append(a)
    pieces.append(n.zeros(int(0.3 * SR), dtype="float32")); t += 0.3
    run["audio_s"] = round(t, 3)
    raw = os.path.join(out_dir, ".narration_raw.wav")
    sf().write(raw, n.concatenate(pieces), SR, subtype="FLOAT")
    mp3 = os.path.join(out_dir, "narration.mp3")
    ffmpeg_loudnorm(raw, os.path.join(out_dir, "narration.wav"), mp3 if os.path.exists(mp3) else None, run["target_lufs"])
    os.remove(raw)
    write_timeline(out_dir, segments, run)

def write_timeline(out_dir, segments, run):
    json.dump(segments, open(os.path.join(out_dir, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_srt(make_cues(segments), os.path.join(out_dir, "narration.srt"))
    fps, total = run.get("fps", 30), run["audio_s"]
    remotion = {"fps": fps, "durationInFrames": int(round(total * fps)), "audio": "narration.wav", "sampleRate": SR,
                "segments": [{"i": s["i"], "from": int(round(s["start"] * fps)),
                              "durationInFrames": max(1, int(round((s["end"] - s["start"]) * fps))),
                              "voice": s["voice"], "text": subtitle_text(s["text"])} for s in segments]}
    json.dump(remotion, open(os.path.join(out_dir, "remotion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(run, open(os.path.join(out_dir, "run.json"), "w"), indent=1)

def cmd_lines(args):
    """Lemo-Opuscar voice contract: lines.json [{id, text, voice?}] -> <id>.wav (trimmed) + dur.json"""
    lines = json.load(open(args.lines, encoding="utf-8"))
    os.makedirs(args.out, exist_ok=True)
    cache = os.path.join(args.out, ".cache"); os.makedirs(cache, exist_ok=True)
    lex = load_lexicon([os.path.join(SKILL, "lexicon.vi.json"), args.lexicon])
    tts = engine(args.precision, args.threads)
    for L in lines:
        check_voice(tts, L.get("voice") or args.voice)
    dur = {}
    for L in lines:
        v = L.get("voice") or args.voice
        a, _, _ = synth(tts, apply_lexicon(L.get("tts", L["text"]), lex), v, cache)
        sr = args.sr
        if sr != SR:
            import soxr
            a = soxr.resample(a, SR, sr).astype("float32")
        sf().write(os.path.join(args.out, f"{L['id']}.wav"), a, sr, subtype="PCM_16")
        dur[L["id"]] = round(len(a) / sr, 3)
        print(L["id"], dur[L["id"]], L["text"])
    json.dump(dur, open(os.path.join(args.out, "dur.json"), "w", encoding="utf-8"), indent=1)

def atempo(a, factor, tmp_dir):
    src, dst = os.path.join(tmp_dir, ".tempo_in.wav"), os.path.join(tmp_dir, ".tempo_out.wav")
    sf().write(src, a, SR, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-af", f"atempo={factor:.4f}",
                    "-c:a", "pcm_f32le", dst], check=True)
    b, _ = sf().read(dst, dtype="float32"); os.remove(src); os.remove(dst)
    return b

def video_md5(path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path, "-map", "0:v:0", "-c", "copy", "-f", "md5", "-"],
                       capture_output=True, text=True, check=True)
    return p.stdout.strip()

def cmd_revoice(args):
    """Swap the narration of a finished video without re-rendering a single frame: each new line starts where the old
    one started (the picture was cut to those times), is sped up a little only if it would run into the next line,
    then the video stream is copied bit for bit and the new audio (+ music bed, + subtitles) muxed in."""
    old = json.load(open(os.path.join(args.old, "segments.json"), encoding="utf-8"))
    new = json.load(open(os.path.join(args.new, "segments.json"), encoding="utf-8"))
    norm = lambda t: re.sub(r"\s+", " ", t).strip()
    if len(old) != len(new) or any(norm(o["text"]) != norm(n["text"]) for o, n in zip(old, new)):
        sys.exit("vntts revoice: the two narrations are not the same script (segment count or text differ). "
                 "Narrate the SAME script with the new voice first.")
    work = os.path.splitext(args.out)[0] + "_revoice"; os.makedirs(work, exist_ok=True)
    vdur = ffprobe_dur(args.video)
    n = np(); track = n.zeros(int(round(vdur * SR)) + SR, dtype="float32"); rows, cues = [], []
    for k, (o, nw) in enumerate(zip(old, new)):
        a, _ = sf().read(os.path.join(args.new, nw["wav"]), dtype="float32")
        nxt = old[k + 1]["start"] if k + 1 < len(old) else vdur
        room = max(0.2, nxt - o["start"] - args.min_gap)
        d0, tempo = len(a) / SR, 1.0
        if d0 > room:
            tempo = min(d0 / room, args.max_tempo)
            a = atempo(a, tempo, work)
        s0 = int(round(o["start"] * SR)); e0 = min(len(track), s0 + len(a))
        track[s0:e0] += a[: e0 - s0]
        end = o["start"] + len(a) / SR
        rows.append({"i": o["i"], "start": o["start"], "old_dur": round(o["end"] - o["start"], 3), "new_dur": round(d0, 3),
                     "tempo": round(tempo, 3), "end": round(end, 3), "overlap_next_s": round(max(0.0, end - nxt), 3)})
        cues.append({"i": o["i"], "start": o["start"], "end": round(end, 3), "text": nw["text"]})
    track = track[: int(round(vdur * SR))]
    raw = os.path.join(work, ".raw.wav"); sf().write(raw, track, SR, subtype="FLOAT")
    narr = os.path.join(work, "narration.wav")
    ffmpeg_loudnorm(raw, narr, None, -16.0); os.remove(raw)
    srt = os.path.join(work, "narration.srt"); write_srt(make_cues(cues), srt)
    final_audio = os.path.join(work, "mix.wav")
    if args.music:
        subprocess.run(["sh", os.path.join(HERE, "mix.sh"), narr, args.music, final_audio, str(args.music_db), str(args.lufs)], check=True)
    else:
        ffmpeg_loudnorm(narr, final_audio, None, args.lufs)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", args.video, "-i", final_audio]
    maps = ["-map", "0:v:0", "-map", "1:a"]
    if args.subs:
        cmd += ["-i", srt]; maps += ["-map", "2:s", "-c:s", "mov_text" if args.out.lower().endswith((".mp4", ".mov", ".m4v")) else "srt",
                                    "-metadata:s:s:0", "language=vie"]
    subprocess.run(cmd + maps + ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-metadata:s:a:0", "language=vie",
                                 "-t", f"{vdur:.3f}", "-movflags", "+faststart", args.out], check=True)
    same = video_md5(args.video) == video_md5(args.out)
    lufs, tp = measure_loudness(args.out)
    od = ffprobe_dur(args.out)
    over = [r for r in rows if r["overlap_next_s"] > 0]
    checks = [{"name": "Hình giữ nguyên từng bit (không render lại)", "ok": same, "detail": "md5 luồng video trùng" if same else "KHÁC"},
              {"name": "Thời lượng giữ nguyên", "ok": od is not None and abs(od - vdur) < 0.1, "detail": f"{od} s / gốc {vdur} s"},
              {"name": f"Loudness {args.lufs} ±1 LU, peak ≤ -1", "ok": lufs is not None and abs(lufs - args.lufs) <= 1 and tp <= -1.0,
               "detail": f"{lufs} LUFS · {tp} dBFS"},
              {"name": "Không câu nào lấn sang câu sau", "ok": not over, "detail": f"{len(over)} câu lấn" + (f": {[r['i'] for r in over]}" if over else "")},
              {"name": f"Tăng tốc ≤ {args.max_tempo}x", "ok": all(r["tempo"] <= args.max_tempo for r in rows),
               "detail": f"{sum(r['tempo'] > 1 for r in rows)} câu được tăng tốc, tối đa {max(r['tempo'] for r in rows)}x"}]
    rep = {"pass": all(c["ok"] for c in checks), "video": args.video, "out": args.out, "checks": checks, "lines": rows}
    json.dump(rep, open(os.path.join(work, "revoice_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(f"[vntts] revoice {'PASS' if rep['pass'] else 'FAIL'} · " + " · ".join(f"{c['name']}: {c['detail']}" for c in checks))
    sys.exit(0 if rep["pass"] else 1)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    def common(p):
        p.add_argument("--precision", default="auto", choices=["auto", "int8", "fp32"])
        p.add_argument("--threads", type=int, default=0)
        p.add_argument("--voice", default="Hải Đăng")
        p.add_argument("--lexicon", default=None, help="extra JSON {\"viết\": \"đọc\"} applied after the built-in one")
    p = sub.add_parser("voices"); p.add_argument("--precision", default="auto")
    p = sub.add_parser("narrate"); p.add_argument("script"); p.add_argument("out"); common(p)
    p.add_argument("--max-chars", type=int, default=220)
    p.add_argument("--lufs", type=float, default=-16.0, help="narration stem target; the final mix is mastered to -14")
    p.add_argument("--mp3", action="store_true", default=True); p.add_argument("--no-mp3", dest="mp3", action="store_false")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--asr", default="small", help="faster-whisper model for the listening check, or 'off'")
    p.add_argument("--asr-min", type=float, default=0.80)
    p.add_argument("--asr-confirm", default="medium", help="larger model for a second opinion on flagged segments, or 'off'")
    p.add_argument("--retry", type=int, default=2, help="regenerate flagged segments up to N times")
    p = sub.add_parser("lines"); p.add_argument("lines"); p.add_argument("out"); common(p)
    p.add_argument("--sr", type=int, default=SR)
    p = sub.add_parser("qa"); p.add_argument("out"); p.add_argument("--asr", default="small"); p.add_argument("--asr-min", type=float, default=0.80)
    p.add_argument("--asr-confirm", default="medium")
    p = sub.add_parser("revoice", help="swap the narration of a finished video, no re-render")
    p.add_argument("video"); p.add_argument("old", help="narrate OUT_DIR of the voice in the video (segments.json)")
    p.add_argument("new", help="narrate OUT_DIR of the SAME script with the new voice"); p.add_argument("out")
    p.add_argument("--music", default=None, help="music bed to duck under the new voice (the original mix cannot be un-mixed)")
    p.add_argument("--music-db", type=float, default=-20.0); p.add_argument("--lufs", type=float, default=-14.0)
    p.add_argument("--max-tempo", type=float, default=1.12, help="max speed-up for a line that would run into the next")
    p.add_argument("--min-gap", type=float, default=0.12, help="seconds kept before the next line starts")
    p.add_argument("--no-subs", dest="subs", action="store_false", default=True)
    a = ap.parse_args()
    if a.cmd == "voices": cmd_voices(a)
    elif a.cmd == "narrate": cmd_narrate(a)
    elif a.cmd == "lines": cmd_lines(a)
    elif a.cmd == "revoice": cmd_revoice(a)
    elif a.cmd == "qa": sys.exit(run_qa(a.out, a.asr, a.asr_min, confirm=a.asr_confirm))

if __name__ == "__main__":
    main()
