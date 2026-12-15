#!/bin/sh
# Cabinetmaker production renders + web package.  Run from lab/themes/cabinetmaker:  sh tools/render_all.sh /tmp/cm-final
OUT=${1:-/tmp/cm-final}
X="--relief textures/acanthus-height.png --relief-tile --frame 1.5 --pockets --exp5 --elev 60 --theme cabinetmaker"
for p in s4_front s4_tiles s4_rtiles s4_scene; do
  s=$(date +%s); python3 blender/engine.py $p $OUT --width 1792 --samples 40 $X 2>&1 | grep -E "GRID|DONE|Error"; echo "$p $(( $(date +%s) - s )) s"
done
python3 ../../jade-001/tools/package4.py $OUT web/assets
