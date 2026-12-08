"""Procedural reconstruction of the fountain in Parque Sucre, Riobamba.

Coordinates are east (+X), north (+Y), and up (+Z), in metres. Call
build_fountain() from Blender; it adds meshes to the active scene and returns
the new fountain collection. There is no import-time scene work.
"""

from math import cos, pi, sin, sqrt
from random import Random

import bpy
import bmesh
from mathutils import Euler, Vector
from mathutils.noise import noise_vector


TAU = 2 * pi
STEP_DIAMETER = 9.60  # Opposite corners of the lowest step.
WATER_Z = 0.965
OCTAGON = tuple(Vector((cos(pi / 8 + i * pi / 4), sin(pi / 8 + i * pi / 4)))
                for i in range(8))


def _material(name, color, roughness, metallic=0, colored=False):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if colored:
        tint = material.node_tree.nodes.new("ShaderNodeVertexColor")
        tint.layer_name = "Surface"
        material.node_tree.links.new(tint.outputs["Color"], shader.inputs["Base Color"])
    return material


class _Mesh:
    """Accumulate closed lofts and freeform surfaces without scene operators."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.slots = []

    def add(self, vertices, faces, slot=0):
        start = len(self.vertices)
        self.vertices.extend(Vector(v) for v in vertices)
        self.faces.extend(tuple(start + i for i in face) for face in faces)
        self.slots.extend([slot] * len(faces))

    def rings(self, rings, closed=False, caps=True, slot=0):
        n = len(rings[0])
        m = len(rings)
        faces = [(j * n + i, j * n + (i + 1) % n,
                  ((j + 1) % m) * n + (i + 1) % n, ((j + 1) % m) * n + i)
                 for j in range(m if closed else m - 1) for i in range(n)]
        if not closed and caps:
            faces += [tuple(reversed(range(n))), tuple(range((m - 1) * n, m * n))]
        self.add([p for ring in rings for p in ring], faces, slot)

    def sweep(self, sections, sides=14, axis=(1, 0, 0), slot=0):
        """Oval cross-sections along a centerline; radii follow the given axis."""
        p = [Vector(s[:3]) for s in sections]
        rings = []
        for i, section in enumerate(sections):
            t = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
            u = Vector(axis) - t * t.dot(Vector(axis))
            if u.length < 0.001:
                u = t.cross(Vector((0, 0, 1)))
            u.normalize()
            v = t.cross(u)
            a, b = section[3:]
            rings.append([p[i] + a * cos(j * TAU / sides) * u
                          + b * sin(j * TAU / sides) * v for j in range(sides)])
        self.rings(rings, slot=slot)

    def mass(self, center, size, angles=(0, 0, 0), slot=0):
        """A low-order sculpting volume, normally fused into neighbouring volumes."""
        mat = Euler(angles).to_matrix()
        rings = []
        for i in range(1, 10):
            phi = pi * i / 10 - pi / 2
            rings.append([Vector(center) + mat @ Vector((
                size[0] * cos(phi) * cos(j * TAU / 16),
                size[1] * cos(phi) * sin(j * TAU / 16),
                size[2] * sin(phi))) for j in range(16)])
        self.rings(rings, slot=slot)

    def shifted(self, transform):
        self.vertices = [Vector(transform(*v)) for v in self.vertices]
        return self


class _Builder:
    def __init__(self, x, y, z):
        self.offset = (x, y, z)
        self.root = bpy.data.collections.new("Parque Sucre | Fountain")
        bpy.context.scene.collection.children.link(self.root)
        self.stone = self.collection("01 | Octagonal masonry")
        self.sculpture = self.collection("02 | Central sculptural group")
        self.rim = self.collection("03 | Four putti and sea creatures")
        self.water = self.collection("04 | Water and plumbing")
        self.rng = Random(31076)
        self.m = {
            "step": _material("Sucre | Grey andesite paving", (.22, .212, .204), .82, colored=True),
            "wall": _material("Sucre | Dark moulded stone", (.135, .125, .113), .68, colored=True),
            "lining": _material("Sucre | Mineral blue basin lining", (.25, .44, .42), .8, colored=True),
            "rock": _material("Sucre | Pale tufa and rock mortar", (.30, .29, .263), .86, colored=True),
            "cast": _material("Sucre | Weathered grey sculptural casting", (.275, .293, .286), .48, .24, True),
            "staff": _material("Sucre | Grey trident casting", (.246, .264, .255), .39, .38, True),
            "pool": _material("Sucre | Shallow cyan water", (.29, .57, .56), .24, .12, True),
            "jet": _material("Sucre | Fine water and bubbles", (.49, .72, .70), .20, .09),
            "ripples": _material("Sucre | Subtle disturbed water", (.33, .61, .597), .19, .10),
            "bronze": _material("Sucre | Dark nozzle fittings", (.11, .083, .05), .48, .48),
            "mouth": _material("Sucre | Open plumbing throats", (.020, .024, .022), .86),
            "inset": _material("Sucre | Dark turquoise mineral inset", (.028, .267, .237), .35),
        }

    def collection(self, name):
        col = bpy.data.collections.new(name)
        self.root.children.link(col)
        return col

    def bake(self, obj):
        depsgraph = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), depsgraph=depsgraph)
        old = obj.data
        obj.modifiers.clear()
        obj.data = mesh
        bpy.data.meshes.remove(old)
        mesh.name = obj.name

    def make(self, name, data, collection, materials, *, bevel=0, voxel=0, smooth=False,
             color=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(data.vertices, [], data.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        for key in materials:
            mesh.materials.append(self.m[key])
        if len(materials) > 1:
            mesh.polygons.foreach_set("material_index", data.slots)
        if voxel:
            remesh = obj.modifiers.new("Fused sculptural masses", "REMESH")
            remesh.mode = "VOXEL"
            remesh.voxel_size = voxel
            soften = obj.modifiers.new("Soften casting joins", "SMOOTH")
            soften.factor = .82
            soften.iterations = 4
            simplify = obj.modifiers.new("Retain silhouette and carved details", "DECIMATE")
            simplify.ratio = .45
            self.bake(obj)
            _prune_voxel_specks(obj.data)
        if bevel:
            edge = obj.modifiers.new("Worn arrises", "BEVEL")
            edge.width = bevel
            edge.segments = 2
            self.bake(obj)
        mesh = obj.data
        if smooth:
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        if color:
            attribute = mesh.color_attributes.new(name="Surface", type="FLOAT_COLOR", domain="POINT")
            colors = [value for v in mesh.vertices for value in (*color(*v.co), 1.)]
            attribute.data.foreach_set("color", colors)
        obj.location = self.offset
        return obj


def _prune_voxel_specks(mesh):
    """Keep the solid casting; discard tiny grid slivers from voxel fusion."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    remaining = set(bm.verts)
    crumbs = []
    while remaining:
        seed = remaining.pop()
        stack, piece = [seed], [seed]
        while stack:
            vert = stack.pop()
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other in remaining:
                    remaining.remove(other)
                    stack.append(other)
                    piece.append(other)
        if len(piece) < 30:
            crumbs.extend(piece)
    if crumbs:
        bmesh.ops.delete(bm, geom=crumbs, context="VERTS")
        bm.to_mesh(mesh)
        mesh.update()
    bm.free()


def _hue(base, amount):
    return tuple(max(.006, min(.96, c * amount)) for c in base)


def _cast_color(x, y, z):
    p = Vector((x, y, z))
    wide = noise_vector(p * 4.9)[0]
    fine = noise_vector(p * 41)[1]
    stains = max(0, noise_vector(p * 14 + Vector((23, 8, 1)))[2] - .12)
    return _hue((.303, .323, .319), 1 + .34 * wide + .15 * fine - .45 * stains)


def _stone_color(base, variation):
    def color(x, y, z):
        p = Vector((x, y, z))
        return _hue(base, 1 + variation * noise_vector(p * 6)[0]
                    + .15 * noise_vector(p * 47)[2] + .10 * sin(x * 13 + y * 18 + z * 39))
    return color


def _tufa_color(base):
    def color(x, y, z):
        p = Vector((x, y, z))
        large = noise_vector(p * 7.4)
        pores = noise_vector(p * 56)
        streak = noise_vector(Vector((x*14, y*14, z*3.1)))[2]
        warm = max(0., large[1] + .10) * .10
        shade = 1 + .30*large[0] + .17*streak + .27*pores[0] - .41*max(0., pores[2]-.23)
        return _hue((base*(1+warm), base*.966, base*(.902-warm)), shade)
    return color


def _oct_ring(r, z):
    return [(v.x * r, v.y * r, z) for v in OCTAGON]


def _wall_strip(data, profile, side, t0, t1, slot=0):
    a, b = OCTAGON[side], OCTAGON[(side + 1) % 8]
    q, r = a.lerp(b, t0), a.lerp(b, t1)
    # Each extrusion cross-section runs round the moulding clockwise in the
    # radius/elevation plane, with the polygon side as its sweep direction.
    def section(v):
        return [(v.x * rad, v.y * rad, z) for rad, z in profile]
    data.rings([section(q), section(r)], slot=slot)


def _masonry(b):
    rng = b.rng
    outer = STEP_DIAMETER / 2
    for level, (r, inside, bottom, top) in enumerate((
        (outer, 4.245, 0, .185), (4.257, 3.802, .185, .37), (3.814, 3.270, .37, .555)
    ), 1):
        body = _Mesh()
        body.rings([_oct_ring(r - .020, bottom), _oct_ring(r - .020, top - .015)])
        b.make(f"Step {level} | recessed continuous bed", body, b.stone, ["wall"],
               color=_stone_color((.127, .117, .109), .23))
        treads = [_Mesh() for _ in range(7)]
        for side in range(8):
            count = 10 if level == 1 else 9
            cuts = [0.] + [(i + rng.uniform(-.26, .26)) / count for i in range(1, count)] + [1.]
            for left, right in zip(cuts, cuts[1:]):
                h = top + rng.uniform(-.002, .002)
                profile = [(inside - .026, h - .050), (inside - .026, h),
                           (r - .013, h), (r, h - .012), (r, h - .031),
                           (r - .026, h - .043), (r - .025, bottom + .009),
                           (r - .042, bottom + .003), (inside - .019, bottom + .003)]
                _wall_strip(rng.choice(treads), profile, side,
                            left + .0007 if left else 0., right - .0007 if right < 1 else 1.)
        for i, tread in enumerate(treads):
            base = (.166 + i * .011, .160 + i * .010, .153 + i * .009)
            b.make(f"Step {level} | dressed blocks {i + 1}", tread, b.stone, ["step"],
                   color=_stone_color(base, .25))

    profile = [
        (3.14, .552), (3.44, .552), (3.47, .566), (3.47, .589),
        (3.41, .606), (3.41, .626), (3.45, .640), (3.455, .660),
        (3.428, .682), (3.38, .694), (3.36, .728), (3.34, .800),
        (3.332, .874), (3.348, .924), (3.384, .942), (3.407, .971),
        (3.395, .996), (3.370, 1.004), (3.395, 1.026), (3.439, 1.035),
        (3.451, 1.092), (3.429, 1.120), (3.393, 1.127), (3.155, 1.127),
        (3.130, 1.102), (3.150, 1.031), (3.192, .970), (3.218, .864),
        (3.194, .790), (3.136, .590),
    ]
    wall = [_Mesh() for _ in range(4)]
    piers = _Mesh()
    for side in range(8):
        cuts = (.035, .277, .518, .756, .965)
        for left, right in zip(cuts, cuts[1:]):
            _wall_strip(rng.choice(wall), profile[::-1], side, left + .00075, right - .00075)
        # The corner blocks share the wall's profile but project as short pilasters.
        for t0, t1 in ((0, .043), (.957, 1)):
            corner = [(r + (.062 if i < 23 else -.023), z + (.018 if z > 1.025 else 0))
                      for i, (r, z) in enumerate(profile)]
            _wall_strip(piers, corner[::-1], side, t0, t1)
    for i, mesh in enumerate(wall):
        if mesh.vertices:
            v = .089 + .009 * i
            b.make(f"Basin | moulded andesite panels {i + 1}", mesh, b.stone, ["wall"],
                   color=_stone_color((v, v * .92, v * .82), .36))
    b.make("Basin | projecting octagonal corner blocks", piers, b.stone, ["wall"],
           color=_stone_color((.134, .124, .112), .25))

    lining = _Mesh()
    lining.rings([_oct_ring(r, z) for r, z in [
        (3.18, .66), (3.238, .793), (3.255, .855), (3.231, .919),
        (3.180, 1.003), (3.141, 1.051), (3.149, 1.104)]], caps=False)
    lining.faces = [tuple(reversed(face)) for face in lining.faces]
    floor = _Mesh()
    floor.rings([_oct_ring(3.21, .562), _oct_ring(3.21, .690)])
    lining.add(floor.vertices, floor.faces)
    b.make("Basin | exposed mineral lining and floor", lining, b.stone, ["lining"],
           color=_stone_color((.265, .385, .352), .31))


def _rock_chunk(data, rng, center, width, depth, height, samples=8):
    px, py, pz = center
    phase = rng.uniform(0, TAU)
    seed = rng.uniform(3, 300)
    rings_profile = ((.38, -.52), (.73, -.43), (.98, -.30), (1, -.14),
                     (.96, .05), (.925, .215), (.79, .374), (.53, .47), (.34, .51))
    lobes = [rng.uniform(.8, 1.15) for _ in range(samples)]
    summit = [rng.uniform(-.135, .12) for _ in range(samples)]
    rings = []
    for level, (radius, z) in enumerate(rings_profile):
        ring = []
        for i in range(samples*2):
            step = i*.5
            f = step % 1
            j, k = int(step), (int(step)+1) % samples
            a = phase + TAU * (step + .13*sin(level)) / samples
            v = Vector((cos(a)*1.8 + seed, sin(a)*1.8, z*3 + seed))
            n = noise_vector(v)
            grit = noise_vector(v*3.75)
            r = radius * ((1-f)*lobes[j] + f*lobes[k] + .22*n[0] - .13*f + .095*grit[0])
            ring.append((px + width * (r*cos(a) + z*.16), py + depth * r*sin(a),
                         pz + height * (z + .66*((1-f)*summit[j] + f*summit[k])
                                        + .13*n[1] + .056*grit[1])))
        rings.append(ring)
    data.rings(rings)


def _rock(b):
    rng = b.rng
    core = _Mesh()
    rows = [(1.025, .694), (1.025, .98), (.920, 1.225), (.830, 1.453),
            (.746, 1.673), (.704, 1.892), (.610, 2.092), (.551, 2.236), (.460, 2.324)]
    rings = []
    for j, (r, z) in enumerate(rows):
        rings.append([(r * dx * cos(a) + .051 * sin(1.7 * j),
                       r * dy * sin(a) - .04 * j / 8,
                       z + rng.uniform(-.059, .059))
                      for i in range(23) for a in [TAU * (i + (j % 2) * .32) / 23]
                      for dx, dy in [(rng.uniform(.91, 1.05), rng.uniform(.89, 1.07))]])
    core.rings(rings)
    chunks = [_Mesh() for _ in range(6)]
    for j, (r, z) in enumerate(rows[1:]):
        count = round(12 * r + 5)
        for i in range(count):
            a = TAU * (i + .46 * (j % 2) + rng.uniform(-.20, .20)) / count
            rr = r * rng.uniform(.87, .98)
            width = rng.uniform(.095, .227) * (1 if z < 1.9 else 1.12)
            _rock_chunk(rng.choice(chunks), rng,
                        (rr * cos(a) + .035 * sin(1.7 * (j + 1)), rr * sin(a),
                         z + rng.uniform(-.091, .061)),
                        width, width * rng.uniform(.74, 1.36), rng.uniform(.14, .34),
                        rng.choice((6, 7, 8)))
    for _ in range(130):
        j = rng.randrange(1, len(rows) - 1)
        f = rng.random()
        r = (1-f)*rows[j][0] + f*rows[j+1][0]
        z = (1-f)*rows[j][1] + f*rows[j+1][1]
        a = rng.uniform(0, TAU)
        rr = r * rng.uniform(.94, 1.02)
        width = rng.uniform(.037, .087)
        _rock_chunk(rng.choice(chunks), rng, (rr*cos(a), rr*sin(a), z),
                    width, width*.92, width*rng.uniform(1.05, 2.23), 5)
    b.make("Central pedestal | battered tufa outcrop", core, b.sculpture, ["rock"],
           color=_tufa_color(.221))
    for i, mesh in enumerate(chunks):
        s = .253 + i * .025
        b.make(f"Central pedestal | angular rock strata {i + 1}", mesh, b.sculpture, ["rock"],
               smooth=True, color=_tufa_color(s))


def _curl(data, center, radius, depth, a0=0., turns=1.05, taper=.025, ellipse=1.):
    """A carved comma of hair lying on the local X/Z plane."""
    x, y, z = center
    sections = []
    for j in range(15):
        t = j / 14
        a = a0 + TAU * turns * t
        r = radius * (1 - .76 * t)
        width = taper * (.96 + .28 * sin(pi * t) - .68 * t)
        sections.append((x + ellipse * r * cos(a), y + depth * sin(pi * t),
                         z + r * sin(a), width, width * .81))
    data.sweep(sections, 9, axis=(0, 1, 0))


def _head(data, rng, adult):
    # A head in a standard local frame, face forward (+Y); transform after modelling.
    width = .103 if adult else .112
    data.sweep([(0, -.006, -.121, .043, .048), (0, .006, -.106, .067, .071),
                (0, -.005, -.075, width * .86, .087),
                (0, -.010, -.037, width * .98, .091),
                (0, -.018, .020, width, .101),
                (0, -.025, .061, width * .96, .098),
                (0, -.027, .093, width * .77, .077),
                (0, -.025, .112, width * .45, .053),
                (0, -.026, .120, .014, .022)], 24)
    for sign in (-1, 1):
        data.mass((sign * width * .88, -.002, -.022), (.021, .034, .043), (.16, 0, 0))
        data.sweep([(sign * .072, .043, -.067, .020, .020),
                    (sign * .065, .061, -.036, .031, .026),
                    (sign * .056, .064, -.020, .035, .022)], 12)
        data.sweep([(sign * .014, .071, .010, .010, .011),
                    (sign * .029, .085, .021, .018, .014),
                    (sign * .051, .082, .026, .016, .014),
                    (sign * .073, .063, .017, .012, .012),
                    (sign * .086, .044, .008, .006, .007)], 12, (0, 0, 1))
        data.sweep([(sign * .018, .079, -.014, .005, .006),
                    (sign * .034, .087, -.009, .008, .006),
                    (sign * .054, .081, -.011, .007, .005),
                    (sign * .070, .067, -.017, .005, .005)], 10, (0, 0, 1))
    data.sweep([(0, .078, .025, .015, .016), (0, .089, .002, .016, .018),
                (0, .105, -.021, .018, .021), (0, .109, -.039, .026, .021),
                (0, .085, -.052, .022, .017)], 16)
    for s in (-1, 1):
        data.mass((s * .019, .089, -.040), (.012, .018, .010))
    data.sweep([(-.036, .076, -.068, .006, .009), (-.018, .090, -.066, .007, .012),
                (0, .093, -.069, .006, .011), (.018, .089, -.067, .007, .012),
                (.036, .075, -.068, .006, .009)], 10, (0, 0, 1))
    data.mass((0, .079, -.087), (.029, .015, .012))

    for j in range(5):
        lat = .19 + .278 * j
        count = (13, 14, 14, 11, 6)[j]
        for i in range(count):
            a = (i + .42 * (j % 2)) * TAU / count
            # Low curls only at temples and nape, not on the forehead.
            if j < 2 and sin(a) > .52:
                continue
            r = width * cos(lat)
            cx, cy = r * cos(a), -.027 + .105 * cos(lat) * sin(a)
            cz = .010 + .110 * sin(lat) - (.042 if j == 0 else 0)
            lock = _Mesh()
            _curl(lock, (0, 0, 0), rng.uniform(.023, .039), .017,
                  rng.uniform(0, TAU), rng.uniform(.72, 1.11), rng.uniform(.013, .020))
            # Rotate the curl's face normal from +Y to the scalp normal.
            ca, sa = cos(a - pi / 2), sin(a - pi / 2)
            lock.shifted(lambda x, y, z: (cx + ca*x - sa*y, cy + sa*x + ca*y, cz + z))
            data.add(lock.vertices, lock.faces)
    if adult:
        data.sweep([(0, .021, -.225, .016, .023), (0, .045, -.197, .047, .035),
                    (0, .062, -.148, .074, .041), (0, .057, -.111, .088, .042),
                    (0, .052, -.082, .078, .034)], 22)
        for s in (-1, 1):
            for j in range(4):
                for i in range(3 - j // 2):
                    _curl(data, (s * (.020 + i*.027 - j*.004), .084 - .006*i - .007*j,
                                 -.097 - .035*j + .014*i),
                          .029 - .003*j, .017, 1.2 + s * (i*.41 - j*.25), 1.05, .014)
            data.sweep([(s*.005, .105, -.056, .008, .010),
                        (s*.022, .100, -.063, .012, .013),
                        (s*.038, .091, -.072, .011, .012),
                        (s*.059, .075, -.077, .006, .009)], 12, (0, 0, 1))


def _hand(data, wrist, palm, inwards, digit=.022, grasp=True):
    """Sculpt joined knuckles, four bent fingers, and an opposed thumb."""
    wrist, palm, side = Vector(wrist), Vector(palm), Vector(inwards).normalized()
    along = (palm - wrist).normalized()
    spread = along.cross(side).normalized()
    if spread.length < .1:
        spread = Vector((1, 0, 0))
    side = spread.cross(along).normalized()
    def sec(p, a, b):
        return (*p, a, b)
    data.sweep([sec(wrist - along * digit, digit * 1.65, digit * 1.25),
                sec(wrist, digit * 1.86, digit * 1.26),
                sec(palm, digit * 2.03, digit * 1.17),
                sec(palm + along * digit * .58, digit * 1.8, digit * .99)],
               16, spread)
    for i, length in enumerate((2.3, 2.76, 2.65, 2.09)):
        base = palm + spread * ((i - 1.5) * digit * .96)
        tip = along * digit * length
        curl = side * digit * (1.65 if grasp else .48)
        data.sweep([sec(base, digit * .57, digit * .55),
                    sec(base + .53*tip + .06*curl, digit*.55, digit*.51),
                    sec(base + .81*tip + .42*curl, digit*.48, digit*.46),
                    sec(base + (.74 if grasp else 1.)*tip + curl, digit*.35, digit*.34)],
                   10, spread)
    root = wrist - spread * (digit * 1.16) + along * (digit * .86)
    data.sweep([sec(root, digit*.76, digit*.78),
                sec(root - spread*digit*.56 + along*digit*.9 + side*digit*.77,
                    digit*.65, digit*.67),
                sec(root + along*digit*1.74 + side*digit*1.10,
                    digit*.53, digit*.52),
                sec(root + spread*digit*.65 + along*digit*2.00 + side*digit*1.25,
                    digit*.38, digit*.40)], 10, spread)


def _foot(data, ankle, toe_end, width=.076):
    ankle, toe_end = Vector(ankle), Vector(toe_end)
    d = (toe_end - ankle).normalized()
    across = Vector((-d.y, d.x, 0)).normalized()
    sec = lambda p, a, b: (*p, a, b)
    data.sweep([sec(ankle + Vector((0, 0, .043)), width*.62, width*.64),
                sec(ankle, width*.70, width*.63),
                sec(ankle.lerp(toe_end, .40), width*.77, width*.51),
                sec(ankle.lerp(toe_end, .70), width, width*.40),
                sec(ankle.lerp(toe_end, .87), width*.82, width*.32)], 16, across)
    for j in range(5):
        p = ankle.lerp(toe_end, .76) + across * ((j - 2) * width * .37)
        q = toe_end - d*width*(.02 + .13*j) + across * ((j - 2) * width * .365)
        r = width*(.271 - .024*j)
        data.sweep([sec(p, r, r*.90), sec(p.lerp(q, .65), r*.90, r*.79),
                    sec(q, r*.56, r*.53)], 9, across)


def _neptune(b):
    figure = _Mesh()
    # Local +Y faces west in the park. The shoulders twist toward the lifted
    # arm; the right knee is drawn high while the opposite foot hangs down.
    figure.sweep([(0, .017, 2.673, .165, .132), (.007, -.006, 2.773, .222, .167),
                  (-.019, -.027, 2.883, .224, .155), (-.071, -.053, 3.016, .212, .145),
                  (-.094, -.072, 3.159, .242, .171), (-.104, -.075, 3.281, .298, .184),
                  (-.129, -.081, 3.409, .298, .152), (-.142, -.087, 3.464, .187, .116),
                  (-.156, -.084, 3.484, .120, .098)], 30)
    for sign in (-1, 1):
        figure.mass((-.103 + sign*.139, .051, 3.289 + sign*-.036),
                    (.157, .092, .095), (.11, -.22*sign, -.11*sign))
        figure.mass((-.103 + sign*.133, -.173, 3.283 + sign*-.036),
                    (.143, .075, .152), (.14, -.25*sign, -.18*sign))
        for j in range(3):
            figure.mass((-.076 + sign*.057, .061, 3.126 - j*.076),
                        (.081, .073, .082), (.23, 0, -.1*sign))
    figure.sweep([(-.134, -.067, 3.370, .126, .105),
                  (-.147, -.040, 3.494, .095, .083), (-.133, .013, 3.609, .092, .088),
                  (-.125, .024, 3.664, .103, .091)], 22)
    head = _Mesh()
    _head(head, b.rng, True)
    head_turn = Euler((-.16, -.19, .30)).to_matrix()
    head.shifted(lambda x, y, z: Vector((-.125, .067, 3.689)) + head_turn @ Vector((x*1.36, y*1.34, z*1.29)))
    figure.add(head.vertices, head.faces)

    figure.sweep([(-.297, -.083, 3.335, .118, .122), (-.422, -.075, 3.430, .133, .116),
                  (-.531, -.032, 3.504, .112, .100), (-.664, .014, 3.596, .087, .083),
                  (-.735, .065, 3.659, .077, .071), (-.800, .091, 3.760, .078, .069),
                  (-.851, .111, 3.875, .063, .057), (-.887, .118, 3.977, .047, .043),
                  (-.909, .122, 4.028, .040, .036)], 20, (0, 1, 0))
    figure.sweep([(.090, -.064, 3.321, .119, .116), (.196, -.045, 3.258, .123, .113),
                  (.281, .034, 3.177, .100, .094), (.314, .145, 3.155, .084, .073),
                  (.281, .255, 3.195, .087, .071), (.210, .331, 3.259, .077, .062),
                  (.066, .356, 3.305, .057, .048), (-.055, .365, 3.350, .048, .040)], 20)
    _hand(figure, (-.903, .125, 4.016), (-.933, .124, 4.099), (.89, -.34, -.22), .022)
    _hand(figure, (-.044, .365, 3.350), (-.137, .365, 3.375), (-.24, -.82, -.53), .023)

    # The long lower leg is intentionally integrated into the hip and foot.
    figure.sweep([(-.078, .031, 2.772, .174, .169), (-.151, .191, 2.765, .164, .160),
                  (-.204, .354, 2.699, .149, .141), (-.234, .551, 2.592, .113, .118),
                  (-.250, .621, 2.505, .105, .099), (-.259, .637, 2.412, .097, .099),
                  (-.276, .660, 2.318, .101, .089), (-.290, .718, 2.194, .070, .071),
                  (-.305, .759, 2.084, .052, .053), (-.323, .777, 2.025, .049, .049)], 22)
    _foot(figure, (-.323, .777, 2.025), (-.388, .974, 1.978))
    figure.sweep([(.118, -.020, 2.762, .155, .163), (.241, -.011, 2.844, .156, .157),
                  (.348, .001, 2.982, .143, .134), (.487, .017, 3.102, .111, .103),
                  (.555, .073, 3.126, .094, .092), (.588, .121, 3.063, .089, .091),
                  (.604, .166, 2.964, .097, .087), (.642, .198, 2.839, .079, .071),
                  (.688, .235, 2.722, .050, .049), (.695, .252, 2.662, .047, .046)], 22)
    _foot(figure, (.695, .246, 2.665), (.783, .423, 2.614), .066)
    figure.shifted(_central_coords)
    b.make("Neptune | seated figure, face, hands and feet", figure, b.sculpture, ["cast"],
           voxel=.009, smooth=True, color=_cast_color)
    _trident(b)


def _central_coords(x, y, z):
    return -y, x, z


def _trident(b):
    # The photographs show the three barbed blades next to the knees,
    # not at the elevated, blunt end of the shaft.
    mesh = _Mesh()
    low, high = Vector((.378, .525, 2.710)), Vector((-1.359, -.018, 4.555))
    axis = (high - low).normalized()
    # The raised grip is significantly above the low grip and the barbs.
    coords = [(0, .035), (.035, .045), (.095, .027), (2.31, .024),
              (2.56, .025), (2.57, .034), (2.61, .044), (2.65, .041), (2.683, .018)]
    mesh.sweep([(*(low + axis * t), r, r) for t, r in coords], 16, (0, 1, 0))
    across = Vector((axis.z, 0, -axis.x)).normalized()
    normal = axis.cross(across)
    def pos(t, s=0., lift=0.):
        return low + axis*t + across*s + normal*lift
    mesh.sweep([(*pos(.012, s), r, r * .74) for s, r in
                [(-.242, .019), (-.202, .033), (.0, .038), (.202, .033), (.242, .019)]],
               12, normal)
    for sign in (-1, 0, 1):
        s = sign * .202
        outline = [(0, s-.024), (-.208, s-.025), (-.232, s-.073),
                   (-.258, s-.034), (-.465 if sign == 0 else -.383, s + sign*.068),
                   (-.256, s+.070), (-.213, s+.025), (0, s+.022)]
        n = len(outline)
        vertices = [pos(t, w, v) for v in (-.014, .014) for t, w in outline]
        mesh.add(vertices, [tuple(reversed(range(n))), tuple(range(n, 2*n))] +
                 [(i, (i+1) % n, (i+1) % n + n, i+n) for i in range(n)])
    mesh.shifted(_central_coords)
    b.make("Neptune | downturned three-barbed trident", mesh, b.sculpture, ["staff"],
           bevel=.005, color=_cast_color)


def _sheet(data, fn, m, n, thickness):
    """A two-sided, closed thin relief; parametric folds are true geometry."""
    top = [Vector(fn(i / m, j / n)) for i in range(m + 1) for j in range(n + 1)]
    bottom = []
    k = n + 1
    for i in range(m + 1):
        for j in range(n + 1):
            du = top[min(i+1, m)*k+j] - top[max(i-1, 0)*k+j]
            dv = top[i*k+min(j+1, n)] - top[i*k+max(j-1, 0)]
            bottom.append(top[i*k+j] - du.cross(dv).normalized() * thickness)
    total = len(top)
    faces = []
    for i in range(m):
        for j in range(n):
            p = i*k+j
            f = (p, p+k, p+k+1, p+1)
            faces.extend((f, tuple(total + q for q in reversed(f))))
    border = list(range(0, m*k, k)) + list(range(m*k, m*k+n)) + \
        list(range(m*k+n, n, -k)) + list(range(n, 0, -1))
    for i, q in enumerate(border):
        r = border[(i+1) % len(border)]
        faces.append((r, q, q+total, r+total))
    data.add(top + bottom, faces)


def _shell(b):
    mesh = _Mesh()
    # Ribbed shell seat: a deep concave bowl, with flared tips and an uneven
    # scalloped lip that rises into a folded crest behind the back.
    def bowl(u, v, outer):
        a = TAU*u
        back = max(0., -sin(a))
        sides = abs(cos(a))
        rib = (.012 + .032*v) * (1 + .22*sin(5*a)) * cos(31*a + .7*sin(3*a))
        r = .033 + .967 * sin(v * pi / 2)
        x = .89 * cos(a) * r + .042 * sin(a) * v
        y = .55 * sin(a) * r - .065
        z = 2.337 + .220*v*v + .265*sides**5*v**5 + .384*back**4*v**4
        z += (.012 * sin(9*a + .2) + .029 * sin(5*a + .6)) * v**6
        f = 1 + rib*v*(1-.46*v**4) + (.046 * back * sin(11*a))*v**4
        dz = (-.036 if outer else .027) * (1 - .8*v**5)
        fac = f + (.011 if outer else -.011)
        return (x*fac, y*fac, z+dz + rib*.58*v)
    rings = []
    for outer, indices in ((True, range(16)), (False, reversed(range(16)))):
        for j in indices:
            rings.append([bowl(i / 128, j / 15, outer) for i in range(128)])
    mesh.rings(rings)
    mesh.shifted(_central_coords)
    b.make("Chariot | ribbed scallop-shell seat", mesh, b.sculpture, ["cast"],
           smooth=True, color=_cast_color)

    cloth = _Mesh()
    # Deep wind-folded cloth behind the shell, and smaller hanging folds
    # anchored to the hips and shell edges rather than floating in space.
    def back(u, v):
        x = (2*u-1)*(.46 + .25*v)
        y = -.29 - .295*v + .060*sin(TAU*(u*4.3 + .24*v))*sin(pi*v*.82)
        z = 2.522 + .426*v + .18*sin(pi*u)*v + .089*sin(TAU*(u*3.2))*v**3
        return x, y, z
    _sheet(cloth, back, 52, 16, .025)
    for sign in (-1, 1):
        def drop(u, v):
            x = sign*(.105 + u*.34 + v*(.082 + .105*sin(pi*u)))
            y = .085 + .21*sin(pi*v*.7) + .051*sin(TAU*(u*3.4-.54*v))*(.36+.64*v)
            z = 2.816 - (.205+.225*sin(pi*u)) * v - .11 * u
            return x, y, z
        _sheet(cloth, drop, 32, 16, .020)
    cloth.shifted(_central_coords)
    b.make("Neptune | wind-folded mantle and draped lap", cloth, b.sculpture, ["cast"],
           smooth=True, color=_cast_color)


def _fin(data, p0, p1, p2, p3, width, relief, folds=4):
    """A fan or lappet with a central crease and sculpted radial ribs."""
    a, b, c, d = map(Vector, (p0, p1, p2, p3))
    width, relief = Vector(width), Vector(relief)
    def fn(u, v):
        p = a*(1-v)**3 + 3*b*v*(1-v)**2 + 3*c*v*v*(1-v) + d*v**3
        arch = .07 + .93*sin(pi*(.17+.80*v)) * (1-v**6)
        return p + width*((2*u-1)*arch) + relief*(sin(pi*v)*(
            .46*cos((2*u-1)*pi/2) + .37*cos(TAU*(folds*u-.25*v))*arch))
    _sheet(data, fn, 20, 13, .012)


def _sea_horses(b):
    for sign in (-1, 1):
        mesh = _Mesh()
        # These are not land horses: photos show paired frontal sea monsters
        # with button eyes, broad muzzles and pendulous lobed fins.
        cx = sign * .433
        def at(x, y, z):
            return (cx + x + sign*.17*(y-.27), y+.145, z + (.032 if sign > 0 else 0))
        def sec(x, y, z, a, c):
            return (*at(x, y, z), a, c)
        mesh.sweep([sec(0, -.215, 2.158, .210, .154), sec(0, -.049, 2.231, .240, .192),
                    sec(0, .157, 2.245, .228, .212), sec(0, .319, 2.226, .195, .205),
                    sec(0, .426, 2.231, .151, .146), sec(0, .475, 2.224, .110, .105)],
                   20)
        for i in (-1, 1):
            mesh.mass(at(i*.113, .442, 2.366), (.084, .092, .089), (0, i*.36, 0))
            mesh.mass(at(i*.119, .512, 2.327), (.049, .038, .039))
            mesh.sweep([sec(i*.077, .519, 2.322, .012, .015),
                        sec(i*.112, .547, 2.349, .019, .019),
                        sec(i*.152, .515, 2.351, .021, .017),
                        sec(i*.174, .480, 2.325, .014, .014)], 12, (0, 0, 1))
            mesh.mass(at(i*.082, .495, 2.230), (.081, .066, .072), (.14, i*.33, 0))
            mesh.sweep([sec(i*.068, .493, 2.262, .064, .052),
                        sec(i*.071, .550, 2.219, .053, .042),
                        sec(i*.059, .568, 2.162, .030, .030),
                        sec(i*.079, .548, 2.105, .014, .016)], 14)
        mesh.sweep([sec(0, .426, 2.337, .069, .071),
                    sec(0, .509, 2.287, .061, .051),
                    sec(0, .557, 2.232, .043, .034),
                    sec(0, .578, 2.168, .024, .023)], 16, (1, 0, 0))
        mesh.shifted(_central_coords)
        b.make(f"Chariot | sea horse {sign:+} carved head", mesh, b.sculpture, ["cast"],
               voxel=.008, smooth=True, color=_cast_color)
        fins = _Mesh()
        for i in (-1, 1):
            _fin(fins, at(i*.065, .533, 2.258), at(i*.156, .583, 2.164),
                 at(i*.075, .585, 2.039), at(i*.134, .519, 1.989),
                 (.050, 0, .027), (0, .035, 0), 3)
            _fin(fins, at(i*.146, .269, 2.253), at(i*.281, .289, 2.234),
                 at(i*.358, .202, 2.386), at(i*.361, .090, 2.421),
                 (0, .05, .076), (i*.045, .023, .024), 6)
            _fin(fins, at(i*.157, .346, 2.211), at(i*.246, .347, 2.178),
                 at(i*.295, .241, 2.135), at(i*.264, .194, 2.075),
                 (.028, .027, .066), (i*.032, .027, 0), 5)
        fins.shifted(_central_coords)
        b.make(f"Chariot | sea horse {sign:+} gill fans and lappets", fins, b.sculpture,
               ["cast"], smooth=True, color=_cast_color)


def _plinth(b, rng, name, at):
    rocks, ring, hollow = _Mesh(), _Mesh(), _Mesh()
    # Four grotto-like openings under the cast pedestals.
    for i in range(12):
        a = i * TAU / 12
        if i % 3:
            _rock_chunk(rocks, rng, (.318*cos(a), .280*sin(a), .108),
                        .116, .124, .335, 7)
        _rock_chunk(rocks, rng, (.281*cos(a), .257*sin(a), .218),
                    .117, .102, .145 if i % 3 == 0 else .19, 6)
    for i in range(20):
        if i % 5 in (0, 4):
            continue
        a = (i + .39) * TAU / 20
        _rock_chunk(rocks, rng, (.345*cos(a), .320*sin(a), .036),
                    rng.uniform(.051, .104), rng.uniform(.044, .103),
                    rng.uniform(.095, .165), 6)
    hollow.rings([[(rx*cos(j*TAU/24), ry*sin(j*TAU/24), z) for j in range(24)]
                  for rx, ry, z in [(.203, .190, -.095), (.197, .185, .232)]])
    ring.rings([[(rx*cos(j*TAU/44), ry*sin(j*TAU/44), z) for j in range(44)]
                for rx, ry, z in [(.285, .245, .223), (.333, .298, .240),
                                  (.346, .310, .259), (.348, .312, .284),
                                  (.331, .294, .294), (.337, .298, .309),
                                  (.321, .283, .325)]])
    b.make(name+" | tufa grotto", rocks.shifted(at), b.rim, ["rock"],
           smooth=True, color=_tufa_color(.322))
    b.make(name+" | deep recesses", hollow.shifted(at), b.rim, ["mouth"])
    b.make(name+" | circular moulded seat", ring.shifted(at), b.rim, ["cast"],
           smooth=True, color=_cast_color)


def _putti(b):
    for name, a in (("NE", pi/4), ("NW", 3*pi/4), ("SW", 5*pi/4), ("SE", 7*pi/4)):
        r = 2.22
        cx, cy = r*cos(a), r*sin(a)
        # The repeated cast groups face outward, as seen in the four photos.
        def at(x, y, z):
            return cx + sin(a)*x + cos(a)*y, cy - cos(a)*x + sin(a)*y, WATER_Z + z
        _plinth(b, b.rng, name, at)
        mount = _Mesh()
        # Curled fish body, upturned neck and a flattened, split tail.
        mount.sweep([(-.329, .057, .433, .034, .026), (-.271, .070, .395, .060, .052),
                     (-.195, .063, .420, .086, .074), (-.215, -.013, .507, .118, .092),
                     (-.152, -.049, .566, .150, .121), (-.006, -.071, .565, .173, .174),
                     (.132, -.063, .580, .161, .171), (.225, -.059, .640, .146, .137),
                     (.245, -.009, .745, .119, .115), (.235, .048, .838, .091, .088),
                     (.193, .098, .874, .064, .059), (.144, .141, .856, .057, .035)], 18, (0, 1, 0))
        mount.mass((.236, .046, .774), (.110, .079, .110), (.12, .29, 0))
        for s in (-1, 1):
            mount.mass((.207, .083 + s*.055, .838), (.037, .033, .035))
        wave = [(0, 0, .305, .203, .254), (0, 0, .334, .227, .272),
                (.033, -.003, .377, .176, .226), (.088, -.002, .418, .134, .182)]
        mount.sweep(wave, 22)
        b.make(name+" | curled dolphin mount and waves", mount.shifted(at), b.rim, ["cast"],
               voxel=.007, smooth=True, color=_cast_color)
        fins = _Mesh()
        for s in (-1, 1):
            _fin(fins, (-.226, .067, .411), (-.284, .108+s*.028, .412),
                 (-.348, .111+s*.053, .456), (-.402, .073+s*.090, .472),
                 (.037, -.036*s, .045), (0, .022, .032), 4)
            _fin(fins, (.179, .041+s*.048, .844), (.256, .047+s*.060, .779),
                 (.286, .054+s*.064, .661), (.248, .072+s*.078, .620),
                 (.039, .022*s, .023), (.012, .023*s, .010), 6)
            _fin(fins, (.201, .098+s*.024, .664), (.256, .111+s*.042, .580),
                 (.287, .115+s*.077, .497), (.254, .119+s*.080, .463),
                 (.038, .031*s, 0), (.014, .025*s, .019), 5)
        # Scalloped overlapping scales following the front of the tail.
        for j in range(4):
            for i in range(5):
                x = -.206 + .052*i + .025*(j % 2)
                y = .119 - .146*(abs(x-.003))**1.25 - .014*abs(j-1.5)
                z = .462 + j*.044 + .16*(x+.10)
                _curl(fins, (x, y, z), .025, .005, 2.53, .49, .008, 1.10)
        b.make(name+" | dolphin fins, tail and scales", fins.shifted(at), b.rim, ["cast"],
               smooth=True, color=_cast_color)

        child = _Mesh()
        child.sweep([(-.080, -.023, .592, .114, .096), (-.097, -.019, .668, .123, .106),
                     (-.123, -.027, .749, .103, .090), (-.147, -.031, .822, .113, .096),
                     (-.164, -.020, .900, .125, .082), (-.160, -.011, .937, .080, .063),
                     (-.149, .011, .988, .063, .061)], 21)
        head = _Mesh()
        _head(head, b.rng, False)
        turn = Euler((.20, .12, -.46)).to_matrix()
        head.shifted(lambda x, y, z: Vector((-.146, .023, 1.049)) + turn @ Vector((x*.92, y*.91, z*.91)))
        child.add(head.vertices, head.faces)
        child.sweep([(-.121, .051, .658, .088, .088), (-.024, .104, .617, .082, .076),
                     (.071, .133, .592, .068, .063), (.098, .147, .548, .055, .058),
                     (.043, .163, .506, .052, .052), (-.025, .139, .450, .036, .040),
                     (-.055, .133, .418, .033, .032)], 16)
        _foot(child, (-.056, .134, .422), (-.094, .182, .385), .039)
        child.sweep([(-.117, -.056, .650, .087, .083), (-.052, -.153, .601, .073, .076),
                     (.011, -.175, .550, .063, .058), (-.057, -.176, .486, .046, .050),
                     (-.101, -.123, .422, .031, .030)], 16)
        _foot(child, (-.101, -.123, .422), (-.154, -.107, .382), .037)
        child.sweep([(-.093, .045, .890, .060, .059), (-.031, .084, .883, .053, .046),
                     (.038, .116, .854, .044, .041), (.110, .143, .834, .042, .031),
                     (.167, .151, .840, .029, .027)], 16)
        _hand(child, (.156, .150, .838), (.201, .143, .840), (0, -.88, -.48), .012)
        child.sweep([(-.221, -.054, .887, .057, .053), (-.209, -.104, .825, .050, .047),
                     (-.121, -.094, .793, .042, .037), (-.025, -.057, .789, .033, .031),
                     (.063, -.021, .802, .026, .023)], 16)
        _hand(child, (.056, -.024, .800), (.108, -.004, .812), (.22, .62, -.75), .011)
        b.make(name+" | curly-haired putto holding the dolphin", child.shifted(at), b.rim,
               ["cast"], voxel=.006, smooth=True, color=_cast_color)


def _water(b):
    pool = _Mesh()
    z = WATER_Z
    radius = 3.214
    # Equal divisions of each true polygon side and 54 interior annuli.
    outline = [OCTAGON[k].lerp(OCTAGON[(k+1) % 8], j/20) * radius
               for k in range(8) for j in range(20)]
    points = [(0, 0, z)]
    for i in range(1, 55):
        f = i / 54
        for p in outline:
            x, y = p * f
            height = .0019 * sin(11*x + 5*y + sin(y*7)) + .0013 * sin(14*y - 6*x)
            points.append((x, y, z + height * (1 - f**12)))
    count = len(outline)
    faces = [(0, j+1, (j+1) % count+1) for j in range(count)]
    for i in range(53):
        ring = 1 + i * count
        for j in range(count):
            a, c = ring+j, ring+(j+1) % count
            faces.append((a, a+count, c+count, c))
    pool.add(points, faces)
    def color(x, y, z):
        p = Vector((x, y, z))
        broad = noise_vector(p * 2.3)[0]
        caustic = abs(sin(29*x + 3*sin(y*13)) * sin(25*y + 2*cos(x*17)))**7
        rim = max(0., sqrt(x*x+y*y) - 2.60)
        stain = max(0., noise_vector(p*7)[2] - .02)
        return (_hue((.265, .506, .481), .95 + .27*broad + .18*caustic - .20*rim - .18*stain))
    b.make("Basin | shallow mottled cyan water surface", pool, b.water, ["pool"],
           smooth=True, color=color)
    # Rectangular turquoise patch on the north side of the water in the aerial.
    # Keep it nearly flush; the low views do not resolve any lettering or frame.
    inset = _Mesh()
    inset.add([(-.35,2.50,z+.007),(.35,2.50,z+.007),(.35,2.80,z+.007),(-.35,2.80,z+.007)],
              [(0,1,2,3)])
    b.make("Basin | North waterline inset",inset,b.water,["inset"])

    fittings, openings, jets, ripples = _Mesh(), _Mesh(), _Mesh(), _Mesh()
    # The photographs show small standpipes and close-to-surface disturbance,
    # not a tall axial plume. Keep the operating effect local and intermittent.
    for i in range(8):
        angle = TAU*i/8 + .11
        r = 2.47 if i % 2 == 0 else 1.61
        px, py = r*cos(angle), r*sin(angle)
        direction = Vector((-cos(angle+.17), -sin(angle+.17), 0))
        side = Vector((-direction.y, direction.x, 0))
        def point(d, height):
            return Vector((px, py, z+height)) + direction*d
        if i in (1, 4, 7):
            fittings.rings([[(px+r*cos(TAU*j/18), py+r*sin(TAU*j/18), z+h)
                             for j in range(18)] for r, h in (
                (.044, -.092), (.050, -.029), (.033, -.003), (.026, .035),
                (.030, .065), (.043, .076), (.057, .104), (.055, .132),
                (.042, .132), (.037, .103), (.025, .071),
            )])
            openings.sweep([(*point(0, .068), .025, .025), (*point(0, .070), .025, .025)], 18)
            continue
        fittings.sweep([(*point(0, -.123), .049, .049), (*point(0, -.043), .042, .042),
                        (*point(0, .022), .027, .027), (*point(0, .063), .027, .027),
                        (*point(.010, .091), .028, .028), (*point(.036, .106), .029, .029),
                        (*point(.058, .106), .038, .038), (*point(.076, .105), .038, .038)],
                       14, side)
        openings.sweep([(*point(.076, .105), .027, .027), (*point(.077, .105), .026, .026)],
                       14, side)
        if i not in (0, 3, 6):
            continue
        length = (.24, .33, .30)[i//3]
        locations = []
        for j in range(13):
            t = j / 12
            d = .077 + length*t
            p = point(d, .105 + .157*t - .268*t*t)
            locations.append((*p, .010*(1-.38*t), .009*(1-.38*t)))
        jets.sweep(locations, 9, side)
        end = point(.077+length, .001)
        for j in range(3):
            curve = []
            rr = .050+j*.043
            for k in range(35):
                a = .35*j + (TAU - .21)*k/34
                rad = rr * (1 + .08*sin(a*3+i))
                curve.append((end.x + rad*cos(a), end.y + rad*sin(a), z + .004,
                              .0027-j*.00047, .0014))
            ripples.sweep(curve, 6, (0, 0, 1))
    b.make("Waterworks | low elbow standpipes and nozzle collars", fittings,
           b.water, ["bronze"], smooth=True)
    b.make("Waterworks | open spout throats", openings, b.water, ["mouth"])
    b.make("Waterworks | short low jets", jets, b.water, ["jet"], smooth=True)
    b.make("Waterworks | small surface impact rings", ripples, b.water, ["ripples"], smooth=True)


def build_fountain(x=0.0, y=0.0, z=0.0):
    """Build the fountain, with the center of the lowest step at (x, y, z).

    The eight-sided footprint is 9.60 m corner to corner (8.87 m flat to
    flat). All geometry, including the water, is exportable mesh geometry.
    The return value is the parent collection containing the four groups.
    """
    b = _Builder(x, y, z)
    _masonry(b)
    _rock(b)
    _shell(b)
    _sea_horses(b)
    _neptune(b)
    _putti(b)
    _water(b)
    return b.root
