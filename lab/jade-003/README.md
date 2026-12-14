# Rendering lab · Experiment 003 · Grok round-3 assets

Same pipeline, scene script and page as experiments 001 and 002, which are
unchanged. The page now cycles 001 → 002 → 003 (`?exp=` or `#exp-…`).

What changed from 002:

- **New rack (`--rack2`), modelled after IMG_0885 and IMG_0887.** A pierced fret backrest (the strokes are solid stone and the gaps are open, so the table shows through) between tall end posts with round caps, scroll relief and turquoise bosses. Slots, tile lean and ledge occlusion are unchanged, so registration and gameplay are unaffected.
- **Corner shell from IMG_0890.** The mother-of-pearl centre of Grok's flat-on medallion is now the shell texture. That medallion matches the corner design introduced in 002.
- **Frame carving: IMG_0871 kept, IMG_0891 tested and rejected for now.** 0891 has a bolder motif closer to the original concept, but it is a 6.7:1 strip with end caps. To avoid stretching it, the panel had to shrink to 12 of 14.2 units, leaving bare frame at both ends, and the median filter needed to remove the baked grain softened the carving (`shots/frame-0871-vs-0891.jpg`). A tileable 8:1 version of 0891 would replace 0871 directly.

Run: as 001, with
`--tex ../jade-003/textures/grok-003 --relief ../jade-003/textures/grok-003/meander-height-0871.png --rack2`
then `tools/package.py /tmp/final3 web/assets-003`.

## Asset-by-asset verdict (round 3)

| File | What it is | Used? | Problem to fix |
| --- | --- | --- | --- |
| IMG_0885, IMG_0887 | Rack backrest + end post | **Design reference for the new rack** | On white, not magenta. Lit renders. The two end posts are again different designs. |
| IMG_0886 | Pierced fret band | Reference | As a black-and-white silhouette it could become the exact pierced backrest. As a lit colour image it can't. |
| IMG_0888 | Blank tile | Not needed | White tile on white can't be cut out at all. |
| IMG_0889 | Grey stone corner block | Not used | Off palette again; 3/4 view. |
| IMG_0890 | Flat-on medallion | **Used: shell texture** | Good. Flat-on is exactly right. |
| IMG_0891 | New meander height map | Tested, not adopted yet | Still a lit render (grain, shading, cast shadow); end caps; 6.7:1 doesn't fit the 8:1 frame side. |
| IMG_0892 | Jade band in colour | Not needed | Lit render; the height map is the useful form. |
| IMG_0893 | Soft jade texture | Not used | Not seamless; too soft and flat compared with IMG_0877. |

Progress since round 2: the checkerboards are gone, and the flat-on views (0890, 0885) are much easier to use.

## Updated fix list for Grok

1. **Background: literally flat #FF00FF magenta.** White doesn't work, because pale jade and ivory tiles are nearly white and their soft shadows blend into it.
2. **Height maps as depth, not lighting:** *"a depth map like a Z-buffer: every surface at the same height has exactly the same grey; no light direction, no shadows, no stone grain."* Make it **tileable left to right with no end caps, 8192 × 1024 (8:1)**, which fits a frame side exactly. A tileable 0891 is the top request.
3. **Pierced band (0886) as a pure black-and-white silhouette**, white = stone and black = hole, tileable, 4096 × 512.
4. **One rack end post design**, front elevation, as a silhouette plus a depth map.
5. **Jade palette only.** The grey stone corner (0889) has come back twice.

## Round 4 (Grok's magenta batch, IMG_0894 to IMG_0905) and reviewer feedback

Final experiment 003 render flags (round 5 band; round 4 used `meander-tile-0903.png`): `--tex ../jade-003/textures/grok-003 --relief ../jade-003/textures/grok-003/meander-tile-0918.png --relief-tile --frame 1.5 --pockets --look2 --rack2`.

| File | Verdict |
| --- | --- |
| IMG_0903 meander band on black | **Used, and the best Grok asset so far.** Near-flat tops, uniform recess, repeats every 615 px (autocorrelation 0.95). One exact period is cropped and repeated along each side, so it is seamless by construction. A few broken strokes are visible. |
| IMG_0897 turquoise, IMG_0905 jade | Not used: only the top half is texture, and the bottom half is magenta. |
| IMG_0896 pearl mosaic | Not used: the grout is painted magenta. |
| IMG_0894 spondylus, IMG_0895 obsidian | Objects (a whole shell, a slab), not flat textures. |
| IMG_0898 silhouette vs IMG_0899 height map | Different designs (fret band position, capital), so they can't be paired. 0899 is still lit. |
| IMG_0900 tile, IMG_0902 medallion | Background is a darker pink, not #FF00FF. Not needed, since the tile is rendered and the medallion is modelled. |
| IMG_0901 corner piece | A lit render that mixes height and colour. |

Reviewer feedback folded in:

- **Frame 35% narrower** (`--frame 1.5`, was 2.3). The frame's share of the board's top area drops from 43% to 33%, and cells are about 9% larger on screen at the same board width.
- **Recessed gemstone inlays** (`--pockets`): bonus cells are now stone rims around a 1 mm-deep pocket, with the gemstone set below the surface and the pocket walls visible.
- **Deeper carving:** the displaced band is 0.26 u deep.
- **Contrast** (`--look2`): smaller, stronger key light, weaker fill and ambient, sparse emerald inclusions, rounder ivory tile bevels, darker recessed lettering.

## Round 5 (IMG_0907 to IMG_0923): the final 003 render

| File | Verdict |
| --- | --- |
| IMG_0918 meander band | **Used for the final frame.** Repeats every 226 px with autocorrelation 0.973, and is nearly binary (flat tops, flat floor). One period is cropped to `meander-tile-0918.png` and repeated. |
| IMG_0922 band | Not used: weaker periodicity (0.669). |
| IMG_0909 red jasper | **Used** for the triple-word stones (`spondylus.jpg`). |
| IMG_0910 obsidian | **Used** for the triple-letter stones (`black-stone.jpg`). |
| IMG_0912 pearl mosaic | **Used** for the double-word stones (`pearl-mosaic.jpg`), ivory grout. |
| IMG_0907, 0908, 0911 | Full-canvas textures that fill the frame correctly; kept as spares. |
| IMG_0915/0916, 0919/0920, 0923 rack post | Height maps and silhouettes still do not match exactly (0923 is closest). The post is still modelled. Next time ask for the height map only and derive the silhouette by thresholding it. |
| IMG_0921 corner block | Drawn in perspective, so it can't be used as a height map. |
| IMG_0914 inlay height map, IMG_0917 tile | Not needed: pockets and tiles are modelled. |

Final run: `scene.py <pass> /tmp/final5 --tex ../jade-003/textures/grok-003 --relief ../jade-003/textures/grok-003/meander-tile-0918.png --relief-tile --frame 1.5 --pockets --look2 --rack2`
(board 1792 px, 40 samples: 473 s; rack_back 90 s; inlays 17 s; rack_front 21 s), then `tools/package.py /tmp/final5 web/assets-003`.

Frame width check: with `FRAME` 1.5 the frame is 30% of the board's area (it was 41% at 2.3), a 35% narrower border.

### Measurements (Chromium headless, local server)

Hit-test: 2,025 of 2,025 probes land in the right cell; drag Q to H9 lands on H9; no console errors at iPad portrait, iPad landscape, phone or desktop.

Cold cache (CDP cache disabled, `encodedDataLength`, 13 requests each, HTML + JS + JSON included):

| Experiment | WebP 2x | AVIF 2x | WebP 1x tier |
| --- | --- | --- | --- |
| 001 | 273.7 KB | 164.6 KB | 123.5 KB |
| 002 | 311.8 KB | 189.2 KB | 135.8 KB |
| 003 | 322.1 KB | 180.3 KB | 144.5 KB |

003 WebP 2x, median of 5: ready 85 ms (181 ms at 4× CPU throttle), worst tap-to-place handler 2.7 ms (9.6 ms throttled), decoded images 16.8 MB, JS heap 2.5 MB.

### Known limitations

- The rack's pierced fret has an irregular stroke near its right end (visible in `shots/rack-occupied.png`).
- A few broken strokes remain in the carved band where Grok's source has them.
- Checked in Chromium only; WebKit/Safari is not available in the lab container.

### Next: separate frame and rack exports for the game

The game project will use these renders for its frame and rack. It needs them as separate transparent PNGs at one board square = 128 px, sized to its layout. Those exports will be added once its size note arrives. The pipeline already renders the frame and rack as separate passes, so this is a camera and resolution change, not a new scene. The same passes and flags carry over to future board themes (glass, wood, gemstone, Roman/gothic, metal): only the texture folder, relief map and material presets change.

## 003 update: engraved tiles and Grok's rack post (round 6)

- **Every tile is built in 3D.** A–Z and the blank are each modelled: the letter (Cinzel Black, SIL OFL, `fonts/`) and its value are boolean-cut 0.045 u into the porcelain and filled with dark enamel 0.012 u below the face, so the cut walls catch light. **Values sit bottom-left**, so Q's tail and J's descender never touch them. Passes `tileset` and `rack_tileset` render 27 board and 27 rack sprites (240 s for all 54). The page loads only the letters in play; a blank shows the blank sprite plus a live italic letter. Contact sheet: `shots/tiles-contact-sheet.jpg`.
- **Rack post from IMG_0925** (`--post`, file `textures/grok-006/rack-post-0925.png`): the silhouette is the height map thresholded, so outline and relief can't disagree; the plain shaft was shortened to fit the rack; the turquoise boss and domed finial are kept.
- **Not used:** IMG_0926 corner block (reads as a sunken bowl, sawtooth step edges); IMG_0927 jade (seams visible at the edges, 1408 px, not better than 0877).
- **Corner squares:** checked every bonus inlay against its cell at four viewports for 001–003: 0 px overflow.
- Measured: 2,025 of 2,025 hit probes, no console errors; cold cache 395 KB WebP 2x (28 requests), 220 KB AVIF, 179 KB 1x tier.
