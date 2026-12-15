"""Prepare Maison height maps from Grok's kit (run once; outputs in ../textures).
- laurel-height.png / laurel-intaglio.png (inverted, used on the board): Grok IMG_1152 wreath + rosette with the four corner pieces removed
  (connected components touching the image corners) and a soft circular fade.
- bead-band.png: one seamless period of Grok IMG_1028 bead-and-reel moulding.
- rosette-height.png: Grok IMG_1030 floral medallion (for the corner blocks), circle-masked.
"""
import os, numpy as np
from PIL import Image
from scipy import ndimage
H = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(H, '..'); OUT = os.path.join(K, 'textures')
os.makedirs(OUT, exist_ok=True)

a = np.asarray(Image.open(os.path.join(K, 'grok-002/IMG_1152-laurel-corner.jpg')).convert('L')).astype(np.float32)
n = a.shape[0]
lab, k = ndimage.label(a > 18)
yy, xx = np.mgrid[0:n, 0:n]; c = (n - 1) / 2
r = np.hypot(xx - c, yy - c) / n
for i in range(1, k + 1):
    cy, cx = ndimage.center_of_mass(lab == i)
    if min(abs(cx - c), abs(cy - c)) > 0.30 * n:        # the four corner pieces
        a[lab == i] = 0
a *= np.clip((0.49 - r) / 0.02, 0, 1)
Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, 'laurel-height.png'))
# intaglio version for the board: the laurel is cut INTO the marble (white = uncut surface)
# and the cut is water-gilded, so the field stays white marble around a gold laurel
Image.fromarray((255 - a.clip(0, 255)).astype(np.uint8)).save(os.path.join(OUT, 'laurel-intaglio.png'))

b = np.asarray(Image.open(os.path.join(K, 'grok-001/IMG_1028.jpg')).convert('L')).astype(np.float32)[436:582]
prof = b.mean(0) - b.mean()
ac = [np.dot(prof[:-p], prof[p:]) / (len(prof) - p) for p in range(100, 500)]
p = 100 + int(np.argmax(ac))
x0 = 200
band = b[:, x0:x0 + p]
Image.fromarray(band.astype(np.uint8)).save(os.path.join(OUT, 'bead-band.png'))
print('bead period px', p, 'band', band.shape)

m = np.asarray(Image.open(os.path.join(K, 'grok-001/IMG_1030.jpg')).convert('L')).astype(np.float32)
n = m.shape[0]; yy, xx = np.mgrid[0:n, 0:n]; r = np.hypot(xx - (n - 1) / 2, yy - (n - 1) / 2) / n
m *= np.clip((0.485 - r) / 0.01, 0, 1)
Image.fromarray(m.astype(np.uint8)).save(os.path.join(OUT, 'rosette-height.png'))
