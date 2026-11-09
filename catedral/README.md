# Catedral

Stylized architectural miniature of the Catedral de Riobamba (Colonial / Baroque-Renaissance stone facade), built from a single Project-attached front photograph. Blender + Unity/real-time ready. Church only: no ground, sky, plaza, people or vehicles.

## Files

| File | Description |
| --- | --- |
| `catedral.blend` | Blender source (hierarchy, packed textures, render rig lights + preview camera) |
| `catedral.glb` | glTF binary for Unity / real-time (Y-up, no cameras/lights, embedded textures) |
| `catedral-front.png` | Front orthographic render |
| `catedral-side.png` | Side orthographic render |
| `catedral-back.png` | Rear orthographic render |
| `catedral-perspective.png` | Three-quarter (isometric-style) render |
| `references/catedral-front-reference.png` | The only reference used: Project-attached front facade photo |
| `references/catedral-front-vs-reference.png` | Reference photo next to the model's front render |
| `source/` | Blender Python build scripts (`make_catedral.py` is the entry point) |

## Technical summary

- 33 meshes (one per module x material), 35,661 triangles, 9 materials, identity transforms
- Hierarchy: `CHURCH_ROOT` > `MODULE_FACADE / TOWER_W / TOWER_E / TOWER_C / PLATFORM / NAVE / ROOF / SANCTUARY` > `MODULE__Material` meshes
- Materials: `M_Ashlar_Stone`, `M_Carved_Relief`, `M_Brick_Terracotta`, `M_White_Dome`, `M_Wood_Door`, `M_Bronze_Dark`, `M_Glass_Dark`, `M_Roof_Tile`, `M_Dark_Stone` (3 procedural textures: ashlar, brick, roof tile)
- Scale: 1 unit = 1 m; facade 26 m wide, 28.5 m to cross tip, ~49 m long
- Rebuild: `blender -b --python source/make_catedral.py` (env `CAT_OUT`, `CAT_VIEWS=front,side,back,persp,save`, `CAT_HI=1`)

## Modeled from the photograph (front)

Ashlar base and stepped semicircular entrance platform, arched double wooden door with radial fanlight and voussoir arch, two arched side windows with carved frames, central round window, two clock-relief panels, oval carved medallions, frieze/baluster entablature, pilaster rhythm, curved scroll gables with finials, three-tier bell-tower arrangement (brick towers with stone piers, bells, statue niche with bronze statue, white domes with pinnacles and lanterns, cross).

## Inferred (not visible in the photograph)

Everything behind the facade plane: three-aisle nave (nave + two aisles), tiled gable/lean-to roofs, side walls with arched windows, pilaster/buttress rhythm, side portals, clerestory, flat-ended presbytery with rear wall, small sanctuary dome, facade side/back faces, tower backs and sides, roof ridge crosses. No transept was added so the front silhouette is not contradicted.
