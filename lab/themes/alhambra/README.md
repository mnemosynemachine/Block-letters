# Alhambra (Moorish) board · rendering lab

Status: complete first board, built on the approved Jade 005 pipeline. Not yet reviewed by David.

![iPad portrait](shots/ipad-portrait.jpg)

## Design (artistic choices over Grok kit 001)
| Part | Material / construction | Source |
| --- | --- | --- |
| Body, frame, rack | Ivory carved yeseria (gypsum stucco), waxed; its own relief as bump | Grok IMG_1087 |
| Frame band | Original star-and-cross strapwork (khatam) carved in stucco, the ground glazed cobalt so it shows through | `tools/girih.py` (procedural; Grok IMG_1093 was irregular and did not repeat cleanly) |
| Gilt fillet | Gilded mosaic lip around the field, on the rack ledge and backrest | Grok IMG_1092 |
| Field squares | Hand-cut multicolour zellige, desaturated so the cream tiles stay brightest | Grok IMG_1086, toned |
| TW | Madder-red zellige, carved 8-point star | IMG_1091 toned well down from orange |
| DW | Bottle-green zellige, carved diamond | IMG_1090 toned well down from bright green |
| TL | Cobalt zellige, carved octagon | IMG_1089 |
| DL | Gilded mosaic | IMG_1092 |
| Start (H8) | Cobalt square with a gilded 8-point star sunk flush into it | IMG_1095 height map |
| Corner blocks | Gilded stepped 8-point star on cobalt, gilt fillet round it | IMG_1094 height map |
| Rack | Same footprint as Jade 005's (registration unchanged). Strapwork band on the backrest, wave-and-palmette frieze on the ledge front, paired slender Nasrid columns with gilt astragals under stucco imposts topped with gilded stars | IMG_1096 height map; columns modelled (lathe), IMG_1097 too slender to read at 60° |
| Plinth | Dark cedar (procedural grain) | original |
| Tiles | Cream glaze, every tile engraved individually (Cinzel Black), cobalt enamel, value bottom-left | shared |

Every bonus is a full square of its own glaze (no discs, no text labels; legend + aria in the page).
Gold letters (the shared default for non-jade themes) were tried and rejected: they vanish on the gilded DL squares.

## Files
- `blender/scene.py`: self-contained fork of `lab/jade-001/blender/scene.py` at 194d99f (shared Jade/theme/Duet code kept), Alhambra selected with `--alhambra`. Forked rather than editing the shared file so parallel theme threads cannot conflict.
- `tools/prep_textures.py` (Grok kit → toned textures), `tools/girih.py` (strapwork height map), `tools/render_all.sh`, copies of `package4.py` and `shoot.cjs`.
- `textures/`, `web/` (page copy, assets in `web/assets-alhambra/` with `registration.json`), `shots/`.

## Run (from lab/themes/alhambra)
    python tools/prep_textures.py grok-001 textures && python tools/girih.py textures
    bash tools/render_all.sh /tmp/alh-final 1792 40
    python tools/package4.py /tmp/alh-final web/assets-alhambra
    (cd web && python -m http.server 8765) & node tools/shoot.cjs http://localhost:8765/index.html shots

## Measured (2026-12-15, cloud container, 4 CPU cores)
- Render: s4_front 63 s, s4_tiles 85 s, s4_rtiles 138 s, s4_scene 272 s (1792 px, 40 samples).
- Grid clearance check: 0 intrusions (corners and frame never enter the 225 squares).
- Package: board 1713×1185, rack 1713×370; 685 KB WebP 2x with all 27 letters; page 571 KB transferred.
- shoot.cjs: no console errors at 4 viewports; 2,025 tap probes, 0 mismatches, 0 element mismatches; drag Q → H9 lands on H9; ready 103–250 ms.

## Limitations / not done
- No Duet overhead export yet (the shared `duet_rack` pass is Jade-specific); the main lab thread integrates finished boards.
- Demo words on the page are still Jade's (JADE / CARVE / QUETZAL).
- Columns are mostly hidden by the imposts at 60°; they read as small turned shafts below the rack ends.
- Small dark dots at lattice crossings (inherited from Jade 005).
