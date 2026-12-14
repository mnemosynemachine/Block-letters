# Board material prototypes (Black Marble test case)

Starting commit: `cf71a55a6e994354f3a84d2473969ab0086cc96d3f9157ba0eb71ccb6229c3ae` (main, v4.6.1 Beta).

Injected into the real app with `tools/capture-boards.cjs` (`INJECT=a.js,b.css`), so every concept is judged on the live game DOM at identical viewports.

| Concept | Files | Idea |
| --- | --- | --- |
| A · pre-baked atlas | `atlas.js` + `material.js` + `apply.js` + `apply.css` | Same shader, but baked once offline at a fixed 768 px and shipped as WebP (~61 KB per theme per size). |
| B · SVG filters + CSS | `svg-concept.js` + `svg-concept.css` | feTurbulence marble, feSpecularLighting grain, SVG pattern grid, CSS gradients for inlays and tiles. No JS rendering. |
| C · WebGL bake-once 2.5D | `material.js` + `apply.js` + `apply.css` | One fragment shader evaluates a height field (frame, rail, pockets, inlays), procedural material albedo, soft shadows, AO and a studio softbox reflection, once per theme and size. Output becomes a CSS background. Nothing animates. |
