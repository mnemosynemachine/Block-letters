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
