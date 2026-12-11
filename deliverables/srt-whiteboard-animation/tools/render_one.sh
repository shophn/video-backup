#!/bin/bash
# $1 = orientation (16x9|9x16), $2 = scene name, $3 = index
python3 ${MEASURE} ${WB_DIR}/bench/$1-s$3.json -- /root/.claude/skills/srt-whiteboard-animation/.venv/bin/python /root/.claude/skills/srt-whiteboard-animation/scripts/render_stream_whiteboard.py ${WB_DIR}/scenes-$1/$2.png ${WB_DIR}/scenes-$1/$2.annotation.json ${WB_DIR}/render/$1-s$3.mp4 ${WB_DIR}/assets/drawing-hand-vi.png --fps 30 --cap-long-edge 1920 > ${WB_DIR}/bench/$1-s$3.log 2>&1
