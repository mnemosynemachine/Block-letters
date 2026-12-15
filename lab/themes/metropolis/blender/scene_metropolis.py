"""Metropolis (Art Deco) board for the Tile & Error rendering lab.

Runs the shared Jade pipeline (lab/jade-001/blender/scene.py, theme switch from 194d99f) without
editing it: the shared source is read, a few purely additive hook points are inserted in memory,
the Metropolis theme block below is injected next to the Murano block, and the result is executed
with the shared file's own path (so its relative paths still resolve). Every anchor is asserted, so
a change in the shared script fails loudly instead of silently rendering the wrong board.

    python scene_metropolis.py <pass> <out_dir> [shared flags...]
    (e.g. s4_scene /tmp/m --width 1792 --samples 40 --exp5 --elev 60 --pockets --frame 1.5
          --relief ../textures/chevron-band.png --relief-tile --theme metropolis)
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'jade-001', 'blender', 'scene.py'))
src = open(SHARED).read()


def rep(old, new):
    global src
    assert src.count(old) == 1, 'shared scene.py changed, anchor not found: ' + old[:70]
    src = src.replace(old, new)


# ---- additive hook points (no behaviour change when HOOKS is empty)
rep("THEME = opt('--theme', 'jade')", "HOOKS = {}\nTHEME = opt('--theme', 'jade')")
rep("            obs.append(box_obj('corner_t1', (cx - t, cy - t, 0.6, cx + t, cy + t, 0.74), 'jade', 0.04, 3))\n",
    "            obs.append(box_obj('corner_t1', (cx - t, cy - t, 0.6, cx + t, cy + t, 0.74), 'jade', 0.04, 3))\n"
    "            if 'corner' in HOOKS:\n                obs.extend(HOOKS['corner'](cx, cy, sx, sy, t)); continue\n")
rep("    if coll:\n        for o in obs:\n            for c in o.users_collection:",
    "    if 'board' in HOOKS:\n        obs.extend(HOOKS['board']())\n    if coll:\n        for o in obs:\n            for c in o.users_collection:")
rep("    x, y = cell_center(c, r)\n    s = CELL\n    if kind == 'DL':",
    "    x, y = cell_center(c, r)\n    s = CELL\n    if 'inlay' in HOOKS:\n        return HOOKS['inlay'](kind, x, y)\n    if kind == 'DL':")
rep("def star_obj(c, r):\n    x, y = cell_center(c, r)\n",
    "def star_obj(c, r):\n    x, y = cell_center(c, r)\n    if 'star' in HOOKS:\n        return HOOKS['star'](x, y)\n")
rep("def band_pixels(units):\n", "def band_pixels(units):\n    if 'band' in HOOKS:\n        return HOOKS['band'](units)\n")
rep("        parts = build_rack() if EXP5 else build_rack4()\n",
    "        parts = build_rack() if EXP5 else build_rack4()\n        if 'rack' in HOOKS:\n            HOOKS['rack'](parts)\n")
rep("    build_board(skip=skip)\n    for (c, r), k in BONUS4.items():",
    "    if 'star' in HOOKS:\n        skip = skip | {(7, 7)}\n    build_board(skip=skip)\n    for (c, r), k in BONUS4.items():")
rep("FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts', 'Cinzel-Black.ttf')\n",
    "FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts', 'Cinzel-Black.ttf')\nFONT = HOOKS.get('font', FONT)\n")
rep("def enamel_material():\n", "def enamel_material():\n    if 'enamel' in HOOKS:\n        return HOOKS['enamel']()\n")

# ---- the theme block, injected right after the theme materials (before the cell/lattice/relief defaults)
block = open(os.path.join(HERE, 'metropolis_block.py')).read()
rep("for k_ in ('cell', 'lattice', 'relief'):", block + "\nfor k_ in ('cell', 'lattice', 'relief'):")

# --save-blend <file.blend>: after the pass has built its scene, pack every image and save it (David: keep the 3D work).
# --no-render: build only (with --save-blend, saves the scene without spending render time).
SAVE = sys.argv[sys.argv.index('--save-blend') + 1] if '--save-blend' in sys.argv else None
if '--no-render' in sys.argv:
    rep("def render(path):\n", "def render(path):\n    return\n")

if '--theme' not in sys.argv:
    sys.argv += ['--theme', 'metropolis']
sys.argv = [SHARED] + sys.argv[1:]
g = {'__name__': '__main__', '__file__': SHARED}
exec(compile(src, SHARED, 'exec'), g)
if SAVE:
    import bpy
    if '--demo-tiles' in sys.argv:   # the page's demo position: DECO / JEWEL / OPAL on the board, QUARTZ + blank in the rack
        for word, c, r, dc, dr in (('DECO', 5, 7, 1, 0), ('JEWEL', 6, 6, 0, 1), ('OPAL', 3, 10, 1, 0)):
            for k, ch in enumerate(word):
                if (word == 'JEWEL' and k == 1) or (word == 'OPAL' and k == 3):
                    continue          # shared squares already hold DECO's E and JEWEL's L
                x, y = g['cell_center'](c + k * dc, r + k * dr)
                out, fills = g['engraved_tile'](ch, g['VALUES'][ch]); g['place_tile'](out, fills, (x, y, -g['WELL']))
        for i, ch in enumerate('QUARTZ_'):
            g['rack_tile4'](i, ch)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SAVE), compress=True)
    print('SAVED', SAVE)
