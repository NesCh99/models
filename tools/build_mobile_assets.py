"""Build mobile-assets/ from the Blender sources.

Regenerates Catedral with its Python generator, exports Concepción and
Loma de Quito from their .blend files (those folders have no generator),
copies the publishable GLBs for Municipio Riobamba and Parque Sucre, scales
the Fairy avatar to a 1.7 m guide on Y=0 without glTFast-unsupported
extensions, and writes embedded GLB files, catalog previews and catalog.json.

Run from the repository root:

    VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json \\
    blender -b --gpu-backend vulkan --python-exit-code 1 --python tools/build_mobile_assets.py

Pass ``-- --model parque-sucre`` to update only the park's catalog entry and
files in an existing catalog, preserving all other assets.

Headless EEVEE needs a Vulkan device. On a machine without a GPU, lavapipe
(mesa-vulkan-drivers) works. Cycles is not used.
"""

import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ROOT = os.path.join(ROOT, "mobile-assets")
RES_X, RES_Y = 1280, 800
JPEG_QUALITY = 86

# Descriptions follow each model's README. Dimensions are measured later.
MODELS = [
    {
        "id": "catedral",
        "name": "Catedral de Riobamba",
        "description": (
            "Miniatura de la Catedral de Riobamba. Fachada de sillería "
            "barroco-renacentista, torres de ladrillo con cúpulas blancas "
            "y una cubierta a cuatro aguas de teja."
        ),
        "source_blend": "catedral/catedral.blend",
        "generator": "catedral/source/make_catedral.py",
        # Camera sits front-left, matching the generator's Preview_Camera.
        "cam_offset": (-0.62, -1.15, 0.48),
    },
    {
        "id": "concepcion",
        "name": "Iglesia de la Concepción",
        "description": (
            "Miniatura neogótica de la Iglesia de la Concepción (Riobamba). "
            "Torres, arcos ojivales, ladrillo visto y cubierta de teja."
        ),
        "source_blend": "concepcion/concepcion.blend",
        "generator": None,
        "cam_offset": (-0.85, -1.15, 0.55),
    },
    {
        "id": "loma-de-quito",
        "name": "Loma de Quito",
        "description": (
            "Miniatura neoclásica y barroca de la iglesia de Loma de Quito "
            "(Riobamba). Torre-reloj blanca, cúpula posterior, fachada de "
            "sillería y cubierta de teja a dos aguas."
        ),
        "source_blend": "loma-de-quito/loma-de-quito.blend",
        "generator": None,
        # Right elevation is the detailed one; the left wall is intentionally flat.
        "cam_offset": (0.95, -1.1, 0.52),
    },
    {
        "id": "municipio-riobamba",
        "name": "Municipio de Riobamba",
        "description": (
            "Miniatura del Municipio de Riobamba. Fachada recta de diez arcos "
            "con logia rehundida, costado expuesto de dieciséis vanos, cubierta "
            "de teja a cuatro aguas y dos patios abiertos."
        ),
        "source_blend": "municipio-riobamba/municipio-riobamba.blend",
        "generator": "municipio-riobamba/source/build_municipio.py",
        # Already glTF 2.0, Y-up, meters, base on Y=0, facade +Z, textures embedded.
        "published_glb": "municipio-riobamba/municipio-riobamba.glb",
        # Exposed left wall and front arcade; right and rear are plain party walls.
        "cam_offset": (-0.85, -1.0, 0.95),
    },
    {
        "id": "parque-sucre",
        "name": "Parque Sucre",
        "description": (
            "El Parque Sucre de Riobamba, del bordillo hacia adentro, "
            "con sus jardines curvos, senderos de piedra y la fuente de Neptuno."
        ),
        "source_blend": "parque-sucre/parque-sucre.blend",
        "generator": "parque-sucre/source/make_parque_sucre.py",
        "published_glb": "parque-sucre/parque-sucre.glb",
        "cam_offset": (0.79, -1.05, 1.24),
    },
    {
        "id": "fairy-avatar",
        "name": "Fairy avatar",
        "description": (
            "Hada chibi estática y completamente tridimensional. Cuatro alas "
            "texturizadas, cabello y rostro esculpidos, diadema con gemas, "
            "capa tejida con forro, manos expresivas y un torso flotante con "
            "cola rizada."
        ),
        "source_blend": "fairy-avatar/fairy-avatar.blend",
        "generator": "fairy-avatar/source/build_fairy.py",
        # Published GLB is already meters, Y-up, +Z front, textures embedded.
        # adapt_fairy_mobile_glb scales it to a human guide, seats it on Y=0
        # and drops extensions the mobile catalog does not accept.
        "published_glb": "fairy-avatar/fairy-avatar.glb",
        # Full height on Y, beside catedral 28.481, concepcion 30.625, loma 31.562.
        "guide_height": 1.7,
        "cam_offset": (-0.55, -1.35, 0.32),
    },
]


def rel(*parts):
    return os.path.join(ROOT, *parts)


def run_catedral_generator(dest_dir):
    tex = os.path.join(dest_dir, "textures")
    os.makedirs(tex, exist_ok=True)
    env = os.environ.copy()
    env["CAT_OUT"] = dest_dir
    env["CAT_TEX"] = tex
    env["CAT_VIEWS"] = "save"
    env.pop("CAT_HI", None)
    script = rel("catedral", "source", "make_catedral.py")
    print("RUN generator", script)
    subprocess.check_call(
        [bpy.app.binary_path, "-b", "--python", script],
        cwd=ROOT,
        env=env,
    )
    glb = os.path.join(dest_dir, "catedral.glb")
    if not os.path.isfile(glb):
        raise RuntimeError("Catedral generator did not write catedral.glb")
    return glb


def run_parque_sucre_generator(dest_dir, script):
    subprocess.check_call(
        [bpy.app.binary_path, "-b", "--python-exit-code", "1",
         "--python", rel(script), "--", "--output-dir", dest_dir, "--geometry-only"],
        cwd=ROOT,
    )
    glb = os.path.join(dest_dir, "parque-sucre.glb")
    if not os.path.isfile(glb):
        raise RuntimeError("Parque Sucre generator did not write parque-sucre.glb")
    return glb


def export_blend(blend_path, glb_path):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_cameras=False,
        export_lights=False,
        export_apply=True,
        export_yup=True,
    )
    if not os.path.isfile(glb_path):
        raise RuntimeError("export failed: " + glb_path)


def world_bbox(meshes, *, use_vertices=False):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for obj in meshes:
        points = (v.co for v in obj.data.vertices) if use_vertices else map(Vector, obj.bound_box)
        for point in points:
            world = obj.matrix_world @ point
            mn.x, mn.y, mn.z = min(mn.x, world.x), min(mn.y, world.y), min(mn.z, world.z)
            mx.x, mx.y, mx.z = max(mx.x, world.x), max(mx.y, world.y), max(mx.z, world.z)
    return mn, mx


def add_area(name, location, energy, size, color, target):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def frame_model(meshes, cam_offset):
    scene = bpy.context.scene
    mn, mx = world_bbox(meshes)
    center = (mn + mx) / 2
    offset = Vector(cam_offset)
    cam_data = bpy.data.cameras.new("Preview")
    cam_data.type = "ORTHO"
    cam_data.clip_start = 0.1
    cam_data.clip_end = 800
    cam_data.sensor_fit = "VERTICAL"
    cam = bpy.data.objects.new("Preview", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = center + offset.normalized() * 140.0
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    # Aiming at the AABB center is not enough: the orthographic frame is the
    # projected bounding box, whose center can sit off the optical axis until
    # the camera is shifted in its local XY. Do that before fitting the scale,
    # or crosses and entrance steps fall outside the JPEG.
    xs, ys = [], []
    for _ in range(4):
        bpy.context.view_layer.update()
        inv = cam.matrix_world.inverted()
        xs, ys = [], []
        for obj in meshes:
            for corner in obj.bound_box:
                point = inv @ (obj.matrix_world @ Vector(corner))
                xs.append(point.x)
                ys.append(point.y)
        cx = (max(xs) + min(xs)) / 2
        cy = (max(ys) + min(ys)) / 2
        if abs(cx) < 0.02 and abs(cy) < 0.02:
            break
        cam.location += cam.matrix_world.to_3x3() @ Vector((cx, cy, 0.0))
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)
    aspect = scene.render.resolution_x / scene.render.resolution_y
    cam_data.ortho_scale = max(height, width / aspect) * 1.22
    print(
        "FRAME",
        "ortho", round(cam_data.ortho_scale, 3),
        "proj_center", round((max(xs) + min(xs)) / 2, 3), round((max(ys) + min(ys)) / 2, 3),
        "proj_wh", round(width, 3), round(height, 3),
    )
    return mn, mx


def setup_lights(center):
    target = center
    add_area("Key", center + Vector((-26, -42, 30)), 6800, 18, (1.0, 0.78, 0.62), target)
    add_area("Fill", center + Vector((34, -22, 18)), 5200, 16, (0.55, 0.70, 1.0), target)
    add_area("Side", center + Vector((16, 34, 22)), 5600, 14, (1.0, 0.80, 0.65), target)
    add_area("Rim", center + Vector((-12, 40, 18)), 3600, 12, (0.75, 0.80, 1.0), target)


def render_preview(glb_path, jpg_path, cam_offset):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not meshes:
        raise RuntimeError("GLB imported with no meshes: " + glb_path)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 48
    scene.render.film_transparent = False
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = JPEG_QUALITY
    scene.render.filepath = jpg_path
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 1.8

    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
    background.inputs[1].default_value = 1.0

    mn, mx = frame_model(meshes, cam_offset)
    setup_lights((mn + mx) / 2)
    os.makedirs(os.path.dirname(jpg_path), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    check_preview(jpg_path)
    textured = 0
    for mat in bpy.data.materials:
        if mat.node_tree and any(node.type == "TEX_IMAGE" and node.image for node in mat.node_tree.nodes):
            textured += 1
    images = [
        (img.name, int(img.size[0]), int(img.size[1]))
        for img in bpy.data.images
        if img.size[0] > 0 and img.packed_file
    ]
    print("IMPORTED", os.path.basename(glb_path), "meshes", len(meshes), "textured_mats", textured, "images", images)
    if textured < 1 or not images:
        raise RuntimeError("imported GLB has no visible textures: " + glb_path)
    mn, mx = world_bbox(meshes, use_vertices=True)
    return mn, mx, len(meshes), textured, images


def check_preview(path):
    img = bpy.data.images.load(path)
    width, height = int(img.size[0]), int(img.size[1])
    if width != RES_X or height != RES_Y:
        raise RuntimeError(f"preview size {width}x{height}")
    pixels = img.pixels[:]
    img.user_clear()
    bpy.data.images.remove(img)
    step = 16
    lum = []
    border = []
    row_stride = width * 4
    for y in range(0, height, step):
        for x in range(0, width, step):
            i = y * row_stride + x * 4
            value = 0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2]
            lum.append(value)
            if x < step or y < step or x >= width - step or y >= height - step:
                border.append(value)
    mean = sum(lum) / len(lum)
    var = sum((v - mean) ** 2 for v in lum) / len(lum)
    border_mean = sum(border) / len(border)
    occupied = sum(1 for v in lum if v > 0.06) / len(lum)
    print(
        "PREVIEW", os.path.basename(path),
        "mean", round(mean, 3),
        "var", round(var, 4),
        "border", round(border_mean, 3),
        "occupied", round(occupied, 3),
        "bytes", os.path.getsize(path),
    )
    if var < 0.008 or occupied < 0.12 or occupied > 0.78 or border_mean > 0.012:
        raise RuntimeError("preview framing rejected: " + path)


def parse_glb(path):
    data = open(path, "rb").read()
    if len(data) < 20 or data[:4] != b"glTF":
        raise RuntimeError("not a GLB: " + path)
    magic, version, length = struct.unpack_from("<III", data, 0)
    if version != 2 or length != len(data):
        raise RuntimeError(f"bad GLB header {version} {length} != {len(data)}")
    offset = 12
    gltf = None
    binary = None
    while offset + 8 <= len(data):
        chunk_len, chunk_type = struct.unpack_from("<I4s", data, offset)
        start = offset + 8
        end = start + chunk_len
        if end > len(data):
            raise RuntimeError("GLB chunk extends beyond file: " + path)
        offset += 8 + chunk_len
        if chunk_type == b"JSON":
            gltf = json.loads(data[start:end])
        elif chunk_type == b"BIN\0":
            binary = memoryview(data)[start:end]
    if gltf is None or binary is None:
        raise RuntimeError("GLB is missing JSON or BIN chunk: " + path)
    return data, gltf, binary


def glb_bounds(gltf, binary):
    nodes = gltf.get("nodes", [])
    accessors = gltf["accessors"]
    position = struct.Struct("<3f")

    def local_matrix(node):
        if "matrix" in node:
            return node["matrix"]
        t = node.get("translation", [0, 0, 0])
        x, y, z, w = node.get("rotation", [0, 0, 0, 1])
        s = node.get("scale", [1, 1, 1])
        return [
            (1 - 2 * (y * y + z * z)) * s[0], (2 * (x * y + w * z)) * s[0], (2 * (x * z - w * y)) * s[0], 0,
            (2 * (x * y - w * z)) * s[1], (1 - 2 * (x * x + z * z)) * s[1], (2 * (y * z + w * x)) * s[1], 0,
            (2 * (x * z + w * y)) * s[2], (2 * (y * z - w * x)) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0,
            t[0], t[1], t[2], 1,
        ]

    def mul(a, b):
        out = [0.0] * 16
        for col in range(4):
            for row in range(4):
                out[col * 4 + row] = sum(a[k * 4 + row] * b[col * 4 + k] for k in range(4))
        return out

    parent = {}
    for index, node in enumerate(nodes):
        for child in node.get("children", []):
            parent[child] = index
    cache = {}

    def world_of(index):
        if index in cache:
            return cache[index]
        local = local_matrix(nodes[index])
        cache[index] = mul(world_of(parent[index]), local) if index in parent else local
        return cache[index]

    def apply(matrix, point):
        x, y, z = point
        return (
            matrix[0] * x + matrix[4] * y + matrix[8] * z + matrix[12],
            matrix[1] * x + matrix[5] * y + matrix[9] * z + matrix[13],
            matrix[2] * x + matrix[6] * y + matrix[10] * z + matrix[14],
        )

    mn = [1e18, 1e18, 1e18]
    mx = [-1e18, -1e18, -1e18]
    triangles = 0
    for index, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        matrix = world_of(index)
        for prim in gltf["meshes"][node["mesh"]]["primitives"]:
            acc = accessors[prim["attributes"]["POSITION"]]
            if acc["componentType"] != 5126 or acc["type"] != "VEC3" or "sparse" in acc:
                raise RuntimeError("expected dense FLOAT VEC3 positions in the mobile GLB")
            view = gltf["bufferViews"][acc["bufferView"]]
            if view["buffer"] != 0:
                raise RuntimeError("expected positions in the embedded GLB buffer")
            start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
            stride = view.get("byteStride", position.size)
            # Transform actual positions: rotated local AABB corners can project
            # outside the mesh and exaggerate its world-space dimensions.
            for vertex in range(acc["count"]):
                q = apply(matrix, position.unpack_from(binary, start + vertex * stride))
                for axis in range(3):
                    mn[axis] = min(mn[axis], q[axis])
                    mx[axis] = max(mx[axis], q[axis])
            if "indices" in prim:
                triangles += accessors[prim["indices"]]["count"] // 3
            else:
                triangles += acc["count"] // 3
    return mn, mx, triangles


def png_sizes(data):
    signature = b"\x89PNG\r\n\x1a\n"
    sizes = []
    start = 0
    while True:
        found = data.find(signature, start)
        if found < 0:
            break
        if data[found + 12 : found + 16] == b"IHDR":
            w, h = struct.unpack(">II", data[found + 16 : found + 24])
            sizes.append((w, h))
        start = found + 8
    return sizes


def round_mm(value):
    return round(float(value), 3)


def build_catalog(entries):
    models = []
    for entry in entries:
        glb_path = entry["glb"]
        preview_path = entry["preview"]
        data, gltf, binary = parse_glb(glb_path)
        mn, mx, triangles = glb_bounds(gltf, binary)
        size = [mx[i] - mn[i] for i in range(3)]
        if min(size) <= 0.05 or triangles < 1000:
            raise RuntimeError("implausible GLB bounds or triangle count: " + glb_path)
        # Ground contact is Y=0 in the glTF (Y-up) file. Allow 5 mm of numeric noise.
        if abs(mn[1]) > 0.02:
            raise RuntimeError(f"model does not sit on Y=0: minY={mn[1]} {glb_path}")
        images = gltf.get("images", [])
        if any(img.get("uri") for img in images):
            raise RuntimeError("GLB image is not embedded: " + glb_path)
        if not images:
            raise RuntimeError("GLB has no images: " + glb_path)
        extensions = set(gltf.get("extensionsUsed", []))
        if extensions - {"KHR_texture_transform"}:
            raise RuntimeError(f"unsupported mobile GLB extensions {extensions}: {glb_path}")
        materials = [mat.get("name") for mat in gltf.get("materials", [])]
        if not materials or any(not name for name in materials):
            raise RuntimeError("unnamed materials: " + glb_path)
        textures = png_sizes(data)
        if not textures:
            raise RuntimeError("no embedded PNG: " + glb_path)
        digest = hashlib.sha256(data).hexdigest()
        preview_bytes = open(preview_path, "rb").read()
        if preview_bytes[:3] != b"\xff\xd8\xff":
            raise RuntimeError("preview is not a JPEG: " + preview_path)
        model = {
            "id": entry["id"],
            "name": entry["name"],
            "description": entry["description"],
            "file": f"models/{entry['id']}/model.glb",
            "preview": f"models/{entry['id']}/preview.jpg",
            "version": 1,
            "size": len(data),
            "sha256": digest,
            "dimensions": {
                "width": round_mm(size[0]),
                "height": round_mm(size[1]),
                "depth": round_mm(size[2]),
                "unit": "m",
            },
            "bounds": {
                "min": {"x": round_mm(mn[0]), "y": round_mm(mn[1]), "z": round_mm(mn[2])},
                "max": {"x": round_mm(mx[0]), "y": round_mm(mx[1]), "z": round_mm(mx[2])},
            },
            "triangles": triangles,
            "meshes": len(gltf.get("meshes", [])),
            "materials": materials,
            "textures": {
                "count": len(images),
                "embedded": True,
                "maxResolution": max(max(w, h) for w, h in textures),
                "resolutions": [{"width": w, "height": h} for w, h in textures],
            },
            "orientation": {
                "up": "Y",
                "front": "+Z",
                "unit": "m",
                "scale": 1,
            },
            "source": {
                "blend": entry["source_blend"],
                "generator": entry["generator"],
            },
            "previewSize": len(preview_bytes),
            "extensionsUsed": gltf.get("extensionsUsed", []),
            "asset": gltf.get("asset", {}),
        }
        # Blender import is Z-up. glTF Y-up maps (x, y, z) -> (x, z, -y).
        bmn, bmx = entry["blender_min"], entry["blender_max"]
        expect_min = (bmn.x, bmn.z, -bmx.y)
        expect_max = (bmx.x, bmx.z, -bmn.y)
        for axis in range(3):
            if abs(mn[axis] - expect_min[axis]) > 0.01 or abs(mx[axis] - expect_max[axis]) > 0.01:
                raise RuntimeError(
                    f"GLB bounds disagree with imported mesh {entry['id']}: "
                    f"file {mn}/{mx} import {expect_min}/{expect_max}"
                )
        models.append(model)
        print(
            "CATALOG", model["id"],
            model["dimensions"],
            "tris", triangles,
            "bytes", model["size"],
            "sha", digest[:12],
        )
    return {
        "version": 1,
        "unit": "m",
        "upAxis": "Y",
        "frontAxis": "+Z",
        "models": models,
    }


def verify_catalog_entry(model, root):
    glb_path = os.path.join(root, model["file"])
    preview_path = os.path.join(root, model["preview"])
    with open(glb_path, "rb") as handle:
        blob = handle.read()
    if len(blob) != model["size"] or hashlib.sha256(blob).hexdigest() != model["sha256"]:
        raise RuntimeError("GLB size or sha256 mismatch: " + model["id"])
    if os.path.getsize(preview_path) != model["previewSize"]:
        raise RuntimeError("preview size mismatch: " + model["id"])
    dims = model["dimensions"]
    if min(dims["width"], dims["height"], dims["depth"]) <= 0:
        raise RuntimeError("zero dimension: " + model["id"])


def write_glb(path, gltf, binary):
    payload = json.dumps(gltf, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    payload += b" " * ((-len(payload)) % 4)
    blob = bytes(binary)
    if len(blob) % 4:
        blob += b"\x00" * ((-len(blob)) % 4)
    total = 12 + 8 + len(payload) + 8 + len(blob)
    with open(path, "wb") as handle:
        handle.write(struct.pack("<4sII", b"glTF", 2, total))
        handle.write(struct.pack("<I4s", len(payload), b"JSON"))
        handle.write(payload)
        handle.write(struct.pack("<I4s", len(blob), b"BIN\0"))
        handle.write(blob)


def root_node_indexes(gltf):
    children = set()
    for node in gltf.get("nodes", []):
        children.update(node.get("children", []))
    return [index for index in range(len(gltf.get("nodes", []))) if index not in children]


def scale_roots_about_origin(gltf, factor):
    """Uniform scale of every root transform about the world origin.

    Child nodes inherit it, so a hierarchy is scaled once. Mesh bytes stay
    as published. A uniform factor commutes with rotation, so the facing
    does not change.
    """
    for index in root_node_indexes(gltf):
        node = gltf["nodes"][index]
        if "matrix" in node:
            matrix = list(node["matrix"])
            for component in (0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14):
                matrix[component] *= factor
            node["matrix"] = matrix
            continue
        translation = list(node.get("translation", [0.0, 0.0, 0.0]))
        node["translation"] = [component * factor for component in translation]
        current = list(node.get("scale", [1.0, 1.0, 1.0]))
        node["scale"] = [component * factor for component in current]


def seat_roots_on_y0(gltf, binary):
    minimum, _maximum, _triangles = glb_bounds(gltf, binary)
    delta = minimum[1]
    if abs(delta) <= 1e-8:
        return delta
    for index in root_node_indexes(gltf):
        node = gltf["nodes"][index]
        if "matrix" in node:
            node["matrix"][13] -= delta
            continue
        translation = list(node.get("translation", [0.0, 0.0, 0.0]))
        translation[1] -= delta
        node["translation"] = translation
    return delta


def adapt_fairy_mobile_glb(src, dest, guide_height):
    """Scale the published fairy to a human guide and keep core materials.

    ``fairy-avatar.glb`` is already meters, Y-up and +Z front, with embedded
    PNGs and no cameras or lights. Its Y extent is several meters. A uniform
    scale about the origin brings that extent to ``guide_height`` without
    changing proportions or facing. Root translations then put the lowest
    vertex on Y=0. ``KHR_materials_clearcoat`` and
    ``KHR_materials_emissive_strength`` are removed; base color, emissive
    textures, alpha and the binary buffer stay as published. The files under
    ``fairy-avatar/`` are not modified.
    """
    _data, gltf, binary = parse_glb(src)
    minimum, maximum, _triangles = glb_bounds(gltf, binary)
    source_size = [maximum[axis] - minimum[axis] for axis in range(3)]
    source_height = source_size[1]
    if source_height <= 0:
        raise RuntimeError("fairy published GLB has no height")
    factor = guide_height / source_height
    scale_roots_about_origin(gltf, factor)
    delta = seat_roots_on_y0(gltf, binary)
    dropped = {"KHR_materials_clearcoat", "KHR_materials_emissive_strength"}
    for material in gltf.get("materials", []):
        extensions = material.get("extensions")
        if not extensions:
            continue
        for name in dropped:
            extensions.pop(name, None)
        if not extensions:
            material.pop("extensions", None)
    used = [name for name in gltf.get("extensionsUsed", []) if name not in dropped]
    if used:
        gltf["extensionsUsed"] = used
    else:
        gltf.pop("extensionsUsed", None)
    if "extensionsRequired" in gltf:
        required = [name for name in gltf.get("extensionsRequired", []) if name not in dropped]
        if required:
            gltf["extensionsRequired"] = required
        else:
            gltf.pop("extensionsRequired", None)
    write_glb(dest, gltf, binary)
    _written, check, check_bin = parse_glb(dest)
    minimum, maximum, triangles = glb_bounds(check, check_bin)
    extensions = set(check.get("extensionsUsed", []))
    height = maximum[1] - minimum[1]
    if abs(minimum[1]) > 0.02:
        raise RuntimeError(f"fairy mobile GLB is not on Y=0: minY={minimum[1]}")
    scaled = [maximum[axis] - minimum[axis] for axis in range(3)]
    if abs(height - guide_height) > 0.001:
        raise RuntimeError(f"fairy guide height {height} != {guide_height}")
    for axis in range(3):
        if abs(scaled[axis] / height - source_size[axis] / source_height) > 1e-6:
            raise RuntimeError(
                f"fairy scale is not uniform on axis {axis}: "
                f"{scaled[axis]} from {source_size[axis]}"
            )
    if extensions - {"KHR_texture_transform"}:
        raise RuntimeError(f"fairy mobile GLB still has unsupported extensions {extensions}")
    if any(image.get("uri") for image in check.get("images", [])) or not check.get("images"):
        raise RuntimeError("fairy mobile GLB lost its embedded images")
    print(
        "FAIRY_ADAPT",
        "scale", f"{factor:.12f}",
        "source_height", round(source_height, 6),
        "height", round(height, 6),
        "deltaY", round(delta, 6),
        "minY", round(minimum[1], 6),
        "size", [round(value, 3) for value in scaled],
        "tris", triangles,
        "ext", sorted(extensions),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=[m["id"] for m in MODELS])
    parser.add_argument("--output-root", default=OUT_ROOT)
    parser.add_argument("--published-glb", help="use a staged GLB for the selected model")
    args = parser.parse_args(argv)
    selected = [spec for spec in MODELS if not args.model or spec["id"] == args.model]
    if args.published_glb and (not args.model or not selected[0].get("published_glb")):
        parser.error("--published-glb requires --model with a configured published GLB")
    if args.published_glb and not os.path.isfile(args.published_glb):
        parser.error("--published-glb does not exist")
    out_root = os.path.abspath(args.output_root)
    os.makedirs(out_root, exist_ok=True)
    catalog_path = os.path.join(out_root, "catalog.json")
    retained = {}
    if args.model:
        with open(catalog_path, encoding="utf-8") as handle:
            previous = json.load(handle)
        if previous["version"] != 1:
            raise RuntimeError("existing catalog version must be 1")
        retained = {entry["id"]: entry for entry in previous["models"] if entry["id"] != args.model}
        expected = {spec["id"] for spec in MODELS if spec["id"] != args.model}
        if set(retained) != expected:
            raise RuntimeError("existing catalog is incomplete; run a full build")
    entries = []
    with tempfile.TemporaryDirectory(prefix="mobile-build-") as tmp:
        staged = {}
        for spec in selected:
            model_id = spec["id"]
            dest = os.path.join(tmp, model_id + ".glb")
            published = args.published_glb or (rel(spec["published_glb"]) if spec.get("published_glb") else None)
            if model_id == "fairy-avatar":
                if not published or not os.path.isfile(published):
                    raise RuntimeError("fairy published GLB is missing")
                adapt_fairy_mobile_glb(published, dest, spec["guide_height"])
            elif published and os.path.isfile(published):
                shutil.copyfile(published, dest)
            elif model_id == "catedral":
                dest = run_catedral_generator(tmp)
            elif model_id == "parque-sucre":
                dest = run_parque_sucre_generator(tmp, spec["generator"])
            elif published:
                raise RuntimeError("published GLB is missing: " + published)
            else:
                export_blend(rel(spec["source_blend"]), dest)
            staged[model_id] = dest
        for spec in selected:
            model_dir = os.path.join(tmp, "models", spec["id"])
            os.makedirs(model_dir, exist_ok=True)
            glb_out = os.path.join(model_dir, "model.glb")
            jpg_out = os.path.join(model_dir, "preview.jpg")
            shutil.copyfile(staged[spec["id"]], glb_out)
            mn, mx, mesh_count, textured, images = render_preview(glb_out, jpg_out, spec["cam_offset"])
            print("BLENDER_BBOX", spec["id"], tuple(round(v, 3) for v in mn), tuple(round(v, 3) for v in mx))
            entries.append({
                **spec,
                "glb": glb_out,
                "preview": jpg_out,
                "blender_min": mn,
                "blender_max": mx,
                "mesh_count": mesh_count,
                "textured": textured,
                "images": images,
            })
        catalog = build_catalog(entries)
        by_id = {**retained, **{entry["id"]: entry for entry in catalog["models"]}}
        catalog["models"] = [by_id[spec["id"]] for spec in MODELS]
        for model in catalog["models"]:
            verify_catalog_entry(model, out_root if model["id"] in retained else tmp)
        for model in catalog["models"]:
            if model["id"] in retained:
                continue
            for key in ("file", "preview"):
                destination = os.path.join(out_root, model[key])
                os.makedirs(os.path.dirname(destination), exist_ok=True)
                shutil.copyfile(os.path.join(tmp, model[key]), destination + ".tmp")
                os.replace(destination + ".tmp", destination)
    with open(catalog_path + ".tmp", "w", encoding="utf-8") as handle:
        json.dump(catalog, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    with open(catalog_path + ".tmp", encoding="utf-8") as handle:
        written = json.load(handle)
    if written["version"] != 1 or len(written["models"]) != len(MODELS):
        raise RuntimeError("catalog.json failed to round-trip")
    for model in written["models"]:
        verify_catalog_entry(model, out_root)
    os.replace(catalog_path + ".tmp", catalog_path)
    print("VALID", catalog_path)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
