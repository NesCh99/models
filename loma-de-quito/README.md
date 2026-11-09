# Loma de Quito

Stylized Neoclassical / Baroque / Romanesque church based on Loma de Quito (Riobamba).
Not Gothic — rounded arches, classical columns, ashlar stone, white clock tower + rear dome.

## Files

| File | Description |
| --- | --- |
| `loma-de-quito.blend` | Blender source |
| `loma-de-quito.glb` | glTF binary for Unity / real-time (Y-up, no cameras/lights) |
| `loma-de-quito-front.png` | Front orthographic render |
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

## Notes

- Clean hierarchy: `CHURCH_ROOT` → module empties → joined material batches
- Materials: ashlar stone, dark stone, white plaster, trim, wood, glass, dark dome, metal
- No ground / streets / environment geometry
- Budget: 21 meshes, ~9k tris, 8 materials (well under 150 / 25–40k target)
