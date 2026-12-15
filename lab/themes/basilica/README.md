# Basilica (Roman/Gothic) board — built 2026-12-15

Built on the approved Jade 005 pipeline (same 60° single camera for board and rack, 15×15 pocketed grid,
Cycles CPU offline renders + live DOM layers, registration.json). Grok kit: `grok-001` + `grok-002` redos.

## Look (artistic choices; Grok images were raw material, not a spec)
- **Field:** 225 individually set Carrara squares (IMG_0968) sunk 0.10 into pockets, divided by a **gilt-bronze lattice**,
  with a gilt fillet round the field.
- **Centre:** a Gothic **rose window** (IMG_0977) carved shallowly (0.03) across the centre, radius 5.6 squares; every opening is
  filled flush with deep ruby / sapphire / amber / green **stained glass** (dark on purpose so it reads as a window, never as a bonus).
- **Frame:** French-polished **walnut** (IMG_0969) carrying **gilt Gothic tracery** (IMG_0975, a seamless 1170 px window of the band
  repeated along each side; the same height map drives both the relief and where the gold goes). Gilt bead at the plinth.
- **Corners:** walnut blocks with a gilt bead and a **carved-marble gargoyle medallion** (IMG_1148 redo, luminance as height).
  Blocks are exactly the frame width, so they end at the lip (clearance check below).
- **Bonus squares** — each a full square of its own stone, with a flush gilt Gothic motif let in, **no text, no discs**:
  TW imperial **porphyry** + quatrefoil (IMG_1129) · DW **lapis** + cross botonny (IMG_0972) · TL **verde antico** + trefoil (IMG_0973) ·
  DL **gold-glass smalti** (procedural tesserae over IMG_0974) · start H8 **lapis + rosette** (double word).
- **Tiles:** warm vellum-ivory (IMG_0970), each letter and value **engraved individually** in 3D and filled with dark enamel
  (Cinzel Black, OFL, shared from `lab/jade-001/fonts`); value bottom-left.
- **Rack:** walnut trough on a gilt bead, marble Gothic arcade on the back wall (IMG_0978), gilt tracery along the ledge top and front,
  end pedestals topped by the same gargoyle medallion. Slots, 60° lean and ledge line are Jade 005's.
- Not used: IMG_0976 (old lit gargoyle, replaced by 1148), IMG_0979 spire (1:10 post; as rack posts it either read as a grey sliver
  or towered over the board's front edge), IMG_0980 mood board, IMG_0971 crimson (porphyry redo preferred).

## Files
- `blender/scene.py` — copy of `lab/jade-001/blender/scene.py` @ f34816c, re-themed (shared file untouched; only `s4_*` passes maintained).
- `tools/prep.py` — builds `textures/` from the Grok kit (crops, seamless window, height maps).
- `tools/render.sh` — all four passes + `lab/jade-001/tools/package4.py` → `web/assets/` (board, rack-back, rack-front, 27+27 tile sprites, registration.json).
- `tools/save_blend.py <pass> <out.blend> [flags]` — saves the built scene as a packed .blend (copies in project files: scenes/basilica/).
- `tools/preview.py <dir>` — local preview from the shared page without editing it; contains the `THEMES` entry + CSS the main lab
  thread pastes into `lab/jade-001/web` when integrating (`assets-basilica` = `web/assets`).
- `shots/` — Playwright screenshots + `results.json`; `shots/demo-render.jpg` is a straight Cycles render with tiles.

## Run
    python3 tools/prep.py
    sh tools/render.sh /tmp/basilica 1792 40
    python3 tools/preview.py /tmp/prev && (cd /tmp/prev && python3 -m http.server 8765) &
    node ../../jade-001/tools/shoot.cjs "http://localhost:8765/index.html#exp-basilica" /tmp/bshots

## Measured (2026-12-15, cloud container, 4 CPU cores, Blender 5.3 bpy wheel)
- Render: all four passes 7 min 38 s at 1792 px / 40 samples. **Grid intrusions: none** (`grid_clearance_report`).
- Package: board 1738×1232, rack 1738×321, 740 KB WebP 2x incl. all 27 letters (board + rack sprites); 628 KB transferred on iPad.
- shoot.cjs: no console errors at 4 viewports; **2,025 tap probes, 0 mismatches, 0 element mismatches**; drag Q → H9 placed;
  ready 96–150 ms.

## Limitations
- The Grok carvings are lit renders, so luminance is only an approximate height map (gargoyle and rose); fine at board scale,
  soft at close zoom.
- A faint 1 px light seam shows in the floor shadow where the board and rack layers meet (comes from the shared packager's
  shadow feathering; the boards themselves are seamless).
- The stained glass is shaded as polished dark glass on marble; there is no light transmission.
- Tilt effect untested on real hardware (same code path as Jade 005).
