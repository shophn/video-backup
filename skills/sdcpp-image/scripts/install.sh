#!/bin/bash
# Install sdcpp-image: build stable-diffusion.cpp at a pinned commit (CPU, native) and fetch FLUX.2 [klein] 4B.
# Idempotent: a built binary at the pinned commit and verified model files are kept.
set -euo pipefail
ROOT="${SDCPP_ROOT:-$HOME/.local/share/sdcpp}"
SRC="$ROOT/src"; MODELS="${SDCPP_MODELS:-$ROOT/models}"
TAG="master-1221-9e2415c"; COMMIT="9e2415c1b05ae79ca0edea86c9c443e50426aaa8"
HF="https://huggingface.co"
declare -A URL=(
  [flux-2-klein-4b-Q8_0.gguf]="$HF/leejet/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q8_0.gguf"
  [Qwen3-4B-Q8_0.gguf]="$HF/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q8_0.gguf"
  [flux2-klein-4b-vae.safetensors]="$HF/black-forest-labs/FLUX.2-klein-4B/resolve/main/vae/diffusion_pytorch_model.safetensors"
)
declare -A SHA=(
  [flux-2-klein-4b-Q8_0.gguf]="0bba6951258ec8f92d51114a8fa13e66828297bfff58a738f52729b3ef66fa28"
  [Qwen3-4B-Q8_0.gguf]="eed555233267a33c7e8ee31682762cc7751b3f6d224039086e0e846f05fffa5d"
  [flux2-klein-4b-vae.safetensors]="ca70d2202afe6415bdbcb8793ba8cd99fd159cfe6192381504d6c4d3036e0f04"
)
need() { command -v "$1" >/dev/null || { echo "missing: $1 (install it first)"; exit 4; }; }
need git; need cmake; need curl; need sha256sum; need ffmpeg

# 1. build sd-cli (CPU, -march=native through GGML_NATIVE; no BLAS)
if [ -x "$SRC/build/bin/sd-cli" ] && [ "$(git -C "$SRC" rev-parse HEAD 2>/dev/null)" = "$COMMIT" ]; then
  echo "✓ sd-cli $TAG already built"
else
  mkdir -p "$ROOT"
  [ -d "$SRC/.git" ] || git clone --recurse-submodules https://github.com/leejet/stable-diffusion.cpp "$SRC"
  git -C "$SRC" fetch --tags origin
  git -C "$SRC" checkout -q "$COMMIT"
  git -C "$SRC" submodule update --init --recursive
  cmake -S "$SRC" -B "$SRC/build" -DCMAKE_BUILD_TYPE=Release
  cmake --build "$SRC/build" --config Release -j "$(nproc)"
  echo "✓ built $SRC/build/bin/sd-cli"
fi

# 2. models (8.7 GB), checked against SHA-256
mkdir -p "$MODELS"
for f in "${!URL[@]}"; do
  if [ -f "$MODELS/.ok-$f" ] && [ -f "$MODELS/$f" ]; then echo "✓ $f"; continue; fi
  if [ ! -f "$MODELS/$f" ]; then
    curl -fL --retry 3 -C - -o "$MODELS/$f.part" "${URL[$f]}" || { echo "✗ download failed: $f (rerun to resume)"; exit 3; }
    mv "$MODELS/$f.part" "$MODELS/$f"
  fi
  got=$(sha256sum "$MODELS/$f" | cut -d' ' -f1)
  if [ "$got" != "${SHA[$f]}" ]; then echo "✗ $f: sha256 $got, expected ${SHA[$f]}"; exit 2; fi
  touch "$MODELS/.ok-$f"; echo "✓ $f (sha256 ok)"
done
python3 "$(dirname "$0")/sd_image.py" --check
