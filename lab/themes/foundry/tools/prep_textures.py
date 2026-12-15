"""Foundry: derive render-ready textures from Grok kit 001/002 and draw the guilloché field.

    python tools/prep_textures.py          (run from lab/themes/foundry)

Outputs in textures/:
  scroll-tile.png      one seamless 448 px period of the scroll border (Grok IMG_1015), height map
  guilloche.png        4096 px engraving mask for the centre: Grok's rosette IMG_1017 in the middle,
                       an original engine-turned field around it (wavy sunburst, flinqué rings, beads)
  (knurling, heat-tint and brushing are procedural in the shader: no texture)
  blued-steel.jpg, brushed-nickel.jpg, damascus.jpg, patina.jpg, engraved-silver.jpg, rose-gold.jpg  (symlinks into the kit)
"""
import os, shutil
import numpy as np
from PIL import Image, ImageFilter
K1, K2, OUT = 'grok-001', 'grok-002', 'textures'
os.makedirs(OUT, exist_ok=True)

# ---- scroll border: one period, background pushed to 0, light blur so displaced facets stay smooth
a = np.asarray(Image.open(f'{K1}/IMG_1015.jpg').convert('L')).astype(np.float32)
band = a[327:681]
P = 448
x0 = 672                                    # a period from the middle of the strip
t = band[:, x0:x0 + P].copy()
# cross-fade the last 24 px toward the pixels that precede the tile in the source, so the repeat is invisible
w = np.linspace(0, 1, 24)[None, :]
t[:, -24:] = t[:, -24:] * (1 - w) + band[:, x0 - 24:x0] * w
t = np.clip((t - 18) / (235 - 18), 0, 1) ** 0.9
Image.fromarray((t * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)).save(f'{OUT}/scroll-tile.png')

# ---- guilloché: white = engraved line (cut through the blue oxide to bright steel)
S = 4096
yy, xx = (np.mgrid[0:S, 0:S].astype(np.float32) + 0.5) / S * 2 - 1
r = np.hypot(xx, yy); th = np.arctan2(yy, xx)
px = 2.0 / S
def line(f, g, width_px):        # anti-aliased line wherever the phase f crosses an integer; g = |grad f| per pixel
    d = np.abs(f - np.round(f))
    return np.clip(width_px / 2 - d / (g + 1e-9) + 0.5, 0, 1)
m = np.zeros((S, S), np.float32)
R0, R1 = 0.50, 0.90
# 1) wavy sunburst (barleycorn on a rose engine): 240 lines whose angle swings with radius
ph = th / (2 * np.pi) * 240 + 0.9 * np.sin(r * 2 * np.pi * 4.5)
ring = (r > R0 + 0.02) & (r < R1 - 0.02)
gph = np.hypot(240 / (2 * np.pi * np.maximum(r, 1e-3)), 0.9 * 9 * np.pi * np.cos(r * 9 * np.pi)) * px   # analytic: no seam at +-pi
m = np.maximum(m, line(ph, gph, 2.2) * ring)
# 2) flinqué rings between zones, a bead row and the outer rings
for rr, wd in ((R0, 5), (R0 + 0.012, 2), (R1 - 0.012, 2), (R1, 5), (0.985, 3)):
    m = np.maximum(m, np.clip(wd / 2 - np.abs(r - rr) / px + 0.5, 0, 1))
bead_r = 0.945
k = np.round(th / (2 * np.pi) * 160) / 160 * 2 * np.pi
bd = np.hypot(xx - bead_r * np.cos(k), yy - bead_r * np.sin(k))
m = np.maximum(m, np.clip((0.011 - bd) / px + 0.5, 0, 1))
# 3) Grok's rosette (IMG_1017) inside R0; its circle spans ~0.84 of the image half-width
g = Image.open(f'{K1}/IMG_1017.jpg').convert('L')
gs = int(round(S * R0 / 0.86))
g = np.asarray(g.resize((gs, gs), Image.LANCZOS)).astype(np.float32) / 255
o = (S - gs) // 2
inner = np.zeros_like(m); inner[o:o + gs, o:o + gs] = np.clip((g - 0.12) / 0.6, 0, 1)
m = np.maximum(m, inner * (r < R0 - 0.004))
Image.fromarray((m * 255).astype(np.uint8)).save(f'{OUT}/guilloche.png', optimize=True)

for src, dst in ((f'{K1}/IMG_1008.jpg', 'blued-steel.jpg'), (f'{K1}/IMG_1010.jpg', 'brushed-nickel.jpg'),
                 (f'{K1}/IMG_1012.jpg', 'damascus.jpg'), (f'{K1}/IMG_1013.jpg', 'patina.jpg'),
                 (f'{K2}/IMG_1137-engraved-silver.jpg', 'engraved-silver.jpg'), (f'{K2}/IMG_1138-rose-gold.jpg', 'rose-gold.jpg')):
    if os.path.lexists(f'{OUT}/{dst}'):
        os.remove(f'{OUT}/{dst}')
    os.symlink(os.path.relpath(src, OUT), f'{OUT}/{dst}')   # link, don't duplicate the kit
print('ok')
