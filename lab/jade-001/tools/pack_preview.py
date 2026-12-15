"""Pack a board's assets for the published preview: 2x only, and the 28 tile sprites of each kind
in one atlas sheet (the artifact holds at most 512 files). Usage: pack_preview.py <assets dir> <out dir>"""
import json, os, sys
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
names = [chr(c) for c in range(65, 91)] + ['_', '']
cols = 7
reg = json.load(open(os.path.join(src, 'registration.json')))
sheets = {}
for base in ('tile', 'rack-tile'):
    ims = [Image.open(os.path.join(src, f'{base}-{n}.webp' if n else f'{base}.webp')).convert('RGBA') for n in names]
    w, h = ims[0].size
    assert all(i.size == (w, h) for i in ims)
    rows = -(-len(names) // cols)
    sheet = Image.new('RGBA', (cols * w, rows * h), (0, 0, 0, 0))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % cols) * w, (k // cols) * h))
    f = f'{base}s-atlas.webp'
    sheet.save(os.path.join(out, f), 'WEBP', quality=90, alpha_quality=100, method=6)
    sheets[base] = {'file': f, 'w': w, 'h': h}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seam import feather
from gridfix import fix_crossings
board, rack = (Image.open(os.path.join(src, n + '.webp')) for n in ('board', 'rack-back'))
if reg.get('attached', True) and not reg['board'].get('overlap') and board.height == reg['board']['size'][1]:   # packaged before the seam fix
    board, rack, reg['board']['overlap'] = feather(board, rack)
if not reg['board'].get('crossings_fixed'):                                        # packaged before the speck fix
    board, n = fix_crossings(board, reg['board']['grid']); reg['board']['crossings_fixed'] = n
board.save(os.path.join(out, 'board.webp'), 'WEBP', quality=88, alpha_quality=100, method=6)
rack.save(os.path.join(out, 'rack-back.webp'), 'WEBP', quality=88, alpha_quality=100, method=6)
with open(os.path.join(src, 'rack-front.webp'), 'rb') as a, open(os.path.join(out, 'rack-front.webp'), 'wb') as b:
    b.write(a.read())
reg['atlas'] = {'cols': cols, 'names': names, 'sheets': sheets}
json.dump(reg, open(os.path.join(out, 'registration.json'), 'w'))
print(out, sorted(os.listdir(out)), sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out)))
