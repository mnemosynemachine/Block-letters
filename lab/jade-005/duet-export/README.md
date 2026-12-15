# Jade game export for Duet (2026-12-14 size note)

Files: `board-frame.png` (2150 × 2150), `rack.png` and `rack-ledge.png` (2150 × 355 each), `registration.json`.
All RGBA PNG with real transparency, no backdrop or cast shadow outside the objects.

- Scale: 1 board square = 128 px. Grid corners: tl (115, 115), br (2035, 2035), so the 15×15 area is exactly 1920 × 1920.
- Frame band: 115 px per side (16 px lip plus 99 px carved fret band). Corner blocks are inside the band only;
  `grid_intrusions` is empty (automated check: no frame, corner or relief geometry inside the grid).
- Camera: orthographic, straight down (0° elevation, within the "at most 10°" limit), so there is no visible
  front edge: the image is 2150 × 2150 rather than ~2150 × 2230. Key light from the upper left.
- Playing area: plain honed jade (no squares, no gloss), for the game's own squares.
- Rack: 80 px end posts, 75 px carved backrest, 1990 × 215 px tile row with seven 284 px slots, 65 px front ledge.
  Draw tiles between `rack.png` and `rack-ledge.png`. Slot rectangles are in `registration.json` (`rack.slots_xywh`).
- Reproduce: `scene.py duet_board|duet_rack /tmp/duet --samples 40 --tex ../jade-005/textures/grok-008
  --relief ../jade-003/textures/grok-003/meander-tile-0918.png --relief-tile --frame 0.7384 --pockets --duet --exp4`,
  then `tools/package_duet.py /tmp/duet lab/jade-005/duet-export`.
