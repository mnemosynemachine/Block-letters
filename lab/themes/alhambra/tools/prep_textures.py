"""Tone Grok kit 001 (lab/themes/alhambra/grok-001) into the textures the Alhambra scene uses.

    python prep_textures.py <grok_dir> <out_dir>

Colour: the green and orange glazes are toned down (David), all glazes slightly muted so the
cream tiles stay the brightest thing on the board. Relief art is cropped to its subject and
converted to greyscale height maps (black = ground).
"""
import sys, os, colorsys, numpy as np
from PIL import Image, ImageOps

G, O = sys.argv[1], sys.argv[2]
os.makedirs(O, exist_ok=True)
L = lambda n: Image.open(os.path.join(G, n)).convert('RGB')

def hsv(im, dh=0.0, s=1.0, v=1.0, size=1024):
    h = np.asarray(im.resize((size, size), Image.LANCZOS).convert('HSV')).astype(np.float32)
    h[..., 0] = (h[..., 0] + dh * 256) % 256; h[..., 1] = np.clip(h[..., 1] * s, 0, 255); h[..., 2] = np.clip(h[..., 2] * v, 0, 255)
    return Image.fromarray(h.astype('uint8'), 'HSV').convert('RGB')

hsv(L('IMG_1086.jpg'), 0.0, 0.62, 0.90).save(os.path.join(O, 'zellige.jpg'), quality=92)      # field squares
st = np.asarray(L('IMG_1087.jpg').resize((1024, 1024), Image.LANCZOS)).astype(np.float32)
Image.fromarray(np.clip(st * np.array([1.0, 0.965, 0.90]) * 0.98, 0, 255).astype('uint8')).save(os.path.join(O, 'stucco.jpg'), quality=92)
ImageOps.autocontrast(L('IMG_1087.jpg').convert('L').resize((1024, 1024), Image.LANCZOS), cutoff=1).save(os.path.join(O, 'stucco-h.png'))
hsv(L('IMG_1089.jpg'), 0.0, 0.92, 0.86).save(os.path.join(O, 'cobalt.jpg'), quality=92)       # TL
hsv(L('IMG_1090.jpg'), 0.035, 0.62, 0.50).save(os.path.join(O, 'emerald.jpg'), quality=92)    # DW: toned to a deep bottle green
hsv(L('IMG_1091.jpg'), -0.022, 0.72, 0.66).save(os.path.join(O, 'terracotta.jpg'), quality=92) # TW: toned to a madder red
hsv(L('IMG_1092.jpg'), -0.006, 0.80, 0.92).save(os.path.join(O, 'gold.jpg'), quality=92)      # DL + gilding
def height(n, box, name, size=None):
    im = L(n).convert('L').crop(box)
    if size: im = im.resize(size, Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    a = np.clip((a - 18) / (a.max() - 18), 0, 1)        # black background -> exactly 0
    Image.fromarray((a * 255).astype('uint8')).save(os.path.join(O, name))
# stars: square crops centred on the subject
for n, nm in (('IMG_1094.jpg', 'star-corner.png'), ('IMG_1095.jpg', 'star-centre.png')):
    a = np.asarray(L(n).convert('L')); ys, xs = np.where(a > 40)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2; r = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2 + 12
    height(n, (int(cx - r), int(cy - r), int(cx + r), int(cy + r)), nm, (1024, 1024))
height('IMG_1096.jpg', (36, 346, 1757, 666), 'wave-band.png')
height('IMG_1097.jpg', (184, 115, 494, 2444), 'column.png')
print(sorted(os.listdir(O)))
