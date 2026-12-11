#!/bin/bash
# vendor.sh <project dir>: make a HyperFrames project render offline and deterministically:
# GSAP 3.15.0 from a local file (sha256-checked) instead of the CDN, Inter (OFL, full Vietnamese) as local fonts.
set -euo pipefail
P=$1; A="$P/assets"; mkdir -p "$A"
GSAP_SHA=92bb9a96476f983d212a2bc4f54c889039c1696dd4461d40a736860938570fbb
CACHE="$HOME/.cache/hyperframes-kinetic"; mkdir -p "$CACHE"
if ! echo "$GSAP_SHA  $CACHE/gsap.min.js" | sha256sum --check --status 2>/dev/null; then
  curl -fsSL -o "$CACHE/gsap.min.js" https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js
  echo "$GSAP_SHA  $CACHE/gsap.min.js" | sha256sum --check --status || { echo "gsap.min.js sha256 mismatch"; exit 2; }
fi
cp "$CACHE/gsap.min.js" "$A/gsap.min.js"
for f in Inter-Regular.otf Inter-SemiBold.otf Inter-ExtraBold.otf Inter-Black.otf; do
  src=/usr/share/fonts/opentype/inter/$f
  [ -f "$src" ] || { echo "Inter not found: apt-get install -y fonts-inter"; exit 4; }
  cp "$src" "$A/$f"
done
sed -i 's#https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js#assets/gsap.min.js#' "$P"/*.html 2>/dev/null || true
echo "✓ $A: gsap.min.js + Inter"
