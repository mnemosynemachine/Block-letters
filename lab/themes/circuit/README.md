# Circuit board theme (Tile & Error rendering lab)

Matte black anodised aluminium, clear-coated carbon fibre, gold-on-green PCB and edge-lit acrylic, on the approved
Jade 005 pipeline: same 60° single camera for board and rack, 15×15 pocketed grid, engraved tiles (values bottom-left),
registration.json and package4.py. Grok kit: `grok-001`, `grok-002` (raw material only).

## Run (from this folder; needs `pip install bpy` on Python 3.13)
    python tools/prep_textures.py                       # derive textures/ from the Grok kits + our motif masks
    for p in s4_front s4_tiles s4_rtiles s4_scene; do python blender/circuit.py $p /tmp/circuit --width 1792 --samples 40; done
    python ../../jade-001/tools/package4.py /tmp/circuit web/assets-circuit

`blender/circuit.py` executes `lab/jade-001/blender/scene.py`'s definitions unchanged, overrides `build_board`,
`glyph_inlay`, `star_obj`, `build_rack`, `enamel_material`, `studio` and the MAT entries in that namespace, then runs
scene.py's own pass dispatcher. It adds `--exp5 --pockets --frame 1.5 --elev 60 --theme circuit` itself.
No shared file was edited. `--tile-style smoke` gives the alternative smoked tiles with glowing letters.

## What is on the board
- **Body / frame:** black anodised slab and lip (brushed roughness), carbon-fibre frame (Grok IMG_1035, clear coat),
  diamond-cut aluminium bezels, a fine cool-white edge light in a groove round the grid.
- **Trace border:** Grok IMG_1041 band (one 453 px period, autocorrelation 0.99) repeated as a true displaced relief;
  low = green solder mask, raised traces and pads = ENIG gold, between aluminium rails.
- **Corners:** milled heat sinks from Grok IMG_1153 (height map, 360×360 grid); the block is exactly the frame width.
- **Squares:** black anodised pockets in a gunmetal lattice, with a faint laser-etched circuit fading out from the centre.
- **Bonus squares (full squares, no text):** TW red, DW violet, TL cyan edge-lit acrylic (Grok's flat swatches used as the
  light colour only); DL real PCB (Grok IMG_1040) with gold SMD pads. Engraved **bars = word bonus, square pads = letter
  bonus, count = multiplier**, so colour is never the only cue. No round discs.
- **Centre (H8):** stepped chip die from Grok IMG_1159, black/aluminium with a gold die top.
- **Tiles:** frosted white acrylic, faintly lit from inside, letters engraved and filled graphite (chosen over the smoked
  variant because it reads far better on a black board).
- **Rack:** black anodised, milled slot band on the backrest (Grok IMG_1044), aluminium end posts with vertical LED
  strips and screw heads (after IMG_1045), lit ledge line. Slots/lean/ledge identical to Jade 005.

## Preview integration (for the main lab thread)
Copy `web/assets-circuit` to `lab/jade-001/web/assets-circuit`, add `'circuit'` to `EXPS` and this to `THEMES` in app.js
(it is exactly what was tested):

    circuit: {title: 'Tile &amp; Error · Circuit', legend: [['#b8121a', 'Red light panel, three engraved bars: triple word'], ['#7b55da', 'Violet light panel, two bars: double word'],
      ['#14c8cc', 'Cyan light panel, three square pads: triple letter'], ['linear-gradient(135deg,#1d6b2c,#c9a04a)', 'Green circuit board, two gold pads: double letter'], ['#b9b9bd', 'Milled chip (H8): start, double word']]},

## Measured (2026-12-15, cloud container, 4 CPU cores, 1792 px, 40 samples)
- Render: s4_front 23 s, s4_tiles 38 s, s4_rtiles 67 s, s4_scene 160 s. Grid intrusions: none (grid_clearance_report).
- Package: board 1728×1197, rack 1728×358, 552 KB WebP 2x with all 27 letters.
- shoot.cjs on a local copy of the page (`?exp=circuit`): no errors at 4 viewports; 2,025 tap probes, 0 mismatches,
  0 element mismatches; ready 110–181 ms. Screenshots in `shots/`.

## Limitations
- Grok's relief images are lit renders, not true height maps; their luminance is used as height, so some baked shading
  becomes geometry (most visible on the heat sinks).
- The glossy bonus squares and PCB squares on the left third pick up the upper-left key light and read paler there.
- Live tiles placed on lit squares don't receive coloured spill light (they are DOM sprites); no bloom/glare pass.
- The rack's black anodised faces read as dark satin grey under the studio light.
- Duet overhead export passes (duet_board/duet_rack) were not run for this theme.

## Saved scenes (outside git)
`/mnt/project-files/scenes/circuit/`: one .blend per pass with every texture packed (open and render as-is in Blender 5.3),
plus `renders/` with the full-resolution 1792 px PNG passes and their JSON. Re-save with
`CIRCUIT_SAVE_BLEND=<file.blend> CIRCUIT_SKIP_RENDER=1 python blender/circuit.py <pass> /tmp/x --width 1792 --samples 40`.
