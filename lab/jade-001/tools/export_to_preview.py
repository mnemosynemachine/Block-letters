"""Turn a game export's overhead view (lab/game-export/<theme>/overhead) into preview-page assets (web/assets-<exp>-legible),
downscaled by K (default 1792/2520), WebP 2x + @1x, in app.js's registration shape (as package_split.py writes).

    python tools/export_to_preview.py <export_view_dir> <web_assets_dir> [K]
"""
import json, os, sys
from PIL import Image
SRC, DST = sys.argv[1], sys.argv[2]
K = float(sys.argv[3]) if len(sys.argv) > 3 else 1792 / 2520
os.makedirs(DST, exist_ok=True)
E = json.load(open(os.path.join(SRC, 'registration.json')))
assert E['view'] == 'overhead'
sizes = {}
def save(im, name, quality=86):
    im = im.resize((max(1, round(im.width * K)), max(1, round(im.height * K))), Image.LANCZOS)
    for t, tag in ((1.0, ''), (0.5, '@1x')):
        out = im if t == 1.0 else im.resize((max(1, round(im.width * t)), max(1, round(im.height * t))), Image.LANCZOS)
        p = os.path.join(DST, f'{name}{tag}.webp'); out.save(p, quality=quality, method=6); sizes[f'{name}{tag}.webp'] = os.path.getsize(p)
    return im.size
s = lambda v: [round(x * K, 3) for x in v] if isinstance(v, list) else round(v * K, 3)
B = E['board']; T = B['tile']; R = E['rack']; RT = R['tile']
bs = save(Image.open(os.path.join(SRC, 'board.png')), 'board')
rs = save(Image.open(os.path.join(SRC, 'rack.png')), 'rack-back'); save(Image.open(os.path.join(SRC, 'rack-front.png')), 'rack-front')
for c in [chr(x) for x in range(65, 91)] + ['_']:
    f = 'blank' if c == '_' else c
    save(Image.open(os.path.join(SRC, 'tiles', f + '.png')), f'tile-{c}', 90)
    save(Image.open(os.path.join(SRC, 'rack-tiles', f + '.png')), f'rack-tile-{c}', 90)
save(Image.open(os.path.join(SRC, 'tiles', 'blank.png')), 'tile', 90); save(Image.open(os.path.join(SRC, 'rack-tiles', 'blank.png')), 'rack-tile', 90)
reg = {'attached': False, 'view': 'legible', 'source': 'game export ' + SRC, 'grid_intrusions': E['grid_intrusions'],
       'board': {'size': list(bs), 'overlap': 0, 'crossings_fixed': 1, 'camera': E['camera']['board'],
                 'grid': {k: s(v) for k, v in B['grid'].items()}, 'inlays': {},
                 'tile': {'size': s(T['size']), 'offset': s(T['offset_from_cell_tl']), 'face': [s(p) for p in T['face']],
                          'ref_cell': s(T['ref_cell']), 'letters': True, 'perspective': False}},
       'rack': {'size': list(rs), 'camera': E['camera']['rack'], 'slots': [s(p) for p in R['slots']], 'ledge_top': s(R['ledge_top']),
                'tile': {'size': s(RT['size']), 'offset': s(RT['offset_from_slot']), 'face': [s(p) for p in RT['face']]}},
       'bytes': sizes}
json.dump(reg, open(os.path.join(DST, 'registration.json'), 'w'), indent=1)
print(DST, 'board', bs, 'rack', rs)
