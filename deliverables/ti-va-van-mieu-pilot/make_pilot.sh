#!/bin/bash
# Rebuild the Comic History pilot "Tí và Văn Miếu" from scratch with the installed skills, offline on CPU:
# voice (vieneu-tts) → character sheet + 3 scenes (sdcpp-image, same character via --ref) → camera moves →
# music bed (acestep-music) → sound effects → assemble (ducking, −14 LUFS, soft subtitles) → QA gate.
# Run inside an empty work folder: bash make_pilot.sh /path/to/this/deliverable/folder
# Time on a 4-core CPU: images ≈ 1 h (4 pictures), music ≈ 5 min, the rest a few minutes.
set -euo pipefail
SRC=${1:?usage: make_pilot.sh <folder with script.md and sfx.json>}
SK=$HOME/.claude/skills
VNTTS="$HOME/.local/share/vieneu-tts/venv/bin/python -I $SK/vieneu-tts/scripts/vntts.py"
SDI="python3 -I $SK/sdcpp-image/scripts/sd_image.py"
FS=$SK/film-studio/scripts
for s in vieneu-tts sdcpp-image acestep-music; do
  case $s in
    vieneu-tts) $VNTTS voices >/dev/null 2>&1 || bash $SK/vieneu-tts/scripts/install.sh ;;
    sdcpp-image) $SDI --check >/dev/null 2>&1 || bash $SK/sdcpp-image/scripts/install.sh ;;
    acestep-music) python3 -I $SK/acestep-music/scripts/music.py --check >/dev/null 2>&1 || bash $SK/acestep-music/scripts/install.sh ;;
  esac
done
cp "$SRC/script.md" "$SRC/sfx.json" .

# 1. voice: narrator Thanh Bình, Tí = Quỳnh Anh (declared in script.md); QA must say PASS
$VNTTS narrate script.md voice

# 2. pictures: the character sheet first, then every scene with the sheet as reference (one image at a time)
ST="Flat 2D comic cartoon style, clean bold ink outlines, cel shading, soft pastel colours, no text, no letters."
ID="the same boy Tí as in the reference image: a 10-year-old Vietnamese boy with a round face, big brown eyes, short black hair with a small tuft on top, an indigo collared shirt with three wooden buttons, rolled-up khaki shorts, brown sandals and a red scarf"
mkdir -p img
$SDI "Character model sheet of one boy, $ST A 10-year-old Vietnamese boy named Tí with a round face, big brown eyes, short black hair with a small tuft on top, wearing an indigo collared shirt with three wooden buttons, rolled-up khaki shorts and brown sandals, a red scarf around his neck. Three full-body poses side by side: front view, three-quarter view, back view. Plain white background." \
  --size 1024x576 --seed 1001 --out img --name char > img/char.path
CHAR=$(cat img/char.path)
scene() { $SDI "$ST $2" --ref "$CHAR" --ref-max 512 --size 768x432 --seed 2024 --out img --name "$1" > "img/$1.path"; }
scene sc01 "Night scene inside a small old house in Hanoi: $ID sits on a wooden floor reading a thick old history book under a warm oil lamp, curious wide eyes, medium shot."
scene sc02 "Daytime, in front of an old Vietnamese temple gate with a two-storey pavilion and round windows, tall trees: $ID stands pointing up at the pavilion, excited open mouth, full body, wide shot."
scene sc03 "Afternoon, a quiet courtyard: $ID kneels at a low wooden table writing calligraphy with a brush on red paper, happy smile, close medium shot from the side."
S1=$(cat img/sc01.path); S2=$(cat img/sc02.path); S3=$(cat img/sc03.path)

# 3. camera moves, cut on the paragraph starts of voice/segments.json (0, 7.57, 18.79, 32.71, 39.4; voice ends 53.74)
mkdir -p parts
bash $FS/kenburns.sh "$S1" 7.2  parts/p1.mp4 in    >/dev/null
bash $FS/kenburns.sh "$S2" 11.2 parts/p2.mp4 out   >/dev/null
bash $FS/kenburns.sh "$S2" 13.9 parts/p3.mp4 right >/dev/null
bash $FS/kenburns.sh "$S3" 6.7  parts/p4.mp4 in    >/dev/null
bash $FS/kenburns.sh "$S2" 11.6 parts/p5.mp4 left  >/dev/null
bash $FS/kenburns.sh "$CHAR" 6.4 parts/p6raw.mp4 out >/dev/null
F=/usr/share/fonts/opentype/inter/Inter-Black.otf; F2=/usr/share/fonts/opentype/inter/Inter-SemiBold.otf
ffmpeg -v error -y -i parts/p6raw.mp4 -vf "drawbox=x=0:y=ih-250:w=iw:h=250:color=0x1F2937@0.88:t=fill,\
drawtext=fontfile=$F:text='Tí và Văn Miếu':fontcolor=white:fontsize=92:x=(w-tw)/2:y=h-225,\
drawtext=fontfile=$F2:text='Hẹn gặp lại trong tập sau!':fontcolor=0xF59E0B:fontsize=52:x=(w-tw)/2:y=h-108" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r 30 parts/p6.mp4
printf "parts/p%s.mp4\n" 1 2 3 4 5 6 > parts.txt

# 4. music bed for the whole film (57 s), Vietnamese folk colour
python3 -I $SK/acestep-music/scripts/music.py \
  "traditional Vietnamese folk instrumental, dan tranh zither and bamboo flute, gentle, peaceful, warm, storytelling" \
  --duration 57 --out bed.wav --seed 42

# 5. sound effects in the pauses (sfx.json), then assemble: voice + ducked music (-12 dB) + effects, −14 LUFS
python3 -I $FS/sfx_track.py sfx.json 57.0 sfx.wav
bash $FS/assemble.sh parts.txt voice/narration.wav voice/narration.srt Ti-va-Van-Mieu_pilot_16x9.mp4 bed.wav -12 sfx.wav

# 6. QA gate
python3 -I $FS/qa_film.py Ti-va-Van-Mieu_pilot_16x9.mp4 --expect 57.0
