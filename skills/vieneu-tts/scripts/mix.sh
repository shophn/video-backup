#!/bin/sh
# mix.sh NARRATION.wav MUSIC.(wav|mp3) OUT.wav [music_db=-20] [lufs=-14]
# Music bed under the voice with sidechain ducking (music dips ~8-10 dB while someone speaks),
# then a two-pass loudnorm master to -14 LUFS / -1.5 dBTP (YouTube). Exits non-zero on failure.
set -eu
V="$1"; M="$2"; OUT="$3"; MDB="${4:--20}"; LUFS="${5:--14}"
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
FC="[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=${MDB}dB,atrim=0:${DUR},afade=t=out:st=$(awk "BEGIN{print $DUR-2.5}"):d=2.5[m];\
[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[v][sc];\
[m][sc]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=350:makeup=1[duck];\
[v][duck]amix=inputs=2:duration=first:normalize=0[mix]"
P1=$(ffmpeg -hide_banner -nostats -y -i "$V" -stream_loop -1 -i "$M" -filter_complex "$FC;[mix]loudnorm=I=$LUFS:TP=-1.5:LRA=11:print_format=json[o]" -map "[o]" -f null - 2>&1 | sed -n '/^{/,/^}/p')
g() { echo "$P1" | sed -n "s/.*\"$1\" : \"\([^\"]*\)\".*/\1/p"; }
ffmpeg -hide_banner -loglevel error -y -i "$V" -stream_loop -1 -i "$M" -filter_complex \
  "$FC;[mix]loudnorm=I=$LUFS:TP=-1.5:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=48000[o]" \
  -map "[o]" -c:a pcm_s16le "$OUT"
ffmpeg -hide_banner -nostats -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | sed -n '/Summary:/,$p' | grep -E "I:|Peak:" | tr -s ' '
