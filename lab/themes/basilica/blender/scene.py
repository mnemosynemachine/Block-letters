"""Tile & Error rendering lab: BASILICA theme (Roman/Gothic), built on the approved Jade pipeline.

Copied from lab/jade-001/blender/scene.py at f34816c (Experiment 005) and re-themed; the Jade original is
untouched. Only the s4_* passes (one 60-degree camera for board and rack) are maintained here.
  Carrara marble squares in pockets, a gilt-bronze lattice, walnut frame with gilt Gothic tracery
  (Grok IMG_0975), carved-marble gargoyle corner blocks (IMG_1148), a rose window carved across the
  centre with stained glass in its openings (IMG_0977), bonus squares of porphyry / lapis / verde antico /
  gold mosaic with gilt Gothic motifs, vellum-ivory tiles, walnut rack with arcade (IMG_0978) and spires (IMG_0979).

Original Jade docstring follows.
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
EXP5 = '--exp5' in args            # experiment 005: 002 jade + rack, every bonus a full stone square, sun-stone carving, wells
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

# ------------------------------------------------------------- BASILICA materials
BT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures')
def btex(nt, vec, file, scale, rot=0.0, offset=0.0, ext='REPEAT', noncolor=False, proj='BOX'):
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    mp.inputs['Location'].default_value = (offset, offset, offset)
    nt.links.new(vec, mp.inputs['Vector'])
    it = nt.nodes.new('ShaderNodeTexImage')
    it.image = bpy.data.images.load(os.path.join(BT, file), check_existing=True)
    if noncolor: it.image.colorspace_settings.name = 'Non-Color'
    it.projection = proj; it.projection_blend = 0.3 if proj == 'BOX' else 0.0; it.extension = ext
    nt.links.new(mp.outputs['Vector'], it.inputs['Vector'])
    return it

def marble_material(name='marble', tone=1.0):
    """Statuary Carrara (Grok IMG_0968): one 1408 px swatch spans ~8 squares; translucent, honed then waxed."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
    it = btex(nt, vec, 'marble.jpg', 1 / 8.0, 0.35, 0.21)
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.55; hs.inputs['Value'].default_value = 0.93 * tone
    nt.links.new(it.outputs['Color'], hs.inputs['Color'])
    warm = mix(nt, 0.12, hs.outputs['Color'], (0.96, 0.92, 0.84), 'MULTIPLY')
    nt.links.new(warm, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.16
    p.inputs['Subsurface Weight'].default_value = 0.25
    p.inputs['Subsurface Radius'].default_value = (1.0, 0.9, 0.8)
    p.inputs['Subsurface Scale'].default_value = 0.04
    p.inputs['Coat Weight'].default_value = 0.25; p.inputs['Coat Roughness'].default_value = 0.08
    fine = noise(nt, vec, 55.0, 4, 0.5)
    nt.links.new(bump(nt, fine.outputs['Fac'], 0.03, 0.004), p.inputs['Normal'])
    return m

def walnut_material(name='walnut', rot=0.0, tone=1.0):
    """French-polished walnut (Grok IMG_0969); rot turns the grain to run along each frame member."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
    it = btex(nt, vec, 'walnut.jpg', 1 / 7.0, rot, 0.11)
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 1.55 * tone; hs.inputs['Saturation'].default_value = 1.1
    nt.links.new(it.outputs['Color'], hs.inputs['Color'])
    nt.links.new(hs.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.45
    p.inputs['Coat Weight'].default_value = 0.35; p.inputs['Coat Roughness'].default_value = 0.22
    nt.links.new(bump(nt, it.outputs['Color'], 0.05, 0.004), p.inputs['Normal'])
    return m

def gilt_nodes(nt, p, vec, rough=0.24):
    """Mercury-gilt bronze: warm gold, slightly uneven burnish."""
    n = noise(nt, vec, 14.0, 6, 0.6, 0.4)
    r = ramp(nt, [(0.3, (0.80, 0.56, 0.24)), (0.7, (0.98, 0.78, 0.42))])
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough - 0.08; rr.inputs['To Max'].default_value = rough + 0.1
    nt.links.new(n.outputs['Fac'], rr.inputs['Value'])
    return r.outputs['Color'], rr.outputs['Result']

def gilt_material(name='gilt', rough=0.24):
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
    col, rg = gilt_nodes(nt, p, vec, rough)
    nt.links.new(col, p.inputs['Base Color']); nt.links.new(rg, p.inputs['Roughness'])
    p.inputs['Metallic'].default_value = 1.0
    return m

def tracery_material(file='tracery-band.png', cut=0.42):
    """Frame relief: the raised Gothic tracery (height >= cut) is gilt; the sunk ground stays walnut.
    The same height map drives the displacement (via UV), so gold and relief always agree."""
    m, nt, p = node_mat('tracery')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(os.path.join(BT, file), check_existing=True)
    it.image.colorspace_settings.name = 'Non-Color'; it.extension = 'REPEAT'
    nt.links.new(tc.outputs['UV'], it.inputs['Vector'])
    k = ramp(nt, [(cut - 0.06, (0, 0, 0)), (cut + 0.04, (1, 1, 1))])
    nt.links.new(it.outputs['Color'], k.inputs['Fac'])
    w = btex(nt, tc.outputs['Object'], 'walnut.jpg', 1 / 7.0, 0.0, 0.11)
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 1.2
    nt.links.new(w.outputs['Color'], hs.inputs['Color'])
    gold, grough = gilt_nodes(nt, p, tc.outputs['Object'], 0.26)
    # burnished highs, darker antique gold in the deeper mouldings
    shade = ramp(nt, [(cut, (0.55, 0.55, 0.55)), (0.95, (1, 1, 1))])
    nt.links.new(it.outputs['Color'], shade.inputs['Fac'])
    gold = mix(nt, 1.0, gold, shade.outputs['Color'], 'MULTIPLY')
    nt.links.new(mix(nt, k.outputs['Color'], hs.outputs['Color'], gold), p.inputs['Base Color'])
    met = nt.nodes.new('ShaderNodeMath'); met.operation = 'MULTIPLY'; met.inputs[1].default_value = 1.0
    nt.links.new(k.outputs['Color'], met.inputs[0]); nt.links.new(met.outputs[0], p.inputs['Metallic'])
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = 0.40; rm.inputs['To Max'].default_value = 0.26
    nt.links.new(k.outputs['Color'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value = 0.0
    return m

def vellum_material():
    """Tile body: warm ivory with the faint fibrous cloud of vellum (Grok IMG_0970), polished like bone."""
    m, nt, p = node_mat('vellum')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    it = btex(nt, tc.outputs['Object'], 'vellum.jpg', 1 / 1.4, 0.0, 0.3)
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.75; hs.inputs['Value'].default_value = 1.08
    nt.links.new(it.outputs['Color'], hs.inputs['Color'])
    nt.links.new(hs.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.34
    p.inputs['Subsurface Weight'].default_value = 0.3
    p.inputs['Subsurface Radius'].default_value = (1.0, 0.85, 0.65)
    p.inputs['Subsurface Scale'].default_value = 0.03
    p.inputs['Coat Weight'].default_value = 0.35; p.inputs['Coat Roughness'].default_value = 0.14
    fine = noise(nt, tc.outputs['Object'], 70.0, 3, 0.5)
    nt.links.new(bump(nt, fine.outputs['Fac'], 0.03, 0.004), p.inputs['Normal'])
    return m

def bstone(name, file, rough, coat, sat=1.0, val=1.0, metallic=0.0, bump_s=0.0, scale=1.0):
    """A bonus square of one stone: the whole swatch is mapped once onto each square (Generated coords)."""
    m, nt, p = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    it = btex(nt, tc.outputs['Generated'], file, scale, 0.0, 0.0, 'MIRROR', proj='FLAT')
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
    nt.links.new(it.outputs['Color'], hs.inputs['Color'])
    nt.links.new(hs.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metallic
    p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = 0.06
    if bump_s:
        nt.links.new(bump(nt, it.outputs['Color'], bump_s, 0.01), p.inputs['Normal'])
    return m

def smalti_material():
    """DL: Byzantine gold-glass smalti (after Grok IMG_0974): ~7 x 7 hand-cut tesserae per square, each
    tilted and toned a little differently, set in dark grout."""
    m, nt, p = node_mat('smalti')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (7, 7, 7)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.distance = 'CHEBYCHEV'; vor.inputs['Randomness'].default_value = 0.35
    nt.links.new(mp.outputs['Vector'], vor.inputs['Vector'])
    edge = nt.nodes.new('ShaderNodeTexVoronoi'); edge.feature = 'DISTANCE_TO_EDGE'; edge.distance = 'CHEBYCHEV'; edge.inputs['Randomness'].default_value = 0.35
    nt.links.new(mp.outputs['Vector'], edge.inputs['Vector'])
    tone = ramp(nt, [(0.0, (0.62, 0.40, 0.12)), (0.5, (0.90, 0.66, 0.28)), (1.0, (1.0, 0.82, 0.46))])
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vor.outputs['Color'], sep.inputs[0])
    nt.links.new(sep.outputs[0], tone.inputs['Fac'])
    img = btex(nt, tc.outputs['Generated'], 'gold-mosaic.jpg', 1.0, 0.0, 0.0, 'MIRROR', proj='FLAT')
    col = mix(nt, 0.35, tone.outputs['Color'], img.outputs['Color'], 'MULTIPLY')
    grout = ramp(nt, [(0.03, (1, 1, 1)), (0.07, (0, 0, 0))])
    nt.links.new(edge.outputs['Distance'], grout.inputs['Fac'])
    col = mix(nt, grout.outputs['Color'], col, (0.10, 0.08, 0.06))
    nt.links.new(col, p.inputs['Base Color'])
    met = ramp(nt, [(0.03, (0, 0, 0)), (0.07, (1, 1, 1))]); nt.links.new(edge.outputs['Distance'], met.inputs['Fac'])
    nt.links.new(met.outputs['Color'], p.inputs['Metallic'])
    rg = ramp(nt, [(0.0, (0.12, 0.12, 0.12)), (1.0, (0.34, 0.34, 0.34))]); nt.links.new(sep.outputs[1], rg.inputs['Fac'])
    nt.links.new(rg.outputs['Color'], p.inputs['Roughness'])
    # every tessera tilted a little: bump from its random colour plus the grout groove
    h = nt.nodes.new('ShaderNodeMath'); h.operation = 'ADD'
    nt.links.new(sep.outputs[2], h.inputs[0]); nt.links.new(edge.outputs['Distance'], h.inputs[1])
    nt.links.new(bump(nt, h.outputs[0], 0.35, 0.02), p.inputs['Normal'])
    return m

MAT['marble'] = marble_material()
MAT['marble_dim'] = marble_material('marble_dim', 0.86)
MAT['jade'] = MAT['walnut'] = walnut_material()
MAT['walnut_r'] = walnut_material('walnut_r', math.pi / 2)
MAT['jade_deep'] = walnut_material('walnut_deep', 0.0, 0.75)
MAT['gilt'] = gilt_material()
MAT['porcelain'] = vellum_material()
MAT['porphyry'] = bstone('porphyry', 'porphyry.jpg', 0.12, 0.6, 1.15, 1.05)          # TW: imperial porphyry
MAT['lapis'] = bstone('lapis', 'lapis.jpg', 0.14, 0.6, 1.0, 1.15)                    # DW: lapis lazuli with pyrite
MAT['verde'] = bstone('verde', 'verde-antico.jpg', 0.14, 0.55, 1.15, 0.80)           # TL: verde antico
MAT['goldmosaic'] = smalti_material()   # DL: gold-glass mosaic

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
        verts = [[bm.verts.new((*fn(span * i / nx, Hh * j / ny), FRAME_TOP - 0.005)) for i in range(nx + 1)] for j in range(ny + 1)]
        for j in range(ny):
            for i in range(nx):
                f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
                for loop, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    loop[uv].uv = (reps * (i + du) / nx, (j + dv) / ny)
        bm.normal_update(); bm.faces.ensure_lookup_table()
        if bm.faces[0].normal.z < 0:
            for f in bm.faces: f.normal_flip()
        ob = new_obj(f'relief_{side}', bm, 'jade')
        d = ob.modifiers.new('displace', 'DISPLACE')
        d.texture = _relief_tex; d.texture_coords = 'UV'; d.direction = 'Z'; d.mid_level = 0.0; d.strength = 0.26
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

def displaced_square(name, cx, cy, size, z0, hmap, strength, mat, n=260, detail=None):
    """A square grid displaced upward by a greyscale height map (white = high), UV-mapped once."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    vs = [[bm.verts.new((cx - size / 2 + size * i / n, cy - size / 2 + size * j / n, z0)) for i in range(n + 1)] for j in range(n + 1)]
    for j in range(n):
        for i in range(n):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for loop, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                loop[uv].uv = ((i + du) / n, (j + dv) / n)
    ob = new_obj(name, bm, mat)
    img = bpy.data.images.load(os.path.join(BT, hmap), check_existing=True); img.colorspace_settings.name = 'Non-Color'
    tx = bpy.data.textures.new(name + '_h', 'IMAGE'); tx.image = img; tx.extension = 'EXTEND'
    d = ob.modifiers.new('displace', 'DISPLACE'); d.texture = tx; d.texture_coords = 'UV'; d.direction = 'Z'; d.mid_level = 0.0; d.strength = strength
    return ob

def gargoyle_material():
    """Corner medallion: carved Carrara; the sharp Grok render adds tool-mark detail and darkens the undercuts."""
    m = MAT['marble'].copy(); m.name = 'marble_gargoyle'
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(os.path.join(BT, 'gargoyle-detail.png'), check_existing=True)
    it.image.colorspace_settings.name = 'Non-Color'
    nt.links.new(tc.outputs['UV'], it.inputs['Vector'])
    ao = ramp(nt, [(0.0, (0.35, 0.33, 0.30)), (0.55, (1, 1, 1))])
    nt.links.new(it.outputs['Color'], ao.inputs['Fac'])
    bc = p.inputs['Base Color']; src = bc.links[0].from_socket
    nt.links.new(mix(nt, 1.0, src, ao.outputs['Color'], 'MULTIPLY'), bc)
    nt.links.new(bump(nt, it.outputs['Color'], 0.35, 0.02), p.inputs['Normal'])
    p.inputs['Roughness'].default_value = 0.32; p.inputs['Coat Weight'].default_value = 0.05
    return m

def rose_material():
    """Marble carved with the rose window. 'carve' (0 = surface, 1 = deepest) picks the floor of each
    opening, which is set with stained glass: a cell pattern of ruby, sapphire, amber and green, polished."""
    m = MAT['marble'].copy(); m.name = 'marble_rose'
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'carve'; at.attribute_type = 'GEOMETRY'
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 3.2
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    glass = ramp(nt, [(0.0, (0.085, 0.006, 0.012)), (0.3, (0.012, 0.022, 0.085)), (0.55, (0.10, 0.045, 0.006)),
                      (0.75, (0.008, 0.045, 0.022)), (0.88, (0.05, 0.01, 0.06))])   # deep, dark jewel glass: reads as a window, not a bonus
    glass.color_ramp.interpolation = 'CONSTANT'
    nt.links.new(vor.outputs['Color'], glass.inputs['Fac'])
    gm = ramp(nt, [(0.45, (0, 0, 0)), (0.6, (1, 1, 1))])     # only the floors of the openings
    nt.links.new(at.outputs['Fac'], gm.inputs['Fac'])
    shade = ramp(nt, [(0.0, (1, 1, 1)), (0.6, (0.80, 0.78, 0.74))])   # tool-worked sides a little greyer
    nt.links.new(at.outputs['Fac'], shade.inputs['Fac'])
    bc = p.inputs['Base Color']; src = bc.links[0].from_socket
    stone = mix(nt, 1.0, src, shade.outputs['Color'], 'MULTIPLY')
    nt.links.new(mix(nt, gm.outputs['Color'], stone, glass.outputs['Color']), bc)
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = 0.18; rm.inputs['To Max'].default_value = 0.06
    nt.links.new(gm.outputs['Color'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], p.inputs['Roughness'])
    return m

def build_board(coll=None, skip=()):
    """BASILICA board: walnut case, gilt tracery frame, gargoyle corners, Carrara field with the rose window."""
    global TRACERY, GARGOYLE
    TRACERY = tracery_material(); GARGOYLE = gargoyle_material()
    obs = []
    obs.append(box_obj('plinth', (-OUTER - 0.12, -OUTER - 0.12, PLINTH_BOTTOM, OUTER + 0.12, OUTER + 0.12, SLAB_BOTTOM + 0.02), 'jade_deep', 0.05))
    obs.append(box_obj('slab', (-OUTER, -OUTER, SLAB_BOTTOM, OUTER, OUTER, -0.055 - WELL), 'walnut', 0.06))
    # gilt plinth moulding (a bead between plinth and case)
    obs.append(box_obj('plinth_bead', (-OUTER - 0.05, -OUTER - 0.05, SLAB_BOTTOM - 0.02, OUTER + 0.05, OUTER + 0.05, SLAB_BOTTOM + 0.1), 'gilt', 0.04, 3))
    inner = HALF + LIP
    for nm, b, mt in (('frame_s', (-OUTER, -OUTER, -0.2, OUTER, -inner, FRAME_TOP), 'walnut'),
                      ('frame_n', (-OUTER, inner, -0.2, OUTER, OUTER, FRAME_TOP), 'walnut'),
                      ('frame_w', (-OUTER, -inner, -0.2, -inner, inner, FRAME_TOP), 'walnut_r'),
                      ('frame_e', (inner, -inner, -0.2, OUTER, inner, FRAME_TOP), 'walnut_r')):
        obs.append(box_obj(nm, b, mt, 0.05, 3))
    # gilt fillet around the playing field (stays outside the 15x15 squares)
    for nm, b in (('lip_s', (-inner, -inner, -0.2, inner, -HALF, -0.04)), ('lip_n', (-inner, HALF, -0.2, inner, inner, -0.04)),
                  ('lip_w', (-inner, -HALF, -0.2, -HALF, HALF, -0.04)), ('lip_e', (HALF, -HALF, -0.2, inner, HALF, -0.04))):
        obs.append(box_obj(nm, b, 'gilt', 0.015))
    # 225 individually set marble squares; inside the rose they are carved with the window
    bm = bmesh.new()
    sun = load_height(SUN) if SUN else None; bm_r = bmesh.new()
    g = (1 - CELL) / 2
    for r in range(N):
        for c in range(N):
            x0 = -HALF + c + g; y0 = HALF - r - 1 + g
            if (c, r) in skip:
                continue
            if sun is not None and math.hypot(x0 + CELL / 2, y0 + CELL / 2) < SUN_R + 0.7:
                relief_box(bm_r, sun, x0, y0, x0 + CELL, y0 + CELL, -0.2, n=56)
                continue
            add_box(bm, x0, y0, -0.2, x0 + CELL, y0 + CELL, 0.0)
    cells = new_obj('cells', bm, 'marble', 0.018, 2)
    obs.append(cells)
    if sun is not None:
        cr = new_obj('cells_sun', bm_r, rose_material(), 0.0, 2)
        obs.append(cr)
    cells.location.z -= WELL
    if sun is not None: cr.location.z -= WELL
    bm = bmesh.new(); lw = 0.07
    for k in range(N + 1):
        t = -HALF + k
        add_box(bm, t - lw / 2, -HALF, -0.2, t + lw / 2, HALF, 0.0)
        add_box(bm, -HALF, t - lw / 2, -0.2, HALF, t + lw / 2, 0.0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    obs.append(new_obj('lattice', bm, 'gilt', 0.012, 2))
    # gilt Gothic tracery on walnut along each frame side (Grok IMG_0975, one seamless period repeated)
    band = FRAME - 0.3
    run = 2 * (OUTER - CORNER) - 0.3
    span = run
    mid = inner + FRAME / 2
    sides = {
        's': lambda a, b: (-span / 2 + a, -mid - band / 2 + b),
        'n': lambda a, b: (span / 2 - a, mid + band / 2 - b),
        'w': lambda a, b: (-mid - band / 2 + b, span / 2 - a),
        'e': lambda a, b: (mid + band / 2 - b, -span / 2 + a),
    }
    for k, fn in sides.items():
        for o in relief_panels(k, fn, span, band):
            o.data.materials.clear(); o.data.materials.append(TRACERY)
            o.modifiers['displace'].strength = 0.20
            obs.append(o)
    # corner blocks: walnut pedestal, gilt bead, carved-marble gargoyle medallion (Grok IMG_1148 redo)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (OUTER - CORNER / 2), sy * (OUTER - CORNER / 2)
            h = CORNER / 2
            obs.append(box_obj('corner', (cx - h, cy - h, -0.2, cx + h, cy + h, 0.50), 'walnut', 0.05, 3))
            t = h - 0.08
            obs.append(box_obj('corner_bead', (cx - t, cy - t, 0.48, cx + t, cy + t, 0.56), 'gilt', 0.03, 3))
            t2 = t - 0.06
            o = displaced_square('corner_gargoyle', cx, cy, 2 * t2, 0.555, 'gargoyle-height.png', 0.16, GARGOYLE)
            # the medallion faces the player on every corner (as a carver would set them)
            obs.append(o)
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

_MOTIF = {}
def motif_pixels(kind, n=96):
    """Gilt Gothic motifs, drawn as outlines on an n x n raster (white = metal). No text anywhere:
    TW quatrefoil, DW cross botonny, TL trefoil, START eight-petal rosette."""
    if kind in _MOTIF: return _MOTIF[kind]
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    S = 4; N = n * S; c = N / 2
    im = Image.new('L', (N, N), 0); d = ImageDraw.Draw(im)
    circ = lambda x, y, r, f=255: d.ellipse((x - r, y - r, x + r, y + r), fill=f)
    if kind == 'TW':
        for a in range(4):
            circ(c + 0.205 * N * math.cos(a * math.pi / 2), c + 0.205 * N * math.sin(a * math.pi / 2), 0.19 * N)
        d.rectangle((c - 0.12 * N, c - 0.12 * N, c + 0.12 * N, c + 0.12 * N), fill=255)
    elif kind == 'DW':
        w = 0.085 * N
        d.rectangle((c - w, c - 0.30 * N, c + w, c + 0.30 * N), fill=255); d.rectangle((c - 0.30 * N, c - w, c + 0.30 * N, c + w), fill=255)
        for a in range(4):
            ux, uy = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
            circ(c + 0.36 * N * ux, c + 0.36 * N * uy, 0.075 * N)
            for s in (-1, 1):
                circ(c + 0.30 * N * ux - s * 0.085 * N * uy, c + 0.30 * N * uy + s * 0.085 * N * ux, 0.07 * N)
    elif kind == 'TL':
        for a in range(3):
            t = -math.pi / 2 + a * 2 * math.pi / 3
            circ(c + 0.19 * N * math.cos(t), c + 0.035 * N + 0.19 * N * math.sin(t), 0.18 * N)
        d.ellipse((c - 0.1 * N, c - 0.065 * N, c + 0.1 * N, c + 0.135 * N), fill=255)
    elif kind == 'START':
        for a in range(8):
            t = a * math.pi / 4
            circ(c + 0.25 * N * math.cos(t), c + 0.25 * N * math.sin(t), 0.12 * N)
        circ(c, c, 0.25 * N)
    full = im
    inner = full.filter(ImageFilter.MinFilter(4 * S + 1))
    out = ImageChops.subtract(full, inner)
    if kind == 'START':   # gilt boss in the middle of the rosette
        d2 = ImageDraw.Draw(out); d2.ellipse((c - 0.09 * N, c - 0.09 * N, c + 0.09 * N, c + 0.09 * N), fill=255)
    if kind == 'TW':      # a small boss at the heart of the quatrefoil
        d2 = ImageDraw.Draw(out); d2.ellipse((c - 0.05 * N, c - 0.05 * N, c + 0.05 * N, c + 0.05 * N), fill=255)
    out = out.resize((n, n), Image.LANCZOS)
    a = out.load()
    _MOTIF[kind] = {(i, n - 1 - j) for j in range(n) for i in range(n) if a[i, j] > 110}
    return _MOTIF[kind]

BSTONE = {'TW': 'porphyry', 'DW': 'lapis', 'TL': 'verde', 'DL': 'goldmosaic', 'START': 'lapis'}
def glyph_inlay(kind, c, r):
    """BASILICA: every bonus square is a full square of its own stone, set in its own pocket, with a
    flush gilt-bronze Gothic motif let into the stone (no text): TW porphyry + quatrefoil, DW lapis +
    cross botonny, TL verde antico + trefoil, DL gold-glass mosaic, start (H8) lapis + rosette."""
    x, y = cell_center(c, r)
    s = CELL
    bm = bmesh.new(); add_box(bm, x - s / 2, y - s / 2, -0.2, x + s / 2, y + s / 2, 0.0)
    out = [new_obj('inlay_' + kind, bm, BSTONE[kind], 0.018, 2)]
    if kind != 'DL':
        n = 96; size = 0.80; px = size / n
        out.append(mask_relief('inlay_gilt_' + kind, motif_pixels(kind, n), lambda a, b: (x - size / 2 + a, y - size / 2 + b),
                               px, -0.003, 0.0055, 'gilt', 0.0015))
    return out

def star_obj(c, r):
    return glyph_inlay('START', c, r)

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
    pixels, L = meander_pixels(units)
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
    pix2, L2 = meander_pixels(u2)
    sp2 = L2 * px2
    lm = mask_relief('ledge_meander', pix2, lambda a, b: (-sp2 / 2 + a, b), px2, 0, 0.04, 'jade', 0.01)
    lm.rotation_euler = (math.radians(90), 0, 0)
    lm.location = (0, -0.95, 0.07)
    ledge.append(lm)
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

def displaced_rect(name, w, h, hmap, strength, mat, reps=1, nx=600, ny=80):
    """Flat w x h panel in XY (centred, z = 0) displaced +Z by a repeating height map (u repeats reps times)."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    vs = [[bm.verts.new((-w / 2 + w * i / nx, -h / 2 + h * j / ny, 0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for loop, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                loop[uv].uv = (reps * (i + du) / nx, (j + dv) / ny)
    ob = new_obj(name, bm, mat)
    img = bpy.data.images.load(os.path.join(BT, hmap), check_existing=True); img.colorspace_settings.name = 'Non-Color'
    tx = bpy.data.textures.new(name + '_h', 'IMAGE'); tx.image = img; tx.extension = 'REPEAT'
    d = ob.modifiers.new('displace', 'DISPLACE'); d.texture = tx; d.texture_coords = 'UV'; d.direction = 'Z'; d.mid_level = 0.0; d.strength = strength
    return ob

def build_rack_basilica():
    """BASILICA rack: walnut trough on a gilt bead; marble Gothic arcade (Grok IMG_0978) along the back wall,
    gilt tracery (IMG_0975) along the ledge top the player looks down on, walnut end pedestals with gilt caps
    and carved spires (IMG_0979). Slots, lean and ledge line are the Jade 005 rack's, so registration is unchanged."""
    parts = {}
    hl = RACK_LEN / 2
    E = 0.85
    parts['base'] = box_obj('rack_base', (-hl - E, -0.95, 0, hl + E, 0.95, BASE_H), 'walnut', 0.05, 3)
    back = [box_obj('rack_back', (-hl, 0.42, BASE_H - 0.02, hl, 0.86, 1.30), 'walnut', 0.04, 3),
            box_obj('rack_back_cap', (-hl - 0.02, 0.40, 1.28, hl + 0.02, 0.90, 1.36), 'walnut', 0.025, 3),
            box_obj('rack_back_bead', (-hl - 0.02, 0.36, 1.30, hl + 0.02, 0.44, 1.38), 'gilt', 0.02, 3),
            box_obj('rack_bead', (-hl - E - 0.03, -0.98, 0.0, hl + E + 0.03, 0.98, 0.07), 'gilt', 0.025, 3)]
    ah = 0.86; aspect = 1592 / 395; reps = max(1, round((2 * hl - 0.1) / (ah * aspect)))
    arc = displaced_rect('rack_arcade', 2 * hl - 0.1, ah, 'arcade-band.png', 0.07, 'marble', reps, 900, 120)
    arc.rotation_euler = (math.radians(90), 0, 0); arc.location = (0, 0.415, BASE_H + 0.03 + ah / 2)
    back.append(arc)
    parts['back'] = back
    ends = []
    for sgn in (-1, 1):
        x0, x1 = sorted((sgn * hl, sgn * (hl + E)))
        cx = (x0 + x1) / 2
        ends.append(box_obj('rack_end', (x0, -0.95, BASE_H - 0.02, x1, 0.95, 0.95), 'walnut_r', 0.05, 3))
        ends.append(box_obj('rack_end_bead', (cx - 0.36, -0.41, 0.95, cx + 0.36, 0.31, 1.02), 'gilt', 0.02, 3))
        ends.append(box_obj('rack_end_cap', (x0 + 0.06, -0.89, 0.93, x1 - 0.06, 0.89, 1.01), 'walnut_r', 0.025, 3))
        # the end tops repeat the board's corner medallion: carved-marble gargoyle in a gilt bead
        ends.append(displaced_square('rack_gargoyle', cx, -0.05, 0.62, 1.005, 'gargoyle-height.png', 0.07, GARGOYLE, 180))
    parts['ends'] = ends
    ledge = [box_obj('rack_ledge', (-hl, -0.95, 0, hl, -0.55, 0.50), 'walnut', 0.04, 3)]
    th = 0.30; reps2 = max(1, round((2 * hl - 0.1) / (th * 1170 / 340)))
    tr = displaced_rect('ledge_tracery', 2 * hl - 0.1, th, 'tracery-band.png', 0.045, TRACERY, reps2, 1400, 60)
    tr.location = (0, -0.75, 0.50)
    ledge.append(tr)
    lf = displaced_rect('ledge_front', 2 * hl - 0.1, 0.32, 'tracery-band.png', 0.03, TRACERY, reps2 + 1, 1400, 60)
    lf.rotation_euler = (math.radians(90), 0, 0); lf.location = (0, -0.952, 0.27)
    ledge.append(lf)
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
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'jade-001', 'fonts', 'Cinzel-Black.ttf')   # shared, read-only
VALUES = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ', [1,3,3,2,1,4,2,4,1,8,5,1,3,1,1,3,10,1,1,1,1,4,4,8,4,10]))
ENGRAVE_D = 0.045      # depth of the cut below the tile face
ENAMEL_D = 0.012       # enamel sits this far below the face, so the cut walls catch light
_font = None
_enamel = None

def enamel_material():
    m, nt, p = node_mat('enamel')
    p.inputs['Base Color'].default_value = (0.012, 0.022, 0.018, 1)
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
    area('key', (-16, 14, 26), 14 if not LOOK2 else 9, 5200 * (1.25 if LOOK2 else 1), (1.0, 0.97, 0.92))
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
WELL = 0.10 if ('--wells' in args or EXP5) else 0.0   # 004b: every square is a pocket this deep; tiles drop in
RS4 = 1.25                          # the player's rack is a larger piece than the board tiles
RACK_Y4 = -(OUTER + 0.95 * RS4 + 0.9)

def build_scene4(rack=True):
    """Board with every bonus square physically inlaid (no overlays, no text), plus the rack
    in front of it, so one camera sees both exactly as a seated player would."""
    skip = set(BONUS4) | {(7, 7)}   # BASILICA: every bonus square and the start square are separate stones
    build_board(skip=skip)
    for (c, r), k in BONUS4.items():
        for o in glyph_inlay(k, c, r):
            o.location.z -= WELL
    for o in star_obj(7, 7):
        o.location.z -= WELL
    parts = None
    if rack:
        parts = build_rack_basilica()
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
    rx = (RACK_LEN / 2 + 0.85) * RS4
    for sx in (-1, 1):
        for y in (-0.95, 0.95):
            for z in (0, 1.0):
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
    word = [('N', 5, 7), ('A', 6, 7), ('V', 7, 7), ('E', 8, 7), ('V', 7, 6), ('A', 7, 8), ('U', 7, 9), ('L', 7, 10), ('T', 7, 11)]
    for ch, c, r in word:
        x, y = cell_center(c, r)
        out, fills = engraved_tile(ch, VALUES[ch]); place_tile(out, fills, (x, y, -WELL))
    for i, ch in enumerate('GOTHICS'):
        rack_tile4(i, ch)
    reg['elev'] = ELEV
    reg['grid_intrusions'] = grid_clearance_report()
    print('GRID INTRUSIONS', reg['grid_intrusions'])
    render(os.path.join(OUT, f'scene4_demo_{int(ELEV)}.png'))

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
