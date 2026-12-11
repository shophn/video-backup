#!/bin/bash
# assemble.sh <parts.txt> <narration.wav> <narration.srt> <out.mp4> [music.wav|""] [music_db=-12] [sfx.wav]
# music_db -12 suits acestep-music beds (-18 LUFS): the music sits about 14 dB under the voice in pauses and
# dips another 8-10 dB while someone speaks. Use about -20 for a bed mastered loud (-14 LUFS or more).
# Joins scene parts listed in parts.txt (one path per line, in order; all the same size, fps and codec) without
# re-encoding, puts the narration (and a music bed ducked under it, via vieneu-tts mix.sh) mastered to -14 LUFS,
# and soft Vietnamese subtitles. The video keeps its full length. An sfx stem (sfx_track.py) is added after the
# ducking, so effects are never ducked, then a limiter keeps the true peak at -1.5 dBFS.
set -euo pipefail
LIST=$1; VO=$2; SRT=$3; OUT=$4; MUSIC=${5:-}; MDB=${6:--12}; SFX=${7:-}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
while IFS= read -r p; do [ -n "$p" ] && echo "file '$(realpath "$p")'"; done < "$LIST" > "$tmp/list.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$tmp/list.txt" -c copy "$tmp/video.mp4"
VD=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$tmp/video.mp4")
# the voice padded with silence to the picture's length, so music runs under an end card and fades with it
ffmpeg -v error -y -i "$VO" -af "aresample=48000,apad=whole_dur=$VD" -t "$VD" "$tmp/vo.wav"
if [ -n "$MUSIC" ]; then
  sh "$HOME/.claude/skills/vieneu-tts/scripts/mix.sh" "$tmp/vo.wav" "$MUSIC" "$tmp/audio.wav" "$MDB" -14 >/dev/null
else
  ffmpeg -v error -y -i "$tmp/vo.wav" -af "loudnorm=I=-14:TP=-1.5:LRA=11" -ar 48000 "$tmp/audio.wav"
fi
if [ -n "$SFX" ]; then
  ffmpeg -v error -y -i "$tmp/audio.wav" -i "$SFX" -filter_complex \
    "[1:a]aresample=48000,aformat=channel_layouts=stereo[s];[0:a][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84:level=false" \
    -ar 48000 "$tmp/audio_sfx.wav" && mv "$tmp/audio_sfx.wav" "$tmp/audio.wav"
fi
ffmpeg -v error -y -i "$tmp/video.mp4" -i "$tmp/audio.wav" -i "$SRT" -map 0:v:0 -map 1:a -map 2:s -c:v copy -af apad \
  -c:a aac -b:a 192k -c:s mov_text -metadata:s:s:0 language=vie -t "$VD" -movflags +faststart "$OUT"
echo "$OUT  duration $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") s"
ffmpeg -nostats -i "$OUT" -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):"
