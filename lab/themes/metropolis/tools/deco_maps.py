"""Original procedural Art Deco height maps and masks for the Metropolis board (no third-party imagery).

    python deco_maps.py <out_dir>

White = raised polished brass, black = black lacquer floor. Everything is drawn with vector
geometry at 4x and box-downsampled, so edges are clean at any render size (Grok's chevron
border IMG_1157 was pixelated; this replaces it).

  chevron-band.png  one seamless period (square) of the frame band: double stepped chevron
                    between twin rails, with stepped ziggurat studs in the valleys
  fan-corner.png    corner block: quarter sunrise fan from the inner corner, stepped arcs and
                    a stepped square border
  sunburst.png      flush brass marquetry under the centre of the grid (radius 5.6 squares)
  star.png          eight-point Deco star for the start square
  motif-*.png       the carved/inlaid motif of each bonus square
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else 'textures'
os.makedirs(OUT, exist_ok=True)
SS = 4


def canvas(w, h):
    im = Image.new('L', (w * SS, h * SS), 0)
    return im, ImageDraw.Draw(im)


def finish(im, name, blur=0.0):
    w, h = im.width // SS, im.height // SS
    im = im.resize((w, h), Image.BOX)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    im.save(os.path.join(OUT, name))
    return im


def stepped_wave(x, period, amp, steps):
    """Triangle wave quantised into equal stair steps (the Deco 'stepped chevron')."""
    t = (x % period) / period
    tri = 1 - abs(2 * t - 1)                 # 0 at the ends, 1 in the middle
    return math.floor(tri * steps + 1e-9) / steps * amp


# ------------------------------------------------------------------ chevron band
def chevron_band(P=400, WP=800, steps=7):
    """One seamless period, WP wide and P tall (the band height)."""
    im, d = canvas(WP, P)
    S = SS
    rail = 0.05 * P
    for y0 in (0.035 * P, P - 0.035 * P - rail):       # twin rails top and bottom
        d.rectangle([0, y0 * S, WP * S, (y0 + rail) * S], fill=255)
    inner0, inner1 = 0.035 * P + rail + 0.07 * P, P - 0.035 * P - rail - 0.07 * P
    amp = (inner1 - inner0) * 0.42
    seg = WP / (2 * steps + 1)
    th = 0.085 * P                                       # vertical stroke thickness; the pen is one tread wide, so risers are solid
    W = WP * S; xs = (np.arange(W) + 0.5) / S
    yy = (np.arange(P * S)[:, None] + 0.5) / S
    acc = np.zeros((P * S, W), bool)
    def yc(x, base):
        i = np.floor((x % WP) / seg).astype(int)
        lvl = np.where(i <= steps, i, 2 * steps - i)
        return base - lvl * amp / steps
    for k, gap in ((0, 0.0), (1, 0.24)):                 # two parallel stepped chevrons, one peak per period
        base = inner1 - th / 2 - gap * P
        lo = np.full(W, 1e9); hi = np.full(W, -1e9)
        for dx in np.linspace(-seg / 2, seg / 2, 41):    # dilate the staircase centreline by a tread-wide pen
            v = yc(xs + dx, base); lo = np.minimum(lo, v); hi = np.maximum(hi, v)
        acc |= (yy >= lo - th / 2) & (yy <= hi + th / 2)
    im = Image.fromarray(np.maximum(np.asarray(im), acc.astype(np.uint8) * 255))
    d = ImageDraw.Draw(im)
    for cx, cy, r in ((WP / 2, 0.15 * P, 0.045 * P), (0, 0.29 * P, 0.10 * P), (WP, 0.29 * P, 0.10 * P)):   # lozenges at peak and valleys
        for rr, f in ((r, 255), (r * 0.55, 0), (r * 0.25, 255)):
            d.polygon([(cx * S, (cy - rr) * S), ((cx + rr) * S, cy * S), (cx * S, (cy + rr) * S), ((cx - rr) * S, cy * S)], fill=f)
    im = im.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))   # close hairline seams between strokes
    return finish(im, 'chevron-band.png', 0.8)


# ------------------------------------------------------------------ fan corner
def fan_corner(P=600):
    """Pivot at bottom-left (the corner nearest the grid; the scene rotates it per corner)."""
    im, d = canvas(P, P)
    S = SS
    b = 0.05 * P
    # stepped square border (two rails with notched steps at the outer corner)
    for w in (0.0, 0.065 * P):
        d.rectangle([(w) * S, (w) * S, (P - w) * S, (P - w) * S], outline=255, width=int(0.028 * P * S))
    px, py = 0.12 * P, P - 0.12 * P                     # fan pivot
    R = 0.60 * P
    # rays: 9 wedges between 0 and 90 degrees
    n = 9
    for k in range(n):
        a0 = math.radians(90 * (k + 0.18) / n); a1 = math.radians(90 * (k + 0.82) / n)
        pts = [(px * S, py * S)]
        for a in np.linspace(a0, a1, 12):
            pts.append(((px + R * math.cos(a)) * S, (py - R * math.sin(a)) * S))
        d.polygon(pts, fill=255)
    # lacquer hub cut back, then a brass hub
    for r, f in ((0.24 * P, 0), (0.17 * P, 255), (0.11 * P, 0), (0.07 * P, 255)):
        d.pieslice([(px - r) * S, (py - r) * S, (px + r) * S, (py + r) * S], 270, 360, fill=f)
    # stepped concentric arcs beyond the rays
    for r in (0.66 * P, 0.72 * P):
        d.arc([(px - r) * S, (py - r) * S, (px + r) * S, (py + r) * S], 270, 360, fill=255, width=int(0.026 * P * S))
    # stepped ziggurat at the outer corner (top-right)
    for k in range(3):
        s = (0.20 - k * 0.055) * P
        d.rectangle([(P - 0.11 * P - s) * S, (0.11 * P) * S, (P - 0.11 * P) * S, (0.11 * P + s) * S], fill=255 if k % 2 == 0 else 0)
    return finish(im, 'fan-corner.png', 0.8)


# ------------------------------------------------------------------ sunburst marquetry
def sunburst(R=5.6, ppc=120):
    n = int(2 * R * ppc)
    im, d = canvas(n, n)
    S = SS; c = n / 2
    u = lambda r: r * ppc                                # cells -> px
    rays = 32
    for k in range(rays):
        a = 2 * math.pi * k / rays + math.pi / rays     # no ray straight down a grid line
        long_ = k % 2 == 0
        r0, r1 = 1.05, (5.25 if long_ else 3.9)
        half = math.radians(3.0 if long_ else 2.2)
        pts = [((c + u(r0) * math.cos(a - half * 1.6)) * S, (c - u(r0) * math.sin(a - half * 1.6)) * S),
               ((c + u(r1) * math.cos(a)) * S, (c - u(r1) * math.sin(a)) * S),
               ((c + u(r0) * math.cos(a + half * 1.6)) * S, (c - u(r0) * math.sin(a + half * 1.6)) * S)]
        d.polygon(pts, fill=255)
    for r, w in ((0.92, 0.05), (5.45, 0.06)):
        d.ellipse([(c - u(r)) * S, (c - u(r)) * S, (c + u(r)) * S, (c + u(r)) * S], outline=255, width=int(u(w) * S))
    # stepped octagram of dots on the outer ring
    for k in range(16):
        a = 2 * math.pi * k / 16
        x, y = c + u(5.45) * math.cos(a), c - u(5.45) * math.sin(a)
        r = u(0.10)
        d.polygon([(x * S, (y - r) * S), ((x + r) * S, y * S), (x * S, (y + r) * S), ((x - r) * S, y * S)], fill=255)
    return finish(im, 'sunburst.png', 0.6)


# ------------------------------------------------------------------ motifs (square masks, 96 px = 0.68 cell)
def motif(name, draw, P=96):
    im, d = canvas(P, P)
    draw(d, P * SS)
    im = im.resize((P, P), Image.BOX)
    im.save(os.path.join(OUT, f'motif-{name}.png'))


def m_ziggurat(d, P):   # TW: stepped tower outline with a central spire
    w = 0.075 * P
    steps = [(0.08, 0.92, 0.70, 0.92), (0.22, 0.78, 0.48, 0.70), (0.34, 0.66, 0.26, 0.48)]
    for x0, x1, y0, y1 in steps:
        d.rectangle([x0 * P, y0 * P, x1 * P, y1 * P], outline=255, width=int(w))
    d.rectangle([0.46 * P, 0.06 * P, 0.54 * P, 0.30 * P], fill=255)
    d.rectangle([0.08 * P, 0.88 * P, 0.92 * P, 0.94 * P], fill=255)


def m_fan(d, P):        # DW: sunrise fan
    px, py, R = 0.5 * P, 0.86 * P, 0.70 * P
    for k in range(7):
        a0 = math.radians(180 * (k + 0.22) / 7); a1 = math.radians(180 * (k + 0.78) / 7)
        pts = [(px, py)] + [(px + R * math.cos(a), py - R * math.sin(a)) for a in np.linspace(a0, a1, 10)]
        d.polygon(pts, fill=255)
    r = 0.20 * P; d.pieslice([px - r, py - r, px + r, py + r], 180, 360, fill=0)
    r = 0.13 * P; d.pieslice([px - r, py - r, px + r, py + r], 180, 360, fill=255)
    d.rectangle([0.08 * P, 0.88 * P, 0.92 * P, 0.94 * P], fill=255)


def m_chevrons(d, P):   # TL: three nested chevrons
    w = 0.10 * P
    for k in range(3):
        y = (0.26 + k * 0.22) * P
        pts = [(0.10 * P, y + 0.26 * P), (0.5 * P, y - 0.12 * P), (0.90 * P, y + 0.26 * P)]
        d.line(pts, fill=255, width=int(w), joint='curve')


def m_diamond(d, P):    # DL: nested lozenge
    for r, f in ((0.46, 255), (0.36, 0), (0.22, 255), (0.12, 0)):
        c = 0.5 * P; q = r * P
        d.polygon([(c, c - q), (c + q, c), (c, c + q), (c - q, c)], fill=f)


def m_star(d, P):       # start square: eight-point star with a stepped hub
    c = P / 2
    pts = []
    for k in range(16):
        r = (0.47 if k % 4 == 0 else (0.32 if k % 2 == 0 else 0.17)) * P
        a = math.pi / 2 + k * math.pi / 8
        pts.append((c + r * math.cos(a), c - r * math.sin(a)))
    d.polygon(pts, fill=255)
    r = 0.11 * P; d.ellipse([c - r, c - r, c + r, c + r], fill=0)
    r = 0.06 * P; d.ellipse([c - r, c - r, c + r, c + r], fill=255)


if __name__ == '__main__':
    chevron_band(); fan_corner(); sunburst()
    for n, f in (('TW', m_ziggurat), ('DW', m_fan), ('TL', m_chevrons), ('DL', m_diamond), ('STAR', m_star)):
        motif(n, f)
    print('maps written to', OUT)
