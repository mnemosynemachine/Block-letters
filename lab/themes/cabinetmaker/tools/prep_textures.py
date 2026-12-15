"""Cabinetmaker: derive every texture the scene needs from the Grok kit plus original procedural art.

    python tools/prep_textures.py        (run from lab/themes/cabinetmaker)

Writes textures/:
  acanthus-height.png   two periods of Grok IMG_1002 (acanthus frieze), ends cross-faded so it tiles
  star-veneers.png      Grok IMG_1004 (parquetry star) posterised into three veneers + alpha (corner marquetry)
  rose-veneers.png      original compass-rose medallion for the centre (drawn here), veneer colours + alpha
  spindle-profile.json  radius profile of Grok IMG_1006 (turned spindle) for a lathe-revolved rack post
  burl.jpg              Grok IMG_0994 burl walnut (copied; used for the double-word squares)
"""
import json, math, os, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
K = os.path.join(HERE, '..', 'grok-001')
OUT = os.path.join(HERE, '..', 'textures')
os.makedirs(OUT, exist_ok=True)
L = lambda f: Image.open(os.path.join(K, f))

# veneer palette (linear-ish sRGB picks; the shader adds grain on top)
HOLLY = (236, 228, 206)
SATIN = (214, 166, 92)
PADAUK = (170, 62, 30)
EBONY = (28, 22, 20)

# ---- acanthus frieze: period measured by autocorrelation = 475 px; take two periods, cross-fade 70 px
a = np.asarray(L('IMG_1002.jpg').convert('L')).astype(np.float32)[280:700]
P, F, x0 = 2 * 475, 70, 120
seg = a[:, x0:x0 + P].copy()
tail = a[:, x0 + P:x0 + P + F]
w = np.linspace(0, 1, F)[None, :]
seg[:, :F] = seg[:, :F] * w + tail * (1 - w)          # the strip's start now continues its own end
seg = np.clip((seg - 18) / (235 - 18), 0, 1)           # black background = 0 (ground), relief = up to 1
Image.fromarray((seg * 65535).astype(np.uint16)).save(os.path.join(OUT, 'acanthus-height.png'))

# ---- parquetry star: three grey bands -> three veneers
g = np.asarray(L('IMG_1004.jpg').convert('L'))[176:1208, 194:1215]
n = max(g.shape); sq = np.zeros((n, n), np.uint8)
sq[(n - g.shape[0]) // 2:(n - g.shape[0]) // 2 + g.shape[0], (n - g.shape[1]) // 2:(n - g.shape[1]) // 2 + g.shape[1]] = g
g = np.asarray(Image.fromarray(sq).filter(ImageFilter.MedianFilter(5)))
rgb = np.zeros((n, n, 3), np.uint8); al = np.zeros((n, n), np.uint8)
for lo, hi, col in ((22, 96, PADAUK), (96, 185, SATIN), (185, 256, HOLLY)):
    m = (g >= lo) & (g < hi); rgb[m] = col; al[m] = 255
im = Image.fromarray(np.dstack([rgb, al]), 'RGBA').resize((1024, 1024), Image.LANCZOS)
im.save(os.path.join(OUT, 'star-veneers.png'))

# ---- centre compass rose (original): four long cardinal rays reach 2.4 squares along the clear
# cross of plain squares; four short diagonal rays and two concentric stars stay inside the start square.
S = 2048; R = 3.0                                  # image covers [-R, R] board units around H8
topx = lambda x, y: (S / 2 + x / R * S / 2, S / 2 - y / R * S / 2)
rose = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(rose)
def ray(ang, length, half_w, light, dark, inner=0.0):
    ca, sa = math.cos(ang), math.sin(ang); px, py = -sa, ca
    tip = (ca * length, sa * length)
    b1 = (ca * inner + px * half_w, sa * inner + py * half_w); b2 = (ca * inner - px * half_w, sa * inner - py * half_w)
    root = (ca * inner, sa * inner)
    d.polygon([topx(*root), topx(*b1), topx(*tip)], fill=light + (255,))
    d.polygon([topx(*root), topx(*tip), topx(*b2)], fill=dark + (255,))
for k in range(4):                                  # diagonal short rays (inside H8: |x|,|y| < 0.46)
    ray(math.pi / 4 + k * math.pi / 2, 0.62, 0.16, SATIN, PADAUK)
for k in range(4):                                  # cardinal long rays
    ray(k * math.pi / 2, 2.42, 0.30, HOLLY, EBONY)
for k in range(8):                                  # inner eight-point star
    ray(k * math.pi / 4 + math.pi / 8, 0.30, 0.07, HOLLY, PADAUK)
for k in range(4):
    ray(k * math.pi / 2, 0.22, 0.09, SATIN, EBONY)
rose.save(os.path.join(OUT, 'rose-veneers.png'))

# ---- turned spindle: half-width per row of the silhouette (top row first), normalised
s = np.asarray(L('IMG_1006.jpg').convert('L')) > 40
rows = [r for r in range(s.shape[0]) if s[r].any()]
r0, r1 = rows[0], rows[-1]
axis = np.median([(np.where(s[r])[0].min() + np.where(s[r])[0].max()) / 2 for r in rows])
prof = []
for r in range(r0, r1 + 1, 6):
    xs = np.where(s[r])[0]
    prof.append(float((xs.max() - xs.min()) / 2) if len(xs) else 0.0)
hpx = r1 - r0
json.dump({'height_px': hpx, 'radius_px': prof, 'step_px': 6, 'max_radius_px': max(prof)}, open(os.path.join(OUT, 'spindle-profile.json'), 'w'))

shutil.copy(os.path.join(K, 'IMG_0994.jpg'), os.path.join(OUT, 'burl.jpg'))
print('ok', OUT)
