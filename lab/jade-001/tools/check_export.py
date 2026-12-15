"""Check a game export (lab/game-export/<theme>) and compose a proof image per view from the registration data alone.

    python tools/check_export.py <export_dir> <proof_out_prefix>

Places tiles on A1, H8, O15, D12 and all 7 rack slots exactly as a game following README.md would, round-trips every
cell centre through the homography, and checks file counts and the 128 px square scale.
"""
import json, os, sys
import numpy as np
from PIL import Image

D, OUTP = sys.argv[1], sys.argv[2]

def homography(q):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = q
    A = []; b = []
    for (u, v), (x, y) in zip([(0, 0), (1, 0), (1, 1), (0, 1)], q):
        A += [[u, v, 1, 0, 0, 0, -u * x, -v * x], [0, 0, 0, u, v, 1, -u * y, -v * y]]; b += [x, y]
    h = np.append(np.linalg.solve(np.array(A, float), np.array(b, float)), 1).reshape(3, 3)
    fwd = lambda u, v: (lambda p: (p[0] / p[2], p[1] / p[2]))(h @ [u, v, 1])
    hi = np.linalg.inv(h)
    inv = lambda x, y: (lambda p: (p[0] / p[2], p[1] / p[2]))(hi @ [x, y, 1])
    return fwd, inv

bad = []
for view in ('overhead', 'seated'):
    d = os.path.join(D, view)
    if not os.path.isdir(d):
        continue
    R = json.load(open(os.path.join(d, 'registration.json')))
    g = R['board']['grid']; fwd, inv = homography([g['tl'], g['tr'], g['br'], g['bl']])
    for sub in ('tiles', 'rack-tiles'):
        n = len([f for f in os.listdir(os.path.join(d, sub)) if f.endswith('.png')])
        if n != 27: bad.append(f'{view}/{sub}: {n} files')
    miss = sum(1 for i in range(225) if (lambda uv: (int(uv[0] * 15), int(uv[1] * 15)))(inv(*fwd((i % 15 + .5) / 15, (i // 15 + .5) / 15))) != (i % 15, i // 15))
    if miss: bad.append(f'{view}: {miss} cells fail the tap round-trip')
    T = R['board']['tile']
    if view == 'overhead':
        w = (g['tr'][0] - g['tl'][0]) / 15
        if abs(w - 128) > 1.5: bad.append(f'overhead square {w:.1f} px, not 128')
    else:
        x0 = fwd(7 / 15, 7 / 15)[0]; x1 = fwd(8 / 15, 7 / 15)[0]
        if abs(x1 - x0 - 128) > 2.5: bad.append(f'seated H8 square {x1 - x0:.1f} px, not 128')
    board = Image.open(os.path.join(d, 'board.png')).convert('RGBA')
    rack = Image.open(os.path.join(d, 'rack.png')).convert('RGBA'); front = Image.open(os.path.join(d, 'rack-front.png')).convert('RGBA')
    for cell, ch in sorted({0: 'A', 112: 'H', 224: 'O', 168: 'D', 113: 'E', 114: 'X'}.items(), key=lambda kv: kv[0] // 15):
        c, r = cell % 15, cell // 15
        tl = fwd(c / 15, r / 15); sp = Image.open(os.path.join(d, 'tiles', ch + '.png')).convert('RGBA')
        k = (1, 1)
        if view == 'seated':
            q = [fwd((c + a) / 15, (r + b) / 15) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            cw = max(p[0] for p in q) - min(p[0] for p in q); chh = max(p[1] for p in q) - min(p[1] for p in q)
            k = (cw / T['ref_cell'][0], chh / T['ref_cell'][1]); tl = (min(p[0] for p in q), min(p[1] for p in q))
            sp = sp.resize((max(1, round(sp.width * k[0])), max(1, round(sp.height * k[1]))), Image.LANCZOS)
        board.alpha_composite(sp, (round(tl[0] + T['offset_from_cell_tl'][0] * k[0]), round(tl[1] + T['offset_from_cell_tl'][1] * k[1])))
    RT = R['rack']['tile']
    for s, ch in enumerate('QUARTZ_'):
        o = R['rack']['slots'][s]; sp = Image.open(os.path.join(d, 'rack-tiles', ('blank' if ch == '_' else ch) + '.png')).convert('RGBA')
        rack.alpha_composite(sp, (round(o[0] + RT['offset_from_slot'][0]), round(o[1] + RT['offset_from_slot'][1])))
    rack.alpha_composite(front)
    L = R['layout']
    if L['attached']:
        H = round(L['board_layout_height']); W = max(board.width, rack.width)
        out = Image.new('RGBA', (W, H + rack.height), (228, 224, 216, 255)); out.alpha_composite(board, (0, 0)); out.alpha_composite(rack, (0, H))
    else:
        gap = 60; W = max(board.width, rack.width)
        out = Image.new('RGBA', (W, board.height + gap + rack.height), (228, 224, 216, 255))
        out.alpha_composite(board, ((W - board.width) // 2, 0)); out.alpha_composite(rack, ((W - rack.width) // 2, board.height + gap))
    out = out.convert('RGB'); out.thumbnail((1400, 1400)); out.save(f'{OUTP}-{view}.jpg', quality=85)
    print(view, 'board', board.size, 'rack', rack.size, 'proof', f'{OUTP}-{view}.jpg')
print('PROBLEMS' if bad else 'OK', bad)
