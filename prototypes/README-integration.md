# Mesoamerican Jade A1 — Corrected Integration

Latest HTML: `mesoamerican-jade-a1.html`

## Fixes applied
- Frame assembled from perimeter sections + four corner pieces (no stretching across surface)
- Playing surface uses dedicated jade texture
- Tiles sized relative to board (`--tile` based on board size)
- Drag-and-drop: `pointer-events: none` on dragging tile so `elementFromPoint` works
- Distinct visual styles for DL / TL / DW / TW
- Standard Scrabble bonus layout
- Proper viewport and touch handling

## Required assets (place next to HTML)
- jade-surface.jpg
- jade-frame.jpg
- jade-corner.jpg
- tile-face.jpg

These are the latest generated orthographic assets. True alpha-channel PNGs are limited by the current generation pipeline (JPEGs); the assembly still demonstrates correct geometric integration.

Commit continues on grok/board-prototype only.
