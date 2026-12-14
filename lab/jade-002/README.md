# Rendering lab · Experiment 002 · Grok round-2 assets

Experiment 001 (`lab/jade-001/`) is unchanged and still reproducible. This
experiment uses the same pipeline, scene script and page, with Grok's 13 new
assets (sent by David on 2026-12-14) applied where they fit.

What changed from 001:

- **Carved frame from Grok's height map.** IMG_0871 now drives real displaced geometry: eight panels, two per side, each about 700 × 190 vertices. The procedural fret is no longer used. This tests the pipeline the spec recommends, *Grok height map → exact 3D footprint → render*, and it works: the frame now has Grok's carving at exact, registered dimensions.
- **Jade:** Grok's seamless jade (IMG_0877) supplies sharp fine detail, repeated every 5 cells. The earlier one-off swatch (IMG_0856) is blended over it (soft light) for large-scale colour drift, so the repeat isn't visible and the board stays luminous.
- **Inlays:** seamless turquoise (IMG_0876) on DL and mosaics, spondylus (IMG_0873) on TW, pearl mosaic (IMG_0874) on DW, black stone (IMG_0875, cropped to avoid its baked highlight) on TL.
- **Corners:** redesigned after IMG_0870 as a turquoise ring around a large mother-of-pearl disc.
- Registration, gameplay layers and page code are identical. The page now has a 001/002 switch (`?exp=001` or `#exp-001`).

Run: same as 001, adding
`--tex ../jade-002/textures/grok-002 --relief ../jade-002/textures/grok-002/meander-height.png`
to every `scene.py` call, then `tools/package.py /tmp/final2 web/assets-002`.

## Asset-by-asset verdict

| File | What it is | Used? | Problem to fix |
| --- | --- | --- | --- |
| IMG_0865, IMG_0867 | Rack end supports, front elevation | Reference only | **Checkerboard painted into the pixels** (JPEG, no alpha). The two ends are different designs. Lit renders, not height maps. |
| IMG_0866 | Rack backrest panel | Reference only | Checkerboard painted in. Lit render. |
| IMG_0868 | Blank tile | Not needed | Checkerboard painted in. No sidewall. The rendered tile replaces it. |
| IMG_0869 | L-shaped corner piece | Not used | Grey marble, off palette for Jade. Plan view on white. |
| IMG_0870 | Square medallion with turquoise ring and shell | Design reference (new corners) | Checkerboard painted in. |
| IMG_0871 | Meander band on black | **Used: frame carving** | A lit render, not a pure height map (stone grain and shading are baked in, so they become bumps). Has end caps, so it can't tile. 1792 × 1008 with the band only 1701 × 371. |
| IMG_0872 | Meander strip in colour | Not needed | Checkerboard painted in. IMG_0871 covers it. |
| IMG_0873 | Spondylus | **Used: TW** | Not seamless. Strong lit relief baked in. |
| IMG_0874 | Pearl mosaic | **Used: DW** | Not seamless. |
| IMG_0875 | Black stone | **Used: TL (cropped)** | Bright baked highlight top-left. Not seamless. |
| IMG_0876 | Turquoise | **Used** | Seamless. No fix needed. |
| IMG_0877 | Pale jade | **Used: detail layer** | Seamless. Flatter and greyer than IMG_0856, so it is blended with that one. |

How the checkerboard was confirmed: every "transparent" file is a JPEG, which
cannot store alpha. Sampling the corners shows the classic two-grey checker
pattern (values around 220 to 225 alternating with 235 to 255) painted into the RGB pixels.

## What Grok should fix (copy-ready)

1. **No fake transparency.** Image generators can't produce real alpha, so do not draw a checkerboard. Ask for objects *on a perfectly flat, uniform pure magenta (#FF00FF) background, no shadow, no gradient, no floor*. We key that out deterministically into true alpha.
2. **Height maps must be height, not lighting:**
   > Pure greyscale height map, NOT a rendered or lit image. White (#FFFFFF) = highest raised surface, black (#000000) = deepest cut, flat mid-tones only on slopes. No shading, no shadows, no ambient occlusion, no stone grain, no surface noise, no highlights. Crisp carved edges. Orthographic, perfectly straight. The band must tile seamlessly left-to-right with no end caps or borders at the left and right edges. Exactly 8192 × 1024 pixels, the band filling the full height.
3. **Textures:** keep doing what IMG_0876 and IMG_0877 did (seamless on all four edges). Add: *no highlights, no reflections, no directional lighting, no relief shading; evenly exposed edge to edge; 4096 × 4096.* That applies to IMG_0873, IMG_0874 and IMG_0875.
4. **Rack ends and backrest:** one end design, mirrored for left and right, delivered as (a) a greyscale height map of the front face and (b) a black-and-white silhouette of the outline, both orthographic, the same canvas size, on #FF00FF if any background is needed.
5. **Stay in the Jade palette** (pale seafoam jade, turquoise, shell, spondylus, obsidian). IMG_0869's grey marble belongs to another theme.
