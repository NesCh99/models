# Municipio Riobamba

Stylized architectural reconstruction from the five supplied photographs. The straight front has 10 bays (2 + 6 + 2); the exposed left wall has 16 (4 + 2 + 8 + 2, read rear to front). The ground-floor arcade uses cut masonry openings, deep door reveals and a corner return, not a flat facade texture. The rear and right elevations are intentionally plain, solid party walls.

| Asset | Use |
| --- | --- |
| `municipio-riobamba.blend` | Editable Blender scene, metric units, model and presentation collections, packed materials |
| `municipio-riobamba.glb` | Self-contained static glTF 2.0 for Unity: one root, Y-up, embedded textures, no rig, lights or cameras |
| `municipio-riobamba-{front,side,back,perspective}.png` | Transparent renders: street-facing front, exposed left, rear and elevated three-quarter |
| `references/` | Five original attachment files, unmodified |

`front-elevation-{a,b}.png` and `left-elevation-{a,b}.png` were cross-checked to square up the panorama distortion and resolve the bay counts and trim. `nadir-aerial.jpg` was used for the interlocking tiled hips, ridgelines and two rectangular court openings. The adjacent corrugated roofs, street fittings and surroundings were excluded.

The footprint is approximately 35.1 × 33.65 m at the exterior walls; dimensions, roof heights, the partly obscured rear junction, and the smaller crest details are inferred, not surveyed. The courts remain open down through the building slab; unpictured interiors and openings on the party walls are not invented. The crest is a stylized relief drawn from the frontal reference, not an official vector emblem.

## Rebuild and validate

Run from this directory with Blender 5.2 (using its bundled Python and NumPy):

```sh
blender -b --python-exit-code 1 --python source/build_municipio.py -- --out .
blender -b --python-exit-code 1 --python source/validate_municipio.py -- --out .
```

The builder creates all geometry and repeatable PBR maps without external dependencies or image downloads. The validator checks the binary container, embedded and packed maps, re-imports the GLB in a fresh Blender scene, and tests the front arches, upper bays, corner opening, roof, courtyard voids and both plain wall planes. It prints geometry counts and SHA-256 checksums. The included renders are authored in Blender; an in-project Unity run is not part of this verification.
