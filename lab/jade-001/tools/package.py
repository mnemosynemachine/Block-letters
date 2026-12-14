"""Package Cycles renders into web assets plus one registration file.

    python tools/package.py <render_dir> <web_assets_dir>

Every coordinate in registration.json is in pixels of the 2x (full-size)
asset. The page scales one stage; nothing is measured from images at runtime.
"""
import json, os, sys
from PIL import Image

SRC, DST = sys.argv[1], sys.argv[2]
os.makedirs(DST, exist_ok=True)
J = lambda n: json.load(open(os.path.join(SRC, n)))
sizes = {}

def clean_shadow(im):
    """The Cycles shadow catcher also records ambient occlusion from the
    studio world over the whole tabletop. Keep real contact/cast shadows and
    remove that uniform veil: for shadow-only (near-black, partly transparent)
    pixels, subtract the veil level measured at the image border."""
    import numpy as np
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3] / 255
    border = np.concatenate([al[:8].ravel(), al[-8:].ravel(), al[:, :8].ravel(), al[:, -8:].ravel()])
    base = float(np.median(border))
    lum = rgb.max(axis=2) / 255
    shadow = (lum < 0.04) & (al < 0.97)
    na = np.where(shadow, np.clip((al - base) / (1 - base), 0, 1), al)
    # feather shadow-only pixels toward the canvas edge so no hard rectangle shows
    h, w = al.shape
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]).astype(np.float32)
    feather = np.clip(edge / (0.05 * min(w, h)), 0, 1) ** 1.5
    na = np.where(shadow, na * feather, na)
    a[..., 3] = na * 255
    print('  shadow veil removed: alpha', round(base, 3))
    return Image.fromarray(a.astype('uint8'), 'RGBA')

def save(im, name, tiers=(1.0, 0.5), quality=86):
    """Write WebP (all browsers incl. Safari 14+) and AVIF (Safari 16+) per tier."""
    for t in tiers:
        tag = '' if t == 1.0 else '@1x'
        out = im if t == 1.0 else im.resize((max(1, round(im.width * t)), max(1, round(im.height * t))), Image.LANCZOS)
        for ext, kw in (('webp', dict(quality=quality, method=6)), ('avif', dict(quality=quality - 26, speed=4))):
            p = os.path.join(DST, f'{name}{tag}.{ext}')
            out.save(p, **kw)
            sizes[f'{name}{tag}.{ext}'] = os.path.getsize(p)

board = J('board_tilt.json'); tile = J('tile_tilt.json'); inl = J('inlays_tilt.json')
im = clean_shadow(Image.open(os.path.join(SRC, 'board_tilt.png')))
# crop transparent margin but keep the soft table shadow
bx = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
pad = 6
crop = (max(0, bx[0] - pad), max(0, bx[1] - pad), min(im.width, bx[2] + pad), min(im.height, bx[3] + pad))
ox, oy = crop[0], crop[1]
board_im = im.crop(crop)
save(board_im, 'board')
sh = lambda p: [round(p[0] - ox, 3), round(p[1] - oy, 3)]

reg = {'board': {'size': list(board_im.size), 'tilt_deg': board['tilt'],
                 'grid': {k: sh(v) for k, v in board['grid_corners_px'].items()}}}

# tile sprite: offset of sprite top-left from the owning cell's top-left
timg = Image.open(os.path.join(SRC, 'tile_tilt.png'))
save(timg, 'tile', quality=90)
r = tile['tile']['region_px']; ctl = tile['tile']['cell_tl_px']
reg['board']['tile'] = {'size': list(timg.size), 'offset': [r[0] - ctl[0], r[1] - ctl[1]],
                        'face': [[p[0] - ctl[0], p[1] - ctl[1]] for p in tile['tile']['face_px']]}

# experiment 003+: one engraved sprite per letter (A-Z, '_' = blank), same registration
LETTERS = [c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ_' if os.path.exists(os.path.join(SRC, f'tile-{c}.png'))]
if len(LETTERS) == 27:
    for c in LETTERS:
        save(Image.open(os.path.join(SRC, f'tile-{c}.png')), f'tile-{c}', quality=90)
    reg['board']['tile']['letters'] = True

# inlay sprites: crops from the inlay render, each relative to its cell's top-left
iimg = Image.open(os.path.join(SRC, 'inlays_tilt.png'))
rx, ry = inl['region_px'][0], inl['region_px'][1]
reg['board']['inlays'] = {}
for k, v in inl['inlays'].items():
    b = [round(x) for x in v['box_px']]
    c = iimg.crop((b[0] - rx, b[1] - ry, b[2] - rx, b[3] - ry)).convert('RGB')
    save(c, 'inlay-' + k.lower(), quality=88)
    reg['board']['inlays'][k] = {'size': list(c.size), 'offset': [b[0] - v['cell_tl_px'][0], b[1] - v['cell_tl_px'][1]]}

# rack layers share one camera and one canvas
back = clean_shadow(Image.open(os.path.join(SRC, 'rack_back.png'))); front = Image.open(os.path.join(SRC, 'rack_front.png'))
rb = J('rack_back.json'); rt = J('rack_tile.json')
a = back.getchannel('A').point(lambda x: 255 if x > 8 else 0).getbbox()
rc = (max(0, a[0] - 6), max(0, a[1] - 6), min(back.width, a[2] + 6), min(back.height, a[3] + 6))
save(back.crop(rc), 'rack-back')
save(front.crop(rc), 'rack-front')
rtimg = Image.open(os.path.join(SRC, 'rack_tile.png'))
save(rtimg, 'rack-tile', quality=90)
if len(LETTERS) == 27:
    for c in LETTERS:
        save(Image.open(os.path.join(SRC, f'rack-tile-{c}.png')), f'rack-tile-{c}', quality=90)
s0 = rt['slots'][0]['origin_px']; tr = rt['tile_region_px']
reg['rack'] = {'size': [rc[2] - rc[0], rc[3] - rc[1]], 'elevation_deg': rb['rack_camera_elevation_deg'],
               'slots': [[round(s['origin_px'][0] - rc[0], 3), round(s['origin_px'][1] - rc[1], 3)] for s in rb['slots']],
               'ledge_top': round(rb['ledge_top_px'] - rc[1], 3),
               'tile': {'size': list(rtimg.size), 'offset': [tr[0] - s0[0], tr[1] - s0[1]],
                        'face': [[p[0] - s0[0], p[1] - s0[1]] for p in rt['slots'][0]['face_px']]}}
reg['bytes'] = sizes
json.dump(reg, open(os.path.join(DST, 'registration.json'), 'w'), indent=1)
for k in sorted(sizes):
    print(f'{k:28s} {sizes[k]/1024:8.1f} KB')
print('total webp 2x', round(sum(v for k, v in sizes.items() if k.endswith('.webp') and '@1x' not in k) / 1024, 1), 'KB')
print('total avif 2x', round(sum(v for k, v in sizes.items() if k.endswith('.avif') and '@1x' not in k) / 1024, 1), 'KB')
