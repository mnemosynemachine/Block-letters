#!/bin/sh
# Full Basilica render + package. Usage: sh tools/render.sh <render_dir> [width] [samples]
set -e
cd "$(dirname "$0")/.."
OUT=${1:-/tmp/basilica}; W=${2:-1792}; S=${3:-40}
X="--pockets --exp5 --elev 60 --frame 1.5 --relief textures/tracery-band.png --relief-tile --sun textures/rose-height.png --sun-depth 0.03"
for p in s4_front s4_tiles s4_rtiles s4_scene; do
  python3 blender/scene.py $p "$OUT" --width $W --samples $S $X > "$OUT.$p.log" 2>&1
  grep -E "^DONE|Error" "$OUT.$p.log" || true
done
python3 ../../jade-001/tools/package4.py "$OUT" web/assets
