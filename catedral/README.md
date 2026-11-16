# Catedral

Stylized architectural miniature of the Catedral de Riobamba (Colonial / Baroque-Renaissance stone facade), built from a Project-attached front photograph and an aerial photograph (roof reference). Blender + Unity/real-time ready. Church only: no ground, sky, plaza, people or vehicles.

## Files

| File | Description |
| --- | --- |
| `catedral.blend` | Blender source (hierarchy, packed textures, render rig lights + preview camera) |
| `catedral.glb` | glTF binary for Unity / real-time (Y-up, no cameras/lights, embedded textures) |
| `catedral-front.png` | Front orthographic render |
| `catedral-side.png` | Side orthographic render |
| `catedral-back.png` | Rear orthographic render |
| `catedral-perspective.png` | Three-quarter (isometric-style) render |
| `references/catedral-front-reference.png` | Project-attached front facade photo |
| `references/catedral-front-vs-reference.png` | Reference photo next to the model's front render |
| `references/catedral-aerial-reference.png` | Aerial photo used for the single roof (terracotta tile, louvered vents) |
| `source/` | Blender Python build scripts (`make_catedral.py` is the entry point) |

## Technical summary

- 27 meshes (one per module x material), 22,888 triangles, 9 materials, identity transforms
- Hierarchy: `CHURCH_ROOT` > `MODULE_FACADE / TOWER_W / TOWER_E / TOWER_C / PLATFORM / NAVE / ROOF` > `MODULE__Material` meshes
- Materials: `M_Ashlar_Stone`, `M_Carved_Relief`, `M_Brick_Terracotta`, `M_White_Dome`, `M_Wood_Door`, `M_Bronze_Dark`, `M_Glass_Dark`, `M_Roof_Tile`, `M_Dark_Stone` (3 procedural textures: ashlar, brick, roof tile)
- Scale: 1 unit = 1 m; facade 26 m wide, 28.5 m to cross tip, 44.5 m long
- Rebuild: `blender -b --python source/make_catedral.py` (env `CAT_OUT`, `CAT_VIEWS=front,side,back,persp,save`, `CAT_HI=1`)

## Modeled from the photograph (front)

Ashlar base and stepped semicircular entrance platform, arched double wooden door with radial fanlight and voussoir arch, two arched side windows with carved frames, central round window, two clock-relief panels, oval carved medallions, frieze/baluster entablature, pilaster rhythm, curved scroll gables with finials, three-tier bell-tower arrangement (brick towers with stone piers, bells, statue niche with bronze statue, white domes with pinnacles and lanterns, cross).

## Inferred (not visible in the front photograph)

Everything behind the facade plane. The church sits between unrelated buildings, so the side and rear are plain, flat ashlar walls with no openings or ornament (one solid closed volume, 25 m wide, 10.4 m high). Above it is a single continuous hipped roof of terracotta tile (about 20 degree pitch, small eave overhang, ridge cap, two louvered roof vents on the west slope as seen in the aerial photo). The roof is kept low enough to sit entirely behind the facade gables and tower bases, so the front view is unchanged.
