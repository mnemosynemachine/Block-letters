# Rendering lab · Experiment 004 · Seated view, one camera, stone bonus squares

Same scene script (`lab/jade-001/blender/scene.py --exp4`) and page (`lab/jade-001/web`, `?exp=004` / `#exp-004`).
001–003 are unchanged and still selectable.

## What changed, from David's review (2026-12-14)

- **One camera for board and rack.** The board and the rack are one 3D scene rendered through one
  perspective camera (50 mm, about 1.6 board widths away, 45° above the table: a seated adult
  looking down at the board). The render is split just above the rack into a board layer and a
  rack layer that the page stacks edge to edge at one scale, so the picture is seamless and the
  two can never disagree in angle. Stills at 45°, 35° and 25° are in `shots/angle-*.jpg`.
- **Bonus squares are their own stones, no text.** Triple word: a full square of red jasper with a
  carved stepped cross. Double letter: a full square of turquoise. Double word: a round abalone
  cabochon. Triple letter: a round obsidian cabochon (after Grok IMG_0940). Colour *and* shape
  differ, so the four read apart even in greyscale. Text labels are off by default (the "Bonus
  labels" button turns them on), a legend sits under the rack, and every square keeps its
  screen-reader label.
- **Corner blocks never touch a square.** 001–003 had a bug: `CORNER = 2.7·FRAME/2.3` was larger
  than the frame, so each corner block reached 0.1 square into the corner squares (0.24 in 001).
  From 004 the block is exactly the frame width and ends at the jade rim. Every 004 pass runs
  `grid_clearance_report()`, which fails loudly if any vertex other than cells, inlays and tiles
  rises above the 15×15 playing area; the result is stored as `grid_intrusions` in
  `registration.json` (empty = clear).
- **Jade** is a new procedural mottled jadeite (darker body, soft white clouds, deep green veils)
  after Grok IMG_0938/0940, with less coat and a weaker rear light so the far rows don't glare.
- **Perspective on the page.** Squares are trapezoids: tap targets are clipped to the exact
  projected square, hit-testing uses the homography from the four rendered grid corners, and each
  engraved tile sprite (rendered on the centre square) is scaled to the square it sits on.

## Known limitations

- Tile sprites are rendered once, on the centre square, and scaled per square. Squares far from
  the centre see the tile from a slightly different angle in reality; the scaled sprite does not
  change its side faces. Small at 50 mm, visible on the outer columns if you look for it.
- Rack tiles use one sprite rendered in the middle slot for all seven slots, with the same caveat.
- At 45°, the back row's squares are about 70% as tall as the front row's. Lower angles cost more
  (35°: about 57%, 25°: about 42%), which is why 45° is the default.
- Abalone is procedural until Grok's seamless abalone texture arrives (drop it in as
  `abalone.jpg` in the texture folder; the material picks it up automatically).
- Chromium only (no WebKit in the container).

## Grok round 7 used

- IMG_0941 sun face → `textures/grok-007/sun-glyph-0941.png` (thresholded to a 128 px mask): raised jade
  relief on a mother-of-pearl centre square, kept inside that square (±0.442 of ±0.48).
- IMG_0942 step-fret knot → `corner-knot-0942.png` (64 px mask): carved on top of each corner block.

## Run (60°, David's choice)

    X="--tex ../jade-003/textures/grok-003 --relief ../jade-003/textures/grok-003/meander-tile-0918.png --relief-tile --frame 1.5 --pockets --look2 --exp4 --elev 60"
    for p in s4_front s4_tiles s4_rtiles s4_scene; do python blender/scene.py $p /tmp/final004_60 --width 1792 --samples 40 $X; done
    python tools/package4.py /tmp/final004_60 web/assets-004

Times (4 CPU cores): scene 359 s, ledge 63 s, 27 board tiles 85 s, 27 rack tiles 116 s.

## Measured (Chromium headless)

- 2,025 of 2,025 probes (9 per square, placed in true board space) map back to the right square,
  and the element under each point is that square's button (perspective tap targets are clipped
  to the projected square). Drag Q to H9 lands on H9. No console errors at four viewports.
- Grid clearance: no geometry over any of the 225 squares (centre-square sun counted as part of
  its square).
- Cold cache, 23 requests: 368.5 KB WebP 2x, 195.7 KB AVIF, 176 KB at the 1x tier.
