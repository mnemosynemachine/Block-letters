"""Remove the dark specks the renders show where lattice bars cross (a shading fault where two
beveled bars intersect). For each of the 16x16 grid crossings, pixels within a few px that are
much darker than the surrounding bar are replaced by the median of the bar around them."""
import numpy as np
from PIL import Image

def homography(src, dst):
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    h = np.linalg.svd(np.array(A, float))[2][-1]
    return (h / h[-1]).reshape(3, 3)

def fix_crossings(im, grid, n=15, r=None):
    H = homography([(0, 0), (1, 0), (1, 1), (0, 1)], [grid['tl'], grid['tr'], grid['br'], grid['bl']])
    a = np.asarray(im.convert('RGBA')).astype(np.float32).copy()
    cell = (grid['tr'][0] - grid['tl'][0]) / n
    r = r or max(2, int(round(cell * 0.03)))
    lum = a[..., :3] @ np.array([.299, .587, .114], np.float32)
    fixed = 0
    for i in range(n + 1):
        for j in range(n + 1):
            p = H @ np.array([i / n, j / n, 1.0]); x, y = p[0] / p[2], p[1] / p[2]
            xi, yi = int(round(x)), int(round(y))
            y0, y1, x0, x1 = max(0, yi - 2 * r), min(a.shape[0], yi + 2 * r + 1), max(0, xi - 2 * r), min(a.shape[1], xi + 2 * r + 1)
            win = lum[y0:y1, x0:x1]
            yy, xx = np.mgrid[y0:y1, x0:x1]
            d = np.hypot(xx - x, yy - y)
            ring = win[(d > r) & (d <= 2 * r)]
            if ring.size == 0: continue
            # the bar's own brightness: the brighter half of the ring (the rest is the darker cell)
            bar = np.percentile(ring, 75)
            bad = (d <= r + 0.8) & (win < 0.85 * bar)
            if not bad.any(): continue
            src = (d > r) & (d <= 2 * r) & (win >= np.percentile(ring, 50))
            a[y0:y1, x0:x1][bad, :3] = np.median(a[y0:y1, x0:x1][src, :3], 0)
            fixed += int(bad.sum())
    return Image.fromarray(np.clip(a + .5, 0, 255).astype('uint8'), 'RGBA'), fixed
