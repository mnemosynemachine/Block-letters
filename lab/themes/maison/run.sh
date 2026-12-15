#!/bin/sh
# Maison production render (run from lab/themes/maison). Output: $1 (default /tmp/maison), web assets: web/assets-maison-maison
OUT=${1:-/tmp/maison}
X="--exp5 --elev 60 --pockets --frame 1.5 --theme maison --sun textures/laurel-intaglio.png --sun-r 3.6 --sun-depth 0.05 --exposure -0.15"
for p in s4_front s4_tiles s4_rtiles s4_scene; do t0=$(date +%s); python3 blender/scene.py $p $OUT --width 1792 --samples 40 $X 2>&1 | grep -E "GRID|Error|DONE"; echo "$p $(( $(date +%s) - t0 )) s"; done
python3 tools/package4.py $OUT web/assets-maison
