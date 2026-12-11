#!/bin/bash
# draw_shot.sh <images.json> <id> <img_dir>: draw one picture of a director's plan (api_director.py) with sdcpp-image.
# "char" is the character sheet; every other id is a scene, drawn with <img_dir>/char.png as the reference when the
# main character is in the shot. Writes <img_dir>/<id>.png. Needs sdcpp-image installed.
set -euo pipefail
PLAN=$1; ID=$2; IMG=$3
mkdir -p "$IMG"; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
python3 -I - "$PLAN" "$ID" "$T" <<'PY'
import json, sys
plan, sid, t = sys.argv[1:]
i = next(x for x in json.load(open(plan)) if x["id"] == sid)
open(f"{t}/prompt.txt", "w").write(i["prompt"])
open(f"{t}/meta.txt", "w").write(f"{i['size']} {i['seed']} {int(i['ref'])}\n")
PY
read -r SIZE SEED REF < "$T/meta.txt"
ARGS=(); [ "$REF" = 1 ] && ARGS=(--ref "$IMG/char.png" --ref-max 512)
P=$(python3 -I "$HOME/.claude/skills/sdcpp-image/scripts/sd_image.py" "$(cat "$T/prompt.txt")" \
      --size "$SIZE" --seed "$SEED" --out "$T" --name "$ID" ${ARGS[@]+"${ARGS[@]}"} | tail -1)
cp "$P" "$IMG/$ID.png"
echo "$IMG/$ID.png"
