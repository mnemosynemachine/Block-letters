# Rendering lab · Experiment 001 · Mesoamerican Jade

Can a fixed-view word game look like luxury product photography and still be a
light, responsive browser game? This experiment says **yes, with one change to
the original hypothesis**: the "photorealistic pre-rendered layers" should come
from **a real 3D model rendered offline**, not from generated images. Grok's
images are most useful as *material textures* on that model.

Status: working prototype with experimental geometry. The model is original
and fully procedural apart from four Grok material swatches David supplied. It
is **not final art**: the carving is simpler than Grok's references, and the
rack and corner designs are first drafts.

![Before, after, reference](shots/compare-pr13-lab-reference.jpg)

## How it works

```
Blender 5.3 (bpy) ── scene.py ──► Cycles renders (PNG, true alpha) ──► package.py ──► WebP/AVIF, 2x + 1x
       │                                                                  │
       └── same camera ──► registration.json (exact pixel geometry) ──────┘
                                                                          ▼
                     index.html + app.js: one scaled stage per object, 7 layers, no render loop
```

| Layer | What | Made by | Live? |
| --- | --- | --- | --- |
| 1 | Board construction: slab, plinth, 225 set cells with real incised joints, carved fret frame, stepped corner blocks with turquoise mosaic and shell boss | Cycles render, 1737 × 1703 px | static image |
| 2 | 15 × 15 grid: 225 `<button role="gridcell">` placed with the forward homography | DOM | yes, focusable |
| 3 | Bonus inlays (turquoise mosaic DL, obsidian TL, conch DW, spondylus TW, star) at canonical production positions | 5 rendered crops, placed per cell | yes |
| 4 | Letter tiles: one rendered porcelain tile sprite with contact shadow, plus live engraved letter and value | sprite + CSS text | yes |
| 5 | Rack back: base, backrest with fret band, stepped end supports | Cycles render | static |
| 6 | Rack tiles: rendered standing tile with shadow on the backrest, live letters | sprite + CSS text | yes, draggable buttons |
| 7 | Rack front ledge, rendered with everything else as a holdout so it occludes tile bottoms exactly | Cycles render | static |

Why it stays exact: the board camera is **orthographic, tilted 20°**. That map is
affine, so every cell is the same size on screen, a single tile sprite fits all
225 cells, and screen-to-cell is a closed-form inverse. The page still solves a
general homography from the four rendered grid corners, so a perspective render
would also hit-test exactly (tile sprites would then need per-row sizes).

### Projections compared

![Projection comparison](shots/projection-comparison.jpg)

- **Top-down orthographic**: exact and simple, but the board loses its thickness. This is why the current build looks flat.
- **Orthographic, 20° tilt (chosen)**: shows the front sidewall (about 58 px at 2x), the plinth, and the lit south faces of every carving, with uniform cells (83.3 × 78.3 px pitch at 2x; vertical = cos 20° of horizontal).
- **Perspective, 85 mm**: most photographic, but cells shrink toward the back and each row would need its own tile sprite size. Not worth it for a game.

## Results

Screenshots (`shots/`, headless Chromium, iPad 820 × 1180 at 2x unless noted):

| | |
| --- | --- |
| Full page, iPad portrait | `ipad-portrait.jpg` |
| Full board | `board-full.jpg` |
| Construction close-up (corner block, fret frame, sidewall, plinth) | `closeup-corner.jpg` |
| Tiles on the board (contact shadows, sidewalls, engraved letters) | `closeup-tiles.jpg` |
| Rack, occupied / empty | `rack-occupied.jpg`, `rack-empty.jpg` |
| Drag in progress (tile scales from rack size to cell size) / after drop | `drag-midflight.jpg`, `after-drop.jpg` |
| iPad landscape, phone, desktop | `ipad-landscape.jpg`, `phone.jpg`, `desktop.jpg` |
| Rack render alone | `rack-render-hero.jpg` |

Interaction (`shots/interaction-results.json`):

- Drag from rack to H9 lands on H9.
- Hit-test agreement: 2,025 probes (9 per cell, including 6% from each edge) all map back to the right cell through the inverse homography.
- No console errors at any of the 4 viewports.

Performance (`shots/perf-results.json`, `tools/perf.cjs`, median of 5 runs, local server so **network time is not included**):

| | WebP 2x | AVIF 2x | WebP 1x |
| --- | --- | --- | --- |
| Transferred, whole page incl. HTML/JS | 268 KB | 159 KB | 118 KB |
| Page ready (images decoded) | 87 ms | 83 ms | 38 ms |
| Same at 4× CPU throttle | 141 ms | 133 ms | – |
| Decoded image memory (main layers) | 17.0 MB | 17.0 MB | 4.2 MB |
| Tap-to-place handler (worst of 5; 4× throttle) | 2.1 ms (8.0 ms) | 1.9 ms (8.5 ms) | 1.7 ms |
| JS heap | 2.5 MB | 2.5 MB | 2.5 MB |

There is no animation loop. `requestAnimationFrame` runs only while a dragged tile
is resizing. For comparison, PR 13 reports 99 KB gzip for the whole app HTML with
inline shaders. This lab adds about 245 KB (WebP) or 135 KB (AVIF) of theme images,
and they would load only when the Jade theme is chosen.

Offline render cost (4 CPU cores, Blender 5.3.1 Cycles): board 1792 px at 40 samples
in 321 s; rack layers 17 to 80 s; tile and inlay sprites under 10 s each.

## Reproduce

```bash
git checkout claude/rendering-lab
python3 -m venv /tmp/bvenv && /tmp/bvenv/bin/pip install bpy==5.3.1 pillow numpy   # Python 3.13, ~400 MB
cd lab/jade-001
B="/tmp/bvenv/bin/python blender/scene.py"; X="--tex textures/grok"
$B board  /tmp/final --view tilt --width 1792 --samples 40 $X
$B tile   /tmp/final --view tilt --width 1792 --samples 96 $X
$B inlays /tmp/final --view tilt --width 1792 --samples 48 $X
for p in rack_back rack_front rack_tile; do $B $p /tmp/final --width 1600 --samples 40 $X; done
/tmp/bvenv/bin/python tools/package.py /tmp/final web/assets
cd web && python3 -m http.server 8765      # open http://localhost:8765/  (?fmt=avif, ?tier=1, ?board=empty, ?state=empty)
node ../tools/shoot.cjs http://localhost:8765/ /tmp/shots   # screenshots + interaction checks
node ../tools/perf.cjs  http://localhost:8765/              # performance table
```

Drop `--tex textures/grok` to render the all-procedural materials. `--view top|persp`
renders the comparison boards.

## Known limitations

- **Placeholder design.** The carving is a single original fret motif, the corners and rack ends are simple stepped blocks, and there is no turquoise-and-shell band ornament like the references. These are modelling tasks, not architecture problems.
- **Textures are not seamless.** Each Grok swatch is mapped once across its object. The 1408 px jade swatch spans about 410 mm, so it is slightly soft at 2x.
- **Tested in Chromium only.** WebKit is not installed in this environment. There has been no real iPad or iPhone run, and no real-network timing.
- **Light and dark mode** share one render. The board carries its own studio shadow, so it sits on a light tabletop well and on a dark background less naturally.
- **Phone**: the board is 390 CSS px wide and the bonus labels are too small to read. Production's zoom would be needed, and the 1x tier is enough there.
- The rack porcelain reads slightly greyer than the board tiles because vertical faces get less key light.
- Typography uses system serif fonts (Iowan Old Style on Apple devices). A licensed face should be chosen.
- No game rules, scoring or backend: the demo only places tiles. Blank tiles ask for a letter.

## Recommendation for Sonnet (transfer plan)

1. Adopt the camera (ortho, 20° tilt) and the `registration.json` contract. The game only needs `grid` corners, tile sprite `offset`/`size`/`face`, inlay offsets and rack `slots`/`ledge_top`.
2. Replace the board canvas and WebGL bake for Jade with the 7 layers. Keep the existing DOM gameplay, and swap the cell-geometry source.
3. Lazy-load `assets/jade/` when the theme is chosen. Use AVIF where supported (Safari 16+), otherwise WebP, and pick the 1x tier when board width × devicePixelRatio is under about 1,100 px.
4. Iterate the art in Blender, not in the game. Every re-render regenerates registration automatically.

See `docs/GROK-ASSET-SPEC.md` for the asset specification and copy-ready Grok prompts.

## Provenance

- Baseline: `main` at `cf71a55a6e994354f3a84d2473969ab0086cc96d3f9157ba0eb71ccb6229c3ae`. PR 13 (`claude/board-redesign` at `be91fb8`) was only read, not modified.
- All geometry and procedural materials are original, generated in `blender/scene.py`.
- `textures/grok/*.jpg` are crops of material swatches generated by Grok for this project and supplied by David on 2026-12-14.
- Tile values and bonus layout are copied from `worker/tiles.mjs` on `main`.
