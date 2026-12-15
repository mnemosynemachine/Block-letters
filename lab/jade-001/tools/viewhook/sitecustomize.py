"""Split-view camera hook (lab "legible view", 2026-12-15).

Re-shoots any board theme's existing 004/005 passes with two cameras instead of the one 60° seated camera,
WITHOUT editing any theme's scene code: every theme script (shared scene.py, forks and exec wrappers) builds
the scene and then calls camera4(); this hook catches camera4's return and re-aims that same camera object,
so every registration number the script computes afterwards (grid corners, tile regions, rack slots) comes
from the new camera.

Activate with PYTHONPATH=<this dir> and TE_VIEW:
  TE_VIEW=board  orthographic, tilted TE_TILT degrees from straight down (default 20), board only (rack hidden)
                 -> run passes s4_scene and s4_tiles
  TE_VIEW=rack   orthographic, TE_RACK_ELEV degrees above the table (default 40: the ledge no longer hides the tile values), rack only (board hidden)
                 -> run passes s4_scene, s4_front and s4_rtiles
Materials, geometry, lights and render settings are untouched.
"""
import os, sys, math

VIEW = os.environ.get('TE_VIEW')

if VIEW in ('board', 'rack'):
    def _reaim(g, cam):
        import bpy
        from mathutils import Vector
        scene = g['scene']
        parts = g.get('parts')
        rack_obs = set()
        if parts:
            for grp in parts.values():
                for o in (grp if isinstance(grp, list) else [grp]):
                    rack_obs.add(o)
        meshes = [o for o in scene.objects if o.type == 'MESH' and o.name != 'floor']
        if VIEW == 'board':
            keep = [o for o in meshes if o not in rack_obs]
            for o in rack_obs:
                o.hide_render = True
            tilt = float(os.environ.get('TE_TILT', '20'))
            margin = 0.03
        else:
            keep = list(rack_obs)
            for o in meshes:
                if o not in rack_obs:
                    o.hide_render = True
            tilt = 90.0 - float(os.environ.get('TE_RACK_ELEV', '40'))
            margin = 0.035
        pts = []
        for o in keep:
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
        if VIEW == 'rack':   # standing tiles rise above the backrest: include two of them in the framing
            for i in (0, 6):
                t = g['rack_tile4'](i)
                bpy.context.view_layer.update()
                for ob in [t] + list(t.children):
                    pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
                for ch in list(t.children):
                    bpy.data.objects.remove(ch)
                bpy.data.objects.remove(t)
        t = math.radians(tilt)
        cd = cam.data
        cd.type = 'ORTHO'
        cd.shift_x = cd.shift_y = 0.0
        cam.rotation_euler = (t, 0, 0)
        cam.location = Vector((0, -math.sin(t) * 80, math.cos(t) * 80))
        bpy.context.view_layer.update()
        inv = cam.matrix_world.inverted()
        loc = [inv @ p for p in pts]
        xs = [p.x for p in loc]; ys = [p.y for p in loc]
        w = (max(xs) - min(xs)) * (1 + 2 * margin)
        h = (max(ys) - min(ys)) + (max(xs) - min(xs)) * 2 * margin
        cx = (max(xs) + min(xs)) / 2; cy = (max(ys) + min(ys)) / 2
        cam.location = cam.matrix_world @ Vector((cx, cy, 0))
        cd.ortho_scale = w
        res_w = g['WIDTH']
        scene.render.resolution_x = res_w
        scene.render.resolution_y = int(round(res_w * h / w))
        bpy.context.view_layer.update()
        print(f'[viewhook] {VIEW}: tilt {tilt:.1f} deg from overhead, {res_w}x{scene.render.resolution_y}, {len(keep)} objects framed')

    def _prof(frame, event, arg):
        if event == 'return' and frame.f_code.co_name == 'camera4' and arg is not None:
            sys.setprofile(None)
            try:
                _reaim(frame.f_globals, arg)
            finally:
                sys.setprofile(_prof)

    sys.setprofile(_prof)
