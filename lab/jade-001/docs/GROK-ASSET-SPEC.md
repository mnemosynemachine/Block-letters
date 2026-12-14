# Production asset specification for Grok · Mesoamerican Jade

Rendering lab experiment 001. Written for the image-generation agent (Grok)
and for whoever runs the Blender pipeline in `lab/jade-001/blender/`.

## The central finding

Generated images alone cannot meet the registration requirements of a playable
board. They are excellent at materials and ornament and unreliable at geometry:
grids drift, cell counts are wrong, corners are not where they need to be, tile
sidewalls change from one tile to the next, and alpha is rarely clean. Correcting
that after the fact (homography warps, manual masking) is fragile and must be
redone for every new image.

So the experiment splits the work by what each tool is good at:

| Component | Must be mathematically exact? | Produced by |
| --- | --- | --- |
| 15×15 grid, cell pitch, playable-surface corners | **Yes** (to ±0.5 px) | 3D geometry (Blender), exported as `registration.json` |
| Camera projection, tilt, ortho scale | **Yes** | 3D camera, fixed in `scene.py` |
| Tile sprite, face quad, sidewall, contact shadow | **Yes** (identical for every cell) | One Cycles render of one tile, reused 225× |
| Rack slots, tile anchors, ledge occlusion line | **Yes** | 3D geometry, three render layers |
| Bonus inlay pockets (size, position) | **Yes** | 3D geometry |
| Board silhouette, frame width, corner block footprint | **Yes** (must stay inside the registered outline) | 3D geometry |
| Jade colour, clouding, veils, inclusions | No: artistic | **Grok texture** → Blender image texture |
| Carved relief motifs (frets, corner medallions, rack ends) | No: artistic within a fixed footprint | **Grok height map** → Blender displacement |
| Turquoise, shell, spondylus, obsidian surfaces | No: artistic | **Grok texture** |
| Studio lighting mood, backdrop | No: art direction | Grok concept + Blender lights |
| Typography on tiles | Live text, not an image | CSS (font licence needed) |

Grok's most valuable output is therefore **seamless material textures and
greyscale relief height maps at fixed footprints**, not finished board
pictures. Everything Grok makes is applied to geometry that already has exact
dimensions, so Grok never has to hit a pixel coordinate.

## What the nine component images David sent on 2026-12-14 can do

| Image | Usable as | Notes |
| --- | --- | --- |
| Pale jade swatch (IMG_0856) | **Used**: board, frame and rack albedo | Excellent colour and depth. Not seamless, so it is mapped once across the whole board (1408 px over about 410 mm). Mirror-tiling it produced obvious kaleidoscope seams. |
| Turquoise swatch (IMG_0860) | **Used**: DL mosaic, corner and rack mosaics | Swatch border cropped off (16 to 92%). |
| Mother-of-pearl swatch (IMG_0859) | **Used**: corner bosses | Inner field cropped (15 to 87%). |
| Black stone swatch (IMG_0858) | **Used**: TL obsidian inlay | Inner field cropped (23 to 77%). |
| Travertine + green marble (IMG_0857) | Not used | A different palette; useful for another theme. |
| Blank porcelain tile (IMG_0862), "A 1" tile (IMG_0861) | Art reference for tile proportions, edge radius and engraving depth | Top-down with a soft drop shadow, but not at our 20° camera, without a sidewall, and the "A" is baked in. The rendered tile sprite replaces them. |
| Empty carved board (IMG_0864) | Art reference | 3/4 perspective: no square playing surface to register a grid against. |
| Empty rack (IMG_0863) | Art reference (the best rack design so far) | 3/4 perspective; its stepped ends and low fret band should be modelled next. |

What would make the next round directly usable: the same swatches at 4096 px,
**seamless**, and the relief height maps below.

## Fixed geometry (already implemented; for reference in prompts)

Units: 1 u = one cell pitch = 20 mm on the physical product.

| Item | Value |
| --- | --- |
| Playing surface | 15 × 15 u (300 × 300 mm), 225 individually set jade cells of 0.96 u with 0.04 u incised joints |
| Lip between grid and frame | 0.16 u |
| Carved frame width | 2.30 u (46 mm), top 0.34 u above the playing surface |
| Outer board | 19.92 × 19.92 u (≈ 398 mm square) |
| Corner blocks | 2.70 u square, raised to 0.74 u with a turquoise mosaic ring and a shell boss |
| Board thickness | 1.79 u from frame top to plinth underside (≈ 36 mm), plinth 0.12 u proud |
| Tile | 0.92 u square (18.4 mm), 0.24 u thick (4.8 mm), 0.045 u rounded edges |
| Bonus inlay pocket | 0.80 u square centred in the cell |
| Rack | 7 slots at 1.08 u pitch; base 0.30 u high; backrest to 1.98 u; ledge to 0.50 u; stepped end supports 1.05 u wide, 2.25 u tall; tiles lean back 14° |

## Cameras

| View | Projection | Orientation | Why |
| --- | --- | --- | --- |
| Board (recommended) | **Orthographic**, tilted **20°** from straight down, looking north | Light key upper-left (north-west), 14 u soft box; broad overhead sheen box behind; cool fill from front-right | Shows the front sidewall and the south faces of every relief (real thickness) while every cell stays the same size. The map from board to screen is affine, so one tile sprite fits all 225 cells and hit-testing is exact. |
| Board (comparison) | Orthographic, 0° | same lights | Flat; loses all thickness. |
| Board (comparison) | Perspective 85 mm, 20° tilt | same lights | Looks more photographic, but cells shrink toward the back (about 4% at this lens), so each row needs its own tile sprite size and the grid needs a homography. The page supports the maths, but it is not worth the cost. |
| Rack | Orthographic, camera **24° above the horizon**, looking at the rack front | Same key; extra soft frontal key so vertical porcelain faces read ivory | Shows base, backrest, end supports and ledge thickness; tile faces are nearly frontal (letters legible), ledge occludes the tile bottoms. |

Pixel coordinates for the current renders are in `web/assets/registration.json`
(all in 2× asset pixels). From the committed render (board canvas 1737 × 1703):

| Point | x, y (px) |
| --- | --- |
| Playing surface top-left (A1 outer corner) | 226.465, 216.314 |
| Top-right (O1) | 1475.535, 216.314 |
| Bottom-right (O15) | 1475.535, 1390.056 |
| Bottom-left (A15) | 226.465, 1390.056 |
| Cell pitch | 83.271 × 78.249 |
| Tile sprite | 106 × 106, top-left at cell corner + (-7.36, -12.06) |
| Rack canvas | 1586 × 461; slot 1 tile origin [313.007, 321.993]; slot pitch 157.67; ledge top y = 315.509 |

If Grok is ever asked for a whole-board image again, these are the targets it
would have to hit to the pixel. In practice it cannot, which is why the board is
rendered instead.

## Assets to request from Grok

All textures: **sRGB, 8-bit PNG, no lighting, no shadows, no perspective, no
grid, no lettering, no frame, perfectly flat and evenly lit, seamless (tileable
in both directions) unless stated.** Height maps: **16-bit greyscale PNG,
linear, white = raised, black = deepest cut, no shading.** We convert to WebP/AVIF
ourselves; Grok should not compress.

### 1. Jade albedo, seamless, 4096 × 4096

> A perfectly flat, evenly lit, orthographic photograph-style texture of polished pale seafoam jadeite stone, seamless and tileable on all four edges. Soft milky-green body (around #A8CDBB) with luminous paler clouds (#CFE5DA), slow drifting veils of deeper jade green (#5E8F7A), and scattered fine natural mineral inclusions: tiny dark green specks and a few small white crystalline flecks. No highlights, no reflections, no shadows, no vignetting, no grid, no carving, no text, no border. Uniform exposure from corner to corner. Square 4096 × 4096 pixels.

### 2. Jade roughness variation, seamless, 2048 × 2048 (greyscale)

> A seamless tileable greyscale map for a polished stone surface: mostly mid-dark grey (polished) with subtle lighter wandering patches and faint fine scratches where the polish is slightly duller. No shapes, no text, no lighting. 2048 × 2048, greyscale only.

### 3. Turquoise with matrix, seamless, 2048 × 2048

> Flat, evenly lit, seamless tileable texture of natural Mesoamerican turquoise: bright robin's-egg to green-blue stone (#3AA6A0 to #6CC7BE) with a fine spiderweb matrix of thin brown and near-black veins. No highlights or shadows, no perspective, no tile grid, no text. 2048 × 2048.

### 4. Mother-of-pearl / shell, seamless, 2048 × 2048

> Flat, evenly lit, seamless tileable texture of polished mother-of-pearl shell inlay: creamy white base with soft overlapping lamellar bands, faint rose and silver-green iridescent tints, a few natural growth lines. No highlights, no shadows, no perspective, no text. 2048 × 2048.

### 5. Spondylus (red thorny-oyster shell), seamless, 2048 × 2048

> Flat, evenly lit, seamless tileable texture of polished spondylus shell: warm coral red to orange (#B5462A to #D9784A) with soft lighter banding and tiny cream flecks. No highlights, no shadows, no perspective, no text. 2048 × 2048.

### 6. Frame relief band height map, 8192 × 1024, tileable horizontally

> A greyscale height map (white = raised carving, black = background cut) for a continuous carved stone border band in an original Mesoamerican step-fret (xicalcoliuhqui) style: interlocking stepped spirals between two raised border lines, crisp architectural geometry, slightly softened edges as if hand-carved in jade. Pure orthographic, no lighting, no shading, no perspective, no texture noise. The pattern must repeat seamlessly left-to-right. Exactly 8192 × 1024 pixels; the two border lines run the full width at 8% and 92% of the height.

### 7. Corner medallion height map, 2048 × 2048

> A greyscale height map (white = highest, black = lowest) for a square carved jade corner block in an original Mesoamerican architectural style: three stepped concentric square tiers, a ring of stepped-fret ornament on the outer tier, and a flat circular recess 20% of the width at the exact centre (left flat for a separate shell inlay). Symmetric in all four quadrants. Orthographic, no lighting, no shading, no text. 2048 × 2048.

### 8. Rack end-support relief height map, 1024 × 2048 (portrait)

> A greyscale height map for the front face of a sculptural stepped end support of a jade tile rack, original Mesoamerican style: a stepped pyramid silhouette top, a raised square spiral glyph in the middle third, a band of small square mosaic recesses at the bottom (recesses left flat black). Orthographic, no lighting, no shading. 1024 × 2048.

### Not to request from Grok (and why)

- **Finished board images for gameplay.** They cannot be registered reliably. Keep using them as art-direction targets.
- **Individual letter tiles with letters.** Letters, values and blanks are live text so they stay sharp, accessible and correct.
- **Bonus-square art with labels or positions.** Positions are canonical game data.

## Delivery and runtime formats

| Asset (2× tier) | Size | Format |
| --- | --- | --- |
| Board (full construction) | 1737 × 1703 px (rendered at 1792 wide, cropped) | WebP q86 (Safari 14+) and AVIF (Safari 16+) |
| Tile sprite (with contact shadow, true alpha) | 106 × 106 px | WebP / AVIF |
| Bonus inlays (5 crops) | about 66 × 62 px | WebP / AVIF, opaque |
| Rack back / front ledge (shared canvas) | 1586 × 461 px | WebP / AVIF, true alpha |
| Rack tile sprite | 172 × 159 px | WebP / AVIF |

A 1× tier at half size is generated for small screens. Colour pipeline: Cycles
scene-linear → AgX (Medium High Contrast) → sRGB 8-bit; textures supplied by
Grok are tagged sRGB, height maps Non-Color.
