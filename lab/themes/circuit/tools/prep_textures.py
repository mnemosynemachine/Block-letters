"""Derive the Circuit textures from Grok kit 001/002 (raw material) plus our own motif masks.

    python tools/prep_textures.py      (run from lab/themes/circuit)

Grok's relief images are lit renders, not true height maps: we use their luminance, contrast-stretched
and lightly blurred, as height. Flat colour swatches (red, violet, cyan) are reduced to one colour each.
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
G1, G2, T = 'grok-001', 'grok-002', 'textures'
os.makedirs(T, exist_ok=True)
L = lambda f: Image.open(f).convert('L')

def stretch(im, lo=2, hi=98, blur=1.2):
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(blur))).astype(np.float32)
    p0, p1 = np.percentile(a, lo), np.percentile(a, hi)
    return Image.fromarray((np.clip((a - p0) / (p1 - p0), 0, 1) * 255).astype('uint8'))

# seamless swatches, used as they are
for src, dst in (('IMG_1034.jpg', 'anodised.jpg'), ('IMG_1035.jpg', 'carbon.jpg'), ('IMG_1036.jpg', 'acrylic.jpg'), ('IMG_1040.jpg', 'pcb.jpg')):
    Image.open(os.path.join(G1, src)).convert('RGB').save(os.path.join(T, dst), quality=92)
# PCB copper mask (gold traces vs green solder mask) for metallic/roughness/bump
a = np.asarray(Image.open(os.path.join(G1, 'IMG_1040.jpg')).convert('RGB')).astype(np.float32)
gold = np.clip((a[..., 0] - 0.55 * a[..., 1]) / 60.0, 0, 1)
Image.fromarray((gold * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(T, 'pcb-copper.png'))
# flat swatches -> one emissive colour each (linear-ish sRGB triples, 0..1)
cols = {}
for k, f in (('TW', 'IMG_1037.jpg'), ('DW', 'IMG_1038.jpg'), ('TL', 'IMG_1039.jpg')):
    c = np.asarray(Image.open(os.path.join(G1, f)).convert('RGB')).reshape(-1, 3).astype(np.float32)
    cols[k] = [round(float(v) / 255, 3) for v in np.median(c, axis=0)]
json.dump(cols, open(os.path.join(T, 'glow-colours.json'), 'w'), indent=1)
# trace border: exactly one horizontal period (453 px, autocorrelation 0.99) of the IMG_1041 band
band = L(os.path.join(G1, 'IMG_1041.jpg')).crop((400, 352, 400 + 453, 650))
stretch(band, 1, 99.5, 0.8).save(os.path.join(T, 'trace-band-height.png'))
# heat-sink corner (IMG_1153) and chip-die centre (IMG_1159), cropped to the part
stretch(L(os.path.join(G2, 'IMG_1153-heatsink-corner.jpg')).crop((124, 116, 1286, 1276)).resize((768, 768), Image.LANCZOS)).save(os.path.join(T, 'heatsink-height.png'))
stretch(L(os.path.join(G2, 'IMG_1159-chip-centre.jpg')).crop((82, 79, 1328, 1325)).resize((512, 512), Image.LANCZOS), blur=0.8).save(os.path.join(T, 'chip-height.png'))
# rack front: one period (184 px) of the milled slot band IMG_1044
stretch(L(os.path.join(G1, 'IMG_1044.jpg')).crop((300, 357, 300 + 184, 637)), blur=0.8).save(os.path.join(T, 'rack-slots-height.png'))

# Our own engraving masks for the edge-lit bonus squares. Count = multiplier; bars = word, square pads = letter.
def motif(kind, n=512):
    im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im)
    m = int(n * 0.085); d.rounded_rectangle((m, m, n - m, n - m), radius=int(n * 0.06), outline=255, width=max(3, n // 110))
    if kind in ('TW', 'DW'):
        k = 3 if kind == 'TW' else 2
        bh, gap = int(n * 0.085), int(n * 0.075)
        tot = k * bh + (k - 1) * gap; y = (n - tot) // 2
        for i in range(k):
            d.rounded_rectangle((int(n * 0.25), y, int(n * 0.75), y + bh), radius=bh // 2, fill=255); y += bh + gap
    elif kind == 'TL':
        s, gap = int(n * 0.15), int(n * 0.07)
        tot = 3 * s + 2 * gap; x = (n - tot) // 2
        for i in range(3):
            d.rounded_rectangle((x, (n - s) // 2, x + s, (n + s) // 2), radius=s // 6, fill=255); x += s + gap
    return im.filter(ImageFilter.GaussianBlur(n / 300))
for k in ('TW', 'DW', 'TL'):
    motif(k).save(os.path.join(T, f'motif-{k}.png'))
print('ok', cols)
