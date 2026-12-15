"""Prepare Basilica textures and height maps from the Grok kit (grok-001 + grok-002 redos).

    python tools/prep.py            (writes textures/)

Colour swatches are copied as-is (map once per object, never mirror-tiled). Height maps are greyscale
PNGs, white = high: the Grok carvings are lit renders, so luminance is only an approximation of height;
it is blurred slightly for displacement and the sharp version is kept for shading detail.
"""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..')
G1, G2, T = os.path.join(K, 'grok-001'), os.path.join(K, 'grok-002'), os.path.join(K, 'textures')
os.makedirs(T, exist_ok=True)
L = lambda p: Image.open(p).convert('L')

for src, dst in (('grok-001/IMG_0968.jpg', 'marble.jpg'), ('grok-001/IMG_0969.jpg', 'walnut.jpg'),
                 ('grok-001/IMG_0970.jpg', 'vellum.jpg'), ('grok-002/IMG_1129-porphyry.jpg', 'porphyry.jpg'),
                 ('grok-001/IMG_0972.jpg', 'lapis.jpg'), ('grok-001/IMG_0973.jpg', 'verde-antico.jpg'),
                 ('grok-001/IMG_0974.jpg', 'gold-mosaic.jpg')):
    Image.open(os.path.join(K, src)).convert('RGB').save(os.path.join(T, dst), quality=92)

# Tracery band IMG_0975: the arches are irregular; columns 306..1476 (1170 px) is the window whose two ends
# match best (mean abs diff 1.8/255 over 6 columns), so it repeats along each frame side without a seam.
a = L(os.path.join(G1, 'IMG_0975.jpg')).crop((306, 332, 1476, 672))
a.save(os.path.join(T, 'tracery-band.png'))

# Arcade IMG_0978 (rack back wall): period 199 px; take 8 bays.
a = L(os.path.join(G1, 'IMG_0978.jpg')).crop((0, 305, 1792, 700))
arr = np.asarray(a).astype(float); best = None
for x0 in range(0, 1792 - 1596):
    d = np.abs(arr[:, x0:x0 + 4] - arr[:, x0 + 1592:x0 + 1596]).mean()
    if best is None or d < best[0]: best = (d, x0)
a.crop((best[1], 0, best[1] + 1592, a.height)).save(os.path.join(T, 'arcade-band.png'))

# Rose window IMG_0977: centre disc; outside the outer ring is the uncarved surface (white).
r = L(os.path.join(G1, 'IMG_0977.jpg'))
arr = np.asarray(r).astype(float)
ys, xs = np.where(arr > 60); cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
R = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2 + 2
r = r.crop((int(cx - R), int(cy - R), int(cx + R), int(cy + R))).resize((1400, 1400), Image.LANCZOS)
arr = np.asarray(r).astype(float) / 255
yy, xx = np.mgrid[0:1400, 0:1400]; d = np.hypot(xx - 699.5, yy - 699.5) / 700
arr = np.clip((arr - 0.08) / 0.62, 0, 1)            # floor of the openings -> 0, tracery tops -> 1
arr = np.where(d > 0.995, 1.0, arr)
Image.fromarray((arr * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.2)).save(os.path.join(T, 'rose-height.png'))

# Gargoyle corner medallion IMG_1148 (redo): square panel, front-on relief.
g = L(os.path.join(G2, 'IMG_1148-gargoyle-corner.jpg'))
arr = np.asarray(g); ys, xs = np.where(arr > 40)
g = g.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)).resize((1024, 1024), Image.LANCZOS)
g = ImageOps.autocontrast(g, cutoff=1)
g.filter(ImageFilter.GaussianBlur(5)).save(os.path.join(T, 'gargoyle-height.png'))
g.save(os.path.join(T, 'gargoyle-detail.png'))

# Spire post IMG_0979: front elevation for post_from_map (threshold silhouette, grey = depth).
s = L(os.path.join(G1, 'IMG_0979.jpg'))
arr = np.asarray(s); ys, xs = np.where(arr > 30)
s.crop((xs.min() - 4, ys.min() - 4, xs.max() + 5, ys.max() + 5)).save(os.path.join(T, 'spire-post.png'))
print('textures ->', T)
