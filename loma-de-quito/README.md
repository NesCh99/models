# Loma de Quito

Stylized Neoclassical / Baroque / Romanesque church based on Loma de Quito (Riobamba).
Not Gothic — rounded arches, classical columns, ashlar stone, white clock tower + rear dome.

## Files

| File | Description |
| --- | --- |
| `loma-de-quito.blend` | Blender source |
| `loma-de-quito.glb` | glTF binary for Unity / real-time (Y-up, no cameras/lights) |
| `loma-de-quito-front.png` | Low-angle front render (~2 m camera height) |
| `loma-de-quito-side.png` | Right-side orthographic render |
| `loma-de-quito-back.png` | Back orthographic render |
| `loma-de-quito-perspective.png` | Perspective render |
| `references/` | Project-attached photo references only |

## References

| File | Description |
| --- | --- |
| `references/front.png` | Front facade |
| `references/right-side.png` | Right elevation |
| `references/back.png` | Rear (church only; ignore perimeter wall / Calle Junín / utilities) |
| `references/aerial-front-right.png` | Front-right drone view: dual roofs and both domes |

## Notes

- Clean hierarchy: `LOMA_DE_QUITO_ROOT` → architectural collections → joined material batches
- Reversible `V3_Details` layer for additional ornament
- Dual-layered terracotta roof using the same stylized tile map as Catedral (`M_Roof_Tile` / `roof_tile.png`)
- Square white clock tower and octagonal rear drum, both with white ribbed domes
- Detailed straight right elevation; intentionally flat left wall
- Eight packed PBR materials with albedo, tangent normal, and roughness maps
- Detailed door panels/fanlight, dentils, window colonnettes, roof caps, drainage, balustrade, dome vents, and lantern trim
- No ground / streets / environment geometry
- Budget: 33 meshes, 37,498 tris, 8 materials
