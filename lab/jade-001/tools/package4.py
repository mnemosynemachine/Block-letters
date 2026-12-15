"""Package experiment 004 (one perspective camera) into web assets.

    python tools/package4.py <render_dir> <web_assets_dir>

The scene render (board + rack, no tiles) is split at `cut_y`, just above the rack,
into a board layer and a rack layer that the page stacks edge to edge at one scale,
so the picture is seamless. Every coordinate is in pixels of the 2x asset.
"""
import json, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
SRC, DST = sys.argv[1], sys.argv[2]
os.makedirs(DST, exist_ok=True)
J = lambda n: json.load(open(os.path.join(SRC, n)))
sizes = {}

def save(im, name, tiers=(1.0, 0.5), quality=86):
    for t in tiers:
        tag = '' if t == 1.0 else '@1x'
        out = im if t == 1.0 else im.resize((max(1, round(im.width * t)), max(1, round(im.height * t))), Image.LANCZOS)
        for ext, kw in (('webp', dict(quality=quality, method=6)), ('avif', dict(quality=quality - 26, speed=4))):
            p = os.path.join(DST, f'{name}{tag}.{ext}')
            out.save(p, **kw)
            sizes[f'{name}{tag}.{ext}'] = os.path.getsize(p)

def clean_shadow(im):
    import numpy as np
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3] / 255
    border = np.concatenate([al[:8].ravel(), al[-8:].ravel(), al[:, :8].ravel(), al[:, -8:].ravel()])
    base = float(np.median(border))
    lum = rgb.max(axis=2) / 255
    shadow = (lum < 0.04) & (al < 0.97)
    na = np.where(shadow, np.clip((al - base) / (1 - base), 0, 1), al)
    h, w = al.shape
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]).astype(np.float32)
    feather = np.clip(edge / (0.05 * min(w, h)), 0, 1) ** 1.5
    na = np.where(shadow, na * feather, na)
    a[..., 3] = na * 255
    return Image.fromarray(a.astype('uint8'), 'RGBA')

S = J('s4_scene_tilt.json'); T = J('s4_tiles_tilt.json'); RT = J('s4_rtiles_tilt.json')
scene_im = clean_shadow(Image.open(os.path.join(SRC, 's4_scene.png')).convert('RGBA'))
front = Image.open(os.path.join(SRC, 's4_front.png')).convert('RGBA')
bb = scene_im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
x0, y0, x1, y1 = max(0, bb[0] - 6), max(0, bb[1] - 6), min(scene_im.width, bb[2] + 6), min(scene_im.height, bb[3] + 6)
cut = S['cut_y']
board_im = scene_im.crop((x0, y0, x1, cut)); rack_im = scene_im.crop((x0, cut, x1, y1)); front_im = front.crop((x0, cut, x1, y1))
from seam import feather
board_px, rack_px, OVERLAP = feather(board_im, rack_im)   # hide the 1 px hairline at the cut
from gridfix import fix_crossings
board_px, CROSS = fix_crossings(board_px, {k: [v[0] - x0, v[1] - y0] for k, v in S['grid_corners_px'].items()})   # dark specks where lattice bars cross
save(board_px, 'board'); save(rack_px, 'rack-back'); save(front_im, 'rack-front')
B = lambda p: [round(p[0] - x0, 3), round(p[1] - y0, 3)]
Rk = lambda p: [round(p[0] - x0, 3), round(p[1] - cut, 3)]

reg = {'attached': True, 'elev_deg': S['elev'], 'grid_intrusions': S['grid_intrusions'],
       'board': {'size': list(board_im.size), 'overlap': OVERLAP, 'crossings_fixed': CROSS, 'tilt_deg': 90 - S['elev'],
                 'grid': {k: B(v) for k, v in S['grid_corners_px'].items()}, 'inlays': {}}}
# board tile: one sprite per letter rendered on the centre square; the page scales it per square
r = T['tile_region_px']; ctl = T['tile_cell_tl_px']
ref = S['ref_cell_px']
reg['board']['tile'] = {'size': [r[2] - r[0], r[3] - r[1]], 'offset': [r[0] - ctl[0], r[1] - ctl[1]],
                        'face': [[p[0] - ctl[0], p[1] - ctl[1]] for p in T['tile_face_px']],
                        'ref_cell': [ref[1][0] - ref[0][0], ref[3][1] - ref[0][1]], 'letters': True, 'perspective': True}
for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ_':
    p = os.path.join(SRC, f'tile-{c}.png')
    if os.path.exists(p):
        save(Image.open(p), f'tile-{c}', quality=90)
# rack: slot origins in the rack layer; one sprite per letter rendered in the middle slot
s3 = S['slots'][3]['origin_px']; rr = RT['rtile_region_px']
reg['rack'] = {'size': list(rack_im.size), 'elevation_deg': S['elev'],
               'slots': [Rk(sl['origin_px']) for sl in S['slots']],
               'ledge_top': round(S['ledge_top_px'] - cut, 3),
               'tile': {'size': [rr[2] - rr[0], rr[3] - rr[1]], 'offset': [rr[0] - s3[0], rr[1] - s3[1]],
                        'face': [[q[0] - s3[0], q[1] - s3[1]] for q in S['slots'][3]['face_px']]}}
for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ_':
    p = os.path.join(SRC, f'rack-tile-{c}.png')
    if os.path.exists(p):
        save(Image.open(p), f'rack-tile-{c}', quality=90)
# plain sprites for code paths that ask for 'tile' / 'rack-tile'
save(Image.open(os.path.join(SRC, 'tile-_.png')), 'tile', quality=90)
save(Image.open(os.path.join(SRC, 'rack-tile-_.png')), 'rack-tile', quality=90)
reg['bytes'] = sizes
json.dump(reg, open(os.path.join(DST, 'registration.json'), 'w'), indent=1)
print('board', board_im.size, 'rack', rack_im.size, 'intrusions', S['grid_intrusions'])
print('total webp 2x', round(sum(v for k, v in sizes.items() if k.endswith('.webp') and '@1x' not in k) / 1024, 1), 'KB (all letters)')
