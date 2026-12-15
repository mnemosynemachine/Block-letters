"""Copies the Rendering Lab's game export into docs/boards/, ready for the browser.

usage: python tools/import-lab-boards.py <folder holding the Lab's lab/game-export> <lab commit>
       (make the folder with: git archive <commit> lab/game-export | tar -x -C <folder>)

The Lab's branch is only read. For every board and view (overhead, seated) it writes docs/boards/<board>/<view>/:
  board.webp, board-half.webp    the board at full and half resolution (phones load the half one)
  rack.webp, rack-front.webp     the rack and its front ledge (draw the rack tiles between them), and -half versions
  tiles.webp, rack-tiles.webp    every board tile and every rack tile in one picture each: a 9 x 6 grid in the game's
                                 tile order (A-Z, then 26 assigned blanks, then the unassigned blank; blanks share the
                                 Lab's blank sprite), so one request loads a whole set
  registration.json              the Lab's file, unchanged in its numbers, with the names of these files added
and docs/boards/<board>/legend.webp: the four bonus squares, cut from the overhead board, for the in-game legend.
Pictures are WebP (quality 86, alpha kept). The renders themselves are not changed.
"""
import json, sys
from pathlib import Path
from PIL import Image

src = Path(sys.argv[1]) / "lab/game-export"; commit = sys.argv[2]
out = Path(__file__).resolve().parent.parent / "docs/boards"
BOARDS = ["alhambra", "jade", "murano", "maison", "foundry", "basilica", "metropolis", "cabinetmaker", "circuit"]
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
Q = dict(quality=86, method=6)
# One square of each bonus, as the game lays them out: TW A1, DW B2, TL F2, DL D1 (column, row from 0).
LEGEND = [("TW", 0, 0), ("DW", 1, 1), ("TL", 5, 1), ("DL", 3, 0)]

def save(im, path, half=False):
    im.save(path, **Q)
    if half:
        im.resize((round(im.width / 2), round(im.height / 2)), Image.LANCZOS).save(path.with_name(path.stem + "-half.webp"), **Q)

def atlas(folder, size):
    w, h = round(size[0]), round(size[1])
    sheet = Image.new("RGBA", (9 * w, 6 * h), (0, 0, 0, 0))
    blank = Image.open(folder / "blank.png").convert("RGBA").resize((w, h), Image.LANCZOS)
    for i in range(53):
        im = Image.open(folder / f"{LETTERS[i]}.png").convert("RGBA").resize((w, h), Image.LANCZOS) if i < 26 else blank
        sheet.paste(im, ((i % 9) * w, (i // 9) * h))
    return sheet

total = 0
for board in BOARDS:
    for view in ("overhead", "seated"):
        s, d = src / board / view, out / board / view
        d.mkdir(parents=True, exist_ok=True)
        reg = json.loads((s / "registration.json").read_text())
        save(Image.open(s / "board.png"), d / "board.webp", half=True)
        save(Image.open(s / "rack.png"), d / "rack.webp", half=True)
        save(Image.open(s / "rack-front.png"), d / "rack-front.webp", half=True)
        atlas(s / "tiles", reg["board"]["tile"]["size"]).save(d / "tiles.webp", **Q)
        atlas(s / "rack-tiles", reg["rack"]["tile"]["size"]).save(d / "rack-tiles.webp", **Q)
        reg.pop("files", None)
        reg["source"] = {"branch": "claude/rendering-lab", "commit": commit, "folder": f"lab/game-export/{board}/{view}"}
        reg["web"] = {"board": "board.webp", "board_half": "board-half.webp", "rack": "rack.webp", "rack_half": "rack-half.webp",
                      "rack_front": "rack-front.webp", "rack_front_half": "rack-front-half.webp",
                      "tiles": "tiles.webp", "rack_tiles": "rack-tiles.webp", "atlas": [9, 6],
                      "note": "atlas order: A-Z, 26 assigned blanks, unassigned blank; every cell is the Lab's sprite size"}
        (d / "registration.json").write_text(json.dumps(reg, indent=1))
        if view == "overhead":
            g = reg["board"]["grid"]; x0, y0 = g["tl"]; cw = (g["tr"][0] - x0) / 15; ch = (g["bl"][1] - y0) / 15
            im = Image.open(s / "board.png").convert("RGBA"); k = 96
            strip = Image.new("RGBA", (4 * k, k))
            for n, (_, c, r) in enumerate(LEGEND):
                box = (round(x0 + c * cw + 4), round(y0 + r * ch + 4), round(x0 + (c + 1) * cw - 4), round(y0 + (r + 1) * ch - 4))
                strip.paste(im.crop(box).resize((k, k), Image.LANCZOS), (n * k, 0))
            strip.save(out / board / "legend.webp", **Q)
            thumb = im.copy(); thumb.thumbnail((144, 144), Image.LANCZOS)
            thumb.save(out / board / "thumb.webp", quality=82, method=6)
        size = sum(f.stat().st_size for f in d.iterdir())
        total += size
        print(f"{board:13} {view:8} {size/1e6:5.2f} MB")
(out / "SOURCE.txt").write_text(f"""Board art from the Rendering Lab (branch claude/rendering-lab, commit {commit}, folder lab/game-export),
copied with tools/import-lab-boards.py: PNG re-encoded as WebP (quality 86, alpha kept), half-size copies added, tile sprites
packed into one picture per set, and the four bonus squares of each board cut out for the legend, plus a small picture of each board for the picker. Nothing else is changed.
Made by the Lab's Blender pipeline from materials supplied by David (Grok-generated textures); see lab/game-export/README.md
and each theme's README on that branch for how they were made and the licensing of the materials.
""")
print(f"total {total/1e6:.1f} MB")
