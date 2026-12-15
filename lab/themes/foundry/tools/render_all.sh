#!/bin/sh
# Foundry production renders + packaging (run from lab/themes/foundry). Usage: sh tools/render_all.sh <out_dir> [width] [samples]
OUT=${1:-/tmp/foundry}; W=${2:-1792}; S=${3:-40}
F=$(pwd)
X="--tex $F/textures --relief $F/textures/scroll-tile.png --relief-tile --frame 1.5 --pockets --exp5 --elev 60 --theme foundry"
for p in s4_front s4_tiles s4_rtiles s4_scene; do
  t0=$(date +%s)
  python3 blender/run.py $p $OUT --width $W --samples $S $X > $OUT.$p.log 2>&1 || { echo "FAILED $p"; tail -20 $OUT.$p.log; exit 1; }
  echo "$p $(( $(date +%s) - t0 )) s"
done
python3 ../../jade-001/tools/package4.py $OUT web/assets-foundry
