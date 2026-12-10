# Fairy avatar

A static, fully three-dimensional chibi fairy. The editable Blender scene separates the character from the studio lights, backdrop, cameras, haze and exterior sparkles. The GLB contains only the character: four textured wings, sculpted hair and face, a jeweled circlet, a lined woven cape, expressive hands and a continuous hovering torso and curled tail.

| File | Purpose |
|---|---|
| `fairy-avatar.blend` | Editable sculpture, packed artwork, and portrait cameras |
| `fairy-avatar.glb` | Self-contained glTF 2.0 runtime asset; +Y up, +Z front |
| `fairy-avatar-{front,perspective,back}.png` | Final studio views |

The GLB uses standard PBR materials, embedded PNGs, double-sided alpha-blended wing membranes and emissive details. Enable bloom in the destination renderer to reproduce the Blender previews’ halos; the GLB does not contain a post-processing effect, lights, dust, ground, rig, or animation. Alpha-blended wings are separate meshes to make them independently sortable; overlap can still vary by renderer.

## Rebuild and validate

Run with Blender 5.2 in this folder:

```sh
blender -b --python-exit-code 1 --python source/build_fairy.py -- --output-dir .
blender -b --python-exit-code 1 --python source/validate_fairy.py -- .
blender -b --python-exit-code 1 --python source/inspect_fairy_face.py -- fairy-avatar.blend
```

For quick iteration, use `--draft --output-dir /path/to/scratch`. Add `--inspect-side` for an orthographic side inspection. After editing the Blender file, use `--reexport` to regenerate the optimized GLB without changing the editable mesh. The validator can render a fresh import in the studio scene with `--roundtrip-front /path/to/preview.png`.

The face check measures actual mirrored vertices, pupil centers, and the painted cheeks across the cranium's midline. Add `--render /path/to/neutral-face.png` for a level, straight-on orthographic close-up under centered lighting. The hair, crown, cape, and pose are intentionally asymmetric.

The geometry, texture artwork and studio setup are generated from the Python source. The original concept attachment is neither distributed nor embedded.
