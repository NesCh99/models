"""Woody planting traced from the 1024 × 980 Parque Sucre aerial.

The inventory separates stem locations from crown centers: several of the old
trees overhang the paving, but their stems and surface roots sit in the beds.
Heights and branching habits are interpreted from the street-level photos.
"""

from math import cos, pi, sin, sqrt, tau
from random import Random

import bpy
from mathutils import Vector


# Name, stem (u,v), crown (u,v), crown radii in pixels, height and clear trunk
# in metres, habit, leaf palette, basal trunk radius in metres.
_TREES = (
    ("North | first spreading tree", (301, 137), (302, 134), (43, 35), 5.4, 1.65, "dome", "olive", .23),
    ("North | east end of crescent", (687, 122), (688, 120), (32, 29), 4.7, 1.55, "dome", "deep", .19),
    ("Northwest | dark fork", (315, 290), (318, 282), (42, 38), 7.4, 2.45, "dome", "deep", .30),
    ("Northwest | low bright crown", (323, 345), (326, 341), (45, 37), 6.6, 1.60, "dome", "olive", .26),
    ("Northwest | airy tree by the inner walk", (399, 346), (397, 377), (45, 57), 11.6, 4.35, "open", "fresh", .33),
    ("Northeast | west spreading tree", (600, 286), (590, 269), (42, 47), 7.1, 2.15, "dome", "fresh", .27),
    ("Northeast | wide low tree", (675, 281), (688, 273), (60, 53), 7.6, 1.85, "dome", "olive", .34),
    ("East | tall rounded crown", (839, 280), (846, 276), (61, 58), 10.1, 2.70, "dome", "fresh", .36),
    ("West | high parasol at the street corner", (128, 242), (81, 217), (72, 76), 15.8, 8.6, "parasol", "deep", .43),
    ("West | great asymmetric fork", (297, 442), (319, 419), (82, 77), 12.6, 3.40, "open", "fresh", .49),
    ("West | gray-green tree below the bend", (159, 528), (151, 522), (38, 42), 8.4, 3.15, "open", "olive", .26),
    ("West | bright roadside crown", (144, 591), (139, 597), (56, 49), 8.7, 2.20, "dome", "fresh", .31),
    ("West | low shaded fork", (168, 665), (164, 660), (46, 43), 6.6, 1.40, "dome", "deep", .25),
    ("Southwest | airy tree below the crossing", (290, 623), (279, 619), (45, 53), 11.8, 4.75, "open", "fresh", .30),
    ("Southwest | low wide interior crown", (315, 682), (313, 682), (52, 48), 8.4, 2.25, "dome", "deep", .31),
    ("Southwest | tree at diagonal tip", (459, 632), (474, 632), (35, 29), 5.0, 1.45, "dome", "olive", .19),
    ("Southwest | sprawling corner crown", (207, 756), (224, 764), (85, 72), 10.7, 2.65, "dome", "fresh", .40),
    ("Southwest | small south edge tree", (321, 821), (324, 828), (48, 47), 7.0, 2.10, "dome", "olive", .26),
    ("South | higher olive crown", (436, 822), (432, 846), (71, 72), 12.4, 4.30, "open", "ochre", .39),
    ("South | little tree near the diagonal", (539, 705), (542, 705), (45, 38), 5.6, 1.75, "dome", "olive", .21),
    ("South | golden leaning crown", (564, 754), (575, 761), (50, 45), 7.0, 2.40, "open", "gold", .26),
    ("South | spreading olive fork", (658, 750), (674, 751), (64, 59), 8.9, 2.15, "dome", "ochre", .36),
    ("South | street-side bright crown", (718, 814), (725, 822), (48, 42), 6.3, 1.80, "dome", "fresh", .24),
    ("Southeast | dark tiered evergreen", (688, 653), (699, 644), (71, 65), 14.2, 2.80, "spire", "deep", .46),
    ("Southeast | soft silver-green crown", (784, 714), (787, 709), (53, 61), 8.1, 2.65, "pendulous", "silver", .31),
)

# Spread is the mature outer frond radius in the aerial; height is to the
# frond origin. The northeastern palm leans and has a loose, feathered crown.
_PALMS = (
    ("North | long-trunked palm", (359, 113), (361, 84), 55, 13.5, .45, False),
    ("North | leaning feather palm", (613, 141), (602, 106), 32, 11.3, .18, True),
    ("West | palm by the west recess", (137, 357), (136, 354), 48, 10.1, .34, False),
    ("East | tall palm at the central recess", (776, 498), (780, 478), 64, 14.2, .48, False),
)


_PALETTES = {
    "bark": ("#484035", "#6a5947", "#82715c"),
    "palm bark": ("#483b2d", "#66533e", "#8a7458", "#765e42"),
    "deep": ("#213524", "#31462a", "#465a32", "#5a6c38"),
    "fresh": ("#2e4527", "#436235", "#608346", "#7b984e"),
    "olive": ("#34452a", "#4d6234", "#65793b", "#83954d"),
    "ochre": ("#454c29", "#60683a", "#7e8344", "#989751"),
    "gold": ("#525d23", "#76822e", "#9d9c39", "#b3af49"),
    "silver": ("#3b5840", "#527652", "#73946b", "#90a77b"),
    "palm": ("#394529", "#596939", "#778547", "#9b9f56", "#977948"),
    "flower": ("#b38238", "#d4ad4b", "#d9c68e"),
}

_UP = Vector((0, 0, 1))


def _materials():
    def linear(channel):
        x = channel / 255
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4

    materials = {}
    for palette, colors in _PALETTES.items():
        tones = []
        for i, hex_rgb in enumerate(colors):
            name = f"Sucre | {palette} {i + 1}"
            mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
            rgba = tuple(linear(int(hex_rgb[j:j + 2], 16)) for j in (1, 3, 5)) + (1.,)
            mat.diffuse_color = rgba
            mat.use_nodes = True
            shader = mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = rgba
            shader.inputs["Roughness"].default_value = .92 if "bark" in palette else .78
            mat.use_backface_culling = False
            tones.append(mat)
        materials[palette] = tones
    return materials


class _Mesh:
    """Accumulate closed wood and foliage, plus two-sided leaf surfaces."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.mats = []
        self.smooth = []

    def vertices(self, points):
        start = len(self.verts)
        self.verts.extend(tuple(p) for p in points)
        return start

    def face(self, indices, material, smooth=False):
        self.faces.append(tuple(indices))
        self.mats.append(material)
        self.smooth.append(smooth)

    def tube(self, points, radii, tones, rng, sides=6, ridged=False):
        start = len(self.verts)
        phase = rng.uniform(0, tau)
        ribs = [rng.uniform(.88, 1.12) for _ in range(sides)]
        for i, (p, radius) in enumerate(zip(points, radii)):
            axis = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
            ref = Vector((1, 0, 0)) if abs(axis.z) > .84 else _UP
            a = axis.cross(ref).normalized()
            b = axis.cross(a)
            self.vertices(
                p + radius * ribs[j] * (cos(k) * a + sin(k) * b)
                for j in range(sides) for k in (phase + j * tau / sides,)
            )
        for i in range(len(points) - 1):
            row = start + i * sides
            for j in range(sides):
                j2 = (j + 1) % sides
                tone = (j + (i // 3 if ridged else 0)) % len(tones)
                if rng.random() < (.24 if ridged else .14):
                    tone = rng.randrange(len(tones))
                self.face((row + j, row + j2, row + sides + j2, row + sides + j),
                          tones[tone], not ridged)
        self.face((start + j for j in reversed(range(sides))), tones[0])
        end = start + (len(points) - 1) * sides
        self.face((end + j for j in range(sides)), tones[0])

    def leaf(self, root, tip, across, width, fold, material, narrow=False, simple=False):
        mid = root.lerp(tip, .40 if narrow else .48)
        if simple:
            # Use the long diagonal as a folded midrib on distant leaf sprays.
            a = self.vertices((root, mid - across * width - _UP * fold,
                               tip, mid + across * width - _UP * fold))
            self.face((a, a + 2, a + 1), material)
            self.face((a, a + 3, a + 2), material)
            return
        a = self.vertices((root, mid - across * width,
                           mid + _UP * fold, mid + across * width, tip))
        self.face((a, a + 2, a + 1), material)
        self.face((a + 2, a + 4, a + 1), material)
        self.face((a, a + 3, a + 2), material)
        self.face((a + 2, a + 3, a + 4), material)

    def object(self, name, collection, origin):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        # Pigment is per vertex so the many leaf and bark shades do not each
        # require a separate primitive in the mobile GLB.
        woody = {mat for mat in self.mats if "bark" in mat.name}
        groups = [name for name, present in (("Foliage",len(woody)<len(set(self.mats))),("Wood",bool(woody))) if present]
        for group in groups:
            mat_name = "Park vegetation | "+group
            mat = bpy.data.materials.get(mat_name)
            if mat is None:
                mat = bpy.data.materials.new(mat_name)
                mat.use_nodes = True
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                bsdf.inputs["Roughness"].default_value = .88 if group == "Wood" else .78
                tint = mat.node_tree.nodes.new("ShaderNodeVertexColor")
                tint.layer_name = "Vegetation pigment"
                mat.node_tree.links.new(tint.outputs["Color"],bsdf.inputs["Base Color"])
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", [groups.index("Wood" if m in woody else "Foliage") for m in self.mats])
        colors = {mat: tuple(mat.diffuse_color[:3]) for mat in set(self.mats)}
        counts = [0]*len(self.verts)
        red,green,blue = ([0.]*len(self.verts) for _ in range(3))
        for face,mat in zip(self.faces,self.mats):
            r,g,b = colors[mat]
            for idx in face:
                counts[idx] += 1
                red[idx] += r
                green[idx] += g
                blue[idx] += b
        pigment = mesh.color_attributes.new(name="Vegetation pigment",type="FLOAT_COLOR",domain="POINT")
        pigment.data.foreach_set("color",
            [value for r,g,b,n in zip(red,green,blue,counts) for value in (r/max(1,n),g/max(1,n),b/max(1,n),1.)])
        mesh.polygons.foreach_set("use_smooth", [s or (m in woody and len(f)==4)
                                                 for s,m,f in zip(self.smooth,self.mats,self.faces)])
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        obj.location = origin
        return obj


def _lobule(mesh, rng, p, radii, palette, count, leaf_len, needle=False):
    """An irregular low-poly foliage core tufted with separate folded leaves."""
    rx, ry, rz = radii
    sides = 7
    phase = rng.uniform(0, tau)
    tilt = rng.uniform(-.27, .27)
    # Stagger the three rows and perturb both the rim and the silhouette.
    start = mesh.vertices((p - _UP * rz * rng.uniform(.86, 1.07),))
    for i, (radial, z) in enumerate(((.70, -.65), (1., 0.), (.72, .62))):
        mesh.vertices(
            p + Vector((u * rx, v * ry, (z + tilt * u + rng.uniform(-.12, .12)) * rz))
            for j in range(sides)
            for a in (phase + (j + .35 * i) * tau / sides,)
            for u, v in ((radial * cos(a) * rng.uniform(.80, 1.20),
                          radial * sin(a) * rng.uniform(.80, 1.20)),)
        )
    top = mesh.vertices((p + _UP * rz * rng.uniform(.84, 1.13),))
    tone = rng.choices((0, 1, 2), weights=(1, 5, 2))[0]
    lightest = len(palette) - 1
    for j in range(sides):
        a, b = start + 1 + j, start + 1 + (j + 1) % sides
        mesh.face((start, b, a), palette[max(0, tone - 1)], True)
        for k in (0, sides):
            c, d = a + k, b + k
            mesh.face((c, d, d + sides), palette[tone], True)
            mesh.face((c, d + sides, c + sides),
                      palette[min(lightest, tone + (rng.random() < .24))], True)
        mesh.face((a + 2 * sides, b + 2 * sides, top), palette[min(lightest, tone + 1)], True)

    for k in range(count):
        h = rng.uniform(-.89, .98)
        a = phase + k * 2.399963 + rng.uniform(-.26, .26)
        s = sqrt(1 - h * h) * rng.uniform(.77, 1.04)
        root = p + Vector((rx * s * cos(a), ry * s * sin(a), rz * h))
        reach = leaf_len * rng.uniform(.58, 1.45)
        direction = Vector((cos(a + .52), sin(a + .52),
                            rng.uniform(-.82, .58) + .28 * h)).normalized()
        side = direction.cross(_UP).normalized()
        side = (side + _UP * rng.uniform(-.70, .70)).normalized()
        color = rng.choices(palette[:4], weights=(1, 5, 8, 3))[0]
        mesh.leaf(root, root + direction * reach, side, reach * (.12 if needle else .23),
                  reach * .10, color, narrow=needle, simple=True)


def _point(x, y, z):
    return Vector((x, y, z))


def _reach(to_world, pix, dr):
    """Convert aerial widths to metres without assuming a specific scene scale."""
    u, v = pix
    return (
        (Vector(to_world(u + dr[0], v)) - Vector(to_world(u - dr[0], v))).length / 2,
        (Vector(to_world(u, v + dr[1])) - Vector(to_world(u, v - dr[1]))).length / 2,
    )


def _broadleaf(mesh, rng, crown, spread, height, clear, habit, radius, bark, leaves):
    rx, ry = spread
    cx, cy = crown
    pivot = _point(cx * .22, cy * .22, clear)
    bole_top = _point(cx * .58, cy * .58, clear + .32 * (height - clear))
    trunk = [_point(0, 0, 0), _point(-.12 * radius, .54 * radius, .65 * radius),
             pivot * .54 + _point(-radius * .55, radius * .4, 0), pivot, bole_top]
    mesh.tube(trunk, [radius * 1.30, radius, radius * .79, radius * .65, radius * .20],
              bark, rng, 9)

    for _ in range(4):
        a = rng.uniform(0, tau)
        foot = _point(cos(a), sin(a), 0) * radius * rng.uniform(1.7, 2.7)
        mesh.tube([foot, foot * .50 + _UP * .28 * radius, _UP * radius],
                  [radius * .09, radius * .17, radius * .31], bark, rng, 5)

    # One row per branch whorl / fork level: number of divergent limbs,
    # normalized limb reach, limb crown height, sub-cluster radius and height.
    habits = {
        "dome": ((6, .61, .65, .25, .143), (4, .45, .81, .26, .127),
                 (2, .21, .89, .23, .102)),
        "open": ((5, .68, .58, .23, .115), (5, .51, .77, .23, .13),
                 (3, .28, .90, .22, .095)),
        "parasol": ((7, .66, .72, .24, .088), (5, .49, .85, .24, .090),
                    (2, .19, .94, .22, .059)),
        "pendulous": ((7, .64, .62, .24, .15), (5, .44, .77, .25, .17),
                      (3, .22, .87, .21, .12)),
    }
    phase = rng.uniform(0, tau)
    for level, (n, extent, z, width, depth) in enumerate(habits[habit]):
        for i in range(n):
            a = phase + i * tau / n + level * 1.35 + rng.uniform(-.17, .17)
            drift = rng.uniform(.80, 1.15)
            end = _point(cx + cos(a) * rx * extent * drift,
                         cy + sin(a) * ry * extent * drift, height * (z + rng.uniform(-.047, .047)))
            fork = pivot.lerp(bole_top, min(.90, level * .26 + rng.uniform(-.25, .13)))
            elbow = fork.lerp(end, rng.uniform(.38, .52))
            elbow.z += (height - clear) * rng.uniform(-.08, .08)
            wood = radius * rng.uniform(.35, .57) * (1 - .18 * level)
            mesh.tube([fork, elbow, elbow.lerp(end, .5) + _point(-sin(a), cos(a), -.16) * wood,
                       end], [wood, wood * .73, wood * .40, wood * .13], bark, rng, 6)
            for j in range(4 if habit != "open" else 3):
                b = a + (j - 1.25) * 1.92 + rng.uniform(-.48, .48)
                fan = rng.uniform(.09, .24)
                offset_z = height * (rng.uniform(-.10, .03) if habit == "pendulous" else rng.uniform(-.065, .065))
                tuft = end + _point(cos(b) * rx * fan, sin(b) * ry * fan, offset_z)
                branch = elbow.lerp(end, .63)
                mesh.tube([branch, branch.lerp(tuft, .67) - _UP * .10, tuft],
                          [wood * .31, wood * .16, wood * .045], bark, rng, 5)
                w = width * rng.uniform(.63, .99)
                _lobule(mesh, rng, tuft,
                        (rx * w, ry * w * rng.uniform(.75, 1.15), height * depth * rng.uniform(.43, .83)),
                        leaves, 20, min(.33, .033 * (rx + ry)), habit == "pendulous")
                if rng.random() < (.65 if habit in ("dome", "pendulous") else .43):
                    tip = tuft + _point(cos(b) * rx * .09, sin(b) * ry * .09,
                                        height * (-.057 if habit == "pendulous" else .042))
                    _lobule(mesh, rng, tip, (rx * w * .55, ry * w * .66, height * depth * .46),
                            leaves, 14, min(.24, .025 * (rx + ry)), habit == "pendulous")


def _evergreen(mesh, rng, crown, spread, height, clear, radius, bark, leaves):
    cx, cy = crown
    rx, ry = spread
    stages = [_point(cx * i / 9, cy * i / 9, height * i / 9) for i in range(10)]
    mesh.tube(stages, [radius * (1.21 - .127 * i) for i in range(10)], bark, rng, 9)
    # Distinct offset tiers: longer, almost horizontal skirts at the bottom,
    # upward forks and a tight leader at the top.
    for tier, (z, reach, n) in enumerate(((.34, .56, 7), (.45, .73, 8), (.56, .64, 8),
                                        (.66, .53, 7), (.77, .41, 5), (.86, .29, 5), (.94, .14, 4))):
        for j in range(n):
            a = tier * 1.23 + j * tau / n + rng.uniform(-.14, .14)
            root = _point(cx * z, cy * z, max(clear, height * z))
            arm = reach * rng.uniform(.70, 1.10)
            mid = root + _point(rx * arm * cos(a) * .55, ry * arm * sin(a) * .55, .4)
            end = _point(cx + rx * arm * cos(a), cy + ry * arm * sin(a),
                         root.z + rng.uniform(.25, .75))
            w = radius * (.34 - .032 * tier)
            mesh.tube([root, mid, end], [w, w * .55, w * .12], bark, rng, 5)
            for k in (-1, 0, 1):
                b = a + k * .41
                p = end.lerp(mid, .25 * abs(k)) + _point(rx * .13 * cos(b), ry * .13 * sin(b), k * .20)
                r = rng.uniform(.13, .22) * (1 - .07 * tier)
                _lobule(mesh, rng, p, (rx * r, ry * r, .74 + .15 * rng.random()),
                        leaves, 14, .29, True)


def _palm(mesh, rng, center, spread, height, radius, is_feather, bark, leaf):
    cx, cy = center
    # Curved tall stems with narrow, periodically exposed leaf scar bands.
    n = int(height * 7)
    points, radii = [], []
    for i in range(n + 1):
        t = i / n
        points.append(_point(cx * t ** 1.45, cy * t ** 1.45, height * t))
        flare = .35 * max(0, 1 - t * 10) + .25 * max(0, (t - .88) / .12)
        band = .035 if i % 3 == 2 else -.018
        radii.append(radius * (1 + flare - .28 * t + band + rng.uniform(-.03, .03)))
    mesh.tube(points, radii, bark, rng, 12 if not is_feather else 8, True)
    crown = points[-1]
    for i in range(8 if is_feather else 19):
        a = i * 2.399963
        r = _point(cos(a), sin(a), 0)
        p = crown + radius * r * .78 - _UP * radius * (i / 9 + .15)
        mesh.leaf(p - _UP * radius * .52, p + r * radius * .68 + _UP * radius * .42,
                  r.cross(_UP), radius * .22, .08, rng.choice(bark))

    tiers = ((9, .92, .50, -1.60), (9, .99, 1.06, -.90), (7, .81, 1.42, -.14),
             (4, .52, 1.68, .66)) if is_feather else (
        (13, .96, .24, -1.18), (15, 1.00, .79, -.35), (12, .84, 1.36, .51),
        (9, .62, 1.68, 1.34), (5, .32, 1.55, 1.56))
    phase = rng.uniform(0, tau)
    for row, (n, extent, arch, tip_z) in enumerate(tiers):
        for j in range(n):
            a = phase + j * tau / n + .28 * row + rng.uniform(-.10, .10)
            direction = _point(cos(a), sin(a), 0)
            side = _point(-sin(a), cos(a), 0)
            length = spread * extent * rng.uniform(.86, 1.07)
            kink = rng.uniform(-.16, .16) * length
            vertical = rng.uniform(.85, 1.16) * (1. if is_feather else spread / 4.1)
            origin = crown + direction * radius * .43 + _UP * ((row - 1) * radius * .18)

            def at(t):
                return (origin + direction * (length * t ** .88) + side * (kink * t * t)
                        + _UP * (vertical * (arch * sin(pi * t) + tip_z * t * t)))

            rachis = [at(i / 8) for i in range(9)]
            mesh.tube(rachis, [(.014 + .031 * (1 - i / 8)) * (length + 1) / 4
                               for i in range(9)], [leaf[1], leaf[2]], rng, 4)
            count = 20 if is_feather else 16
            green = rng.choices(leaf, weights=(2, 4, 4, 2, 2 if row == 0 else .13))[0]
            if not is_feather:
                # The large palms have a continuous, dense folded inner blade;
                # the individual pinnae pick out the sawtooth along its sides.
                idx = len(mesh.verts)
                for k in range(10):
                    t = .10 + .89*k/9
                    p = at(t)
                    span = length*.074*sin(pi*t)**.80
                    mesh.vertices((p-side*span-_UP*span*.22,
                                   p+_UP*span*.12,
                                   p+side*span-_UP*span*.22))
                    if k:
                        a = idx+3*(k-1)
                        mesh.face((a,a+3,a+4,a+1),green,True)
                        mesh.face((a+1,a+4,a+5,a+2),green,True)
            for k in range(count):
                t = .16 + .80 * k / count
                reach = length * (.205 if is_feather else .18) * sin(pi * t) ** .72
                for sign in (-1, 1):
                    p = at(t + .014 * sign)
                    outward = side * sign
                    end = p + (direction * reach * rng.uniform(.68, 1.10)
                               + outward * reach * rng.uniform(.66, 1.09)
                               - _UP * reach * rng.uniform(.25, .93 if is_feather else .55))
                    across = (end - p).cross(_UP).normalized() + _UP * .16 * sign
                    shade = rng.choice(leaf[1:4]) if rng.random() < .21 else green
                    mesh.leaf(p, end, across, reach * (.093 if is_feather else .147),
                              reach * .067, shade, True)
            mesh.leaf(at(.83), at(1.04), side, length * .022, length * .012, green, True)


def _bed_point(to_world, ground, u, v, lift):
    x, y = to_world(u, v)
    return _point(x, y, ground(x, y) + lift)


def _topiary(mesh, rng, base, size, palette, bark, habit):
    r, h = size
    mesh.tube([base, base + _point(.037, -.028, h * .30), base + _UP * h * .73],
              [r * .16, r * .10, r * .038], bark, rng, 5)
    for i in range(10 if habit == "spire" else 8):
        t = i / (9 if habit == "spire" else 7)
        a = i * 2.399963 + rng.uniform(-.26, .26)
        if habit == "spire":
            extent = (1 - .61 * t) * r
            p = base + _point(.27 * extent * cos(a), .27 * extent * sin(a), h * (.20 + .72 * t))
            rad = (extent * .73, extent * .72, h * .16)
        else:
            extent = r * (.58 if i < 6 else .29)
            p = base + _point(extent * cos(a), extent * sin(a), h * (.45 + .22 * (i >= 6)))
            rad = (r * .56, r * .52, h * .31)
        _lobule(mesh, rng, p, rad, palette, 17, min(.15, r * .25))


def _hedge(mesh, rng, points, width, height, palette):
    # Continuous clipped line with softened corners and visible little shoots.
    # Keeping the core continuous avoids a string-of-round-bushes silhouette.
    cross = ((-.71, .10), (-1, .24), (-.94, .79), (-.70, .98), (0, 1),
             (.72, .98), (.97, .77), (1, .24), (.72, .10), (0, .075))
    start = len(mesh.verts)
    n = len(cross)
    for i, p in enumerate(points):
        tangent = points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]
        side = tangent.cross(_UP).normalized()
        mesh.vertices(p + side * (x * width + rng.uniform(-.048, .048))
                      + _UP * (z * height * rng.uniform(.93, 1.04)) for x, z in cross)
        if i > 0:
            k = start + (i - 1) * n
            for j in range(n):
                b = (j + 1) % n
                shade = rng.choice((1, 2, 2, 3)) if j in (2, 3, 4, 5) else rng.choice((0, 1, 1, 2))
                mesh.face((k + j, k + b, k + n + b, k + n + j), palette[shade], True)
        for _ in range(16):
            sign = rng.choice((-1, 1))
            u = rng.uniform(-1, 1)
            top = rng.random() < .61
            root = (p + tangent.normalized() * rng.uniform(-.16, .16)
                    + side * width * (u * .94 if top else sign * .96)
                    + _UP * height * (rng.uniform(.83, 1.04) if top else rng.uniform(.28, .83)))
            end = root + side * (.12 * sign) + _UP * rng.uniform(.01, .12)
            mesh.leaf(root, end, tangent.normalized(), .045, .023, rng.choice(palette[1:]),
                      simple=True)
    mesh.face((start + j for j in reversed(range(n))), palette[1])
    start += n * (len(points) - 1)
    mesh.face((start + j for j in range(n)), palette[1])


def _garden(collection, to_world, ground, materials):
    mesh = _Mesh()
    rng = Random("Parque Sucre | the clipped crescent")
    arc = []
    for i in range(54):
        t = i / 53
        u = 419 + 146 * t
        v = 129 - 7 * t + 38 * sin(pi * t) ** .80
        arc.append(_bed_point(to_world, ground, u, v, .12))
    _hedge(mesh, rng, arc, .40, .59, materials["gold"])
    mesh.object("North | clipped golden crescent", collection, (0, 0, 0))

    # Individual small beds: a mix of low rings, clipped globes and taller
    # uprights. Brown/mostly empty circles in the aerial are left open.
    rings = (
        ("North | feather palm ring", 614, 141, 27, 24, .22, .24, "olive", .17, tau - .10),
        ("North | open planting circle", 564, 176, 29, 27, .27, .31, "fresh", .36, 5.94),
        ("Northeast | yellow ring", 750, 218, 16, 15, .26, .39, "gold", .05, tau - .10),
        ("East | dark planting circle", 833, 357, 19, 19, .21, .31, "deep", .05, tau - .10),
        ("East | golden planting circle", 844, 582, 21, 21, .26, .31, "gold", .28, tau - .14),
        ("West | shaded planting circle", 203, 577, 19, 23, .22, .29, "deep", .13, 5.68),
        ("Southeast | twin topiary circle", 651, 575, 22, 23, .23, .29, "olive", .14, tau - .14),
        ("South | shaded planting circle", 648, 813, 24, 21, .22, .27, "deep", .11, 6.13),
    )
    for name, u, v, ru, rv, w, h, tone, a0, a1 in rings:
        rng = Random(name)
        b = _Mesh()
        n = max(18, int((ru + rv) * .84))
        ends = [_bed_point(to_world, ground, u + ru * cos(a), v + rv * sin(a), .12)
                for i in range(n) for a in (a0 + (a1 - a0) * i / (n - 1),)]
        _hedge(b, rng, ends, w, h, materials[tone])
        b.object(name, collection, (0, 0, 0))

    shrubs = (
        ("Northwest | clipped globe", 235, 222, .99, 1.38, "olive", "round"),
        ("Northwest | low open ring occupant", 374, 313, .61, .57, "ochre", "round"),
        ("Northwest | little ball at the turn", 437, 326, .52, .68, "olive", "round"),
        ("North | shoots by the bare circle", 406, 182, .36, .27, "gold", "round"),
        ("North | far side of the open circle", 572, 163, .63, .67, "olive", "round"),
        ("North | near side of the open circle", 552, 183, .44, .48, "fresh", "round"),
        ("Northeast | tall inner topiary", 601, 327, .63, 2.5, "fresh", "spire"),
        ("Northeast | globe inside yellow ring", 750, 217, .50, .78, "deep", "round"),
        ("Northeast | silver shrub at the tip", 657, 388, .92, .88, "silver", "round"),
        ("East | dark globe in the upper circle", 830, 357, .61, .78, "olive", "round"),
        ("East | thicket below the big palm", 803, 534, 1.03, 1.26, "fresh", "round"),
        ("East | small shrub in golden circle", 844, 581, .45, .45, "olive", "round"),
        ("East | low globe at the taper", 865, 652, .58, .52, "gold", "round"),
        ("West | wide globe under great fork", 232, 424, .86, 1.26, "olive", "round"),
        ("West | mound below the bend", 238, 521, .66, .55, "deep", "round"),
        ("Southwest | dark shrub by the seat", 367, 554, .73, 1.21, "deep", "round"),
        ("Southeast | small clipped pillar at the tip", 656, 535, .49, 1.9, "olive", "spire"),
        ("Southeast | bright side of the twin topiary", 643, 568, .73, .94, "gold", "round"),
        ("Southeast | dark side of the twin topiary", 655, 583, .64, 1.34, "fresh", "round"),
        ("Southeast | small inner globe", 574, 623, .54, .91, "olive", "round"),
        ("South | low edge of mostly bare circle", 452, 747, .31, .26, "gold", "round"),
        ("South | little shoot at the bare circle", 458, 755, .33, .25, "olive", "round"),
        ("South | yellow globe under the olive fork", 652, 823, .70, .83, "gold", "round"),
    )
    for name, u, v, r, h, tone, habit in shrubs:
        rng = Random(name)
        mesh = _Mesh()
        _topiary(mesh, rng, _point(0, 0, 0), (r, h), materials[tone], materials["bark"], habit)
        mesh.object(name, collection, _bed_point(to_world, ground, u, v, .13))

    # A few perennial rosettes in the small flower pockets, not lawn scatter.
    accents = _Mesh()
    rng = Random("Sucre | planted accents")
    for u, v, tone in ((654, 388, "silver"), (848, 582, "gold"), (841, 575, "gold"),
                       (866, 652, "gold"), (648, 590, "fresh"), (661, 575, "fresh"),
                       (455, 736, "olive"), (556, 174, "olive"), (565, 187, "gold")):
        for _ in range(5):
            p = _bed_point(to_world, ground, u + rng.uniform(-3, 3), v + rng.uniform(-3, 3), .13)
            for j in range(7):
                a = j * tau / 7 + rng.uniform(-.29, .29)
                ray = _point(cos(a), sin(a), 0)
                length = rng.uniform(.10, .26)
                accents.leaf(p, p + ray * length + _UP * rng.uniform(.05, .22),
                             ray.cross(_UP), length * .22, .066, rng.choice(materials[tone]))
            if tone == "gold":
                tip = p + _UP * rng.uniform(.16, .25)
                accents.tube([p, tip], [.012, .008], materials["olive"][:2], rng, 4)
                _lobule(accents, rng, tip, (.042, .046, .031), materials["flower"], 0, 0)
    accents.object("Small perennial accents", collection, (0, 0, 0))


def build_landscape(to_world, ground):
    """Create park planting and return its top-level Blender collection.

    ``to_world(u, v)`` maps source aerial pixels to metre-based scene XY, with
    north at +Y. ``ground(x, y)`` is the local paving datum, not the bed cap.
    """
    collection = bpy.data.collections.new("Parque Sucre | Landscape")
    bpy.context.scene.collection.children.link(collection)
    trees = bpy.data.collections.new("01 | Individual trees and palms")
    gardens = bpy.data.collections.new("02 | Clipped and understory planting")
    collection.children.link(trees)
    collection.children.link(gardens)
    materials = _materials()
    for name, stem, canopy, pixels, height, clear, habit, tone, radius in _TREES:
        rng = Random(name)
        origin = _bed_point(to_world, ground, *stem, rng.uniform(.11, .16))
        x, y = to_world(*canopy)
        dxy = (x - origin.x, y - origin.y)
        mesh = _Mesh()
        if habit == "spire":
            _evergreen(mesh, rng, dxy, _reach(to_world, canopy, pixels), height, clear, radius,
                       materials["bark"], materials[tone])
        else:
            _broadleaf(mesh, rng, dxy, _reach(to_world, canopy, pixels), height, clear, habit, radius,
                       materials["bark"], materials[tone])
        mesh.object(name, trees, origin)
    for name, stem, canopy, pixels, height, radius, is_feather in _PALMS:
        rng = Random(name)
        origin = _bed_point(to_world, ground, *stem, rng.uniform(.14, .18))
        x, y = to_world(*canopy)
        mesh = _Mesh()
        rx, ry = _reach(to_world, canopy, (pixels, pixels))
        _palm(mesh, rng, (x - origin.x, y - origin.y), sqrt(rx * ry), height, radius,
              is_feather, materials["palm bark"], materials["palm"])
        mesh.object(name, trees, origin)
    _garden(gardens, to_world, ground, materials)
    return collection
