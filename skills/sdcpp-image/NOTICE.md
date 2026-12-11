# Notices and credits: sdcpp-image

## Software
- stable-diffusion.cpp, MIT, © leejet and contributors. https://github.com/leejet/stable-diffusion.cpp
  Pinned: tag `master-1221-9e2415c`, commit `9e2415c1b05ae79ca0edea86c9c443e50426aaa8`; ggml submodule `5db9ef6`.
- ggml, MIT, © the ggml authors.

## Models (downloaded by install.sh, not bundled)
| File | Source | Licence |
|---|---|---|
| flux-2-klein-4b-Q8_0.gguf | huggingface.co/leejet/FLUX.2-klein-4B-GGUF (GGUF of black-forest-labs/FLUX.2-klein-4B) | Apache-2.0 |
| Qwen3-4B-Q8_0.gguf | huggingface.co/unsloth/Qwen3-4B-GGUF (GGUF of Qwen/Qwen3-4B) | Apache-2.0 |
| flux2-klein-4b-vae.safetensors | huggingface.co/black-forest-labs/FLUX.2-klein-4B, `vae/diffusion_pytorch_model.safetensors` | Apache-2.0 |

FLUX.2 [klein] 4B model card: "Open weights available for commercial use under the Apache 2.0 license". The 9B
[klein] model and FLUX.2 [dev] use the FLUX non-commercial licence: not for this skill.

Suggested credit line in a video description: "Hình minh hoạ tạo bằng FLUX.2 [klein] 4B (Black Forest Labs,
Apache-2.0) qua stable-diffusion.cpp."

SHA-256 of the files: `SHA256SUMS` in the model folder (written by install.sh) and in install.sh itself.
