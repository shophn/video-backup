# hyperframes-kinetic benchmark

Machine: cloud container, 4 vCPU (AVX-512 VNNI), 16 GB RAM, no GPU. HyperFrames CLI 0.10.33, Chrome headless shell
(software GPU), `--workers 2 --quality delivery`. Wall clock, CPU % (400 % = all four cores) and peak RAM of the
process tree, 2026-12-11. Video: "Ba thói quen đọc sách", 5 scenes, 31.2 s, 30 fps.

| Run | Size | Wall | CPU | Peak RAM | File |
|---|---|---|---|---|---|
| Example project (`examples/build_doc_sach.py`) | 1920×1080 | 25.6 s | 250 % | 1.8 GB | 1.8 MB |
| `kinetic.py`, auto text, theme paper | 1920×1080 | 40.8 s | 229 % | 1.8 GB | |
| `kinetic.py`, scenes.json, theme night | 1080×1920 | 31.9 s | 245 % | 1.8 GB | 1.6 MB |
| `kinetic.py` with the slow push, theme paper | 1920×1080 | 40.2 s | 269 % | 1.8 GB | |
| `kinetic.py` with the slow push, theme night | 1080×1920 | 37.1 s | 288 % | 1.8 GB | |
| `finish.sh` with a music bed (two-pass loudnorm, subtitles) | either | a few seconds | | | 3.9–5.7 MB |

Rendering runs at about 1–1.3× real time, so a 60 s Shorts takes about a minute and a 10-minute kinetic episode
about 12 minutes. `hf.sh check` adds about a minute (it renders sample frames).

QA (`film-studio/scripts/qa_film.py`) on the finished files: 31.2 s, −13.9 LUFS, true peak −2.8 dBTP, soft
Vietnamese subtitles. The first build failed the held-still check (a headline stood still from 7.3 to 11.7 s while
the voice went on; only the thin progress bar moved). `kinetic.py` now gives every scene a slow 4 % push, and both
aspect ratios pass every check, with 0 safe-area warnings on 9:16.
