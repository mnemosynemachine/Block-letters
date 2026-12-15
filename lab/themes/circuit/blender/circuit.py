"""Tile & Error rendering lab: the Circuit board theme.

Runs the shared Jade 005 pipeline (lab/jade-001/blender/scene.py: cameras, pockets, registration,
engraved tiles, s4_* passes, grid clearance check) unchanged, and swaps in Circuit's own board,
bonus squares, centre chip, rack and materials. Nothing in lab/jade-001 is edited: this script
executes scene.py's definitions, overrides a handful of functions in that namespace, then runs
scene.py's pass dispatcher.

    python blender/circuit.py <pass> <out_dir> --width 1792 --samples 40 [--tile-style smoke|frost]

(The 005 flags --exp5 --pockets --frame 1.5 --elev 60 --theme circuit are added automatically.)

Materials: matte black anodised aluminium body, clear-coated carbon-fibre frame with diamond-cut
aluminium edges and a fine cool-white edge light, a gold-on-green PCB trace border (Grok IMG_1041
relief), milled heat-sink corners (Grok IMG_1153), a stepped chip die in the centre (Grok IMG_1159),
edge-lit acrylic bonus squares (TW red, DW violet, TL cyan: Grok's flat swatches as light colours)
and real PCB for DL (Grok IMG_1040). Bonus squares carry no text: engraved bars mean a word bonus,
square pads a letter bonus, and the count is the multiplier.
"""
import math, os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
JADE = os.path.join(ROOT, 'lab', 'jade-001', 'blender', 'scene.py')
TEXC = os.path.abspath(os.path.join(HERE, '..', 'textures'))

argv = sys.argv[1:]
for flag, val in (('--exp5', None), ('--pockets', None), ('--frame', '1.5'), ('--elev', '60'), ('--theme', 'circuit')):
    if flag not in argv:
        argv += [flag] + ([val] if val else [])
TILE_STYLE = argv[argv.index('--tile-style') + 1] if '--tile-style' in argv else 'frost'
sys.argv = [JADE] + argv

src = open(JADE).read()
cut = src.index("\nif PASS == 'board':")
G = {'__file__': JADE, '__name__': '__jade_scene__'}
exec(compile(src[:cut], JADE, 'exec'), G)
globals().update({k: v for k, v in G.items() if not k.startswith('__')})
GLOW = json.load(open(os.path.join(TEXC, 'glow-colours.json')))

# ------------------------------------------------------------------ materials
def tex(nt, name, vec, scale=(1, 1, 1), noncolor=False, ext='REPEAT', loc=(0, 0, 0), rot=0.0):
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale; mp.inputs['Location'].default_value = loc
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    nt.links.new(vec, mp.inputs['Vector'])
    it = nt.nodes.new('ShaderNodeTexImage')
    it.image = bpy.data.images.load(os.path.join(TEXC, name), check_existing=True)
    if noncolor:
        it.image.colorspace_settings.name = 'Non-Color'
    it.extension = ext
    nt.links.new(mp.outputs['Vector'], it.inputs['Vector'])
    return it

def maprange(nt, val, a, b, lo, hi, smooth=True):
    m = nt.nodes.new('ShaderNodeMapRange')
    if smooth: m.interpolation_type = 'SMOOTHSTEP'
    m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b
    m.inputs['To Min'].default_value = lo; m.inputs['To Max'].default_value = hi
    nt.links.new(val, m.inputs['Value'])
    return m.outputs['Result']

def brushed(nt, p, base_rough, amount=0.06, along='X'):
    """Fine directional brushing: noise stretched along one axis drives roughness and a tiny bump."""
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (3, 260, 3) if along == 'X' else (260, 3, 3)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.0; n.inputs['Detail'].default_value = 4
    nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    nt.links.new(maprange(nt, n.outputs['Fac'], 0.3, 0.7, base_rough - amount, base_rough + amount, False), p.inputs['Roughness'])
    nt.links.new(bump(nt, n.outputs['Fac'], 0.05, 0.002), p.inputs['Normal'])

def anodised_material(name='anodised', tone=0.018, rough=0.34, spec=0.32):
    m, nt, p = node_mat(name)
    p.inputs['Base Color'].default_value = (tone, tone, tone * 1.08, 1)
    p.inputs['Specular IOR Level'].default_value = spec
    brushed(nt, p, rough, 0.05)
    return m

def metal_material(name, tone, rough, along='X'):
    m, nt, p = node_mat(name)
    p.inputs['Base Color'].default_value = (*tone, 1)
    p.inputs['Metallic'].default_value = 1.0
    brushed(nt, p, rough, 0.04, along)
    return m

def carbon_material():
    m, nt, p = node_mat('carbon')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    it = tex(nt, 'carbon.jpg', tc.outputs['Object'], (1 / 5.0, 1 / 5.0, 1 / 5.0))
    r = ramp(nt, [(0.07, (0.004, 0.004, 0.005)), (0.15, (0.10, 0.10, 0.11))])
    nt.links.new(it.outputs['Color'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.30
    p.inputs['Coat Weight'].default_value = 1.0; p.inputs['Coat Roughness'].default_value = 0.035; p.inputs['Coat IOR'].default_value = 1.52
    nt.links.new(bump(nt, it.outputs['Color'], 0.25, 0.004), p.inputs['Normal'])
    return m

def pcb_material(name='pcb', scale=0.5, dark=0.55):
    """Green solder mask over ENIG gold copper (Grok IMG_1040): the copper mask makes the traces
    metallic, smoother and very slightly raised under the mask."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    col = tex(nt, 'pcb.jpg', tc.outputs['Object'], (scale, scale, scale))
    cu = tex(nt, 'pcb-copper.png', tc.outputs['Object'], (scale, scale, scale), True)
    green = mix(nt, 1.0, col.outputs['Color'], (0.04, 0.34, 0.11), 'MULTIPLY')
    gold = (0.92, 0.68, 0.32)
    nt.links.new(mix(nt, maprange(nt, cu.outputs['Color'], 0.35, 0.9, 0.0, 1.0), green, gold), p.inputs['Base Color'])
    nt.links.new(cu.outputs['Color'], p.inputs['Metallic'])
    nt.links.new(maprange(nt, cu.outputs['Color'], 0, 1, 0.38, 0.22), p.inputs['Roughness'])
    nt.links.new(maprange(nt, cu.outputs['Color'], 0, 1, 0.7, 0.15), p.inputs['Coat Weight'])
    p.inputs['Coat Roughness'].default_value = 0.12
    nt.links.new(bump(nt, cu.outputs['Color'], 0.35, 0.003), p.inputs['Normal'])
    return m

def height_material(name, stops, metal_from=0.5, rough=(0.36, 0.18), emit=None):
    """Colour and finish from the relief's own height attribute 'h' (0 = floor, 1 = top): the
    milled tops are diamond-cut bright metal, the floors keep the black anodised finish."""
    m, nt, p = node_mat(name)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'h'; at.attribute_type = 'GEOMETRY'
    r = ramp(nt, stops)
    nt.links.new(at.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    nt.links.new(maprange(nt, at.outputs['Fac'], metal_from - 0.12, metal_from + 0.05, 0.0, 1.0), p.inputs['Metallic'])
    nt.links.new(maprange(nt, at.outputs['Fac'], metal_from - 0.12, metal_from + 0.05, rough[0], rough[1]), p.inputs['Roughness'])
    return m

def trace_band_material():
    """PCB border: dark green solder-mask floor, ENIG gold on the raised traces and pads."""
    m, nt, p = node_mat('trace_band')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'h'; at.attribute_type = 'GEOMETRY'
    tc = nt.nodes.new('ShaderNodeTexCoord')
    col = tex(nt, 'pcb.jpg', tc.outputs['Object'], (0.9, 0.9, 0.9))
    green = mix(nt, 1.0, col.outputs['Color'], (0.10, 0.30, 0.15), 'MULTIPLY')
    k = maprange(nt, at.outputs['Fac'], 0.60, 0.70, 0.0, 1.0)
    gold = (0.93, 0.69, 0.33)
    nt.links.new(mix(nt, k, green, gold), p.inputs['Base Color'])
    nt.links.new(k, p.inputs['Metallic'])
    nt.links.new(maprange(nt, at.outputs['Fac'], 0.60, 0.70, 0.34, 0.2), p.inputs['Roughness'])
    nt.links.new(maprange(nt, at.outputs['Fac'], 0.60, 0.70, 0.8, 0.0), p.inputs['Coat Weight'])
    p.inputs['Coat Roughness'].default_value = 0.1
    return m

def glow_material(kind, base=0.14, etch=1.6):
    """Edge-lit acrylic light panel. The engraved motif scatters the edge light, so it glows brighter
    than the plain panel; the polished top keeps a clear reflection of the studio."""
    c = GLOW[kind]
    m, nt, p = node_mat('glow_' + kind)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mk = tex(nt, f'motif-{kind}.png', tc.outputs['Generated'], noncolor=True, ext='EXTEND')
    # edge-lit falloff: slightly brighter towards the lit edges
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    def edge(sock):
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'SUBTRACT'; a.inputs[0].default_value = 0.5
        nt.links.new(sock, a.inputs[1])
        b = nt.nodes.new('ShaderNodeMath'); b.operation = 'ABSOLUTE'; nt.links.new(a.outputs[0], b.inputs[0])
        return b.outputs[0]
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
    nt.links.new(edge(sep.outputs['X']), mx.inputs[0]); nt.links.new(edge(sep.outputs['Y']), mx.inputs[1])
    ef = maprange(nt, mx.outputs[0], 0.25, 0.5, 0.0, 0.6)
    s1 = nt.nodes.new('ShaderNodeMath'); s1.operation = 'MULTIPLY_ADD'
    nt.links.new(mk.outputs['Color'], s1.inputs[0]); s1.inputs[1].default_value = etch; s1.inputs[2].default_value = base
    s2 = nt.nodes.new('ShaderNodeMath'); s2.operation = 'MULTIPLY_ADD'
    nt.links.new(ef, s2.inputs[0]); s2.inputs[1].default_value = base; nt.links.new(s1.outputs[0], s2.inputs[2])
    nt.links.new(s2.outputs[0], p.inputs['Emission Strength'])
    p.inputs['Emission Color'].default_value = (*c, 1)
    p.inputs['Base Color'].default_value = (c[0] * 0.12, c[1] * 0.12, c[2] * 0.12, 1)
    p.inputs['Roughness'].default_value = 0.25
    p.inputs['Coat Weight'].default_value = 0.12; p.inputs['Coat Roughness'].default_value = 0.03
    return m

def emissive(name, col, strength):
    m, nt, p = node_mat(name)
    p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Emission Color'].default_value = (*col, 1); p.inputs['Emission Strength'].default_value = strength
    p.inputs['Roughness'].default_value = 0.3
    return m

def cell_material():
    """Black anodised squares, laser-etched with a fine circuit that fades out from the centre chip."""
    m, nt, p = node_mat('anod_cell')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    cu = tex(nt, 'pcb-copper.png', tc.outputs['Object'], (1 / 3.2, 1 / 3.2, 1 / 3.2), True)
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0])
    cx = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sx.outputs['X'], cx.inputs['X']); nt.links.new(sx.outputs['Y'], cx.inputs['Y'])
    nt.links.new(cx.outputs[0], ln.inputs[0])
    fade = maprange(nt, ln.outputs['Value'], 2.0, 7.2, 1.0, 0.0)
    k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'
    nt.links.new(cu.outputs['Color'], k.inputs[0]); nt.links.new(fade, k.inputs[1])
    nt.links.new(mix(nt, k.outputs[0], (0.010, 0.010, 0.012), (0.075, 0.08, 0.085)), p.inputs['Base Color'])
    nt.links.new(maprange(nt, k.outputs[0], 0, 1, 0.38, 0.62, False), p.inputs['Roughness'])
    p.inputs['Specular IOR Level'].default_value = 0.35
    return m

def tile_material(style):
    m, nt, p = node_mat('acrylic_' + style)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    it = tex(nt, 'acrylic.jpg', tc.outputs['Object'], (1.2, 1.2, 1.2))
    if style == 'smoke':   # smoked frosted acrylic, like a premium backlit keycap
        nt.links.new(mix(nt, 1.0, it.outputs['Color'], (0.060, 0.064, 0.072), 'MULTIPLY'), p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = 0.42
        p.inputs['Subsurface Weight'].default_value = 0.35; p.inputs['Subsurface Radius'].default_value = (0.5, 0.55, 0.6)
        p.inputs['Subsurface Scale'].default_value = 0.04
        p.inputs['Coat Weight'].default_value = 0.6; p.inputs['Coat Roughness'].default_value = 0.22
    else:                  # white frosted acrylic, faintly lit from inside
        nt.links.new(mix(nt, 1.0, it.outputs['Color'], (0.93, 0.95, 0.97), 'MULTIPLY'), p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = 0.48
        p.inputs['Subsurface Weight'].default_value = 0.55; p.inputs['Subsurface Radius'].default_value = (0.7, 0.8, 0.95)
        p.inputs['Subsurface Scale'].default_value = 0.05
        p.inputs['Coat Weight'].default_value = 0.5; p.inputs['Coat Roughness'].default_value = 0.25
        p.inputs['Emission Color'].default_value = (0.85, 0.93, 1.0, 1); p.inputs['Emission Strength'].default_value = 0.12
    nt.links.new(bump(nt, it.outputs['Color'], 0.08, 0.003), p.inputs['Normal'])
    return m

def enamel_material():
    if TILE_STYLE == 'smoke':   # backlit letter: light shining up through the cut
        return emissive('letter_light', (0.86, 0.95, 1.0), 5.0)
    m, nt, p = node_mat('enamel')
    p.inputs['Base Color'].default_value = (0.012, 0.014, 0.018, 1)
    p.inputs['Roughness'].default_value = 0.35
    return m

MAT.update({
    'jade': anodised_material(),
    'jade_deep': anodised_material('anodised_deep', 0.012, 0.4),
    'rack': anodised_material('anodised_rack', 0.006, 0.42, 0.16),
    'cell': cell_material(),
    'lattice': metal_material('gunmetal', (0.20, 0.205, 0.215), 0.26),
    'carbon': carbon_material(),
    'alu': metal_material('diamond_cut', (0.86, 0.86, 0.88), 0.14),
    'pcb': pcb_material(),
    'band': trace_band_material(),
    'heatsink': height_material('heatsink', [(0.45, (0.012, 0.012, 0.014)), (0.62, (0.82, 0.82, 0.84))], 0.55, (0.36, 0.14)),
    'chip': height_material('chip', [(0.12, (0.015, 0.015, 0.017)), (0.30, (0.78, 0.78, 0.80)), (0.86, (0.80, 0.80, 0.82)), (0.93, (0.92, 0.70, 0.34))], 0.22, (0.4, 0.15)),
    'slots': height_material('rack_slots', [(0.30, (0.016, 0.016, 0.018)), (0.55, (0.70, 0.70, 0.72))], 0.45, (0.36, 0.18)),
    'edge_light': emissive('edge_light', (0.78, 0.90, 1.0), 9.0),
    'led': emissive('led', (0.80, 0.92, 1.0), 14.0),
    'gold': gold_material(),
    'spondylus': glow_material('TW'), 'abalone': glow_material('DW'), 'obsidian': glow_material('TL'), 'turquoise': MAT['jade'],
    'porcelain': tile_material(TILE_STYLE),
})

# ------------------------------------------------------------------ height-map reliefs
def _sample(a, u, v):
    """Bilinear sample of image array a (row 0 = top) at u, v in [0, 1] (v = 1 is the top)."""
    H, W = a.shape
    x = np.clip(u, 0, 1) * (W - 1); y = (1 - np.clip(v, 0, 1)) * (H - 1)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    x1 = np.minimum(x0 + 1, W - 1); y1 = np.minimum(y0 + 1, H - 1)
    fx, fy = x - x0, y - y0
    return (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy

def relief_grid(name, img, origin, U, V, depth, mat, nu, nv, repeat=1, base=0.03, rim=0.0):
    """A closed solid whose top is a dense grid displaced by a height map along U x V.
    origin: corner of the plate; U, V: edge vectors; the map repeats `repeat` times along U.
    The height (0..1) is stored as attribute 'h' for height_material()."""
    from PIL import Image
    a = np.asarray(Image.open(os.path.join(TEXC, img)).convert('L'), np.float32) / 255.0
    O, U, V = np.array(origin, float), np.array(U, float), np.array(V, float)
    N = np.cross(U, V); N /= np.linalg.norm(N)
    uu, vv = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    h = _sample(a, (uu * repeat) % 1.0 if repeat > 1 else uu, vv)
    if rim:   # ease the outermost rim down to the floor so plates meet their frame cleanly
        e = np.minimum.reduce([uu * np.linalg.norm(U), (1 - uu) * np.linalg.norm(U), vv * np.linalg.norm(V), (1 - vv) * np.linalg.norm(V)])
        h = h * np.clip(e / rim, 0, 1)
    P = O + uu[..., None] * U + vv[..., None] * V + (h * depth)[..., None] * N
    verts = P.reshape(-1, 3)
    idx = np.arange((nu + 1) * (nv + 1)).reshape(nv + 1, nu + 1)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4).tolist()
    ring = list(idx[0, :-1]) + list(idx[:-1, -1]) + list(idx[-1, :0:-1]) + list(idx[:0:-1, 0])
    nb = len(verts)
    bot = verts[ring] - N * base
    verts = np.vstack([verts, bot])
    L = len(ring)
    for k in range(L):
        faces.append([nb + k, nb + (k + 1) % L, ring[(k + 1) % L], ring[k]])
    faces.append(list(range(nb + L - 1, nb - 1, -1)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces)
    me.validate(); me.update()
    hv = np.concatenate([h.ravel(), np.zeros(L)]).astype(np.float32)
    at = me.attributes.new('h', 'FLOAT', 'POINT'); at.data.foreach_set('value', hv)
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    me.materials.append(MAT[mat] if isinstance(mat, str) else mat)
    return ob

def rotz(v, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (c * v[0] - s * v[1], s * v[0] + c * v[1], v[2])

# ------------------------------------------------------------------ board
def build_board(coll=None, skip=()):
    obs = []
    inner = HALF + LIP
    obs.append(box_obj('plinth', (-OUTER + 0.35, -OUTER + 0.35, PLINTH_BOTTOM, OUTER - 0.35, OUTER - 0.35, SLAB_BOTTOM + 0.02), 'jade_deep', 0.04))
    obs.append(box_obj('slab', (-OUTER, -OUTER, SLAB_BOTTOM, OUTER, OUTER, -0.055 - WELL), 'jade', 0.05))
    # carbon-fibre frame with diamond-cut aluminium edges
    for nm, b in (('frame_s', (-OUTER, -OUTER, -0.2, OUTER, -inner, FRAME_TOP)), ('frame_n', (-OUTER, inner, -0.2, OUTER, OUTER, FRAME_TOP)),
                  ('frame_w', (-OUTER, -inner, -0.2, -inner, inner, FRAME_TOP)), ('frame_e', (inner, -inner, -0.2, OUTER, inner, FRAME_TOP))):
        obs.append(box_obj(nm, b, 'carbon', 0.03, 3))
    for k, (o, w, z) in enumerate(((OUTER, 0.07, FRAME_TOP + 0.015), (inner + 0.07, 0.05, FRAME_TOP + 0.008))):
        for sgn in (-1, 1):
            obs.append(box_obj('bezel', (-o, sgn * o - (w if sgn > 0 else 0), -0.21, o, sgn * o + (0 if sgn > 0 else w), z), 'alu', 0.012, 2))
            obs.append(box_obj('bezel', (sgn * o - (w if sgn > 0 else 0), -o, -0.21, sgn * o + (0 if sgn > 0 else w), o, z), 'alu', 0.012, 2))
    # anodised lip with a fine cool-white edge light in a groove at its outer edge
    for nm, b in (('lip_s', (-inner, -inner, -0.2, inner, -HALF, -0.04)), ('lip_n', (-inner, HALF, -0.2, inner, inner, -0.04)),
                  ('lip_w', (-inner, -HALF, -0.2, -HALF, HALF, -0.04)), ('lip_e', (HALF, -HALF, -0.2, inner, HALF, -0.04))):
        obs.append(box_obj(nm, b, 'jade', 0.01, 2))
    g0, g1 = inner - 0.055, inner - 0.02
    bm = bmesh.new()
    add_box(bm, -g1, -g1, -0.08, g1, -g0, -0.036); add_box(bm, -g1, g0, -0.08, g1, g1, -0.036)
    add_box(bm, -g1, -g0, -0.08, -g0, g0, -0.036); add_box(bm, g0, -g0, -0.08, g1, g0, -0.036)
    obs.append(new_obj('edge_light', bm, 'edge_light'))
    # 225 squares (bonus squares are their own objects), sunk into pockets between a gunmetal lattice
    bm = bmesh.new(); g = (1 - CELL) / 2
    for r in range(N):
        for c in range(N):
            if (c, r) in skip:
                continue
            x0 = -HALF + c + g; y0 = HALF - r - 1 + g
            add_box(bm, x0, y0, -0.2, x0 + CELL, y0 + CELL, 0.0)
    cells = new_obj('cells', bm, 'cell', 0.012, 2); cells.location.z -= WELL; obs.append(cells)
    bm = bmesh.new(); lw = 0.07
    for k in range(N + 1):
        t = -HALF + k
        add_box(bm, t - lw / 2, -HALF, -0.2, t + lw / 2, HALF, 0.0)
        add_box(bm, -HALF, t - lw / 2, -0.2, HALF, t + lw / 2, 0.0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    obs.append(new_obj('lattice', bm, 'lattice', 0.01, 2))
    # PCB trace border (Grok IMG_1041, one period repeated) on each side, between aluminium rails
    bw = 0.62; run = 2 * (OUTER - CORNER) - 0.24; mid = inner + FRAME / 2
    per = bw * 453 / 298; reps = max(1, round(run / per))
    for k, ang in enumerate((0, 90, 180, 270)):
        o = rotz((-run / 2, -mid - bw / 2, FRAME_TOP + 0.004), ang)
        obs.append(relief_grid(f'band_{k}', 'trace-band-height.png', o, rotz((run, 0, 0), ang), rotz((0, bw, 0), ang),
                               0.035, 'band', int(run / 0.009), int(bw / 0.009), reps, 0.02))
        for dy in (-bw / 2 - 0.05, bw / 2 + 0.01):
            a = rotz((-run / 2, -mid + dy, 0), ang); b = rotz((run / 2, -mid + dy + 0.04, 0), ang)
            obs.append(box_obj('band_rail', (min(a[0], b[0]), min(a[1], b[1]), FRAME_TOP - 0.02, max(a[0], b[0]), max(a[1], b[1]), FRAME_TOP + 0.03), 'alu', 0.01, 2))
    # milled heat-sink corner blocks (Grok IMG_1153); the block is exactly the frame width, ending at the lip
    for sx, sy, ang in ((-1, -1, 0), (1, -1, 90), (1, 1, 180), (-1, 1, 270)):
        cx, cy = sx * (OUTER - CORNER / 2), sy * (OUTER - CORNER / 2); h = CORNER / 2
        obs.append(box_obj('corner', (cx - h, cy - h, -0.2, cx + h, cy + h, 0.50), 'jade', 0.03, 3))
        s = CORNER - 0.10
        o = np.array((cx, cy, 0.50)) + np.array(rotz((-s / 2, -s / 2, 0), ang))
        obs.append(relief_grid('corner_sink', 'heatsink-height.png', o, rotz((s, 0, 0), ang), rotz((0, s, 0), ang), 0.22, 'heatsink', 360, 360, 1, 0.02))
    if coll:
        for o in obs:
            for c in o.users_collection: c.objects.unlink(o)
            coll.objects.link(o)
    return obs

def glyph_inlay(kind, c, r):
    """Every bonus square is a full square of its own material. TW/DW/TL: edge-lit acrylic in Grok's
    red/violet/cyan with an engraved motif; DL: real gold-on-green PCB with two gold SMD pads."""
    x, y = cell_center(c, r); s = CELL
    if kind == 'DL':
        bm = bmesh.new(); add_box(bm, x - s / 2, y - s / 2, -0.2, x + s / 2, y + s / 2, -0.004)
        sq = new_obj('inlay_DL', bm, 'pcb', 0.012, 2)
        bm = bmesh.new()
        for dx in (-0.15, 0.15):
            add_box(bm, x + dx - 0.09, y - 0.17, -0.02, x + dx + 0.09, y + 0.17, 0.0)
        return [sq, new_obj('inlay_pad', bm, 'gold', 0.012, 2)]
    bm = bmesh.new(); add_box(bm, x - s / 2, y - s / 2, -0.2, x + s / 2, y + s / 2, 0.0)
    return [new_obj('inlay_' + kind, bm, {'TW': 'spondylus', 'DW': 'abalone', 'TL': 'obsidian'}[kind], 0.012, 2)]

def star_obj(c, r):
    """Centre square: a stepped chip die (Grok IMG_1159) milled from aluminium with a gold die top."""
    x, y = cell_center(c, r); s = CELL
    bm = bmesh.new(); add_box(bm, x - s / 2, y - s / 2, -0.2, x + s / 2, y + s / 2, -0.07)
    base = new_obj('star_base', bm, 'jade', 0.01, 2)
    q = s * 0.98
    chip = relief_grid('star_chip', 'chip-height.png', (x - q / 2, y - q / 2, -0.07), (q, 0, 0), (0, q, 0), 0.07, 'chip', 220, 220, 1, 0.02)
    return [base, chip]

# ------------------------------------------------------------------ rack
def build_rack():
    """Milled rack: black anodised body, a milled slot band on the backrest (Grok IMG_1044), and
    aluminium end posts with a vertical LED light (after Grok IMG_1045). Slots, lean and ledge are
    Jade 005's, so the registration and tile sprites are unchanged."""
    parts = {}; hl = RACK_LEN / 2; pw = 0.60
    parts['base'] = box_obj('rack_base', (-hl - pw, -0.95, 0, hl + pw, 0.95, BASE_H), 'rack', 0.04, 3)
    back = [box_obj('rack_back', (-hl, 0.42, BASE_H - 0.02, hl, 0.82, 1.98), 'rack', 0.04, 3)]
    bh = 0.46; per = bh * 184 / 280; reps = max(1, round(2 * hl / per))
    back.append(relief_grid('rack_slots', 'rack-slots-height.png', (-hl + 0.05, 0.42, 1.40), (2 * hl - 0.1, 0, 0), (0, 0, bh), 0.04,
                            'slots', int((2 * hl) / 0.008), int(bh / 0.008), reps, 0.01))
    back.append(box_obj('rack_back_cap', (-hl, 0.38, 1.94, hl, 0.86, 2.02), 'alu', 0.015, 2))
    parts['back'] = back
    ends = []
    for sgn in (-1, 1):
        x0, x1 = sorted((sgn * hl, sgn * (hl + pw))); cx = (x0 + x1) / 2
        ends.append(box_obj('post', (x0, -0.95, 0, x1, 0.95, 2.18), 'rack', 0.05, 3))
        ends.append(box_obj('post_cap', (x0 + 0.03, -0.92, 2.16, x1 - 0.03, 0.92, 2.24), 'alu', 0.02, 2))
        ends.append(box_obj('post_edge', (x0 + 0.04, -0.975, 0.10, x1 - 0.04, -0.94, 0.16), 'alu', 0.01, 2))
        bm = bmesh.new(); add_box(bm, cx - 0.045, -0.965, 0.42, cx + 0.045, -0.935, 1.86)
        ends.append(new_obj('post_led', bm, 'led', 0.01, 2))
        for zz in (0.27, 2.0):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.07, radius2=0.065, depth=0.03,
                                  matrix=Matrix.Translation((cx, -0.96, zz)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
            ends.append(new_obj('post_screw', bm, 'alu', 0.006, 2))
    parts['ends'] = ends
    ledge = [box_obj('rack_ledge', (-hl, -0.95, 0, hl, -0.55, 0.50), 'rack', 0.04, 3),
             box_obj('ledge_edge', (-hl + 0.02, -0.965, 0.40, hl - 0.02, -0.56, 0.52), 'alu', 0.015, 2)]
    bm = bmesh.new(); add_box(bm, -hl + 0.3, -0.958, 0.16, hl - 0.3, -0.94, 0.19)
    ledge.append(new_obj('ledge_light', bm, 'edge_light', 0.005, 2))
    parts['ledge'] = ledge
    return parts

_studio = studio
def studio(floor_z):
    fl = _studio(floor_z)
    # dark metal and carbon read by their reflections: restore a broad overhead sheen
    bpy.data.lights['sheen'].energy = 2600 * float(os.environ.get('CIRCUIT_SHEEN', '0.75'))
    return fl

_render = render
_saved = []
def render(path):
    """CIRCUIT_SAVE_BLEND=<file.blend>: save the fully built scene (textures packed) before the first render;
    CIRCUIT_SKIP_RENDER=1: save only, no render."""
    out = os.environ.get('CIRCUIT_SAVE_BLEND')
    if out and not _saved:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True, copy=True)
        _saved.append(out); print('SAVED', out)
    if os.environ.get('CIRCUIT_SKIP_RENDER') != '1':
        _render(path)

for name in ('render', 'build_board', 'glyph_inlay', 'star_obj', 'build_rack', 'enamel_material', 'studio'):
    G[name] = globals()[name]
G['_enamel'] = None
exec(compile(src[cut:], JADE, 'exec'), G)
