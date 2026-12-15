if THEME == 'metropolis':
    # ---- Metropolis (Art Deco; kit + maps in lab/themes/metropolis): black lacquer body, polished brass,
    # ivory Bakelite tiles; coral (TW) / mother-of-pearl (DW) / green guilloche enamel (TL) / brushed brass (DL)
    # bonus squares, each with an inlaid motif; flush brass sunburst marquetry under the centre; fan corners;
    # stepped chevron frame band. Injected into the shared scene.py by scene_metropolis.py.
    _MD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'themes', 'metropolis'))
    _MT = os.path.join(_MD, 'textures'); _G1 = os.path.join(_MD, 'grok-001'); _G2 = os.path.join(_MD, 'grok-002')

    def _lacquer(name='lacquer', tint=(0.0065, 0.0062, 0.0068), rough=0.16):
        m, nt, p = node_mat(name)
        _lacquer_nodes(nt, p, tint, rough)
        return m

    def _lacquer_nodes(nt, p, tint=(0.0065, 0.0062, 0.0068), rough=0.16):
        tc = nt.nodes.new('ShaderNodeTexCoord')
        n = noise(nt, tc.outputs['Object'], 2.2, 5, 0.55)
        r = ramp(nt, [(0.3, tint), (0.7, tuple(c * 1.7 for c in tint))]); nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
        nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = rough
        p.inputs['Coat Weight'].default_value = 1.0; p.inputs['Coat Roughness'].default_value = 0.03; p.inputs['Coat IOR'].default_value = 1.52
        peel = noise(nt, tc.outputs['Object'], 22.0, 3, 0.5)          # faint orange peel in the hand-rubbed coat
        nt.links.new(bump(nt, peel.outputs['Fac'], 0.025, 0.004), p.inputs['Coat Normal'])

    def _brass_nodes(nt, p, tone=(0.93, 0.73, 0.40), rough=0.17, brushed=0.0):
        tc = nt.nodes.new('ShaderNodeTexCoord')
        col = image_color(nt, tc.outputs['Object'], os.path.join(_G2, 'IMG_1130-brass.jpg'), 1 / 3.0, 0.0, 0.2, 'REPEAT')
        col = mix(nt, 1.0, col, tuple(min(1.0, c * 1.25) for c in tone), 'MULTIPLY')
        col = mix(nt, 0.55, col, tone)
        nt.links.new(col, p.inputs['Base Color'])
        p.inputs['Metallic'].default_value = 1.0; p.inputs['Roughness'].default_value = rough
        if brushed:
            p.inputs['Anisotropic'].default_value = brushed
            w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 140.0; w.inputs['Distortion'].default_value = 2.0
            nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
            nt.links.new(bump(nt, w.outputs['Fac'], 0.05, 0.002), p.inputs['Normal'])

    def _brass(name='brass', tone=(0.93, 0.73, 0.40), rough=0.17, brushed=0.0):
        m, nt, p = node_mat(name)
        _brass_nodes(nt, p, tone, rough, brushed)
        return m

    def _two_tone(name, fac_fn, brass_rough=0.16):
        """Lacquer where the relief is low, polished brass where it is raised (or where the mask is white)."""
        m, nt, p = node_mat(name)
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        _lacquer_nodes(nt, p)
        q = nt.nodes.new('ShaderNodeBsdfPrincipled'); _brass_nodes(nt, q, rough=brass_rough)
        ms = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(fac_fn(nt), ms.inputs[0])
        nt.links.new(p.outputs[0], ms.inputs[1]); nt.links.new(q.outputs[0], ms.inputs[2])
        nt.links.new(ms.outputs[0], out.inputs[0])
        return m

    def _img_fac(path, coords='UV', scale=None, loc=None, ext='REPEAT', lo=0.35, hi=0.6):
        def fn(nt):
            it = nt.nodes.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(path, check_existing=True)
            it.image.colorspace_settings.name = 'Non-Color'; it.extension = ext; it.interpolation = 'Cubic'
            if coords == 'UV':
                uv = nt.nodes.new('ShaderNodeUVMap'); nt.links.new(uv.outputs[0], it.inputs['Vector'])
            else:
                tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
                mp.inputs['Scale'].default_value = scale; mp.inputs['Location'].default_value = loc
                nt.links.new(tc.outputs[coords], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], it.inputs['Vector'])
            r = ramp(nt, [(lo, (0, 0, 0)), (hi, (1, 1, 1))]); nt.links.new(it.outputs['Color'], r.inputs['Fac'])
            return r.outputs['Color']
        return fn

    def _attr_fac(name='hgt', lo=0.35, hi=0.6):
        def fn(nt):
            at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = name; at.attribute_type = 'GEOMETRY'
            r = ramp(nt, [(lo, (0, 0, 0)), (hi, (1, 1, 1))]); nt.links.new(at.outputs['Fac'], r.inputs['Fac'])
            return r.outputs['Color']
        return fn

    def _gem(name, path, scale, rough, coat=1.0, film=0.0, sss=0.0, gain=1.0, coords='Object'):
        m, nt, p = node_mat(name)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        col = image_color(nt, tc.outputs[coords], path, scale, 0.3, 0.17, 'REPEAT')   # world space: every square shows another part
        if gain != 1.0: col = mix(nt, 1.0, col, (gain, gain, gain), 'MULTIPLY')
        nt.links.new(col, p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = rough
        p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = 0.03
        if film:
            p.inputs['Thin Film Thickness'].default_value = film; p.inputs['Thin Film IOR'].default_value = 1.45
        if sss:
            p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Radius'].default_value = (1.0, 0.8, 0.6)
            p.inputs['Subsurface Scale'].default_value = 0.03
        return m

    MAT['brass'] = _brass('brass', rough=0.16)
    MAT['brass_satin'] = _brass('brass_satin', rough=0.30)
    MAT['jade'] = _lacquer()
    MAT['jade_deep'] = MAT['brass']
    MAT['lattice'] = MAT['brass_satin']
    MAT['cell'] = _two_tone('sunburst_cell', _img_fac(os.path.join(_MT, 'sunburst.png'), 'Object', (1 / 11.2, 1 / 11.2, 1), (0.5, 0.5, 0), 'CLIP'))
    MAT['relief'] = _two_tone('chevron_band', _img_fac(os.path.abspath(RELIEF) if RELIEF else os.path.join(_MT, 'chevron-band.png')))
    MAT['hrelief'] = _two_tone('deco_relief', _attr_fac())
    MAT['spondylus'] = _gem('coral', os.path.join(_G2, 'IMG_1133-coral.jpg'), 1 / 3.2, 0.32, 0.9, sss=0.15)            # TW
    MAT['abalone'] = _gem('pearl', os.path.join(_G1, 'IMG_0985.jpg'), 1 / 2.6, 0.12, 1.0, film=480.0)                    # DW
    MAT['obsidian'] = _gem('guilloche', os.path.join(_G2, 'IMG_1132-jade-enamel.jpg'), 1 / 2.0, 0.08, 1.0, gain=0.85)    # TL
    MAT['turquoise'] = _brass('brushed_brass', tone=(0.80, 0.56, 0.26), rough=0.30, brushed=0.6)                        # DL
    MAT['shell'] = MAT['abalone']
    MAT['porcelain'] = _gem('bakelite', os.path.join(_G2, 'IMG_1131-bakelite.jpg'), 1 / 2.4, 0.22, 0.6, sss=0.25, gain=1.22, coords='Generated')
    MAT['inlay_black'] = _lacquer('lacquer_inlay', rough=0.12)

    def _mask(path, n, nh=None):
        from PIL import Image
        import numpy as np
        return np.asarray(Image.open(path).convert('L').resize((n, nh or n), Image.LANCZOS), np.float32) / 255.0

    def _hgrid(name, a, w, h, depth, mat, base=0.02):
        """Relief grid over local x in [-w/2, w/2], y in [0, h] (row 0 of a = +y), one vertex per sample of a,
        displaced by a, with the height kept as the 'hgt' attribute so _two_tone() colours raised parts brass."""
        H_, W_ = a.shape
        bm = bmesh.new(); lay = bm.verts.layers.float.new('hgt'); vs = []
        for j in range(H_):
            row = []
            for i in range(W_):
                g = float(a[H_ - 1 - j, i])
                vv = bm.verts.new((-w / 2 + w * i / (W_ - 1), h * j / (H_ - 1), depth * g)); vv[lay] = g; row.append(vv)
            vs.append(row)
        for j in range(H_ - 1):
            for i in range(W_ - 1):
                bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
        ny, nx = H_ - 1, W_ - 1
        ring = [vs[0][i] for i in range(nx)] + [vs[j][nx] for j in range(ny)] + [vs[ny][i] for i in range(nx, 0, -1)] + [vs[j][0] for j in range(ny, 0, -1)]
        bot = [bm.verts.new((q.co.x, q.co.y, -base)) for q in ring]
        L = len(ring)
        for k in range(L):
            bm.faces.new((bot[k], bot[(k + 1) % L], ring[(k + 1) % L], ring[k]))
        bm.faces.new(list(reversed(bot)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = new_obj(name, bm, mat, 0.0, 2)
        for f in ob.data.polygons: f.use_smooth = True
        return ob

    def _m_corner(cx, cy, sx, sy, t):
        import numpy as np
        a = _mask(os.path.join(_MT, 'fan-corner.png'), 220)
        if sx < 0: a = a[:, ::-1]          # fan pivot always at the corner nearest the grid
        if sy < 0: a = a[::-1, :]
        s = 2 * t * 0.96
        ob = _hgrid('corner_fan', np.ascontiguousarray(a), s, s, 0.06, 'hrelief')
        ob.location = (cx, cy - s / 2, 0.74)
        bm = bmesh.new()                    # polished brass step under the fan tier
        add_box(bm, cx - t - 0.03, cy - t - 0.03, 0.58, cx + t + 0.03, cy + t + 0.03, 0.635)
        return [ob, new_obj('corner_step', bm, 'brass', 0.01, 2)]

    def _m_board():
        obs = []; inner = HALF + LIP; bw = 0.07
        bm = bmesh.new()                    # polished brass bead along the inner edge of the frame
        for b in ((-inner, -inner, inner, -inner + bw), (-inner, inner - bw, inner, inner),
                  (-inner, -inner + bw, -inner + bw, inner - bw), (inner - bw, -inner + bw, inner, inner - bw)):
            add_box(bm, b[0], b[1], FRAME_TOP - 0.05, b[2], b[3], FRAME_TOP + 0.05)
        obs.append(new_obj('frame_bead', bm, 'brass', 0.02, 3))
        bm = bmesh.new()                    # stepped outer rim: a raised lacquer step
        o = OUTER; rw = 0.12
        for b in ((-o, -o, o, -o + rw), (-o, o - rw, o, o), (-o, -o + rw, -o + rw, o - rw), (o - rw, -o + rw, o, o - rw)):
            add_box(bm, b[0], b[1], FRAME_TOP - 0.05, b[2], b[3], FRAME_TOP + 0.09)
        obs.append(new_obj('frame_rim', bm, 'jade', 0.02, 3))
        for z in (-0.55, -0.95):            # twin brass lines inlaid around the sides
            bm = bmesh.new(); q = OUTER + 0.018
            for b in ((-q, -q, q, -OUTER + 0.02), (-q, OUTER - 0.02, q, q), (-q, -OUTER, -OUTER + 0.02, OUTER), (OUTER - 0.02, -OUTER, q, OUTER)):
                add_box(bm, b[0], b[1], z - 0.025, b[2], b[3], z + 0.025)
            obs.append(new_obj('side_line', bm, 'brass', 0.008, 2))
        return obs

    _MOT = {}
    def _motif_obj(kind, x, y, size, mat):
        if kind not in _MOT:
            a = _mask(os.path.join(_MT, f'motif-{kind}.png'), 64)
            _MOT[kind] = {(i, 63 - j) for j in range(64) for i in range(64) if a[j, i] > 0.5}
        px = size / 64
        return mask_relief('inlay_motif_' + kind, _MOT[kind], lambda u, v: (x - size / 2 + u, y - size / 2 + v), px, -0.03, 0.033, mat, 0.0)

    def _m_inlay(kind, x, y):
        s = CELL
        mat = {'TW': 'spondylus', 'DW': 'abalone', 'TL': 'obsidian', 'DL': 'turquoise'}[kind]
        bm = bmesh.new(); add_box(bm, x - s / 2, y - s / 2, -0.2, x + s / 2, y + s / 2, 0.0)
        block = new_obj('inlay_' + kind, bm, mat, 0.018, 2)
        return [block, _motif_obj(kind, x, y, 0.68, 'inlay_black' if kind == 'DL' else 'brass')]

    def _m_star(x, y):
        s = CELL
        bm = bmesh.new(); add_box(bm, x - s / 2, y - s / 2, -0.2, x + s / 2, y + s / 2, 0.0)
        return [new_obj('inlay_start', bm, 'abalone', 0.018, 2), _motif_obj('STAR', x, y, 0.80, 'brass')]

    def _m_band(units):
        """Rack bands: stepped chevron between twin rails, 14 px per unit."""
        L = units * 14 + 1
        P = {(x, y) for x in range(L) for y in (0, 8)}
        lv = [2, 2, 3, 3, 4, 4, 5, 6, 5, 4, 4, 3, 3, 2]
        for x in range(L):
            y = lv[x % 14]; y2 = lv[(x + 1) % 14]
            for yy in range(min(y, y2), max(y, y2) + 1):
                P.add((x, yy))
        return P, L

    def _band_strip(name, length, depth, reps_per_unit=None, rows=64):
        """A stepped-chevron brass/lacquer relief strip (the frame band, repeated) lying in local XY."""
        import numpy as np
        a = _mask(os.path.join(_MT, 'chevron-band.png'), 2 * rows, rows)   # the band period is 2:1
        reps = max(1, round(length / (2 * depth)))
        return _hgrid(name, np.ascontiguousarray(np.tile(a, (1, reps))), length, depth, 0.025, 'hrelief', 0.01)

    def _m_rack(parts):
        for grp in parts.values():
            for o in (grp if isinstance(grp, list) else [grp]):
                if o.name.startswith(('rack_meander', 'ledge_meander', 'end_t2', 'end_ring', 'end_mosaic')):
                    o.data.materials.clear(); o.data.materials.append(MAT['brass'])
        hl = RACK_LEN / 2
        # chevron band along the top of the backrest (the face the 60 degree camera sees) and on the ledge
        b = _band_strip('rack_band', 2 * hl - 0.12, 0.30); b.location = (0, 0.47, 1.98); parts['back'].append(b)
        b = _band_strip('ledge_band', 2 * hl - 0.12, 0.28); b.location = (0, -0.89, 0.50); parts['ledge'].append(b)
        # polished brass caps on the stepped end towers, with a fan on top of each (pivot toward the tiles)
        import numpy as np
        for sgn in (-1, 1):
            x0, x1 = sorted((sgn * hl, sgn * (hl + END_W))); inset = 0.16
            cx = (x0 + x1) / 2; w = (x1 - x0) - 4 * inset
            a = _mask(os.path.join(_MT, 'fan-corner.png'), 120)
            if sgn > 0: a = a[:, ::-1]
            f = _hgrid('end_fan', np.ascontiguousarray(a), w * 0.92, w * 0.92, 0.03, 'hrelief', 0.01)
            f.location = (cx, 0.15 - w * 0.46, 2.25); parts['ends'].append(f)
    HOOKS.update(corner=_m_corner, board=_m_board, inlay=_m_inlay, star=_m_star, band=_m_band, rack=_m_rack,
                 font=os.path.join(_MD, 'fonts', 'Limelight-Regular.ttf'))
