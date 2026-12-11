#!/bin/bash
# Render some shots of the 3D film with Lemo-Opuscar's renderer (one mp4 per shot, exact frame count).
#   render3d.sh FILM_DIR OUT_DIR "S1a S3b" [1920x1080] [workers]   (ids from segments.json, else timeline shots)
# Needs LIB (Lemo-Opuscar with node_modules), FILM_DIR/_kit -> cine3d/opus3d, LEMO_ANGLE=swiftshader on CPU-only machines.
set -euo pipefail
FILM=$(cd "$1" && pwd); OUT=$(mkdir -p "$2" && cd "$2" && pwd); IDS=$3; FPS=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['fps'])" "$1/timeline.json"); SIZE=${4:-1920x1080}; WK=${5:-3}
LIB=${LIB:-$HOME/lemo-opuscar}
command -v ffmpeg >/dev/null || { echo "ffmpeg is not installed"; exit 1; }
for id in $IDS; do
  read -r T0 T1 N < <(python3 - "$FILM" "$id" <<'PY'
import json, os, sys
f, i = sys.argv[1:]; t = json.load(open(os.path.join(f, "timeline.json")))
seg = json.load(open(os.path.join(f, "segments.json"))) if os.path.exists(os.path.join(f, "segments.json")) else t["shots"]
s = [x for x in seg if x["id"] == i][0]; print(s["t0"], s["t1"], round((s["t1"] - s["t0"]) * t["fps"]))
PY
)
  S=$(date +%s)
  ( cd "$LIB" && node core/render/video.mjs "$FILM" --fps "$FPS" --workers "$WK" --size "$SIZE" --q "style=${STYLE:-stylized}&from=$T0&to=$T1" --out "$OUT/$id.mp4" ) 2>&1 | grep -v "GL Driver Message" || true
  [ -f "$OUT/$id.mp4" ] || { echo "render failed: $id"; exit 1; }
  got=$(ffprobe -v error -count_packets -select_streams v:0 -show_entries stream=nb_read_packets -of csv=p=0 "$OUT/$id.mp4")
  E=$(( $(date +%s) - S ))
  echo "$id: $got/$N khung, ${E} s ($(python3 -c "print(round($E/max(1,$N),2))") s/khung)"
  [ "$got" = "$N" ] || { echo "frame count mismatch in $id"; exit 1; }
done
