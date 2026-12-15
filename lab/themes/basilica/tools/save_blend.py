"""Build a Basilica pass's scene exactly as the renderer does, skip the render, and save a .blend with all
textures and the font packed in (so it opens anywhere without this repo).

    python tools/save_blend.py <pass> <out.blend> [scene.py flags...]     e.g. pass = s4_scene or scene4_demo
"""
import sys, os, runpy, bpy
PASS, OUT = sys.argv[1], sys.argv[2]
bpy.ops.render.render = lambda *a, **k: None
sys.argv = [os.path.join(os.path.dirname(__file__), '..', 'blender', 'scene.py'), PASS, '/tmp/save_blend_json'] + sys.argv[3:]
runpy.run_path(sys.argv[0], run_name='__main__')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT), compress=True)
print('SAVED', OUT)
