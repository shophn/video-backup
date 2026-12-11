#!/bin/sh
# install.sh: set up the vieneu-tts skill (idempotent). Torch-free, CPU only, no paid API.
#   sh install.sh            venv + pinned packages
#   sh install.sh models     also prefetch the VieNeu v3 Turbo model (~0.9 GB) and faster-whisper small + medium (~2 GB)
#   sh install.sh --piper    also the draft voice "VAIS-1000": sherpa-onnx 2.0.4 + Piper vi_VN-vais1000-medium (~82 MB),
#                            downloaded from k2-fsa/sherpa-onnx GitHub releases (no Hugging Face), sha256-checked
set -eu
VENV="${VNTTS_VENV:-$HOME/.local/share/vieneu-tts/venv}"
PY="$VENV/bin/python"
command -v ffmpeg >/dev/null || { echo "missing: ffmpeg (brew install ffmpeg / apt-get install ffmpeg)"; exit 1; }
if [ ! -x "$PY" ]; then
  if command -v uv >/dev/null; then uv venv -q --python 3.12 "$VENV"; else python3 -m venv "$VENV"; fi
fi
if command -v uv >/dev/null; then PIP="uv pip install -q --python $PY"; else PIP="$PY -m pip install -q"; fi
$PIP "vieneu==3.8.7" "faster-whisper==1.2.1" "av<19"
"$PY" -c "import vieneu, faster_whisper; print('vieneu-tts: packages ok')"
if [ "${1:-}" = "models" ]; then
  # the precision vntts picks with --precision auto: int8 on CPUs with VNNI, fp32 on the others (e.g. AMD EPYC 7763)
  P=fp32; grep -qE 'avx512_vnni|avx_vnni' /proc/cpuinfo 2>/dev/null && P=int8
  VNTTS_ONLINE=1 "$PY" -I -c "from vieneu import Vieneu; Vieneu(mode='v3turbo', precision='$P'); from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8'); WhisperModel('medium', device='cpu', compute_type='int8'); print('vieneu-tts: models cached ($P)')"
fi
if [ "${1:-}" = "--piper" ]; then
  $PIP "sherpa-onnx==2.0.4"
  D="${VNTTS_PIPER_DIR:-$HOME/.local/share/sherpa-tts/models}"; mkdir -p "$D"; T=$(mktemp -d)
  R=https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models
  get() { [ -f "$D/.ok-$1" ] && return 0; curl -fsSL --retry 3 -o "$T/$1" "$R/$1"
          echo "$2  $T/$1" | sha256sum -c - >/dev/null || { echo "sha256 mismatch: $1"; exit 1; }; }
  get vits-piper-vi_VN-vais1000-medium.tar.bz2 fa1367710767d36ed5cf13b4a449e20c35ffd12791c2e47c2e64142bfa55551a
  get lexicon-vi.txt c9ba2697952d3bc68d3edb4faa83e6ba93d1d7ec799ee18db1c7b89d4163cddb
  get vietnamese-tn.tar.bz2 64c95ca7fe1f1f2800bc0c03aac0c70e268f53f314ea00bc9bf6e74cf8361737
  for f in vits-piper-vi_VN-vais1000-medium.tar.bz2 vietnamese-tn.tar.bz2; do
    [ -f "$T/$f" ] && tar -C "$D" -xjf "$T/$f" --no-same-owner && touch "$D/.ok-$f"; done
  [ -f "$T/lexicon-vi.txt" ] && mv "$T/lexicon-vi.txt" "$D/" && touch "$D/.ok-lexicon-vi.txt"
  rm -rf "$T"
  VNTTS_PIPER_DIR="$D" "$PY" -I -c "import sys; sys.path.insert(0, '$(cd "$(dirname "$0")" && pwd)'); import vntts; vntts.piper_files(); print('vieneu-tts: Piper VAIS-1000 ready in $D')"
fi
echo "VNTTS=$PY $(cd "$(dirname "$0")" && pwd)/vntts.py"
