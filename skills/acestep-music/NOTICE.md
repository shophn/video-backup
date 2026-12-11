# Third-party notices: acestep-music

| Component | Version | Licence | Commercial / YouTube | Source |
|---|---|---|---|---|
| acestep.cpp | commit 973517b | MIT | Yes | https://github.com/ServeurpersoCom/acestep.cpp |
| ACE-Step 1.5 (model and reference code) | 1.5 | MIT, Copyright (c) 2026 ACEStep | Yes | https://github.com/ace-step/ACE-Step-1.5 |
| GGUF weights | Serveurperso/ACE-Step-1.5-GGUF | MIT | Yes | https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF |
| ggml | bundled with acestep.cpp | MIT | Yes | https://github.com/ggml-org/ggml |

Model files (SHA-256, as published on Hugging Face and verified locally):

| File | Bytes | SHA-256 |
|---|---|---|
| acestep-v15-turbo-Q8_0.gguf | 2549528000 | 288f708a61cfc241013a98a62f98ba331f83fe34d0d3559acdd9b0f6a2f7cd6b |
| acestep-5Hz-lm-0.6B-Q8_0.gguf | 709846656 | bdaf9e292d4470f31c19cafeaca1b74936a114667e3a85e5d33b65247e9908ec |
| Qwen3-Embedding-0.6B-Q8_0.gguf | 784144960 | 972f23255e46adfe744a0eb9a0039f3c63988f65753b0968d776e8b27168c321 |
| vae-BF16.gguf | 337420928 | 0599862ac5d15cd308e1d2e368373aea6c02e25ebd1737ad4a4562a0901b0ef8 |

MIT needs no credit in the video. Optional line for the description: "Nhạc nền tạo bằng ACE-Step 1.5 (MIT)."

Caution: generated music can by chance resemble an existing work. Don't prompt for named songs or artists, and
if YouTube shows a Content ID claim, replace the bed (new seed) rather than dispute it.

`scripts/music.py` and `scripts/install.sh` were written for this project and may be used and changed freely.
