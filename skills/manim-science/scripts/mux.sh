#!/bin/bash
# mux.sh <render.mp4> <narration.wav> <narration.srt> <out.mp4> [lufs=-14]
# Puts the narration (loudness-normalised) and soft Vietnamese subtitles on a silent Manim render, keeps the
# video stream as it is (-c:v copy) and the video's full length; prints loudness for QA.
set -euo pipefail
V=$1; A=$2; SRT=$3; OUT=$4; LUFS=${5:--14}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
ffmpeg -v error -y -i "$A" -af "loudnorm=I=$LUFS:TP=-1.5:LRA=11" -ar 48000 "$tmp/vo.wav"
VD=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
ffmpeg -v error -y -i "$V" -i "$tmp/vo.wav" -i "$SRT" -map 0:v:0 -map 1:a -map 2:s -c:v copy -af apad -c:a aac -b:a 192k \
  -c:s mov_text -metadata:s:s:0 language=vie -t "$VD" -movflags +faststart "$OUT"
echo "$OUT  duration $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") s"
ffmpeg -nostats -i "$OUT" -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):"
