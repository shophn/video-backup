---
name: vieneu-tts
description: Vietnamese voice-over (giọng đọc, lồng tiếng, thuyết minh, TTS tiếng Việt) for any film or video project, offline on CPU with VieNeu-TTS v3 Turbo, free and commercially licensed. Turns a long script into narration.wav/mp3 with chunking, pronunciation normalisation, several characters' voices, subtitles (SRT), a Remotion timeline and an automatic QA report; also writes per-line WAVs in Lemo-Opuscar's lines.json format, and mixes a music bed with ducking in FFmpeg. Use whenever a video, film, short, explainer or podcast needs Vietnamese speech, or the user asks for VieNeu, giọng đọc tiếng Việt, voice-over, đọc kịch bản, or to replace Edge/Google TTS with an offline voice.
---

# vieneu-tts: Vietnamese narration, offline

Engine: VieNeu-TTS 3.8.7, mode `v3turbo`, ONNX on CPU (no torch, no GPU, no API key, no cost).
48 kHz mono. RTF ≈ 0.6 with int8 on a 4-core VNNI CPU (60 s of speech in about 40 s), about 0.9 with fp32.

## Setup (once per machine)

```bash
sh "<skill dir>/scripts/install.sh" models
```
It creates a venv at `~/.local/share/vieneu-tts/venv`, installs pinned packages and caches the models (VieNeu v3 Turbo + MOSS codec ≈0.9 GB, faster-whisper small + medium for QA ≈2 GB; needs the network this one time). After that every run is offline: the script sets `HF_HUB_OFFLINE=1` as soon as the model is cached. Set `VNTTS_ONLINE=1` to allow downloads again.

Call it as `VNTTS="$HOME/.local/share/vieneu-tts/venv/bin/python <skill dir>/scripts/vntts.py"`.

## 1. Long script → narration (main path)

```bash
$VNTTS narrate script.md out/ --voice "Hải Đăng"      # --precision int8|fp32  --lufs -16  --fps 30  --asr small|off
```
Script format:
- A blank line starts a new paragraph (0.7 s pause). Sentences get 0.32 s, questions and exclamations 0.38 s, a change of speaker 0.45 s.
- `# Heading` lines are not read.
- `[giọng: Mai Anh]` switches the narrator voice from that point on.
- Dialogue: declare `[vai: Bé An = Ngọc Huyền]` once, then write `Bé An: lời thoại`.
- `[nghỉ: 1.5]` adds an extra pause in seconds.
- Emotion cues `[cười]`, `[thở dài]`, `[hắng giọng]` are spoken (experimental) and dropped from the subtitles.
- Numbers, dates, %, units, Roman numerals and abbreviations are expanded by VieNeu's normaliser (sea-g2p). Write them as digits in the script; subtitles keep the digits.
- Brand names and words the model mispronounces go in a lexicon: built-in `lexicon.vi.json`, plus a project one with `--lexicon du-an.json` (`{"viết": "đọc"}`). The lexicon changes only what is spoken, never the subtitles.

Outputs in `out/`:

| File | Use |
|---|---|
| `narration.wav` (48 kHz PCM16, −16 LUFS, TP −1.5) and `narration.mp3` (192 kbps) | the voice stem |
| `segments.json` | every sentence with `start`/`end` in seconds, voice, original text and spoken text |
| `narration.srt` | subtitles, at most 2 lines and about 84 characters per cue |
| `remotion.json` | `{fps, durationInFrames, audio, segments:[{from, durationInFrames, text, voice}]}` |
| `qa_report.md` / `.json` | PASS/FAIL with the reasons |
| `segments/NNNN.wav`, `.cache/` | per-segment audio. The cache makes re-runs and resumes free |

Long films (8–30 min): run one `narrate` per episode or chapter. A re-run after a crash or a text edit only synthesises the changed sentences.

## 2. Automatic QA (runs at the end of `narrate`; `$VNTTS qa out/` re-runs it)

- Each segment: not empty, speech rate 2.5–8.5 syllables per second, no clipping, no internal silence over 1.2 s.
- Listen-back: faster-whisper `small` transcribes each segment and compares it with the script after both are normalised (numbers spelled out, accents kept) and the initials Whisper confuses in Vietnamese are folded (gi/r→d, tr→ch, s→x). Similarity must be at least `--asr-min 0.80`.
- A segment that fails gets a second opinion from faster-whisper `medium` (`--asr-confirm medium`, or `off`). It is flagged only if both models fail it. If the medium model is not cached the step is skipped, not failed.
- Flagged segments are regenerated up to `--retry 2` times. Then the timeline, SRT and remotion.json are rebuilt from the new audio. `qa_report.md` lists the first-pass flags and which segments were regenerated.
- Whole file: duration equals the timeline, loudness is the target ±1 LU, true peak ≤ −1 dBFS, only licensed voices are used.
- Exit code: 0 = PASS, 1 = FAIL. Read `qa_report.md` and listen to the segments it lists.

Whisper small often mishears Vietnamese tones (ánh sáng → "anh sang") and foreign words (Rây-lây → "ghi lây"). The check catches dropped words, babble and wrong numbers, not tone errors. A similarity of 0.85–0.95 is normal for correct speech. A foreign name that keeps failing usually needs a lexicon entry (`{"Rayleigh": "Rây-lây"}`), not more retries.

## 3. Lemo-Opuscar (same contract as `core/tts/tts.py`)

```bash
$VNTTS lines lines.json voices/ [--sr 48000]   # lines.json = [{"id","text","voice"?,"tts"?}]
```
Writes `voices/<id>.wav` (silence trimmed) and `voices/dur.json` `{id: seconds}`, exactly like Kokoro's `tts.py`. Use it wherever a Lemo-Opuscar guide says `core/tts/tts.py lines.json out/` and the film is in Vietnamese. Lemo's `asr_check.py` has no Vietnamese number rules, so check with `$VNTTS qa` (narrate output) or by listening. Then mix and master as Lemo's TECHNIQUE.md §6 says (`core/render/mux.sh` → −14 LUFS).

## 4. Remotion

`templates/remotion/` is a working project: Remotion 4.0.549, compositions 16:9 and 9:16, with captions that follow `remotion.json`.
1. Copy the template.
2. Put `narration.wav` (or the mix) and `remotion.json` into `public/`.
3. Run:
```bash
npx remotion render src/index.ts narrated-16x9 out.mp4
```
The duration comes from `remotion.json` through `calculateMetadata`. Put scene changes on `segments[].from`. **Licence:** Remotion is free for individuals and companies of up to 3 employees. Larger for-profit companies need a Remotion company licence.

## 5. FFmpeg: music bed with ducking, master −14 LUFS

```bash
sh "<skill dir>/scripts/mix.sh" narration.wav music.wav mix.wav -18 -14   # music gain dB, target LUFS
```
A sidechain compressor drops the music by about 10–15 dB while someone speaks. A two-pass loudnorm then masters to −14 LUFS / −1.5 dBTP. To burn subtitles:
```bash
ffmpeg -i video.mp4 -vf subtitles=narration.srt -c:a copy out.mp4
```

## 6. Swap the voice of a finished video (no re-render)

```bash
$VNTTS narrate script-giong-moi.md new/ --voice "Ngọc Linh"      # the SAME script, new voice
$VNTTS revoice film.mp4 old/ new/ film_giong-moi.mp4 --music bed.wav --music-db -24
```
`old/` is the narrate output that is in the film (its `segments.json`). Each new line starts where the old one started, because the picture was cut to those times. A line that would run into the next one is sped up, at most `--max-tempo 1.12`. The video stream is copied bit for bit (QA compares its md5), and the new voice, the ducked music bed (if given) and rebuilt subtitles are muxed in. The source file is never modified. The old mix cannot be un-mixed, so pass the music bed separately. Subtitles burned into the picture stay as they are: same text, timing close but not exact. Report: `<out>_revoice/revoice_report.json`. 39 s film: 8 s, 166 MB RAM.

## 7. Draft voice "VAIS-1000" (Piper via sherpa-onnx): previews only

`sh install.sh --piper` adds `--voice VAIS-1000`: Piper `vi_VN-vais1000-medium` (female, North, 63 MB) run by sherpa-onnx 2.0.4 in lexicon mode, from k2-fsa/sherpa-onnx GitHub releases (sha256-pinned, no Hugging Face). It is 7–8× faster than VieNeu (RTF ≈ 0.1 against ≈ 0.8) and works in any script, also mixed with VieNeu voices.
- **Not for released videos.** QA on three 33–36 s stories (whisper-medium on every sentence): syllable error rate 17.2 % against 10.0 % for VieNeu Ngọc Linh, tones as good (96.4 % against 96.5 %), comma pauses short (80–100 ms against 120–180 ms), slightly fast (4.5 against 4.2 syllables/s), wider pitch swings (10–12.5 against 8.6–9 semitones); all 3 failed the QA gate (VieNeu: 1 of 3, the archaic legend that Whisper also mishears). Synthesis of a 34 s story: 4.8 s and 0.4 GB RAM against 22.7 s and 1.0 GB. Weak final consonants: giặc→"giặt", gươm→"gương", chuôi→"chuối". Licence not settled: the voice was fine-tuned from Piper's English "lessac" voice, trained on Blizzard 2013 data whose licence is research-only (see NOTICE.md).
- Use it for animatics, timing drafts and quick previews, then re-voice with VieNeu through `revoice`.
- The lexicon frontend **silently drops unknown words**. `vntts.py` splits unknown words into known syllables (nitơ → ni tơ), turns hyphens into spaces, warns before synthesis and flags `oov_…` in QA. Anything else (TP.HCM, English names) needs a `--lexicon` entry written as Vietnamese syllables (`"Rayleigh": "Rây-lây"`).
- Numbers, dates, currency and % are read by the official `vietnamese_tn.fst` (heard back by Whisper as "ngày 15 tháng 3 năm 2026", "50.000 đồng", "20%", "5 giờ 30").
- Tuning `VNTTS_PIPER_NOISE`, `VNTTS_PIPER_NOISE_W`, `VNTTS_PIPER_LENGTH` (model-card defaults 0.667 / 0.8 / 1.0) did not improve clarity in tests.

## Voices (v3 Turbo, 25 presets + draft VAIS-1000; `$VNTTS voices` is authoritative)

- North, male: Hải Đăng (default), Thiện Minh (storytelling), Thanh Bình, Phạm Tuyên, Xuân Vĩnh, Quốc Tuấn, Minh Đức (news), Thiền Tâm Đức, Adam bựa.
- North, female: Ngọc Huyền, Mai Anh (news), Trúc Ly, Ngọc Linh, Đoan Trang, Quỳnh Anh.
- Central: Quang Sơn (male), Ngọc Trân (female).
- South, male: Thái Sơn, Minh Triết, Đức Trí, Adam.
- South, female: Thùy Dung, Thục Đoan, Mỹ Duyên, Kim Thanh.

The label reads `Gender · Region · Style`. In it, "Nam" means both *male* (first field) and *South* (second field), so parse by position. `style=` is ignored on v3 Turbo: choose the voice for the reading character.

## Licence and safety (check before every commercial use)

- Code: Apache-2.0. v3 Turbo weights and the MOSS audio codec: Apache-2.0. According to the model card, the 25 preset speakers consented to synthetic use, so YouTube monetisation is allowed.
- **Never** use mode `v2` or its voices `Binh, Tuyen, Vinh, Doan, Ly, Ngoc`. They are CC BY-NC 4.0, and `vntts.py` refuses them.
- Voice cloning (`ref_audio=`) is only allowed with the speaker's permission. Never clone a real person without it. `vntts.py` does not clone.
- Never call `save_voices()` or `add_voice(..., save=True)`. They rewrite the package's preset file.
- Draft voice VAIS-1000: dataset VAIS-1000 is CC BY 4.0 (credit required), but the weights were fine-tuned from Piper "lessac", whose Blizzard 2013 data licence excludes commercial use. Do not publish narration made with it until that is cleared.
- No telemetry: HF and Gradio telemetry are off. The web UI (`vieneu-web`) and `vieneu-serve` are not used. `serve` calls ipify to look up the public IP.

Credits: lessons on licensing and voice labels come from the `offline-voice` skill of notivn/AIEV (MIT). The engine is VieNeu-TTS by Phạm Nguyễn Ngọc Bảo (Apache-2.0). See NOTICE.md.
