#!/bin/bash
# Blender path for the 3D Shorts, CPU only: bpy 5.3.1 (Python 3.13, GPL), MPFB2 at a pinned commit (GPLv3 code,
# output unrestricted), MakeHuman CC0 asset packs. Everything is cached in $BL_CACHE; a second run only checks.
#   setup_blender.sh            → prints the python to run bl_shorts.py with
set -euo pipefail
C=${BL_CACHE:-$HOME/.cache/shorts-blender}; mkdir -p "$C"
PY=${PY313:-$(command -v python3.13 || true)}
MPFB_SHA=3dd4b202ab5c2f1ac47e391d89302e0258ca3803
V=$C/bvenv
if ! "$V/bin/python" -c "import bpy" 2>/dev/null; then
  [ -n "$PY" ] || { echo "Python 3.13 is needed for bpy 5.3.1" >&2; exit 1; }
  "$PY" -m venv "$V"; "$V/bin/pip" install -q bpy==5.3.1 >&2
fi
Z=$C/mpfb-$MPFB_SHA.zip
if [ ! -f "$Z" ]; then
  rm -rf "$C/mpfb2"; git clone -q --filter=blob:none https://github.com/makehumancommunity/mpfb2 "$C/mpfb2"
  git -C "$C/mpfb2" checkout -q "$MPFB_SHA"; (cd "$C/mpfb2/src" && zip -qr "$Z.part" mpfb) && mv "$Z.part" "$Z"; rm -rf "$C/mpfb2"
fi
EXT=$HOME/.config/blender/5.3/extensions/user_default/mpfb
if [ ! -f "$EXT/blender_manifest.toml" ]; then
  "$V/bin/python" -c "import bpy; print(bpy.ops.extensions.package_install_files(filepath='$Z', repo='user_default', enable_on_install=True))" >&2
fi
D=$HOME/.config/blender/5.3/extensions/.user/user_default/mpfb/data; mkdir -p "$D"
B=https://files.makehumancommunity.org
for u in asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip functional/visemes01.zip functional/faceunits01.zip \
         asset_packs/hair01/hair01_cc0.zip asset_packs/system_hair_materials01/system_hair_materials01_cc0.zip; do
  m=$D/.$(basename "$u").done; [ -f "$m" ] && continue
  f=$C/$(basename "$u"); curl -fsSL --retry 3 -o "$f" "$B/$u"
  unzip -qo "$f" -d "$D" && touch "$m" && rm -f "$f"
done
echo "$V/bin/python"
