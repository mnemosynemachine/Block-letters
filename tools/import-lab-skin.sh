#!/usr/bin/env bash
# Copies one finished render set from the Rendering Lab's branch into docs/skins/<name>/, read only on the Lab's side.
# usage: tools/import-lab-skin.sh <lab commit> <folder on the Lab branch, e.g. lab/jade-005/duet-export> <name>
# Two formats: a sprite set (registration.json with "board", board.webp, rack-back/front.webp, tile sprites), copied unchanged,
# and a frame export (registration.json with "board_frame", board-frame.png, rack.png, rack-ledge.png), whose PNGs are
# re-encoded as WebP (quality 90, alpha kept) so the page loads quickly; registration.json then names the .webp files.
# Then open the game with ?skin=skins/<name>/ and run SKIN=skins/<name> python test-skin.py.
set -euo pipefail
commit=$1; src=${2%/}; name=$3
case $name in *[!a-z0-9-]*|'') echo "name: lower-case letters, digits and hyphens only" >&2; exit 1;; esac
git cat-file -e "$commit^{commit}" 2>/dev/null || git fetch -q origin claude/rendering-lab
dst=docs/skins/$name; mkdir -p "$dst"
files=$(git ls-tree --name-only "$commit" "$src/" | grep -E '/(registration\.json|board\.webp|rack-(back|front)\.webp|(rack-)?tile-[A-Z_]\.webp|board-frame\.png|rack(-ledge)?\.png)$' || true)
[ -n "$files" ] || { echo "no render set in $src at $commit" >&2; exit 1; }
for f in $files; do git show "$commit:$f" > "$dst/$(basename "$f")"; done
how="copied unchanged"
if ls "$dst"/*.png >/dev/null 2>&1; then
  python3 - "$dst" <<'PY'
import json, sys
from pathlib import Path
from PIL import Image
d = Path(sys.argv[1]); reg = json.loads((d / "registration.json").read_text())
for png in d.glob("*.png"):
    Image.open(png).save(png.with_suffix(".webp"), quality=90, method=6); png.unlink()
for part, keys in (("board_frame", ("file",)), ("rack", ("file", "ledge_file"))):
    for k in keys:
        if k in reg.get(part, {}): reg[part][k] = reg[part][k].replace(".png", ".webp")
(d / "registration.json").write_text(json.dumps(reg, indent=1))
PY
  how="PNG renders re-encoded as WebP (quality 90, alpha kept) and registration.json's file names changed to match; nothing else changed"
fi
cat > "$dst/SOURCE.txt" <<NOTE
Finished renders from the Rendering Lab (branch claude/rendering-lab), $how.
Commit: $commit
Folder: $src
Made by the Lab's Blender pipeline from materials supplied by David (Grok-generated textures and relief); see the Lab's README
in that folder and its experiment README for how they were made. Licensing follows David's Grok materials, as recorded there.
NOTE
echo "copied $(echo "$files" | wc -l) files to $dst"
