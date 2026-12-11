#!/bin/bash
# Join the rendered shots, lay the mixed sound under them, master and QA.
#   finish3d.sh FILM_DIR SHOTS_DIR MIX.wav OUT_DIR
# SHOTS_DIR holds S1.mp4 … (one per shot of timeline.json). OUT_DIR gets film.mp4 (master, subtitles burned in by the
# page), film_7mb.mp4 (two-pass copy for Drive, ≤ 7 MB), poster.jpg, subtitles_vi.srt and qa.json.
# Delivery: 1920×1080, 24 fps, BT.709 tags, AAC 48 kHz, −14 LUFS integrated, true peak ≤ −1.5 dBTP.
set -euo pipefail
FILM=$1 SHOTS=$2 MIX=$3 OUT=$4
mkdir -p "$OUT"
read -r FPS DUR < <(python3 -c "import json,sys; t=json.load(open(sys.argv[1])); print(t['fps'], t['dur'])" "$FILM/timeline.json")
LIST=$OUT/.concat.txt; : > "$LIST"
SEG=$FILM/segments.json; [ -f "$SEG" ] || SEG=$FILM/timeline.json
for s in $(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(' '.join(x['id'] for x in (d['shots'] if isinstance(d, dict) else d)))" "$SEG"); do
  [ -f "$SHOTS/$s.mp4" ] || { echo "missing shot $s"; exit 1; }
  echo "file '$(cd "$SHOTS" && pwd)/$s.mp4'" >> "$LIST"
done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$LIST" -c copy "$OUT/.video.mp4"

# loudness: two-pass loudnorm to −14 LUFS, true peak −1.5 dBTP
M=$(ffmpeg -nostats -i "$MIX" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
get() { python3 -c "import json,sys; print(json.loads(sys.stdin.read())['$1'])" <<<"$M"; }
AF="loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(get input_i):measured_TP=$(get input_tp):measured_LRA=$(get input_lra):measured_thresh=$(get input_thresh):offset=$(get target_offset):linear=true"
ffmpeg -y -loglevel error -i "$MIX" -af "$AF,aresample=48000" -c:a pcm_s16le "$OUT/.master.wav"

COLOR="-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv"
ffmpeg -y -loglevel error -i "$OUT/.video.mp4" -i "$OUT/.master.wav" -map 0:v:0 -map 1:a:0 \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p $COLOR -vf "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709" \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart -t "$DUR" "$OUT/film.mp4"

# Drive copy ≤ 7 MB: two-pass at a bitrate that fits (audio 128 kb/s)
VB=$(python3 -c "print(max(800, int((7*8*1024*0.94)/$DUR - 128)))")
( cd "$OUT" && ffmpeg -y -loglevel error -i film.mp4 -c:v libx264 -preset slow -b:v ${VB}k -pass 1 -passlogfile .p -an -f null /dev/null && \
  ffmpeg -y -loglevel error -i film.mp4 -c:v libx264 -preset slow -b:v ${VB}k -pass 2 -passlogfile .p $COLOR -c:a aac -b:a 128k -movflags +faststart film_7mb.mp4 )
cp "$FILM/subtitles_vi.srt" "$OUT/"
POSTER_T=$(python3 -c "import json,sys; t=json.load(open(sys.argv[1])); s=t['shots']; x=[v for v in s if v['cam']==t.get('poster_cam','chuaMCU')] or s; print(round((x[0]['t0']+x[0]['t1'])/2,2))" "$FILM/timeline.json")
ffmpeg -y -loglevel error -ss "$POSTER_T" -i "$OUT/film.mp4" -frames:v 1 -q:v 2 "$OUT/poster.jpg"

# —— QA ——
F=$OUT/film.mp4
frames=$(ffprobe -v error -count_packets -select_streams v:0 -show_entries stream=nb_read_packets -of csv=p=0 "$F")
size=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,color_primaries,color_transfer,color_space -of json "$F")
L=$(ffmpeg -nostats -i "$F" -af ebur128=peak=true -f null - 2>&1)
lufs=$(sed -n 's/^ *I: *\(-*[0-9.]*\) LUFS/\1/p' <<<"$L" | tail -1); tp=$(sed -n 's/^ *Peak: *\(-*[0-9.]*\) dBFS/\1/p' <<<"$L" | tail -1)
black=$(ffmpeg -nostats -i "$F" -vf blackdetect=d=0.6:pic_th=0.97 -an -f null - 2>&1 | grep -c "black_start" || true)
freeze=$(ffmpeg -nostats -i "$F" -vf freezedetect=d=2 -an -f null - 2>&1 | grep -c "freeze_start" || true)
mb7=$(du -k "$OUT/film_7mb.mp4" | cut -f1)
python3 - "$OUT/qa.json" "$frames" "$FPS" "$DUR" "$lufs" "$tp" "$black" "$freeze" "$mb7" "$size" <<'PY'
import json, sys
out, frames, fps, dur, lufs, tp, black, freeze, kb7, size = sys.argv[1:]
v = json.loads(size)["streams"][0]; exp = round(float(dur) * float(fps))
checks = [
  ("Số khung", int(frames) == exp, f"{frames}/{exp}"),
  ("1920×1080, 24 fps", (v["width"], v["height"], v["r_frame_rate"]) == (1920, 1080, f"{fps}/1"), f"{v['width']}×{v['height']} @ {v['r_frame_rate']}"),
  ("Tag BT.709", v.get("color_primaries") == "bt709" and v.get("color_space") == "bt709", f"{v.get('color_primaries')}/{v.get('color_transfer')}/{v.get('color_space')}"),
  ("−14 ±1 LUFS", abs(float(lufs) + 14) <= 1, f"{lufs} LUFS"),
  ("Peak ≤ −1 dBFS", float(tp) <= -1.0, f"{tp} dBFS"),
  ("Không đoạn đen > 0,6 s ngoài ý muốn", int(black) <= 1, f"{black} đoạn (cảnh tắt dần cuối phim là 1)"),
  ("Không đứng hình > 2 s", int(freeze) == 0, f"{freeze} đoạn"),
  ("Bản Drive ≤ 7 MB", int(kb7) <= 7 * 1024, f"{int(kb7) / 1024:.2f} MB"),
]
r = {"result": "PASS" if all(c[1] for c in checks) else "FAIL", "checks": [{"name": n, "ok": ok, "value": val} for n, ok, val in checks]}
json.dump(r, open(out, "w"), ensure_ascii=False, indent=1)
for n, ok, val in checks: print(("PASS " if ok else "FAIL ") + n + ": " + val)
print("QA", r["result"])
sys.exit(0 if r["result"] == "PASS" else 3)
PY
