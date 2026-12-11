#!/bin/bash
# Install Manim Community 0.22.1 (MIT) with Typst math (no LaTeX needed) as an isolated uv tool. Idempotent.
set -euo pipefail
if command -v manim >/dev/null && manim --version 2>/dev/null | grep -q "v0.22.1"; then echo "✓ manim 0.22.1"; exit 0; fi
# pycairo and manimpango build from source: they need the cairo/pango headers and pkg-config.
missing=""
for p in libcairo2-dev libpango1.0-dev pkg-config; do dpkg -s $p >/dev/null 2>&1 || missing="$missing $p"; done
if [ -n "$missing" ]; then
  if [ "$(id -u)" = 0 ]; then apt-get update -q && apt-get install -y -q $missing; else sudo apt-get install -y -q $missing; fi
fi
command -v uv >/dev/null || { python3 -m pip install --user -q uv; export PATH="$HOME/.local/bin:$PATH"; }
uv tool install --python 3.13 "manim[typst]==0.22.1"
manim --version
