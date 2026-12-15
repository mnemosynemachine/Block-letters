"""Package the "legible view" (two cameras) into web assets with the same registration shape as package4.py.

    python tools/package_split.py <board_render_dir> <rack_render_dir> <web_assets_dir>

board dir: passes s4_scene + s4_tiles rendered with TE_VIEW=board (tools/viewhook): board only,
           orthographic, tilted ~20 deg from overhead, so every square is the same size on screen.
rack dir:  passes s4_scene + s4_front + s4_rtiles rendered with TE_VIEW=rack: rack only, its own lower camera.
The page shows them as two separate pieces (attached: false), like experiment 003. WebP only (2x and @1x).
"""
import json, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gridfix import fix_crossings
BSRC, RSRC, DST = sys.argv[1:4]
K = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0   # optional downscale, e.g. game-export renders -> preview size
os.makedirs(DST, exist_ok=True)
J = lambda d, n: json.load(open(os.path.join(d, n)))
sizes = {}

def save(im, name, quality=86):
    if K != 1.0:
        im = im.resize((max(1, round(im.width * K)), max(1, round(im.height * K))), Image.LANCZOS)
    for t, tag in ((1.0, ''), (0.5, '@1x')):
        out = im if t == 1.0 else im.resize((max(1, round(im.width * t)), max(1, round(im.height * t))), Image.LANCZOS)
        p = os.path.join(DST, f'{name}{tag}.webp')
        out.save(p, quality=quality, method=6)
        sizes[f'{name}{tag}.webp'] = os.path.getsize(p)

def clean_shadow(im):
    """Floor shadow fades out before the image edge (same as package4)."""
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

def crop_box(im, pad=6):
    bb = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
    return max(0, bb[0] - pad), max(0, bb[1] - pad), min(im.width, bb[2] + pad), min(im.height, bb[3] + pad)

# ---------------------------------------------------------------- board
S = J(BSRC, 's4_scene_tilt.json'); T = J(BSRC, 's4_tiles_tilt.json')
bim = clean_shadow(Image.open(os.path.join(BSRC, 's4_scene.png')).convert('RGBA'))
x0, y0, x1, y1 = crop_box(bim)
board = bim.crop((x0, y0, x1, y1))
B = lambda p: [round(p[0] - x0, 3), round(p[1] - y0, 3)]
board, CROSS = fix_crossings(board, {k: B(v) for k, v in S['grid_corners_px'].items()})
save(board, 'board')
r = T['tile_region_px']; ctl = T['tile_cell_tl_px']; ref = S['ref_cell_px']
reg = {'attached': False, 'view': 'legible', 'grid_intrusions': S['grid_intrusions'],
       'board': {'size': list(board.size), 'overlap': 0, 'crossings_fixed': CROSS, 'tilt_deg': None,
                 'camera': 'orthographic, tilted from overhead (tools/viewhook TE_VIEW=board)',
                 'grid': {k: B(v) for k, v in S['grid_corners_px'].items()}, 'inlays': {},
                 'tile': {'size': [r[2] - r[0], r[3] - r[1]], 'offset': [r[0] - ctl[0], r[1] - ctl[1]],
                          'face': [[p[0] - ctl[0], p[1] - ctl[1]] for p in T['tile_face_px']],
                          'ref_cell': [ref[1][0] - ref[0][0], ref[3][1] - ref[0][1]], 'letters': True, 'perspective': False}}}
for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ_':
    save(Image.open(os.path.join(BSRC, f'tile-{c}.png')), f'tile-{c}', quality=90)
save(Image.open(os.path.join(BSRC, 'tile-_.png')), 'tile', quality=90)

# ---------------------------------------------------------------- rack
RS = J(RSRC, 's4_scene_tilt.json'); RT = J(RSRC, 's4_rtiles_tilt.json')
rim = clean_shadow(Image.open(os.path.join(RSRC, 's4_scene.png')).convert('RGBA'))
front = Image.open(os.path.join(RSRC, 's4_front.png')).convert('RGBA')
# crop to the rack plus the tops of standing tiles (slot bboxes), so nothing is clipped
bx = crop_box(rim)
tb = [s['bbox_px'] for s in RS['slots']]
X0 = max(0, int(min(bx[0], min(b[0] for b in tb) - 6))); Y0 = max(0, int(min(bx[1], min(b[1] for b in tb) - 6)))
X1 = min(rim.width, int(max(bx[2], max(b[2] for b in tb) + 6))); Y1 = min(rim.height, int(max(bx[3], max(b[3] for b in tb) + 6)))
save(rim.crop((X0, Y0, X1, Y1)), 'rack-back'); save(front.crop((X0, Y0, X1, Y1)), 'rack-front')
Rk = lambda p: [round(p[0] - X0, 3), round(p[1] - Y0, 3)]
s3 = RS['slots'][3]['origin_px']; rr = RT['rtile_region_px']
reg['rack'] = {'size': [X1 - X0, Y1 - Y0], 'camera': 'orthographic, low frontal (tools/viewhook TE_VIEW=rack)',
               'slots': [Rk(sl['origin_px']) for sl in RS['slots']],
               'ledge_top': round(RS['ledge_top_px'] - Y0, 3),
               'tile': {'size': [rr[2] - rr[0], rr[3] - rr[1]], 'offset': [rr[0] - s3[0], rr[1] - s3[1]],
                        'face': [[q[0] - s3[0], q[1] - s3[1]] for q in RS['slots'][3]['face_px']]}}
for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ_':
    save(Image.open(os.path.join(RSRC, f'rack-tile-{c}.png')), f'rack-tile-{c}', quality=90)
save(Image.open(os.path.join(RSRC, 'rack-tile-_.png')), 'rack-tile', quality=90)
def scaled(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool): return round(v * K, 3)
    if isinstance(v, list): return [scaled(x) for x in v]
    if isinstance(v, dict): return {k: (x if k in ('crossings_fixed', 'overlap', 'tilt_deg', 'letters', 'perspective', 'camera') else scaled(x)) for k, x in v.items()}
    return v
if K != 1.0:
    reg['board'] = scaled(reg['board']); reg['rack'] = scaled(reg['rack'])
    reg['board']['size'] = [round(x) for x in reg['board']['size']]; reg['rack']['size'] = [round(x) for x in reg['rack']['size']]
reg['bytes'] = sizes
json.dump(reg, open(os.path.join(DST, 'registration.json'), 'w'), indent=1)
print('board', board.size, 'rack', reg['rack']['size'], 'intrusions', S['grid_intrusions'], 'crossings', CROSS)
print('total webp 2x', round(sum(v for k, v in sizes.items() if '@1x' not in k) / 1024, 1), 'KB')
