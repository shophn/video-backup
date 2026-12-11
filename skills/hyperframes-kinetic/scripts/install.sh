#!/bin/bash
# Install the HyperFrames CLI 0.10.33 (Apache-2.0) locally, telemetry off, without its agent skills. Idempotent.
set -euo pipefail
P="${HYPERFRAMES_HOME:-$HOME/.local/share/hyperframes}"
VER=0.10.33
if [ -x "$P/node_modules/.bin/hyperframes" ] && [ "$(HYPERFRAMES_NO_TELEMETRY=1 "$P/node_modules/.bin/hyperframes" --version 2>/dev/null)" = "$VER" ]; then
  echo "✓ hyperframes $VER"; exit 0; fi
node -e 'const [a,b]=process.versions.node.split(".").map(Number); process.exit(a>22||(a==22&&b>=19)?0:1)' \
  || { echo "✗ Node >= 22.19 needed (have $(node --version))"; exit 4; }
mkdir -p "$P"
HYPERFRAMES_NO_TELEMETRY=1 npm install --prefix "$P" --ignore-scripts --no-fund --no-audit "hyperframes@$VER"
echo "✓ hyperframes $("$P/node_modules/.bin/hyperframes" --version)"
