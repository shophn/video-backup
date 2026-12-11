#!/bin/bash
# Install acestep-music: build acestep.cpp (MIT) at a pinned commit for CPU (native, no BLAS, no server) and fetch
# the ACE-Step 1.5 GGUF models (MIT) checked against SHA-256. Idempotent. About 4.4 GB of models.
set -euo pipefail
ROOT="${ACESTEP_ROOT:-$HOME/.local/share/acestep}"; SRC="$ROOT/src"; MODELS="$SRC/models"
COMMIT=973517b
HF=https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/main
declare -A SHA=(
  [Qwen3-Embedding-0.6B-Q8_0.gguf]=972f23255e46adfe744a0eb9a0039f3c63988f65753b0968d776e8b27168c321
  [acestep-5Hz-lm-0.6B-Q8_0.gguf]=bdaf9e292d4470f31c19cafeaca1b74936a114667e3a85e5d33b65247e9908ec
  [acestep-v15-turbo-Q8_0.gguf]=288f708a61cfc241013a98a62f98ba331f83fe34d0d3559acdd9b0f6a2f7cd6b
  [vae-BF16.gguf]=0599862ac5d15cd308e1d2e368373aea6c02e25ebd1737ad4a4562a0901b0ef8
)
for c in git cmake curl sha256sum ffmpeg; do command -v $c >/dev/null || { echo "missing: $c"; exit 4; }; done

# 1. build ace-lm and ace-synth only (ace-server is never built: its script listens on 0.0.0.0)
# One-line local patch (the only change to upstream): upstream runs on logical cores / 2, which assumes
# hyper-threading; on a cloud CPU with one thread per core that leaves half the cores idle. With the patch,
# ACESTEP_THREADS sets the count (music.py sets it to the number of physical cores); unset = upstream behaviour.
H="$SRC/src/backend.h"
patched() { grep -q ACESTEP_THREADS "$H" 2>/dev/null; }
if [ -x "$SRC/build/ace-synth" ] && [ -x "$SRC/build/ace-lm" ] && patched && git -C "$SRC" rev-parse HEAD 2>/dev/null | grep -q "^$COMMIT"; then
  echo "✓ acestep.cpp $COMMIT already built (thread patch in)"
else
  mkdir -p "$ROOT"
  [ -d "$SRC/.git" ] || git clone https://github.com/ServeurpersoCom/acestep.cpp.git "$SRC"
  git -C "$SRC" checkout -q -- src/backend.h 2>/dev/null || true
  git -C "$SRC" fetch -q origin && git -C "$SRC" checkout -q "$COMMIT" && git -C "$SRC" submodule update -q --init --recursive
  L='    int n = (int) std::thread::hardware_concurrency() / 2;'
  grep -qF "$L" "$H" || { echo "✗ thread patch: upstream line not found in $H"; exit 4; }
  sed -i "s|^$L\$|    if (const char * e = getenv(\"ACESTEP_THREADS\")) { int t = atoi(e); if (t > 0) return t; }  // acestep-music\n$L|" "$H"
  patched || { echo "✗ thread patch did not apply"; exit 4; }
  cmake -S "$SRC" -B "$SRC/build" -DCMAKE_BUILD_TYPE=Release
  cmake --build "$SRC/build" --config Release -j "$(nproc)" --target ace-lm ace-synth
  echo "✓ built $SRC/build/ace-lm and ace-synth"
fi

# 2. models
mkdir -p "$MODELS"
for f in "${!SHA[@]}"; do
  if [ -f "$MODELS/.ok-$f" ] && [ -f "$MODELS/$f" ]; then echo "✓ $f"; continue; fi
  if [ ! -f "$MODELS/$f" ]; then
    curl -fL --retry 3 -C - -o "$MODELS/$f.part" "$HF/$f" || { echo "✗ download failed: $f (rerun to resume)"; exit 3; }
    mv "$MODELS/$f.part" "$MODELS/$f"
  fi
  got=$(sha256sum "$MODELS/$f" | cut -d' ' -f1)
  [ "$got" = "${SHA[$f]}" ] || { echo "✗ $f: sha256 $got, expected ${SHA[$f]}"; exit 2; }
  touch "$MODELS/.ok-$f"; echo "✓ $f (sha256 ok)"
done
python3 "$(dirname "$0")/music.py" --check
