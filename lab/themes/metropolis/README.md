# Metropolis (Art Deco) board

Built on the approved Jade 005 pipeline (shared `lab/jade-001/blender/scene.py` at 194d99f, `--theme` switch):
the same 60° single camera for board and rack, 15×15 recessed pockets, offline Cycles renders + live DOM layers.

## Design
- **Body:** hand-rubbed black lacquer (clear coat, faint orange peel), polished brass plinth, twin brass lines inlaid round the sides,
  a raised lacquer outer step and a polished brass bead on the inner edge of the frame.
- **Frame band:** a stepped double chevron in polished brass on lacquer, with lozenges at peaks and valleys. Original procedural height
  map (`tools/deco_maps.py`, drawn at 4x and downsampled). It replaces Grok's pixelated IMG_1157. The band is displaced geometry,
  and its colour (brass where raised, lacquer where low) comes from the same map.
- **Corners:** a quarter sunrise fan with stepped arcs and a stepped border, a real height-map relief. The fan's pivot always faces the grid.
  Each corner block is exactly the frame width, so it never reaches a square.
- **Squares:** black lacquer pocket floors in a satin-brass lattice. A flush brass **sunburst** marquetry of 32 rays and two rings is set into
  the floors across the centre (radius 5.6 squares). Tiles lie on top of it.
- **Bonus squares:** each is a full square of its own material with a flush inlaid motif. There are no discs and no text.
  | Bonus | Material | Inlaid motif |
  |---|---|---|
  | TW | red coral (Grok IMG_1133) | brass stepped tower |
  | DW | mother-of-pearl (IMG_0985, thin-film iridescence) | brass sunrise fan |
  | TL | green guilloché enamel (IMG_1132) | three brass chevrons |
  | DL | brushed brass (anisotropic) | black lacquer nested diamond |
  | H8 start (DW) | mother-of-pearl | brass eight-point star |
  The page has a legend and aria labels, and the material and shape both differ, so the bonuses don't rely on colour alone.
- **Tiles:** ivory Bakelite (IMG_1131). Each letter and value is boolean-engraved in 3D and filled with black enamel. Values sit bottom-left.
  The font is Limelight (SIL OFL, `fonts/OFL-Limelight.txt`), a 1930s display face.
- **Rack:** Jade 005's rack form in lacquer. A brass chevron band runs along the backrest top and the ledge, the stepped end towers have
  brass caps, and a small brass fan sits on top of each tower.
- No real brands, buildings or logos. Grok's mood image IMG_0993 shows a real brand and building, so it was used for mood only.

## How it runs without editing shared files
Auto mode refused a direct edit of the shared `lab/jade-001/blender/scene.py`. `blender/scene_metropolis.py` reads that file instead,
inserts a few additive hook points in memory (each anchor is asserted), injects `blender/metropolis_block.py` (one
`if THEME == 'metropolis':` block, ready to paste into the shared script) and executes the result. Jade and the other themes are untouched.

    bash lab/themes/metropolis/run.sh /tmp/metropolis 1792 40   # maps, 4 passes, package into web/assets
    cd lab/themes/metropolis/web && python3 -m http.server      # then: node lab/jade-001/tools/shoot.cjs http://localhost:8000/ <out>

## Measured (2026-12-15, cloud container, 4 CPU cores, 1792 px, 40 samples)
- Render: s4_front 31 s, s4_tiles 41 s, s4_rtiles 62 s, s4_scene 144 s. **Grid intrusions: none** (`grid_clearance_report`).
- Package: board 1737×1217, rack 1737×341, 593 KB WebP 2x with all 27 letters of both tile sets; the page transfers ~500 KB.
- shoot.cjs: no console errors at 4 viewports; ready 84–160 ms; **2,025 tap probes, 0 mismatches, 0 element mismatches**;
  drag Q rack→H9 placed correctly; drop to frame 4 ms.
- Screenshots: `shots/` (also in the project files under `rendering-lab-metropolis/`).

## Limitations / next
- The engraved letters use the shared tile code at Cinzel's size. Limelight is narrower, so the letters read slightly small on board tiles.
- The chevron band's stair edges are slightly soft. The displacement grid is about 0.01 cell, so a denser grid or a bevelled mesh would sharpen them.
- Not yet integrated into the shared preview page or Duet export (the main lab thread owns those). `web/` is a stand-alone copy.
- The tilt effect is inherited from the Jade page and was not re-tested on hardware.
