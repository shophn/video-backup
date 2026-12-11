---
name: sdcpp-image
description: Offline image generation on CPU for film and video projects with stable-diffusion.cpp and FLUX.2 [klein] 4B (Apache-2.0, commercial use and YouTube allowed), no API and no account. Draws character sheets, consistent characters across scenes with reference images, comic and manga panels, backgrounds and props, and edits an existing image. A drop-in for Lemo-Opuscar's core/image/gen_image.py (same arguments, output and exit codes), so the styles that need an image generator (Manga Panels, Comic History Cartoon, Text Flash Cuts, news plates) can start without the Codex CLI. Use whenever a video needs generated pictures, a character reference sheet, "tạo ảnh", "vẽ nhân vật", "ảnh minh hoạ", or gen_image.py --check fails because Codex is missing.
---

# sdcpp-image: offline images on CPU

One image per call, on this machine, with no network: `sd-cli` (stable-diffusion.cpp, pinned `master-1221-9e2415c`)
runs FLUX.2 [klein] 4B Q8_0 with its Qwen3-4B Q8_0 text encoder and the FLUX.2 VAE.

```bash
SDI="python3 $HOME/.claude/skills/sdcpp-image/scripts/sd_image.py"
$SDI --check                                    # exit 0 ready, 4 not installed
$SDI "<prompt>" --aspect 16:9 --out gen --name char_ref --seed 1001
$SDI "<prompt> the same boy as the reference" --aspect 16:9 --ref gen/char_ref_*.png --out gen --name sc01
$SDI "<what to change>" --edit --ref gen/sc01_*.png --ref gen/prop_ref_*.png --out gen --name sc01b
```

It prints the PNG path and writes a `.json` next to it (prompt, seed, size, references with md5, engine, models,
wall time) for the film's credits and to redo a picture exactly.

## Install

`bash ~/.claude/skills/sdcpp-image/scripts/install.sh` builds sd-cli at the pinned commit (about 20 min on 4 cores,
peak 7 GB RAM) into `~/.local/share/sdcpp/src/build/bin/` and downloads the three model files (8.7 GB) into
`~/.local/share/sdcpp/models/`, checking their SHA-256. Re-running it skips what is already there.

## Speed and memory (measured, 4-core CPU with AVX-512 VNNI, no GPU)

See `BENCHMARK.md`. Plan a film's pictures around these numbers: a 1024x576 image takes minutes, not seconds, so
generate the character sheet first, check it, then queue the scenes and render other parts of the film meanwhile.
Never run two generations at once on one machine: each one already uses every core and about 5–5.5 GB RAM, so two at once are slower than one after the other.

## Consistent characters across scenes

1. Draw the character sheet first, alone, with a fixed seed: one character, front / three-quarter / back, plain
   background (chroma green `#00FF00` when the style cuts parts out), no text. Describe the features exactly
   (face, hair, clothes and their colours, one signature item) and keep that sentence.
2. Every scene: `--ref` the sheet (and the other character's sheet when both appear), repeat the same feature
   sentence, and say "the same boy as in the reference image"; describe the new pose, place and camera in the prompt.
   The composition comes from the prompt, never from the reference.
3. A second character uses the first sheet only as a style reference ("a different person; the reference image is
   for drawing style only").
4. Text in pictures: none. Add Vietnamese titles, captions and speech balloons in the editor (Lemo, Remotion,
   HyperFrames, ffmpeg): the model cannot spell Vietnamese reliably.
5. References are downscaled to 512 px (`--ref-max`, measured enough to keep the character) before use: each
   reference adds its pixels to the work.

## With Lemo-Opuscar (styles marked ✦)

Lemo's `core/image/gen_image.py` drives the Codex CLI; this script takes the same arguments and gives the same
results and exit codes (0 ok, 2 no image, 3 wrong aspect, 4 setup). Where a style's STYLE.md or its
`demo/tools/gen_*.sh` calls `core/image/gen_image.py`, call `sd_image.py` instead (Lemo's own rule for "another image
tool": same prompts, same file names). Lemo's files are not changed. Tell the user, as Lemo asks, how many images and
of what before generating, and name "FLUX.2 [klein] 4B via stable-diffusion.cpp" in the film's credits.

## Licences

- FLUX.2 [klein] 4B: Apache-2.0 (Black Forest Labs), outputs usable commercially. Do not swap in FLUX.2 [dev] or
  [klein] 9B: their licence is non-commercial.
- Qwen3-4B: Apache-2.0. stable-diffusion.cpp and ggml: MIT.
- The model can reproduce likenesses and styles it has seen: never prompt for a real person, a brand's logo or a
  copyrighted character; keep characters original. YouTube: label realistic synthetic scenes as altered content.
- Credits and hashes: `NOTICE.md`.
