#!/bin/bash
# Python tools for the shelf skills, each in its own venv under ~/.local/share/film-extras, pinned to the audited commit.
#   install_extras.sh earshot     → earshot (MIT) base install: make sounds on CPU, no model download, no network at run time
#   install_extras.sh retention   → numpy, Pillow, opencv-python-headless for retention-oracle's retention.py
# Prints the venv's bin folder.
set -euo pipefail
R=$HOME/.local/share/film-extras; mkdir -p "$R"
case "${1:-}" in
  earshot)
    V=$R/earshot; SHA=7a7f7c5c70d4a763a1eca4b3666af7c77e313f97
    [ "$(cat "$V/.sha" 2>/dev/null)" = "$SHA" ] || { rm -rf "$V"; python3 -m venv "$V"
      "$V/bin/pip" install -q "earshot @ git+https://github.com/Leonxlnx/earshot@$SHA" >&2; echo "$SHA" > "$V/.sha"; } ;;
  retention)
    V=$R/retention
    "$V/bin/python" -c "import cv2, numpy, PIL" 2>/dev/null || { python3 -m venv "$V"; "$V/bin/pip" install -q numpy pillow opencv-python-headless >&2; } ;;
  *) echo "usage: install_extras.sh earshot|retention" >&2; exit 2 ;;
esac
echo "$V/bin"
