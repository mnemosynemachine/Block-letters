#!/bin/bash
# Game export of one theme in both views at 128 px per square (see lab/game-export/README.md).
#   bash lab/jade-001/tools/game_export.sh <theme> [out=lab/game-export/<theme>] [views="overhead seated"]
# Renders natively at the export scale (overhead 2520 px wide, seated 3027 px), 40 samples, then packages PNGs.
set -uo pipefail
T=$1; LAB=$(cd "$(dirname "$0")/../.." && pwd); J=$LAB/jade-001
OUT=${2:-$LAB/game-export/$T}; VIEWS=${3:-overhead seated}; ROOT=/tmp/gamex
for v in $VIEWS; do
  if [ $v = overhead ]; then TE_NOPACK=1 bash "$J/tools/legible_view.sh" $T $ROOT 2520 40 || exit 1
  else TE_MODE=seated bash "$J/tools/legible_view.sh" $T $ROOT 3027 40 || exit 1; fi
done
A=()
[[ " $VIEWS " == *" overhead "* ]] && A+=(--overhead $ROOT/$T/board $ROOT/$T/rack)
[[ " $VIEWS " == *" seated "* ]] && A+=(--seated $ROOT/$T/seated)
python3 "$J/tools/export_game.py" $T "$OUT" "${A[@]}"
