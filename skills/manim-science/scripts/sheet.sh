#!/bin/bash
# sheet.sh <video.mp4> <out.png> t1 t2 ... (8 times) : a 4x2 contact sheet at 640 px wide per frame, to look at
# the layout (overlaps, text off-screen, glyphs) before calling a render done.
set -euo pipefail
V=$1; OUT=$2; shift 2
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
i=0; for t in "$@"; do ffmpeg -v error -y -ss "$t" -i "$V" -frames:v 1 -vf scale=640:-2 "$tmp/$i.png"; i=$((i+1)); done
while [ $i -lt 8 ]; do cp "$tmp/$((i-1)).png" "$tmp/$i.png"; i=$((i+1)); done
ffmpeg -v error -y -i $tmp/0.png -i $tmp/1.png -i $tmp/2.png -i $tmp/3.png -i $tmp/4.png -i $tmp/5.png -i $tmp/6.png -i $tmp/7.png \
  -filter_complex "[0][1][2][3]hstack=4[a];[4][5][6][7]hstack=4[b];[a][b]vstack" "$OUT"
echo "$OUT"
