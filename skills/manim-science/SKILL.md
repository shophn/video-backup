---
name: manim-science
description: Science, math, physics and history-of-science explainer videos in Vietnamese made with Manim Community 0.22.1 (MIT) on CPU, timed to a vieneu-tts narration, with formulas in Typst (no LaTeX), graphs, diagrams and simple scene animation, muxed with soft Vietnamese subtitles at −14 LUFS. Use for "video khoa học", "giải thích công thức", "định luật", "toán", "vật lý", "hoá học", physics or math explainers, animated graphs and equations, or a science segment inside a longer film.
---

# manim-science: Vietnamese science explainers with Manim

Proven on "Định luật tán xạ Rayleigh" (38.9 s, 1920x1080 30 fps): render 27 s wall, 1.8 CPU cores, 0.7 GB RAM
(`examples/rayleigh.py`, script `examples/rayleigh-script.md`).

## Install (do it yourself, never ask the user to run commands)
`bash <skill>/scripts/install.sh` → Manim 0.22.1 with Typst math as a uv tool (`manim` on PATH). It installs
libcairo2-dev, libpango1.0-dev and pkg-config with apt if they are missing. About 1 min.

## Pipeline
1. **Script**: one paragraph per visual beat, `[giọng: <VieNeu voice>]` on top; numbers read as words where the
   reading matters ("năm phẩy chín"). Narrate with the vieneu-tts skill → `voice/narration.wav`, `narration.srt`,
   `segments.json` (paragraph start/end times). Check its QA passes.
2. **Scene**: copy `templates/scene.py`. Each beat begins with `self.until(START[i])`, so picture and voice stay in
   sync whatever the narration length. Keep each beat's animations shorter than its paragraph.
3. **Draft**: `SEGMENTS=voice/segments.json manim -ql --disable_caching scene.py Film`, then
   `scripts/sheet.sh <draft.mp4> sheet.png <8 times>` and LOOK at the sheet before the final render.
4. **Final**: `manim -qh --fps 30 --disable_caching scene.py Film` (-qh alone is 60 fps: twice the work).
5. **Mux**: `scripts/mux.sh <render> voice/narration.wav voice/narration.srt out.mp4` → −14 LUFS, soft subtitles,
   the render's full length.

## Rules learned the hard way
- No LaTeX on these machines: `Tex`/`MathTex` and axis numbers fail. Use `MathTypst` for formulas,
  `Text` for words, and `label_constructor: Text` for axis numbers (`AXIS_NUMS` in the template). Do not pass
  `mob_class` in `decimal_number_config`.
- Vietnamese decimals inside MathTypst: `num("5,9")` (quoted), or the comma splits the number.
- `next_to(axes.x_axis, DOWN)` measures from the tick numbers: a big buff pushes labels off-screen. Keep
  y_length ≤ 4.5 with a title or a caption line at the bottom.
- Plot only where the curve stays inside `y_range` (it is not clipped).
- Gradient along a curve: `set_stroke(color=[...])` + `set_sheen_direction(RIGHT)`; `set_color_by_gradient`
  colours whole submobjects only.
- Never morph one sentence into another with `ReplacementTransform`: the glyphs scramble mid-way. Cross-fade with
  `Succession(FadeOut(a), FadeIn(b))`.
- To highlight part of a MathTypst formula, pick glyphs by position
  (`sorted(f.family_members_with_points(), key=lambda m: m.get_center()[0])[-3:]`); submobject indices do not follow
  reading order.
- Long films: one scene per 30–90 s part, render parts in parallel processes (each ~0.7 GB RAM), join with
  `ffmpeg -f concat -c copy`, mux the narration once.

## Licence
Manim Community: MIT. Typst (typst-py): Apache-2.0. Inter font: OFL. Output videos are yours to monetize.
