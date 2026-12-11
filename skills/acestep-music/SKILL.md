---
name: acestep-music
description: Instrumental background music for videos and films, generated offline on CPU with ACE-Step 1.5 through acestep.cpp (both MIT, so the music can be used on monetised YouTube with no attribution required), from a short text description of style, instruments and mood, at an exact length, faded and loudness-set, ready to be ducked under Vietnamese narration. Use when a video needs "nhạc nền", background music, a music bed, intro/outro music, a mood per scene, or royalty-free music that will not trigger Content ID claims from a music library.
---

# acestep-music

A music bed from a caption, offline, free, commercially usable. The user works from a phone: run everything
yourself.

## Install (first use: build ~5 min, models 4.4 GB)

```bash
bash ~/.claude/skills/acestep-music/scripts/install.sh
```

Builds `ace-lm` and `ace-synth` from acestep.cpp at commit 973517b (CPU, native, no BLAS) in
`~/.local/share/acestep/src/build/` and downloads four GGUF files (SHA-256 checked) into its `models/`.
`ace-server` is never built or started (its script listens on every network interface).

## Make a bed

```bash
M="python3 -I $HOME/.claude/skills/acestep-music/scripts/music.py"
$M "gentle lo-fi acoustic, soft felt piano, nylon guitar, brushed drums, warm, hopeful" --duration 45 --out bed.wav --bpm 80 --key "C major" --seed 42
```

- Output: 48 kHz stereo WAV, exact length, 0.5 s fade in, up to 3 s fade out, about −18 LUFS, and `bed.wav.json`
  (caption, seed, model, licence, timing, where the music ended, QA). Exit 0 = QA PASS (right length, not silent,
  music still playing in the last seconds), 2 = failed.
- ACE-Step writes songs with their own ending, sometimes seconds before the length asked for (measured: a 57 s bed
  went silent at 50 s). The script therefore generates 15 % more (at least 4 s), cuts at `--duration`, tries the
  next seed when the music still stops early (`--retries 1`), and loops the piece with a cross-fade as a last
  resort. Never pad a bed with silence: an end card needs music under it.
- Uses every physical core (`ACESTEP_THREADS`, set automatically; upstream uses half the logical cores).
- Same caption + same seed = the same music (DiT alone). `--lm` adds the 0.6B planner first: sometimes a better
  arrangement, but random every run. "instrumental, no vocals" is added to every caption.
- 10–240 s per call. For an 8–30 minute film make one bed per act or mood and let them cross-fade
  (`ffmpeg -i a.wav -i b.wav -filter_complex acrossfade=d=3`), or loop a 2-minute bed (`mix.sh` loops it).
- Under narration: `sh ~/.claude/skills/vieneu-tts/scripts/mix.sh narration.wav bed.wav mix.wav -12 -14` ducks the
  music while someone speaks and masters to −14 LUFS. −12 puts these −18 LUFS beds about 14 dB under the voice in
  the pauses (measured on the pilot); −20 makes them almost inaudible. `hyperframes-kinetic/scripts/finish.sh` and
  `film-studio/scripts/assemble.sh` take the bed as an argument and do the same.

## Caption recipes (English captions work best)

| Film | Caption |
|---|---|
| History, documentary | "cinematic orchestral underscore, soft strings, low piano, distant taiko, reflective, slow build" |
| Vietnamese folk feel | "traditional Vietnamese folk instrumental, dan tranh zither, bamboo flute, gentle, peaceful" |
| Science explainer | "light electronic ambient, plucked synth arpeggio, soft pads, curious, steady pulse" |
| Kids, comic, manga | "playful cartoon underscore, pizzicato strings, glockenspiel, bouncy, cheerful" |
| Tension, mystery | "dark ambient drone, low cello, sparse piano, suspenseful, slow" |
| Tips, Shorts | "upbeat lo-fi hip hop, mellow keys, vinyl texture, head-nodding groove" |

Never ask for an existing song, artist or soundtrack by name ("in the style of ..."): describe instruments and mood.

## Speed (measured, 4-core CPU, no GPU)

See `BENCHMARK.md`.

## Licences

ACE-Step 1.5 weights and code MIT (Copyright 2026 ACEStep), GGUF conversion Serveurperso/ACE-Step-1.5-GGUF MIT,
acestep.cpp MIT. Details and suggested credit line in `NOTICE.md`.
