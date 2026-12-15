"""Game export of one board theme in BOTH views, for an in-game view toggle (2026-12-15).

    python tools/export_game.py <theme> <out_dir> --overhead <board_dir> <rack_dir> --seated <scene_dir>

overhead: passes rendered by tools/legible_view.sh (TE_VIEW=board: s4_scene, s4_tiles; TE_VIEW=rack: s4_scene,
          s4_front, s4_rtiles). Board orthographic 20 deg from overhead, rack on its own 28 deg camera.
seated:   the theme's original four 004/005 passes (s4_front, s4_tiles, s4_rtiles, s4_scene), one 60 deg
          perspective camera for board and rack, split at cut_y like package4.py.
Everything is resampled so ONE BOARD SQUARE IS 128 PX WIDE (overhead: every square; seated: the centre square H8).
Output: <out_dir>/<view>/{board.png, rack.png, rack-front.png, tiles/<L>.png, rack-tiles/<L>.png, registration.json}
(transparent RGBA PNG; tile files A..Z plus blank.png). See lab/game-export/README.md for wiring the toggle.
"""
import json, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gridfix import fix_crossings
from seam import feather

THEME, OUT = sys.argv[1], sys.argv[2]
a = sys.argv[3:]
OVER = a[a.index('--overhead') + 1: a.index('--overhead') + 3] if '--overhead' in a else None
SEAT = a[a.index('--seated') + 1] if '--seated' in a else None
LETTERS = [chr(c) for c in range(65, 91)] + ['_']
PX = 128.0

def J(d, n):
    return json.load(open(os.path.join(d, n)))

def clean_shadow(im):
    import numpy as np
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3] / 255
    border = np.concatenate([al[:8].ravel(), al[-8:].ravel(), al[:, :8].ravel(), al[:, -8:].ravel()])
    base = float(np.median(border))
    shadow = (rgb.max(axis=2) / 255 < 0.04) & (al < 0.97)
    na = np.where(shadow, np.clip((al - base) / (1 - base), 0, 1), al)
    h, w = al.shape
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]).astype(np.float32)
    na = np.where(shadow, na * np.clip(edge / (0.05 * min(w, h)), 0, 1) ** 1.5, na)
    a[..., 3] = na * 255
    return Image.fromarray(a.astype('uint8'), 'RGBA')

def bbox(im, pad=6):
    b = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    return max(0, b[0] - pad), max(0, b[1] - pad), min(im.width, b[2] + pad), min(im.height, b[3] + pad)

class Writer:
    def __init__(self, view, s):
        self.dir = os.path.join(OUT, view); self.s = s; self.files = {}
        for sub in ('', 'tiles', 'rack-tiles'):
            os.makedirs(os.path.join(self.dir, sub), exist_ok=True)
    def img(self, im, name):
        if abs(self.s - 1) > 1e-3:
            im = im.resize((round(im.width * self.s), round(im.height * self.s)), Image.LANCZOS)
        p = os.path.join(self.dir, name); im.save(p, optimize=True)
        self.files[name] = list(im.size)
        return im.size
    def pt(self, p):
        return [round(p[0] * self.s, 2), round(p[1] * self.s, 2)]

def sprites(w, src, prefix, sub):
    for c in LETTERS:
        w.img(Image.open(os.path.join(src, f'{prefix}-{c}.png')), f'{sub}/{"blank" if c == "_" else c}.png')

def tile_block(w, T, ref, ctl_key='tile_cell_tl_px'):
    r = T['tile_region_px']; ctl = T[ctl_key]
    return {'size': w.pt([r[2] - r[0], r[3] - r[1]]), 'offset_from_cell_tl': w.pt([r[0] - ctl[0], r[1] - ctl[1]]),
            'face': [w.pt([p[0] - ctl[0], p[1] - ctl[1]]) for p in T['tile_face_px']],
            'ref_cell': w.pt([ref[1][0] - ref[0][0], ref[3][1] - ref[0][1]])}

def rack_block(w, RS, RT, x0, y0):
    s3 = RS['slots'][3]['origin_px']; rr = RT['rtile_region_px']
    return {'slots': [w.pt([sl['origin_px'][0] - x0, sl['origin_px'][1] - y0]) for sl in RS['slots']],
            'ledge_top': round((RS['ledge_top_px'] - y0) * w.s, 2),
            'tile': {'size': w.pt([rr[2] - rr[0], rr[3] - rr[1]]), 'offset_from_slot': w.pt([rr[0] - s3[0], rr[1] - s3[1]]),
                     'face': [w.pt([q[0] - s3[0], q[1] - s3[1]]) for q in RS['slots'][3]['face_px']]}}

def common(view, w, S, cam):
    return {'theme': THEME, 'view': view, 'camera': cam, 'px_per_square': PX,
            'grid_intrusions': S['grid_intrusions'], 'files': w.files,
            'hit_test': 'H = homography mapping unit square (0,0),(1,0),(1,1),(0,1) to board.grid tl,tr,br,bl; '
                        'cell of a pointer = floor(15*u), floor(15*v) of H^-1(pointer in board.png pixels)'}

def overhead(bdir, rdir):
    old = None
    if bdir == '-':   # rack-only re-export: keep the board files and board registration already in OUT/overhead
        old = J(os.path.join(OUT, 'overhead'), 'registration.json')
        w = Writer('overhead', old['_board_scale']); S = {'grid_intrusions': old['grid_intrusions']}
        w.files = {k: v for k, v in old['files'].items() if not k.startswith('rack')}
    else:
        S = J(bdir, 's4_scene_tilt.json'); T = J(bdir, 's4_tiles_tilt.json')
        ref = S['ref_cell_px']; w = Writer('overhead', PX / (ref[1][0] - ref[0][0]))
        im = clean_shadow(Image.open(os.path.join(bdir, 's4_scene.png')).convert('RGBA'))
        x0, y0, x1, y1 = bbox(im)
        board = im.crop((x0, y0, x1, y1))
        board, _ = fix_crossings(board, {k: [v[0] - x0, v[1] - y0] for k, v in S['grid_corners_px'].items()})
        bsize = w.img(board, 'board.png')
        sprites(w, bdir, 'tile', 'tiles')
    RS = J(rdir, 's4_scene_tilt.json'); RT = J(rdir, 's4_rtiles_tilt.json')
    if old:   # the rack keeps the board's pixel density: same scale factor as the board
        pass
    rim = clean_shadow(Image.open(os.path.join(rdir, 's4_scene.png')).convert('RGBA'))
    front = Image.open(os.path.join(rdir, 's4_front.png')).convert('RGBA')
    bx = bbox(rim); tb = [sl['bbox_px'] for sl in RS['slots']]
    X0 = max(0, int(min(bx[0], min(b[0] for b in tb) - 6))); Y0 = max(0, int(min(bx[1], min(b[1] for b in tb) - 6)))
    X1 = min(rim.width, int(max(bx[2], max(b[2] for b in tb) + 6))); Y1 = min(rim.height, int(max(bx[3], max(b[3] for b in tb) + 6)))
    w.img(rim.crop((X0, Y0, X1, Y1)), 'rack.png'); rsize = w.img(front.crop((X0, Y0, X1, Y1)), 'rack-front.png')
    sprites(w, rdir, 'rack-tile', 'rack-tiles')
    relev = RS.get('rack_elev_deg') or float(os.environ.get('TE_RACK_ELEV', '40'))
    reg = common('overhead', w, S, {'board': 'orthographic, 20 deg from straight down (every square the same size)',
                                    'rack': f'orthographic, separate camera {relev:g} deg above the table'})
    reg['layout'] = {'attached': False, 'note': 'two separate pieces: draw the rack centred below the board with a gap, at any scale'}
    if old:
        reg['board'] = old['board']; reg['_board_scale'] = old['_board_scale']
    else:
        reg['_board_scale'] = w.s
        reg['board'] = {'image': 'board.png', 'size': list(bsize), 'grid': {k: w.pt([v[0] - x0, v[1] - y0]) for k, v in S['grid_corners_px'].items()},
                        'tile': tile_block(w, T, ref), 'tile_scaling': 'none: every square is the same size'}
    reg['rack'] = {'image': 'rack.png', 'front_image': 'rack-front.png', 'size': list(rsize), **rack_block(w, RS, RT, X0, Y0)}
    json.dump(reg, open(os.path.join(w.dir, 'registration.json'), 'w'), indent=1)
    print('overhead', reg['board']['size'], rsize, 'scale', round(w.s, 4))

def seated(d):
    S = J(d, 's4_scene_tilt.json'); T = J(d, 's4_tiles_tilt.json'); RT = J(d, 's4_rtiles_tilt.json')
    ref = S['ref_cell_px']; w = Writer('seated', PX / (ref[1][0] - ref[0][0]))
    im = clean_shadow(Image.open(os.path.join(d, 's4_scene.png')).convert('RGBA'))
    front = Image.open(os.path.join(d, 's4_front.png')).convert('RGBA')
    x0, y0, x1, y1 = bbox(im)
    cut = S['cut_y']
    board, rack, overlap = feather(im.crop((x0, y0, x1, cut)), im.crop((x0, cut, x1, y1)))
    board, _ = fix_crossings(board, {k: [v[0] - x0, v[1] - y0] for k, v in S['grid_corners_px'].items()})
    bsize = w.img(board, 'board.png'); w.img(rack, 'rack.png'); rsize = w.img(front.crop((x0, cut, x1, y1)), 'rack-front.png')
    sprites(w, d, 'tile', 'tiles'); sprites(w, d, 'rack-tile', 'rack-tiles')
    reg = common('seated', w, S, {'board_and_rack': f'one perspective camera, {S["elev"]} deg above the table (seated player)'})
    lay_h = round((cut - y0) * w.s, 2)
    reg['layout'] = {'attached': True, 'board_layout_height': lay_h, 'overlap': round(overlap * w.s, 2),
                     'note': 'one picture split in two: draw rack.png directly under the board at y = board_layout_height, '
                             'same scale as the board; board.png runs `overlap` px further down (feathered seam) under the rack'}
    reg['board'] = {'image': 'board.png', 'size': list(bsize), 'grid': {k: w.pt([v[0] - x0, v[1] - y0]) for k, v in S['grid_corners_px'].items()},
                    'tile': tile_block(w, T, ref),
                    'tile_scaling': 'perspective: the sprite was rendered on the centre square H8; for square i scale it by '
                                    '(projected width / ref_cell[0], projected height / ref_cell[1]) of that square, origin at its top-left'}
    reg['rack'] = {'image': 'rack.png', 'front_image': 'rack-front.png', 'size': list(rsize), **rack_block(w, S, RT, x0, cut)}
    json.dump(reg, open(os.path.join(w.dir, 'registration.json'), 'w'), indent=1)
    print('seated', bsize, rsize, 'scale', round(w.s, 4))

if OVER: overhead(*OVER)
if SEAT: seated(SEAT)
