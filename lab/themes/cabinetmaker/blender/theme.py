# Cabinetmaker theme (wood marquetry) for lab/themes/cabinetmaker/blender/engine.py.
# exec'd into the engine's globals after its own definitions: everything here overrides Jade.
#
# Construction (a real cabinetmaker's board, 1 unit = 20 mm square pitch):
#   field      225 walnut veneer squares, grain alternating 90 degrees square to square (chequer
#              parquetry), each square a separate piece with its own figure; every square is a pocket
#              under a raised holly stringing lattice so the boxwood tiles drop in
#   centre     original compass-rose marquetry (holly/ebony rays, satinwood/padauk star) inlaid
#              across the clear cross of plain squares around H8, the start square
#   bonus      TW quartered padauk sunburst + holly line, DW burl walnut + ebony/holly line,
#              TL ebony + double holly line, DL fiddleback harewood (silver-grey sycamore)
#   frame      mitred walnut rails carved with Grok's acanthus frieze (IMG_1002), holly cock beads,
#              ebony/holly chequer banding round the field, ebonised plinth
#   corners    walnut blocks topped with Grok's parquetry star (IMG_1004) in padauk/satinwood/holly
#              on a burl ground, ebony border
#   rack       walnut, acanthus-carved backrest with ebony crest, turned spindle posts revolved from
#              Grok's spindle silhouette (IMG_1006), chequer-banded ledge
#   tiles      boxwood, letter and value engraved and filled with ebony
import json as _json

CM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CT = os.path.join(CM, 'textures')
RELIEF = os.path.join(CT, 'acanthus-height.png'); RTILE = True

WALNUT = ((0.062, 0.030, 0.014), (0.200, 0.100, 0.044))
EBONY = ((0.012, 0.010, 0.009), (0.040, 0.032, 0.026))
HOLLY = ((0.56, 0.48, 0.33), (0.72, 0.64, 0.47))
PADAUK = ((0.26, 0.045, 0.018), (0.55, 0.15, 0.055))
HARE = ((0.15, 0.145, 0.135), (0.31, 0.30, 0.28))
BOX = ((0.62, 0.47, 0.25), (0.76, 0.62, 0.38))

def _n(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items(): setattr(n, k, v)
    return n

def _math(nt, op, a, b=None, clamp=False):
    m = _n(nt, 'ShaderNodeMath', operation=op); m.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: nt.links.new(v, m.inputs[i])
    return m.outputs[0]

def wood_mat(name, cols, axis='X', ring=2.4, distort=7.0, rough=0.34, coat=0.42, fiddle=0.0,
             quartered=False, image=None, iscale=0.25, overlay=None, string=None, pores=0.22, local=False):
    """Lacquered wood veneer. Grain runs along `axis`; per-piece variation from Random Per Island
    (each square is its own island) or Object Info random (each inlay is its own object)."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
    rnd = (nt.nodes.new('ShaderNodeObjectInfo').outputs['Random'] if local
           else nt.nodes.new('ShaderNodeNewGeometry').outputs['Random Per Island'])
    off = _n(nt, 'ShaderNodeCombineXYZ');
    nt.links.new(_math(nt, 'MULTIPLY', rnd, 37.0), off.inputs[0]); nt.links.new(_math(nt, 'MULTIPLY', rnd, 23.0), off.inputs[1])
    gv = vec
    if quartered:   # four-way quartered: grain points to the centre in each triangle
        sp = _n(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(vec, sp.inputs[0])
        ax, ay = _math(nt, 'ABSOLUTE', sp.outputs[0]), _math(nt, 'ABSOLUTE', sp.outputs[1])
        g = _math(nt, 'GREATER_THAN', ax, ay)
        ng = _math(nt, 'SUBTRACT', 1.0, g)
        s = _math(nt, 'ADD', _math(nt, 'MULTIPLY', ay, g), _math(nt, 'MULTIPLY', ax, ng))   # across grain
        t = _math(nt, 'ADD', _math(nt, 'MULTIPLY', ax, g), _math(nt, 'MULTIPLY', ay, ng))   # along grain
        cb = _n(nt, 'ShaderNodeCombineXYZ'); nt.links.new(t, cb.inputs[0]); nt.links.new(s, cb.inputs[1])
        gv = cb.outputs[0]
    va = _n(nt, 'ShaderNodeVectorMath', operation='ADD'); nt.links.new(gv, va.inputs[0]); nt.links.new(off.outputs[0], va.inputs[1])
    mp = _n(nt, 'ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = {'X': (0, 0, 0), 'Y': (0, 0, math.pi / 2), 'Z': (0, math.pi / 2, 0)}[axis]
    nt.links.new(va.outputs[0], mp.inputs['Vector'])
    gvec = mp.outputs[0]
    # figure: long streaky noise along the grain (flat-sawn veneer), plus a few soft growth rings
    stretch = _n(nt, 'ShaderNodeMapping'); stretch.inputs['Scale'].default_value = (0.35, ring * 3.0, ring * 3.0)
    nt.links.new(gvec, stretch.inputs['Vector'])
    fig = noise(nt, stretch.outputs[0], 1.0, 8, 0.62, 0.35)
    w = _n(nt, 'ShaderNodeTexWave', wave_type='RINGS', rings_direction='Z')
    w.inputs['Scale'].default_value = ring * 0.8; w.inputs['Distortion'].default_value = distort
    w.inputs['Detail'].default_value = 3.0
    rs = _n(nt, 'ShaderNodeMapping'); rs.inputs['Scale'].default_value = (0.08, 1.0, 1.0)
    nt.links.new(gvec, rs.inputs['Vector']); nt.links.new(rs.outputs[0], w.inputs['Vector'])
    fac = _math(nt, 'ADD', _math(nt, 'MULTIPLY', fig.outputs['Fac'], 0.75), _math(nt, 'MULTIPLY', w.outputs['Fac'], 0.25))
    fr = _n(nt, 'ShaderNodeMapRange'); fr.inputs['From Min'].default_value = 0.30; fr.inputs['From Max'].default_value = 0.70
    nt.links.new(fac, fr.inputs['Value'])
    r = ramp(nt, [(0.0, cols[0]), (0.55, tuple((a + b) / 2 for a, b in zip(*cols))), (1.0, cols[1])])
    nt.links.new(fr.outputs['Result'], r.inputs['Fac'])
    col = r.outputs['Color']
    # pores: fine streaks along the grain
    ps = _n(nt, 'ShaderNodeMapping'); ps.inputs['Scale'].default_value = (6.0, 260.0, 260.0)
    nt.links.new(gvec, ps.inputs['Vector'])
    pn = noise(nt, ps.outputs[0], 1.0, 3, 0.6)
    pr = ramp(nt, [(0.45, (1, 1, 1)), (0.75, (0.55, 0.50, 0.45))])
    nt.links.new(pn.outputs['Fac'], pr.inputs['Fac'])
    col = mix(nt, pores, col, pr.outputs['Color'], 'MULTIPLY')
    if fiddle:   # fiddleback: ripples across the grain that flash with the light
        fs = _n(nt, 'ShaderNodeMapping'); fs.inputs['Scale'].default_value = (1.0, 0.05, 1.0)
        nt.links.new(gvec, fs.inputs['Vector'])
        fw = _n(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
        fw.inputs['Scale'].default_value = 9.0; fw.inputs['Distortion'].default_value = 1.5
        nt.links.new(fs.outputs[0], fw.inputs['Vector'])
        col = mix(nt, fiddle, col, fw.outputs['Color'], 'SOFT_LIGHT')
    if image:
        ic = image_color(nt, va.outputs[0], image, iscale, 0.0, 0.5, 'MIRROR')
        hs = _n(nt, 'ShaderNodeHueSaturation'); nt.links.new(ic, hs.inputs['Color'])
        hs.inputs['Value'].default_value = 0.62; hs.inputs['Saturation'].default_value = 1.1
        col = mix(nt, pores * 0.6, hs.outputs['Color'], pr.outputs['Color'], 'MULTIPLY')
    # per-piece tone
    hv = _n(nt, 'ShaderNodeHueSaturation'); nt.links.new(col, hv.inputs['Color'])
    nt.links.new(_math(nt, 'ADD', _math(nt, 'MULTIPLY', rnd, 0.22), 0.89), hv.inputs['Value'])
    col = hv.outputs['Color']
    if overlay:   # marquetry picture in veneer colours (+alpha), mapped in object space
        img_path, half, cx, cy = overlay
        om = _n(nt, 'ShaderNodeMapping'); om.inputs['Scale'].default_value = (1 / (2 * half), 1 / (2 * half), 1)
        om.inputs['Location'].default_value = (0.5 - cx / (2 * half), 0.5 - cy / (2 * half), 0)
        nt.links.new(vec, om.inputs['Vector'])
        it = nt.nodes.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(img_path, check_existing=True)
        it.extension = 'CLIP'; it.interpolation = 'Cubic'
        nt.links.new(om.outputs[0], it.inputs['Vector'])
        gr = _math(nt, 'ADD', _math(nt, 'MULTIPLY', fr.outputs['Result'], 0.35), 0.80)
        gc = _n(nt, 'ShaderNodeCombineXYZ')
        for i in range(3): nt.links.new(gr, gc.inputs[i])
        inl = mix(nt, 1.0, it.outputs['Color'], gc.outputs[0], 'MULTIPLY')
        inl = mix(nt, pores * 0.5, inl, pr.outputs['Color'], 'MULTIPLY')
        col = mix(nt, it.outputs['Alpha'], col, inl)
    if string:   # stringing: thin lines of another veneer inset from the square's edge (local coords)
        sp = _n(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(vec, sp.inputs[0])
        e = _math(nt, 'MAXIMUM', _math(nt, 'ABSOLUTE', sp.outputs[0]), _math(nt, 'ABSOLUTE', sp.outputs[1]))
        for pos, width, c in string:
            band = _math(nt, 'COMPARE', e, pos); band.node.inputs[2].default_value = width / 2
            col = mix(nt, band, col, c)
    nt.links.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = 0.09
    p.inputs['Coat IOR'].default_value = 1.52
    nt.links.new(bump(nt, pn.outputs['Fac'], 0.05, 0.004), p.inputs['Normal'])
    return m

def chequer_mat(name, size=0.09):
    """Ebony/holly chequer banding (two rows of alternating squares)."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ck = _n(nt, 'ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 1 / size
    ck.inputs['Color1'].default_value = (*HOLLY[1], 1); ck.inputs['Color2'].default_value = (*EBONY[0], 1)
    nt.links.new(tc.outputs['Object'], ck.inputs['Vector'])
    nt.links.new(ck.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.3; p.inputs['Coat Weight'].default_value = 0.75; p.inputs['Coat Roughness'].default_value = 0.06
    return m

ROSE = (os.path.join(CT, 'rose-veneers.png'), 3.0, 0.0, 0.0)
TEX = CT   # image_color() loads from TEX
MAT.update({
    'jade': wood_mat('walnut_x', WALNUT, 'X'),
    'walnut_y': wood_mat('walnut_y', WALNUT, 'Y'),
    'walnut_z': wood_mat('walnut_z', WALNUT, 'Z', ring=9.0),
    'field_x': wood_mat('field_x', WALNUT, 'X', overlay=ROSE),
    'field_y': wood_mat('field_y', WALNUT, 'Y', overlay=ROSE),
    'jade_deep': wood_mat('ebony', EBONY, 'X', ring=14.0, rough=0.25, pores=0.15),
    'holly': wood_mat('holly', HOLLY, 'X', ring=4.0, distort=1.5, pores=0.12),
    'chequer': chequer_mat('chequer'),
    'porcelain': wood_mat('boxwood', BOX, 'X', ring=3.0, distort=1.0, rough=0.38, coat=0.35, pores=0.10, local=True),
    'tw': wood_mat('padauk_q', PADAUK, 'X', ring=10.0, distort=1.2, quartered=True, local=True,
                   string=[(0.405, 0.022, HOLLY[1])]),
    'dw': wood_mat('burl', WALNUT, 'X', image='burl.jpg', iscale=0.30, local=True,
                   string=[(0.395, 0.030, EBONY[0]), (0.420, 0.014, HOLLY[1])]),
    'tl': wood_mat('ebony_tl', EBONY, 'X', ring=16.0, rough=0.22, pores=0.12, local=True,
                   string=[(0.40, 0.016, HOLLY[1]), (0.35, 0.016, HOLLY[1])]),
    'dl': wood_mat('harewood', HARE, 'Y', ring=5.0, distort=1.0, fiddle=0.0, pores=0.10, local=True),
    'corner_top': wood_mat('corner_top', WALNUT, 'X', image='burl.jpg', iscale=0.35, local=True,
                           overlay=(os.path.join(CT, 'star-veneers.png'), 0.62 * 1.0, 0.0, 0.0)),
})
_enamel = None
def enamel_material():
    m, nt, p = node_mat('ebony_fill')
    p.inputs['Base Color'].default_value = (0.014, 0.011, 0.009, 1)
    p.inputs['Roughness'].default_value = 0.34
    return m

def cbox(name, cx, cy, hx, hy, z0, z1, mat, bevel=0.02, segs=2):
    """Box built around its own origin (so object-space textures are centred on it)."""
    bm = bmesh.new(); add_box(bm, -hx, -hy, z0, hx, hy, z1)
    ob = new_obj(name, bm, mat, bevel, segs); ob.location = (cx, cy, 0)
    return ob

def build_board(coll=None, skip=()):
    obs = []
    inner = HALF + LIP
    obs.append(box_obj('plinth', (-OUTER - 0.12, -OUTER - 0.12, PLINTH_BOTTOM, OUTER + 0.12, OUTER + 0.12, SLAB_BOTTOM + 0.02), 'jade_deep', 0.05))
    obs.append(box_obj('slab', (-OUTER, -OUTER, SLAB_BOTTOM, OUTER, OUTER, -0.055 - WELL), 'jade', 0.04))
    for nm, b, mt in (('frame_s', (-OUTER, -OUTER, -0.2, OUTER, -inner, FRAME_TOP), 'jade'),
                      ('frame_n', (-OUTER, inner, -0.2, OUTER, OUTER, FRAME_TOP), 'jade'),
                      ('frame_w', (-OUTER, -inner, -0.2, -inner, inner, FRAME_TOP), 'walnut_y'),
                      ('frame_e', (inner, -inner, -0.2, OUTER, inner, FRAME_TOP), 'walnut_y')):
        obs.append(box_obj(nm, b, mt, 0.03, 3))
    # chequer banding on the lip around the field
    for nm, b in (('lip_s', (-inner, -inner, -0.2, inner, -HALF, -0.04)), ('lip_n', (-inner, HALF, -0.2, inner, inner, -0.04)),
                  ('lip_w', (-inner, -HALF, -0.2, -HALF, HALF, -0.04)), ('lip_e', (HALF, -HALF, -0.2, inner, HALF, -0.04))):
        obs.append(box_obj(nm, b, 'chequer', 0.006))
    # holly cock beads: inner and outer edge of the frame
    for k, (a, b) in enumerate(((inner, inner + 0.09), (OUTER - 0.09, OUTER))):
        for nm, bb in (('s', (-b, -b, FRAME_TOP - 0.05, b, -a, FRAME_TOP + 0.05)), ('n', (-b, a, FRAME_TOP - 0.05, b, b, FRAME_TOP + 0.05)),
                       ('w', (-b, -a, FRAME_TOP - 0.05, -a, a, FRAME_TOP + 0.05)), ('e', (a, -a, FRAME_TOP - 0.05, b, a, FRAME_TOP + 0.05))):
            obs.append(box_obj(f'bead{k}_{nm}', bb, 'holly', 0.035, 4))
    # 225 veneer squares, grain alternating (chequer parquetry)
    bma, bmb = bmesh.new(), bmesh.new()
    g = (1 - CELL) / 2
    for r in range(N):
        for c in range(N):
            if (c, r) in skip: continue
            x0 = -HALF + c + g; y0 = HALF - r - 1 + g
            add_box(bma if (c + r) % 2 == 0 else bmb, x0, y0, -0.2, x0 + CELL, y0 + CELL, 0.0)
    ca = new_obj('cells_a', bma, 'field_x', 0.012, 2); cb = new_obj('cells_b', bmb, 'field_y', 0.012, 2)
    for o in (ca, cb): o.location.z -= WELL; obs.append(o)
    bm = bmesh.new(); lw = 0.07
    for k in range(N + 1):
        t = -HALF + k
        add_box(bm, t - lw / 2, -HALF, -0.2, t + lw / 2, HALF, 0.0)
        add_box(bm, -HALF, t - lw / 2, -0.2, HALF, t + lw / 2, 0.0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    obs.append(new_obj('lattice', bm, 'holly', 0.012, 2))
    # carved acanthus frieze on each rail (displaced from Grok IMG_1002, tiled seamlessly)
    band = FRAME - 0.42
    run = 2 * (OUTER - CORNER) - 0.2
    mid = inner + FRAME / 2
    sides = {'s': lambda a, b: (-run / 2 + a, -mid - band / 2 + b), 'n': lambda a, b: (run / 2 - a, mid + band / 2 - b),
             'w': lambda a, b: (-mid - band / 2 + b, run / 2 - a), 'e': lambda a, b: (mid + band / 2 - b, -run / 2 + a)}
    for k, fn in sides.items():
        for o in relief_panels(k, fn, run, band):
            o.modifiers['displace'].strength = 0.16
            if k in 'we': o.data.materials[0] = MAT['walnut_y']
            obs.append(o)
    # corner blocks with a parquetry-star top
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (OUTER - CORNER / 2), sy * (OUTER - CORNER / 2)
            h = CORNER / 2
            obs.append(cbox('corner', cx, cy, h, h, -0.2, 0.50, 'walnut_z', 0.04, 3))
            obs.append(cbox('corner_edge', cx, cy, h - 0.08, h - 0.08, 0.48, 0.58, 'jade_deep', 0.02, 2))
            t = h - 0.16
            top = cbox('corner_t1', cx, cy, t, t, 0.56, 0.64, 'corner_top', 0.015, 2)
            obs.append(top)
    return obs

def glyph_inlay(kind, c, r):
    x, y = cell_center(c, r)
    h = CELL / 2
    return [cbox('inlay_' + kind, x, y, h, h, -0.2, 0.0, kind.lower(), 0.012, 2)]

def star_obj(c, r):
    # H8: a plain walnut square carrying the heart of the compass rose (the overlay lives in field_x)
    x, y = cell_center(c, r); h = CELL / 2
    bm = bmesh.new(); add_box(bm, x - h, y - h, -0.2, x + h, y + h, 0.0)
    return [new_obj('inlay_start', bm, 'field_x', 0.012, 2)]

# ------------------------------------------------------------- rack
def _acanthus_strip(name, length, height, reps, strength, mat):
    """Displaced acanthus plane in local xy (x along the strip, y up the strip), z = relief height."""
    global _relief_tex
    if _relief_tex is None:
        relief_panels('n', lambda a, b: (a, b), 1.0, 0.2)[0].hide_render = True   # loads the texture
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    nx, ny = int(reps * 220), 90
    vs = [[bm.verts.new((-length / 2 + length * i / nx, height * j / ny, 0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for lp, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[uv].uv = (reps * (i + du) / nx, (j + dv) / ny)
    ob = new_obj(name, bm, mat)
    d = ob.modifiers.new('displace', 'DISPLACE'); d.texture = _relief_tex; d.texture_coords = 'UV'
    d.direction = 'Z'; d.mid_level = 0.0; d.strength = strength
    return ob

def spindle(name, cx, cy, z0, height, rmax, mat='walnut_z'):
    pr = _json.load(open(os.path.join(CT, 'spindle-profile.json')))
    rs = pr['radius_px']; k = rmax / pr['max_radius_px']; n = len(rs)
    bm = bmesh.new(); seg = 40; rings = []
    for i, rp in enumerate(reversed(rs)):          # bottom first
        z = z0 + height * i / (n - 1); rr = max(0.02, rp * k)
        rings.append([bm.verts.new((cx + rr * math.cos(2 * math.pi * s / seg), cy + rr * math.sin(2 * math.pi * s / seg), z)) for s in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for s in range(seg):
            bm.faces.new((a[s], a[(s + 1) % seg], b[(s + 1) % seg], b[s]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, mat, 0.0, 2)

def build_rack():
    parts = {}
    hl = RACK_LEN / 2
    parts['base'] = box_obj('rack_base', (-hl - END_W, -0.95, 0, hl + END_W, 0.95, BASE_H), 'jade', 0.04, 3)
    back = [box_obj('rack_back', (-hl, 0.42, BASE_H - 0.02, hl, 0.82, 1.90), 'jade', 0.03, 3),
            box_obj('rack_crest', (-hl - 0.04, 0.36, 1.88, hl + 0.04, 0.88, 2.00), 'jade', 0.03, 3),
            box_obj('rack_crest_bead', (-hl, 0.37, 1.93, hl, 0.40, 1.96), 'holly', 0.008, 2)]
    a = _acanthus_strip('rack_acanthus', 2 * hl - 0.2, 0.95, 4, 0.10, 'jade')
    a.rotation_euler = (math.radians(90), 0, 0); a.location = (0, 0.42, 0.82)
    back.append(a)
    back.append(box_obj('rack_back_string', (-hl + 0.05, 0.405, 0.70, hl - 0.05, 0.43, 0.74), 'holly', 0.006))
    back.append(box_obj('rack_back_string2', (-hl + 0.05, 0.405, 1.80, hl - 0.05, 0.43, 1.84), 'holly', 0.006))
    parts['back'] = back
    ends = []
    for s in (-1, 1):
        x0, x1 = sorted((s * hl, s * (hl + END_W)))
        cx = (x0 + x1) / 2
        ends.append(box_obj('end', (x0, -0.95, 0, x1, 0.95, 0.80), 'jade', 0.04, 3))
        ends.append(box_obj('end_cap', (x0 + 0.06, -0.85, 0.78, x1 - 0.06, 0.85, 0.90), 'jade', 0.03, 3))
        ends.append(box_obj('end_string', (x0 + 0.12, -0.80, 0.895, x1 - 0.12, -0.70, 0.905), 'chequer', 0.002))
        # burl panel on the end block's front face: built flat, stood up (local x/y become x/z)
        ends.append(cbox('end_panel', 0, 0, (x1 - x0) / 2 - 0.14, 0.27, -0.015, 0.0, 'dw', 0.004))
        ends[-1].rotation_euler = (math.radians(90), 0, 0); ends[-1].location = (cx, -0.95, 0.39)
        ends.append(spindle('spindle', cx, 0.10, 0.90, 1.30, 0.27))
    parts['ends'] = ends
    ledge = [box_obj('rack_ledge', (-hl, -0.95, 0, hl, -0.55, 0.50), 'jade', 0.03, 3),
             box_obj('ledge_band', (-hl + 0.08, -0.84, 0.49, hl - 0.08, -0.66, 0.506), 'chequer', 0.004),
             box_obj('ledge_bead', (-hl, -0.985, 0.03, hl, -0.93, 0.10), 'jade_deep', 0.02, 3)]
    parts['ledge'] = ledge
    return parts
