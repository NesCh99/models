"""Fixed park fixtures traced from the 1024 × 980 aerial and ground media."""

from math import atan2, cos, hypot, pi, sin, sqrt

import bpy


_FINISHES = {
    "Stone": ((0.39, 0.36, 0.31), 0.85, 0.0),
    "Worn stone": ((0.32, 0.30, 0.26), 0.88, 0.0),
    "Seat blush": ((0.39, 0.31, 0.28), 0.84, 0.0),
    "Column stone": ((0.48, 0.44, 0.37), 0.82, 0.0),
    "Relief shadow": ((0.23, 0.21, 0.18), 0.84, 0.0),
    "Painted iron": ((0.025, 0.073, 0.055), 0.54, 0.38),
    "Lantern frame": ((0.028, 0.034, 0.029), 0.44, 0.48),
    "Lantern lens": ((0.55, 0.57, 0.51), 0.31, 0.05),
    "Kiosk iron": ((0.053, 0.036, 0.028), 0.74, 0.35),
    "Kiosk ribs": ((0.086, 0.065, 0.053), 0.68, 0.37),
    "Kiosk roof": ((0.042, 0.046, 0.044), 0.65, 0.44),
    "Kiosk display": ((0.23, 0.26, 0.20), 0.50, 0.08),
    "Dark opening": ((0.013, 0.018, 0.019), 0.91, 0.0),
}

# (centre u, centre v, angle in image, front-side u, front-side v, length in metres).
# Angles follow the traced bench edge, not the photo filenames' view directions.
_STRAIGHT_SEATS = (
    (187, 176, -43, 175, 166, 1.85),
    (178, 299, 62, 208, 287, 2.15),
    (102, 326, 89, 84, 326, 1.90),
    (104, 357, 89, 87, 357, 1.95),
    (293, 96, 0, 293, 76, 1.85),
    (326, 97, 0, 330, 75, 1.90),
    (322, 164, 23, 315, 185, 1.80),
    (637, 91, 0, 638, 67, 1.90),
    (673, 161, -26, 686, 178, 1.90),
    (563, 233, -39, 575, 247, 2.10),
    (791, 171, 53, 804, 161, 1.85),
    (880, 346, 88, 901, 345, 2.00),
    (753, 541, 48, 728, 550, 2.15),
    (888, 586, 90, 911, 586, 1.95),
    (892, 621, 88, 914, 622, 2.05),
    (824, 639, 61, 800, 646, 1.85),
    (812, 760, -55, 829, 769, 1.85),
    (623, 851, -1, 623, 878, 2.05),
    (658, 851, -1, 659, 878, 2.05),
    (430, 717, -40, 416, 704, 1.85),
)

# Open ends and midpoint of visible curved stone seating; last point is the
# paved area the seat opens onto. The hedge recess at the top has no such seat.
_CURVED_SEATS = (
    (((175, 433), (190, 467), (187, 502)), (145, 473), 4),
    (((829, 401), (808, 454), (836, 515)), (881, 468), 5),
    (((492, 805), (529, 797), (568, 812)), (529, 847), 4),
    (((593, 361), (608, 364), (617, 385)), (571, 397), 2),
    (((592, 582), (614, 575), (621, 556)), (579, 553), 2),
    (((398, 562), (402, 584), (424, 590)), (425, 551), 2),
)

# Roof centres at the four entry forks.
_KIOSKS = ((235, 113), (752, 107), (774, 834), (263, 843))

# Pale fluted single-head columns (entry forks and recessed seating pockets).
_COLUMNS = (
    (198, 185), (783, 187), (808, 776), (231, 801),
    (491, 216), (816, 524), (517, 773), (218, 478),
)

# Pale three-head columns near the central plaza, clear of the fountain steps.
_CANDELABRA = ((407, 350), (624, 351), (625, 589), (396, 600))

# Slim black garden lanterns, different from the larger curbside scroll poles.
_GARDEN_LIGHTS = (
    ((377, 218), (363, 234)), ((694, 147), (704, 164)),
    ((692, 519), (707, 510)), ((510, 718), (483, 720)),
    ((244, 584), (269, 579)),
)

# Keep both arms and feet inside the curb. The aerial heads project away from
# their true ground positions, especially along the bottom of the image.
_CURB_LIGHTS = (
    ((444, 15), (470, 46)), ((836, 15), (813, 51)),
    ((273, 931), (300, 903)), ((524, 923), (551, 899)),
    ((779, 915), (758, 885)),
)


def _material(key):
    name = f"Sucre Furniture | {key}"
    material = bpy.data.materials.get(name)
    if material is None:
        rgb, roughness, metallic = _FINISHES[key]
        material = bpy.data.materials.new(name)
        material.diffuse_color = (*rgb, 1.0)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*rgb, 1.0)
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = metallic
    return material


def _unit(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = hypot(dx, dy)
    return dx / d, dy / d


def _axis(angle):
    return cos(angle), sin(angle)


class _Mesh:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.finish = []

    def _face(self, indices, material, smooth=False):
        self.faces.append(tuple(indices))
        self.finish.append((material, smooth))

    def loft(self, rings, material, smooth=False, capped=True):
        n = len(rings[0])
        first = len(self.verts)
        for ring in rings:
            self.verts.extend(ring)
        for k in range(len(rings) - 1):
            a = first + k * n
            for i in range(n):
                j = (i + 1) % n
                self._face((a + i, a + j, a + n + j, a + n + i), material, smooth)
        if capped:
            self._face(reversed(range(first, first + n)), material)
            self._face(range(len(self.verts) - n, len(self.verts)), material)

    def lathe(self, profile, material, *, xy=(0, 0), n=24, phase=0,
              flutes=0, smooth=True):
        rings = []
        for z, r in profile:
            ring = []
            for i in range(n):
                a = 2 * pi * i / n + phase
                radius = r - flutes * (0.5 + 0.5 * cos(i * 2 * pi / 4))
                ring.append((xy[0] + radius * cos(a), xy[1] + radius * sin(a), z))
            rings.append(ring)
        self.loft(rings, material, smooth)

    def block(self, x, y, z, w, d, h, material):
        self.loft([
            [(x - w/2, y - d/2, zz), (x + w/2, y - d/2, zz),
             (x + w/2, y + d/2, zz), (x - w/2, y + d/2, zz)]
            for zz in (z, z + h)
        ], material)

    def swell(self, center, scales, material):
        x, y, z = center
        a, b, c = scales
        self.loft([
            [(x + a * cos(t) * cos(2*pi*i/12), y + b * cos(t) * sin(2*pi*i/12), z + c * sin(t))
             for i in range(12)]
            for t in (-1.42, -1.02, -0.5, 0.0, 0.5, 1.02, 1.42)
        ], material, True)

    def tube(self, points, radius, material, sides=8):
        """Sweep a circular section with a stable normal for a planar bend."""
        dx = points[-1][0] - points[0][0]
        dy = points[-1][1] - points[0][1]
        d = hypot(dx, dy)
        if d < 1e-8:
            ax, ay = 0, 1
        else:
            ax, ay = -dy / d, dx / d
        rings = []
        for i, (x, y, z) in enumerate(points):
            p, q = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
            tx, ty, tz = (q[k] - p[k] for k in range(3))
            bx, by, bz = -tz * ay, tz * ax, tx * ay - ty * ax
            m = sqrt(bx*bx + by*by + bz*bz)
            if m < 1e-8:
                raise ValueError("Tube path has a tangent parallel to its section axis")
            rings.append([
                (x + radius*(ax*cos(t) + bx/m*sin(t)),
                 y + radius*(ay*cos(t) + by/m*sin(t)),
                 z + radius*bz/m*sin(t))
                for t in (2*pi*j/sides for j in range(sides))
            ])
        self.loft(rings, material, True)

    def object(self, name, collection, origin, axis=(1, 0)):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        slots = {}
        for polygon, (key, smooth) in zip(mesh.polygons, self.finish):
            if key not in slots:
                slots[key] = len(mesh.materials)
                mesh.materials.append(_material(key))
            polygon.material_index = slots[key]
            polygon.use_smooth = smooth
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = origin
        obj.rotation_euler.z = atan2(axis[1], axis[0])
        collection.objects.link(obj)
        return obj


# Cross section in (forward, height): one thick stone shell with a raked back,
# a rolled crest and a projecting molded seat edge.
_SEAT_PROFILE = (
    (-.36, .399), (.304, .399), (.338, .420), (.342, .458), (.315, .477),
    (.188, .481), (.060, .485), (-.079, .489), (-.158, .492), (-.201, .531),
    (-.286, .883), (-.307, .918), (-.359, .925), (-.389, .901),
    (-.385, .835), (-.322, .488),
)
_SEAT_END = (
    (-.36, .399), (.304, .399), (.338, .420), (.338, .588),
    (.306, .616), (.188, .647), (.060, .688), (-.079, .753), (-.158, .806),
    (-.201, .838), (-.286, .900), (-.307, .918), (-.359, .925),
    (-.389, .901), (-.385, .835), (-.322, .488),
)


def _seat_foot(mesh, transform, material):
    # Sphinx/lion cast support: hind mass, full mane, muzzle and paired paws.
    foot = _Mesh()
    foot.block(0, -.006, -.018, .327, .475, .063, material)
    foot.block(0, -.048, .038, .258, .342, .363, material)
    foot.swell((0, .079, .228), (.133, .12, .17), material)
    foot.swell((0, .153, .277), (.111, .078, .11), material)
    for sign in (-1, 1):
        foot.swell((sign*.070, .158, .356), (.028, .035, .034), material)
        foot.swell((sign*.072, .165, .089), (.054, .095, .052), material)
        foot.swell((sign*.032, .216, .254), (.044, .034, .032), material)
    foot.swell((0, .224, .279), (.034, .035, .027), material)
    offset = len(mesh.verts)
    mesh.verts.extend(transform(*v) for v in foot.verts)
    mesh.faces.extend(tuple(offset + i for i in f) for f in foot.faces)
    mesh.finish.extend(foot.finish)


def _seat(mesh, section, span, feet, material, tint=None, samples=2):
    inset = min(.066 / span, .07)
    rings = [(0, _SEAT_END)]
    rings.extend((inset + (1-2*inset)*i/(samples-1), _SEAT_PROFILE)
                 for i in range(samples))
    rings.append((1, _SEAT_END))
    mesh.loft([[section(t, y, z) for y, z in profile] for t, profile in rings], material)
    if tint:
        # Narrow terracotta-toned strip seen on a subset of the stone seats.
        mesh.loft([[section(t, y, z) for y, z in
                    ((-.154, .490), (.303, .476), (.303, .481), (-.154, .496))]
                   for t in (.055, .945)], tint)
    for t in feet:
        _seat_foot(mesh, lambda x, y, z: section(t + x/span, y, z), material)


def _bend(points):
    a, b, c = points
    # Quadratic interpolation that goes through the traced midpoint.
    ctrl = tuple(2*b[i] - (a[i] + c[i])/2 for i in range(2))

    def at(t):
        return tuple((1-t)**2*a[i] + 2*t*(1-t)*ctrl[i] + t*t*c[i] for i in range(2))

    return at


def _bezier(a, b, c, d, samples=10):
    return [tuple((1-t)**3*a[i] + 3*(1-t)**2*t*b[i] + 3*(1-t)*t*t*c[i] + t**3*d[i]
                  for i in range(3)) for t in (j/samples for j in range(samples+1))]


def _open_lantern(mesh, x, y, z, scale=1):
    def profile(points, material):
        mesh.lathe([(z + dz*scale, r*scale) for dz, r in points],
                   material, xy=(x, y), n=4, phase=pi/4, smooth=False)

    profile(((0, .064), (.05, .081), (.079, .104), (.104, .104)), "Lantern frame")
    profile(((.112, .046), (.285, .061), (.397, .061)), "Lantern lens")
    for i in range(4):
        a, b = _axis(pi/4 + i*pi/2)
        mesh.tube([(x+a*r*scale, y+b*r*scale, z+h*scale)
                   for r, h in ((.095, .093), (.20, .414))],
                  .017*scale, "Lantern frame")
    profile(((.401, .202), (.427, .216), (.456, .194), (.503, .053),
             (.522, .044), (.552, .022)), "Lantern frame")


def _column(mesh, branches):
    s = "Column stone"
    phase = pi/4
    mesh.lathe(((-.045, .515), (.098, .515), (.123, .477), (.181, .452),
                (.228, .365), (.574, .332), (.622, .382), (.674, .382),
                (.703, .311)), s, n=4, phase=phase, smooth=False)
    for i in range(4):
        a, b = _axis(i*pi/2)
        if i % 2:
            mesh.block(0, .237*b, .255, .218, .022, .287, "Relief shadow")
        else:
            mesh.block(.237*a, 0, .255, .022, .218, .287, "Relief shadow")
        mesh.swell((a*.254, b*.254, .401), (.069, .069, .097), s)
        mesh.swell((a*.274, b*.274, .441), (.033, .033, .040), s)
    mesh.lathe(((.665, .246), (.705, .258), (.745, .231), (.768, .225),
                (.790, .193), (.825, .188)), s)
    capital = 3.54 if branches else 3.77
    mesh.lathe(((.806, .164), (1.1, .155), (2.1, .144),
                (capital-.124, .126)), s, n=64, flutes=.012)
    mesh.lathe(((capital-.155, .134), (capital-.112, .157), (capital-.068, .155),
                (capital-.046, .194), (capital+.036, .239)), s)
    mesh.lathe(((capital+.02, .285), (capital+.096, .285), (capital+.118, .250)),
               s, n=4, phase=phase, smooth=False)
    mesh.lathe(((capital+.111, .131), (capital+.23, .113), (capital+.29, .133)), s)
    if branches:
        for sign in (-1, 1):
            p = _bezier((sign*.09, 0, capital+.03), (sign*.47, 0, capital-.18),
                        (sign*.59, 0, capital+.01), (sign*.59, 0, capital+.30))
            mesh.tube(p, .048, s)
            _open_lantern(mesh, sign*.59, 0, capital+.282, .93)
        _open_lantern(mesh, 0, 0, capital+.59, 1.02)
        mesh.lathe(((capital+.268, .092), (capital+.39, .108), (capital+.44, .078),
                    (capital+.59, .054)), s)
    else:
        _open_lantern(mesh, 0, 0, capital+.282, 1.14)


def _garden_light(mesh):
    m = "Lantern frame"
    mesh.lathe(((-.02, .145), (.062, .145), (.091, .105), (.19, .092),
                (.243, .067), (.303, .047), (2.97, .035), (3.15, .043)), m)
    p = _bezier((0, 0, 2.92), (.11, 0, 2.61), (.39, 0, 2.69), (.39, 0, 2.95))
    mesh.tube(p, .026, m)
    _open_lantern(mesh, .39, 0, 2.93, .88)


def _scroll_light(mesh):
    m = "Painted iron"
    mesh.lathe(((-.026, .219), (.075, .219), (.094, .198), (.138, .180),
                (.207, .160), (.692, .128), (.737, .159), (.803, .156),
                (.843, .101), (.913, .091), (3.1, .062), (4.38, .051)), m)
    for h in (.18, .77, 3.12, 4.32):
        r = .11 if h > 1 else .166
        mesh.lathe(((h-.029, r*.84), (h, r), (h+.038, r*.8)), m)

    for side, base, factor in ((1, 4.23, 1.0), (-1, 2.75, .73)):
        def q(x, z):
            return (side*x*factor, 0, base + z*factor)

        p = _bezier(q(0, 0), q(.00, .81), q(.26, 1.68), q(.68, 1.62))
        p += _bezier(q(.68, 1.62), q(1.00, 1.57), q(.92, 1.08), q(.73, 1.21))[1:]
        p += _bezier(q(.73, 1.21), q(.55, 1.29), q(.64, 1.47), q(.75, 1.41))[1:]
        mesh.tube(p, .024*factor, m)
        stem = _bezier(q(.055, .40), q(.34, 1.09), q(.37, 1.39), q(.60, 1.54))
        mesh.tube(stem, .013*factor, m, 6)
        dx, _, z = q(.845, .705)
        mesh.lathe([(z+dz*factor, r*factor) for dz, r in
                    ((0, .235), (.04, .264), (.074, .26), (.116, .206),
                     (.138, .196), (.182, .199), (.214, .146), (.262, .077),
                     (.35, .033), (.50, .025))], m, xy=(dx, 0))
        mesh.lathe([(z+dz*factor, r*factor) for dz, r in
                    ((-.116, .037), (-.086, .124), (-.043, .193), (0, .224))],
                   "Lantern lens", xy=(dx, 0))


def _kiosk(mesh):
    body, ribs, roof = "Kiosk iron", "Kiosk ribs", "Kiosk roof"
    mesh.lathe(((-.028, 1.22), (.095, 1.22), (.136, 1.18), (.162, 1.13)),
               "Worn stone", n=24, smooth=False)
    mesh.lathe(((.14, .803), (.194, .863), (.245, .851), (.288, .808),
                (2.40, .805), (2.472, .854)), body, n=8, phase=pi/8, smooth=False)
    for h in (.295, 1.225, 2.335):
        mesh.lathe(((h, .814), (h+.028, .835), (h+.055, .813)),
                   ribs, n=8, phase=pi/8, smooth=False)
    mesh.lathe(((2.406, .843), (2.459, 1.048), (2.524, 1.105), (2.56, 1.108),
                (2.594, .914), (2.648, .801), (2.763, .704), (2.883, .567),
                (2.976, .402), (3.036, .22), (3.059, .06)), roof, n=32)
    mesh.lathe(((3.037, .082), (3.093, .074), (3.14, .041), (3.173, .022)), ribs)
    for i in range(8):
        a = i*pi/4
        rx, ry = _axis(a)

        def panel(x, y, z):
            return rx*y - ry*x, ry*y + rx*x, z

        # Raised posts, roof seams and ornamental lower iron panels.
        ex, ey = _axis(a + pi/8)
        mesh.lathe(((.259, .036), (2.442, .032)), ribs,
                   xy=(.807*ex, .807*ey), n=10)
        mesh.tube([panel(0, r, z) for r, z in
                   ((.086, 3.064), (.228, 3.046), (.407, 2.987), (.573, 2.894),
                    (.711, 2.772), (.810, 2.654), (.918, 2.605))], .012, ribs)
        for mirror in (-1, 1):
            p = _bezier(panel(mirror*.015, .753, .42), panel(mirror*.30, .753, .43),
                        panel(mirror*.30, .753, 1.078), panel(mirror*.085, .753, .999))
            p += _bezier(p[-1], panel(mirror*.022, .753, .973),
                         panel(mirror*.017, .753, .825), panel(mirror*.094, .753, .867))[1:]
            mesh.tube(p, .017, ribs, 6)
        for x in (-.249, .249):
            mesh.tube([panel(x, .751, z) for z in (.368, 1.174)], .014, ribs, 6)
        if i in (0, 3, 5):
            mesh.loft([
                [panel(x, y, z) for x, y in ((.235, .744), (-.235, .744),
                                             (-.235, .772), (.235, .772))]
                for z in (1.316, 2.272)
            ], "Kiosk display")
            for z in (1.303, 2.276):
                mesh.tube([panel(x, .776, z) for x in (-.257, .257)], .018, ribs)


def _hooded_bin(mesh):
    hull = "Painted iron"
    points = ((-.29, -.25), (.29, -.25), (.29, .25), (-.29, .25))
    mesh.loft([[(x, y, z) for x, y in points] for z in (-.026, .083)], hull)
    mesh.block(0, -.228, .07, .58, .049, .663, hull)
    for x in (-.265, .265):
        mesh.block(x, .003, .064, .052, .50, .667, hull)
    mesh.loft([
        [(x, y, z) for y, z in ((-.270, .722), (0, 1.014), (.270, .722),
                                 (.270, .776), (0, 1.074), (-.270, .776))]
        for x in (-.304, .304)
    ], hull)
    mesh.lathe(((.091, .196), (.678, .196), (.691, .181)),
               "Dark opening", xy=(0, .012), n=16)


def build_furniture(to_world, ground):
    """Build the permanent furnishings; return their Blender collection.

    ``to_world(u, v)`` maps unmodified aerial pixels to metres and
    ``ground(x, y)`` supplies the surface elevation at each fixture.
    """
    collection = bpy.data.collections.new("Parque Sucre | Permanent Furniture")
    bpy.context.scene.collection.children.link(collection)

    def site(uv):
        x, y = to_world(*uv)
        return x, y, ground(x, y)

    def place(family, number, uv, build, target=None, offset=0):
        mesh = _Mesh()
        build(mesh)
        origin = site(uv)
        axis = (1, 0) if target is None else _unit(origin, to_world(*target))
        if offset:
            axis = (axis[0]*cos(offset) - axis[1]*sin(offset),
                    axis[0]*sin(offset) + axis[1]*cos(offset))
        return mesh.object(f"{family} {number:02d}", collection, origin, axis)

    for i, (u, v, angle, fu, fv, span) in enumerate(_STRAIGHT_SEATS, 1):
        dx, dy = _axis(angle*pi/180)
        origin = site((u, v))
        tx, ty = _unit(origin, to_world(u + 10*dx, v + 10*dy))
        fx, fy = to_world(fu, fv)
        if -ty*(fx-origin[0]) + tx*(fy-origin[1]) < 0:
            tx, ty = -tx, -ty
        mesh = _Mesh()
        _seat(mesh, lambda t, y, z: ((t-.5)*span, y, z), span, (.188, .812),
              "Worn stone" if i in (3, 7, 12, 15, 19) else "Stone",
              "Seat blush" if i in (4, 6, 9, 14, 17, 18) else None)
        mesh.object(f"Stone bench {i:02d}", collection, origin, (tx, ty))

    for i, (uvs, target, feet) in enumerate(_CURVED_SEATS, 1):
        points = [tuple(to_world(*uv)) for uv in uvs]
        origin = site(uvs[1])
        tx, ty = _unit(points[0], points[-1])
        fx, fy = to_world(*target)
        if -ty*(fx-origin[0]) + tx*(fy-origin[1]) < 0:
            points.reverse()
        path = _bend(points)
        pts = [path(n/16) for n in range(17)]
        span = sum(hypot(q[0]-p[0], q[1]-p[1]) for p, q in zip(pts, pts[1:]))

        def section(t, fore, z):
            x, y = path(t)
            tx, ty = _unit(path(t-.001), path(t+.001))
            return x-origin[0]-ty*fore, y-origin[1]+tx*fore, z+ground(x, y)-origin[2]

        mesh = _Mesh()
        _seat(mesh, section, span, [.095 + .81*j/(feet-1) for j in range(feet)],
              "Stone", samples=21 if feet > 2 else 13)
        mesh.object(f"Curved stone bench {i:02d}", collection, origin)

    for i, uv in enumerate(_KIOSKS, 1):
        place("Cast-iron corner kiosk", i, uv, _kiosk,
              (124, 101) if i == 1 else (865, uv[1]+32), offset=pi/8)
    for i, uv in enumerate(_COLUMNS, 1):
        place("Fluted stone lantern column", i, uv, lambda m: _column(m, False))
    for i, uv in enumerate(_CANDELABRA, 1):
        place("Three-light stone candelabrum", i, uv, lambda m: _column(m, True),
              (504, 476), offset=pi/2)
    for i, (uv, target) in enumerate(_GARDEN_LIGHTS, 1):
        place("Garden lantern", i, uv, _garden_light, target)
    for i, (uv, target) in enumerate(_CURB_LIGHTS, 1):
        place("Curbside double scroll lamp", i, uv, _scroll_light, target)
    place("Fixed hooded litter bin", 1, (113, 236), _hooded_bin, (85, 242), offset=-pi/2)
    return collection
