#!/bin/bash
# Re-shoot one board theme in the "legible view" (2026-12-15): board ~20 deg from overhead, rack on its own
# lower camera. Uses each theme's own unchanged scene code; only the camera changes (tools/viewhook).
#   bash lab/jade-001/tools/legible_view.sh <theme> [out_root=/tmp/legible] [width=1792] [samples=40]
# Writes renders to <out_root>/<theme>/{board,rack} and web assets to lab/jade-001/web/assets-<exp>-legible.
# TE_MODE=seated renders the original 60 deg passes instead (to <out_root>/<theme>/seated); TE_NOPACK=1 skips packaging.
# Env: TE_TILT (board, degrees from overhead, default 20), TE_RACK_ELEV (rack camera elevation, default 28).
set -uo pipefail
T=$1; ROOT=${2:-/tmp/legible}; W=${3:-1792}; S=${4:-40}
LAB=$(cd "$(dirname "$0")/../.." && pwd); J=$LAB/jade-001
EXP=$T; RUN="python3 blender/scene.py"; PREP=":"
case $T in
  jade) EXP=005; DIR=$J
    X="--tex ../jade-005/textures/grok-008 --relief ../jade-003/textures/grok-003/meander-tile-0918.png --relief-tile --frame 1.5 --pockets --exp5 --elev 60 --sun ../jade-005/textures/sunstone-height.png";;
  murano) DIR=$J
    X="--tex ../murano-001/textures --relief ../murano-001/textures/cane-tile.png --relief-tile --frame 1.5 --pockets --exp5 --elev 60 --theme murano";;
  foundry) DIR=$LAB/themes/foundry; RUN="python3 blender/run.py"; PREP="python3 tools/prep_textures.py"
    X="--tex $DIR/textures --relief $DIR/textures/scroll-tile.png --relief-tile --frame 1.5 --pockets --exp5 --elev 60 --theme foundry";;
  basilica) DIR=$LAB/themes/basilica; PREP="python3 tools/prep.py"
    X="--pockets --exp5 --elev 60 --frame 1.5 --relief textures/tracery-band.png --relief-tile --sun textures/rose-height.png --sun-depth 0.03";;
  maison) DIR=$LAB/themes/maison; PREP="python3 tools/prep_textures.py"
    X="--exp5 --elev 60 --pockets --frame 1.5 --theme maison --sun textures/laurel-intaglio.png --sun-r 3.6 --sun-depth 0.05 --exposure -0.15";;
  cabinetmaker) DIR=$LAB/themes/cabinetmaker; RUN="python3 blender/engine.py"; PREP="python3 tools/prep_textures.py"
    X="--relief textures/acanthus-height.png --relief-tile --frame 1.5 --pockets --exp5 --elev 60 --theme cabinetmaker";;
  alhambra) DIR=$LAB/themes/alhambra; PREP="python3 tools/prep_textures.py grok-001 textures && python3 tools/girih.py textures"
    X="--alhambra --tex textures --relief textures/girih-band.png --relief-tile --frame 1.5 --pockets --exp5 --elev 60";;
  circuit) DIR=$LAB/themes/circuit; RUN="python3 blender/circuit.py"; PREP="python3 tools/prep_textures.py"; X="";;
  metropolis) DIR=$LAB/themes/metropolis/blender; RUN="python3 scene_metropolis.py"; PREP="(cd .. && python3 tools/deco_maps.py textures)"
    X="--exp5 --elev 60 --pockets --frame 1.5 --relief ../textures/chevron-band.png --relief-tile --theme metropolis";;
  *) echo "unknown theme $T"; exit 2;;
esac
cd "$DIR" || exit 1
eval "$PREP" > "$ROOT.$T.prep.log" 2>&1 || { echo "$T prep FAILED"; tail -5 "$ROOT.$T.prep.log"; exit 1; }
export PYTHONPATH=$J/tools/viewhook${PYTHONPATH:+:$PYTHONPATH}
go() {   # view pass
  local v=$1 p=$2 out=$ROOT/$T/$1 t0=$SECONDS
  mkdir -p "$out"
  TE_VIEW=$v $RUN $p "$out" --width $W --samples $S $X > "$out.$p.log" 2>&1
  grep -q "^DONE" "$out.$p.log" || { echo "$T $v $p FAILED"; tail -8 "$out.$p.log"; exit 1; }
  echo "$T $v $p $((SECONDS - t0)) s $(grep -o 'viewhook.*' "$out.$p.log")"
}
if [ "${TE_MODE:-}" = seated ]; then   # the original 60 deg one-camera passes (no hook), e.g. at game-export resolution
  unset PYTHONPATH; out=$ROOT/$T/seated; mkdir -p "$out"
  for p in s4_front s4_tiles s4_rtiles s4_scene; do t0=$SECONDS
    $RUN $p "$out" --width $W --samples $S $X > "$out.$p.log" 2>&1
    grep -q "^DONE" "$out.$p.log" || { echo "$T seated $p FAILED"; tail -8 "$out.$p.log"; exit 1; }
    echo "$T seated $p $((SECONDS - t0)) s"
  done
  exit 0
fi
go board s4_scene; go board s4_tiles; go rack s4_scene; go rack s4_front; go rack s4_rtiles
[ "${TE_NOPACK:-}" = 1 ] || python3 "$J/tools/package_split.py" "$ROOT/$T/board" "$ROOT/$T/rack" "$J/web/assets-$EXP-legible"
