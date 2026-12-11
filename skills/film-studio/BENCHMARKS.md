# Production benchmarks (all tools of the film studio)

Measured on 2026-12-11 on a cloud container: 4 vCPU (AVX-512 VNNI), 16 GB RAM, no GPU. Wall clock, CPU % (400 % =
all four cores) and peak RAM of the whole process tree. Each skill's own `BENCHMARK.md` has the details.

| Step | Tool | Output | Wall time | CPU | Peak RAM |
|---|---|---|---|---|---|
| Voice, int8 | vieneu-tts | 62.7 s of speech, 3 voices, with ASR QA | 188 s | | 1.9 GB |
| Voice, 2 voices, 14 sentences (machine busy with an image) | vieneu-tts | 54.0 s | 345 s | | |
| Image 1024×576, no reference | sdcpp-image | 1 character sheet | 740 s | 370 % | 4.9 GB |
| Image 768×432 + 512-px reference | sdcpp-image | 1 scene | 843–916 s | 304–349 % | 5.1 GB |
| Same scene with `--attn-type flash` (identical image, no gain) | sdcpp-image | 1 scene | 816 s | 351 % | 5.1 GB |
@MUSIC_LINES@
| Camera moves (kenburns.sh, nice 19) | film-studio | 6 parts, 57.0 s, 1280×720 | 124 s | | |
| Kinetic text render | hyperframes-kinetic | @HF_LINE@ |
| Science animation 1080p30 | manim-science | 38.9 s | 27 s | 178 % | 0.7 GB |
| Whiteboard scene 16:9 | whiteboard-vi | 11.4 s | 76 s | 99 % | 0.8 GB |
| React render 960×540 | Remotion 4.0.549 | 62.7 s | 56 s | 113 % | 2.8 GB |

## Planning a 10-minute episode on this machine

| Step | Estimate |
|---|---|
| Voice (600 s, RTF ≈ 0.6, plus ASR QA) | 10–15 min |
| Pictures: 20 new images at 768×432 with the character reference | ≈ 5 h (overnight queue, one at a time) |
| Camera moves for 40 shots | ≈ 15 min |
| Music: 3 beds of 3–4 min | @MUSIC_10MIN@ |
| Whiteboard instead of pictures (if that style) | ≈ 50 min (3 scenes in parallel) |
| Manim instead of pictures (if that style) | ≈ 7 min |
| Assemble, master, subtitles, QA (`qa_film.py`) | a few minutes |

Only one heavy job at a time (image, music, render): each takes every core, and two at once are slower than one
after the other. Voice, checks and editing can run next to an image.
