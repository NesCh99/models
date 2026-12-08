"""Verify the binary glTF and cast geometric checks after a clean Blender re-import."""

import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


NAME = "municipio-riobamba"
RENDERS = {"front": (2048, 816), "side": (2048, 816), "back": (2048, 816),
           "perspective": (1840, 1600)}


def parse_glb(path):
    payload = path.read_bytes()
    magic, version, byte_length = struct.unpack_from("<4sII", payload)
    assert (magic, version, byte_length) == (b"glTF", 2, len(payload))
    size, tag = struct.unpack_from("<I4s", payload, 12)
    assert tag == b"JSON"
    gltf = json.loads(payload[20:20+size])
    binary_size, tag = struct.unpack_from("<I4s", payload, 20+size)
    assert tag == b"BIN\x00" and binary_size+28+size == byte_length
    for view in gltf["bufferViews"]:
        assert view["buffer"] == 0 and view.get("byteOffset", 0) + view["byteLength"] <= binary_size
    assert len(gltf["buffers"]) == 1 and "uri" not in gltf["buffers"][0]
    assert not gltf.get("animations") and not gltf.get("cameras")
    assert "KHR_lights_punctual" not in gltf.get("extensionsUsed", [])
    for image in gltf["images"]:
        assert "uri" not in image and image["mimeType"] in {"image/png", "image/jpeg"}
        chunk = gltf["bufferViews"][image["bufferView"]]
        start = 28+size+chunk.get("byteOffset", 0)
        header = b"\x89PNG\r\n\x1a\n" if image["mimeType"] == "image/png" else b"\xff\xd8"
        assert payload[start:].startswith(header)
    primitives = [p for mesh in gltf["meshes"] for p in mesh["primitives"]]
    for p in primitives:
        assert p.get("mode", 4) == 4 and "indices" in p
        assert {"POSITION", "NORMAL", "TEXCOORD_0"} <= p["attributes"].keys()
        assert gltf["accessors"][p["indices"]]["count"] % 3 == 0
    return gltf, primitives


def cast(tree, origin, ray):
    return tree.ray_cast(Vector(origin), Vector(ray), 100)[0]


def validate_geometry(meshes):
    triangles, verts = [], []
    for obj in meshes:
        assert not obj.data.validate(verbose=True), obj.name
        offset = len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        obj.data.calc_loop_triangles()
        triangles.extend(tuple(offset+i for i in t.vertices) for t in obj.data.loop_triangles)
    lo = tuple(round(min(v[i] for v in verts), 3) for i in range(3))
    hi = tuple(round(max(v[i] for v in verts), 3) for i in range(3))
    assert lo[0] < -17.5 and hi[0] > 17.5 and hi[1] > 33.6 and hi[2] > 11.4
    assert abs(lo[2]) < .02 and all(math.isfinite(x) for v in verts for x in v)
    assert len(triangles) < 70_000, len(triangles)
    tree = BVHTree.FromPolygons(verts, triangles, all_triangles=True)

    frontage = [1.91, 5.15, 8.53, 12.12, 15.72, 19.38, 22.98, 26.57, 29.95, 33.19]
    arcade = []
    for station in frontage:
        x = station-17.55
        center = cast(tree, (x, -1.5, 1.63), (0, 1, 0))
        assert center is not None and 3.05 < center.y < 3.55, (station, center)
        arcade.append(round(center.y, 3))
        # Sloped head is also an opening, not an image pasted on a back wall.
        open_at_head = cast(tree, (x, -1.5, 3.39), (0, 1, 0))
        assert open_at_head is not None and open_at_head.y > 3.0, (station, open_at_head)
        upper = cast(tree, (x+.13, -1.5, 6.46), (0, 1, 0))
        assert upper is not None and -.04 < upper.y < .32, (station, upper)
    for a, b in zip(frontage, frontage[1:]):
        pier = cast(tree, ((a+b)/2-17.55, -1.5, 1.64), (0, 1, 0))
        assert pier is not None and -.30 < pier.y < .02, (a, b, pier)
    left = [1.34, 3.64, 5.83, 7.72, 9.67, 11.59, 13.52, 15.47,
            17.43, 19.40, 21.67, 24.14, 26.45, 28.63, 30.72, 32.67]
    corner = cast(tree, (-19, left[0], 1.59), (1, 0, 0))
    assert corner is None or corner.x > -15, corner
    for y in left[1:]:
        p = cast(tree, (-19, y+.127, 1.49), (1, 0, 0))
        assert p is not None and -17.54 < p.x < -17.10, (y, p)
    for y in left:
        p = cast(tree, (-19, y+.134, 6.39), (1, 0, 0))
        assert p is not None and -17.62 < p.x < -17.18, (y, p)

    def aerial_xy(px, py):
        return -17.55+(px-8)*35.10/971, (998-py)*33.65/868

    for bounds in ((261, 386, 416, 605), (617, 730, 408, 596)):
        x0, x1, y0, y1 = bounds
        for u in (.15, .5, .85):
            for v in (.15, .5, .85):
                x, y = aerial_xy(x0+(x1-x0)*u, y0+(y1-y0)*v)
                assert cast(tree, (x, y, 15), (0, 0, -1)) is None, (bounds, x, y)
    roof_checks = 0
    for px in range(23, 971, 23):
        for py in range(138, 990, 23):
            if (261 < px < 386 and 416 < py < 605) or (617 < px < 730 and 408 < py < 596):
                continue
            x, y = aerial_xy(px, py)
            p = cast(tree, (x, y, 15), (0, 0, -1))
            assert p is not None and 9.25 < p.z < 11.7, (px, py, p)
            roof_checks += 1
    party_rays = 0
    for z in (.35, 1.4, 2.4, 3.9, 5.5, 6.7, 8.5, 9.12):
        for t in range(1, 22):
            y = 33.65*t/22
            x = -17.55+35.1*t/22
            east = cast(tree, (19, y, z), (-1, 0, 0))
            rear = cast(tree, (x, 35, z), (0, -1, 0))
            assert east is not None and abs(east.x-17.55) < .001, (t, z, east)
            assert rear is not None and abs(rear.y-33.65) < .001, (t, z, rear)
            party_rays += 2
    return {"imported_vertices": len(verts), "triangles": len(triangles), "bounds_min_m": lo,
            "bounds_max_m": hi, "front_bays": len(frontage), "front_arcade_recess_m": arcade,
            "exposed_side_bays": len(left), "corner_opening": True, "open_courtyards": 2,
            "courtyard_through_rays": 18, "roof_surface_rays": roof_checks,
            "plain_party_wall_rays": party_rays}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--assets-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    directory = args.out.resolve()
    blend = directory / (NAME + ".blend")
    path = directory / (NAME + ".glb")
    gltf, primitives = parse_glb(path)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    authoring = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    packed = [im for im in bpy.data.images if im.source == "FILE"]
    assert packed and all(im.packed_file for im in packed)
    assert bpy.context.scene.unit_settings.system == "METRIC"
    assert len(authoring) == len(gltf["meshes"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    assert all(o.type in {"MESH", "EMPTY"} for o in bpy.context.scene.objects)
    root = bpy.data.objects["MUNICIPIO_RIOBAMBA"]
    assert root.type == "EMPTY" and root.parent is None
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert len(meshes) == len(authoring) and all(o.parent == root for o in meshes)
    metrics = validate_geometry(meshes)
    assert metrics["triangles"] == sum(gltf["accessors"][p["indices"]]["count"]//3 for p in primitives)
    metrics.update(meshes=len(meshes), mesh_primitives=len(primitives), materials=len(gltf["materials"]),
                   embedded_glb_textures=len(gltf["images"]), packed_blend_textures=len(packed),
                   glb_bytes=path.stat().st_size)
    assets = [blend, path]
    if not args.assets_only:
        for view, dimensions in RENDERS.items():
            path = directory / f"{NAME}-{view}.png"
            with path.open("rb") as png:
                header = png.read(33)
                assert header.startswith(b"\x89PNG\r\n\x1a\n")
                assert struct.unpack_from(">II", header, 16) == dimensions
                assert header[25] == 6, "Expected an RGBA cutout"
            assets.append(path)
    metrics["sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in assets}
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
