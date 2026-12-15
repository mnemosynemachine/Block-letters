#!/usr/bin/env bash
# Metropolis (Art Deco) board: maps, renders, web assets. Needs `pip install bpy` (Blender 5.3 wheel) + Pillow.
#   bash lab/themes/metropolis/run.sh [out_dir] [width] [samples]
set -euo pipefail
cd "$(dirname "$0")"
OUT=${1:-/tmp/metropolis}; W=${2:-1792}; S=${3:-40}
python3 tools/deco_maps.py textures
X="--exp5 --elev 60 --pockets --frame 1.5 --relief ../textures/chevron-band.png --relief-tile --theme metropolis"
for p in s4_front s4_tiles s4_rtiles s4_scene; do
  t=$SECONDS; (cd blender && python3 scene_metropolis.py $p "$OUT" --width $W --samples $S $X) | grep -E "DONE|Error"; echo "$p $((SECONDS - t)) s"
done
python3 ../../jade-001/tools/package4.py "$OUT" web/assets
