# models

3D models for personal / project use. Each building keeps its original folder (Blender source, reference renders, photos). Android-ready binaries live under `mobile-assets/`.

| Model | Path | Notes |
| --- | --- | --- |
| Concepción | [`concepcion/`](./concepcion) | Gothic Revival church (Iglesia de la Concepción). Source is the `.blend`; there is no Python generator. |
| Loma de Quito | [`loma-de-quito/`](./loma-de-quito) | Neoclassical/Baroque church. Source is the `.blend`; there is no Python generator. |
| Catedral | [`catedral/`](./catedral) | Colonial / Baroque-Renaissance cathedral. Rebuilt by `catedral/source/make_catedral.py`. |
| Municipio | [`municipio-riobamba/`](./municipio-riobamba) | Municipal building. Rebuilt by `municipio-riobamba/source/build_municipio.py`. `municipio-riobamba.glb` is the glTF already exported for the catalog. |
| Parque Sucre | [`parque-sucre/`](./parque-sucre) | Park interior, Riobamba. North is +Y. Rebuilt by `parque-sucre/source/make_parque_sucre.py`. |
| Fairy avatar | [`fairy-avatar/`](./fairy-avatar) | Static chibi fairy. Source is `fairy-avatar/source/build_fairy.py`. `fairy-avatar.glb` is the glTF already exported for the catalog. |

## Mobile assets

`mobile-assets/` is a glTF binary catalog for mid-range Android (Unity + glTFast later). Units are meters, the up axis is Y, and the facade faces +Z. Textures are embedded. Cameras and lights are not included. `extensionsUsed` is empty or `KHR_texture_transform` only (supported by glTFast). Draco is not used.

```
mobile-assets/
  catalog.json
  models/
    catedral/model.glb
    catedral/preview.jpg
    concepcion/model.glb
    concepcion/preview.jpg
    loma-de-quito/model.glb
    loma-de-quito/preview.jpg
    municipio-riobamba/model.glb
    municipio-riobamba/preview.jpg
    parque-sucre/model.glb
    parque-sucre/preview.jpg
    fairy-avatar/model.glb
    fairy-avatar/preview.jpg
```

`catalog.json` (version 1) is generated from the files. Per model it records id, name, description, paths, version, byte size, sha256, the measured axis-aligned bounding box (`dimensions` and `bounds`, meters), triangle and mesh counts, materials, and embedded texture resolutions. Do not hand-edit those measured fields.

## Regenerate

Requires Blender 5.2 (the `.blend` files are 5.2; the scripts use `bpy` and Blender's bundled NumPy). Headless EEVEE preview renders need a Vulkan device. Without a GPU, install `mesa-vulkan-drivers` and point Blender at lavapipe.

From the repository root:

```bash
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json   # only if there is no GPU
blender -b --gpu-backend vulkan --python tools/build_mobile_assets.py
```

What the script does:

1. **Catedral.** Runs `catedral/source/make_catedral.py` with `CAT_VIEWS=save` (geometry, packed textures, `.blend` and `.glb`). It does not overwrite `catedral/catedral.blend` or the reference PNGs. Optional full renders of that source, written only if you set the output directory yourself:

   ```bash
   CAT_OUT=/tmp/catedral CAT_VIEWS=front,side,back,persp,save blender -b --python catedral/source/make_catedral.py
   ```

   `CAT_HI=1` raises sample count and resolution. `CAT_TEX` overrides the generated texture directory (default `catedral/source/textures/`, gitignored).

2. **Concepción and Loma de Quito.** Opens each `.blend` and exports glTF binary with the same settings as the Catedral script: `GLB`, Y-up, modifiers applied, cameras and lights omitted, textures embedded. Nothing in those two folders is a Python generator; do not invent one.

3. **Municipio de Riobamba.** Copies `municipio-riobamba/municipio-riobamba.glb`. That file is already glTF 2.0, Y-up, in meters, with the base on Y=0, the facade toward +Z, and textures embedded. The script does not rebuild it.

4. **Parque Sucre.** Copies `parque-sucre/parque-sucre.glb` when that publishable file is present. Same mobile rules as the Municipio file.

5. **Fairy avatar.** Copies `fairy-avatar/fairy-avatar.glb` into the catalog build. That file is already glTF 2.0, Y-up, in meters, with the front toward +Z and textures embedded. The script scales it uniformly about the origin until its Y extent is 1.7 m, a human guide beside the churches, then shifts the root translations until the lowest vertex is on Y=0. Proportions and facing stay as published. It also removes `KHR_materials_clearcoat` and `KHR_materials_emissive_strength`, which glTFast does not accept; base color, emissive textures, alpha and the binary buffer stay as published. Nothing under `fairy-avatar/` is rewritten.

6. Imports every GLB, checks that materials and packed textures come back, renders `preview.jpg` (1280×800 JPEG of that GLB), and rewrites `catalog.json` from the bytes on disk (size, sha256, bounding box). The script exits non-zero if a file is empty, an image is external, the model does not sit on Y=0, or a preview is cropped or blank.

## Add a model

1. Create `<id>/` with a Blender 5.2 file in meters (`scene.unit_settings.scale_length = 1`), Z-up, the base on Z=0, and the facade toward -Y. Pack textures into the file. Keep the real building only: no ground, sky, or street.
2. If the model is procedural, put the Blender Python entry point in `<id>/source/` and teach `tools/build_mobile_assets.py` to run it. Otherwise the `.blend` is the source.
3. Add an entry to `MODELS` in `tools/build_mobile_assets.py` (`id`, `name`, `description`, `source_blend`, `generator` or `null`, `cam_offset`). If the folder already contains the publishable glTF, also set `published_glb` to that path so the script copies those bytes.
4. Re-run the script above. Commit `mobile-assets/` only after the script prints `VALID`.
