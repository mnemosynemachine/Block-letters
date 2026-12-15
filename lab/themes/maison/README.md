# Maison (marble) board: Experiment maison-001

Calacatta-gold marble playing field, Nero Marquina frame and rack, gilt-bronze (ormolu) mounts.
Built on the approved Jade 005 pipeline: same 60° single camera for board and rack, 15×15 pocketed
squares, offline Cycles renders + live DOM gameplay layers, registration.json, engraved tiles.

## Design
- **Field:** Calacatta gold (Grok IMG_1021) mapped once across the board, so the veins run through
  neighbouring squares like one slab cut into 225 stones. Every square is a pocket; the raised
  pocket walls are a **satin gilt lattice** (brass strips set in marble).
- **Centre:** Grok's laurel wreath + rosette (IMG_1152, corner pieces removed) cut *into* the marble
  as an intaglio, with the cut water-gilded: a gold laurel in the white field (`textures/laurel-intaglio.png`).
- **Bonus squares:** each a full square of its own stone, no discs and no text. Gilt strips set flush:
  word bonuses = nested squares, letter bonuses = nested lozenges, the ring count is the multiplier.
  TW rosso Levanto (IMG_1024, 3 squares), DW malachite toned down (IMG_1026, sat 0.62, 2 squares),
  TL sodalite (IMG_1140 redo at small scale, 3 lozenges), DL Nero Marquina (2 lozenges).
  Start H8: rhodochrosite (IMG_1027) with a gilt eight-point star.
- **Frame:** Nero Marquina (IMG_1022) with Grok's bead-and-reel moulding (IMG_1028, one seamless
  219 px period extracted and repeated) as a gilt height-map relief along every side, gilt fillets at
  the inner and outer edges, and a gilt rosette mount (IMG_1030) on each corner capstone.
- **Rack:** Jade 002 rack geometry, Nero body, Calacatta backrest, gilt bead moulding on backrest and
  ledge, gilt rail and rosette mounts on the end blocks.
- **Tiles:** white onyx (IMG_1023), every letter engraved in 3D and filled with black enamel, value
  bottom-left; each letter shows its own part of the onyx slab (per-object seed).

## Files
- `blender/scene.py`: copy of `lab/jade-001/blender/scene.py` @ 194d99f plus ONE self-contained
  `if THEME == 'maison':` block (search for "MAISON THEME"). The block finds its kit either next to this
  copy or at `lab/themes/maison` from `lab/jade-001/blender`, so it can be pasted into the shared file as is.
- `tools/prep_textures.py`: builds `textures/` (laurel, bead band, rosette height maps) from the Grok kit.
- `run.sh`: the four production passes + packaging. `tools/package4.py`, `tools/shoot.cjs`: unchanged copies.
- `web/`: copy of the lab page that loads `web/assets-maison` (theme entry `maison` with title and legend).
- `shots/`: screenshots and `results.json`.

## Run (from lab/themes/maison)
    python3 tools/prep_textures.py      # once
    ./run.sh /tmp/maison                # renders + packages into web/assets-maison
Flags: `--exp5 --elev 60 --pockets --frame 1.5 --theme maison --sun textures/laurel-intaglio.png --sun-r 3.6 --sun-depth 0.05 --exposure -0.15`, 1792 px, 40 samples.

## Measured (2026-12-15, cloud container, 4 CPU cores)
- Render: s4_front 26 s, s4_tiles 33 s, s4_rtiles 60 s, s4_scene 159 s.
- `grid_clearance_report()`: **no intrusions** (corners and frame clear of all 225 squares).
- Package: board 1738×1214, rack 1738×340, 671 KB WebP 2x including all 27 letters; 549 KB transferred on iPad.
- shoot.cjs: no console errors at 4 viewports; 2,025 tap probes, 0 mismatches, 0 element mismatches;
  drag Q → H9 placed; ready 90–159 ms.

## Limitations
- The black rack trough reads as a dark void when the rack is empty.
- Grok's sodalite redo still has faint diagonal lines; at bonus-square scale they read as veins.
- Glint/tilt is the shared 2D effect; not tested on real hardware.
- The demo words on the page are still Jade's (JADE / CARVE / QUETZA).
