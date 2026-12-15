# Foundry theme for lab/jade-001/blender/scene.py (--theme foundry).
#
# Run through lab/themes/foundry/blender/run.py, which executes the shared lab/jade-001/blender/scene.py
# (unchanged on disk) with a few theme hooks inserted in memory. This file is exec()'d in scene.py's module
# namespace right after the shared material helpers (node_mat, ramp, noise, mix, bump, image_color) are defined. Geometry helpers
# (new_obj, add_box, box_obj, mask_relief, ...) are defined later in scene.py; the functions here only call
# them at build time, so that is fine.
#
# Look: an engraved metal object. Blued-steel body and pockets with an engine-turned (guilloche) centre
# cut through the bluing to bright steel; sterling-silver frame with a chased scroll border whose recesses
# are oxidised dark; riveted corner plates carrying rose-gold gears; brushed-nickel tiles with letters cut
# and filled with black enamel. Bonus squares are each a full square of their own metal with an engraved
# mark (no text): TW rose gold + gear, DW damascus + diamond, TL heat-tinted titanium + nested squares, DL copper
# verdigris (plain). Titanium heat tint and blued steel are physical thin-film interference, not paint.
import math as _m

FD_WORLD = float(opt('--fd-world', 0.12))   # world strength for the metal theme
FD_GUIL_R = 5.6          # guilloche field radius in squares, centred on H8

def _tc(nt):
    return nt.nodes.new('ShaderNodeTexCoord')

def _img(nt, vec, file, scale=1.0, loc=(0.0, 0.0), ext='REPEAT', noncolor=False, proj='FLAT'):
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    mp.inputs['Location'].default_value = (loc[0], loc[1], 0)
    nt.links.new(vec, mp.inputs['Vector'])
    it = nt.nodes.new('ShaderNodeTexImage')
    it.image = bpy.data.images.load(os.path.join(TEX, file), check_existing=True)
    if noncolor:
        it.image.colorspace_settings.name = 'Non-Color'
    it.extension = ext; it.projection = proj
    nt.links.new(mp.outputs['Vector'], it.inputs['Vector'])
    return it

def _math(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]

def _maprange(nt, v, a0, a1, b0, b1, clamp=True):
    n = nt.nodes.new('ShaderNodeMapRange')
    n.inputs['From Min'].default_value = a0; n.inputs['From Max'].default_value = a1
    n.inputs['To Min'].default_value = b0; n.inputs['To Max'].default_value = b1
    n.clamp = clamp
    nt.links.new(v, n.inputs['Value'])
    return n.outputs['Result']

STEEL = (0.56, 0.57, 0.59)
SILVER = (0.96, 0.95, 0.92)
NICKEL = (0.74, 0.71, 0.66)
ROSE = (0.86, 0.50, 0.40)

def fd_blued(name='blued_steel', guil=False, film=168.0):
    """Polished steel under a magnetite film: the blue is thin-film interference (Cycles thin film,
    168 nm at IOR 2.4 = second-order royal blue, chosen from a measured 20-400 nm swatch strip).
    guil: the centre is engine-turned, and each cut removes the film, showing bright steel."""
    m, nt, p = node_mat(name)
    ob = _tc(nt).outputs['Object']
    p.inputs['Base Color'].default_value = (0.36, 0.37, 0.39, 1)   # darker than bare steel: the film absorbs
    p.inputs['Metallic'].default_value = 1.0
    p.inputs['Thin Film IOR'].default_value = 2.4
    # slight thickness variation (hand-blued pieces are never perfectly even) from Grok's blued swatch
    tex = _img(nt, ob, 'blued-steel.jpg', 1 / 6.0, noncolor=True)
    fv = _maprange(nt, tex.outputs['Color'], 0.0, 0.35, film - 7, film + 7)
    rough = _maprange(nt, tex.outputs['Color'], 0.0, 0.35, 0.16, 0.24)
    if guil:
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / (2 * FD_GUIL_R), 1 / (2 * FD_GUIL_R), 1)
        mp.inputs['Location'].default_value = (0.5, 0.5, 0); nt.links.new(ob, mp.inputs['Vector'])
        it = nt.nodes.new('ShaderNodeTexImage')
        it.image = bpy.data.images.load(os.path.join(TEX, 'guilloche.png'), check_existing=True)
        it.image.colorspace_settings.name = 'Non-Color'; it.extension = 'CLIP'
        nt.links.new(mp.outputs['Vector'], it.inputs['Vector'])
        cut = it.outputs['Color']
        keep = _math(nt, 'SUBTRACT', 1.0, cut)
        fv = _math(nt, 'MULTIPLY', fv, keep)                           # no film in the cut
        rough = _math(nt, 'ADD', rough, _math(nt, 'MULTIPLY', cut, 0.12))
        bc = mix(nt, cut, (0.36, 0.37, 0.39), STEEL)                    # bright bare steel in the cuts
        nt.links.new(bc, p.inputs['Base Color'])
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.6; b.inputs['Distance'].default_value = 0.004
        b.invert = True; nt.links.new(cut, b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    nt.links.new(fv, p.inputs['Thin Film Thickness'])
    nt.links.new(rough, p.inputs['Roughness'])
    return m

def fd_silver(name='sterling', engraved=True, rough=0.16):
    """Sterling silver with Grok's hand-engraved scroll (IMG_1137) as a fine bump and a faint tarnish in it."""
    m, nt, p = node_mat(name)
    ob = _tc(nt).outputs['Object']
    p.inputs['Metallic'].default_value = 1.0
    p.inputs['Roughness'].default_value = rough
    if engraved:
        it = _img(nt, ob, 'engraved-silver.jpg', 1 / 2.2, noncolor=True)
        col = mix(nt, _maprange(nt, it.outputs['Color'], 0.25, 0.75, 1.0, 0.0), SILVER, (0.55, 0.52, 0.47))
        nt.links.new(col, p.inputs['Base Color'])
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.35; b.inputs['Distance'].default_value = 0.003
        nt.links.new(it.outputs['Color'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    else:
        p.inputs['Base Color'].default_value = (*SILVER, 1)
    return m

def fd_relief():
    """The chased scroll band: polished silver highs, oxidised (blackened) recesses. The shade follows the
    same height map the geometry is displaced by (UV), so the dark sits exactly in the hollows."""
    m, nt, p = node_mat('scroll_silver')
    uv = _tc(nt).outputs['UV']
    it = _img(nt, uv, 'scroll-tile.png', 1.0, noncolor=True)
    h = it.outputs['Color']
    k = _maprange(nt, h, 0.05, 0.35, 0.0, 1.0)
    col = mix(nt, k, (0.035, 0.033, 0.032), SILVER)
    nt.links.new(col, p.inputs['Base Color'])
    nt.links.new(_maprange(nt, h, 0.05, 0.35, 0.55, 0.14), p.inputs['Roughness'])
    nt.links.new(_maprange(nt, h, 0.05, 0.35, 0.35, 1.0), p.inputs['Metallic'])
    return m

def fd_nickel():
    """Brushed nickel: anisotropic highlight stretched across the brushing (along x)."""
    m, nt, p = node_mat('brushed_nickel')
    ob = _tc(nt).outputs['Object']
    p.inputs['Base Color'].default_value = (*NICKEL, 1)
    p.inputs['Metallic'].default_value = 1.0
    p.inputs['Roughness'].default_value = 0.30
    p.inputs['Anisotropic'].default_value = 0.7
    tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.0, 180.0, 180.0)
    nt.links.new(ob, mp.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.0; n.inputs['Detail'].default_value = 8
    nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.12; b.inputs['Distance'].default_value = 0.002
    nt.links.new(n.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def fd_rose():
    m, nt, p = node_mat('rose_gold')
    g = _tc(nt).outputs['Generated']
    it = _img(nt, g, 'rose-gold.jpg', 1.0)
    col = mix(nt, 0.25, ROSE, it.outputs['Color'])   # Grok IMG_1138 adds a soft, uneven warmth
    nt.links.new(col, p.inputs['Base Color'])
    p.inputs['Metallic'].default_value = 1.0; p.inputs['Roughness'].default_value = 0.17
    return m

def fd_damascus():
    """Etched damascus: Grok IMG_1012 sets the layers; etched dark layers are rougher than the bright ones."""
    m, nt, p = node_mat('damascus')
    ob = _tc(nt).outputs['Object']
    it = _img(nt, ob, 'damascus.jpg', 1 / 4.0, (0.37, 0.21))
    v = it.outputs['Color']
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(v, bw.inputs[0]); L = bw.outputs[0]
    k = _maprange(nt, L, 0.30, 0.62, 0.0, 1.0)
    nt.links.new(mix(nt, k, (0.08, 0.08, 0.085), (0.70, 0.70, 0.71)), p.inputs['Base Color'])
    nt.links.new(_maprange(nt, L, 0.30, 0.62, 0.48, 0.16), p.inputs['Roughness'])
    p.inputs['Metallic'].default_value = 1.0
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.25; b.inputs['Distance'].default_value = 0.003
    nt.links.new(L, b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def fd_titanium():
    """Heat-tinted titanium, procedural (Grok's swatch was a non-seamless gradient). The oxide film is
    thickest where the torch was (the centre of each square) and thins outward with a ragged edge, so
    thin-film interference runs straw -> bronze -> purple -> blue across the square, swept diagonally
    with a ragged noise front (no bullseye, so it never reads as a round disc).
    Thicknesses picked from a measured swatch strip (20-400 nm, IOR 2.5): 92 nm straw ... 192 nm blue."""
    m, nt, p = node_mat('heat_tint_titanium')
    tc = _tc(nt); g = tc.outputs['Generated']; ob = tc.outputs['Object']
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g, sep.inputs[0])
    d = _math(nt, 'MULTIPLY', _math(nt, 'ADD', sep.outputs['X'], sep.outputs['Y']), 0.5)     # 0 at one corner, 1 at the other
    n = noise(nt, ob, 1.6, 6, 0.62, 0.9)
    d = _math(nt, 'ADD', d, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', n.outputs['Fac'], 0.5), 0.55))
    nt.links.new(_maprange(nt, d, 0.05, 0.95, 105.0, 190.0), p.inputs['Thin Film Thickness'])
    p.inputs['Thin Film IOR'].default_value = 2.5
    p.inputs['Base Color'].default_value = (0.62, 0.60, 0.57, 1)
    p.inputs['Metallic'].default_value = 1.0
    p.inputs['Roughness'].default_value = 0.22
    return m

def fd_patina():
    """Copper under verdigris (Grok IMG_1013): the orange islands are bare polished copper, the green crust is mineral."""
    m, nt, p = node_mat('copper_patina')
    ob = _tc(nt).outputs['Object']
    it = _img(nt, ob, 'patina.jpg', 1 / 4.5, (0.11, 0.43))
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(it.outputs['Color'], sep.inputs[0])
    k = _maprange(nt, _math(nt, 'SUBTRACT', sep.outputs[0], sep.outputs[1]), -0.02, 0.10, 0.0, 1.0)
    col = mix(nt, k, it.outputs['Color'], (0.86, 0.45, 0.30))
    nt.links.new(col, p.inputs['Base Color'])
    nt.links.new(k, p.inputs['Metallic'])
    nt.links.new(_maprange(nt, k, 0.0, 1.0, 0.72, 0.22), p.inputs['Roughness'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.3; b.inputs['Distance'].default_value = 0.004
    nt.links.new(_math(nt, 'SUBTRACT', 1.0, k), b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def fd_knurl():
    """Silver with a diamond knurl: two crossed bands of fine grooves."""
    m, nt, p = node_mat('knurled_silver')
    ob = _tc(nt).outputs['Object']
    p.inputs['Base Color'].default_value = (*SILVER, 1); p.inputs['Metallic'].default_value = 1.0
    p.inputs['Roughness'].default_value = 0.22
    hs = []
    for sgn in (1, -1):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, sgn * _m.radians(45), 0)
        nt.links.new(ob, mp.inputs['Vector'])
        w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'; w.wave_profile = 'TRI'
        w.inputs['Scale'].default_value = 9.0
        nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
        hs.append(w.outputs['Fac'])
    h = _math(nt, 'MINIMUM', hs[0], hs[1])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.9; b.inputs['Distance'].default_value = 0.01
    nt.links.new(h, b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def fd_enamel():
    m, nt, p = node_mat('black_enamel')
    p.inputs['Base Color'].default_value = (0.008, 0.008, 0.010, 1)
    p.inputs['Roughness'].default_value = 0.25
    p.inputs['Coat Weight'].default_value = 0.6; p.inputs['Coat Roughness'].default_value = 0.08
    return m

MAT['blued'] = fd_blued()
MAT['jade'] = fd_silver()                       # frame, lip, corner plates: engraved sterling silver
MAT['jade_deep'] = MAT['blued']                 # plinth
MAT['cell'] = fd_blued('blued_guilloche', guil=True)
MAT['lattice'] = fd_silver('silver_polished', engraved=False, rough=0.12)
MAT['relief'] = fd_relief()
MAT['porcelain'] = fd_nickel()                  # tiles
MAT['rosegold'] = fd_rose()
MAT['knurl'] = fd_knurl()
MAT['enamel_fd'] = fd_enamel()
MAT['spondylus'] = MAT['rosegold']              # TW
MAT['abalone'] = fd_damascus()                  # DW
MAT['obsidian'] = fd_titanium()                 # TL
MAT['turquoise'] = fd_patina()                  # DL
MAT['shell'] = MAT['lattice']

# ------------------------------------------------------------------ geometry (called from scene.py hooks)
def fd_ring_solid(name, outer, inner, z0, z1, mat, bevel=0.0):
    """Closed ring between two closed polylines with the same vertex count, extruded z0..z1."""
    bm = bmesh.new(); n = len(outer)
    vo = [bm.verts.new((x, y, z0)) for x, y in outer]; vi = [bm.verts.new((x, y, z0)) for x, y in inner]
    for k in range(n):
        bm.faces.new((vo[k], vo[(k + 1) % n], vi[(k + 1) % n], vi[k]))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    g = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    bmesh.ops.translate(bm, verts=[v for v in g['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, z1 - z0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, mat, bevel, 2)

def fd_gear_outline(cx, cy, r_out, r_root, teeth, rot=0.0, per=8):
    """Closed gear contour: flat tooth tops and roots with slanted flanks, `per` points per tooth."""
    pts = []
    for t in range(teeth):
        a0 = rot + 2 * _m.pi * t / teeth; w = 2 * _m.pi / teeth
        for f, r in ((0.00, r_root), (0.18, r_root), (0.30, r_out), (0.45, r_out), (0.60, r_out), (0.72, r_root), (0.86, r_root), (0.93, r_root))[:per]:
            pts.append((cx + r * _m.cos(a0 + f * w), cy + r * _m.sin(a0 + f * w)))
    return pts

def fd_circle(cx, cy, r, n):
    return [(cx + r * _m.cos(2 * _m.pi * k / n), cy + r * _m.sin(2 * _m.pi * k / n)) for k in range(n)]

def fd_rivet(bm, x, y, z, r=0.045):
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=r,
                              matrix=Matrix.Translation((x, y, z)) @ Matrix.Scale(0.55, 4, (0, 0, 1)))

def fd_screw(x, y, z, r, rot=0.4):
    """A blued screw head: low dome with a cut slot."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=12, radius=r,
                              matrix=Matrix.Translation((x, y, z)) @ Matrix.Scale(0.42, 4, (0, 0, 1)))
    head = new_obj('fd_screw', bm, 'blued', 0.0, 2)
    bm = bmesh.new(); add_box(bm, -r * 1.1, -r * 0.13, -0.05, r * 1.1, r * 0.13, 0.05)
    cut = bpy.data.objects.new('cut', bpy.data.meshes.new('cut')); bm.to_mesh(cut.data); bm.free()
    scene.collection.objects.link(cut)
    cut.location = (x, y, z + r * 0.42); cut.rotation_euler = (0, 0, rot)
    return carve(head, cut)

def fd_corner(cx, cy):
    """Riveted corner plate (after Grok IMG_1151) built in real geometry: a blued plate with chamfered
    corners, a raised engraved-silver panel ringed by rivets, and a rose-gold gear on a blued screw."""
    obs = []
    h = CORNER / 2
    ch = 0.22
    plate = [(cx - h + ch, cy - h), (cx + h - ch, cy - h), (cx + h, cy - h + ch), (cx + h, cy + h - ch),
             (cx + h - ch, cy + h), (cx - h + ch, cy + h), (cx - h, cy + h - ch), (cx - h, cy - h + ch)]
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, -0.2)) for x, y in plate]; f = bm.faces.new(vs)
    g = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[v for v in g['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, 0.66))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obs.append(new_obj('corner', bm, 'blued', 0.035, 3))
    # under the chamfers the frame bars meet: fill so no gap shows
    obs.append(box_obj('corner_core', (cx - h + 0.02, cy - h + 0.02, -0.2, cx + h - 0.02, cy + h - 0.02, FRAME_TOP - 0.01), 'jade', 0.0, 1))
    p = h - 0.16
    obs.append(box_obj('corner_panel', (cx - p, cy - p, 0.40, cx + p, cy + p, 0.50), 'jade', 0.03, 3))
    bm = bmesh.new()
    q = h - 0.085; n = 5
    for k in range(n):
        t = -q + 2 * q * k / (n - 1)
        for (x, y) in ((cx + t, cy - q), (cx + t, cy + q), (cx - q, cy + t), (cx + q, cy + t)):
            if abs(abs(x - cx) - q) < 1e-6 and abs(abs(y - cy) - q) < 1e-6:
                continue   # skip the chamfered corners
            fd_rivet(bm, x, y, 0.46, 0.05)
    for a in range(4):   # four rivets on the panel corners
        fd_rivet(bm, cx + (p - 0.09) * (1 if a in (0, 3) else -1), cy + (p - 0.09) * (1 if a < 2 else -1), 0.50, 0.035)
    obs.append(new_obj('corner_rivets', bm, 'lattice', 0.0, 2))
    rot = _m.atan2(cy, cx)
    gear = fd_ring_solid('corner_gear', fd_gear_outline(cx, cy, 0.46, 0.37, 12, rot), fd_circle(cx, cy, 0.14, 96), 0.50, 0.60, 'rosegold', 0.008)
    obs.append(gear)
    obs.append(fd_ring_solid('corner_gear_rim', fd_circle(cx, cy, 0.30, 96), fd_circle(cx, cy, 0.24, 96), 0.60, 0.625, 'rosegold', 0.004))
    obs.append(fd_screw(cx, cy, 0.52, 0.13, rot + 0.6))
    return obs

def fd_board_extras():
    """Blued skirt over the slab sides, a rose-gold bead under the silver frame, and rivet rows along the
    frame margins either side of the scroll band. Nothing here enters the 15x15 area."""
    obs = []
    o = OUTER + 0.012
    zb, zt = SLAB_BOTTOM + 0.02, -0.26
    for nm, b in (('skirt_s', (-o, -o, zb, o, -OUTER + 0.4, zt)), ('skirt_n', (-o, OUTER - 0.4, zb, o, o, zt)),
                  ('skirt_w', (-o, -o, zb, -OUTER + 0.4, o, zt)), ('skirt_e', (OUTER - 0.4, -o, zb, o, o, zt))):
        obs.append(box_obj(nm, b, 'blued', 0.03, 3))
    o2 = OUTER + 0.035
    for nm, b in (('bead_s', (-o2, -o2, -0.27, o2, -OUTER + 0.3, -0.19)), ('bead_n', (-o2, OUTER - 0.3, -0.27, o2, o2, -0.19)),
                  ('bead_w', (-o2, -o2, -0.27, -OUTER + 0.3, o2, -0.19)), ('bead_e', (OUTER - 0.3, -o2, -0.27, o2, o2, -0.19))):
        obs.append(box_obj(nm, b, 'rosegold', 0.035, 4))
    inner = HALF + LIP
    bm = bmesh.new()
    run = OUTER - CORNER - 0.25
    n = int(2 * run / 0.5) + 1
    for k in range(n):
        t = -run + 2 * run * k / (n - 1)
        for d in (inner + 0.075, OUTER - 0.075):
            for (x, y) in ((t, -d), (t, d), (-d, t), (d, t)):
                fd_rivet(bm, x, y, FRAME_TOP, 0.04)
    obs.append(new_obj('frame_rivets', bm, 'lattice', 0.0, 2))
    return obs

def fd_engrave(kind, block, x, y):
    """Cut each bonus square's mark into its metal (boolean), so it reads by shape as well as metal."""
    z0, z1 = -0.03, 0.08
    if kind == 'TW':   # gear outline
        out = fd_gear_outline(x, y, 0.39, 0.315, 10, 0.0)
        inn = fd_gear_outline(x, y, 0.33, 0.255, 10, 0.0)
        c1 = fd_ring_solid('cut', out, inn, z0, z1, 'jade')
        block = carve(block, c1)
        c2 = fd_ring_solid('cut', fd_circle(x, y, 0.13, 64), fd_circle(x, y, 0.085, 64), z0, z1, 'jade')
        return [carve(block, c2)]
    if kind == 'DW':   # diamond outline
        d = lambda r: [(x + r * _m.cos(a), y + r * _m.sin(a)) for a in (0, _m.pi / 2, _m.pi, 3 * _m.pi / 2)]
        return [carve(block, fd_ring_solid('cut', d(0.37), d(0.29), z0, z1, 'jade'))]
    if kind == 'TL':   # three nested engraved squares
        sq = lambda r: [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
        for r in (0.36, 0.24, 0.12):
            block = carve(block, fd_ring_solid('cut', sq(r), sq(r - 0.035), z0, z1, 'jade'))
        return [block]
    return [block]   # DL: plain verdigris copper

def fd_scroll_plane(name, x0, x1, z0, z1, y, depth, reps):
    """Vertical scroll band on the rack backrest, displaced toward -y by the same height map as the frame."""
    global _fd_scroll_tex
    try:
        _fd_scroll_tex
    except NameError:
        img = bpy.data.images.load(os.path.join(TEX, 'scroll-tile.png'), check_existing=True)
        img.colorspace_settings.name = 'Non-Color'
        _fd_scroll_tex = bpy.data.textures.new('fd_scroll', 'IMAGE'); _fd_scroll_tex.image = img
        _fd_scroll_tex.extension = 'REPEAT'
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    nx = int(reps * 200); ny = 90
    vs = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y, z0 + (z1 - z0) * j / ny)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for loop, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                loop[uv].uv = (reps * (i + du) / nx, (j + dv) / ny)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y > 0: f.normal_flip()
    ob = new_obj(name, bm, 'relief')
    d = ob.modifiers.new('displace', 'DISPLACE'); d.texture = _fd_scroll_tex; d.texture_coords = 'UV'
    d.direction = 'Y'; d.mid_level = 0.0; d.strength = -depth
    return ob

def fd_post(cx, z0=0.42, z1=1.86):
    """Knurled post (after Grok IMG_1160): knurled collars, a fluted shaft, a rose-gold dome and blued screw."""
    obs = []
    def cyl(name, r, za, zb, mat, bevel=0.02, flutes=0, seg=64):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=zb - za,
                              matrix=Matrix.Translation((cx, 0.10, (za + zb) / 2)))
        if flutes:
            for v in bm.verts:
                a = _m.atan2(v.co.y - 0.10, v.co.x - cx); rr = _m.hypot(v.co.x - cx, v.co.y - 0.10)
                if rr > 1e-4:
                    k = 1 - 0.07 * max(0.0, _m.cos(flutes * a)) ** 2
                    v.co.x = cx + (v.co.x - cx) * k; v.co.y = 0.10 + (v.co.y - 0.10) * k
        return new_obj(name, bm, mat, bevel, 2)
    obs.append(cyl('post_knurl_lo', 0.40, z0, z0 + 0.22, 'knurl'))
    obs.append(cyl('post_shaft', 0.33, z0 + 0.22, z1 - 0.22, 'lattice', 0.0, 20, 160))
    obs.append(cyl('post_knurl_hi', 0.40, z1 - 0.22, z1, 'knurl'))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.36,
                              matrix=Matrix.Translation((cx, 0.10, z1)) @ Matrix.Scale(0.45, 4, (0, 0, 1)))
    obs.append(new_obj('post_dome', bm, 'rosegold', 0.0, 2))
    obs.append(fd_screw(cx, 0.10, z1 + 0.15, 0.11, 0.9))
    return obs

def fd_rack():
    """Foundry rack, same slot geometry as Jade 005's build_rack(): blued trough, silver backrest with the
    chased scroll band and a rose-gold cap rail, knurled end posts, and a vented silver ledge front."""
    parts = {}
    hl = RACK_LEN / 2
    parts['base'] = box_obj('rack_base', (-hl - END_W, -0.95, 0, hl + END_W, 0.95, BASE_H), 'blued', 0.05, 3)
    back = [box_obj('rack_back', (-hl, 0.42, BASE_H - 0.02, hl, 0.82, 1.70), 'blued', 0.04, 3)]
    period = (1.55 - 0.45) * 448 / 354
    back.append(fd_scroll_plane('rack_scroll', -hl + 0.12, hl - 0.12, 0.45, 1.55, 0.415, 0.07, max(1, round((2 * hl - 0.24) / period))))
    back.append(box_obj('rack_cap', (-hl - 0.03, 0.38, 1.66, hl + 0.03, 0.86, 1.80), 'rosegold', 0.04, 3))
    parts['back'] = back
    ends = []
    for s in (-1, 1):
        x0, x1 = sorted((s * hl, s * (hl + END_W)))
        cx = (x0 + x1) / 2
        ends.append(box_obj('end_foot', (x0, -0.95, 0, x1, 0.95, 0.42), 'blued', 0.05, 3))
        bm = bmesh.new()
        for (x, y) in ((x0 + 0.12, -0.83), (x1 - 0.12, -0.83), (x0 + 0.12, 0.83), (x1 - 0.12, 0.83)):
            fd_rivet(bm, x, y, 0.42, 0.05)
        ends.append(new_obj('end_rivets', bm, 'lattice', 0.0, 2))
        ends.extend(fd_post(cx))
    parts['ends'] = ends
    ledge = [box_obj('rack_ledge', (-hl, -0.93, 0, hl, -0.55, 0.50), 'blued', 0.04, 3),
             box_obj('ledge_rail', (-hl - 0.02, -0.97, 0.48, hl + 0.02, -0.53, 0.56), 'jade', 0.025, 3)]
    # vent grille (after Grok IMG_1018): a silver plate with rows of slots, standing on the ledge front
    px = 0.03
    W = int((2 * hl - 0.3) / px); Hh = int(0.40 / px)
    pix = set()
    for i in range(W):
        for j in range(Hh):
            border = i < 2 or j < 2 or i >= W - 2 or j >= Hh - 2
            slot = (j - 2) % 4 in (1, 2) and (i - 2) % 22 not in (0, 1) and 3 < i < W - 4 and 2 < j < Hh - 3
            if border or not slot:
                pix.add((i, j))
    g = mask_relief('ledge_vent', pix, lambda a, b: (-W * px / 2 + a, b), px, 0, 0.03, 'jade', 0.006)
    g.rotation_euler = (_m.radians(90), 0, 0)
    g.location = (0, -0.93, 0.05)
    ledge.append(g)
    parts['ledge'] = ledge
    return parts

def fd_lights(floor_z):
    """Metals show their environment: a broad, graded overhead softbox to the north (what the polished
    board mirrors toward a 60 degree camera) and a narrow warm strip that draws the bevels."""
    def area(name, loc, size, sy, power, color):
        d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size = size; d.size_y = sy
        d.energy = power; d.color = color
        o = bpy.data.objects.new(name, d); scene.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, floor_z + 0.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return o
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs['Strength'].default_value = FD_WORLD          # darker room: the blued steel reads deep navy, not sky blue
    area('fd_canopy', (0, 46, 50), 30, 7, 2600, (1.0, 0.98, 0.95))
    area('fd_strip', (-30, 6, 12), 2.5, 30, 1400, (1.0, 0.92, 0.82))
