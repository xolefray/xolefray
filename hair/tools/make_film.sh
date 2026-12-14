#!/usr/bin/env bash
# One command: render all segments on every core, fill gaps, join, mux, encode the delivery file and QA it.
#   bash tools/make_film.sh <name>          -> out/<name>.mp4 + out/qa_contact.png + QA lines on stdout
# Env: WORKERS (default = nproc), BUDGET (seconds per worker pass, default 560), KEEP=1 keeps old segments
# (only re-render shots you cleaned with `python3 render_film.py clean S04 ...`).
set -euo pipefail
D="$(cd "$(dirname "$0")/.." && pwd)"; cd "$D"
NAME="${1:?usage: make_film.sh <name>}"
W="${WORKERS:-$(nproc)}"; B="${BUDGET:-560}"
[ "${KEEP:-0}" = 1 ] || rm -rf out/seg
mkdir -p out/logs
for pass in 1 2 3; do
  for i in $(seq 1 "$W"); do python3 render_film.py run --budget "$B" > "out/logs/w${pass}_$i.log" 2>&1 & sleep 1; done
  wait
  python3 render_film.py status 2>/dev/null | tail -n 1 || true
  grep -h "worker done" out/logs/w${pass}_*.log | sed "s/^/pass $pass: /"
  python3 render_film.py join > out/logs/join.log 2>&1 && break
done
cat out/logs/join.log
python3 render_film.py mux
ffmpeg -y -loglevel error -i out/final.mp4 -c:v libx264 -crf 21 -preset slow -pix_fmt yuv420p \
  -c:a aac -b:a 192k -movflags +faststart "out/$NAME.mp4"
echo "== QA $NAME"
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames,width,height \
  -show_entries format=duration -of compact "out/$NAME.mp4"
echo "black segments: $(ffmpeg -i "out/$NAME.mp4" -vf blackdetect=d=0.1:pix_th=0.05 -an -f null - 2>&1 | grep -c black_start || true)"
ffmpeg -i "out/$NAME.mp4" -af ebur128 -f null - 2>&1 | grep -A1 "Integrated loudness" | tail -n 1
ffmpeg -y -loglevel error -i "out/$NAME.mp4" -vf "fps=1/1.7,scale=180:-1,tile=10x3" -frames:v 1 out/qa_contact.png
echo "contact sheet: $D/out/qa_contact.png"
