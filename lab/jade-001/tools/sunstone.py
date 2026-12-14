"""Original procedural sun-stone height map for Experiment 005 (no third-party imagery).
White = uncarved jade surface (tiles rest on it), black = carved floor.
Concentric bands after the structure of Mexica calendar stones: ollin cartouches,
20 day-sign cartouches, bead band, 8 major + 8 minor rays, stepped-fret (xicalcoliuhqui) rim.
Usage: python sunstone.py out.png [radius_cells=5.6] [px_per_cell=120] [medallion.jpg]
With a medallion (Grok IMG_0952 sun face, white relief on black), its luminance becomes the height
inside the inner ring (r < 1.93), replacing the ollin cartouches."""
import sys, math
import numpy as np
from PIL import Image, ImageFilter
out = sys.argv[1]
R = float(sys.argv[2]) if len(sys.argv) > 2 else 5.6
PPC = int(sys.argv[3]) if len(sys.argv) > 3 else 120
n = int(2 * R * PPC)
c = (np.arange(n) + 0.5) / PPC - R
X, Y = np.meshgrid(c, -c)
r = np.hypot(X, Y) / R * 5.6            # design radius is 5.6 units; scale to R
th = np.arctan2(Y, X) % (2 * np.pi)
H = np.ones_like(r)
def band(a, b): return (r >= a) & (r < b)
def ring(a, w=0.07): return np.abs(r - a) < w / 2
carved = band(0.70, 5.55)
H[carved] = 0.0
raised = np.zeros_like(r, bool)
# centre: plain raised boss (the centre square itself is a mother-of-pearl inlay)
raised |= r < 0.70
for a in (0.82, 1.98, 2.98, 3.52, 4.72, 5.50):
    raised |= ring(a, 0.08)
# ollin: four square cartouches on the diagonals with a raised border and inner dot
for k in range(4):
    ang = math.pi / 4 + k * math.pi / 2
    cx, cy = 1.40 * math.cos(ang), 1.40 * math.sin(ang)
    u = (X / R * 5.6 - cx); v = (Y / R * 5.6 - cy)
    a = np.maximum(np.abs(u), np.abs(v))
    raised |= (a < 0.40) & (a > 0.31)
    raised |= np.hypot(u, v) < 0.12
# small glyph rings between the ollin cartouches
for k in range(4):
    ang = k * math.pi / 2
    u = X / R * 5.6 - 1.40 * math.cos(ang); v = Y / R * 5.6 - 1.40 * math.sin(ang)
    d = np.hypot(u, v)
    raised |= np.abs(d - 0.22) < 0.04
# 20 day-sign cartouches
s20 = (th / (2 * np.pi) * 20) % 1.0
b20 = band(2.02, 2.94)
raised |= b20 & ((s20 < 0.05) | (s20 > 0.95))
t = (r - 2.02) / 0.92
inner = b20 & (s20 > 0.22) & (s20 < 0.78) & (t > 0.2) & (t < 0.8)
edge = b20 & (s20 > 0.17) & (s20 < 0.83) & (t > 0.13) & (t < 0.87) & ~inner
raised |= edge
dot = b20 & (np.abs(s20 - 0.5) < 0.09) & (np.abs(t - 0.5) < 0.12)
raised |= dot
# bead band: 40 raised beads
s40 = (th / (2 * np.pi) * 40) % 1.0
bd = np.hypot((s40 - 0.5) * 2 * np.pi * 3.25 / 40, r - 3.25)
raised |= bd < 0.14
# rays: 8 major (pointing out), 8 minor between, in the band 3.56-4.68
def rays(count, off, half_w, length):
    s = ((th - off) / (2 * np.pi) * count + 0.5) % 1.0 - 0.5          # -0.5..0.5 around each ray axis
    tt = (r - 3.56) / length
    w = half_w * (1 - tt)
    return band(3.56, 3.56 + length) & (np.abs(s) < w) 
major = rays(8, 0.0, 0.30, 1.12)
minor = rays(8, np.pi / 8, 0.22, 0.70)
raised |= major | minor
# groove inside each major ray (a carved spine)
s8 = ((th) / (2 * np.pi) * 8 + 0.5) % 1.0 - 0.5
raised &= ~(major & (np.abs(s8) < 0.03) & (r < 4.4))
# xicalcoliuhqui stepped fret in the outer band 4.76-5.46
s = (th / (2 * np.pi) * 36) % 1.0
t = (r - 4.76) / 0.70
fb = band(4.76, 5.46)
stair = 0.12 + 0.76 * np.minimum(np.floor(s * 5), 4) / 4   # interlocking staircases split by a stepped groove
fret = fb & ((t < stair - 0.11) | (t > stair + 0.11)) & ~((s > 0.955) | (s < 0.045))
raised |= fret
H[raised] = 1.0
if len(sys.argv) > 4:
    med = Image.open(sys.argv[4]).convert('L')
    a = np.asarray(med, np.float32) / 255.0
    ys, xs = np.where(a > 0.16)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    rad = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2
    k = 1.90 / rad                                   # medallion ray tips just inside the 1.98 ring
    rr = r
    inside = rr < 1.93
    mx = (X / R * 5.6) / k + cx; my = (-Y / R * 5.6) / k + cy
    mi = np.clip(mx.astype(int), 0, a.shape[1] - 1); mj = np.clip(my.astype(int), 0, a.shape[0] - 1)
    hm = np.clip((a[mj, mi] - 0.12) / 0.8, 0, 1) ** 0.8
    H[inside] = hm[inside]
img = Image.fromarray((H * 255).astype(np.uint8))
img = img.filter(ImageFilter.GaussianBlur(PPC * 0.012))   # softened, hand-carved edges
img.save(out)
print(out, img.size)
