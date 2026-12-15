#!/bin/bash
# Alhambra production renders (run from lab/themes/alhambra). Usage: bash tools/render_all.sh <out_dir> [width] [samples]
OUT=${1:-/tmp/alh-final}; W=${2:-1792}; S=${3:-40}
X="--alhambra --tex textures --relief textures/girih-band.png --relief-tile --frame 1.5 --pockets --exp5 --elev 60"
for p in s4_front s4_tiles s4_rtiles s4_scene; do
  t0=$(date +%s)
  python3 blender/scene.py $p $OUT --width $W --samples $S $X > $OUT.$p.log 2>&1 || { echo "$p FAILED"; tail -5 $OUT.$p.log; exit 1; }
  echo "$p $(( $(date +%s) - t0 )) s"
done
