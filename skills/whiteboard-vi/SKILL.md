---
name: whiteboard-vi
description: Vietnamese autopilot wrapper for the srt-whiteboard-animation skill (hand-drawn whiteboard videos, VideoScribe style, a hand with a marker revealing line art in sync with narration), with the fixes it needs on Linux and for Vietnamese channels: no Chinese replies, no stop-and-confirm steps, a Linux font for previews, a hand image without the printed Chinese joke, scenes split by paragraph from vieneu-tts timings, 9:16 subtitles re-wrapped, automatic QA. Use for "video vẽ tay", "whiteboard", "hoạt hình bảng trắng", "giải thích bằng hình vẽ", explainer videos drawn by hand in 16:9 or Shorts 9:16.
---

# whiteboard-vi

Runs the unmodified `srt-whiteboard-animation` skill (MIT, pinned at v1.0.0 / 696a724, installed next to this one)
in autopilot for Vietnamese films. Reply in Vietnamese; do not stop for confirmation between its steps (strategy →
line art → annotation → render): decide, check the preview yourself, continue. The user works from a phone: run
every command yourself.

## Setup (first use)

```bash
SK=~/.claude/skills/srt-whiteboard-animation; WV=~/.claude/skills/whiteboard-vi
python3 $SK/scripts/prepare_env.py          # its own .venv: opencv-python, numpy, av (~590 MB)
PY=$SK/.venv/bin/python
```

## Workflow

1. **Voice and timing:** write `script.md` with one paragraph per scene (8–30 s each), then
   `vieneu-tts narrate script.md voice` → `narration.wav`, `narration.srt`, `segments.json` (QA must PASS).
   Scenes follow paragraphs, not `parse_srt.py`'s 25–35 s chunks.
2. **Line art per scene** (paper `#F5EBD7`, dark-grey strokes, accents only red/orange/blue, no text in the art):
   - drawn in code as SVG, then `node $WV/scripts/svg2png.js scenes-16x9 scenes-9x16` (uses the preinstalled
     Playwright); `examples/make_scenes.py` is a full worked example with element timing;
   - or generated with the sdcpp-image skill: prompt "clean black ink line drawing on plain white paper, simple
     outlines, no shading, no text", then threshold to ink and recolour (not yet tested in production).
3. **Annotation:** one `<scene>.annotation.json` per scene: each element's region, `sequence`, `startMs`,
   `durationMs` timed to the sentence that mentions it (from `segments.json`). Finish every element at least
   0.8 s before the scene ends: the renderer always holds the finished picture ≥ 0.5 s and would lengthen the scene.
4. **Preview (check it yourself):**
   `$PY $WV/scripts/preview_linux.py $SK/scripts/render_annotation_preview.py scene.png scene.annotation.json preview.png`
   (runs the original script with DejaVu Sans instead of its hard-coded Windows font).
5. **Render** each scene with the clean hand, up to 3 scenes in parallel on 4 cores (~1 core and ~830 MB each):
   `$PY $SK/scripts/render_stream_whiteboard.py scene.png scene.annotation.json scene.mp4 $WV/assets/drawing-hand-vi.png --fps 30 --cap-long-edge 1920`
6. **Join and sound:** `$PY $SK/scripts/merge_scenes.py --inputs s1.mp4 s2.mp4 ... --output joined.mp4`, then
   `bash ~/.claude/skills/film-studio/scripts/assemble.sh` (or `vieneu-tts/scripts/mix.sh` with a bed from
   acestep-music) for −14 LUFS, ducked music and soft subtitles.
7. **9:16 Shorts:** keep the bottom band empty for subtitles, re-wrap them to 30 characters
   (`python3 $WV/scripts/rewrap_srt.py narration.srt narration_9x16.srt 30`) and burn them in.
8. **QA:** adapt `examples/qa_whiteboard.py` (scene names and paths) and require every check to PASS: duration,
   picture within 0.1 s of the narration, first frame blank paper, each scene fully drawn at its end (ink coverage
   ≥ 0.99), −14 ±1 LUFS, peak ≤ −1 dBFS, subtitles inside spoken segments.

Speed (measured): about 5 s of render per 1 s of video per aspect ratio, so a 10-minute film ≈ 17 min per aspect on
4 cores with 3 scenes in parallel.

## Files

- `assets/drawing-hand-vi.png`: copy of the skill's `drawing-hand.png` (MIT) with the printed text removed by
  `scripts/clean_hand.py`; the original stays untouched.
- `scripts/preview_linux.py`, `rewrap_srt.py`, `svg2png.js`, `clean_hand.py`, and the examples were written for
  this project and may be used and changed freely. Sample film: `deliverables/srt-whiteboard-animation/` in the
  `shophn/video-backup` repo.
