"""Original 8-fold strapwork (khatam / star-and-cross) height maps for the Alhambra board.

    python girih.py <out_dir>

band.png   one horizontal period (square): interlaced 8-point stars, tips touching, crosses between,
           a fillet along each edge. Repeats seamlessly left-right.
Heights: 1 = strap top, 0 = ground (the cobalt glaze shows there). Rounded strap profile.
"""
import sys, os, numpy as np
from PIL import Image

def sd_box(x, y, s):
    qx, qy = np.abs(x) - s, np.abs(y) - s
    out = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
    return out + np.minimum(np.maximum(qx, qy), 0)

def star_straps(x, y, s, w):
    """Two interlaced squares (one turned 45 deg): strap height in [0,1]."""
    r = np.sqrt(0.5)
    a = sd_box(x, y, s)
    b = sd_box((x + y) * r, (y - x) * r, s)
    prof = lambda d: np.clip(1 - (np.abs(d) / w) ** 2, 0, 1) ** 0.5
    u = np.minimum(a, b)                       # union: the 8-point star outline (star-and-cross lattice)
    inner = np.clip(1 - (np.abs(u + 2.6 * w) / (0.45 * w)) ** 2, 0, 1) ** 0.5 * 0.55   # fine second line inside
    return np.maximum(prof(u), inner)

def band(n=768, w_frac=0.035):
    P = 1.0
    t = (np.arange(n) + 0.5) / n
    X, Y = np.meshgrid(t, t)
    s = 0.25 * P                     # centred lattice: diagonal star tips touch, crosses form between
    w = w_frac
    h = np.zeros_like(X)
    for cx, cy, k in ((0.5, 0.5, 1.0), (0.0, 0.0, 1.0), (1.0, 0.0, 1.0), (0.0, 1.0, 1.0), (1.0, 1.0, 1.0)):
        h = np.maximum(h, star_straps(X - cx, Y - cy, s * k, w))
    # inner rosette: a small solid 8-point star with a domed boss, slightly lower than the straps
    x, y = X - 0.5, Y - 0.5
    r = np.sqrt(0.5)
    ins = np.minimum(sd_box(x, y, s * 0.34), sd_box((x + y) * r, (y - x) * r, s * 0.34))
    h = np.maximum(h, 0.78 * np.clip(-ins / 0.02, 0, 1))
    boss = np.clip(1 - np.hypot(x, y) / (s * 0.16), 0, 1) ** 0.5
    h = np.maximum(h, boss)
    # edge fillets
    e = np.minimum(Y, 1 - Y)
    h = np.maximum(h, np.clip(1 - (np.maximum(e - 0.0, 0) / (w * 1.3)) ** 2, 0, 1) ** 0.5 * (e < w * 1.3))
    return h

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    h = band()
    Image.fromarray((h * 255).astype('uint8')).save(os.path.join(out, 'girih-band.png'))
    print('girih-band.png', h.shape)
