"""Reopen the authored Blender file and independently re-import its embedded GLB."""

import json
import math
import struct
import sys
from pathlib import Path

import bpy


THUMBNAILS = {"plan": (1500, 1500), "perspective": (1600, 1300), "fountain": (1600, 1100)}
PREFIX = "parque-sucre"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def glb_json(path):
    with path.open("rb") as handle:
        header = handle.read(12)
        magic, version, length = struct.unpack("<4sII", header)
        require(magic == b"glTF" and version == 2 and length == path.stat().st_size, "invalid GLB 2.0 header")
        n, kind = struct.unpack("<I4s", handle.read(8))
        require(kind == b"JSON", "invalid first GLB chunk")
        data = json.loads(handle.read(n))
        n, kind = struct.unpack("<I4s", handle.read(8))
        require(kind == b"BIN\0" and handle.tell()+n == length, "invalid GLB BIN chunk")
    require(len(data.get("buffers", [])) == 1 and not data["buffers"][0].get("uri"),
            "GLB does not have a single embedded binary buffer")
    require(data.get("images") and all("bufferView" in i and not i.get("uri") for i in data["images"]),
            "park textures must be present and embedded")
    require(not data.get("cameras"), "preview cameras must not be exported")
    require(not set(data.get("extensionsUsed", []))-{"KHR_texture_transform"}, "non-catalog GLB extension")
    require(not data.get("animations") and not data.get("skins"), "unexpected animated content")
    return data


def scene_geometry(validate=False):
    lo, hi = [math.inf]*3, [-math.inf]*3
    names = set()
    triangles = 0
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        names.add(obj.name)
        obj_eval = obj.evaluated_get(graph)
        mesh = obj_eval.data
        if validate:
            require(len(mesh.vertices)>0 and len(mesh.polygons)>0, f"empty mesh: {obj.name}")
            require(not obj.data.validate(verbose=False), f"invalid source mesh: {obj.name}")
        mesh.calc_loop_triangles()
        triangles += len(mesh.loop_triangles)
        for vert in mesh.vertices:
            co = obj_eval.matrix_world @ vert.co
            for i, p in enumerate(co):
                require(math.isfinite(p), f"nonfinite position: {obj.name}")
                lo[i] = min(lo[i],p)
                hi[i] = max(hi[i],p)
    return lo,hi,triangles,names


def png_check(path, dims):
    with path.open("rb") as f:
        header = f.read(24)
    require(header[:8]==b'\x89PNG\r\n\x1a\n' and header[12:16]==b'IHDR', f"not PNG: {path.name}")
    require(struct.unpack(">II", header[16:24])==dims, f"unexpected render dimensions: {path.name}")
    image = bpy.data.images.load(str(path))
    try:
        w,h = image.size
        pixels = image.pixels[:]
        sample = [sum(pixels[(y*w+x)*4:(y*w+x)*4+3])/3
                  for y in range(0,h,19) for x in range(0,w,19)]
        mean = sum(sample)/len(sample)
        require(.06<mean<.93 and max(sample)-min(sample)>.2, f"blank or clipped render: {path.name}")
    finally:
        bpy.data.images.remove(image)


def main(folder):
    data = glb_json(folder/f"{PREFIX}.glb")
    bpy.ops.wm.open_mainfile(filepath=str(folder/f"{PREFIX}.blend"))
    scene = bpy.context.scene
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.scale_length == 1,
            "wrong Blender units")
    plan = bpy.data.objects.get("Plan | North up")
    require(plan and plan.type=="CAMERA" and plan.data.type=="ORTHO" and
            all(abs(a)<1e-5 for a in plan.rotation_euler),
            "plan is not straight down with north up")
    require(all(i.packed_file for i in bpy.data.images if i.source == "FILE"), "unpacked source image")
    before = scene_geometry(validate=True)
    require(len(before[3])>=70 and before[2]>=18000, "incomplete park geometry")
    required = {
        "Continuous plaza and promenades", "Park perimeter curb and base - excludes street",
        "Neptune | seated figure, face, hands and feet", "Basin | shallow mottled cyan water surface",
        "Waterworks | short low jets", "North | clipped golden crescent"
    }
    require(required <= before[3], f"missing model components: {sorted(required-before[3])}")
    for ending,count in (
        ("sea horse",2), ("curly-haired putto",4), ("Cast-iron corner kiosk",4),
        ("recessed setts",4), ("graded turf",8),
    ):
        require(sum(ending in name and ("head" in name if ending=="sea horse" else True)
                    for name in before[3])==count, f"wrong count for {ending}")
    require(abs(before[0][2])<.001 and 8<before[1][2]<30, "implausible park ground/trees")
    require(all(70.95 <= b-a <= 73 for a,b in zip(before[0][:2],before[1][:2])), "wrong curb scale or overhang")
    for label, dimensions in THUMBNAILS.items():
        png_check(folder/f"{PREFIX}-{label}.png",dimensions)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    require('FINISHED' in bpy.ops.import_scene.gltf(
        filepath=str(folder/f"{PREFIX}.glb"),import_pack_images=True), "GLB import failed")
    after = scene_geometry()
    for a,b in zip(before[:2],after[:2]):
        require(all(abs(x-y)<0.008 for x,y in zip(a,b)), f"Blender/GLB bounds differ: {a} versus {b}")
    require(before[2]==after[2], f"triangle count changed: Blender {before[2]}, GLB {after[2]}")
    require(required <= after[3], "essential meshes changed or missing on reimport")
    require(len([i for i in bpy.data.images if i.packed_file])==len(data["images"]), "GLB textures failed to reimport")
    require(all(o.type not in ("LIGHT","CAMERA") for o in bpy.context.scene.objects), "GLB includes preview equipment")
    print(f"VALID Parque Sucre | {before[2]:,} triangles | {len(after[3])} GLB mesh objects | "
          f"{len(data['images'])} packed textures | "
          f"Blender bounds {tuple(round(p,3) for p in before[0])} to {tuple(round(p,3) for p in before[1])}",
          flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--")+1]).resolve())
