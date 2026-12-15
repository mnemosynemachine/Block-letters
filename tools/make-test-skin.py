"""Writes a synthetic drop-in skin in the Rendering Lab's format, for tests and for trying the drop-in path.

usage: python tools/make-test-skin.py <folder>

The images are flat colours with exact edges, at the size note's proportions: a 1500 px playing surface
(100 px per square), a frame 6% of the surface wide, a front edge below it, and a rack whose width is
1.08 times its row of seven tile faces. The board is a checkerboard, so a test can tell from pixels
alone whether every square landed where the game's square is. Also writes <folder>-perspective with a
registration whose playing surface is a trapezoid, which the game must refuse, and <folder>-frame in the
Lab's frame-export format (board_frame: the frame around the bare playing surface, still a checkerboard here,
and the rack as two layers, behind and in front of the tiles), over which the game draws its own squares and tiles.
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
P, M, FRONT = 100, 90, 60                     # square pitch, frame width, front edge (image px)
G = 15 * P
BW, BH = G + 2 * M, G + 2 * M + FRONT
DARK, LIGHT, FRAME, EDGE = (46, 120, 96), (176, 212, 196), (20, 60, 48), (12, 36, 30)
IVORY, SIDE, INK = (238, 232, 216), (176, 168, 150), (34, 40, 38)
VALUES = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [1,3,3,2,1,4,2,4,1,8,5,1,3,1,1,3,10,1,1,1,1,4,4,8,4,10]))

def font(size):
    try: return ImageFont.load_default(size=size)
    except TypeError: return ImageFont.load_default()

board = Image.new("RGBA", (BW, BH), FRAME + (255,))
d = ImageDraw.Draw(board)
d.rectangle([0, G + 2 * M, BW - 1, BH - 1], fill=EDGE + (255,))
for r in range(15):
    for c in range(15):
        x, y = M + c * P, M + r * P
        d.rectangle([x, y, x + P - 1, y + P - 1], fill=(DARK if (r + c) % 2 else LIGHT) + (255,))
board.save(out / "board.webp", lossless=True)

def tile(size, face, ch, path):
    """size: sprite (w, h); face: (x0, y0) of the 100 px face inside the sprite. A sidewall hangs below the face."""
    im = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, y0 = face
    d.rectangle([x0, y0 + P - 6, x0 + P - 1, min(size[1] - 1, y0 + P + 8)], fill=SIDE + (255,))
    d.rounded_rectangle([x0, y0, x0 + P - 1, y0 + P - 1], radius=8, fill=IVORY + (255,))
    if ch != "_":
        d.text((x0 + P / 2, y0 + P * .48), ch, font=font(58), fill=INK, anchor="mm")
        d.text((x0 + 10, y0 + P - 10), str(VALUES[ch]), font=font(20), fill=INK, anchor="ls")
    im.save(path, lossless=True)

for ch in list(VALUES) + ["_"]:
    tile((110, 118), (5, 6), ch, out / f"tile-{ch}.webp")          # board sprite: offset (-5, -6) from the square's corner
    tile((112, 118), (6, 4), ch, out / f"rack-tile-{ch}.webp")     # rack sprite: face 100 x 100

RP = 108                                       # rack slot pitch
RW, RH, BASE = round(7 * RP * 1.08), 200, 160  # rack image; tile bottoms stand at y = 160
x0 = (RW - 7 * RP) / 2 + RP / 2
slots = [[x0 + i * RP, BASE] for i in range(7)]
back = Image.new("RGBA", (RW, RH), (0, 0, 0, 0)); d = ImageDraw.Draw(back)
d.rectangle([0, 30, RW - 1, RH - 1], fill=FRAME + (255,)); d.rectangle([0, 30, RW - 1, 44], fill=EDGE + (255,))
back.save(out / "rack-back.webp", lossless=True)
front = Image.new("RGBA", (RW, RH), (0, 0, 0, 0)); d = ImageDraw.Draw(front)
d.rectangle([0, 150, RW - 1, RH - 1], fill=EDGE + (255,))
front.save(out / "rack-front.webp", lossless=True)

reg = {
    # No "theme": the skin dresses whichever board theme is chosen (a known theme name here would limit it to that one).
    "note": "Synthetic test skin from tools/make-test-skin.py; not art.",
    "board": {"size": [BW, BH], "grid": {"tl": [M, M], "tr": [M + G, M], "br": [M + G, M + G], "bl": [M, M + G]},
              "tile": {"size": [110, 118], "offset": [-5, -6]}},
    "rack": {"size": [RW, RH], "slots": slots, "ledge_top": 150,
             "tile": {"size": [112, 118], "offset": [-56, -114], "face": [[-50, -110], [50, -110], [50, -10], [-50, -10]]}},
}
(out / "registration.json").write_text(json.dumps(reg, indent=1))

bad = Path(str(out).rstrip("/") + "-perspective"); bad.mkdir(parents=True, exist_ok=True)
reg["board"]["grid"] = {"tl": [M + 140, M], "tr": [M + G - 140, M], "br": [M + G, M + G], "bl": [M, M + G]}
(bad / "registration.json").write_text(json.dumps(reg, indent=1))

# Frame export, as in the Lab's lab/jade-005/duet-export (camera straight down: no front edge).
fr = Path(str(out).rstrip("/") + "-frame"); fr.mkdir(parents=True, exist_ok=True)
board.crop((0, 0, BW, G + 2 * M)).save(fr / "board-frame.png")
END, REST, ROW_H, LEDGE = 60, 40, 150, 40
RWF, RHF = 7 * RP + 2 * END, REST + ROW_H + LEDGE
rb = Image.new("RGBA", (RWF, RHF), FRAME + (255,)); d = ImageDraw.Draw(rb)
d.rectangle([END, REST, RWF - END - 1, REST + ROW_H - 1], fill=EDGE + (255,))
rb.save(fr / "rack.png")
rl = Image.new("RGBA", (RWF, RHF), (0, 0, 0, 0)); d = ImageDraw.Draw(rl)
d.rectangle([0, REST + ROW_H, RWF - 1, RHF - 1], fill=FRAME + (255,))
rl.save(fr / "rack-ledge.png")
regf = {
    "note": "Synthetic test skin from tools/make-test-skin.py; not art.",
    "board_frame": {"file": "board-frame.png", "size": [BW, G + 2 * M],
                    "grid": {"tl": [M, M], "tr": [M + G, M], "br": [M + G, M + G], "bl": [M, M + G]}, "grid_intrusions": []},
    "rack": {"file": "rack.png", "ledge_file": "rack-ledge.png", "size": [RWF, RHF],
             "tile_row": [[END, REST], [RWF - END, REST + ROW_H]],
             "slots_xywh": [[END + i * RP, REST, RP, ROW_H] for i in range(7)], "ledge_top_y": REST + ROW_H},
}
(fr / "registration.json").write_text(json.dumps(regf, indent=1))
print("wrote", out, bad, "and", fr)
