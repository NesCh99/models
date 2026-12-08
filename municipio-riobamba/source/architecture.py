"""Low-poly building batches, trim profiles, and self-contained PBR maps."""

import math
import struct
import zlib
from collections import defaultdict
from math import cos, pi, sin

import bpy
import numpy as np
from mathutils import Vector, geometry


PALETTES = {
    "Ochre plaster": ((198, 155, 94), .91, "plaster", 5.2),
    "Recess plaster": ((169, 127, 75), .93, "plaster", 5.2),
    "Party wall render": ((174, 151, 118), .94, "plaster", 5.2),
    "Ivory painted masonry": ((220, 216, 201), .82, "plaster", 3.2),
    "Warm-white mouldings": ((233, 228, 213), .75, "plaster", 3.2),
    "Gray-brown ashlar": ((104, 100, 89), .94, "stone", 2.8),
    "Dark timber": ((83, 55, 39), .69, "wood", 1.65),
    "Inset timber": ((101, 69, 45), .72, "wood", 1.65),
    "Gray painted timber": ((111, 109, 97), .76, "wood", 1.65),
    "Window glazing": ((44, 44, 44), .28, None, 1),
    "Window glazing warm": ((55, 48, 41), .33, None, 1),
    "Iron lettering": ((41, 35, 29), .47, None, 1),
    "Weathered clay tile": ((147, 122, 103), .89, "tile", 1.52),
    "Clay ridge cap": ((125, 99, 81), .90, "tile", 1.52),
    "Weathered flashing": ((106, 101, 88), .77, None, 1),
    "Crest - wine enamel": ((115, 32, 39), .48, None, 1),
    "Crest - blue rim": ((48, 62, 94), .53, None, 1),
    "Crest - bronze": ((151, 111, 62), .55, None, 1),
    "Crest - pale metal": ((191, 181, 154), .48, None, 1),
    "Crest - laurel": ((67, 87, 60), .68, None, 1),
}

MATS = {}
BUFFERS = defaultdict(list)


def write_png(path, pixels):
    """Write 8-bit RGB without requiring external image tools."""
    h, w, _ = pixels.shape

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    rows = b"".join(b"\x00" + row.tobytes() for row in pixels)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows, 7)) + chunk(b"IEND", b""))


def make_maps(directory, rgb, kind, seed):
    n = 512 if kind in {"tile", "stone"} else 256
    r = np.random.default_rng(seed)
    v, u = np.mgrid[0:n, 0:n] / n
    grit = r.normal(0, 1, (n, n))
    slow = sum(sin(k) * np.sin(2*pi*(i*u+j*v)+k)
               for i, j, k in [(1, 0, 1.8), (1, 2, 3.8), (3, 5, 6.3), (6, 4, .44), (8, 7, 2.7)])
    if kind == "plaster":
        tone = 1 + .009*slow + .014*grit + .009*np.sin(2*pi*(17*u-11*v))
        height = None
    elif kind == "wood":
        warp = .004*np.sin(2*pi*v) + .002*np.sin(2*pi*(2*v+u))
        grain = np.sin(2*pi*(24*(u+warp))) + .34*np.sin(2*pi*(53*(u+warp)))
        tone = 1 + .035*slow + .046*grain + .023*grit
        height = None
    elif kind == "stone":
        row = np.floor(7*v).astype(int)
        su = (5*u + .5*(row % 2) + .016*np.sin(2*pi*9*v)) % 5
        sv = (7*v + .008*np.sin(2*pi*6*u)) % 1
        edge = np.minimum.reduce([su % 1, 1-su % 1, sv, 1-sv])
        block = r.uniform(.89, 1.12, (7, 5))[row, su.astype(int) % 5]
        height = (.06 + .94*np.clip(edge/.055, 0, 1)) + .014*grit
        tone = block * (.73 + .27*np.clip(edge/.036, 0, 1)) + .026*slow + .035*grit
    else:
        col, row = np.floor(8*u).astype(int), np.floor(5*v).astype(int)
        su, sv = (8*u) % 1, (5*v) % 1
        barrel = np.cos(2*pi*(su-.5))
        overlap = np.clip((1-sv)/.085, 0, 1)
        var = r.uniform(.91, 1.10, (5, 8))[row, col]
        tone = var * (.90 + .106*barrel + .084*overlap) + .034*slow + .021*grit
        height = .54*barrel + .42*overlap + .16*sv + .007*grit
    color = np.asarray(rgb)[None, None, :] * tone[:, :, None]
    write_png(directory / "color.png", np.uint8(np.clip(color, 0, 255)))
    if height is not None:
        gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * -.79
        gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * .79
        normal = np.stack((gx, gy, np.ones_like(gx)), 2)
        normal /= np.linalg.norm(normal, axis=2, keepdims=True)
        write_png(directory / "normal.png", np.uint8(np.clip(127.5*normal+127.5, 0, 255)))
    return height is not None


def make_materials(directory):
    def linear(c):
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055)**2.4

    for seed, (name, (rgb, rough, kind, _)) in enumerate(PALETTES.items()):
        m = MATS[name] = bpy.data.materials.new(name)
        m.use_nodes = True
        m.use_backface_culling = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        color = (*[linear(c/255) for c in rgb], 1)
        m.diffuse_color = color
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = .38 if name == "Iron lettering" else 0
        if kind is None:
            continue
        folder = directory / str(seed)
        folder.mkdir()
        has_normal = make_maps(folder, rgb, kind, seed)

        def image_node(filename, label, space, location):
            image = bpy.data.images.load(str(folder / filename))
            image.name = name + " · " + label
            image.colorspace_settings.name = space
            image.pack()
            image.filepath = "//" + name.lower().replace(" ", "-") + "-" + filename
            node = nt.nodes.new("ShaderNodeTexImage")
            node.image = image
            node.location = location
            return node

        nt.links.new(image_node("color.png", "albedo", "sRGB", (-530, 230)).outputs["Color"],
                     bsdf.inputs["Base Color"])
        if has_normal:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.location = (-240, -100)
            nm.inputs["Strength"].default_value = .74 if kind == "tile" else .50
            nt.links.new(image_node("normal.png", "normal", "Non-Color", (-530, -90)).outputs["Color"],
                         nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


class Frame:
    def __init__(self, origin, along, depth):
        self.origin, self.along, self.depth = map(Vector, (origin, along, depth))

    def p(self, x, z, d):
        return self.origin + self.along*x + self.depth*d + Vector((0, 0, z))

    def normal(self, a, b):
        return self.along*a + Vector((0, 0, b))


def face(group, mat, points, outward=None, uv_axes=None):
    pts = [Vector(p) for p in points]
    n = sum((p.cross(q) for p, q in zip(pts, pts[1:] + pts[:1])), Vector())
    if n.length_squared < 1e-14:
        return
    if outward is not None and n.dot(Vector(outward)) < 0:
        pts.reverse()
        n.negate()
    if uv_axes is None:
        axis = max(range(3), key=lambda k: abs(n[k]))
        uv_axes = ((1, 0, 0), (0, 1, 0)) if axis == 2 else (
            ((0, 1, 0), (0, 0, 1)) if axis == 0 else ((1, 0, 0), (0, 0, 1)))
    scale = PALETTES[mat][3]
    axes = tuple(Vector(a) for a in uv_axes)
    uv = [tuple(p.dot(a)/scale for a in axes) for p in pts]
    if len(pts) > 4:
        for tri in geometry.tessellate_polygon([pts]):
            BUFFERS[group].append((mat, [tuple(pts[i]) for i in tri], [uv[i] for i in tri]))
    else:
        BUFFERS[group].append((mat, [tuple(p) for p in pts], uv))


def rect(a, b, j, k):
    return [(a, j), (b, j), (b, k), (a, k)]


def area(loop):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(loop, loop[1:] + loop[:1]))


def prism(group, mat, frame, path, near, far, holes=()):
    loops = [path if area(path) > 0 else path[::-1]]
    loops += [h if area(h) < 0 else h[::-1] for h in holes]
    mapped = [[Vector((x, z, 0)) for x, z in loop] for loop in loops]
    flat = [point for loop in loops for point in loop]
    if holes or len(path) > 4:
        tris = geometry.tessellate_polygon(mapped)
        for t in tris:
            for d, sign in ((near, -1), (far, 1)):
                face(group, mat, [frame.p(*flat[i], d) for i in t], sign*frame.depth)
    else:
        for d, sign in ((near, -1), (far, 1)):
            face(group, mat, [frame.p(*p, d) for p in flat], sign*frame.depth)
    for loop in loops:
        for (x, z), (xx, zz) in zip(loop, loop[1:] + loop[:1]):
            face(group, mat, [frame.p(x, z, near), frame.p(xx, zz, near),
                              frame.p(xx, zz, far), frame.p(x, z, far)],
                 frame.normal(zz-z, x-xx))


def block(g, m, fr, a, b, z0, z1, near, far):
    if b-a > 1e-5 and z1-z0 > 1e-5 and far-near > 1e-5:
        prism(g, m, fr, rect(a, b, z0, z1), near, far)


def arch(cx, half, spring, rise, n=12):
    return [(cx - half*cos(pi*i/n), spring + rise*sin(pi*i/n)) for i in range(n+1)]


def arched(cx, half, bottom, spring, rise, n=12):
    return [(cx-half, bottom), (cx+half, bottom)] + arch(cx, half, spring, rise, n)[::-1]


def ellipse(x, z, rx, rz, n=24):
    return [(x+rx*cos(2*pi*i/n), z+rz*sin(2*pi*i/n)) for i in range(n)]


def strip(g, m, fr, a, b, half, near, far):
    u = Vector((b[0]-a[0], b[1]-a[1])).normalized()
    side = (-u[1]*half, u[0]*half)
    path = [(p[0]+s*side[0], p[1]+s*side[1]) for p, s in ((a, 1), (a, -1), (b, -1), (b, 1))]
    prism(g, m, fr, path, near, far)


def ring(g, m, fr, cx, half, spring, rise, thick, near, far, n=10, joints=False):
    inside = arch(cx, half, spring, rise, n)
    outside = arch(cx, half+thick, spring, rise+thick, n)
    if not joints:
        prism(g, m, fr, outside + inside[::-1], near, far)
        return
    for i in range(n):
        lerp = lambda a, b, t: tuple(x*(1-t)+y*t for x, y in zip(a, b))
        f = .026
        poly = [lerp(inside[i], inside[i+1], f), lerp(inside[i+1], inside[i], f),
                lerp(outside[i+1], outside[i], f), lerp(outside[i], outside[i+1], f)]
        prism(g, m, fr, poly, near - (.023 if i == n//2 else 0), far)


def lathe(g, m, fr, x, depth, profile, n=6, caps=True):
    rings = [[fr.p(x+r*cos(2*pi*i/n), z, depth+r*sin(2*pi*i/n))
              for i in range(n)] for r, z in profile]
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            k = (i+1) % n
            mid = (a[i]+a[k]+b[i]+b[k])/4
            radial = mid - fr.p(x, mid.z, depth)
            pts = [a[i], a[k], b[k], b[i]]
            face(g, m, [p for j, p in enumerate(pts) if not j or (p-pts[j-1]).length > 1e-6], radial)
    if caps:
        for loop, sign in ((rings[0], -1), (rings[-1], 1)):
            face(g, m, loop, (0, 0, sign))


def finish(collection, root):
    meshes = []
    for group, records in BUFFERS.items():
        verts, polygons, material_ids, uv_loops, indexes = [], [], [], [], {}
        used = sorted({item[0] for item in records})
        slots = {key: i for i, key in enumerate(used)}
        for material, points, uvs in records:
            poly = []
            for point in points:
                # Weld exact positions; preserve different UVs on each corner.
                key = tuple(round(v, 6) for v in point)
                if key not in indexes:
                    indexes[key] = len(verts)
                    verts.append(point)
                poly.append(indexes[key])
            if len(set(poly)) != len(poly):
                raise ValueError(f"Collapsed polygon in {group}: {points}")
            polygons.append(poly)
            uv_loops.extend(uvs)
            material_ids.append(slots[material])
        mesh = bpy.data.meshes.new(group)
        mesh.from_pydata(verts, [], polygons)
        if mesh.validate(verbose=True):
            raise RuntimeError(f"Invalid source mesh: {group}")
        for key in used:
            mesh.materials.append(MATS[key])
        for poly, index in zip(mesh.polygons, material_ids):
            poly.material_index = index
        uv = mesh.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", [val for pair in uv_loops for val in pair])
        mesh.update()
        obj = bpy.data.objects.new(group, mesh)
        collection.objects.link(obj)
        obj.parent = root
        meshes.append(obj)
    return meshes
