# Game export: nine boards, two views, one toggle

Each board theme ships in two camera views so the game can offer a view toggle. The boards' materials and designs
are identical in both. Only the camera changes.

| View | Folder | Camera | Board and rack |
|---|---|---|---|
| **Overhead** (default) | `<theme>/overhead/` | Board orthographic, 20° from straight down. Rack on its own camera, 40° above the table | Two separate pieces |
| **Seated** | `<theme>/seated/` | One perspective camera, 60° above the table (a seated player) | One picture cut in two, stacked edge to edge |

Themes: `jade`, `murano`, `maison`, `foundry`, `basilica`, `metropolis`, `cabinetmaker`, `circuit`, `alhambra`.

## Files in each view folder

All RGBA PNG with real transparency (soft floor shadow included, faded out before the edges).

- `board.png`: the board with every bonus square built in (no text labels; bonuses are told apart by material and shape).
- `rack.png`: the rack, empty. `rack-front.png`: the front ledge only, same size and position as `rack.png`. Draw rack tiles between the two so the ledge hides their feet.
- `tiles/A.png` … `tiles/Z.png`, `tiles/blank.png`: a board tile per letter, letter and value engraved in 3D.
- `rack-tiles/A.png` … `rack-tiles/blank.png`: a standing rack tile per letter, rendered in the middle slot.
- `registration.json`: every coordinate below, in pixels of these PNGs.

**Scale:** one board square is 128 px wide. Overhead: every square (128 × ~120 px, the tilt shortens the depth).
Seated: the centre square H8; squares nearer the player are larger, farther ones smaller.

## registration.json

```
board.grid        {tl, tr, br, bl}  corners of the 15×15 playing area in board.png
board.tile        size, offset_from_cell_tl, face (quad of the tile's top face), ref_cell (square size the sprite was made on)
board.tile_scaling  how to size the sprite per square (overhead: none; seated: see below)
rack.slots[0..6]  origin of each of the 7 slots in rack.png
rack.tile         size, offset_from_slot, face
rack.ledge_top    y of the ledge's front edge (its top face, in rack-front.png, starts a little higher)
rack.values_lift_px  how far the slots were raised so every value clears the ledge (informational)
layout            attached (false = overhead, true = seated), plus overlap / board_layout_height for seated
```

## Wiring the toggle

1. **Keep game state view-free.** The board is 225 cells (index = row × 15 + column, A1 = 0) and a rack of 7 slots. Nothing in the
   state should hold pixel positions. A toggle then only swaps assets and re-draws.
2. **Load a view:** fetch `registration.json`, the three big PNGs and the two tile sets. Preload the other view in the background so the
   toggle is instant. Remember the player's choice (local storage).
3. **Map cells to pixels with a homography** from `board.grid`: map the unit square (0,0), (1,0), (1,1), (0,1) to tl, tr, br, bl.
   Cell (c, r) has its top-left corner at H(c/15, r/15). In the overhead view H is a plain scale-and-offset (affine), in the seated
   view it is a true perspective map. The same code handles both (the lab's `lab/jade-001/web/app.js`, `homography()`, is a
   20-line reference implementation with its inverse).
4. **Draw a board tile** at cell i: position = H(cell top-left) + `board.tile.offset_from_cell_tl`, size `board.tile.size`.
   Seated only: scale the sprite by (projected cell width / ref_cell[0], projected cell height / ref_cell[1]), origin at its
   top-left. Draw back rows first so nearer tiles overlap farther ones.
5. **Hit-testing (taps and drops):** convert the pointer to board.png pixels (undo your display scale and offset), apply the inverse
   homography to get (u, v), and take cell = floor(15·u), floor(15·v); outside 0..14 means off the board. This is exact in both views.
   In the seated view clip each square's tap target to its trapezoid so a tap never reaches a neighbour.
6. **Rack:** rack tile at slot s = `rack.slots[s]` + `rack.tile.offset_from_slot`. Draw order: `rack.png`, tiles, `rack-front.png`.
   Since 2026-12-15 the slots are raised (`rack.values_lift_px`, 11-37 px) so the ledge hides only the tile's feet, never
   its bottom-left value; checked by `tools/rack_value_clear.py lab/game-export --check`. Use the slots as given.
7. **Layout:**
   - Overhead (`attached: false`): board, then the rack centred below it with a small gap. The rack may be scaled independently
     (the lab uses rack width = 0.9 × board width on tablets, 0.96 on phones).
   - Seated (`attached: true`): one picture. Draw `rack.png` at y = `layout.board_layout_height` directly under the board, at the
     board's scale. `board.png` is `layout.overlap` px taller than that height: let it run under the rack (feathered seam, no hairline).
8. **Dragging between rack and board:** the dragged tile uses the board sprite of the current view, scaled between rack size and
   board size as it moves. Recompute the hover cell with step 5 on every move.

## Accessibility

Bonus squares have no text on them. Keep a legend and give every cell an accessible label (for example "H8, double word, empty").
Toggling the view must not change focus order or labels.

## Reproduce

From the repo root on `claude/rendering-lab`, with Python 3.13 and `pip install bpy scipy`:

    bash lab/jade-001/tools/game_export.sh <theme> lab/game-export/<theme>

It renders natively at the export scale (overhead 2520 px wide, seated 3027 px wide, 40 Cycles samples) using each theme's own
unchanged scene code. The camera change is made by `lab/jade-001/tools/viewhook/` (see its docstring), then
`lab/jade-001/tools/export_game.py` crops, cleans the seams and writes the files above.
