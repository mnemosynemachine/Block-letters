"""Lift rack slots so every rack tile's engraved value clears the front ledge (rack-front.png).

    python tools/rack_value_clear.py lab/game-export [--check]

At the exported rack cameras the ledge's top face (drawn from rack-front.png, which starts ~20 px above rack.ledge_top) hid
the lower part of the bottom-left value on every overhead rack (6-27 px) and touched it on Foundry seated. This moves
rack.slots[*][1] up by the overlap plus a margin, per theme and view, and records the shift as rack.values_lift_px. The
ledge still hides the tile's feet (the sprite runs ~30 px below the face), so no gap opens. Idempotent: re-running
measures the current slots and adds nothing when values already clear. --check only reports.
"""
import json, os, sys
import numpy as np
from PIL import Image

ROOT, CHECK = sys.argv[1], '--check' in sys.argv
MARGIN = 10  # rack px of clear ledge-free space under the value's lowest ink

def value_bottom(sprite):
    """Lowest ink row of the bottom-left value in a rack-tile sprite, or None."""
    s = np.asarray(sprite.convert('RGBA')).astype(int); H, W = s.shape[:2]
    face = np.median(s[int(H * .3):int(H * .5), int(W * .05):int(W * .2), :3].reshape(-1, 3), 0)
    reg = s[int(H * .5):, :int(W * .3)]
    ink = (np.abs(reg[..., :3] - face).sum(-1) > 150) & (reg[..., 3] > 200)
    ys = np.where(ink.any(1))[0]
    return int(H * .5) + int(ys.max()) if len(ys) else None

def overlap(d, R):
    """Worst (value bottom - ledge top) over all slots and sample letters, in rack px; > 0 means covered."""
    front = np.asarray(Image.open(os.path.join(d, 'rack-front.png')))[..., 3]
    ox, oy = R['tile']['offset_from_slot']; worst = -1e9
    for L in 'ABEIOST':
        sp = Image.open(os.path.join(d, 'rack-tiles', L + '.png')); vb = value_bottom(sp)
        if vb is None: continue
        W = sp.size[0]
        for sx, sy in R['slots']:
            x0 = int(sx + ox); cols = front[:, max(0, x0 + 5):x0 + int(W * .3)]
            rows = np.where(cols.max(1) > 40)[0]; rows = rows[rows > sy - 200]
            if len(rows): worst = max(worst, sy + oy + vb - rows.min())
    return worst

bad = []
for theme in sorted(os.listdir(ROOT)):
    for view in ('overhead', 'seated'):
        d = os.path.join(ROOT, theme, view); f = os.path.join(d, 'registration.json')
        if not os.path.isfile(f): continue
        reg = json.load(open(f)); R = reg['rack']
        w = overlap(d, R); lift = max(0.0, round(w + MARGIN, 1))
        if CHECK or lift == 0:
            print(f'{theme:13} {view:8} value vs ledge {w:+6.1f} px', 'COVERED' if w > -MARGIN + .5 else 'ok')
            if w > -MARGIN + .5: bad.append(f'{theme}/{view}')
            continue
        R['slots'] = [[x, round(y - lift, 2)] for x, y in R['slots']]
        R['values_lift_px'] = round(R.get('values_lift_px', 0) + lift, 1)
        json.dump(reg, open(f, 'w'), indent=1)
        print(f'{theme:13} {view:8} value vs ledge {w:+6.1f} px -> slots lifted {lift} px, now {overlap(d, R):+.1f}')
if CHECK: print('all values clear' if not bad else f'covered: {bad}'); sys.exit(1 if bad else 0)
