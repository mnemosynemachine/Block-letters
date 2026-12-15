# Foundry (engraved metal) board, experiment 001

Built 2026-12-15 on the approved Jade 005 pipeline: the same 60° single camera for board and rack, 15×15 grid of
recessed pockets, offline Blender 5.3 Cycles renders plus live DOM gameplay (`registration.json`, exact hit-testing,
tilt effect on phones and tablets).

## Run
    cd lab/themes/foundry
    python3 tools/prep_textures.py               # scroll-tile.png + guilloche.png; links Grok swatches into textures/
    sh tools/render_all.sh /tmp/foundry 1792 40  # s4_front, s4_tiles, s4_rtiles, s4_scene, then package4.py -> web/assets-foundry
    (cd web && python3 -m http.server 8765)      # page: http://localhost:8765/  (copy of lab/jade-001/web at 194d99f)

`blender/run.py` executes the shared `lab/jade-001/blender/scene.py` **without editing it**: it reads the file, inserts six
small `if THEME == 'foundry':` hooks in memory (each anchored on one exact line, asserted to match once) and runs it
with `--theme foundry`. All Foundry materials and geometry are in `blender/foundry.py`. Nothing outside
`lab/themes/foundry/` was changed.

## Design
| Part | Metal | How |
|---|---|---|
| Squares (pockets) | Blued steel | Real thin-film interference (168 nm, IOR 2.4, picked from a measured 20–400 nm swatch strip), slight thickness variation from Grok IMG_1008 |
| Centre | Guilloché | `textures/guilloche.png`: Grok's rosette IMG_1017 inside an original engine-turned field (240-line wavy sunburst, flinqué rings, bead row) across 5.6 squares. Each cut removes the bluing and shows bright steel, as real engraving through blued steel does. H8 = start |
| Lattice, rivets | Polished sterling silver | |
| Frame, lip, corner panels | Engraved sterling silver | Grok IMG_1137 hand-engraving as bump + tarnish in the cuts |
| Frame border | Chased silver scroll | Grok IMG_1015, one seamless 448 px period, displaced geometry; recesses oxidised black from the same height map |
| Corners | Riveted plate + gear | Built in geometry after Grok IMG_1151: chamfered blued plate, silver panel, 20 rivets, 12-tooth rose-gold gear, slotted blued screw |
| Body | Blued skirt, rose-gold bead | |
| TW | Rose gold, engraved gear outline | Grok IMG_1138 for uneven warmth |
| DW | Damascus steel, engraved diamond | Grok IMG_1012: etched dark layers rougher than bright ones |
| TL | Heat-tinted titanium, three engraved nested squares | **Procedural** (Grok IMG_1139 was a non-seamless gradient): oxide film 105→190 nm swept diagonally with a ragged noise front, giving straw → bronze → purple → blue. No bullseye, so it never reads as a disc |
| DL | Verdigris copper, plain | Grok IMG_1013: orange islands are bare metallic copper, green crust is rough mineral |
| Tiles | Brushed nickel | Anisotropic, letters and values (bottom-left) cut into every tile and filled with black enamel |
| Rack | Blued trough, silver scroll backrest, rose-gold cap rail, vented silver ledge (after IMG_1018), knurled posts with fluted shafts, rose-gold domes and blued screws (after IMG_1160) | Same slot geometry as Jade 005 |

Lighting: the shared studio plus a graded north canopy and a warm side strip; world dimmed to 0.12 so the blued steel
reads deep navy instead of sky blue. No bonus square carries text: legend + aria labels (in `web/app.js` THEMES.foundry).

## Measured (2026-12-15, cloud container, 4 CPU cores, 1792 px, 40 samples)
- Render: s4_front 47 s, s4_tiles 66 s, s4_rtiles 80 s, s4_scene 148 s.
- **Grid intrusions: none** (`grid_clearance_report()`; corners end exactly at the lip).
- Package: board 1670×1212, rack 1670×318, 713 KB WebP 2x with all 27 letters; page transfers 604 KB.
- `tools/shoot.cjs`: no console errors at 4 viewports; ready 95–183 ms; 2,025 tap probes, 0 mismatches,
  0 element mismatches; drag Q to H9 places correctly. Screenshots in `shots/` (JPEG).

## Limitations / next
- Damascus pattern is subtle at board scale; it reads in close-ups only. Could raise its contrast.
- The demo words on the page (JADE, CARVE, QUETZAL) come from the shared page code.
- Not yet exported for Duet (`duet_board` / `duet_rack` passes exist in the shared pipeline; not run for Foundry).
- To integrate into the shared preview: copy `web/assets-foundry/` to `lab/jade-001/web/`, add `'foundry'` to `EXPS`,
  copy the `THEMES.foundry` entry from `web/app.js` and the three `data-exp="foundry"` CSS selectors from `web/index.html`.
