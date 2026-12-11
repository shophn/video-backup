#!/bin/bash
# kenburns.sh <image> <seconds> <out.mp4> [in|out|left|right] [fps=30] [WxH=1920x1080]
# A still (a generated panel, an archive scan) as a slow camera move: the history/comic/documentary staple.
# The image is upscaled 2x first so the move stays smooth (zoompan works on whole pixels).
set -euo pipefail
IMG=$1; SEC=$2; OUT=$3; MOVE=${4:-in}; FPS=${5:-30}; SIZE=${6:-1920x1080}
W=${SIZE%x*}; H=${SIZE#*x}; N=$(awk "BEGIN{print int($SEC*$FPS+0.5)}")
case $MOVE in
  in)    Z="1+0.12*on/$N";  X="iw/2-(iw/zoom/2)"; Y="ih/2-(ih/zoom/2)";;
  out)   Z="1.12-0.12*on/$N"; X="iw/2-(iw/zoom/2)"; Y="ih/2-(ih/zoom/2)";;
  left)  Z="1.10"; X="(iw-iw/zoom)*(1-on/$N)"; Y="ih/2-(ih/zoom/2)";;
  right) Z="1.10"; X="(iw-iw/zoom)*on/$N";     Y="ih/2-(ih/zoom/2)";;
  *) echo "move: in|out|left|right"; exit 4;;
esac
ffmpeg -v error -y -loop 1 -i "$IMG" -vf "scale=$((W*2)):$((H*2)):force_original_aspect_ratio=increase:flags=lanczos,crop=$((W*2)):$((H*2)),zoompan=z='$Z':x='$X':y='$Y':d=$N:s=${W}x${H}:fps=$FPS,format=yuv420p" \
  -frames:v $N -c:v libx264 -preset medium -crf 18 -r $FPS "$OUT"
echo "$OUT"
