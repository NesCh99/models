"""Parque Sucre park interior. North is +Y, matching the top of photos/aerial.jpeg.

Working scale: 71 m street to street, about 101 m corner to corner.
Park interior only: curb is the outer face. No streets, buildings, people, or vehicles.
Fountain sculpture is massing: no faces, hands, or a sculpted trident hand.
"""

import math
import os

import bmesh
import bpy
from mathutils import Vector

OUT = "/Users/nestorchela/Library/Application Support/Cursor/AgentStores/cursor_agent_stores/bc-42df0db6-2b50-4e68-8580-d575a79d3a2b/files/media"

HALF = 35.5  # 71 m curb to curb
LAWN_S = 29.0  # outer edge of lawns; 6.5 m perimeter walk
R_PLAZA = 13.2
PLAZA_R = 12.4

# path half-widths. Cardinals are N/E/S/W; diagonals run to the corners.
CARD_HALF = 1.8
DIAG_HALF = 2.2


def new_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            if item.users == 0:
                block.remove(item)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    ee = getattr(scene, "eevee", None)
    if ee is not None:
        if hasattr(ee, "taa_render_samples"):
            ee.taa_render_samples = 32
        if hasattr(ee, "use_shadows"):
            ee.use_shadows = True
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.72, 0.76, 0.78, 1.0)
        bg.inputs[1].default_value = 0.55


def material(name, color, rough=0.7, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def checker_material():
    img = bpy.data.images.new("walk_checker", 64, 64)
    px = [0.0] * (64 * 64 * 4)
    for y in range(64):
        for x in range(64):
            light = ((x // 32) + (y // 32)) % 2 == 0
            v = 0.62 if light else 0.40
            i = (y * 64 + x) * 4
            px[i : i + 4] = (v, v, v * 0.98, 1.0)
    img.pixels.foreach_set(px)
    img.pack()
    mat = bpy.data.materials.new("WalkChecker")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.82
    return mat


def link(obj, mat=None):
    bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
    return obj


def mesh_object(name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    return link(obj, mat)


def join(names, target):
    objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
    if not objs:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    active = bpy.context.view_layer.objects.active
    active.name = target
    active.data.name = target
    return active


def r_square(angle, limit):
    c = abs(math.cos(angle))
    s = abs(math.sin(angle))
    tx = limit / c if c > 1e-8 else 1e9
    ty = limit / s if s > 1e-8 else 1e9
    return min(tx, ty)


def march_to_square(origin, direction, limit):
    lo, hi = 0.0, 90.0
    for _ in range(28):
        mid = (lo + hi) * 0.5
        q = origin + direction * mid
        if abs(q.x) <= limit and abs(q.y) <= limit:
            lo = mid
        else:
            hi = mid
    return origin + direction * lo


def edge_ends(angle, half_w, r_inner, limit):
    d = Vector((math.cos(angle), math.sin(angle)))
    p = Vector((-math.sin(angle), math.cos(angle)))
    t0 = math.sqrt(max(r_inner * r_inner - half_w * half_w, 0.05))
    inner = p * half_w + d * t0
    outer = march_to_square(inner, d, limit)
    return inner, outer


def lawn_wedge(index, a0, a1, w0, w1, mat):
    inner0, outer0 = edge_ends(a0, w0, R_PLAZA, LAWN_S)
    inner1, outer1 = edge_ends(a1, -w1, R_PLAZA, LAWN_S)
    ang0 = math.atan2(inner0.y, inner0.x)
    ang1 = math.atan2(inner1.y, inner1.x)
    # Keep the sweep inside this 45° wedge, not the long way around.
    while ang1 < ang0:
        ang1 += math.tau
    if ang1 - ang0 > math.pi:
        ang1 -= math.tau
    n_u, n_v = 7, 6
    bm = bmesh.new()
    grid = []
    for j in range(n_v):
        v = j / (n_v - 1)
        row = []
        for i in range(n_u):
            u = i / (n_u - 1)
            a = ang0 + (ang1 - ang0) * u
            inner = Vector((math.cos(a) * R_PLAZA, math.sin(a) * R_PLAZA))
            outer = outer0.lerp(outer1, u)
            p = inner.lerp(outer, v)
            row.append(bm.verts.new((p.x, p.y, 0.03)))
        grid.append(row)
    for j in range(n_v - 1):
        for i in range(n_u - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    return mesh_object(f"Lawn_{index:02d}", bm, mat)


def octagon_verts(flat, z, rotation=-math.pi / 2):
    # A flat faces south (-Y) so the composed fountain face reads from the south.
    radius = (flat * 0.5) / math.cos(math.pi / 8)
    pts = []
    for i in range(8):
        a = rotation - math.pi / 8 + i * (math.tau / 8)
        pts.append((math.cos(a) * radius, math.sin(a) * radius, z))
    return pts


def add_prism(name, flat, z0, z1, mat):
    bm = bmesh.new()
    top = [bm.verts.new(p) for p in octagon_verts(flat, z1)]
    bot = [bm.verts.new(p) for p in octagon_verts(flat, z0)]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(8):
        j = (i + 1) % 8
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    return mesh_object(name, bm, mat)


def add_ring(name, flat_out, flat_in, z0, z1, mat):
    bm = bmesh.new()
    ot = [bm.verts.new(p) for p in octagon_verts(flat_out, z1)]
    ob = [bm.verts.new(p) for p in octagon_verts(flat_out, z0)]
    it = [bm.verts.new(p) for p in octagon_verts(flat_in, z1)]
    ib = [bm.verts.new(p) for p in octagon_verts(flat_in, z0)]
    for i in range(8):
        j = (i + 1) % 8
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((ib[j], ib[i], it[i], it[j]))
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
        bm.faces.new((ib[i], ib[j], ob[j], ob[i]))
    return mesh_object(name, bm, mat)


def primitive(kind, name, mat, **kwargs):
    if kind == "cube":
        bpy.ops.mesh.primitive_cube_add(**kwargs)
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(**kwargs)
    elif kind == "uv":
        bpy.ops.mesh.primitive_uv_sphere_add(**kwargs)
    elif kind == "ico":
        bpy.ops.mesh.primitive_ico_sphere_add(**kwargs)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(**kwargs)
    else:
        raise ValueError(kind)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name
    if mat:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
    return obj


def build_ground(walk_mat, plaza_mat, curb_mat):
    bm = bmesh.new()
    s = HALF
    verts = [
        bm.verts.new((-s, -s, 0)),
        bm.verts.new((s, -s, 0)),
        bm.verts.new((s, s, 0)),
        bm.verts.new((-s, s, 0)),
    ]
    face = bm.faces.new(verts)
    uv = bm.loops.layers.uv.new("UVMap")
    tile = 0.6
    for loop in face.loops:
        x, y = loop.vert.co.x, loop.vert.co.y
        loop[uv].uv = ((x + s) / tile, (y + s) / tile)
    mesh_object("Paving", bm, walk_mat)

    primitive(
        "cylinder",
        "Plaza",
        plaza_mat,
        vertices=48,
        radius=PLAZA_R,
        depth=0.02,
        location=(0, 0, 0.011),
    )

    # Curb: outer face is the park boundary. Nothing is built outside it.
    bm = bmesh.new()
    outer = HALF
    inner = HALF - 0.22
    z0, z1 = 0.0, 0.14
    ring = []
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        ring.append((x, y))
    ob = [bm.verts.new((x * outer, y * outer, z0)) for x, y in ring]
    ot = [bm.verts.new((x * outer, y * outer, z1)) for x, y in ring]
    ib = [bm.verts.new((x * inner, y * inner, z0)) for x, y in ring]
    it = [bm.verts.new((x * inner, y * inner, z1)) for x, y in ring]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((it[i], it[j], ib[j], ib[i]))
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
        bm.faces.new((ib[i], ib[j], ob[j], ob[i]))
    mesh_object("Curb", bm, curb_mat)


def build_lawns(lawn_mat, bed_mat, hedge_mat):
    # Paths at 0, 45, 90... with 0 = east. Wedges sit between them.
    angles = [i * math.pi / 4 for i in range(8)]
    halves = []
    for i, ang in enumerate(angles):
        diag = i % 2 == 1
        halves.append(DIAG_HALF if diag else CARD_HALF)
    names = []
    for i in range(8):
        a0 = angles[i]
        a1 = angles[(i + 1) % 8]
        if a1 <= a0:
            a1 += math.tau
        lawn_wedge(i, a0, a1, halves[i], halves[(i + 1) % 8], lawn_mat)
        names.append(f"Lawn_{i:02d}")
    join(names, "Lawns")

    # One circular bed per wedge, on the bisector. Count and radii are estimated.
    bed_names = []
    for i in range(8):
        ang = (i + 0.5) * math.pi / 4
        radius = 20.5
        # Pull beds that would fall outside the lawn back inside the inset square.
        rmax = r_square(ang, LAWN_S - 2.2)
        radius = min(radius, rmax)
        loc = (math.cos(ang) * radius, math.sin(ang) * radius, 0.09)
        primitive(
            "cylinder",
            f"Bed_{i:02d}",
            bed_mat,
            vertices=20,
            radius=1.45,
            depth=0.12,
            location=(loc[0], loc[1], loc[2]),
        )
        bed_names.append(f"Bed_{i:02d}")
    join(bed_names, "Beds")

    # Clipped hedges seen along the east walk. Placement is estimated.
    hedge_names = []
    for i, y in enumerate((-8.0, 0.5, 9.0)):
        primitive(
            "cube",
            f"Hedge_{i:02d}",
            hedge_mat,
            size=1,
            location=(24.5, y, 0.45),
        )
        bpy.context.active_object.scale = (0.7, 3.2, 0.8)
        hedge_names.append(f"Hedge_{i:02d}")
    join(hedge_names, "Hedges")


def build_vegetation(crown_mat, trunk_mat, palm_mat):
    # Canopy blobs traced from green masses on the aerial. Sizes are estimated.
    # World meters, north +Y, from a curb-centered reading of aerial.jpeg.
    crowns = [
        ((-23.0, -21.0, 5.2), (7.5, 6.5, 3.6)),
        ((-13.0, -14.5, 4.8), (5.5, 4.8, 3.2)),
        ((22.5, -18.5, 5.0), (6.2, 5.4, 3.4)),
        ((-29.0, -8.5, 4.6), (4.8, 5.5, 3.0)),
        ((20.0, 16.5, 4.4), (5.2, 4.6, 3.0)),
        ((-17.5, 18.5, 4.2), (4.4, 4.0, 2.8)),
        ((16.0, 19.0, 3.8), (3.6, 3.2, 2.4)),
        ((26.0, -6.0, 4.0), (3.4, 3.8, 2.6)),
    ]
    names = []
    for i, (loc, scale) in enumerate(crowns):
        primitive("ico", f"Crown_{i:02d}", crown_mat, subdivisions=2, radius=1.0, location=loc)
        bpy.context.active_object.scale = scale
        names.append(f"Crown_{i:02d}")
    join(names, "Canopy")

    # Palms at the masses that read as palms on the aerial: north, northeast, west, east.
    palms = [
        (-6.5, 31.2, 12.5, 1.7),
        (9.2, 29.6, 9.5, 1.3),
        (-28.8, 5.2, 11.0, 1.6),
        (25.5, -1.5, 13.0, 1.9),
        (30.5, -18.0, 10.5, 1.5),
    ]
    trunks, fronds = [], []
    for i, (x, y, height, spread) in enumerate(palms):
        primitive(
            "cylinder",
            f"PalmTrunk_{i:02d}",
            trunk_mat,
            vertices=8,
            radius=0.28,
            depth=height,
            location=(x, y, height * 0.5),
        )
        trunks.append(f"PalmTrunk_{i:02d}")
        for k in range(6):
            ang = k * math.tau / 6
            primitive(
                "cone",
                f"Frond_{i:02d}_{k}",
                palm_mat,
                vertices=6,
                radius1=spread,
                radius2=0.05,
                depth=spread * 1.7,
                location=(
                    x + math.cos(ang) * spread * 0.35,
                    y + math.sin(ang) * spread * 0.35,
                    height - 0.2,
                ),
                rotation=(math.radians(62), 0, ang),
            )
            fronds.append(f"Frond_{i:02d}_{k}")
    join(trunks, "PalmTrunks")
    join(fronds, "PalmCrowns")


def build_furniture(bench_mat, seat_mat, stone_mat, metal_mat):
    bench_names = []
    n = 0
    # Along the inner part of the perimeter walk, parallel to each street.
    # Spacing is estimated. Corners are left open where the diagonal walks arrive.
    offsets = [-22, -13, -4, 5, 14, 23]
    specs = []
    for x in offsets:
        specs.append((x, 31.6, 0))  # north edge, facing south
        specs.append((x, -31.6, math.pi))
    for y in offsets:
        specs.append((31.6, y, math.pi / 2))
        specs.append((-31.6, y, -math.pi / 2))
    for x, y, yaw in specs:
        # Skip seats that would sit in a cardinal path mouth.
        if abs(x) < 2.2 and abs(abs(y) - 31.6) < 0.2:
            continue
        if abs(y) < 2.2 and abs(abs(x) - 31.6) < 0.2:
            continue
        primitive("cube", f"BenchSeat_{n:02d}", bench_mat, size=1, location=(x, y, 0.48))
        ob = bpy.context.active_object
        ob.scale = (0.95, 0.28, 0.06)
        ob.rotation_euler[2] = yaw
        bench_names.append(ob.name)
        primitive("cube", f"BenchInset_{n:02d}", seat_mat, size=1, location=(x, y, 0.52))
        ob = bpy.context.active_object
        ob.scale = (0.78, 0.18, 0.02)
        ob.rotation_euler[2] = yaw
        bench_names.append(ob.name)
        primitive("cube", f"BenchBack_{n:02d}", bench_mat, size=1, location=(x, y, 0.72))
        ob = bpy.context.active_object
        # Back is offset toward the curb (away from center).
        outward = Vector((x, y, 0)).normalized()
        ob.location = Vector((x, y, 0.72)) + outward * 0.16
        ob.scale = (0.95, 0.05, 0.28)
        ob.rotation_euler[2] = yaw
        bench_names.append(ob.name)
        for s in (-0.7, 0.7):
            along = Vector((-math.sin(yaw), math.cos(yaw), 0))
            loc = Vector((x, y, 0.24)) + along * s
            primitive(
                "cube",
                f"BenchLeg_{n:02d}_{int(s*10)}",
                bench_mat,
                size=1,
                location=loc,
            )
            ob = bpy.context.active_object
            ob.scale = (0.12, 0.16, 0.24)
            ob.rotation_euler[2] = yaw
            bench_names.append(ob.name)
        n += 1
    join(bench_names, "Benches")

    lamp_posts, lamp_heads = [], []
    li = 0
    lamp_offsets = [-24, -8, 8, 24]
    lamp_pos = []
    for x in lamp_offsets:
        lamp_pos.append((x, 33.4))
        lamp_pos.append((x, -33.4))
    for y in lamp_offsets:
        lamp_pos.append((33.4, y))
        lamp_pos.append((-33.4, y))
    for x, y in lamp_pos:
        primitive(
            "cylinder",
            f"LampPost_{li:02d}",
            stone_mat,
            vertices=10,
            radius=0.16,
            depth=2.7,
            location=(x, y, 1.35),
        )
        lamp_posts.append(f"LampPost_{li:02d}")
        primitive(
            "cube",
            f"LampHead_{li:02d}",
            metal_mat,
            size=1,
            location=(x, y, 2.85),
        )
        bpy.context.active_object.scale = (0.28, 0.28, 0.38)
        lamp_heads.append(f"LampHead_{li:02d}")
        li += 1
    join(lamp_posts, "LampPosts")
    join(lamp_heads, "LampHeads")

    # Four corner kiosks. Only two corners are clearly in the videos; the other two follow the corner type.
    kiosk_names = []
    for i, (x, y) in enumerate(((30.2, 30.2), (30.2, -30.2), (-30.2, 30.2), (-30.2, -30.2))):
        primitive(
            "cylinder",
            f"Kiosk_{i:02d}",
            metal_mat,
            vertices=8,
            radius=0.85,
            depth=2.3,
            location=(x, y, 1.15),
        )
        kiosk_names.append(f"Kiosk_{i:02d}")
        primitive(
            "cone",
            f"KioskRoof_{i:02d}",
            metal_mat,
            vertices=8,
            radius1=1.05,
            radius2=0.08,
            depth=0.55,
            location=(x, y, 2.5),
        )
        kiosk_names.append(f"KioskRoof_{i:02d}")
    join(kiosk_names, "Kiosks")


def build_fountain(dark, light, water_mat, metal_mat, stone):
    # Three shallow octagonal steps. Flat-to-flat grows outward.
    add_prism("FountainStep0", 14.4, 0.02, 0.17, dark)
    add_prism("FountainStep1", 13.0, 0.17, 0.32, dark)
    add_prism("FountainStep2", 11.6, 0.32, 0.47, dark)
    add_ring("FountainBowl", 10.2, 9.0, 0.47, 1.00, dark)
    add_ring("FountainRim", 10.45, 8.85, 1.00, 1.12, dark)
    add_prism("FountainWater", 8.7, 0.80, 0.84, water_mat)
    join(
        ["FountainStep0", "FountainStep1", "FountainStep2", "FountainBowl", "FountainRim"],
        "FountainBasin",
    )

    # Rock volume under the group. Overlapping lumps, not a carved surface.
    rock_names = []
    lumps = [
        ((0, 0.15, 1.45), (1.05, 0.85, 0.55)),
        ((0.35, 0.05, 1.7), (0.55, 0.5, 0.4)),
        ((-0.4, 0.1, 1.6), (0.5, 0.45, 0.38)),
    ]
    for i, (loc, scale) in enumerate(lumps):
        primitive("ico", f"Rock_{i}", light, subdivisions=1, radius=1.0, location=loc)
        bpy.context.active_object.scale = scale
        rock_names.append(f"Rock_{i}")

    # Neptune mass, facing south (-Y). Head is a plain sphere. The trident shaft
    # leaves the forearm; there is no hand.
    primitive("uv", "NeptuneLegs", light, radius=0.18, location=(0, -0.25, 1.85))
    bpy.context.active_object.scale = (0.55, 0.4, 0.85)
    rock_names.append("NeptuneLegs")
    primitive("uv", "NeptuneTorso", light, radius=0.26, location=(0, -0.32, 2.4))
    bpy.context.active_object.scale = (0.75, 0.48, 1.05)
    rock_names.append("NeptuneTorso")
    primitive("uv", "NeptuneHead", light, segments=12, ring_count=8, radius=0.16, location=(0, -0.38, 2.95))
    rock_names.append("NeptuneHead")
    primitive(
        "cylinder",
        "NeptuneArm",
        light,
        vertices=8,
        radius=0.07,
        depth=0.45,
        location=(0.22, -0.38, 2.7),
        rotation=(math.radians(-55), math.radians(10), 0),
    )
    rock_names.append("NeptuneArm")
    primitive(
        "cylinder",
        "TridentShaft",
        metal_mat,
        vertices=6,
        radius=0.035,
        depth=1.15,
        location=(0.32, -0.48, 3.25),
        rotation=(math.radians(-6), 0, math.radians(6)),
    )
    rock_names.append("TridentShaft")
    for i, dx in enumerate((-0.1, 0.0, 0.1)):
        primitive(
            "cylinder",
            f"TridentProng_{i}",
            metal_mat,
            vertices=5,
            radius=0.02,
            depth=0.28,
            location=(0.38 + dx, -0.58, 3.82),
        )
        rock_names.append(f"TridentProng_{i}")

    # Two sea-horse masses flanking the rock, east and west, lower than Neptune.
    for sign, tag in ((1, "E"), (-1, "W")):
        for k, (dy, dz, sc) in enumerate(((0.05, 1.65, 0.32), (-0.15, 1.95, 0.26), (0.2, 1.45, 0.24))):
            primitive(
                "uv",
                f"Horse_{tag}_{k}",
                light,
                radius=sc,
                location=(sign * 0.95, dy, dz),
            )
            rock_names.append(f"Horse_{tag}_{k}")

    # Four rim figures, one per quarter, seated on a sea-creature mass. No faces or hands.
    for i, ang in enumerate((math.pi / 2, 0, -math.pi / 2, math.pi)):
        # Midpoint of a flat is at radius flat/2.
        radius = 5.15
        x = math.cos(ang) * radius
        y = math.sin(ang) * radius
        primitive(
            "uv",
            f"Creature_{i}",
            light,
            radius=0.32,
            location=(x, y, 1.28),
        )
        bpy.context.active_object.scale = (1.35, 0.55, 0.42)
        bpy.context.active_object.rotation_euler[2] = ang
        rock_names.append(f"Creature_{i}")
        primitive(
            "uv",
            f"RimFigure_{i}",
            light,
            radius=0.2,
            location=(x, y, 1.62),
        )
        bpy.context.active_object.scale = (0.65, 0.5, 0.95)
        rock_names.append(f"RimFigure_{i}")
        primitive(
            "uv",
            f"RimHead_{i}",
            light,
            radius=0.1,
            location=(x, y, 1.88),
        )
        rock_names.append(f"RimHead_{i}")

    join(rock_names, "FountainSculpture")

    # Cluster lamp just south of the basin. Four globes: the stills do not settle 4 vs 5.
    # Off the south axis so the composed face stays visible. Four globes: 4 vs 5 is unknown.
    primitive(
        "cylinder",
        "ClusterPost",
        stone,
        vertices=8,
        radius=0.1,
        depth=3.1,
        location=(3.6, -8.2, 1.55),
    )
    globes = ["ClusterPost"]
    globe_mat = material("Globe", (0.75, 0.78, 0.8), 0.25)
    for i in range(4):
        ang = i * math.tau / 4
        primitive(
            "uv",
            f"Globe_{i}",
            globe_mat,
            radius=0.16,
            location=(3.6 + math.cos(ang) * 0.28, -8.2 + math.sin(ang) * 0.28, 3.25),
        )
        globes.append(f"Globe_{i}")
    join(globes, "ClusterLamp")


def shade_flat_except_sculpture():
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        if obj.name == "FountainSculpture" or obj.name in ("Canopy", "PalmCrowns"):
            for poly in obj.data.polygons:
                poly.use_smooth = True
        else:
            for poly in obj.data.polygons:
                poly.use_smooth = False


def add_lights_and_cameras():
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 30))
    sun = bpy.context.active_object
    sun.name = "Sun"
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(48), math.radians(8), math.radians(35))
    sun.data.angle = math.radians(2.5)

    def camera(name, loc, target, lens=35, ortho=None):
        cam = bpy.data.cameras.new(name)
        if ortho:
            cam.type = "ORTHO"
            cam.ortho_scale = ortho
        else:
            cam.type = "PERSP"
            cam.lens = lens
        cam.clip_start = 0.1
        cam.clip_end = 400
        obj = bpy.data.objects.new(name, cam)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = Vector(loc)
        direction = Vector(target) - obj.location
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return obj

    camera("PlanCam", (0, 0, 90), (0, 0, 0), ortho=80)
    camera("PerspectiveCam", (22, -40, 26), (0, 2, 1.0), lens=28)
    camera("FountainCam", (-3.2, -14.5, 3.4), (0.2, 0.2, 1.8), lens=48)


def apply_transforms():
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.select_set(True)
    if bpy.context.selected_objects:
        bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def render_to(camera_name, path, size):
    scene = bpy.context.scene
    scene.camera = bpy.data.objects[camera_name]
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)


def export():
    blend = os.path.join(OUT, "parque-sucre.blend")
    glb = os.path.join(OUT, "parque-sucre.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.export_scene.gltf(
        filepath=glb,
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
    print("SAVED", blend)
    print("SAVED", glb)


def main():
    os.makedirs(OUT, exist_ok=True)
    new_scene()
    walk = checker_material()
    plaza = material("PlazaStone", (0.50, 0.50, 0.48), 0.78)
    curb = material("Curb", (0.22, 0.22, 0.23), 0.6)
    lawn = material("Lawn", (0.28, 0.48, 0.16), 0.9)
    bed = material("Bed", (0.18, 0.38, 0.12), 0.9)
    hedge = material("Hedge", (0.45, 0.62, 0.16), 0.85)
    crown = material("Canopy", (0.16, 0.36, 0.12), 0.9)
    trunk = material("PalmTrunk", (0.38, 0.28, 0.16), 0.8)
    palm = material("PalmCrown", (0.12, 0.32, 0.10), 0.85)
    bench = material("Bench", (0.68, 0.67, 0.64), 0.55)
    seat = material("BenchInset", (0.55, 0.32, 0.28), 0.5)
    stone = material("LampStone", (0.72, 0.70, 0.64), 0.5)
    metal = material("Metal", (0.08, 0.08, 0.09), 0.35, metallic=0.6)
    basin = material("FountainStone", (0.16, 0.16, 0.17), 0.45)
    sculpture = material("Sculpture", (0.74, 0.75, 0.73), 0.42)
    water = material("Water", (0.55, 0.74, 0.70), 0.12)

    build_ground(walk, plaza, curb)
    build_lawns(lawn, bed, hedge)
    build_vegetation(crown, trunk, palm)
    build_furniture(bench, seat, stone, metal)
    build_fountain(basin, sculpture, water, metal, stone)
    shade_flat_except_sculpture()
    apply_transforms()
    add_lights_and_cameras()

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    print("MESHES", len(meshes))
    for obj in sorted(meshes, key=lambda o: o.name):
        print(f"  {obj.name:22} verts {len(obj.data.vertices):6}")

    render_to("PlanCam", os.path.join(OUT, "parque-sucre-plan.png"), (1400, 1400))
    render_to("PerspectiveCam", os.path.join(OUT, "parque-sucre-perspective.png"), (1600, 1000))
    render_to("FountainCam", os.path.join(OUT, "parque-sucre-fountain.png"), (1400, 1000))
    export()


if __name__ == "__main__":
    main()
