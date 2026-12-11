# acestep-music benchmark

Machine: cloud container, 4 vCPU (AVX-512 VNNI, one thread per core), 16 GB RAM, no GPU. acestep.cpp 973517b built
natively, ACE-Step 1.5 turbo DiT Q8_0, 0.6B LM Q8_0, Qwen3-Embedding 0.6B Q8_0, VAE BF16, 8 steps. Wall clock,
CPU % (400 % = all four cores) and peak RAM of the process tree, 2026-12-11.

| Run | Threads | Music generated | Wall | CPU | Peak RAM | Seconds per second of music |
|---|---|---|---|---|---|---|
| Build ace-lm + ace-synth (first time) | 4 | - | 50.7 s | 238 % | 1.1 GB | - |
| Rebuild after the thread patch | 4 | - | 17.7 s | 194 % | 1.1 GB | - |
| 0.6B LM planner (`--lm`), lo-fi caption | 2 | plan for 47 s | 34.5 s | 166 % | 2.6 GB | - |
| DiT + VAE after the LM | 2 (upstream) | 44.6 s | 491.5 s | 189 % | 3.4 GB | 11.0 |
| DiT alone, same caption | 2 (upstream) | 47 s | 449.3 s | 194 % | 3.4 GB | 9.6 |
| Pilot folk bed, first try | 4 (patched) | 59 s | 279.6 s | 377 % | 3.4 GB | 4.7 |
| Pilot folk bed, with the 15 % margin | 4 (patched) | 66 s | 305.7 s | 376 % | 3.4 GB | 4.6 |
| Lo-fi bed for a 31 s Shorts | 4 (patched) | 36 s | 174.9 s | 373 % | 3.2 GB | 4.9 |

Breakdown of the two-thread DiT-alone run: DiT 268.8 s, VAE decode 171.9 s, model loading about 20 s.

What it means:

- Upstream acestep.cpp uses half the logical cores (it assumes hyper-threading). On this CPU that is 2 of 4
  cores. The one-line build patch (`ACESTEP_THREADS`, set by `music.py`) makes it **about 2× faster**: 4.6–4.9 s
  per second of music instead of 9.6.
- Plan about 5 minutes of machine time per minute of music. A 10-minute episode with three new 3–4 minute beds is
  close to an hour; one 2-minute bed looped under the whole episode (`mix.sh` loops it) is about 11 minutes.
- About 3.4 GB of RAM: music can run next to voice work, but not next to an image (5 GB, all cores).
- Music quality: the outputs have real harmony, plucked or keyed melodies and a steady pulse (checked on
  spectrograms). ACE-Step writes its own ending: the first 57 s pilot bed went silent at 50 s, which is why
  `music.py` now generates 15 % more, cuts at the asked length and checks the last seconds still carry music.
