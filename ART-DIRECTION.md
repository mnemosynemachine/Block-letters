# Tile & Error — Collector's Edition art direction
Version 1.0 · design specification, not a claim that new texture assets are shipped.

## Design system
Orthographic tabletop product photography; physically plausible satin, gloss or matte finishes. Use original or properly licensed seamless 2048–3072px albedo textures, exported to WebP/AVIF at device-appropriate resolutions; avoid baked grid, lettering or perspective. One coherent light from upper left; restrained ambient occlusion and specular edges. Keep actual grid, labels and tiles live, resolution independent. Frame and rack are matching material; tile faces remain legible. Bonus squares read as inlaid materials, not stickers. Four distinct hues and DL/TL/DW/TW labels, minimum 4.5:1 text contrast, no reliance on hue alone. Selection and recent move are distinct from bonus colors. Do not add per-cell filters, shaders or animation loops. Preserve board dimensions, tile drag geometry, accessibility, offline caching, light/dark and mobile responsiveness.

## Individual finishes
| Theme | Frame / playing surface | Tiles / rack | Bonus inlays DL · TL · DW · TW | Typography |
| --- | --- | --- | --- | --- |
| Classic | Quarter-sawn honey oak, forest-green wool felt, fitted brass corners | Warm ivory satin resin, oak rack | Sage · deep spruce · antique brass · oxblood | Engraved transitional serif |
| Walnut & Slate | Dark American walnut with end-grain joinery, honed charcoal slate | Bone resin, walnut rack | Pewter · petrol slate · bronze · burgundy | Refined serif |
| Marble | Bookmatched Calacatta white stone, fine warm-gray veins, polished edge | Deep ink-blue enamel, matching stone rack | Silver-blue · slate blue · champagne · garnet | Roman serif |
| Black Marble | Nero Marquina jet-black stone, crisp white veins, narrow brushed champagne-metal edge, no green cast | Ivory enamel, black stone rack | Platinum · gunmetal blue · champagne · deep garnet | Roman serif |
| Midnight | Anodized graphite aluminum, precision-milled chamfers, dark ceramic | Porcelain white, graphite rack | Ice blue · midnight sapphire · titanium bronze · wine | Precision geometric sans |
| Minimal | Chalk-white ceramic, bead-blasted silver aluminum, fine chamfer | Graphite matte resin, silver rack | Mist gray-blue · steel · warm stone · muted plum | Clean geometric sans |
| Jade | Translucent nephrite jade, clouded mineral depth, polished beveled edge | Cream porcelain, carved jade rack | Pale celadon · deep jade · honey gold · red agate | Restrained serif |
| Terracotta | Hand-fired Tuscan ceramic, subtle glaze crazing, burnished copper rim | Dark chocolate ceramic, clay rack | Olive glaze · oxidized teal · ochre · red clay | Humanist serif |
| Frosted Glass | Acid-etched architectural glass, polished transparent edges, smoky blue-gray tint | Smoked teal glass, glass rack | Frosted ice · cobalt glass · rose quartz · amethyst | Light precision sans |
| Bamboo | Fine laminated vertical bamboo, satin lacquer, Japanese joinery | Dark green lacquer, bamboo rack | Pale moss · forest · amber · lacquer red | Restrained serif |

## Acceptance
Review full normal and expanded screenshots at mobile, iPad portrait/landscape and desktop, both appearance modes. Compare empty, midgame, selected, recent, assigned blank, and finished states. No clipping or material tint surprises. Benchmark texture downloads, memory and drag responsiveness on iPad; prefer responsive texture sizes and load only selected theme. Verify all three CI suites. Current CSS palette work is an interim material-inlay pass; new photographic textures require a dedicated production and visual approval pass.

## Rendering architecture (board redesign, branch `claude/board-redesign`)
Started from main `cf71a55a6e994354f3a84d2473969ab0086cc96d3f9157ba0eb71ccb6229c3ae` (v4.6.1 Beta).

**Chosen: WebGL bake-once 2.5D.** `Materials` in `docs/index.html` compiles one fragment shader. For each theme and size it evaluates a height field (frame, rail, carved pockets or flush inlays), a procedural material (marble, wood, felt, slate, jade, glaze, glass, bamboo, aluminium, ceramic), soft shadows and ambient occlusion from that height field, and a studio softbox reflection from the upper left. The result is encoded once and used as the CSS background of `#board`, `#rack` and the tile faces. Nothing renders per frame; the GPU runs only on theme change and resize. Grid, labels and tiles stay live DOM, so layout, drag geometry and accessibility are unchanged.

Rejected after prototyping on Black Marble (`prototypes/board-materials/`):
- Pre-baked WebP atlas: about 61 KB per theme per size, soft on high-density screens, tied to fixed sizes.
- SVG filters plus CSS: turbulence posterises into contour bands, no geometry-aware light, slow in Safari.
- Live WebGL or full 3D: no visible gain for a top-down board, continuous battery cost.

Decisions:
- Each theme has its own construction. Stone and glass (`style:1`) are flush slabs with an inlaid grid and recessed bonus inlays; carved pockets on black stone read as keyboard keys. Wood, felt, slate, jade, ceramic and metal themes (`style:0`) use carved pockets.
- One light for everything: upper left, used by board, rack and tiles.
- Bonus squares are inlays in the bake (metal or enamel with a fine fillet); DL/TL/DW/TW stay live text at 4.5:1 or better against the inlay base colour.
- Frame and grid spacing scale with the board (`--pad`, `--space`) instead of a fixed 5 px.
- Rack tiles are capped near 1.6x a board square, never below 46 px.
- Bake resolution is device pixels x1.25, capped at 2048 px; a board bake slower than 0.7 s drops later bakes to 1x.
- Without WebGL the legacy theme CSS renders, with flat gradients replacing the removed inlined textures.
- The material layer uses `!important` because the legacy theme passes compete on specificity. Deleting those passes is the next cleanup.

Tools: `node tools/capture-boards.cjs <outdir> [themes]` captures every theme at fixed viewports (`VIEWS`, `DPR`, `SCHEME` env vars) against a local `python -m http.server 8766 --directory docs`.

## Mesoamerican Jade, iteration 1 (branch `claude/board-redesign`)

Scope of this iteration is the Jade theme only (key `ocean`, now labelled "Mesoamerican Jade"). The other nine themes still use the first-redesign shader and are unchanged.

- **Sources.** `src/materials/shader.glsl` is the second-generation shader, `src/materials/engine.js` the engine and theme table, `src/materials/layer.css` the CSS layer. `python3 tools/build-materials.py` splices them into `docs/index.html` (`--check` verifies it is current). The page is still one file with no runtime build.
- **Stone.** Pale jadeite (#B9DCC7, #D3E8DA, #86B9A4) with two depths of mineral cloud, snowy patches, healed veins, chromite specks and faint russet staining, defined in millimetres so the scale is the same on every screen. The field is one stone with incised V joints, not separate glossy tiles.
- **Frame.** Wider (up to 28 px) with a chamfer and a sunk band carrying a three-course stepped fret in real relief, and turquoise blocks set into the corners. The fret is a general architectural border pattern; no deity, mask, glyph or funerary imagery is used.
- **Inlays.** DL turquoise with matrix, TL obsidian, DW conch shell, TW spondylus shell, each with its own surface model and a carved, pigment-filled label. The centre star is cut into a spondylus plaque.
- **Tiles.** One atlas image holds an engraved face for every letter, assigned blank and the unassigned blank; the letter and value are carved by the shader from a Canvas2D text mask. The live button text stays in the DOM in the same ink with a transparent fill, and returns in forced-colours mode.
- **Rack.** Drawn in front elevation: backrest, groove, a rounded ledge carved with the same fret, and end posts with turquoise roundels. `#rack::after` repeats the ledge above the tiles so they sit behind it.
- **Tile states.** Draft tiles are lifted with a full ring; the last move carries a bar along its foot.
- **Assets.** None external. Everything is procedural; no photographic or offline-rendered textures were available in the build environment.
- **Known limits.** The Jade board bake took about 6 s in software-rendered headless Chromium against about 0.3 s for the older shader; it has not been timed on a real GPU. Geometry differs from other themes by design (wider frame, squares about 3.6% smaller on a tablet); `test-appearance.py` bounds this at 5%.

### Image-assisted stone (experiment)

The Jade theme can take its stone colour from an image instead of the procedural jadeite: put a seamless or near-seamless texture at `docs/textures/jade-surface.jpg` (the engine mirrors the repeat, `photoMM` in the theme sets how many millimetres one repeat covers). The shader still does the lighting, incised joints, fret frame, inlays, rack and engraving on top of it. If the file is missing or fails to load the theme stays procedural, and `data-material-stone` on the root element says which was used (`image` or `procedural`). Set `Materials.usePhoto=false` and call `MaterialPaint.schedule()` to compare the two at the same size. No image is committed yet; any that is added must have its source and licence recorded here.

## Mesoamerican Jade, iteration 2: rack, inlays, tiles (branch `claude/board-redesign`)

Builds on iteration 1; still only the `ocean` theme. Before and after captures at identical viewports are committed by `.github/workflows/jade-review.yml` to `review/jade/` (`jade-1/` is iteration 1, `current/` this branch's head, `production/` and `redesign-1/` older baselines; `SOURCE.md` in each folder gives the commit).

- **Rack.** No longer a flat plate. The shader's mode 1 builds a height field for a constructed rack (`rackH` in `shader.glsl`): a backrest whose crest sits about 30% down so tile tops stand clear of it, a dark groove the tiles stand in, a polished ledge carved with the stepped fret, a plinth with its own arris, and stepped end blocks with a recessed turquoise mosaic panel, an incised frame and a spondylus stud. The silhouette (`rackSil`) gives the stepped outline its own alpha, and the CSS drop shadows give a contact shadow under the base. `#rack::after` still repeats the ledge above the tiles. The rack keeps its height when empty (`aspect-ratio` used as a floor; with tiles the content sets the height). Rack tiles carry a small contact shadow on the backrest.
- **Bonus inlays.** Each bonus stone is now set inside its square with a polished jade margin, a dark bedding line and a slight recess, instead of filling the square like a coloured button. DL is a mosaic of small turquoise tesserae in dark mastic, TL one piece of obsidian with conchoidal ripples and a sheen, DW conch shell with a pink blush and growth lines, TW spondylus with growth bands and a paler rim. Labels are smaller (35% of the square on a tablet) so they sit inside the stone.
- **Tiles.** The ivory face drops the parallel streaks that read as wood for a faint long grain, soft warm clouding and the odd pore. Letters and values are unchanged in size and contrast.
- **Assets and licensing.** None external. Every texture is generated by the shader from noise functions in this repository; no photographs, offline renders, fonts beyond those the page already used, or third-party images were added.
- **Remaining weaknesses.** End blocks are narrow (they live in the rack's side padding, which the 5% tile-size limit keeps small). The light arris at the top of the repeated ledge also crosses the end panels. The board's incised joints still read slightly as a tiled grid at a distance. Bake time on a real iPad GPU is untimed; in software GL on the CI runner WebKit took about 13 s for the board.

## Mesoamerican Jade, experiment C (`?jade=c`, branch `claude/board-redesign`)

Reference-led construction after the Grok product renders (original 1 for composition, refined 1-3 for carving, rack and corner detail). Switched on per device with `?jade=c` (and off with `?jade=a`); the default Jade (A) is unchanged so both can be compared at the same states and sizes. Review captures put C in `review/jade/current-c/`.

- **View.** Orthographic oblique, not perspective: the playing surface stays a true square and every one of the 225 hit areas is exactly where it was. Thickness shows as a front sidewall baked as its own strip (shader mode 3) and hung under the board with `#board::after`; it takes no pointer events and the board gains the same bottom margin.
- **Frame.** A bold meander key in high relief on a matt tooled ground, at a scale of one key per frame-band height, running clockwise round the board; raised corner blocks with a carved border, a turquoise ring and a mother-of-pearl disc.
- **Field.** Paler jadeite, joints at about half their former width.
- **Rack.** The backrest rises above the tile tops and carries the same meander band; the stage makes room for it above the rack, so tiles stay the same size.
- **Tiles.** White porcelain with grey engraved letters, closer to the references than the warm ivory of A.
- **Assets.** Still none external; every texture is generated in the shader.

### Asset requests for Grok (to replace procedural parts where an image does better)

All assets: key light from the upper left (azimuth 215 degrees, i.e. from top-left of the image), 35 degrees elevation, large soft box, 5600 K, no coloured fill; orthographic camera; sRGB; no text, numbers, letters, glyphs, faces or deity imagery; no grid lines; nothing that implies a cell layout.

1. **Field stone (enables B).** `docs/textures/jade-surface.jpg`, 2048 x 2048 px, seamless on both axes, straight top-down, unlit albedo (no highlights, shadows or vignetting), pale seafoam jadeite averaging #C3DDCE with clouds from #9FC5B2 to #E6F0EA, inclusions 1-4% of the image width, no veins darker than #8DB8A4. One repeat covers 220 mm of board.
2. **Frame rail.** 2048 x 256 px PNG, straight top-down, one rail of carved stepped meander in raised relief (relief 2-3 mm on a 30 mm wide rail), tileable left to right with a module of exactly 256 px; two files: lit colour (light as above) and a 16-bit greyscale height map (white high). The outer long edge is the top of the image.
3. **Corner block.** 512 x 512 px PNG with transparent background, top-down, a square block 1.6x the rail height, carved border, central mother-of-pearl disc 34% of the block width in a turquoise ring; lit colour plus height map.
4. **Rack, in three parts so it stretches to any width.** Front elevation, camera 12 degrees above the rack's front, transparent background, empty (no tiles): left end 200 x 420 px; right end is the mirror; middle 480 x 420 px tileable left to right. Fixed rows for compositing: crest 0-30, carved band 30-140, tile zone 140-330 (tile feet sit on row 330), ledge front 330-390, base 390-420. Include the contact shadow on the table as a separate 2400 x 80 px PNG.
5. **Board sidewall.** 2048 x 48 px PNG, front face of the board slab seen 12 degrees from above, tileable left to right, polished top arris, plain face, small foot.
6. **Tile blanks.** Three variants, 512 x 512 px PNG, transparent outside the tile, top-down, white porcelain with a 2% bevel and faint glaze texture, no letter; letters and values stay live text so they remain crisp and accessible.

## Mesoamerican Jade: A/B/C comparison and open issues (Dec 14)

This workstream keeps ownership of the Jade implementation (an earlier note here said otherwise; that was a misread name).

**Variants.** `?jade=a` (default), `?jade=b`, `?jade=c`; the choice is kept on the device (`te-jade`) and shown as `data-jade-variant` on the root element. Review captures land in `review/jade/current`, `current-b` and `current-c`.

- **A, procedural:** everything is drawn by the shader. It no longer picks up the stone image.
- **B, image-assisted:** A's construction with the jade colour taken from `docs/textures/jade-surface.jpg` and a cooler ivory tile matched to the reference tile. The DL, TL and DW inlays take their colour from `docs/textures/jade-inlays.jpg` (turquoise, black stone, mother-of-pearl mosaic); TW stays procedural spondylus. The shader still lights, carves, joints and engraves on top of the image.
- **C, reference-driven hybrid:** the carved meander frame with raised corner blocks, the front sidewall, the taller rack backrest with its key band, fine joints, white porcelain tiles, and the same stone image as B.

**Asset provenance.** `docs/textures/jade-surface.jpg` is Grok-generated (David's upload `IMG_0823`, Dec 14), supplied by David for this project, resized to 1024 px with no other change. It is recorded as Grok output supplied by David; no third-party photography is involved. `docs/textures/jade-inlays.jpg` is a 2×2 atlas cropped from David's Grok uploads `IMG_0860` (turquoise), `IMG_0858` (black stone), `IMG_0859` (mother-of-pearl mosaic) and `IMG_0856` (jade with turquoise flecks, not used yet), resized with no other change. The other Grok components (fret strips `IMG_0825`/`IMG_0830`, L corner `IMG_0831`, corner block `IMG_0828`, rack end `IMG_0827`, blank tiles `IMG_0826`/`IMG_0832`, alternative surfaces `IMG_0824`/`IMG_0829`) are not committed. Their "transparent" backgrounds are a checkerboard painted into the JPEG, and their lighting and perspective are baked in, so they cannot be relit or cut to the exact frame and rack sizes the game needs. They are used as references: C's frame, corner blocks and rack band follow them, and the tile colour of B and C is sampled from `IMG_0832`. Real cut-outs (PNG with alpha, top-down, flat-lit) would let them be used directly.

**Rack-size check.** `test-appearance.py` limits the Jade squares and rack tiles to at most 5% below the standard layout. It failed at `e72bf32` with rack tiles 6.7% smaller (52.17 px against 55.89 px) and rack rows 6.5% shorter, because the new rack end blocks widened the rack padding. Since `3c1b979` the padding is `max(16px,3.7%)`. CI on `c369c7d` measures rack tiles 4.4% smaller than standard in Chromium and WebKit, inside the limit but with under 1% to spare, so the end blocks cannot widen further without taking space from somewhere else. C had the same problem on the board: its wider frame made squares about 8% smaller. C's frame is now only slightly wider than A's (`clamp(10px,3.1vmin,30px)` against `clamp(9px,2.9vmin,28px)`) and its key band fills more of the frame instead. The test now checks B and C with the same limits as A and prints the ratios: squares 3.6% smaller in A and B, 4.4% in C (`c369c7d`). The tolerance is unchanged.

**Slow bakes.** On `97f7c7c` WebKit (software rendering in CI) took 8 to 11.6 s per Jade board bake in one blocking call, and a settings click timed out. Bakes now draw in bands of about 24 ms and wait for the page to paint a frame between them; a fast GPU still draws in one or two bands. The timeout came back once at 40 ms bands with a plain task yield; with the frame wait, four appearance runs on `14e4e09` passed in both engines.

**Still open.** Rack end blocks read narrow; the ledge arris line crosses the end panels; the grid joints still read slightly as separate tiles in A and B; iPad bake time has not been timed on a real device.

### C with rendered frame and rack layers (decided Dec 14)

David chose to take C's frame and rack from the Rendering Lab's offline renders once they are final; this branch does not run Blender. The squares, inlays, labels and tiles stay drawn live here. C is ready for the swap: set `layers` on the Jade theme's `variantC` in `src/materials/engine.js` (or `Materials.layers` at run time):

```js
layers:{
  board:{src:'./textures/jade-c-board.webp', field:[x0,y0,x1,y1]},       // fractions of the image covered by the 15x15 playing field
  rack:{src:'./textures/jade-c-rack.webp', row:[x0,y0,x1,y1], ledge:f}  // tile-row rectangle, and the fraction of image height where the front ledge starts
}
```

What each render needs to be:
- **Board:** top-down orthographic, the whole board with its frame and any visible thickness, the playing field included (it is covered by the live field, so it can be plain stone). The field must be an exact square inside the image; anything outside it may overhang the board box.
- **Rack:** straight-on front view at roughly the rack's aspect (about 8.6:1 for the tile row, plus whatever backrest and ledge stand above and below). The part of the image below `ledge` is drawn again in front of the tiles, so the tiles sit behind the ledge.
- WEBP or PNG with real alpha, at 2x the largest size shown (about 2000 px wide for the board on an iPad).

The Lab's own contract works directly: `?jadelayers=<folder>` (or `Materials.fromRegistration(json, folder)`) reads the Lab's `registration.json` and uses `board.webp`, `rack-back.webp` and `rack-front.webp` from that folder, mapping their grid corners to the field and their rack slots to the tile row. Their renders are tilted 20° (cells 6% shorter than wide), and our grid is square, so their board is stretched 6% vertically to fit; the rack keeps its proportions. A top-down (0°) board render would fit without stretching. The review captures in `review/jade/current-lab` show C with the Lab's latest renders, read from `claude/rendering-lab` at capture time and not committed here.

The engine scales and places each image so its `field` or `row` rectangle lands exactly on the board's playing field or the rack's tile row; nothing in the layout moves. `test-appearance.py` checks this with stand-in images. With layers on, the column and row coordinates are hidden because the rendered frame covers their gutter, and C's drawn sidewall is replaced by the render.

**First fit of the Lab's experiment 002 renders (Dec 14, `review/jade/current-lab`).** The field and tile row line up exactly, but the renders are drawn to the Lab's own layout, not the game's. Their frame is 18 to 21% of the field width on each side (27% at the bottom with the tilted sidewall); the game's frame gutter is about 6%. Their rack image is 1.44 times the tile row wide and 3.9 times a tile face tall; the game's rack is about 1.08 times the row wide. So the render overhangs the score panel and covers the action buttons. Making room for it would shrink the squares about 25%, far past the 5% limit. For the renders to fit, the Lab would need to render to the game's proportions:
- Board: frame band (outer edge to the field) about 6% of the field width on each side, front thickness no more than about 4% below; preferably top-down (0°) so the field is square.
- Rack: end posts within about 4% of the row width on each side; backrest no more than about 0.35 tile heights above the tiles and ledge plus base about 0.3 below.
Until then C stays on its own drawn frame and rack; `?jadelayers=` remains for trying each new Lab render.

### The Lab's experiment 003 (checked Dec 14, 19:35 UTC)

Experiment 003 narrows the frame but was made before the size note above. Measured from its `registration.json`, the frame is 12.5% of the field on the left, 15.8% on the right, 13% on top and 21.6% at the bottom (the game has room for about 6%, and 4% of front thickness). The rack image is still 1.47 times the width of the tile row (about 1.08 is the room available). So C keeps its own drawn frame and rack. The `current-lab` captures now take the newest numbered asset folder on the Lab's branch automatically, so a render at the requested sizes is captured on the next run without a change here.

### C, round of Dec 14 evening (David's review of the Lab's 003, ChatGPT's board and two Grok angle studies)

- **Tiles.** Values sit in the lower-left corner. Each letter is drawn on its own and its ink is tested pixel by pixel against the value's corner; a letter that would come within 3% of the tile moves right a little, then shrinks. Letters are 64% of the tile; C engraves them about half again as deep, in a darker ink.
- **Bonus squares.** No printed labels in C. Each stone sits in a pocket carved into the jade (1 mm sloped wall, 0.75 mm floor) and carries a carved motif: DL turquoise mosaic (tesserae kept over the photo), TL obsidian with a square spiral, DW shell with a double diamond, TW spondylus with a stepped cross; the centre star is carved. Labels return with the "Show bonus labels" switch in the in-game Appearance panel or `?labels=1`; every square keeps its accessible name.
- **Squares stay free.** The engine reports the carved frame band's width; `test-appearance.py` asserts that all 225 squares lie inside it in A, B and C.
- **One object.** The rack is seated against the board's front edge: the move preview moves under the rack and the engine takes up the remaining gap with the rack's top margin. The board's front face is 3% of its width, to match the rack's front.
- **Tilt (open).** A real perspective tilt keeps touch exact (the browser maps taps through CSS transforms), but it shrinks the far rows: at 12° the top row's squares lose about 11% of their height and 4.5% of their width, and even 5° costs about 3% on top of C's 4.4%, past the 5% limit. Needs David's decision.
- Side-by-side with ChatGPT's reference and the Lab's 003: `/mnt/project-files/jade-review/c-vs-chatgpt-vs-lab003.jpg` (not in the repository; the references are external images supplied by David).
