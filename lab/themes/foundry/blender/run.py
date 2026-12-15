"""Foundry runner: executes the shared Jade/theme pipeline (lab/jade-001/blender/scene.py) WITHOUT editing it.

    python lab/themes/foundry/blender/run.py <pass> <out_dir> --theme foundry [scene.py flags...]

The shared scene.py is read from disk, six small theme hooks are inserted in memory (each anchored on an
exact line and asserted to match exactly once, so a change upstream fails loudly instead of silently), and
the result is executed as if it were scene.py itself (same __file__, so fonts and relative paths resolve).
All Foundry materials and geometry are in foundry.py next to this file.
Extra flags: --save-blend <file.blend> saves the built scene with textures packed; --no-render skips Cycles.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'jade-001', 'blender', 'scene.py'))
FOUNDRY = os.path.join(HERE, 'foundry.py')
src = open(SCENE).read()

def hook(anchor, add, before=True):
    global src
    n = src.count(anchor)
    assert n == 1, f'anchor found {n} times in scene.py: {anchor!r}'
    src = src.replace(anchor, add + anchor if before else anchor + add)

hook("for k_ in ('cell', 'lattice', 'relief'):",
     f"if THEME == 'foundry':\n    exec(open({FOUNDRY!r}).read())\n")
hook("            obs.append(box_obj('corner', (cx - h, cy - h, -0.2, cx + h, cy + h, 0.62), 'jade', 0.06, 3))",
     "            if THEME == 'foundry':\n                obs.extend(fd_corner(cx, cy)); continue\n")
hook("    if coll:\n        for o in obs:", "    if THEME == 'foundry':\n        obs.extend(fd_board_extras())\n")
hook("    if THEME != 'jade':   # glass and other themes", "    if THEME == 'foundry':\n        return fd_engrave(kind, block, x, y)\n")
hook("def build_rack():\n", "    if THEME == 'foundry':\n        return fd_rack()\n", before=False)
hook("    fl.is_shadow_catcher = True\n", "    if THEME == 'foundry':\n        fd_lights(floor_z)\n", before=False)

# --no-render: build the scene and write its JSON but skip Cycles (used with --save-blend)
hook("def render(path):\n", "    if '--no-render' in sys.argv:\n        print('SKIP RENDER', path); return\n", before=False)
SAVE = sys.argv[sys.argv.index('--save-blend') + 1] if '--save-blend' in sys.argv else None

sys.argv = [SCENE] + sys.argv[1:]
g = {'__name__': '__main__', '__file__': SCENE}
exec(compile(src, SCENE, 'exec'), g)
if SAVE:   # keep the built 3D scene (textures packed) so it never has to be rebuilt
    import bpy
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SAVE), compress=True)
    print('SAVED', SAVE)
