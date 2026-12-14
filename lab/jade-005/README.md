# Experiment 005: Jade with pockets, stone bonus squares and a carved sun stone

Same scene script (`lab/jade-001/blender/scene.py --exp5`, which implies `--exp4 --wells`) and page
(`lab/jade-001/web`, `?exp=005` / `#exp-005`, now the default).

## What changed from 004 (David's feedback, 2026-12-14)
- **002's jade and rack** in 004's 60° one-camera view: the Grok-textured `jade_material` (jade-seamless 0877 +
  macro swatch) instead of the darker procedural `jade4`, and 002's `build_rack()` (tall carved backrest, stepped ends).
- **Pockets:** every square is sunk 0.10 and a jade lattice (0.07 wide) is raised on the grid lines, so tiles drop in.
  Fixed on the way: the slab top sat above the sunk squares and hid every stone inlay (`slab` top is now -0.055-WELL).
- **No discs:** every bonus is a full square of its own stone, motif carved in. TW red jasper (Grok IMG_0946), DW abalone
  (IMG_0947, a different quarter of the swatch per square), TL obsidian (IMG_0948), DL the earlier turquoise
  (Grok's new IMG_0949 is flat neon cyan, not used).
- **Sun stone:** a shallow carving (0.06 deep, matte darker floor) across the centre under the grid, radius 5.6 squares.
  Height map `textures/sunstone-height.png` drawn by `lab/jade-001/tools/sunstone.py` (original: rings, 20 day-sign
  cartouches, beads, 8+8 rays, stepped-fret rim) with Grok's sun face IMG_0952 in the inner ring. The centre square is carved
  jade (no shell inlay); the face marks the start. Each relief square is a dense displaced grid (`relief_box`).
- **Tilt (phones/tablets only):** DeviceOrientation moves the picture ≤4 px and tiles ≤2 px more, plus a soft glint masked
  to the render alpha. Translations only, so hit-testing stays exact. iOS: one tap on "Tilt effect" to grant motion access.
  Off with prefers-reduced-motion, off on desktop (no mouse parallax), remembers the player's choice.
- Grok kit for 005 in `textures/grok-008` (grok-003 plus the three stones and the IMG_0951 corner mask, unused because the 002
  corner path is active).

## Run
    X="--tex ../jade-005/textures/grok-008 --relief ../jade-003/textures/grok-003/meander-tile-0918.png --relief-tile --frame 1.5 --pockets --exp5 --elev 60 --sun ../jade-005/textures/sunstone-height.png"
    for p in s4_front s4_tiles s4_rtiles s4_scene; do python blender/scene.py $p /tmp/final005 --width 1792 --samples 40 $X; done
    python tools/package4.py /tmp/final005 web/assets-005

## Measured (2026-12-14, cloud container, 4 CPU cores)
- Render: s4_front 44 s, s4_tiles ~70 s, s4_rtiles 106 s, s4_scene 346 s. Grid intrusions: none.
- Package: board 1727×1217, rack 1727×340, 495 KB WebP 2x with all 27 letters.
- shoot.cjs: no errors at 4 viewports; 2,025 tap probes, 0 mismatches, 0 element mismatches; ready 112–125 ms.
- tools/tilt.cjs (iPhone 13 emulation, motion granted): picture shifted 1.7/2.1 px; 450 probes while shifted, 0 misses.

## Limitations
- The tilt effect can't be tested on real hardware from here. Inside the claude.ai artifact viewer the motion permission may be
  blocked by the frame, in which case the button does nothing and the board stays static.
- The glint is a 2D overlay, not re-rendered lighting.
- The sun-stone carving is partly hidden under the opening word, as on a real board.
