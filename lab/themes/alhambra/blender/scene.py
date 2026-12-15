"""Tile & Error rendering lab: ALHAMBRA theme (Moorish). Forked from lab/jade-001/blender/scene.py
(shared pipeline at commit 194d99f, i.e. Jade 005 + theme/Duet passes); the Jade code paths are kept, the Alhambra look is selected with
--alhambra (implies --exp5). Run from lab/themes/alhambra.

Original header follows.
Tile & Error rendering lab, experiment 001: Mesoamerican Jade.

Builds an original, fully procedural 3D model of the jade board, tiles,
bonus inlays and rack in Blender (bpy), renders them with Cycles, and writes
a registration JSON that maps every functional element (grid corners, cell
origins, tile anchors, rack slots, letter faces) to exact pixel coordinates.

Usage (bpy as a Python module, Blender 5.3):
    python scene.py <pass> <out_dir> [--view tilt|top|persp] [--width N] [--samples N]

Passes: board, inlays, tile, rack_back, rack_front, rack_tile, rack_hero
All geometry and materials are generated here; no third-party assets.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

# ---------------------------------------------------------------- arguments
args = sys.argv[1:]
PASS, OUT = args[0], args[1]
def opt(name, default):
    if name in args:
        return type(default)(args[args.index(name) + 1])
    return default
VIEW = opt('--view', 'tilt')
WIDTH = opt('--width', 2048)
SAMPLES = opt('--samples', 96)
TILT = opt('--tilt', 20.0)          # camera tilt from vertical, degrees
TEX = opt('--tex', '')              # folder of image textures (Grok swatches); '' = procedural
PANELS = opt('--panels', 2)          # relief panels per frame side
RACK2 = '--rack2' in args
ONLY = list(args[args.index('--only') + 1]) if '--only' in args else None   # subset of tiles to render, e.g. QWM_
ALH = '--alhambra' in args
if ALH and '--exp5' not in args: args.append('--exp5'); sys.argv.append('--exp5')
THEME = opt('--theme', 'jade')     # board theme (006+): jade, murano, ...
DUET = '--duet' in args            # game export for Duet: overhead ortho, 128 px per square, plain playing area
EXP5 = '--exp5' in args or DUET            # experiment 005: 002 jade + rack, every bonus a full stone square, sun-stone carving, wells
if EXP5 and '--exp4' not in args: args.append('--exp4'); sys.argv.append('--exp4')
SUN = opt('--sun', '')               # 005: greyscale height map carved into the centre of the playing surface
SUN_R = opt('--sun-r', 5.6)          # its radius in cells
SUN_D = opt('--sun-depth', 0.06)    # carving depth (tiles rest on the uncarved surface)
EXP4 = '--exp4' in args            # experiment 004: textless glyph inlays, low rack under the board, one camera
POST = args[args.index('--post') + 1] if '--post' in args else None   # Grok rack-post depth map (front elevation)            # experiment 003: pierced backrest and tall end posts
RELIEF = opt('--relief', '')
RTILE = '--relief-tile' in args      # height map is one seamless period: repeat it along each side
POCKETS = '--pockets' in args
LOOK2 = '--look2' in args            # reviewer pass: more contrast, emerald inclusions, crisper ivory tiles        # recessed bonus inlays with visible pocket walls        # experiment 002: greyscale height map for the carved frame panels
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------- dimensions
# 1 unit = one cell pitch (20 mm in the physical product).
N = 15
HALF = N / 2                 # 7.5: playing surface half extent
CELL = 0.96                  # cell stone size (0.04 incised joint)
LIP = 0.16                   # flat step between grid and frame
FRAME = float(sys.argv[sys.argv.index('--frame') + 1]) if '--frame' in sys.argv else 2.3   # carved frame width
OUTER = HALF + LIP + FRAME   # 9.96 outer half extent
CORNER = 2.7 * FRAME / 2.3    # architectural corner block scales with the frame
if '--exp4' in sys.argv:
    # 001-003 bug found 2026-12-14: CORNER > FRAME pushed each corner block (OUTER-CORNER) past the
    # lip and into the corner squares. From 004 the block is exactly the frame width, so it ends at the lip.
    CORNER = FRAME
KC = CORNER / 2.7
FRAME_TOP = 0.34
SLAB_BOTTOM = -1.25
PLINTH_BOTTOM = -1.45
TILE = 0.92                  # tile face size
TILE_T = 0.24                # tile thickness

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------------------------------------- materials
def node_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m, nt, bsdf

def ramp(nt, stops):
    r = nt.nodes.new('ShaderNodeValToRGB')
    els = r.color_ramp.elements
    while len(els) > len(stops):
        els.remove(els[-1])
    while len(els) < len(stops):
        els.new(0.5)
    for e, (pos, col) in zip(els, stops):
        e.position = pos
        e.color = (*col, 1.0)
    return r

def noise(nt, vec, scale, detail=6.0, rough=0.6, dist=0.0, w=None):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    n.inputs['Distortion'].default_value = dist
    if w is not None:
        n.noise_dimensions = '4D'
        n.inputs['W'].default_value = w
    nt.links.new(vec, n.inputs['Vector'])
    return n

def mix(nt, fac, a, b, blend='MIX'):
    m = nt.nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    m.blend_type = blend
    if isinstance(fac, float):
        m.inputs['Factor'].default_value = fac
    else:
        nt.links.new(fac, m.inputs['Factor'])
    for sock, v in ((m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(v, tuple):
            sock.default_value = (*v, 1.0)
        else:
            nt.links.new(v, sock)
    return m.outputs[2]

def bump(nt, height, strength, distance=0.02):
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = distance
    nt.links.new(height, b.inputs['Height'])
    return b.outputs['Normal']

def image_color(nt, vec, file, scale, rot=0.0, offset=0.0, ext='MIRROR'):
    """Box-projected image texture. The swatches we have are not seamless, so
    each is mapped ONCE across its object (no visible repeats or mirror seams)."""
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    mp.inputs['Location'].default_value = (offset, offset, offset)
    nt.links.new(vec, mp.inputs['Vector'])
    it = nt.nodes.new('ShaderNodeTexImage')
    it.image = bpy.data.images.load(os.path.join(TEX, file), check_existing=True)
    it.projection = 'BOX'; it.projection_blend = 0.25; it.extension = ext
    nt.links.new(mp.outputs['Vector'], it.inputs['Vector'])
    return it.outputs['Color']

def jade_material(name='jade', seed=0.0, tone=1.0):
    m, nt, p = node_mat(name)
    seamless = TEX and os.path.exists(os.path.join(TEX, 'jade-seamless.jpg'))
    if TEX and (seamless or os.path.exists(os.path.join(TEX, 'jade.jpg'))):
        tc = nt.nodes.new('ShaderNodeTexCoord')
        vec = tc.outputs['Object']
        if seamless:  # experiment 002: macro colour from the one-off swatch, fine detail from the seamless one
            detail = image_color(nt, vec, 'jade-seamless.jpg', 1 / 5.0, 0.6 + seed, 0.13, 'REPEAT')
            col = detail
            if os.path.exists(os.path.join(TEX, 'jade-macro.jpg')):
                macro = image_color(nt, vec, 'jade-macro.jpg', 1 / 20.5, math.pi if seed else 0.0, 0.5)
                col = mix(nt, 0.55, macro, detail, 'SOFT_LIGHT')
            if LOOK2:  # richer emerald inclusions: sparse, sharp-edged, deep green
                en = noise(nt, vec, 2.6, 10, 0.72, 2.5, seed + 21)
                er = ramp(nt, [(0.66, (0, 0, 0)), (0.71, (1, 1, 1))])
                nt.links.new(en.outputs['Fac'], er.inputs['Fac'])
                col = mix(nt, er.outputs['Color'], col, (0.03, 0.36, 0.17))
        else:         # experiment 001: whole board (about 20.5 u) maps onto the 1408 px swatch exactly once
            col = image_color(nt, vec, 'jade.jpg', 1 / 20.5, math.pi if seed else 0.0, 0.5)
        hs = nt.nodes.new('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value = 1.18
        hs.inputs['Value'].default_value = 0.97 * tone
        nt.links.new(col, hs.inputs['Color'])
        col = hs.outputs['Color']
        nt.links.new(col, p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = 0.28
        p.inputs['Subsurface Weight'].default_value = 0.55
        p.inputs['Subsurface Radius'].default_value = (0.55, 1.0, 0.75)
        p.inputs['Subsurface Scale'].default_value = 0.18
        p.inputs['Coat Weight'].default_value = 0.35
        p.inputs['Coat Roughness'].default_value = 0.12
        fine = noise(nt, vec, 40.0, 4, 0.5)
        nt.links.new(bump(nt, fine.outputs['Fac'], 0.06, 0.01), p.inputs['Normal'])
        return m
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vec = tc.outputs['Object']
    # Large soft clouds of colour, mottled deeper green veils, white cloud
    clouds = noise(nt, vec, 0.22, 8, 0.62, 0.6, seed)
    r1 = ramp(nt, [(0.30, (0.42 * tone, 0.62 * tone, 0.52 * tone)),
                   (0.55, (0.58, 0.80, 0.70)),
                   (0.78, (0.72, 0.89, 0.80))])
    nt.links.new(clouds.outputs['Fac'], r1.inputs['Fac'])
    veil = noise(nt, vec, 1.4, 10, 0.7, 1.2, seed + 3)
    rv = ramp(nt, [(0.52, (0, 0, 0)), (0.70, (1, 1, 1))])
    nt.links.new(veil.outputs['Fac'], rv.inputs['Fac'])
    base = mix(nt, rv.outputs['Color'], r1.outputs['Color'], (0.30, 0.52, 0.42), 'MIX')
    base = mix(nt, 0.0, base, base)  # placeholder to keep graph simple
    whites = noise(nt, vec, 0.6, 6, 0.55, 2.0, seed + 7)
    rw = ramp(nt, [(0.60, (0, 0, 0)), (0.74, (1, 1, 1))])
    nt.links.new(whites.outputs['Fac'], rw.inputs['Fac'])
    m_mix = nt.nodes.new('ShaderNodeMix'); m_mix.data_type = 'RGBA'
    nt.links.new(rw.outputs['Color'], m_mix.inputs['Factor'])
    nt.links.new(base, m_mix.inputs[6])
    m_mix.inputs[7].default_value = (0.86, 0.92, 0.88, 1)
    # fine mineral inclusions: dark green specks and pale crystals
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 22.0
    vor.inputs['Randomness'].default_value = 1.0
    nt.links.new(vec, vor.inputs['Vector'])
    speck_n = noise(nt, vec, 9.0, 4, 0.5, 0.0, seed + 11)
    rs = ramp(nt, [(0.68, (0, 0, 0)), (0.76, (1, 1, 1))])
    nt.links.new(speck_n.outputs['Fac'], rs.inputs['Fac'])
    spk = nt.nodes.new('ShaderNodeMix'); spk.data_type = 'RGBA'
    nt.links.new(rs.outputs['Color'], spk.inputs['Factor'])
    nt.links.new(m_mix.outputs[2], spk.inputs[6])
    spk.inputs[7].default_value = (0.20, 0.40, 0.31, 1)
    nt.links.new(spk.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.30
    p.inputs['Subsurface Weight'].default_value = 0.30
    p.inputs['Subsurface Radius'].default_value = (0.55, 1.0, 0.75)
    p.inputs['Subsurface Scale'].default_value = 0.18
    p.inputs['Coat Weight'].default_value = 0.35
    p.inputs['Coat Roughness'].default_value = 0.12
    fine = noise(nt, vec, 40.0, 4, 0.5)
    nt.links.new(bump(nt, fine.outputs['Fac'], 0.06, 0.01), p.inputs['Normal'])
    return m

def porcelain_material():
    m, nt, p = node_mat('porcelain')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = noise(nt, tc.outputs['Object'], 3.0, 4, 0.5)
    r = ramp(nt, [(0.35, (0.86, 0.83, 0.76)), (0.65, (0.92, 0.90, 0.84))])
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.42
    p.inputs['Subsurface Weight'].default_value = 0.25
    p.inputs['Subsurface Radius'].default_value = (1.0, 0.85, 0.7)
    p.inputs['Subsurface Scale'].default_value = 0.03
    p.inputs['Coat Weight'].default_value = 0.30
    p.inputs['Coat Roughness'].default_value = 0.18
    fine = noise(nt, tc.outputs['Object'], 60.0, 3, 0.5)
    nt.links.new(bump(nt, fine.outputs['Fac'], 0.04, 0.005), p.inputs['Normal'])
    return m

def stone_material(name, c1, c2, rough, scale=6.0, coat=0.3, veins=None, film=0.0, image=None, iscale=1.0):
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = noise(nt, tc.outputs['Object'], scale, 8, 0.6, 1.0)
    r = ramp(nt, [(0.35, c1), (0.68, c2)])
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    col = r.outputs['Color']
    if image and TEX and os.path.exists(os.path.join(TEX, image)):
        col = image_color(nt, tc.outputs['Generated'], image, iscale)
        veins = None
    if veins:
        v = nt.nodes.new('ShaderNodeTexVoronoi')
        v.feature = 'DISTANCE_TO_EDGE'
        v.inputs['Scale'].default_value = scale * 1.6
        nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
        rv = ramp(nt, [(0.0, (1, 1, 1)), (0.05, (0, 0, 0))])
        nt.links.new(v.outputs['Distance'], rv.inputs['Fac'])
        col = mix(nt, rv.outputs['Color'], col, veins)
    nt.links.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = 0.08
    if film:
        p.inputs['Thin Film Thickness'].default_value = film
        p.inputs['Thin Film IOR'].default_value = 1.45
        fn = noise(nt, tc.outputs['Object'], scale * 0.8, 4, 0.5, 3.0)
        mapr = nt.nodes.new('ShaderNodeMapRange')
        mapr.inputs['To Min'].default_value = film * 0.4
        mapr.inputs['To Max'].default_value = film * 1.6
        nt.links.new(fn.outputs['Fac'], mapr.inputs['Value'])
        nt.links.new(mapr.outputs['Result'], p.inputs['Thin Film Thickness'])
    return m

MAT = {
    'jade': jade_material('jade', 0.0),
    'jade_deep': jade_material('jade_deep', 5.0, 0.85),
    'porcelain': porcelain_material(),
    'turquoise': stone_material('turquoise', (0.10, 0.50, 0.50), (0.28, 0.70, 0.66), 0.38, 9.0, 0.25, (0.24, 0.20, 0.14), 0.0, 'turquoise.jpg', 1.0),
    'obsidian': stone_material('obsidian', (0.012, 0.014, 0.016), (0.035, 0.04, 0.045), 0.06, 4.0, 1.0, None, 0.0, 'black-stone.jpg', 1.0),
    'shell': stone_material('shell', (0.88, 0.84, 0.80), (0.97, 0.95, 0.92), 0.12, 5.0, 0.8, None, 520.0, 'mother-of-pearl.jpg', 1.0),
    'conch': stone_material('conch', (0.90, 0.72, 0.64), (0.96, 0.86, 0.78), 0.28, 4.0, 0.5, None, 0.0, 'pearl-mosaic.jpg', 1.0),
    'spondylus': stone_material('spondylus', (0.55, 0.12, 0.07), (0.80, 0.34, 0.18), 0.30, 5.0, 0.5, None, 0.0, 'spondylus.jpg', 1.0),
}

def jade4_material(name, seed=0.0, tone=1.0):
    """004: darker, densely mottled jadeite after Grok IMG_0938 - mid green body, white
    crystalline flecks and deep green clouds, polished."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
    body = noise(nt, vec, 0.7, 6, 0.6, 0.8, seed)
    rb = ramp(nt, [(0.32, (0.20 * tone, 0.38 * tone, 0.29 * tone)), (0.68, (0.46 * tone, 0.64 * tone, 0.54 * tone))])
    nt.links.new(body.outputs['Fac'], rb.inputs['Fac'])
    flk = noise(nt, vec, 2.4, 8, 0.62, 1.2, seed + 4)          # soft white crystalline clouds
    rf = ramp(nt, [(0.55, (0, 0, 0)), (0.75, (0.7, 0.7, 0.7))])
    nt.links.new(flk.outputs['Fac'], rf.inputs['Fac'])
    col = mix(nt, rf.outputs['Color'], rb.outputs['Color'], (0.80 * tone, 0.88 * tone, 0.83 * tone))
    dk = noise(nt, vec, 2.0, 8, 0.65, 1.6, seed + 9)           # deep green veils
    rd = ramp(nt, [(0.60, (0, 0, 0)), (0.70, (0.9, 0.9, 0.9))])
    nt.links.new(dk.outputs['Fac'], rd.inputs['Fac'])
    col = mix(nt, rd.outputs['Color'], col, (0.12, 0.30, 0.20))
    nt.links.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.34
    p.inputs['Subsurface Weight'].default_value = 0.35
    p.inputs['Subsurface Radius'].default_value = (0.45, 1.0, 0.65)
    p.inputs['Subsurface Scale'].default_value = 0.12
    p.inputs['Coat Weight'].default_value = 0.12
    p.inputs['Coat Roughness'].default_value = 0.1
    fine = noise(nt, vec, 30.0, 4, 0.5)
    nt.links.new(bump(nt, fine.outputs['Fac'], 0.05, 0.01), p.inputs['Normal'])
    return m

def abalone_material():
    """Procedural abalone (paua) until Grok's texture arrives: swirled blue-green-violet
    nacre bands with thin-film iridescence. Uses abalone.jpg from --tex if present."""
    m, nt, p = node_mat('abalone')
    tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
    if TEX and os.path.exists(os.path.join(TEX, 'abalone.jpg')):
        # Grok IMG_0947 (005): ~a quarter of the swatch per square, a different part on every square
        col = image_color(nt, vec, 'abalone.jpg', 1 / 4.5, 0.0, 0.37)
    else:
        w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'DIAGONAL'
        w.inputs['Scale'].default_value = 4.0; w.inputs['Distortion'].default_value = 18.0
        w.inputs['Detail'].default_value = 6.0
        nt.links.new(vec, w.inputs['Vector'])
        r = ramp(nt, [(0.0, (0.02, 0.10, 0.16)), (0.3, (0.05, 0.40, 0.42)), (0.55, (0.20, 0.18, 0.50)),
                      (0.75, (0.10, 0.45, 0.30)), (1.0, (0.55, 0.60, 0.70))])
        nt.links.new(w.outputs['Fac'], r.inputs['Fac'])
        col = r.outputs['Color']
    nt.links.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.12
    p.inputs['Metallic'].default_value = 0.12 if EXP5 else 0.35
    p.inputs['Coat Weight'].default_value = 0.6
    p.inputs['Coat Roughness'].default_value = 0.05
    p.inputs['Thin Film Thickness'].default_value = 420.0
    p.inputs['Thin Film IOR'].default_value = 1.5
    return m

if EXP4 and not EXP5:   # 005 keeps 002's Grok-textured jade (David preferred its colour)
    MAT['jade'] = jade4_material('jade4', 0.0)
    MAT['jade_deep'] = jade4_material('jade4_deep', 5.0, 0.8)
if EXP4:
    MAT['obsidian'] = stone_material('obsidian4', (0.008, 0.009, 0.010), (0.03, 0.03, 0.035), 0.16, 3.0, 0.6, None, 0.0, 'black-stone.jpg', 1.0)
    MAT['abalone'] = abalone_material()
    MAT['spondylus'] = stone_material('jasper4', (0.45, 0.08, 0.05), (0.70, 0.20, 0.12), 0.55, 5.0, 0.08, None, 0.0, 'spondylus.jpg', 1.0)
    MAT['turquoise'] = stone_material('turq4', (0.05, 0.45, 0.48), (0.20, 0.65, 0.62), 0.42, 9.0, 0.06, (0.24, 0.20, 0.14), 0.0, 'turquoise.jpg', 1.0)

def gold_material(name='gold', tone=(0.95, 0.70, 0.30), rough=0.20):
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = noise(nt, tc.outputs['Object'], 18.0, 6.0, 0.55)
    r = ramp(nt, [(0.3, tuple(c * 0.86 for c in tone)), (0.7, tone)])
    nt.links.new(n.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Metallic'].default_value = 1.0; p.inputs['Roughness'].default_value = rough
    return m

def glass_material(name, img, scale=1.0, coords='Generated', rough=0.06, coat=1.0, sss=0.0, offset=0.0, gain=1.0):
    """Polished glass read from above: the Grok swatch is the colour seen through the glass,
    with a clear glossy coat on top (no real transmission: keeps renders fast and tiles legible)."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    col = image_color(nt, tc.outputs[coords], img, scale, 0.0, offset)
    if gain != 1.0:
        col = mix(nt, 1.0, col, (gain, gain, gain), 'MULTIPLY')
    nt.links.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = 0.02; p.inputs['Coat IOR'].default_value = 1.55
    p.inputs['IOR'].default_value = 1.52
    if sss:
        p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Radius'].default_value = (0.4, 0.4, 0.4)
    return m

def murano_cell_material(R=4.6):
    """Smoked crystal over gold leaf (Grok IMG_0956), with a verre eglomise rosette (IMG_0964)
    gilded on the back of the glass across the centre of the board."""
    m, nt, p = node_mat('murano_cell')
    tc = nt.nodes.new('ShaderNodeTexCoord'); ob = tc.outputs['Object']
    body = image_color(nt, ob, 'body.jpg', 1 / 15.0, 0.0, 0.5, 'EXTEND')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / (2 * R), 1 / (2 * R), 1)
    mp.inputs['Location'].default_value = (0.5, 0.5, 0); nt.links.new(ob, mp.inputs['Vector'])
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(os.path.join(TEX, 'rosette.jpg'), check_existing=True)
    it.image.colorspace_settings.name = 'Non-Color'; it.extension = 'CLIP'
    nt.links.new(mp.outputs['Vector'], it.inputs['Vector'])
    k = ramp(nt, [(0.42, (0, 0, 0)), (0.56, (1, 1, 1))]); nt.links.new(it.outputs['Color'], k.inputs['Fac'])
    gold = (0.92, 0.66, 0.26)
    col = mix(nt, k.outputs['Color'], body, gold)
    nt.links.new(col, p.inputs['Base Color'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.0; mr.inputs['To Max'].default_value = 0.85
    nt.links.new(k.outputs['Color'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], p.inputs['Metallic'])
    p.inputs['Roughness'].default_value = 0.10
    p.inputs['Coat Weight'].default_value = 1.0; p.inputs['Coat Roughness'].default_value = 0.02
    return m

if THEME == 'murano':
    MAT['gold'] = gold_material()
    MAT['jade'] = glass_material('cobalt_glass', 'cobalt.jpg', 1 / 6.0, 'Object', 0.08, 1.0, 0.0, 0.0, 0.9)
    MAT['jade_deep'] = MAT['gold']
    MAT['cell'] = murano_cell_material()
    MAT['lattice'] = MAT['gold']
    MAT['relief'] = glass_material('lattimo', 'milk.jpg', 1.0, 'Generated', 0.12, 1.0, 0.25)
    MAT['spondylus'] = glass_material('ruby_glass', 'ruby.jpg', 0.55)
    MAT['abalone'] = glass_material('millefiori', 'millefiori.jpg', 0.45)
    MAT['obsidian'] = glass_material('dichroic', 'dichroic.jpg', 0.5)
    MAT['turquoise'] = glass_material('amber_glass', 'amber.jpg', 0.6)
    MAT['shell'] = MAT['relief']
    MAT['porcelain'] = glass_material('milk_glass', 'milk.jpg', 1.0, 'Generated', 0.16, 0.8, 0.3)
for k_ in ('cell', 'lattice', 'relief'):
    MAT.setdefault(k_, MAT['jade'])

# ------------------------------------------------------------- Alhambra materials
def tex_node(nt, vec, file, scale, colorspace='sRGB', ext='REPEAT', rot=0.0):
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    nt.links.new(vec, mp.inputs['Vector'])
    it = nt.nodes.new('ShaderNodeTexImage')
    it.image = bpy.data.images.load(os.path.join(TEX, file), check_existing=True)
    it.image.colorspace_settings.name = colorspace
    it.projection = 'BOX'; it.projection_blend = 0.2; it.extension = ext
    nt.links.new(mp.outputs['Vector'], it.inputs['Vector'])
    return it

def glaze_material(name, file, scale, rough=0.16, coat=0.7, bumpk=0.25, metal=0.0, rot=0.0):
    """Glazed zellige / gilded mosaic: image colour, glossy coat, bump from the tesserae joints."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
    it = tex_node(nt, vec, file, scale, rot=rot)
    nt.links.new(it.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = 0.05
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(it.outputs['Color'], bw.inputs[0])
    wob = noise(nt, vec, 7.0, 3, 0.5)          # hand-made glaze is never perfectly flat
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    nt.links.new(bw.outputs[0], add.inputs[0])
    sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 0.6
    nt.links.new(wob.outputs['Fac'], sc.inputs[0]); nt.links.new(sc.outputs[0], add.inputs[1])
    nt.links.new(bump(nt, add.outputs[0], bumpk, 0.01), p.inputs['Normal'])
    return m

def stucco_material(name='stucco', tone=1.0):
    """Carved yeseria (gypsum stucco), lightly waxed: Grok IMG_1087 colour + its own relief as bump."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
    it = tex_node(nt, vec, 'stucco.jpg', 1 / 2.2)
    col = it.outputs['Color']
    if tone != 1.0:
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = tone
        nt.links.new(col, hs.inputs['Color']); col = hs.outputs['Color']
    ao = noise(nt, vec, 0.35, 5, 0.6)          # faint age patina
    r = ramp(nt, [(0.35, (0.93, 0.90, 0.84)), (0.75, (1.0, 1.0, 1.0))])
    nt.links.new(ao.outputs['Fac'], r.inputs['Fac'])
    col = mix(nt, 1.0, col, r.outputs['Color'], 'MULTIPLY')
    nt.links.new(col, p.inputs['Base Color'])
    h = tex_node(nt, vec, 'stucco-h.png', 1 / 2.2, 'Non-Color')
    nt.links.new(bump(nt, h.outputs['Color'], 0.35, 0.02), p.inputs['Normal'])
    p.inputs['Roughness'].default_value = 0.55
    p.inputs['Subsurface Weight'].default_value = 0.15
    p.inputs['Subsurface Radius'].default_value = (1.0, 0.9, 0.75)
    p.inputs['Subsurface Scale'].default_value = 0.05
    p.inputs['Coat Weight'].default_value = 0.12
    p.inputs['Coat Roughness'].default_value = 0.3
    return m

def cedar_material():
    """Dark carved cedar plinth (the Alhambra's ceilings are cedar): procedural grain."""
    m, nt, p = node_mat('cedar')
    tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'
    w.inputs['Scale'].default_value = 1.2; w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 4.0
    nt.links.new(vec, w.inputs['Vector'])
    r = ramp(nt, [(0.2, (0.075, 0.035, 0.018)), (0.8, (0.16, 0.08, 0.04))])
    nt.links.new(w.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.38
    p.inputs['Coat Weight'].default_value = 0.5; p.inputs['Coat Roughness'].default_value = 0.15
    return m

def twotone_material(name, mask_file, thr, low, high):
    """Relief whose colour follows its own height map (UV): the low ground and the raised strapwork get
    different finishes, e.g. ivory stucco straps over cobalt glaze. low/high: (file, scale, rough, metal, coat)."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mk = nt.nodes.new('ShaderNodeTexImage')
    mk.image = bpy.data.images.load(os.path.join(TEX, mask_file), check_existing=True)
    mk.image.colorspace_settings.name = 'Non-Color'; mk.extension = 'REPEAT'
    nt.links.new(tc.outputs['UV'], mk.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = thr - 0.04; mr.inputs['From Max'].default_value = thr + 0.04
    nt.links.new(mk.outputs['Color'], mr.inputs['Value'])
    fac = mr.outputs['Result']
    cols = []
    for f, sc, *_ in (low, high):
        cols.append(tex_node(nt, tc.outputs['Object'], f, sc).outputs['Color'])
    nt.links.new(mix(nt, fac, cols[0], cols[1]), p.inputs['Base Color'])
    for k, sock in ((2, 'Roughness'), (3, 'Metallic'), (4, 'Coat Weight')):
        r = nt.nodes.new('ShaderNodeMapRange')
        r.inputs['To Min'].default_value = low[k]; r.inputs['To Max'].default_value = high[k]
        nt.links.new(fac, r.inputs['Value']); nt.links.new(r.outputs['Result'], p.inputs[sock])
    p.inputs['Coat Roughness'].default_value = 0.05
    return m

if ALH:
    MAT['jade'] = stucco_material()                 # board body, frame, lattice, rack
    MAT['jade_deep'] = cedar_material()             # plinth
    MAT['cell'] = glaze_material('zellige', 'zellige.jpg', 1 / 4.0, 0.34, 0.22, 0.18)
    MAT['gold'] = glaze_material('gilt', 'gold.jpg', 1 / 3.0, 0.32, 0.25, 0.12, 0.85)
    MAT['spondylus'] = glaze_material('terracotta', 'terracotta.jpg', 1 / 2.6, 0.22, 0.6, 0.2)   # TW
    MAT['abalone'] = glaze_material('emerald', 'emerald.jpg', 1 / 2.6, 0.16, 0.7, 0.2)          # DW
    MAT['obsidian'] = glaze_material('cobalt', 'cobalt.jpg', 1 / 3.2, 0.16, 0.7, 0.25)          # TL
    MAT['turquoise'] = MAT['gold']                                                                 # DL: gilded mosaic
    MAT['cobalt'] = MAT['obsidian']
    p_ = MAT['porcelain'].node_tree.nodes.get('Principled BSDF')
    for n in MAT['porcelain'].node_tree.nodes:   # cream glazed tile (Grok IMG_1088 tone)
        if n.type == 'VALTORGB':
            n.color_ramp.elements[0].color = (0.90, 0.86, 0.76, 1); n.color_ramp.elements[1].color = (0.95, 0.92, 0.84, 1)
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Coat Weight'].default_value = 0.55; n.inputs['Coat Roughness'].default_value = 0.08
    MAT['lattice'] = MAT['jade']
    MAT['girih'] = twotone_material('girih', 'girih-band.png', 0.3, ('cobalt.jpg', 1 / 3.2, 0.15, 0.0, 0.7), ('stucco.jpg', 1 / 2.2, 0.5, 0.0, 0.1))
    MAT['relief'] = MAT['girih']
    MAT['star_corner'] = twotone_material('star_corner', 'star-corner.png', 0.08, ('cobalt.jpg', 1 / 2.0, 0.15, 0.0, 0.7), ('gold.jpg', 1 / 1.5, 0.3, 0.85, 0.25))
    MAT['star_centre'] = twotone_material('star_centre', 'star-centre.png', 0.08, ('cobalt.jpg', 1 / 1.2, 0.15, 0.0, 0.7), ('gold.jpg', 1 / 1.0, 0.3, 0.85, 0.25))

# ------------------------------------------------------------- geometry helpers
def new_obj(name, bm, mat, bevel=0.0, segs=2, coll=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    (coll or scene.collection).objects.link(ob)
    ob.data.materials.append(MAT[mat] if isinstance(mat, str) else mat)
    for f in ob.data.polygons:
        f.use_smooth = True
    if bevel:
        md = ob.modifiers.new('bevel', 'BEVEL')
        md.width = bevel
        md.segments = segs
        md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(40)
        md.harden_normals = True
        ob.data.shade_smooth()
    return ob

def add_box(bm, x0, y0, z0, x1, y1, z1):
    vs = [bm.verts.new(v) for v in (
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([vs[i] for i in f])

def box_obj(name, b, mat, bevel=0.03, segs=3, coll=None):
    bm = bmesh.new()
    add_box(bm, *b)
    return new_obj(name, bm, mat, bevel, segs, coll)

def mask_relief(name, pixels, to_world, px, z0, h, mat, bevel=0.025):
    """Extrude a set of (i, j) pixels into one welded relief mesh."""
    bm = bmesh.new()
    vmap = {}
    def v(i, j):
        k = (i, j)
        if k not in vmap:
            x, y = to_world(i * px, j * px)
            vmap[k] = bm.verts.new((x, y, z0))
        return vmap[k]
    for (i, j) in pixels:
        quad = [v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)]
        try:
            bm.faces.new(quad)
        except ValueError:
            pass
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    geom = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    top = [g for g in geom['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, h))
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, mat, bevel, 3)

def band_pixels(units):
    """Rack bands: Jade's step fret, or for Murano a run of glass flutes (after Grok IMG_0965)."""
    if THEME == 'murano':
        L = units * 14 + 1
        return {(x, y) for x in range(L) for y in range(9) if y in (0, 8) or (x % 4 in (1, 2) and 1 < y < 7)}, L
    return meander_pixels(units)

def meander_pixels(units):
    """Original step-fret band: two interlocking spiral hooks per 14 px unit."""
    P = set()
    L = units * 14 + 1
    for x in range(L):
        P.add((x, 0)); P.add((x, 8))
    for u in range(units):
        o = u * 14
        for y in range(0, 7): P.add((o + 1, y))
        for x in range(1, 7): P.add((o + x, 6))
        for y in range(2, 7): P.add((o + 6, y))
        for x in range(3, 7): P.add((o + x, 2))
        for y in range(2, 5): P.add((o + 3, y))
        for y in range(2, 9): P.add((o + 8, y))
        for x in range(8, 14): P.add((o + x, 2))
        for y in range(2, 7): P.add((o + 13, y))
        for x in range(10, 14): P.add((o + x, 6))
        for y in range(4, 7): P.add((o + 10, y))
    return P, L

def ring_pixels(n, w=1, gap=None):
    P = set()
    for i in range(n):
        for j in range(n):
            if i < w or j < w or i >= n - w or j >= n - w:
                P.add((i, j))
    return P

# ------------------------------------------------------------- experiment 002 relief
_relief_tex = None
def relief_panels(side, fn, span, band):
    """Two carved panels per frame side, displaced from Grok's greyscale height map.
    The map's aspect (about 4.6:1) fixes each panel's proportions; the panels are
    centred in the band, so the art never has to hit a pixel coordinate."""
    global _relief_tex
    if _relief_tex is None:
        img = bpy.data.images.load(os.path.abspath(RELIEF))
        img.colorspace_settings.name = 'Non-Color'
        _relief_tex = bpy.data.textures.new('relief', 'IMAGE')
        _relief_tex.image = img
        _relief_tex.extension = 'EXTEND'
        _relief_tex.use_interpolation = True
        aspect = img.size[0] / img.size[1]
        _relief_tex['aspect'] = aspect
    aspect = _relief_tex['aspect']
    if RTILE:
        _relief_tex.extension = 'REPEAT'
        Hh = band
        reps = max(1, round(span / (Hh * aspect)))
        bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
        nx = int(reps * 260); ny = 110
        verts = [[bm.verts.new((*fn(span * i / nx, Hh * j / ny), FRAME_TOP + (0.004 if ALH else -0.005))) for i in range(nx + 1)] for j in range(ny + 1)]
        for j in range(ny):
            for i in range(nx):
                f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
                for loop, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    loop[uv].uv = (reps * (i + du) / nx, (j + dv) / ny)
        bm.normal_update(); bm.faces.ensure_lookup_table()
        if bm.faces[0].normal.z < 0:
            for f in bm.faces: f.normal_flip()
        ob = new_obj(f'relief_{side}', bm, 'relief')
        d = ob.modifiers.new('displace', 'DISPLACE')
        d.texture = _relief_tex; d.texture_coords = 'UV'; d.direction = 'Z'; d.mid_level = 0.0; d.strength = 0.16 if ALH else 0.26
        return [ob]
    gap = 0.14
    L = (span - gap * (PANELS - 1)) / PANELS
    Hh = min(band, L / aspect)
    L = Hh * aspect                      # never stretch the art: shrink the panel instead
    lead = (span - (L * PANELS + gap * (PANELS - 1))) / 2
    b0 = (band - Hh) / 2
    out = []
    nx = 1100 if PANELS == 1 else 700
    ny = int(nx / aspect * 1.25)
    for p in range(PANELS):
        a0 = lead + p * (L + gap)
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('UVMap')
        verts = [[bm.verts.new((*fn(a0 + L * i / nx, b0 + Hh * j / ny), FRAME_TOP - 0.005)) for i in range(nx + 1)] for j in range(ny + 1)]
        for j in range(ny):
            for i in range(nx):
                f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
                for loop, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    loop[uv].uv = ((i + du) / nx, (j + dv) / ny)
        bm.normal_update()
        bm.faces.ensure_lookup_table()
        if bm.faces[0].normal.z < 0:
            for f in bm.faces:
                f.normal_flip()
        ob = new_obj(f'relief_{side}{p}', bm, 'jade')
        d = ob.modifiers.new('displace', 'DISPLACE')
        d.texture = _relief_tex; d.texture_coords = 'UV'; d.direction = 'Z'
        d.mid_level = 0.0; d.strength = 0.22
        out.append(ob)
    return out

# ------------------------------------------------------------- board
G8 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'jade-005', 'textures', 'grok-008')
G7 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'jade-003', 'textures', 'grok-007')
def relief_from_mask(fname, cx, cy, size, z0, h, mat, bevel=0.004):
    """Raised carving from a binary mask (Grok IMG_0941/0942 thresholded; white = raised)."""
    from PIL import Image
    im = Image.open(os.path.join(G7, fname)).convert('L')
    n = im.width
    a = im.load()
    pix = {(i, n - 1 - j) for j in range(n) for i in range(n) if a[i, j] > 127}
    px = size / n
    return mask_relief('carve_' + fname[:6], pix, lambda u, v: (cx - size / 2 + u, cy - size / 2 + v), px, z0, h, mat, bevel)

def load_height(path):
    import numpy as np
    img = bpy.data.images.load(os.path.abspath(path))
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)[..., 0]
    return a[::-1]   # row 0 = top (+y)

def sun_h(a, x, y):
    """Carved height (<=0) of the sun stone at board point (x, y); 0 = uncarved surface."""
    n = a.shape[0]
    u = (x + SUN_R) / (2 * SUN_R) * n - 0.5; v = (SUN_R - y) / (2 * SUN_R) * n - 0.5
    if u < 0 or v < 0 or u > n - 1.001 or v > n - 1.001:
        return 0.0
    i, j = int(u), int(v); fu, fv = u - i, v - j
    g = (a[j, i] * (1 - fu) + a[j, i + 1] * fu) * (1 - fv) + (a[j + 1, i] * (1 - fu) + a[j + 1, i + 1] * fu) * fv
    return -SUN_D * (1.0 - float(g))

def carved_material():
    """Jade whose carved floor is darker and more matte than the polished surface
    (as hand-carved jade is: the tool-worked recesses are never re-polished)."""
    m = MAT['jade'].copy(); m.name = 'jade_carved'
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'carve'; at.attribute_type = 'GEOMETRY'
    k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 1.0
    nt.links.new(at.outputs['Fac'], k.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    nt.links.new(k.outputs[0], mx.inputs['Factor'])
    bc = p.inputs['Base Color']
    if bc.links:
        nt.links.new(bc.links[0].from_socket, mx.inputs['A'])
    else:
        mx.inputs['A'].default_value = bc.default_value
    mx.inputs['B'].default_value = (0.42, 0.58, 0.47, 1)
    nt.links.new(mx.outputs['Result'], bc)
    rg = p.inputs['Roughness']
    r0 = rg.default_value if not rg.links else 0.2
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = r0; rm.inputs['To Max'].default_value = 0.55
    nt.links.new(k.outputs[0], rm.inputs['Value'])
    if not rg.links:
        nt.links.new(rm.outputs['Result'], rg)
    return m

def heightmap_obj(path, cx, cy, size, z0, depth, mat, n=120):
    """A square relief tile from a greyscale height map (white = high), flat underside."""
    from PIL import Image
    import numpy as np
    a = np.asarray(Image.open(path).convert('L').resize((n + 1, n + 1), Image.LANCZOS), np.float32)[::-1] / 255.0
    bm = bmesh.new(); vs = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            row.append(bm.verts.new((cx - size / 2 + size * i / n, cy - size / 2 + size * j / n, z0 + depth * float(a[j, i]))))
        vs.append(row)
    for j in range(n):
        for i in range(n):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    ring = [vs[0][i] for i in range(n)] + [vs[j][n] for j in range(n)] + [vs[n][i] for i in range(n, 0, -1)] + [vs[j][0] for j in range(n, 0, -1)]
    bot = [bm.verts.new((v.co.x, v.co.y, z0 - 0.02)) for v in ring]
    L = len(ring)
    for k in range(L):
        bm.faces.new((bot[k], bot[(k + 1) % L], ring[(k + 1) % L], ring[k]))
    bm.faces.new(list(reversed(bot)))
    ob = new_obj('hmap', bm, mat, 0.0, 2)
    for f in ob.data.polygons: f.use_smooth = True
    return ob

def relief_box(bm, a, x0, y0, x1, y1, zb, n=40, m=0.014):
    """A jade square whose top is a dense grid displaced by the sun-stone height map, with a small
    chamfer (m) at the rim so the squares still read as individually set stones."""
    xs = [x0 + (x1 - x0) * k / n for k in range(n + 1)]; ys = [y0 + (y1 - y0) * k / n for k in range(n + 1)]
    top = []
    lay = bm.verts.layers.float.get('carve') or bm.verts.layers.float.new('carve')
    for j, y in enumerate(ys):
        row = []
        for i, x in enumerate(xs):
            e = min(x - x0, x1 - x, y - y0, y1 - y)
            ch = -m * max(0.0, 1 - e / m) if e < m else 0.0
            hz = min(sun_h(a, x, y), 0.0)
            vv = bm.verts.new((x, y, hz + ch)); vv[lay] = -hz / SUN_D
            row.append(vv)
        top.append(row)
    for j in range(n):
        for i in range(n):
            bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
    ring = [top[0][i] for i in range(n)] + [top[j][n] for j in range(n)] + [top[n][i] for i in range(n, 0, -1)] + [top[j][0] for j in range(n, 0, -1)]
    bot = [bm.verts.new((v.co.x, v.co.y, zb)) for v in ring]
    L = len(ring)
    for k in range(L):
        bm.faces.new((bot[k], bot[(k + 1) % L], ring[(k + 1) % L], ring[k]))
    bm.faces.new(list(reversed(bot)))

_tex_cache = {}
def disp_tex(file, ext='EXTEND'):
    key = (file, ext)
    if key not in _tex_cache:
        img = bpy.data.images.load(os.path.join(TEX, file), check_existing=True)
        img.colorspace_settings.name = 'Non-Color'
        t = bpy.data.textures.new('d_' + file, 'IMAGE'); t.image = img; t.extension = ext; t.use_interpolation = True
        _tex_cache[key] = t
    return _tex_cache[key]

def uv_grid(name, w, h, nx, ny, mat, reps=1.0, x0=None, y0=0.0, z=0.0):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    x0 = -w / 2 if x0 is None else x0
    vs = [[bm.verts.new((x0 + w * i / nx, y0 + h * j / ny, z)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for loop, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                loop[uv].uv = (reps * (i + du) / nx, (j + dv) / ny)
    return new_obj(name, bm, mat)

def relief_patch(name, file, cx, cy, size, z0, strength, mat, n=300):
    """Square displaced relief lying flat (height map black edges stay flush with z0)."""
    ob = uv_grid(name, size, size, n, n, mat, 1.0, cx - size / 2, cy - size / 2, z0)
    d = ob.modifiers.new('disp', 'DISPLACE'); d.texture = disp_tex(file); d.texture_coords = 'UV'
    d.direction = 'Z'; d.mid_level = 0.0; d.strength = strength
    return ob

def relief_plane(name, file, w, h, reps, strength, mat, per_rep=200, ny=80):
    """Upright relief (local XY plane displaced +Z, then stood up facing -Y). Origin at bottom centre."""
    ob = uv_grid(name, w, h, max(2, int(per_rep * reps)), ny, mat, reps)
    d = ob.modifiers.new('disp', 'DISPLACE'); d.texture = disp_tex(file, 'REPEAT' if reps != 1 else 'EXTEND')
    d.texture_coords = 'UV'; d.direction = 'Z'; d.mid_level = 0.0; d.strength = strength
    ob.rotation_euler = (math.radians(90), 0, 0)
    return ob

def build_board(coll=None, skip=()):
    obs = []
    # plinth + slab
    pl = 0.0 if DUET else 0.12   # Duet: nothing may stick out past the frame
    obs.append(box_obj('plinth', (-OUTER - pl, -OUTER - pl, PLINTH_BOTTOM, OUTER + pl, OUTER + pl, SLAB_BOTTOM + 0.02), 'jade_deep', 0.05))
    obs.append(box_obj('slab', (-OUTER, -OUTER, SLAB_BOTTOM, OUTER, OUTER, -0.055 - WELL), 'jade', 0.06))   # 005 fix: keep the slab under the sunk squares
    # carved frame ring (four bars meeting under corner blocks)
    inner = HALF + LIP
    for nm, b in (('frame_s', (-OUTER, -OUTER, -0.2, OUTER, -inner, FRAME_TOP)),
                  ('frame_n', (-OUTER, inner, -0.2, OUTER, OUTER, FRAME_TOP)),
                  ('frame_w', (-OUTER, -inner, -0.2, -inner, inner, FRAME_TOP)),
                  ('frame_e', (inner, -inner, -0.2, OUTER, inner, FRAME_TOP))):
        obs.append(box_obj(nm, b, 'jade', 0.05, 3))
    # lip around the playing surface
    lipm = 'gold' if ALH else 'jade'   # Alhambra: a gilded fillet frames the field
    obs.append(box_obj('lip_s', (-inner, -inner, -0.2, inner, -HALF, -0.04), lipm, 0.015))
    obs.append(box_obj('lip_n', (-inner, HALF, -0.2, inner, inner, -0.04), lipm, 0.015))
    obs.append(box_obj('lip_w', (-inner, -HALF, -0.2, -HALF, HALF, -0.04), lipm, 0.015))
    obs.append(box_obj('lip_e', (HALF, -HALF, -0.2, inner, HALF, -0.04), lipm, 0.015))
    # 225 individually set jade cells (real incised joints)
    bm = bmesh.new()
    sun = load_height(SUN) if SUN else None; bm_r = bmesh.new()
    g = (1 - CELL) / 2
    for r in range(N):
        for c in range(N):
            x0 = -HALF + c + g; y0 = HALF - r - 1 + g
            if (c, r) in skip and EXP4:   # 004: the whole square is a different stone, set flush
                continue
            if (c, r) in skip:   # pocketed cell: a stone rim around a recess for a gemstone inlay
                w = (CELL - 0.78) / 2
                for b in ((x0, y0, x0 + CELL, y0 + w), (x0, y0 + CELL - w, x0 + CELL, y0 + CELL),
                          (x0, y0 + w, x0 + w, y0 + CELL - w), (x0 + CELL - w, y0 + w, x0 + CELL, y0 + CELL - w)):
                    add_box(bm, b[0], b[1], -0.2, b[2], b[3], 0.0)
                continue
            if sun is not None and math.hypot(x0 + CELL / 2, y0 + CELL / 2) < SUN_R + 0.7:
                relief_box(bm_r, sun, x0, y0, x0 + CELL, y0 + CELL, -0.2)
                continue
            add_box(bm, x0, y0, -0.2, x0 + CELL, y0 + CELL, 0.0)
    cells = new_obj('cells', bm, 'cell', 0.018, 2)
    obs.append(cells)
    if sun is not None:
        cr = new_obj('cells_sun', bm_r, carved_material(), 0.0, 2)
        for f in cr.data.polygons: f.use_smooth = True
        obs.append(cr)
    if EXP4 and WELL:   # sink every square and raise a jade lattice between them: pockets the tiles snap into
        cells.location.z -= WELL
        if sun is not None: cr.location.z -= WELL
        bm = bmesh.new(); lw = 0.07
        for k in range(N + 1):
            t = -HALF + k
            add_box(bm, t - lw / 2, -HALF, -0.2, t + lw / 2, HALF, 0.0)
            add_box(bm, -HALF, t - lw / 2, -0.2, HALF, t + lw / 2, 0.0)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        obs.append(new_obj('lattice', bm, 'lattice', 0.012, 2))
    # meander relief on each frame side
    band = FRAME - (0.3 if RTILE else 0.5)
    px = band / 9.0
    run = 2 * (OUTER - CORNER) - 0.3
    units = int((run / px - 1) // 14)
    pixels, L = meander_pixels(units)
    span = run if RTILE else L * px
    mid = inner + FRAME / 2
    sides = {
        's': lambda a, b: (-span / 2 + a, -mid - band / 2 + b),
        'n': lambda a, b: (span / 2 - a, mid + band / 2 - b),
        'w': lambda a, b: (-mid - band / 2 + b, span / 2 - a),
        'e': lambda a, b: (mid + band / 2 - b, -span / 2 + a),
    }
    for k, fn in sides.items():
        if RELIEF:
            obs.extend(relief_panels(k, fn, span, band))
        else:
            obs.append(mask_relief('meander_' + k, pixels, fn, px, FRAME_TOP - 0.01, 0.15, 'jade', 0.028))
    # side medallions: shell disc in turquoise surround at band centre
    # architectural corner blocks
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (OUTER - CORNER / 2), sy * (OUTER - CORNER / 2)
            h = CORNER / 2
            obs.append(box_obj('corner', (cx - h, cy - h, -0.2, cx + h, cy + h, 0.62), 'jade', 0.06, 3))
            if ALH:   # gilded stepped 8-point star (Grok IMG_1094 height map) on a cobalt glaze field, gilt fillet round it
                g_ = 0.07
                obs.append(box_obj('corner_fillet', (cx - h + g_, cy - h + g_, 0.60, cx + h - g_, cy + h - g_, 0.66), 'gold', 0.012, 2))
                obs.append(relief_patch('corner_star', 'star-corner.png', cx, cy, 2 * (h - 2 * g_), 0.664, 0.16, 'star_corner', 360))
                continue
            t = h - 0.28 * KC
            obs.append(box_obj('corner_t1', (cx - t, cy - t, 0.6, cx + t, cy + t, 0.74), 'jade', 0.04, 3))
            if THEME == 'murano':   # gilded swirl medallion (Grok IMG_1147) as a true height-map relief
                obs.append(heightmap_obj(os.path.join(TEX, 'swirl-height.png'), cx, cy, 2 * t * 0.94, 0.74, 0.10, 'gold'))
                continue
            if EXP5 and os.path.exists(os.path.join(G8, 'corner-medallion-0951.png')):   # Grok IMG_0951 fret medallion
                obs.append(relief_from_mask(os.path.join(os.path.abspath(G8), 'corner-medallion-0951.png'), cx, cy, 2 * t * 0.9, 0.74, 0.07, 'jade', 0.006))
                if DUET: continue   # export: medallion only, no round stone
            elif EXP4 and os.path.exists(os.path.join(G7, 'corner-knot-0942.png')):   # Grok IMG_0942 step-fret knot
                obs.append(relief_from_mask('corner-knot-0942.png', cx, cy, 2 * t * 0.9, 0.74, 0.07, 'jade', 0.006))
                continue
            # carved concentric fret ring on tier one
            rp = 0.12 * KC
            ring = ring_pixels(17, 1) | {(i, j) for i in range(2, 15) for j in range(2, 15) if (i in (2, 14) or j in (2, 14)) and not (i == 8 or j == 8)}
            org = (cx - 8.5 * rp, cy - 8.5 * rp)
            obs.append(mask_relief('corner_ring', ring, lambda a, b, o=org: (o[0] + a, o[1] + b), rp, 0.73, 0.10, 'jade', 0.022))
            if RELIEF:
                bm = bmesh.new()
                bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=0.56 * KC, radius2=0.53 * KC, depth=0.10,
                                      matrix=Matrix.Translation((cx, cy, 0.78)))
                obs.append(new_obj('turq_ring', bm, 'turquoise', 0.02, 3))
                bm = bmesh.new()
                bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=0.42 * KC, radius2=0.40 * KC, depth=0.10,
                                      matrix=Matrix.Translation((cx, cy, 0.81)))
                obs.append(new_obj('shell', bm, 'shell', 0.02, 3))
                continue
            # turquoise mosaic between rings
            bm = bmesh.new()
            s = 0.165; k = 0
            for i in range(5):
                for j in range(5):
                    if 1 <= i <= 3 and 1 <= j <= 3:
                        continue
                    x0 = cx - 2.5 * 0.18 + i * 0.18 + 0.008; y0 = cy - 2.5 * 0.18 + j * 0.18 + 0.008
                    dz = 0.012 * ((i * 7 + j * 3) % 3)
                    add_box(bm, x0, y0, 0.70, x0 + s, y0 + s, 0.785 + dz)
            obs.append(new_obj('mosaic', bm, 'turquoise', 0.012, 2))
            # shell boss
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.25, radius2=0.22, depth=0.14,
                                  matrix=Matrix.Translation((cx, cy, 0.79)))
            obs.append(new_obj('shell', bm, 'shell', 0.02, 3))
    if coll:
        for o in obs:
            for c in o.users_collection:
                c.objects.unlink(o)
            coll.objects.link(o)
    return obs

def tile_obj(name, x, y, z=0.0, rot=None):
    bm = bmesh.new()
    h = TILE / 2
    add_box(bm, -h, -h, 0, h, h, TILE_T)
    ob = new_obj(name, bm, 'porcelain', 0.06 if LOOK2 else 0.045, 5)
    ob.location = (x, y, z)
    if rot:
        ob.rotation_euler = rot
    return ob

def cell_center(c, r):
    return (-HALF + c + 0.5, HALF - r - 0.5)

INLAY = {'DL': 'turquoise', 'TL': 'obsidian', 'DW': 'conch', 'TW': 'spondylus'}
INLAY_TOP = -0.045 if POCKETS else 0.004
def glyph_pixels(kind):
    """9x9 pixel motifs, so each bonus type reads by shape as well as stone."""
    n = 9
    if kind == 'TW':   # stepped cross outline
        rows = ["...XXX...", "...X.X...", ".XXX.XXX.", ".X.....X.", "XX..X..XX", ".X.....X.", ".XXX.XXX.", "...X.X...", "...XXX..."]
    elif kind == 'TL': # square spiral
        rows = ["XXXXXXXXX", "X........", "X.XXXXXX.", "X.X....X.", "X.X.XX.X.", "X.X..X.X.", "X.XXXX.X.", "X......X.", "XXXXXXXX."]
    else:
        return set()
    return {(i, n - 1 - j) for j, row in enumerate(rows) for i, ch in enumerate(row) if ch == 'X'}

def carve(block, cutter):
    """Boolean-cut cutter out of block and return a plain mesh object (cutter removed)."""
    b = block.modifiers.new('carve', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.object = cutter; b.solver = 'EXACT'
    cutter.hide_render = True
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(block.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mats = list(block.data.materials)
    name = block.name
    bpy.data.objects.remove(block); bpy.data.objects.remove(cutter)
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    me.materials.clear()
    for m in mats: me.materials.append(m)
    for f in me.polygons: f.use_smooth = False
    return ob

def glyph_inlay(kind, c, r):
    """Experiment 004: every bonus square is a full square of a different natural stone, set flush
    with the jade and with its motif carved in (no text): TW red jasper + stepped cross, DW
    mother-of-pearl + diamond, TL obsidian + square spiral, DL turquoise tesserae."""
    x, y = cell_center(c, r)
    s = CELL
    if kind == 'DL':
        bm = bmesh.new(); add_box(bm, x - s / 2, y - s / 2, -0.2, x + s / 2, y + s / 2, 0.0)  # full square
        return [new_obj('inlay_DL', bm, 'turquoise', 0.018, 2)]
    if kind == 'DL_tesserae':
        bm = bmesh.new(); n = 4; p = s / n
        for i in range(n):
            for j in range(n):
                x0 = x - s / 2 + i * p + 0.008; y0 = y - s / 2 + j * p + 0.008
                add_box(bm, x0, y0, -0.2, x0 + p - 0.016, y0 + p - 0.016, -0.002 + 0.003 * ((i + 2 * j) % 3) / 2)
        return [new_obj('inlay', bm, 'turquoise', 0.006, 2)]
    if kind in ('DW', 'TL') and not EXP5:   # round polished cabochon set into the jade square (after Grok IMG_0940)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.37,
                                  matrix=Matrix.Translation((x, y, -0.035)) @ Matrix.Scale(0.26, 4, (0, 0, 1)))
        cab = new_obj('inlay_cab_' + kind, bm, 'abalone' if kind == 'DW' else 'obsidian', 0.0, 2)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.40, radius2=0.385, depth=0.03,
                              matrix=Matrix.Translation((x, y, 0.005)))
        ring = new_obj('inlay_bezel', bm, 'jade_deep', 0.004, 2)
        return [cab, ring]
    mat = {'TW': 'spondylus', 'TL': 'obsidian', 'DW': 'abalone'}[kind]
    bm = bmesh.new(); add_box(bm, x - s / 2, y - s / 2, -0.2, x + s / 2, y + s / 2, 0.0)
    block = new_obj('inlay_' + kind, bm, mat, 0.018, 2)
    if ALH:   # Moorish motifs cut into the glaze: TW 8-point star, DW diamond, TL octagon
        if kind == 'TW':
            R = 0.37; o_ = [(R if k % 2 == 0 else R * 0.765) for k in range(16)]
            outer = [(x + o_[k] * math.cos(k * math.pi / 8), y + o_[k] * math.sin(k * math.pi / 8)) for k in range(16)]
            inner = [(x + 0.74 * (px_ - x), y + 0.74 * (py_ - y)) for px_, py_ in outer]
        elif kind == 'TL':
            outer = [(x + 0.36 * math.cos(math.pi / 8 + k * math.pi / 4), y + 0.36 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
            inner = [(x + 0.76 * (px_ - x), y + 0.76 * (py_ - y)) for px_, py_ in outer]
        else:
            outer = [(x + 0.36 * math.cos(a), y + 0.36 * math.sin(a)) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
            inner = [(x + 0.27 * math.cos(a), y + 0.27 * math.sin(a)) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
        bm = bmesh.new(); n_ = len(outer)
        vo = [bm.verts.new((a, b, -0.03)) for a, b in outer]; vi = [bm.verts.new((a, b, -0.03)) for a, b in inner]
        for k in range(n_):
            bm.faces.new((vo[k], vo[(k + 1) % n_], vi[(k + 1) % n_], vi[k]))
        g = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
        bmesh.ops.translate(bm, verts=[v for v in g['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, 0.1))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('cut'); bm.to_mesh(me); bm.free()
        cut = bpy.data.objects.new('cut', me); scene.collection.objects.link(cut)
        return [carve(block, cut)]
    if THEME != 'jade':   # glass and other themes: the material alone identifies the square
        return [block]
    if kind in ('TW', 'TL'):
        px = 0.072; o = 9 * px / 2
        cut = mask_relief('cut', glyph_pixels(kind), lambda a, b: (x - o + a, y - o + b), px, -0.035, 0.1, 'jade', 0.0)
    else:   # DW: carved diamond outline
        bm = bmesh.new()
        for rad in (0.36, 0.27):
            pass
        outer = [(x + 0.36 * math.cos(a), y + 0.36 * math.sin(a)) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
        inner = [(x + 0.27 * math.cos(a), y + 0.27 * math.sin(a)) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
        vo = [bm.verts.new((px_, py_, -0.035)) for px_, py_ in outer]
        vi = [bm.verts.new((px_, py_, -0.035)) for px_, py_ in inner]
        for k in range(4):
            bm.faces.new((vo[k], vo[(k + 1) % 4], vi[(k + 1) % 4], vi[k]))
        g = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
        bmesh.ops.translate(bm, verts=[v for v in g['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, 0.1))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('cut'); bm.to_mesh(me); bm.free()
        cut = bpy.data.objects.new('cut', me); scene.collection.objects.link(cut)
    return [carve(block, cut)]

def inlay_obj(kind, c, r, plain=False):
    x, y = cell_center(c, r)
    s = 0.78 if POCKETS else 0.80
    bm = bmesh.new()
    if kind == 'DL':  # turquoise tesserae mosaic
        n = 4; p = s / n
        for i in range(n):
            for j in range(n):
                x0 = x - s / 2 + i * p + 0.01; y0 = y - s / 2 + j * p + 0.01
                add_box(bm, x0, y0, -0.15, x0 + p - 0.02, y0 + p - 0.02, INLAY_TOP + 0.004 * ((i + 2 * j) % 3))
        return new_obj('inlay', bm, 'turquoise', 0.008, 2)
    if kind == 'TW':  # spondylus with stepped fret incised in raised border
        add_box(bm, x - s / 2, y - s / 2, -0.15, x + s / 2, y + s / 2, INLAY_TOP)
        return new_obj('inlay', bm, 'spondylus', 0.02, 3)
    add_box(bm, x - s / 2, y - s / 2, -0.15, x + s / 2, y + s / 2, INLAY_TOP)
    return new_obj('inlay', bm, INLAY[kind], 0.02, 3)

def star_obj(c, r):
    x, y = cell_center(c, r)
    if EXP5 and (SUN or THEME != 'jade'):   # 005: no inlay; the carved sun face (Grok IMG_0952) marks the start square
        return []
    if ALH:   # start square: cobalt glaze with a gilded 8-point star (Grok IMG_1095) sunk flush into it
        bm = bmesh.new(); add_box(bm, x - CELL / 2, y - CELL / 2, -0.2, x + CELL / 2, y + CELL / 2, -0.032)
        a = new_obj('star_base', bm, 'cobalt', 0.012, 2)
        return [a, relief_patch('star_centre', 'star-centre.png', x, y, CELL - 0.02, -0.029, 0.027, 'star_centre', 260)]
    if EXP4 and os.path.exists(os.path.join(G7, 'sun-glyph-0941.png')):   # mother-of-pearl square, raised jade sun (IMG_0941)
        bm = bmesh.new(); add_box(bm, x - CELL / 2, y - CELL / 2, -0.15, x + CELL / 2, y + CELL / 2, 0.0)
        a = new_obj('inlay', bm, 'shell', 0.018, 2)
        return [a, relief_from_mask('sun-glyph-0941.png', x, y, CELL * 0.92, -0.004, 0.018, 'jade', 0.0)]
    bm = bmesh.new()
    q = (CELL / 2 if EXP4 else 0.39) if POCKETS else 0.40
    add_box(bm, x - q, y - q, -0.15, x + q, y + q, 0.0 if EXP4 else INLAY_TOP)
    a = new_obj('inlay', bm, 'conch', 0.02, 3)
    star_mat = 'turquoise'
    bm = bmesh.new()
    pts = []
    for k in range(16):
        rad = 0.32 if k % 2 == 0 else 0.12
        ang = math.pi / 2 + k * math.pi / 8
        pts.append(bm.verts.new((x + rad * math.cos(ang), y + rad * math.sin(ang), (0.0 if EXP4 else INLAY_TOP) - 0.004)))
    f = bm.faces.new(pts)
    g = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[v for v in g['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, 0.03))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b = new_obj('star', bm, star_mat, 0.01, 2)
    return [a, b]

# ------------------------------------------------------------- rack
RACK_PITCH = 1.08
RACK_LEN = 7 * RACK_PITCH + 0.5
END_W = 1.05
BASE_H = 0.30
LEAN = math.radians(60 if EXP4 else 14)   # 004: tiles lie back in a low trough so their faces meet the overhead camera
def rack_slot_pos(i):
    return (-3 * RACK_PITCH + i * RACK_PITCH, (-0.24 if EXP5 else -0.17) if EXP4 else 0.05)

def build_rack():
    parts = {}
    hl = RACK_LEN / 2
    parts['base'] = box_obj('rack_base', (-hl - END_W, -0.95, 0, hl + END_W, 0.95, BASE_H), 'jade', 0.05, 3)
    # backrest leaning slab with carved band
    back = []
    back.append(box_obj('rack_back', (-hl, 0.42, BASE_H - 0.02, hl, 0.82, 1.98), 'jade', 0.05, 3))
    px = 0.068
    units = int((RACK_LEN - 0.3) / px // 14)
    pixels, L = band_pixels(units)
    span = L * px
    fn = lambda a, b: (-span / 2 + a, b)
    m = mask_relief('rack_meander', pixels, fn, px, 0, 0.06, 'jade', 0.014)
    # stand the band up on the backrest front face
    m.rotation_euler = (math.radians(90), 0, 0)
    m.location = (0, 0.43, 1.30)
    back.append(m)
    parts['back'] = back
    # sculptural stepped end supports
    ends = []
    for s in (-1, 1):
        x0, x1 = sorted((s * hl, s * (hl + END_W)))
        ends.append(box_obj('end', (x0, -0.95, 0, x1, 0.95, 1.55), 'jade', 0.06, 3))
        inset = 0.16
        ends.append(box_obj('end_t1', (x0 + inset, -0.75, 1.5, x1 - inset, 0.85, 1.95), 'jade', 0.05, 3))
        ends.append(box_obj('end_t2', (x0 + 2 * inset, -0.45, 1.9, x1 - 2 * inset, 0.75, 2.25), 'jade', 0.04, 3))
        # stepped-fret cap on the front of each end
        ring = ring_pixels(9, 1) | {(4, j) for j in range(2, 7)} | {(i, 4) for i in range(4, 7)}
        rp = 0.075
        cx = (x0 + x1) / 2
        r = mask_relief('end_ring', ring, lambda a, b, cx=cx: (cx - 4.5 * rp + a, b), rp, 0, 0.05, 'jade', 0.012)
        r.rotation_euler = (math.radians(90), 0, 0)
        r.location = (0, -0.95, 0.55)
        ends.append(r)
        bm = bmesh.new()
        for i in range(3):
            for j in range(2):
                xx = cx - 0.21 + i * 0.15; zz = 0.16 + j * 0.15
                add_box(bm, xx - 0.06, -1.0, zz - 0.06, xx + 0.06, -0.93, zz + 0.06)
        ends.append(new_obj('end_mosaic', bm, 'turquoise', 0.01, 2))
    parts['ends'] = ends
    # foreground supporting ledge
    ledge = [box_obj('rack_ledge', (-hl, -0.95, 0, hl, -0.55, 0.50), 'jade', 0.05, 3)]
    px2 = 0.045
    u2 = int((RACK_LEN - 0.4) / px2 // 14)
    pix2, L2 = band_pixels(u2)
    sp2 = L2 * px2
    lm = mask_relief('ledge_meander', pix2, lambda a, b: (-sp2 / 2 + a, b), px2, 0, 0.04, 'jade', 0.01)
    lm.rotation_euler = (math.radians(90), 0, 0)
    lm.location = (0, -0.95, 0.07)
    ledge.append(lm)
    parts['ledge'] = ledge
    return parts

def lathe(name, prof, cx, cy, mat, seg=48):
    """Turned solid from a (radius, z) profile, bottom to top."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((cx + r * math.cos(2 * math.pi * k / seg), cy + r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    return new_obj(name, bm, mat, 0.0, 2)

def nasrid_column(cx, cy, z0, z1):
    """Slender Nasrid column: ringed base, shaft with gilt astragal rings, cubic capital with a
    cylindrical lower drum (as in the Court of the Lions)."""
    H = z1 - z0; r = 0.085
    cap = 0.30 * H / 1.9
    prof = [(0.15, z0), (0.15, z0 + 0.04), (0.12, z0 + 0.06), (0.135, z0 + 0.09), (0.10, z0 + 0.12),
            (r, z0 + 0.14), (r * 0.93, z1 - cap - 0.10), (r * 0.95, z1 - cap - 0.02)]
    obs = [lathe('col_shaft', prof, cx, cy, 'jade')]
    for zz in (z1 - cap - 0.09, z1 - cap - 0.055, z0 + 0.15):
        obs.append(lathe('col_ring', [(r * 1.18, zz), (r * 1.18, zz + 0.022)], cx, cy, 'gold'))
    obs.append(lathe('col_drum', [(r * 1.05, z1 - cap - 0.02), (0.12, z1 - cap * 0.45)], cx, cy, 'jade'))
    obs.append(box_obj('col_capital', (cx - 0.15, cy - 0.15, z1 - cap * 0.45, cx + 0.15, cy + 0.15, z1), 'jade', 0.02, 2))
    return obs

def build_rack_alh():
    """Alhambra rack: same base / backrest / ledge footprint as Jade 005's rack (so tile slots and the
    registration are unchanged), in carved stucco. Backrest carries the girih strapwork band over cobalt,
    the ledge front the wave-and-palmette frieze (Grok IMG_1096), and each end is a pair of slender
    columns (Grok IMG_1097, as at the Court of the Lions) under a stucco impost with a gilded star."""
    parts = {}
    hl = RACK_LEN / 2
    parts['base'] = box_obj('rack_base', (-hl - END_W, -0.95, 0, hl + END_W, 0.95, BASE_H), 'jade', 0.05, 3)
    back = [box_obj('rack_back', (-hl, 0.42, BASE_H - 0.02, hl, 0.82, 1.98), 'jade', 0.05, 3)]
    bh = 0.46
    g = relief_plane('rack_girih', 'girih-band.png', RACK_LEN - 0.24, bh, round((RACK_LEN - 0.24) / bh), 0.05, 'girih', 160, 70)
    g.location = (0, 0.415, 1.98 - 0.08 - bh); back.append(g)
    back.append(box_obj('rack_back_gilt', (-hl + 0.04, 0.40, 1.98 - 0.07, hl - 0.04, 0.44, 1.98 - 0.04), 'gold', 0.008, 2))
    parts['back'] = back
    global POST
    POST = os.path.join(TEX, 'column.png')
    ends = []
    for sgn in (-1, 1):
        x0, x1 = sorted((sgn * hl, sgn * (hl + END_W)))
        cx = (x0 + x1) / 2
        ends.append(box_obj('end_pier', (x0 + 0.06, -0.10, BASE_H - 0.02, x1 - 0.06, 0.95, 2.30), 'jade', 0.04, 3))
        ends.append(box_obj('end_plinth', (x0, -0.95, BASE_H - 0.02, x1, 0.95, BASE_H + 0.12), 'jade', 0.03, 3))
        for dx in (-0.25, 0.25):
            ends.extend(nasrid_column(cx + dx, -0.42, BASE_H + 0.12, 2.18))
        ends.append(box_obj('end_impost', (x0 - 0.03, -0.80, 2.18, x1 + 0.03, 0.95, 2.42), 'jade', 0.03, 3))
        sz = min(END_W - 0.12, 1.55) * 0.92
        ends.append(box_obj('end_impost_gilt', (cx - sz / 2 - 0.05, 0.07 - sz / 2 - 0.05, 2.40, cx + sz / 2 + 0.05, 0.07 + sz / 2 + 0.05, 2.445), 'gold', 0.01, 2))
        ends.append(relief_patch('end_star', 'star-corner.png', cx, 0.07, sz, 2.449, 0.10, 'star_corner', 200))
    parts['ends'] = ends
    ledge = [box_obj('rack_ledge', (-hl, -0.95, 0, hl, -0.55, 0.50), 'jade', 0.05, 3)]
    wh = 0.40
    reps = max(1, round((RACK_LEN - 0.2) / (wh * 1721 / 320)))
    w = relief_plane('ledge_wave', 'wave-band.png', RACK_LEN - 0.2, wh, reps, 0.05, 'jade', 300, 70)
    w.location = (0, -0.955, 0.05); ledge.append(w)
    ledge.append(box_obj('ledge_gilt', (-hl + 0.02, -0.97, 0.47, hl - 0.02, -0.55, 0.515), 'gold', 0.01, 2))
    parts['ledge'] = ledge
    return parts

def post_from_map(cx, width, y_front=-0.62, y_back=0.86, depth=0.55, cell=5):
    """Rack end post from a Grok front-elevation depth map: the silhouette is the
    map thresholded (so outline and relief always agree), the front face is
    displaced toward the viewer by the grey value, and the region is extruded
    back to y_back."""
    import numpy as np
    img = bpy.data.images.load(os.path.abspath(POST))
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)[..., 0]   # bottom row first
    nx, ny = w // cell, h // cell
    a = a[:ny * cell, :nx * cell].reshape(ny, cell, nx, cell).mean(axis=(1, 3))
    mask = a > 0.25
    s = width / nx
    bm = bmesh.new()
    vid = {}
    def v(i, j):
        if (i, j) not in vid:
            ii, jj = min(i, nx - 1), min(j, ny - 1)
            nb = [a[y, x] for y in (jj - 1, jj) for x in (ii - 1, ii) if 0 <= x < nx and 0 <= y < ny and mask[y, x]]
            g = max(nb) if nb else 0.0
            vid[(i, j)] = bm.verts.new((cx - width / 2 + i * s, y_front - depth * (g - 0.78) - 0.035, j * s))
        return vid[(i, j)]
    for j in range(ny):
        for i in range(nx):
            if mask[j, i]:
                bm.faces.new((v(i, j), v(i, j + 1), v(i + 1, j + 1), v(i + 1, j)))
    bm.normal_update()
    res = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    for e in res['geom']:
        if isinstance(e, bmesh.types.BMVert):
            e.co.y = y_back
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    ob = new_obj('post', bm, 'jade', 0.0, 2)
    for f in ob.data.polygons:
        f.use_smooth = False
    return ob

def build_rack4():
    """Experiment 004: a low carved trough attached below the board (after reference 1):
    low back wall and front ledge with fret relief and turquoise mosaic panels, square end
    blocks with a carved spiral, tiles lying back at 60 degrees."""
    parts = {}
    hl = RACK_LEN / 2
    end = 0.62
    X0, X1 = -hl - end, hl + end
    parts['base'] = box_obj('rack_base', (X0, -0.95, 0, X1, 0.95, BASE_H), 'jade', 0.05, 3)
    back = [box_obj('rack_backwall', (-hl, 0.50, BASE_H - 0.02, hl, 0.95, 0.72), 'jade', 0.04, 3)]
    px = 0.034
    u = int((RACK_LEN - 0.3) / px // 14)
    pix, L = meander_pixels(u)
    sp = L * px
    back.append(mask_relief('back_meander', pix, lambda a, b: (-sp / 2 + a, 0.575 + b), px, 0.72, 0.025, 'jade', 0.006))
    parts['back'] = back
    ends = []
    for sgn in (-1, 1):
        x0, x1 = sorted((sgn * hl, sgn * (hl + end)))
        cx = (x0 + x1) / 2
        ends.append(box_obj('rack_end', (x0, -0.95, BASE_H - 0.02, x1, 0.95, 0.80), 'jade', 0.05, 3))
        gp = 0.05; o = 9 * gp / 2
        ends.append(mask_relief('end_spiral', glyph_pixels('TL'), lambda a, b, cx=cx: (cx - o + a, 0.20 - o + b), gp, 0.80, 0.028, 'jade', 0.006))
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.12, radius2=0.11, depth=0.05,
                              matrix=Matrix.Translation((cx, -0.55, 0.81)))
        ends.append(new_obj('end_turq', bm, 'turquoise', 0.01, 2))
    parts['ends'] = ends
    ledge = [box_obj('rack_ledge', (-hl, -0.95, BASE_H - 0.02, hl, -0.62, 0.46), 'jade', 0.04, 3)]
    # ledge top (what the overhead camera sees): fret band in the middle, turquoise mosaic panels either side (ref. 1)
    px2 = 0.028
    u2 = max(1, int(2.8 / px2 // 14))
    pix2, L2 = meander_pixels(u2)
    sp2 = L2 * px2
    ledge.append(mask_relief('ledge_meander', pix2, lambda a, b: (-sp2 / 2 + a, -0.91 + b), px2, 0.46, 0.022, 'jade', 0.005))
    for sgn in (-1, 1):
        bm = bmesh.new()
        n = 10; tp = 0.085
        cx0 = sgn * (sp2 / 2 + 0.35 + n * tp / 2)
        for i in range(n):
            for j in range(3):
                xa = cx0 - n * tp / 2 + i * tp + 0.007
                ya = -0.91 + j * tp + 0.007
                add_box(bm, xa, ya, 0.43, xa + tp - 0.014, ya + tp - 0.014, 0.468 + 0.004 * ((i + 2 * j) % 3))
        ledge.append(new_obj('ledge_mosaic', bm, 'turquoise', 0.004, 2))
    parts['ledge'] = ledge
    return parts

def build_rack2():
    """Experiment 003 rack after Grok's IMG_0885/0887: pierced fret backrest
    between tall capped end posts. Same slots, tile lean and ledge as before."""
    parts = {}
    hl = RACK_LEN / 2
    post = 0.62
    parts['base'] = box_obj('rack_base', (-hl - post - 0.05, -0.95, 0, hl + post + 0.05, 0.95, BASE_H), 'jade', 0.05, 3)
    back = [box_obj('rack_back_low', (-hl, 0.46, BASE_H - 0.02, hl, 0.80, 1.04), 'jade', 0.04, 3),
            box_obj('rack_back_top', (-hl, 0.40, 1.60, hl, 0.86, 1.84), 'jade', 0.08, 4)]
    # pierced lattice: the fret strokes are solid stone, the gaps are open
    px = (1.60 - 1.04) / 9
    units = int((2 * hl) / px // 14)
    pixels, L = meander_pixels(units)
    span = L * px
    W = int(round(2 * hl / px))
    off = (W - L) // 2
    lattice = {(x + off, y) for x, y in pixels}
    for y in range(9):
        for x in list(range(0, off + 1)) + list(range(off + L - 1, W)):
            lattice.add((x, y))
    m = mask_relief('rack_lattice', lattice, lambda a, b: (-hl + a, b), px, 0, 0.18, 'jade', 0.012)
    m.rotation_euler = (math.radians(90), 0, 0)
    m.location = (0, 0.72, 1.04)
    back.append(m)
    parts['back'] = back
    ends = []
    for sgn in (-1, 1):
        x0, x1 = sorted((sgn * hl, sgn * (hl + post)))
        cx = (x0 + x1) / 2
        if POST:
            ends.append(post_from_map(cx, x1 - x0 + 0.10))
            bm = bmesh.new()   # domed finial on the flat capital
            bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=0.22,
                                      matrix=Matrix.Translation((cx, 0.12, 2.30)) @ Matrix.Scale(0.7, 4, (0, 0, 1)))
            ends.append(new_obj('post_knob', bm, 'jade', 0.0, 2))
            bm = bmesh.new()   # turquoise boss set into the shaft
            bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.13, radius2=0.12, depth=0.05,
                                  matrix=Matrix.Translation((cx, -0.67, 1.05)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
            ends.append(new_obj('post_turq', bm, 'turquoise', 0.01, 2))
            continue
        ends.append(box_obj('post_foot', (x0 - 0.05, -0.95, 0, x1 + 0.05, 0.95, 0.42), 'jade', 0.05, 3))
        ends.append(box_obj('post', (x0, -0.55, 0.40, x1, 0.86, 2.05), 'jade', 0.07, 4))
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.30, radius2=0.22, depth=0.16,
                              matrix=Matrix.Translation((cx, 0.15, 2.13)))
        ends.append(new_obj('post_cap', bm, 'jade', 0.04, 3))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=0.19,
                                  matrix=Matrix.Translation((cx, 0.15, 2.24)) @ Matrix.Scale(0.8, 4, (0, 0, 1)))
        ends.append(new_obj('post_knob', bm, 'jade', 0.0, 2))
        # scroll relief on the post front
        ring = ring_pixels(7, 1) | {(3, j) for j in range(2, 6)} | {(i, 3) for i in range(3, 6)}
        rp = 0.07
        r = mask_relief('post_scroll', ring, lambda a, b, cx=cx: (cx - 3.5 * rp + a, b), rp, 0, 0.05, 'jade', 0.012)
        r.rotation_euler = (math.radians(90), 0, 0)
        r.location = (0, -0.55, 1.35)
        ends.append(r)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.15, radius2=0.14, depth=0.05,
                              matrix=Matrix.Translation((cx, -0.575, 0.95)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
        ends.append(new_obj('post_turq', bm, 'turquoise', 0.01, 2))
    parts['ends'] = ends
    ledge = [box_obj('rack_ledge', (-hl, -0.95, 0, hl, -0.55, 0.50), 'jade', 0.05, 3)]
    px2 = 0.045
    u2 = int((RACK_LEN - 0.4) / px2 // 14)
    pix2, L2 = meander_pixels(u2)
    sp2 = L2 * px2
    lm = mask_relief('ledge_meander', pix2, lambda a, b: (-sp2 / 2 + a, b), px2, 0, 0.04, 'jade', 0.01)
    lm.rotation_euler = (math.radians(90), 0, 0)
    lm.location = (0, -0.95, 0.07)
    ledge.append(lm)
    parts['ledge'] = ledge
    return parts

def rack_tile(i):
    x, y = rack_slot_pos(i)
    h = TILE / 2
    bm = bmesh.new()
    add_box(bm, -h, 0, 0, h, TILE_T, TILE)   # standing: face toward -Y
    ob = new_obj('rtile', bm, 'porcelain', 0.06 if LOOK2 else 0.045, 5)
    ob.location = (x, y - 0.26, BASE_H)
    ob.rotation_euler = (-LEAN, 0, 0)
    return ob

# ------------------------------------------------------------- engraved letter tiles
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts', 'Cinzel-Black.ttf')
VALUES = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ', [1,3,3,2,1,4,2,4,1,8,5,1,3,1,1,3,10,1,1,1,1,4,4,8,4,10]))
ENGRAVE_D = 0.045      # depth of the cut below the tile face
ENAMEL_D = 0.012       # enamel sits this far below the face, so the cut walls catch light
_font = None
_enamel = None

def enamel_material():
    if 'gold' in MAT and not ALH:   # Alhambra keeps cobalt enamel (legible; gold letters would vanish on the gilded DL squares)   # glass/metal themes: gilded letters
        return MAT['gold']
    m, nt, p = node_mat('enamel')
    p.inputs['Base Color'].default_value = (0.008, 0.018, 0.085, 1) if ALH else (0.012, 0.022, 0.018, 1)   # Alhambra: cobalt enamel
    p.inputs['Roughness'].default_value = 0.38
    return m

def glyph_mesh(text, size, depth):
    """Text -> closed mesh (z from 0 to depth), centred on its own bbox in x,
    and on the cap height of 'H' in y so Q's tail hangs below like a real cut."""
    global _font
    if _font is None:
        _font = bpy.data.fonts.load(os.path.abspath(FONT))
    cu = bpy.data.curves.new('glyph', 'FONT')
    cu.font = _font; cu.body = text; cu.size = size; cu.extrude = depth / 2
    cu.align_x = 'LEFT'; cu.align_y = 'BOTTOM_BASELINE'
    cu.resolution_u = 6
    ob = bpy.data.objects.new('glyph', cu); scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    xs = [v.co.x for v in bm.verts]
    cx = (min(xs) + max(xs)) / 2
    cap = size * 0.70          # Cinzel cap height ~0.70 em
    for v in bm.verts:
        v.co.x -= cx; v.co.y -= cap / 2; v.co.z += depth / 2
    return bm

def engraved_tile(letter, value):
    """A porcelain tile (top face at z=TILE_T, centred at the origin) with the
    letter and its value physically cut into the face and filled with dark enamel.
    Value sits bottom-left so long tails (Q, J) never touch it."""
    global _enamel
    if _enamel is None:
        _enamel = enamel_material()
    h = TILE / 2
    bm = bmesh.new(); add_box(bm, -h, -h, 0, h, h, TILE_T)
    tile = new_obj('etile', bm, 'porcelain', 0.06 if LOOK2 else 0.045, 5)
    parts = []
    if letter:
        parts.append(('L', glyph_mesh(letter, 0.66, 1.0), (0.04, 0.05)))
        parts.append(('V', glyph_mesh(str(value), 0.25, 1.0), (-h + 0.10 + 0.05 * len(str(value)), -h + 0.16)))
    cutters, fills = [], []
    for tag, gbm, (ox, oy) in parts:
        cut = gbm.copy()
        for v in cut.verts:
            v.co.x += ox; v.co.y += oy; v.co.z = TILE_T - ENGRAVE_D + v.co.z * (ENGRAVE_D + 0.1)
        me = bpy.data.meshes.new('cut'); cut.to_mesh(me); cut.free()
        co = bpy.data.objects.new('cut' + tag, me); scene.collection.objects.link(co); co.hide_render = True
        cutters.append(co)
        for v in gbm.verts:
            v.co.x += ox; v.co.y += oy; v.co.z = TILE_T - ENGRAVE_D - 0.002 + v.co.z * (ENGRAVE_D - ENAMEL_D)
        fills.append(new_obj('enamel' + tag, gbm, _enamel))
    for co in cutters:
        b = tile.modifiers.new('cut', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.object = co; b.solver = 'EXACT'
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tile.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tile)
    for co in cutters: bpy.data.objects.remove(co)
    out = bpy.data.objects.new('etile', me); scene.collection.objects.link(out)
    for f in out.data.polygons: f.use_smooth = False
    me.materials.clear(); me.materials.append(MAT['porcelain'])
    # join the enamel fills as children so one transform moves the whole tile
    for f in fills: f.parent = out
    return out, fills

def place_tile(out, fills, loc, rot=None, pre=None):
    if pre is not None:
        out.data.transform(pre)
        for f in fills: f.data.transform(pre)
    out.location = loc
    if rot: out.rotation_euler = rot

# ------------------------------------------------------------- lighting & camera
def studio(floor_z):
    w = bpy.data.worlds.new('studio')
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    sky = w.node_tree.nodes.new('ShaderNodeTexGradient')
    tc = w.node_tree.nodes.new('ShaderNodeTexCoord')
    sep = w.node_tree.nodes.new('ShaderNodeSeparateXYZ')
    w.node_tree.links.new(tc.outputs['Generated'], sep.inputs[0])
    rmp = w.node_tree.nodes.new('ShaderNodeMapRange')
    w.node_tree.links.new(sep.outputs['Z'], rmp.inputs['Value'])
    rmp.inputs['From Min'].default_value = -0.2
    rmp.inputs['From Max'].default_value = 1.0
    r = ramp(w.node_tree, [(0.0, (0.25, 0.25, 0.24)), (1.0, (0.95, 0.96, 0.95))])
    w.node_tree.links.new(rmp.outputs['Result'], r.inputs['Fac'])
    w.node_tree.links.new(r.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.22 if LOOK2 else 0.30
    def area(name, loc, size, power, color=(1, 1, 1), shape='RECTANGLE', sy=None):
        d = bpy.data.lights.new(name, 'AREA')
        d.size = size; d.shape = shape
        if sy: d.size_y = sy
        d.energy = power; d.color = color
        o = bpy.data.objects.new(name, d)
        scene.collection.objects.link(o)
        o.location = loc
        direction = Vector((0, 0, floor_z + 0.5)) - Vector(loc)
        o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        return o
    # key: large soft box upper left (north-west), slightly warm
    area('key', (-28, 12, 24) if ALH else (-16, 14, 26), 26 if ALH else (14 if not LOOK2 else 9), 5200 * (1.25 if LOOK2 else 1), (1.0, 0.97, 0.92))
    # fill: low, broad, cool, from the camera side right
    area('fill', (18, -16, 14), 18, 700 * (0.55 if LOOK2 else 1), (0.92, 0.97, 1.0))
    # overhead north softbox: broad polished sheen visible from the tilted camera
    area('sheen', (0, 30, 34), 26, 2600 * (0.2 if EXP4 else 1), (1, 1, 1), 'RECTANGLE', 10)
    # rim: thin strip behind to separate carved edges
    area('rim', (4, 24, 9), 3, 900, (1, 1, 1), 'RECTANGLE', 22)
    # shadow-catching tabletop
    bm = bmesh.new()
    add_box(bm, -60, -60, floor_z - 0.1, 60, 60, floor_z)
    fl = new_obj('floor', bm, 'porcelain')
    fl.is_shadow_catcher = True
    return fl

def camera(kind, target, extent_w, extent_h, tilt_deg, res_w):
    cd = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    t = math.radians(tilt_deg)
    dist = 80.0
    if kind == 'persp':
        cd.type = 'PERSP'
        cd.lens = 85
        cd.sensor_fit = 'HORIZONTAL'
        cd.sensor_width = 36
        dist = extent_w / (36 / 85) * 1.0
    else:
        cd.type = 'ORTHO'
        cd.ortho_scale = extent_w
    cd.clip_end = 500
    cam.location = Vector(target) + Vector((0, -math.sin(t) * dist, math.cos(t) * dist))
    cam.rotation_euler = (t, 0, 0)
    scene.render.resolution_x = res_w
    scene.render.resolution_y = int(round(res_w * extent_h / extent_w))
    scene.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    return cam

def setup_render(samples):
    r = scene.render
    r.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    r.film_transparent = True
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA'
    r.image_settings.color_depth = '8'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.25

def proj(cam, p):
    v = world_to_camera_view(scene, cam, Vector(p))
    W, H = scene.render.resolution_x, scene.render.resolution_y
    return [round(v.x * W, 3), round((1 - v.y) * H, 3)]

def set_border(px_box):
    W, H = scene.render.resolution_x, scene.render.resolution_y
    x0, y0, x1, y1 = px_box
    x0 = max(0, math.floor(x0)); y0 = max(0, math.floor(y0))
    x1 = min(W, math.ceil(x1)); y1 = min(H, math.ceil(y1))
    r = scene.render
    r.use_border = True
    r.use_crop_to_border = True
    r.border_min_x = x0 / W; r.border_max_x = x1 / W
    r.border_min_y = 1 - y1 / H; r.border_max_y = 1 - y0 / H
    return [x0, y0, x1, y1]

def render(path):
    if '--save-blend' in args:   # keep the built 3D scene (textures packed) so it never has to be rebuilt
        bp = opt('--save-blend', '')
        if not os.path.exists(bp):
            bpy.ops.file.pack_all()
            bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(bp), compress=True)
            print('SAVED BLEND', bp)
        if '--no-render' in args:
            return
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

def bbox_px(cam, obs, pad=0):
    pts = []
    for o in obs:
        for c in o.bound_box:
            pts.append(proj(cam, o.matrix_world @ Vector(c)))
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return [min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad]

# ------------------------------------------------------------- passes
setup_render(SAMPLES)
reg = {'pass': PASS, 'view': VIEW, 'tilt': TILT if VIEW != 'top' else 0.0, 'units': {
    'cell': 1.0, 'cell_mm': 20, 'tile': TILE, 'tile_thickness': TILE_T, 'frame': FRAME,
    'outer_half': OUTER, 'frame_top': FRAME_TOP, 'plinth_bottom': PLINTH_BOTTOM}}

BOARD_W = 2 * OUTER + 1.6
def board_camera():
    tilt = 0.0 if VIEW == 'top' else TILT
    t = math.radians(tilt)
    # vertical extent: board depth foreshortened + visible front thickness + margins
    eh = 2 * OUTER * math.cos(t) + (FRAME_TOP - PLINTH_BOTTOM) * math.sin(t) + 1.6
    eh = max(eh, 2 * OUTER * math.cos(t) + 1.6)
    ty = -(FRAME_TOP - PLINTH_BOTTOM) * math.sin(t) * 0.5
    return camera('persp' if VIEW == 'persp' else 'ortho', (0, ty * math.cos(t), (FRAME_TOP + PLINTH_BOTTOM) / 2), BOARD_W, eh * (1.06 if VIEW == 'persp' else 1), tilt, WIDTH)

def board_registration(cam):
    corners = {'tl': (-HALF, HALF, 0), 'tr': (HALF, HALF, 0), 'br': (HALF, -HALF, 0), 'bl': (-HALF, -HALF, 0)}
    reg['grid_corners_px'] = {k: proj(cam, v) for k, v in corners.items()}
    reg['tile_top_corners_px_at_cell00'] = {
        k: proj(cam, (-HALF + 0.5 + dx * TILE / 2, HALF - 0.5 + dy * TILE / 2, TILE_T))
        for k, (dx, dy) in {'tl': (-1, 1), 'tr': (1, 1), 'br': (1, -1), 'bl': (-1, -1)}.items()}
    reg['board_outer_px'] = bbox_px(cam, [o for o in scene.objects if o.type == 'MESH' and o.name != 'floor'])
    reg['image_px'] = [scene.render.resolution_x, scene.render.resolution_y]

# ------------------------------------------------------------- experiment 004: one perspective camera
ELEV = opt('--elev', 45.0)          # camera elevation above the table, degrees (004)
LAYOUT4 = {'TW': "A1 H1 O1 A8 O8 A15 H15 O15", 'DW': "B2 C3 D4 E5 N2 M3 L4 K5 B14 C13 D12 E11 N14 M13 L12 K11",
           'TL': "B6 B10 F2 F6 F10 F14 J2 J6 J10 J14 N6 N10",
           'DL': "D1 L1 A4 O4 A12 O12 D15 L15 H4 D8 L8 H12 G3 I3 C7 C9 M7 M9 G13 I13 G7 I7 G9 I9"}
BONUS4 = {(ord(c[0]) - 65, int(c[1:]) - 1): k for k, cs in LAYOUT4.items() for c in cs.split()}
WELL = 0.10 if (('--wells' in args or EXP5) and not DUET) else 0.0   # 004b: every square is a pocket this deep; tiles drop in
RS4 = 1.25                          # the player's rack is a larger piece than the board tiles
RACK_Y4 = -(OUTER + 0.95 * RS4 + 0.9)

def build_scene4(rack=True):
    """Board with every bonus square physically inlaid (no overlays, no text), plus the rack
    in front of it, so one camera sees both exactly as a seated player would."""
    skip = {k for k, v in BONUS4.items() if EXP5 or v in ('TW', 'DL')} | (set() if (EXP5 and (SUN or THEME != 'jade')) else {(7, 7)})
    build_board(skip=skip)
    for (c, r), k in BONUS4.items():
        for o in glyph_inlay(k, c, r):
            o.location.z -= WELL
    for o in star_obj(7, 7):
        o.location.z -= WELL
    parts = None
    if rack:
        parts = build_rack_alh() if ALH else (build_rack() if EXP5 else build_rack4())
        for grp in parts.values():
            for o in (grp if isinstance(grp, list) else [grp]):
                o.scale = (RS4, RS4, RS4)
                o.location = Vector((o.location.x * RS4, o.location.y * RS4 + RACK_Y4, o.location.z * RS4))
    return parts

def rack_tile4(i, letter=None):
    """A tile standing in rack slot i, in world space (rack scaled by RS4 and moved to RACK_Y4)."""
    ob = rack_tile(i) if letter is None else None
    if letter is not None:
        out, fills = engraved_tile('' if letter == '_' else letter, VALUES.get(letter, 0))
        h = TILE / 2
        pre = Matrix.Translation((0, TILE_T, h)) @ Matrix.Rotation(math.radians(90), 4, 'X')
        x, y = rack_slot_pos(i)
        place_tile(out, fills, (x, y - 0.26, BASE_H), (-LEAN, 0, 0), pre)
        ob = out
    ob.scale = (RS4, RS4, RS4)
    ob.location = Vector((ob.location.x * RS4, ob.location.y * RS4 + RACK_Y4, ob.location.z * RS4))
    return ob

def camera4(points, res_w, margin=0.04):
    """Perspective camera at ELEV degrees, 50 mm, about 1.6 board widths away (a seated adult);
    zoom and lens shift are solved so the given world points fill the frame."""
    cd = bpy.data.cameras.new('cam4'); cam = bpy.data.objects.new('cam4', cd)
    scene.collection.objects.link(cam); scene.camera = cam
    e = math.radians(ELEV)
    target = Vector((0, (RACK_Y4 - OUTER) * 0.18, 0))
    dist = 1.6 * (2 * OUTER)
    cam.location = target + Vector((0, -math.cos(e) * dist, math.sin(e) * dist))
    cam.rotation_euler = (math.radians(90) - e, 0, 0)
    cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = 50; cd.clip_end = 500
    scene.render.resolution_x = res_w; scene.render.resolution_y = res_w
    scene.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    vs = [world_to_camera_view(scene, cam, Vector(p)) for p in points]
    xs = [v.x - 0.5 for v in vs]; ys = [v.y - 0.5 for v in vs]
    w = max(xs) - min(xs); h = max(ys) - min(ys)
    k = w * (1 + 2 * margin)
    cd.lens = 50 / k
    aspect = h / w
    scene.render.resolution_y = int(round(res_w * aspect))
    bpy.context.view_layer.update()
    vs = [world_to_camera_view(scene, cam, Vector(p)) for p in points]
    xs = [v.x for v in vs]; ys = [v.y for v in vs]
    cd.shift_x = ((min(xs) + max(xs)) / 2 - 0.5)
    cd.shift_y = ((min(ys) + max(ys)) / 2 - 0.5) * scene.render.resolution_y / res_w
    bpy.context.view_layer.update()
    return cam

def grid_clearance_report():
    """Verify no geometry other than the cells, inlays and tiles rises over the 15x15 playing area."""
    bad = []
    lim = HALF - 1e-4
    for o in scene.objects:
        if o.type != 'MESH' or o.name.startswith(('cells', 'inlay', 'cut', 'star', 'etile', 'enamel', 'floor', 'tile', 'glyph', 'dia', 'carve_sun', 'lattice')):
            continue
        dg = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mw = o.matrix_world
        n = 0
        for v in dg.data.vertices:
            w = mw @ v.co
            if abs(w.x) < lim and abs(w.y) < lim and w.z > 0.001:
                n += 1
        if n:
            bad.append((o.name, n))
    return bad

def scene4_points():
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            pts += [(sx * OUTER, sy * OUTER, FRAME_TOP), (sx * OUTER, sy * OUTER, PLINTH_BOTTOM)]
    rx = (RACK_LEN / 2 + 0.62) * RS4
    for sx in (-1, 1):
        for y in (-0.95, 0.95):
            for z in (0, 0.9):
                pts.append((sx * rx, RACK_Y4 + y * RS4, z * RS4))
    return pts

if PASS == 'board':
    build_board()
    studio(PLINTH_BOTTOM)
    cam = board_camera()
    board_registration(cam)
    render(os.path.join(OUT, f'board_{VIEW}.png'))

elif PASS == 'scene4_demo':
    build_scene4()
    studio(PLINTH_BOTTOM)
    cam = camera4(scene4_points(), WIDTH)
    word = [('J', 5, 7), ('A', 6, 7), ('D', 7, 7), ('E', 8, 7), ('C', 7, 5), ('A', 7, 6), ('R', 7, 8), ('V', 7, 9), ('E', 7, 10)]
    for ch, c, r in word:
        x, y = cell_center(c, r)
        out, fills = engraved_tile(ch, VALUES[ch]); place_tile(out, fills, (x, y, -WELL))
    for i, ch in enumerate('QUETZAL'):
        rack_tile4(i, ch)
    reg['elev'] = ELEV
    reg['grid_intrusions'] = grid_clearance_report()
    print('GRID INTRUSIONS', reg['grid_intrusions'])
    render(os.path.join(OUT, f'scene4_demo_{int(ELEV)}.png'))

elif PASS.startswith('duet_'):
    # Game export for Duet (2026-12-14 size note): overhead orthographic camera, 1 square = 128 px,
    # key light upper left, transparent film, no floor, frame / rack / ledge as separate files.
    PX = 128.0
    for o in list(bpy.data.objects):
        pass
    if PASS == 'duet_board':
        allc = {(c, r) for c in range(N) for r in range(N)}
        build_board(skip=allc)                       # frame, lip, corners; no squares
        bm = bmesh.new(); add_box(bm, -HALF, -HALF, -0.2, HALF, HALF, 0.0)
        pm = MAT['jade'].copy(); pm.name = 'playfield_matte'   # honed, not polished: no glints for the game's squares to fight
        pp = next(n for n in pm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        for nm in ('Normal', 'Coat Normal'):
            for l in list(pp.inputs[nm].links): pm.node_tree.links.remove(l)
        pp.inputs['Coat Weight'].default_value = 0.0
        for l in list(pp.inputs['Roughness'].links): pm.node_tree.links.remove(l)
        pp.inputs['Roughness'].default_value = 0.42
        new_obj('playfield', bm, pm, 0.0, 2)      # plain stone: the game draws its own squares
        fl = studio(PLINTH_BOTTOM); bpy.data.objects.remove(fl)
        for n_ in ('sheen', 'rim'): bpy.data.objects.remove(bpy.data.objects[n_])   # no streak reflections from overhead
        Wpx = int(opt('--px', 2150))
        cam = camera('ortho', (0, 0, 0), Wpx / PX, Wpx / PX, 0.0, Wpx)
        reg['duet'] = {'px_per_square': PX, 'size': [Wpx, Wpx],
                       'grid': {k: proj(cam, (x, y, 0.0)) for k, (x, y) in
                                {'tl': (-HALF, HALF), 'tr': (HALF, HALF), 'br': (HALF, -HALF), 'bl': (-HALF, -HALF)}.items()},
                       'camera': 'orthographic, straight down (0 deg), key light upper left'}
        reg['grid_intrusions'] = grid_clearance_report()
        print('GRID INTRUSIONS', reg['grid_intrusions'])
        render(os.path.join(OUT, 'board-frame.png'))
    else:
        RW, RH = opt('--rw', 2150) / PX, opt('--rh', 355) / PX
        END = 80 / PX; ROW = 1990 / PX; BACK = 75 / PX; LEDGE = 65 / PX
        yt = RH / 2; yb = -RH / 2
        y_back0 = yt - BACK; y_led1 = yb + LEDGE      # tile row spans y_led1 .. y_back0
        hx = ROW / 2
        obs_back, obs_ledge = [], []
        obs_back.append(box_obj('rack_base', (-RW / 2, yb, 0, RW / 2, yt, 0.25), 'jade', 0.03, 3))
        # bed the tiles lean on: a shallow ramp rising toward the backrest, with low ribs between the 7 slots
        bm = bmesh.new()
        v = [bm.verts.new(c) for c in ((-hx, y_led1, 0.25), (hx, y_led1, 0.25), (hx, y_back0, 0.62), (-hx, y_back0, 0.62),
                                       (-hx, y_led1, 0.1), (hx, y_led1, 0.1), (hx, y_back0, 0.1), (-hx, y_back0, 0.1))]
        for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            bm.faces.new([v[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obs_back.append(new_obj('rack_bed', bm, 'jade_deep', 0.01, 2))
        pitch = ROW / 7
        bm = bmesh.new()
        for i in range(1, 7):
            x = -hx + i * pitch
            add_box(bm, x - 0.035, y_led1, 0.1, x + 0.035, y_back0, 0.0)
        for f in bm.verts:   # follow the ramp
            if f.co.z == 0.0:
                f.co.z = 0.25 + (f.co.y - y_led1) / (y_back0 - y_led1) * 0.37 + 0.05
        obs_back.append(new_obj('rack_ribs', bm, 'jade', 0.01, 2))
        # backrest: carved fret band on its top
        obs_back.append(box_obj('rack_backrest', (-hx, y_back0, 0.25, hx, yt, 0.95), 'jade', 0.03, 3))
        px_ = (BACK - 0.16) / 9
        u = int((ROW - 0.3) / px_ // 14)
        pix, L = meander_pixels(u); sp = L * px_
        obs_back.append(mask_relief('backrest_meander', pix, lambda a, b: (-sp / 2 + a, y_back0 + 0.08 + b), px_, 0.95, 0.03, 'jade', 0.004))
        # end posts: spiral carved on top, a square turquoise inlay (no round stones)
        for sgn in (-1, 1):
            x0, x1 = sorted((sgn * hx, sgn * RW / 2)); cx = (x0 + x1) / 2
            obs_back.append(box_obj('rack_end', (x0, yb, 0.0, x1, yt, 1.15), 'jade', 0.03, 3))
            gp = (END - 0.12) / 9; o = 9 * gp / 2
            obs_back.append(mask_relief('end_spiral', glyph_pixels('TL'), lambda a, b, cx=cx: (cx - o + a, (yt + yb) / 2 + 0.55 - o + b), gp, 1.15, 0.03, 'jade', 0.004))
            bm = bmesh.new(); q = END * 0.28
            add_box(bm, cx - q, -0.75 - q, 1.10, cx + q, -0.75 + q, 1.17)
            obs_back.append(new_obj('end_turq', bm, 'turquoise', 0.008, 2))
        # front ledge (its own file): fret band in the middle, turquoise tesserae either side
        obs_ledge.append(box_obj('rack_ledge', (-hx, yb, 0.25, hx, y_led1, 0.80), 'jade', 0.03, 3))
        px2 = (LEDGE - 0.14) / 9
        u2 = max(1, int((ROW * 0.42) / px2 // 14)); pix2, L2 = meander_pixels(u2); sp2 = L2 * px2
        obs_ledge.append(mask_relief('ledge_meander', pix2, lambda a, b: (-sp2 / 2 + a, yb + 0.07 + b), px2, 0.80, 0.025, 'jade', 0.004))
        bm = bmesh.new(); tp = (LEDGE - 0.14) / 3
        for sgn in (-1, 1):
            n = int((hx - sp2 / 2 - 0.5) / tp); cx0 = sgn * (sp2 / 2 + 0.25 + n * tp / 2)
            for i in range(n):
                for j in range(3):
                    xa = cx0 - n * tp / 2 + i * tp + 0.006; ya = yb + 0.07 + j * tp + 0.006
                    add_box(bm, xa, ya, 0.76, xa + tp - 0.012, ya + tp - 0.012, 0.815 + 0.004 * ((i + 2 * j) % 3))
        obs_ledge.append(new_obj('ledge_mosaic', bm, 'turquoise', 0.003, 2))
        fl = studio(0.0); bpy.data.objects.remove(fl)
        for n_ in ('sheen', 'rim'): bpy.data.objects.remove(bpy.data.objects[n_])
        Wpx, Hpx = int(round(RW * PX)), int(round(RH * PX))
        cam = camera('ortho', (0, 0, 0), RW, RH, 0.0, Wpx)
        scene.render.resolution_y = Hpx
        slots = []
        for i in range(7):
            x = -hx + i * pitch
            a = proj(cam, (x, y_back0, 0)); b = proj(cam, (x + pitch, y_led1, 0))
            slots.append([round(a[0], 1), round(a[1], 1), round(b[0] - a[0], 1), round(b[1] - a[1], 1)])
        reg['duet_rack'] = {'px_per_square': PX, 'size': [Wpx, Hpx], 'tile_row': [proj(cam, (-hx, y_back0, 0)), proj(cam, (hx, y_led1, 0))],
                            'slots_xywh': slots, 'ledge_top_y': proj(cam, (0, y_led1, 0))[1],
                            'end_posts_px': round(END * PX), 'backrest_px': round(BACK * PX), 'ledge_px': round(LEDGE * PX),
                            'camera': 'orthographic, straight down (0 deg), key light upper left'}
        for o in obs_ledge: o.hide_render = True
        render(os.path.join(OUT, 'rack.png'))
        for o in obs_ledge: o.hide_render = False
        for o in obs_back:
            for m in [o]: o.hide_render = True
        render(os.path.join(OUT, 'rack-ledge.png'))

elif PASS.startswith('s4_'):
    # Experiment 004 production passes: one perspective camera shared by every layer.
    parts = build_scene4()
    studio(PLINTH_BOTTOM)
    cam = camera4(scene4_points(), WIDTH)
    reg['elev'] = ELEV
    reg['image_px'] = [scene.render.resolution_x, scene.render.resolution_y]
    reg['grid_corners_px'] = {k: proj(cam, v) for k, v in
                              {'tl': (-HALF, HALF, 0), 'tr': (HALF, HALF, 0), 'br': (HALF, -HALF, 0), 'bl': (-HALF, -HALF, 0)}.items()}
    reg['grid_intrusions'] = grid_clearance_report()
    rack_obs = [o for grp in parts.values() for o in (grp if isinstance(grp, list) else [grp])]
    rb = bbox_px(cam, rack_obs)
    reg['rack_bbox_px'] = rb
    # where the page splits the picture into a board layer and a rack layer: just above the rack
    reg['cut_y'] = math.floor(rb[1]) - 2
    slots = []
    for i in range(7):
        ob = rack_tile4(i)
        bpy.context.view_layer.update()
        hh = TILE / 2 - 0.05
        mw = ob.matrix_world
        slots.append({'origin_px': proj(cam, mw @ Vector((0, 0, 0))),
                      'face_px': [proj(cam, mw @ Vector(q)) for q in ((-hh, 0, TILE - 0.05), (hh, 0, TILE - 0.05), (hh, 0, 0.05), (-hh, 0, 0.05))],
                      'bbox_px': bbox_px(cam, [ob])})
        bpy.data.objects.remove(ob)
    reg['slots'] = slots
    ly = RACK_Y4 + (-0.62) * RS4
    reg['ledge_top_px'] = proj(cam, (0, ly, 0.46 * RS4))[1]
    cx, cy = cell_center(7, 7)
    reg['ref_cell_px'] = [proj(cam, (cx + dx * 0.5, cy + dy * 0.5, 0)) for dx, dy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    if PASS == 's4_scene':
        if '--border' in args:   # Alhambra: quick close-up checks, fractions x0,y0,x1,y1 of the frame
            fx = [float(v) for v in opt('--border', '').split(',')]
            W_, H_ = scene.render.resolution_x, scene.render.resolution_y
            set_border([fx[0] * W_, fx[1] * H_, fx[2] * W_, fx[3] * H_])
        render(os.path.join(OUT, 's4_scene.png'))
    elif PASS == 's4_front':
        for o in scene.objects:
            if o.type == 'MESH' and o not in parts['ledge']:
                o.is_holdout = True
        scene.objects['floor'].hide_render = True
        render(os.path.join(OUT, 's4_front.png'))
    elif PASS == 's4_tiles':
        for o in list(scene.objects):
            if o.type == 'MESH':
                o.is_shadow_catcher = True
        for o in parts['ledge']:
            o.hide_render = True
        scene.objects['floor'].hide_render = True
        for o in scene.objects:            # pocket walls hide the tile's lower edges: hold them out of the sprite
            if o.name.startswith('lattice'):
                o.is_shadow_catcher = False; o.is_holdout = True; o.visible_shadow = False   # its shadow is already in the board render
        t = tile_obj('tile', cx, cy, -WELL)
        box = bbox_px(cam, [t]); bpy.data.objects.remove(t)
        reg['tile_region_px'] = set_border([box[0] - 10, box[1] - 8, box[2] + 16, box[3] + 16])
        reg['tile_cell_tl_px'] = proj(cam, (cx - 0.5, cy + 0.5, 0))
        reg['tile_face_px'] = [proj(cam, (cx + dx * (TILE / 2 - 0.05), cy + dy * (TILE / 2 - 0.05), TILE_T - WELL)) for dx, dy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        for ch in ONLY or (list(VALUES) + ['_']):
            out, fills = engraved_tile('' if ch == '_' else ch, VALUES.get(ch, 0))
            place_tile(out, fills, (cx, cy, -WELL))
            render(os.path.join(OUT, f'tile-{ch}.png'))
            for f in fills: bpy.data.objects.remove(f)
            bpy.data.objects.remove(out)
    elif PASS == 's4_rtiles':
        for o in list(scene.objects):
            if o.type == 'MESH':
                o.is_shadow_catcher = True
        for o in parts['ledge']:
            o.hide_render = True
        scene.objects['floor'].hide_render = True
        b = slots[3]['bbox_px']
        reg['rtile_region_px'] = set_border([b[0] - 14, b[1] - 10, b[2] + 20, b[3] + 12])
        for ch in ONLY or (list(VALUES) + ['_']):
            ob = rack_tile4(3, ch)
            render(os.path.join(OUT, f'rack-tile-{ch}.png'))
            for f in list(ob.children): bpy.data.objects.remove(f)
            bpy.data.objects.remove(ob)

elif PASS == 'inlays':
    spots = {'DL': (6, 6), 'TL': (8, 6), 'DW': (6, 8), 'TW': (8, 8), 'STAR': (7, 7)}
    build_board(skip=set(spots.values()) if POCKETS else ())
    studio(PLINTH_BOTTOM)
    cam = board_camera()
    board_registration(cam)
    crops = {}
    hc = 0.475 if POCKETS else 0.41
    for k, (c, r) in spots.items():
        obs = star_obj(c, r) if k == 'STAR' else (glyph_inlay(k, c, r) if EXP4 else [inlay_obj(k, c, r)])
        x, y = cell_center(c, r)
        q = [proj(cam, (x + dx * hc, y + dy * hc, 0.0 if POCKETS else 0.004)) for dx, dy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        cell_tl = proj(cam, (x - 0.5, y + 0.5, 0))
        crops[k] = {'cell': [c, r], 'box_px': [min(p[0] for p in q) + 1, min(p[1] for p in q) + 1,
                                               max(p[0] for p in q) - 1, max(p[1] for p in q) - 1], 'cell_tl_px': cell_tl}
    xs = [v['box_px'] for v in crops.values()]
    region = set_border([min(b[0] for b in xs) - 4, min(b[1] for b in xs) - 4, max(b[2] for b in xs) + 4, max(b[3] for b in xs) + 4])
    reg['inlays'] = crops; reg['region_px'] = region
    render(os.path.join(OUT, f'inlays_{VIEW}.png'))

elif PASS == 'tile':
    board = build_board()
    for o in board:
        o.is_shadow_catcher = True
    studio(PLINTH_BOTTOM)
    cam = board_camera()
    board_registration(cam)
    c, r = 7, 7
    x, y = cell_center(c, r)
    t = tile_obj('tile', x, y, 0.0)
    box = bbox_px(cam, [t], 0)
    region = set_border([box[0] - 10, box[1] - 8, box[2] + 18, box[3] + 18])
    reg['tile'] = {'cell': [c, r], 'region_px': region, 'cell_tl_px': proj(cam, (x - 0.5, y + 0.5, 0)),
                   'face_px': [proj(cam, (x + dx * (TILE / 2 - 0.05), y + dy * (TILE / 2 - 0.05), TILE_T)) for dx, dy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]}
    render(os.path.join(OUT, f'tile_{VIEW}.png'))

elif PASS == 'tileset':
    board = build_board()
    for o in board:
        o.is_shadow_catcher = True
    studio(PLINTH_BOTTOM)
    cam = board_camera()
    board_registration(cam)
    c, r = 7, 7
    x, y = cell_center(c, r)
    t = tile_obj('tile', x, y, 0.0)
    box = bbox_px(cam, [t], 0)
    bpy.data.objects.remove(t)
    region = set_border([box[0] - 10, box[1] - 8, box[2] + 18, box[3] + 18])
    reg['tile'] = {'cell': [c, r], 'region_px': region, 'cell_tl_px': proj(cam, (x - 0.5, y + 0.5, 0)),
                   'face_px': [proj(cam, (x + dx * (TILE / 2 - 0.05), y + dy * (TILE / 2 - 0.05), TILE_T)) for dx, dy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]}
    for ch in ONLY or (list(VALUES) + ['_']):
        out, fills = engraved_tile('' if ch == '_' else ch, VALUES.get(ch, 0))
        place_tile(out, fills, (x, y, 0.0))
        render(os.path.join(OUT, f'tile-{ch}.png'))
        for f in fills: bpy.data.objects.remove(f)
        bpy.data.objects.remove(out)
    PASS = 'tile'

elif PASS.startswith('rack'):
    parts = build_rack4() if EXP4 else (build_rack2() if RACK2 else build_rack())
    studio(0.0)
    # rack faces are vertical: add a soft frontal key so porcelain reads ivory, not grey
    d = bpy.data.lights.new('front', 'AREA'); d.size = 16; d.energy = 1000; d.color = (1.0, 0.98, 0.95)
    fo = bpy.data.objects.new('front', d); scene.collection.objects.link(fo)
    fo.location = (-4, -16, 7); fo.rotation_euler = (Vector((0, 0, 1)) - Vector(fo.location)).to_track_quat('-Z', 'Y').to_euler()
    ext_w = RACK_LEN + 2 * END_W + 0.8
    tilt = 90 - 24.0   # camera 24 degrees above the horizon
    t = math.radians(tilt)
    ext_h = 2.3 * math.sin(t) + 1.95 * math.cos(t) + 0.55
    if EXP4:
        ext_w = RACK_LEN + 2 * 0.62 + 0.5
        t = math.radians(TILT)
        ext_h = 1.9 * math.cos(t) + 0.9 * math.sin(t) + 0.5
        RS = 1.45   # player's rack drawn 1.45x the board's scale (as in reference 1), same camera angle and light
        res = int(round(RS * WIDTH * ext_w / (2 * OUTER + 1.6)))
        cam = camera('ortho', (0, 0, 0.4), ext_w, ext_h, TILT, res)
        reg['rack_camera_elevation_deg'] = 90 - TILT
        RACK_Y = -(OUTER + 0.95 + 0.06)                           # rack sits just in front of the board
        reg['rack_world_y'] = RACK_Y
        reg['board_grid_tl_px'] = proj(cam, (-HALF, HALF - RACK_Y, 0))
        reg['board_grid_br_px'] = proj(cam, (HALF, -HALF - RACK_Y, 0))
        reg['rack_scale_vs_board'] = RS
        reg['rack_back_top_px'] = proj(cam, (0, 0.95, 0.72))
    else:
        cam = camera('ortho', (0, 0, 1.05), ext_w, ext_h, tilt, WIDTH)
        reg['rack_camera_elevation_deg'] = 24.0
    reg['image_px'] = [scene.render.resolution_x, scene.render.resolution_y]
    allr = parts['back'] + parts['ends'] + [parts['base']] + parts['ledge']
    reg['rack_outer_px'] = bbox_px(cam, allr)
    slots = []
    for i in range(7):
        ob = rack_tile(i)
        bpy.context.view_layer.update()
        h = TILE / 2 - 0.05
        mw = ob.matrix_world
        face = [proj(cam, mw @ Vector(p)) for p in ((-h, 0, TILE - 0.05), (h, 0, TILE - 0.05), (h, 0, 0.05), (-h, 0, 0.05))]
        slots.append({'origin_px': proj(cam, mw @ Vector((0, 0, 0))), 'face_px': face})
        if PASS in ('rack_tile', 'rack_tileset') and i == 0:
            tile0 = ob
        elif PASS != 'rack_hero':
            bpy.data.objects.remove(ob)
    reg['slots'] = slots
    reg['ledge_top_px'] = (min(proj(cam, (0, -0.95, 0.46))[1], proj(cam, (0, -0.62, 0.46))[1]) if EXP4 else
                           min(proj(cam, (0, -0.95, 0.50))[1], proj(cam, (0, -0.55, 0.50))[1]))
    if PASS == 'rack_back':
        for o in parts['ledge']: o.hide_render = True
        render(os.path.join(OUT, 'rack_back.png'))
    elif PASS == 'rack_front':
        for o in parts['back'] + parts['ends'] + [parts['base']]:
            o.is_holdout = True
        scene.objects['floor'].hide_render = True
        render(os.path.join(OUT, 'rack_front.png'))
    elif PASS == 'rack_tileset':
        for o in parts['back'] + parts['ends'] + [parts['base']]:
            o.is_shadow_catcher = True
        for o in parts['ledge']: o.hide_render = True
        scene.objects['floor'].hide_render = True
        box = bbox_px(cam, [tile0], 0)
        region = set_border([box[0] - 14, box[1] - 10, box[2] + 22, box[3] + 10])
        reg['tile_region_px'] = region
        loc, rot = tile0.location.copy(), tile0.rotation_euler.copy()
        bpy.data.objects.remove(tile0)
        h = TILE / 2
        # flat tile (face up, letter up = +y) -> standing tile (face toward -y, letter up = +z),
        # spanning x[-h,h], y[0,TILE_T], z[0,TILE] like rack_tile()
        pre = Matrix.Translation((0, TILE_T, h)) @ Matrix.Rotation(math.radians(90), 4, 'X')
        for ch in ONLY or (list(VALUES) + ['_']):
            out, fills = engraved_tile('' if ch == '_' else ch, VALUES.get(ch, 0))
            place_tile(out, fills, loc, rot, pre)
            render(os.path.join(OUT, f'rack-tile-{ch}.png'))
            for f in fills: bpy.data.objects.remove(f)
            bpy.data.objects.remove(out)
        PASS = 'rack_tile'
    elif PASS == 'rack_tile':
        for o in parts['back'] + parts['ends'] + [parts['base']]:
            o.is_shadow_catcher = True
        for o in parts['ledge']: o.hide_render = True
        scene.objects['floor'].hide_render = True
        box = bbox_px(cam, [tile0], 0)
        region = set_border([box[0] - 14, box[1] - 10, box[2] + 22, box[3] + 10])
        reg['tile_region_px'] = region
        render(os.path.join(OUT, 'rack_tile.png'))
    else:
        render(os.path.join(OUT, 'rack_hero.png'))

with open(os.path.join(OUT, f'{PASS}_{VIEW}.json' if not PASS.startswith('rack') else f'{PASS}.json'), 'w') as f:
    json.dump(reg, f, indent=1)
print('DONE', PASS, VIEW)
