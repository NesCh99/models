# Parque Sucre

Park interior only. The curb is the outer boundary: no streets, surrounding buildings, people, or vehicles.

Blender is Z-up, meters, with north as +Y, matching the top of the aerial photo. The block is 71 m from curb to curb (about 101 m from corner to corner). The fountain sculpture is massing: octagon, three steps, bowl, rock, Neptune, sea-horses, and four rim figures, without faces, hands, or a sculpted trident hand.

`parque-sucre.glb` is Y-up, cameras and lights omitted, checker texture embedded. Ground is Z = 0 before export.

Rebuild:

```bash
blender -b --factory-startup -P parque-sucre/source/make_parque_sucre.py
```

The script writes the blend, GLB, and the plan, perspective, and fountain renders into the project media store. Copy those five files back into this folder after a rebuild.
