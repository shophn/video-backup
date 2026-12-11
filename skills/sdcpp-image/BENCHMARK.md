# sdcpp-image benchmark

Machine: cloud container, 4 vCPU (AVX-512 VNNI), 16 GB RAM, no GPU. stable-diffusion.cpp master-1221-9e2415c built
natively (no BLAS). FLUX.2 [klein] 4B Q8_0 + Qwen3-4B Q8_0 + FLUX.2 VAE, Euler, 4 steps, cfg 1.0, 4 threads.
Measured with `/usr/bin/time`-style wrapper (wall clock, CPU %, peak RSS of the process tree) on 2026-12-11.

| Image | Size | Reference | Wall | CPU | Peak RAM | Other load on the machine |
|---|---|---|---|---|---|---|
| Character sheet "Tí" (3 views), seed 1001 | 1024×576 | none | 740.3 s (12.3 min) | 370 % | 4 870 MB | none |
| sc01 night reading (sd_image.py) | 768×432 | char sheet, downscaled to 512 | 916.1 s (15.3 min) | 304 % | 5 111 MB | HyperFrames checks and snapshots |
| sc02 temple gate (sd_image.py) | 768×432 | char sheet, 512 | 843.2 s (14.1 min) | 349 % | 5 112 MB | two VieNeu narrations |
| sc03 calligraphy (sd_image.py) | 768×432 | char sheet, 512 | 851.3 s (14.2 min) | 321 % | 5 117 MB | light (camera-move renders at nice 19) |
| sc01 again with `--attn-type flash` (sd-cli directly) | 768×432 | char sheet, 512 | 816.2 s (13.6 min) | 351 % | 5 102 MB | light |

Breakdown of the character sheet (sd-cli log): tensors loaded in about 23 s, sampling 639.6 s (171 / 150 / 147 s per
step after the first), VAE decode 75.7 s.

Flash attention: the image came out **pixel-identical** to sc01 (mean absolute difference 0.0) and the time is within
the run-to-run spread (816 s against 843–851 s for the other scenes). The default `--attn-type auto` already takes the
same path on this CPU, so there is nothing to gain from the flag. Breakdown of that run: prompt encoding 40.7 s,
sampling 712.9 s (about 170 s per step), VAE decode 41.9 s.

What it means for planning:

- One picture costs 12–15 minutes of the whole machine. A 10-minute film with 20 different pictures is about
  5 hours of image time: run it as an overnight queue, one image at a time, and reuse pictures with camera moves
  (`film-studio/scripts/kenburns.sh`) and crops.
- A reference image adds tokens: a 768×432 scene with a 512-px reference costs about as much as a 1024×576 image
  without one. `--ref-max` defaults to 512: a bigger reference is slower and not needed for identity.
- Peak RAM stays near 5 GB, so other light work (voice, Manim, HyperFrames checks) can run alongside, but every
  other CPU job slows the image down by about the share of CPU it takes.

Quality, consistency (checked by eye on the outputs): the character kept face, hair tuft, indigo shirt with three
wooden buttons, red scarf, khaki shorts and sandals in all scenes with the sheet as `--ref` and the same feature
sentence in the prompt.
