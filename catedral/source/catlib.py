import bpy, math, os
import numpy as np
from mathutils import Vector, geometry

S = 0.032
Z0 = 0.9


def fz(py):
    return (880 - py) * S + Z0


def fx(dx):
    return dx * S


TILE = {
    "M_Ashlar_Stone": 3.2,
    "M_Brick_Terracotta": 1.0,
    "M_Roof_Tile": 1.6,
}


class Fr:
    def __init__(s, O, A, B, D):
        s.O = Vector(O)
        s.A = Vector(A)
        s.B = Vector(B)
        s.D = Vector(D)

    def p(s, a, b, d):
        return tuple(s.O + s.A * a + s.B * b + s.D * d)

    def v(s, a, b, d):
        return s.A * a + s.B * b + s.D * d


FY = Fr((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
FX = Fr((0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
FZ = Fr((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))


def radial_frame(cx, cy, ang, R=0.0):
    n = Vector((math.cos(ang), math.sin(ang), 0))
    t = Vector((-math.sin(ang), math.cos(ang), 0))
    return Fr(Vector((cx, cy, 0)) + n * R, t, (0, 0, 1), n)


class Buf:
    def __init__(self):
        self.v = []
        self.f = []
        self.sw = []


BUFS = {}


def buf(mod, mat):
    return BUFS.setdefault((mod, mat), Buf())


def newell(pts):
    n = Vector((0, 0, 0))
    for i in range(len(pts)):
        a = Vector(pts[i])
        b = Vector(pts[(i + 1) % len(pts)])
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def add_face(b, pts, desired=None, swap=False):
    pts = [tuple(p) for p in pts]
    if desired is not None:
        n = newell(pts)
        if n.length < 1e-12:
            return
        if n.dot(Vector(desired)) < 0:
            pts.reverse()
    b.f.append(list(range(len(b.v), len(b.v) + len(pts))))
    b.v.extend(pts)
    b.sw.append(swap)


def area2(poly):
    s = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        s += x0 * y1 - x1 * y0
    return s


def ccw(poly):
    return list(poly) if area2(poly) > 0 else list(reversed(poly))


def cw(poly):
    return list(poly) if area2(poly) < 0 else list(reversed(poly))


def dedupe(poly, eps=1e-5):
    out = []
    for p in poly:
        if not out or (abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps):
            out.append(tuple(p))
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < eps and abs(out[0][1] - out[-1][1]) < eps:
        out.pop()
    return out


def ext(mod, mat, fr, outer, d0, d1, holes=(), caps=(True, True), swap=False):
    b = buf(mod, mat)
    outer = ccw(dedupe(outer))
    holes = [cw(dedupe(h)) for h in holes]
    loops = [outer] + holes
    if caps[0] or caps[1]:
        polys = [[Vector((p[0], p[1], 0)) for p in lp] for lp in loops]
        flat = [p for lp in loops for p in lp]
        tris = geometry.tessellate_polygon(polys)
        sgn = 1.0 if d1 >= d0 else -1.0
        for t in tris:
            if caps[0]:
                add_face(b, [fr.p(flat[i][0], flat[i][1], d0) for i in t], desired=fr.v(0, 0, -sgn), swap=swap)
            if caps[1]:
                add_face(b, [fr.p(flat[i][0], flat[i][1], d1) for i in t], desired=fr.v(0, 0, sgn), swap=swap)
    for lp in loops:
        n = len(lp)
        for i in range(n):
            p = lp[i]
            q = lp[(i + 1) % n]
            dx = q[0] - p[0]
            dy = q[1] - p[1]
            if abs(dx) + abs(dy) < 1e-9:
                continue
            add_face(
                b,
                [fr.p(p[0], p[1], d0), fr.p(q[0], q[1], d0), fr.p(q[0], q[1], d1), fr.p(p[0], p[1], d1)],
                desired=fr.v(dy, -dx, 0),
                swap=swap,
            )


def bx(mod, mat, x0, x1, y0, y1, z0, z1, skip="", swap=False):
    b = buf(mod, mat)
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    c = lambda x, y, z: (x, y, z)
    faces = {
        "f": ([c(x0, y0, z0), c(x1, y0, z0), c(x1, y0, z1), c(x0, y0, z1)], (0, -1, 0)),
        "k": ([c(x0, y1, z0), c(x1, y1, z0), c(x1, y1, z1), c(x0, y1, z1)], (0, 1, 0)),
        "l": ([c(x0, y0, z0), c(x0, y1, z0), c(x0, y1, z1), c(x0, y0, z1)], (-1, 0, 0)),
        "r": ([c(x1, y0, z0), c(x1, y1, z0), c(x1, y1, z1), c(x1, y0, z1)], (1, 0, 0)),
        "b": ([c(x0, y0, z0), c(x1, y0, z0), c(x1, y1, z0), c(x0, y1, z0)], (0, 0, -1)),
        "t": ([c(x0, y0, z1), c(x1, y0, z1), c(x1, y1, z1), c(x0, y1, z1)], (0, 0, 1)),
    }
    for k, (pts, nrm) in faces.items():
        if k in skip:
            continue
        add_face(b, pts, desired=nrm, swap=swap)


def lathe(mod, mat, cx, cy, prof, n=12, sx=1.0, sy=1.0, cap0=False, cap1=True, rot=0.0, swap=False):
    b = buf(mod, mat)
    rings = []
    for (r, z) in prof:
        ring = []
        for i in range(n):
            a = rot + 2 * math.pi * i / n
            ring.append((cx + r * sx * math.cos(a), cy + r * sy * math.sin(a), z))
        rings.append(ring)
    for k in range(len(prof) - 1):
        r0, z0 = prof[k]
        r1, z1 = prof[k + 1]
        if r0 < 1e-6 and r1 < 1e-6:
            continue
        nr, nz = (z1 - z0), -(r1 - r0)
        for i in range(n):
            j = (i + 1) % n
            am = rot + 2 * math.pi * (i + 0.5) / n
            des = (nr * math.cos(am), nr * math.sin(am), nz)
            if r0 < 1e-6:
                add_face(b, [(cx, cy, z0), rings[k + 1][j], rings[k + 1][i]], desired=des, swap=swap)
            elif r1 < 1e-6:
                add_face(b, [rings[k][i], rings[k][j], (cx, cy, z1)], desired=des, swap=swap)
            else:
                add_face(b, [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], desired=des, swap=swap)
    if cap0 and prof[0][0] > 1e-6:
        add_face(b, rings[0], desired=(0, 0, -1), swap=swap)
    if cap1 and prof[-1][0] > 1e-6:
        add_face(b, rings[-1], desired=(0, 0, 1), swap=swap)


def rect(a0, a1, b0, b1):
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


def ell(cx, cz, rx, rz, n=16, rot=0.0, a0=0.0):
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        x = rx * math.cos(a)
        z = rz * math.sin(a)
        pts.append((cx + x * math.cos(rot) - z * math.sin(rot), cz + x * math.sin(rot) + z * math.cos(rot)))
    return pts


def rrect(cx, cz, w, h, ang=0.0):
    pts = []
    for (x, z) in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
        pts.append((cx + x * math.cos(ang) - z * math.sin(ang), cz + x * math.sin(ang) + z * math.cos(ang)))
    return pts


def arc_pts(cx, cz, r, n, a_from=math.pi, a_to=0.0, ry=None):
    ry = r if ry is None else ry
    return [
        (cx + r * math.cos(a_from + (a_to - a_from) * i / n), cz + ry * math.sin(a_from + (a_to - a_from) * i / n))
        for i in range(n + 1)
    ]


def arch_poly(cx, zb, zs, r, n=10):
    return [(cx - r, zb), (cx - r, zs)] + arc_pts(cx, zs, r, n)[1:-1] + [(cx + r, zs), (cx + r, zb)]


def arch_ring_pts(cx, zs, r0, r1, n=10, a_from=math.pi, a_to=0.0):
    outer = arc_pts(cx, zs, r1, n, a_from, a_to)
    inner = arc_pts(cx, zs, r0, n, a_from, a_to)
    return outer + list(reversed(inner))


def poly_offset(path, d):
    out = []
    n = len(path)
    for i in range(n):
        a = path[max(i - 1, 0)]
        c = path[min(i + 1, n - 1)]
        tx, tz = c[0] - a[0], c[1] - a[1]
        L = math.hypot(tx, tz) or 1
        nx, nz = tz / L, -tx / L
        out.append((path[i][0] + nx * d, path[i][1] + nz * d))
    return out


def volute(cx, cz, r0, turns=1.25, w0=0.14, start=0.0, direction=1, n=14):
    outer = []
    inner = []
    for i in range(n + 1):
        t = i / n
        th = start + direction * t * 2 * math.pi * turns
        r = r0 * (1 - 0.82 * t)
        w = w0 * (1 - 0.65 * t)
        ux, uz = math.cos(th), math.sin(th)
        outer.append((cx + (r + w / 2) * ux, cz + (r + w / 2) * uz))
        inner.append((cx + max(r - w / 2, 0.01) * ux, cz + max(r - w / 2, 0.01) * uz))
    return outer + list(reversed(inner))


def leaf(cx, cz, length, width, ang):
    pts = []
    for (u, v) in [(0, 0), (.25, .55), (.6, .5), (1, 0), (.6, -.5), (.25, -.55)]:
        x = u * length
        z = v * width
        pts.append((cx + x * math.cos(ang) - z * math.sin(ang), cz + x * math.sin(ang) + z * math.cos(ang)))
    return pts


def finalize():
    out = {}
    for (mod, mat), b in BUFS.items():
        if not b.f:
            continue
        me = bpy.data.meshes.new(f"{mod}__{mat}")
        me.from_pydata(b.v, [], b.f)
        me.update()
        uvl = me.uv_layers.new(name="UVMap")
        tile = TILE.get(mat, 2.0)
        for pi, poly in enumerate(me.polygons):
            n = poly.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    u, v = co.x, co.y
                elif ax == 1:
                    u, v = co.x, co.z
                else:
                    u, v = co.y, co.z
                if b.sw[pi]:
                    u, v = v, u
                uvl.data[li].uv = (u / tile, v / tile)
        out[(mod, mat)] = me
    return out
