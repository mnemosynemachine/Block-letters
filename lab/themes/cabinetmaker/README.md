# Cabinetmaker (wood marquetry) board — Rendering lab

Built on Jade 005's pipeline: same 60° single camera for board and rack, 15×15 grid of pockets, offline
Blender 5.3 Cycles CPU renders + live DOM gameplay, `registration.json`, clearance check and hit-test probes.

## What it is
- **Field:** 225 separate walnut veneer squares, grain turned 90° square to square (chequer parquetry), each with
  its own figure (Random Per Island). Every square is a pocket under a raised **holly stringing** lattice; boxwood tiles drop in.
- **Centre:** an original compass-rose marquetry (holly/ebony cardinal rays, satinwood/padauk star) inlaid across
  the clear cross of plain squares around H8, the start square. Bonus squares keep their own wood.
- **Bonus squares, each a full square of its own wood, no text, no discs:**
  TW quartered padauk sunburst + holly line · DW burl walnut + ebony/holly line · TL ebony + double holly line ·
  DL harewood (silver-grey sycamore). Legend + aria labels carry the meaning.
- **Frame:** mitred walnut rails (grain follows each rail) carved with Grok's acanthus frieze IMG_1002 (displaced
  geometry, made seamless: period 475 px measured by autocorrelation, two periods, 70 px cross-fade), holly cock beads,
  ebony/holly chequer banding round the field, ebonised plinth.
- **Corners:** walnut blocks with an ebony edge and a burl top inlaid with Grok's parquetry star IMG_1004, posterised into
  padauk/satinwood/holly veneers. They end at the frame's inner lip (clearance check: 0 intrusions).
- **Rack:** walnut, acanthus-carved backrest with walnut crest and holly bead, burl end panels, turned spindle posts
  lathe-revolved from Grok's spindle silhouette IMG_1006, chequer-banded ledge.
- **Tiles:** boxwood, letter and value (bottom-left) engraved into every tile and filled with ebony.

Grok assets used: 0994 (burl), 1002 (acanthus), 1004 (star), 1006 (spindle). Not used: 0995/0999 (procedural ebony
and walnut read better at this scale), 0996/0998/1001 (redo-pending olive ash/holly/boxwood; procedural instead),
0997 (padauk parquetry: replaced by a true quartered sunburst), 1003 (compass corner, redo pending), 1005 (rack gallery).

## Files
- `blender/engine.py` — copy of `lab/jade-001/blender/scene.py` @ ca01301 plus a `--theme` hook that exec's
  `lab/themes/<name>/blender/theme.py`. Kept separate so no shared file was edited.
- `blender/theme.py` — all Cabinetmaker materials and builders (overrides build_board, glyph_inlay, star_obj, build_rack, tile wood).
- `tools/prep_textures.py` — derives `textures/` from `grok-001/` (and draws the compass rose).
- `tools/render_all.sh` — the four passes + `lab/jade-001/tools/package4.py` into `web/assets`.
- `web/` — standalone preview page (copy of `lab/jade-001/web` @ 194d99f, theme `cabinetmaker`, assets in `web/assets`).
- `shots/` — screenshots and `results.json` from `lab/jade-001/tools/shoot.cjs`.

## Run
    cd lab/themes/cabinetmaker
    python3 tools/prep_textures.py
    sh tools/render_all.sh /tmp/cm-final        # 1792 px, 40 samples
    cd web && python3 -m http.server 8731       # then node ../../../jade-001/tools/shoot.cjs http://localhost:8731/ /tmp/shots

## Measured (2026-12-15, cloud container, 4 CPU cores)
- Render: s4_front 58 s, s4_tiles 45 s, s4_rtiles 75 s, s4_scene 189 s. Grid intrusions: none.
- Package: board 1738×1204, rack 1738×346, 528 KB WebP 2x with all 27 letters (436 KB transferred on first load).
- shoot.cjs: no errors at 4 viewports; 2,025 tap probes, 0 mismatches, 0 element mismatches; drag Q to H9 placed;
  ready 140–181 ms.

## Integrating into the shared preview (for the main lab thread)
Add `'cabinetmaker'` to `EXPS`, copy `web/assets` to `lab/jade-001/web/assets-cabinetmaker`, add the three
`html[data-exp="cabinetmaker"]` CSS selectors next to Murano's, and this `THEMES` entry (also in `web/app.js`):

    cabinetmaker: {title: 'Tile &amp; Error · Cabinetmaker', legend: [
      ['linear-gradient(45deg,#8a2a10 25%,#b4421b 25% 50%,#8a2a10 50% 75%,#b4421b 75%)', 'Quartered padauk square: triple word'],
      ['radial-gradient(circle at 30% 40%,#a0642c,#4a2a14 45%,#7a4a22 70%,#3a2010)', 'Burl walnut square: double word'],
      ['linear-gradient(#111,#111) padding-box,#d8cba8', 'Ebony square with holly lines: triple letter'],
      ['linear-gradient(90deg,#6d6a63,#8d8a82,#6d6a63)', 'Harewood (silver sycamore) square: double letter'],
      ['conic-gradient(#efe6cc 0 25%,#1c1612 0 50%,#efe6cc 0 75%,#1c1612 0)', 'Compass rose (H8): start, double word']]},

## Limitations
- Harewood (DL) is a cool grey; under the big lacquer reflection at top-left it can read close to pale. A warmer
  silver or a fiddleback figure from a proper Grok swatch would separate it more.
- The compass rose's long rays sit under any opening word, as the Jade sun stone did.
- The tilt glint is Jade's 2D overlay, not re-rendered lighting. Tilt untested on real hardware.
- Wood figure is procedural (noise + rings); only the burl is photographic (Grok 0994).
