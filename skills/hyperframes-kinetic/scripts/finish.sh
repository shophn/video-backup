#!/bin/bash
# finish.sh <render.mp4> <narration.srt> <out.mp4> [music.wav] [music_db=-12]
# music_db -12 suits acestep-music beds (-18 LUFS, about 14 dB under the voice in pauses); about -20 for a loud bed.
# Masters the render's audio (the narration) to -14 LUFS / -1.5 dBTP, or with a music bed ducked under the voice
# (vieneu-tts mix.sh), adds soft Vietnamese subtitles, keeps the video stream untouched and its full length.
set -euo pipefail
V=$1; SRT=$2; OUT=$3; MUSIC=${4:-}; MDB=${5:--12}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
if [ -n "$MUSIC" ]; then
  ffmpeg -v error -y -i "$V" -map 0:a:0 -ar 48000 "$tmp/vo.wav"
  sh "$HOME/.claude/skills/vieneu-tts/scripts/mix.sh" "$tmp/vo.wav" "$MUSIC" "$tmp/audio.wav" "$MDB" -14 >/dev/null
else
  ffmpeg -v error -y -i "$V" -map 0:a:0 -af "loudnorm=I=-14:TP=-1.5:LRA=11" -ar 48000 "$tmp/audio.wav"
fi
VD=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
ffmpeg -v error -y -i "$V" -i "$tmp/audio.wav" -i "$SRT" -map 0:v:0 -map 1:a -map 2:s -c:v copy -af apad -t "$VD" \
  -c:a aac -b:a 192k -c:s mov_text -metadata:s:s:0 language=vie -movflags +faststart "$OUT"
echo "$OUT  duration $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") s"
ffmpeg -nostats -i "$OUT" -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):"
