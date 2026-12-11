---
name: hyperframes-kinetic
description: Kinetic-text and motion-graphics videos in Vietnamese (Shorts 9:16 and YouTube 16:9) rendered offline on CPU with the HyperFrames CLI (Apache-2.0, HTML + GSAP), timed to a vieneu-tts narration, telemetry off and no HeyGen account. Builds a whole video from the narration with one command (headline per paragraph, counters, pills, progress bar, three themes), passes the HyperFrames check gate including the TikTok/Reels/Shorts safe area, then masters to −14 LUFS with soft subtitles. Use for "video chữ động", "kinetic typography", "motion graphics", "Shorts dạng chữ", "video tips/listicle", "top 5", quote or fact videos, intros, title cards and lower thirds, or text scenes inside a longer film.
---

# hyperframes-kinetic

Data-driven kinetic-text videos: the narration decides the timing, one scene per paragraph. Free, offline, CPU.
The user works from a phone: run every command yourself, never ask them to.

## Install (first use, ~30 s)

```bash
bash ~/.claude/skills/hyperframes-kinetic/scripts/install.sh   # hyperframes@0.10.33 into ~/.local/share/hyperframes
```

Needs Node ≥ 22.19, ffmpeg, a headless Chrome (the Playwright one in `/opt/pw-browsers` is found automatically)
and the Inter fonts (`apt-get install -y fonts-inter` if `vendor.sh` says they are missing).

## Make a video (6 steps)

```bash
K=~/.claude/skills/hyperframes-kinetic/scripts
VNTTS="$HOME/.local/share/vieneu-tts/venv/bin/python -I $HOME/.claude/skills/vieneu-tts/scripts/vntts.py"
# 1. narration: one paragraph per scene (blank line between paragraphs), QA must say PASS
$VNTTS narrate script.md voice
# 2. project: auto text from the narration, or your own text per scene with --scenes
python3 -I $K/kinetic.py --voice voice --out proj --aspect 9:16 --theme night --scenes scenes.json
# 3. offline assets: GSAP 3.15.0 (sha256-checked) and Inter into proj/assets
bash $K/vendor.sh proj
# 4. gate + look: must print "Check passed"; then read the contact sheet
(cd proj && $K/hf.sh check . && $K/hf.sh snapshot . --frames 6 -o snaps)
# 5. render, then master to -14 LUFS with soft Vietnamese subtitles
(cd proj && $K/hf.sh render . -o ../render.mp4 --workers 2 --quality delivery)
bash $K/finish.sh render.mp4 voice/narration.srt final.mp4 [bed.wav]
# 6. QA gate: must end with PASS
python3 -I ~/.claude/skills/film-studio/scripts/qa_film.py final.mp4 --expect <seconds>
```

`scenes.json` (one object per paragraph, every key optional; see `examples/doc-sach-scenes.json`):

```json
[{"head": "Đọc sách mỗi ngày?", "pills": ["3 thói quen nhỏ"]},
 {"kicker": "Thói quen 1", "count": 10, "count_label": "trang", "head": "mỗi tối", "sub": "Đều đặn hơn số lượng"}]
```

- Without `--scenes` the headline is the paragraph's first sentence (a leading label such as "Một:" becomes the
  kicker) and the sub line is its second sentence. Good for drafts; write `scenes.json` for anything published:
  headlines of 2–6 words read far better than whole sentences.
- `"sub": ""` hides the sub line. The sub appears when its sentence is spoken, pills on the third sentence.
- Themes: `paper` (cream, ink, orange), `night` (navy, white, amber), `bold` (yellow, black, red).
- 9:16 text stays inside the area TikTok, Reels and Shorts all leave clear (x 130–770, y 300–1240), so no app
  button covers it. 16:9 uses the whole frame with 160 px margins.
- Music: `finish.sh render.mp4 voice/narration.srt final.mp4 bed.wav` puts a bed under the voice with ducking
  (music −20 dB, dips while someone speaks). Make the bed with the acestep-music skill.

For a scene the builder can't express (drawn objects, a custom diagram), copy `proj/index.html`, add the elements
and GSAP tweens by hand, and keep the rules below; `examples/build_doc_sach.py` is a hand-made example (books on a
shelf, a crossed-out bell, counters).

## Rules (checked in practice)

- Every tween goes on the one paused timeline registered as `window.__timelines["main"]`, and every timed element
  has `class="clip"`, `data-start`, `data-duration` and `data-track-index`.
- Never put a CSS `transform` on an element GSAP animates (check fails with `gsap_css_transform_conflict`): use
  `tl.fromTo` or `gsap.set`. GSAP's `scaleX` replaces a CSS `rotate`, so set rotation with `gsap.set` too.
- Frame 0 must show something (it is the thumbnail): the first scene's headline starts visible.
- Never let the picture stand still while the voice talks: `kinetic.py` gives each scene's `.stage` a slow 4 % push
  (more would leave the 9:16 safe area). Run `film-studio/scripts/qa_film.py` on the final file; it fails on a
  picture held still for 4 s or more.
- The audio clip's `data-duration` is the narration's real end, the composition 0.6 s longer.
- Remaining check warnings `timeline_track_too_dense` and `nested_structure_needs_subcomposition` are about the
  Studio timeline view only; they don't change the render.

## Safety (why the wrapper exists)

`scripts/hf.sh` runs the pinned local CLI with `HYPERFRAMES_NO_TELEMETRY=1` and `HYPERFRAMES_SKIP_SKILLS=1`, and
refuses `usage`, `share` and `publish`. Never run `npx hyperframes@latest`, never install HyperFrames' own agent
skills (`/hyperframes` tells agents to run `hyperframes usage`, which reads the Claude login token from
`~/.claude/.credentials.json` and sends it out), never use `media-use` (paid HeyGen credits) or `templates`
(HyperFrames Pro). `kinetic.py` writes no `package.json`, so nothing in the project calls npx.

## Speed (measured, 4-core CPU, no GPU)

See `BENCHMARK.md`. A 31 s 1080p video: build < 1 s, check about 1 min, render 26–41 s with `--workers 2`
(about real time; the whole render needs ~1.8 GB RAM; use 3 workers at most on 16 GB).

## Licences

HyperFrames CLI Apache-2.0 · GSAP 3.15.0 GreenSock Standard License (no charge, commercial use allowed) · Inter
SIL OFL 1.1 · narration from vieneu-tts (see its NOTICE). All fine for monetised YouTube. Details in `NOTICE.md`.
