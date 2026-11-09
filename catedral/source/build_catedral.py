import bpy, math, os, sys, random
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib
import catlib
importlib.reload(catlib)
from catlib import *

OUT = os.environ.get("CAT_OUT", os.path.join(HERE, "out"))
os.makedirs(OUT, exist_ok=True)
STAGE = os.environ.get("CAT_STAGE", "all")

AS, CR, BR, WD, WO, BZ, GL, RT, DS = (
    "M_Ashlar_Stone", "M_Carved_Relief", "M_Brick_Terracotta", "M_White_Dome", "M_Wood_Door",
    "M_Bronze_Dark", "M_Glass_Dark", "M_Roof_Tile", "M_Dark_Stone",
)
PI = math.pi
W = 407 * S
WH = 254 * S
T = 1.8
ZC = fz(576)
ZT = fz(460)


# ------------------------------------------------------------------ facade
def pilaster(mod, x, zb, zt, w=0.7, proud=0.28, mat=CR):
    bx(mod, mat, x - w / 2 - .08, x + w / 2 + .08, -proud - .08, 0, zb, zb + .42, skip="kb")
    bx(mod, mat, x - w / 2, x + w / 2, -proud, 0, zb + .42, zt - .42, skip="kbt")
    bx(mod, mat, x - w / 2 - .06, x + w / 2 + .06, -proud - .05, 0, zt - .42, zt - .22, skip="kb")
    bx(mod, mat, x - w / 2 - .14, x + w / 2 + .14, -proud - .12, 0, zt - .22, zt, skip="kb")
    for o in (-.17, .17):
        bx(mod, AS, x + o - .06, x + o + .06, -proud - .02, -proud, zb + .7, zt - .75, skip="kbt")


def medallion(mod, cx, cz, rx, rz, base=0.0, n=16):
    ext(mod, CR, FY, ell(cx, cz, rx, rz, n), base - .0, base - .12, holes=[ell(cx, cz, rx * .78, rz * .78, n)], caps=(False, True))
    ext(mod, CR, FY, ell(cx, cz, rx * .78, rz * .78, n), base, base - .05, caps=(False, True))
    sh = [(-.38, .34), (.38, .34), (.38, -.04), (0, -.42), (-.38, -.04)]
    ext(mod, CR, FY, [(cx + a * rx, cz + b * rz) for a, b in sh], base - .05, base - .11, caps=(False, True))
    ext(mod, AS, FY, rect(cx - .05 * rx, cx + .05 * rx, cz - .22 * rz, cz + .26 * rz), base - .11, base - .15, caps=(False, True))
    ext(mod, AS, FY, rect(cx - .2 * rx, cx + .2 * rx, cz + .1 * rz, cz + .17 * rz), base - .11, base - .15, caps=(False, True))


def clock(mod, cx, cz, hands=(0.0, 0.0)):
    rim = []
    for i in range(24):
        a = 2 * PI * i / 24
        r = 1.52 if i % 2 == 0 else 1.40
        rim.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    ext(mod, CR, FY, rim, 0, -.12, holes=[ell(cx, cz, 1.18, 1.18, 24)], caps=(False, True))
    ext(mod, CR, FY, ell(cx, cz, 1.18, 1.18, 24), 0, -.04, holes=[ell(cx, cz, 1.08, 1.08, 24)], caps=(False, True))
    ext(mod, CR, FY, ell(cx, cz, 1.08, 1.08, 24), 0, -.04, caps=(False, True))
    ext(mod, CR, FY, ell(cx, cz, 1.18, 1.18, 24), -.04, -.15, holes=[ell(cx, cz, 1.09, 1.09, 24)], caps=(False, True))
    for k in range(12):
        a = 2 * PI * k / 12
        ext(mod, AS, FY, rrect(cx + .90 * math.cos(a), cz + .90 * math.sin(a), .16, .24, a - PI / 2), -.04, -.11, caps=(False, True))
    for ang, ln, wd in ((hands[0], .82, .09), (hands[1], .58, .12)):
        ext(mod, AS, FY, rrect(cx + (ln / 2) * math.sin(ang), cz + (ln / 2) * math.cos(ang), wd, ln, -ang), -.11, -.17, caps=(False, True))
    ext(mod, AS, FY, ell(cx, cz, .14, .14, 8), -.04, -.2, caps=(False, True))
    for sx in (-1, 1):
        for sz in (-1, 1):
            ang = math.atan2(sz, sx)
            ox, oz = cx + sx * 1.30, cz + sz * 1.30
            ext(mod, CR, FY, volute(ox, oz, .34, 1.2, .12, start=ang + PI * .5, direction=sx * sz), 0, -.1, caps=(False, True))


def round_window(mod, cx, cz):
    ext(mod, CR, FY, ell(cx, cz, 1.55, 1.55, 24), 0, -.12, holes=[ell(cx, cz, 1.2, 1.2, 24)], caps=(False, True))
    ext(mod, CR, FY, ell(cx, cz, 1.3, 1.3, 24), -.12, -.22, holes=[ell(cx, cz, 1.2, 1.2, 24)], caps=(False, True))
    ext(mod, AS, FY, ell(cx, cz, 1.55, 1.55, 24), -.12, -.18, holes=[ell(cx, cz, 1.4, 1.4, 24)], caps=(False, True))
    for k in range(16):
        a = 2 * PI * k / 16
        ext(mod, CR, FY, rrect(cx + 1.76 * math.cos(a), cz + 1.76 * math.sin(a), .2, .36, a - PI / 2), 0, -.1, caps=(False, True))
    ext(mod, GL, FY, ell(cx, cz, 1.22, 1.22, 24), .9, .96, caps=(True, False))


def baluster_row(mod, x0, x1, zb, h, step, skip_x=(), proud_y=-.15, mat=CR):
    x = x0
    while x <= x1:
        if not any(abs(x - s) < 0.5 for s in skip_x):
            prof = [(.12, zb), (.065, zb + h * .3), (.12, zb + h * .6), (.1, zb + h)]
            lathe(mod, mat, x, proud_y, prof, n=4, rot=PI / 4, cap0=False, cap1=False)
        x += step


def facade():
    M = "FACADE"
    rd = 67 * S
    zs_door = fz(730)
    # ---- lower + central wall with door notch
    outer = [(-W, Z0), (-rd, Z0), (-rd, zs_door)] + arc_pts(0, zs_door, rd, 16)[1:-1] + [(rd, zs_door), (rd, Z0), (W, Z0), (W, ZC), (WH, ZC), (WH, ZT), (-WH, ZT), (-WH, ZC), (-W, ZC)]
    holes = []
    for sg in (-1, 1):
        holes.append(arch_poly(sg * 309 * S, fz(757), fz(696), 20 * S, 10))
    holes.append(ell(0, fz(525), 37 * S, 37 * S, 24))
    ext(M, AS, FY, outer, 0, T, holes=holes)
    # ---- curved scroll gables (wings)
    curve = [(407, 575), (401, 567), (389, 550), (367, 526), (338, 503), (306, 487), (276, 476), (254, 470)]
    for sg in (-1, 1):
        path = [(sg * dx * S, fz(py)) for dx, py in curve]
        poly = path + [(sg * 254 * S, ZC), (sg * 407 * S, ZC)]
        ext(M, AS, FY, poly, 0, T - .3)
        off = poly_offset(path if sg > 0 else path, .42 if sg < 0 else -.42)
        strip = path + list(reversed([(p[0] - 0, p[1]) for p in poly_offset(path, -.4 if sg > 0 else .4)]))
        ext(M, CR, FY, strip, -.18, T + .1)
        ext(M, CR, FY, [(p[0], p[1]) for p in poly_offset(path, .0)] + list(reversed(poly_offset(path, -.2 if sg > 0 else .2))), -.3, -.18)
        # end finial
        fxp = sg * 400 * S
        bx(M, CR, fxp - .27, fxp + .27, -.3, .3, ZC, ZC + .85, skip="b")
        lathe(M, CR, fxp, 0, [(.2, ZC + .85), (.28, ZC + 1.0), (.2, ZC + 1.2), (.0, ZC + 1.35)], n=8)
        # gable reliefs
        medallion(M, sg * 262 * S, fz(543), 26 * S, 32 * S)
        ext(M, CR, FY, volute(sg * 340 * S, fz(541), .5, 1.3, .15, start=PI * .2, direction=-sg), 0, -.1, caps=(False, True))
        ext(M, CR, FY, volute(sg * 372 * S, fz(560), .35, 1.3, .12, start=PI * .6, direction=sg), 0, -.1, caps=(False, True))
        ext(M, CR, FY, volute(sg * 310 * S, fz(520), .4, 1.3, .13, start=PI * .1, direction=sg), 0, -.1, caps=(False, True))
        for (ax, ay, ang) in ((352, 520, .9), (322, 548, 1.9), (385, 545, .4), (300, 505, 1.2)):
            ext(M, CR, FY, leaf(sg * ax * S, fz(ay), .6, .22, ang if sg > 0 else PI - ang), 0, -.08, caps=(False, True))

    # ---- pilasters
    pil = [226, 115]
    for sg in (-1, 1):
        for p in pil:
            pilaster(M, sg * p * S, Z0, fz(642))
            pilaster(M, sg * p * S, fz(572), ZT)
        pilaster(M, sg * 397 * S, Z0, fz(642), w=.75, proud=.3)
        pilaster(M, sg * 397 * S, fz(572), fz(596), w=.75, proud=.3)
    allp = [sg * p * S for sg in (-1, 1) for p in pil + [397]]

    # ---- entablature
    bx(M, CR, -W, W, -.4, 0, fz(642), fz(632), skip="kb")
    bx(M, AS, -W, W, -.2, 0, fz(632), fz(600), skip="kb")
    bx(M, CR, -W, W, -.46, 0, fz(600), fz(592), skip="kb")
    bx(M, CR, -W, W, -.56, 0, fz(592), fz(588), skip="kb")
    bx(M, CR, -W, W, -.3, 0, fz(588), fz(584), skip="kb")
    bx(M, CR, -W, W, -.4, 0, fz(575), fz(570), skip="kb")
    bx(M, AS, -W, W, -.12, 0, fz(584), fz(575), skip="kb")
    x = -385 * S
    while x < 385 * S:
        if not any(abs(x - s) < 0.9 for s in allp):
            ext(M, CR, FY, ell(x, fz(616), .3, .24, 8), -.2, -.3, caps=(False, True))
            bx(M, CR, x - .09, x + .09, -.46, -.36, fz(598), fz(604), skip="kb")
        x += .83
    x = -390 * S
    while x < 390 * S:
        if not any(abs(x - s) < 0.5 for s in allp):
            bx(M, CR, x - .08, x + .08, -.52, -.46, fz(592), fz(588.5), skip="kb")
        x += .62
    baluster_row(M, -388 * S, 388 * S, fz(584), fz(584) - fz(575) + 0.05 - 0.0, .38, skip_x=allp, proud_y=-.13)
    # upper cornice under the towers
    bx(M, CR, -WH, WH, -.38, 0, fz(466), fz(460), skip="kb")
    bx(M, CR, -WH, WH, -.3, 0, fz(468), fz(466), skip="kb")

    # ---- relief fields
    for sg in (-1, 1):
        a, b = sorted((sg * 124 * S, sg * 216 * S))
        bx(M, CR, a, b, -.07, 0, fz(795), fz(645), skip="kb")
        a, b = sorted((sg * 124 * S, sg * 216 * S))
        bx(M, CR, a, b, -.06, 0, fz(572), fz(470), skip="kb")
        for (dx, py) in ((150, 677), (195, 677), (150, 740), (195, 740)):
            medallion(M, sg * dx * S, fz(py), 21 * S, 27 * S, base=-.07)
        medallion(M, sg * 366 * S, fz(668), 20 * S, 26 * S)
        medallion(M, sg * 252 * S, fz(672), 20 * S, 26 * S)
        for dx in (155, 195):
            ext(M, CR, FY, rrect(sg * dx * S, fz(790), .62, .3), -.07, -.13, caps=(False, True))
            ext(M, AS, FY, ell(sg * dx * S, fz(790), .17, .08, 8), -.13, -.17, caps=(False, True))
        bx(M, CR, *sorted((sg * 232 * S, sg * 392 * S)), -.1, 0, fz(776), fz(770), skip="kb")
        bx(M, CR, *sorted((sg * 232 * S, sg * 392 * S)), -.07, 0, fz(850), fz(846), skip="kb")
        # lower pilaster carved panels
        for k in range(4):
            bx(M, AS, sg * 397 * S - .17, sg * 397 * S + .17, -.38, -.3, fz(852) + k * .6, fz(852) + k * .6 + .42, skip="kb")
    ext(M, CR, FY, rect(-105 * S, 105 * S, fz(572), fz(470)), 0, -.06, holes=[ell(0, fz(525), 1.3, 1.3, 24)], caps=(False, True))

    # ---- clocks, round window, central foliage
    clock(M, -168 * S, fz(525), hands=(PI * .9, PI * .33))
    clock(M, 168 * S, fz(525), hands=(PI * 1.1, PI * .68))
    round_window(M, 0, fz(525))
    for sg in (-1, 1):
        ext(M, CR, FY, volute(sg * 82 * S, fz(495), .42, 1.3, .13, start=PI * .3, direction=-sg), 0, -.1, caps=(False, True))
        ext(M, CR, FY, volute(sg * 80 * S, fz(552), .4, 1.3, .13, start=PI * 1.1, direction=sg), 0, -.1, caps=(False, True))
        ext(M, CR, FY, volute(sg * 60 * S, fz(520), .3, 1.2, .1, start=0, direction=sg), 0, -.1, caps=(False, True))
        for (ax, ay, ang) in ((70, 502, .3), (88, 530, 1.2), (96, 545, 0.2), (62, 556, 1.7), (95, 490, 0.6)):
            ext(M, CR, FY, leaf(sg * ax * S, fz(ay), .5, .2, ang if sg > 0 else PI - ang), 0, -.08, caps=(False, True))
    for sg in (-1, 1):
        for (cx_, cy_, st, dr) in ((101, 482, .2, 1), (40, 483, 1.2, -1), (40, 567, .5, 1), (102, 568, 1.6, -1), (72, 508, 2.2, 1), (72, 545, 3.4, -1)):
            ext(M, CR, FY, volute(sg * cx_ * S, fz(cy_), .26, 1.25, .1, start=st, direction=dr * sg), 0, -.09, caps=(False, True))
        for (ax, ay, ang) in ((52, 487, .2), (52, 563, 1.9), (108, 520, 1.5), (108, 535, 1.7)):
            ext(M, CR, FY, leaf(sg * ax * S, fz(ay), .42, .17, ang if sg > 0 else PI - ang), 0, -.08, caps=(False, True))
        for (ax, ay) in ((96, 547), (88, 498)):
            ext(M, CR, FY, ell(sg * ax * S, fz(ay), .3, .3, 8), -.0, -.08, caps=(False, True))
            ext(M, AS, FY, ell(sg * ax * S, fz(ay), .12, .12, 6), -.08, -.12, caps=(False, True))

    # ---- door
    door(M)
    for sg in (-1, 1):
        side_window(M, sg * 309 * S)


def side_window(M, cx):
    zb = fz(757)
    zs = fz(696)
    r = 20 * S
    ext(M, CR, FY, arch_poly(cx, fz(768), fz(693), 33 * S, 12), 0, -.14, holes=[arch_poly(cx, zb - .02, zs, r, 10)], caps=(False, True))
    ext(M, CR, FY, arch_poly(cx, fz(768), fz(693), 33 * S, 12), -.14, -.2, holes=[arch_poly(cx, zb - .02, zs, r + .2, 10)], caps=(False, True))
    ext(M, GL, FY, arch_poly(cx, zb, zs, r, 10), .9, .96, caps=(True, False))
    bx(M, CR, cx - 1.25, cx + 1.25, -.34, 0, fz(768), fz(774), skip="kb")
    bx(M, CR, cx - .95, cx + .95, -.24, 0, fz(774), fz(786), skip="kb")
    for sg in (-1, 1):
        for k in range(3):
            bx(M, AS, cx + sg * .83 - .1, cx + sg * .83 + .1, -.3, -.2, zb + .3 + k * .75, zb + .3 + k * .75 + .5, skip="kb")
    bx(M, CR, cx - .2, cx + .2, -.3, 0, zs + r + .18, zs + r + .55, skip="kb")


def door(M):
    rd = 67 * S
    zs = fz(730)
    r1 = rd + .30
    r2 = 85 * S
    ext(M, CR, FY, arch_ring_pts(0, zs, rd, r1, 16), 0, -.22, caps=(False, True))
    n = 11
    for k in range(n):
        a0 = PI - PI * k / n - .015
        a1 = PI - PI * (k + 1) / n + .015
        pts = [(r1 * math.cos(a0), zs + r1 * math.sin(a0)), (r2 * math.cos(a0), zs + r2 * math.sin(a0)),
               (r2 * math.cos(a1), zs + r2 * math.sin(a1)), (r1 * math.cos(a1), zs + r1 * math.sin(a1))]
        ext(M, CR if k % 2 else AS, FY, pts, 0, -.12 if k % 2 else -.17, caps=(False, True))
    ext(M, CR, FY, rect(-.3, .3, zs + r2 - .15, zs + r2 + .3), 0, -.26, caps=(False, True))
    for sg in (-1, 1):
        a, b = sorted((sg * rd, sg * (r2 + .02)))
        bx(M, CR, a, b, -.24, 0, Z0, zs, skip="kbt")
        bx(M, CR, a - .06 * sg, b + .06 * sg, -.3, 0, zs - .3, zs, skip="kb")
        bx(M, CR, a - .08 * sg, b + .08 * sg, -.3, 0, Z0, Z0 + .45, skip="kb")
        for k in range(4):
            cxj = (a + b) / 2
            ext(M, AS, FY, rect(cxj - .17, cxj + .17, Z0 + .85 + k * .9, Z0 + 1.45 + k * .9), -.24, -.31, caps=(False, True))
    # door leaves
    for sg in (-1, 1):
        a, b = sorted((sg * .04, sg * rd))
        bx(M, WO, a, b, .5, .7, Z0, zs, skip="kb")
        mid = (a + b) / 2
        rows = [(Z0 + .3, Z0 + 1.25), (Z0 + 1.45, Z0 + 2.55), (Z0 + 2.75, zs - .3)]
        for (z0, z1) in rows:
            bx(M, WO, mid - .85, mid + .85, .4, .5, z0, z1, skip="kb")
            ext(M, WO, FY, rrect(mid, (z0 + z1) / 2, .3, .3, PI / 4), .4, .33, caps=(False, True))
    bx(M, WO, -.05, .05, .4, .7, Z0, zs, skip="kb")
    bx(M, WO, -rd, rd, .38, .7, zs - .1, zs + .05, skip="kb")
    nf = 9
    for k in range(nf):
        a0 = PI - PI * k / nf
        a1 = PI - PI * (k + 1) / nf
        pts = [(.2 * math.cos(a0), zs + .2 * math.sin(a0)), (rd * math.cos(a0), zs + rd * math.sin(a0)),
               (rd * math.cos(a1), zs + rd * math.sin(a1)), (.2 * math.cos(a1), zs + .2 * math.sin(a1))]
        ext(M, WO, FY, pts, .7, .5 if k % 2 == 0 else .42, caps=(False, True))
    bx(M, DS, -rd, rd, -.5, .7, Z0 - .04, Z0 + .06, skip="b")


# ------------------------------------------------------------------ crowns, bells, statue
def crown(M, cx, cy, z0, rd, lant=1.0, cross=False):
    hs = 1.88
    bx(M, WD, cx - hs, cx + hs, cy - hs, cy + hs, z0, z0 + .28, skip="b")
    hh = rd * .95
    prof = [(rd, z0 + .28)] + [(rd * math.cos(PI / 2 * k / 6), z0 + .28 + hh * math.sin(PI / 2 * k / 6)) for k in range(1, 7)]
    lathe(M, WD, cx, cy, prof, n=20)
    for off in (-1.1, 0, 1.1):
        for (ax, ay) in ((off, -1.62), (off, 1.62), (-1.62, off), (1.62, off)):
            if abs(ax) > 1.5 and abs(ay) > 1.5:
                continue
            lathe(M, WD, cx + ax, cy + ay, [(.2, z0 + .28), (.0, z0 + .72)], n=4, rot=PI / 4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = cx + sx * 1.58, cy + sy * 1.58
            bx(M, WD, px - .3, px + .3, py - .3, py + .3, z0 + .28, z0 + 1.0, skip="b")
            bx(M, BZ, px + sx * .3 - (0 if sx > 0 else .03), px + sx * .3 + (.03 if sx > 0 else 0), py - .08, py + .08, z0 + .62, z0 + .8)
            bx(M, BZ, px - .08, px + .08, py + sy * .3 - (0 if sy > 0 else .03), py + sy * .3 + (.03 if sy > 0 else 0), z0 + .62, z0 + .8)
            lathe(M, WD, px, py, [(.2, z0 + 1.0), (.16, z0 + 1.1), (.21, z0 + 1.28), (.16, z0 + 1.42), (0, z0 + 1.5)], n=8)
    zt = z0 + .28 + hh
    s = lant
    prof = [(.24 * s, zt - .05), (.22 * s, zt + .3 * s), (.32 * s, zt + .34 * s), (.32 * s, zt + .42 * s), (.2 * s, zt + .5 * s),
            (.36 * s, zt + .72 * s), (.44 * s, zt + 1.0 * s), (.36 * s, zt + 1.28 * s), (.18 * s, zt + 1.42 * s),
            (.14 * s, zt + 1.52 * s), (.2 * s, zt + 1.6 * s), (.14 * s, zt + 1.72 * s), (0, zt + 1.78 * s)]
    lathe(M, WD, cx, cy, prof, n=10)
    if cross:
        zc0 = zt + 1.7 * s
        bx(M, BZ, cx - .045, cx + .045, cy - .045, cy + .045, zc0, zc0 + 1.25)
        bx(M, BZ, cx - .3, cx + .3, cy - .04, cy + .04, zc0 + .7, zc0 + .8)
        bx(M, BZ, cx - .18, cx + .18, cy - .03, cy + .03, zc0 + .95, zc0 + 1.02)
        lathe(M, BZ, cx, cy, [(.12, zc0 - .02), (.14, zc0 + .12), (0, zc0 + .22)], n=6)


def bell(M, cx, cy, ztop):
    prof = [(.07, ztop), (.2, ztop - .1), (.28, ztop - .32), (.34, ztop - .7), (.43, ztop - 1.0), (.45, ztop - 1.08)]
    lathe(M, BZ, cx, cy, prof, n=10)
    lathe(M, BZ, cx, cy, [(.1, ztop - 1.05), (.12, ztop - 1.2), (0, ztop - 1.28)], n=6)


def statue(M, cx, cy, z0):
    lathe(M, BZ, cx, cy, [(.46, z0), (.44, z0 + .45), (.34, z0 + 1.1), (.3, z0 + 1.6), (.34, z0 + 1.82), (.2, z0 + 2.0), (.12, z0 + 2.04)], n=8)
    lathe(M, BZ, cx, cy, [(.1, z0 + 2.0), (.17, z0 + 2.14), (.17, z0 + 2.28), (.1, z0 + 2.4), (0, z0 + 2.44)], n=8)
    bx(M, BZ, cx - .1, cx + .34, cy - .32, cy - .2, z0 + 1.25, z0 + 1.7)
    bx(M, BZ, cx - .45, cx - .28, cy - .22, cy + .02, z0 + 1.1, z0 + 1.8)


def side_tower(mod, cx, sg):
    M = mod
    hw = 87 * S
    D = 2 * hw
    zb = ZT
    zcap = fz(292)
    zspr = fz(350)
    ho = 32 * S
    tw = 1.2
    y0, y1 = 0.0, D
    # shaft below belfry
    bx(M, AS, cx - hw, cx + hw, T, y1, Z0, zb, skip="b")
    bx(M, AS, cx - hw, cx + hw, y1 - .3, y1, Z0, zb, skip="b")
    bx(M, BR, cx - hw, cx + hw, y0, y1, zb - .0, zb + .06 + .3, skip="b")
    # belfry walls
    hole = arch_poly(cx, zb + .35, zspr, ho, 12)
    ext(M, BR, FY, rect(cx - hw, cx + hw, zb, zcap), y0, tw, holes=[hole], caps=(True, True))
    ext(M, BR, FY, rect(cx - hw, cx + hw, zb, zcap), y1 - tw, y1, holes=[hole], caps=(True, True))
    holes_side = [arch_poly(D / 2, zb + .35, zspr, ho, 12)]
    for xs in (cx - hw, cx + hw - tw):
        ext(M, BR, FX, rect(tw, D - tw, zb, zcap), xs, xs + tw, holes=holes_side, caps=(True, True))
    # stone facing: corner piers with columns
    zs_ = zspr
    for face in range(4):
        for side in (-1, 1):
            if face in (0, 1):
                yy = -.2 if face == 0 else y1 + .0
                yy2 = 0 if face == 0 else y1 + .2
                a, b = sorted((cx + side * hw, cx + side * (ho + .08)))
                bx(M, AS, a - (.2 if side < 0 else 0), b + (0 if side < 0 else .2), min(yy, yy2), max(yy, yy2), zb, zs_, skip="" if face == 0 else "")
                capx = (a + b) / 2
                bx(M, CR, a - (.26 if side < 0 else 0), b + (0 if side < 0 else .26), min(yy, yy2) - (.12 if face == 0 else 0), max(yy, yy2) + (.12 if face == 1 else 0), zs_, zs_ + .3)
                ccx = cx + side * (ho + .35)
                ccy = -.06 if face == 0 else y1 + .06
                lathe(M, CR, ccx, ccy + (-.2 if face == 0 else .2), [(.2, zb), (.17, zb + .3), (.17, zs_ - .45), (.26, zs_ - .38), (.26, zs_)], n=8, cap1=True)
            else:
                xx = cx - hw - .2 if face == 2 else cx + hw
                xx2 = cx - hw if face == 2 else cx + hw + .2
                a, b = sorted((D / 2 + side * ho + side * .08, D / 2 + side * hw))
                bx(M, AS, min(xx, xx2), max(xx, xx2), a - (0 if side > 0 else 0), b, zb, zs_)
                bx(M, CR, min(xx, xx2) - (.12 if face == 2 else 0), max(xx, xx2) + (.12 if face == 3 else 0), a, b, zs_, zs_ + .3)
                ccy2 = D / 2 + side * (ho + .35)
                ccx2 = (cx - hw - .2 - .06) if face == 2 else (cx + hw + .2 + .06)
                lathe(M, CR, ccx2 + (.0), ccy2, [(.2, zb), (.17, zb + .3), (.17, zs_ - .45), (.26, zs_ - .38), (.26, zs_)], n=8)
    # arch rings (stone hood)
    ring = arch_ring_pts(cx, zspr, ho + .02, ho + .5, 12)
    ext(M, CR, FY, ring, 0, -.17, caps=(False, True))
    ext(M, CR, FY, arch_ring_pts(cx, zspr, ho + .5, ho + .66, 12), 0, -.1, caps=(False, True))
    ext(M, CR, FY, ring, y1, y1 + .17, caps=(False, True))
    ring_y = arch_ring_pts(D / 2, zspr, ho + .02, ho + .5, 12)
    ext(M, CR, FX, ring_y, cx - hw, cx - hw - .17, caps=(False, True))
    ext(M, CR, FX, ring_y, cx + hw, cx + hw + .17, caps=(False, True))
    # balustrades
    zbal = zb + .35
    hb = 1.0
    for face in range(4):
        if face in (0, 1):
            yb = .35 if face == 0 else y1 - .75
            bx(M, CR, cx - ho, cx + ho, yb, yb + .4, zbal, zbal + .1)
            bx(M, CR, cx - ho, cx + ho, yb - .03, yb + .43, zbal + hb - .12, zbal + hb)
            baluster_row(M, cx - ho + .2, cx + ho - .15, zbal + .1, hb - .22, .4, proud_y=yb + .2)
        else:
            xb = cx - hw + .35 if face == 2 else cx + hw - .75
            bx(M, CR, xb, xb + .4, D / 2 - ho, D / 2 + ho, zbal, zbal + .1)
            bx(M, CR, xb - .03, xb + .43, D / 2 - ho, D / 2 + ho, zbal + hb - .12, zbal + hb)
            yy = D / 2 - ho + .2
            while yy < D / 2 + ho - .1:
                lathe(M, CR, xb + .2, yy, [(.12, zbal + .1), (.065, zbal + .1 + .3 * (hb - .22)), (.12, zbal + .1 + .6 * (hb - .22)), (.1, zbal + hb - .12)], n=4, rot=PI / 4)
                yy += .4
    # beam + bell
    bx(M, BZ, cx - hw + .4, cx + hw - .4, D / 2 - .09, D / 2 + .09, zspr - .1, zspr + .12)
    bell(M, cx, D / 2, zspr - .1)
    # floor / cornice
    steps = [(.14, .0, .28), (.3, .28, .55), (.44, .55, .83)]
    for (o, a, b) in steps:
        bx(M, BR, cx - hw - o, cx + hw + o, -o, D + o, zcap + a, zcap + b, skip="b")
    for k in range(8):
        for face in range(4):
            u = -hw + .55 + k * (2 * hw - 1.1) / 7
            if face == 0:
                bx(M, BR, cx + u - .13, cx + u + .13, -.13, 0, zcap - .45, zcap, skip="kb")
            elif face == 1:
                bx(M, BR, cx + u - .13, cx + u + .13, y1, y1 + .13, zcap - .45, zcap, skip="kb")
    for k in range(8):
        v = .55 + k * (D - 1.1) / 7
        bx(M, BR, cx - hw - .13, cx - hw, v - .13, v + .13, zcap - .45, zcap, skip="rb")
        bx(M, BR, cx + hw, cx + hw + .13, v - .13, v + .13, zcap - .45, zcap, skip="lb")
    zt = zcap + .83
    crown(M, cx, D / 2, zt, 1.4, lant=.8)


def center_tower():
    M = "TOWER_C"
    hw = 70 * S
    D = 2 * hw
    zf = fz(350)
    zcap = fz(182)
    ho = 32 * S
    zsill = fz(325)
    zspr = fz(242)
    tw = 1.0
    ztop = zcap
    # scroll panel (brick) in front of nave gable
    sp = [(-93 * S, fz(466)), (93 * S, fz(466)), (93 * S, fz(380)), (88 * S, fz(372)), (80 * S, fz(358)), (71 * S, fz(350)),
          (-71 * S, fz(350)), (-80 * S, fz(358)), (-88 * S, fz(372)), (-93 * S, fz(380))]
    ext(M, BR, FY, sp, 0, T - .2)
    rc = fz(466)
    ro = 87 * S
    infill = arc_pts(0, rc, 75 * S, 20, PI, 0)
    ext(M, AS, FY, infill, 0, -.12, caps=(False, True))
    ext(M, CR, FY, arch_ring_pts(0, rc, 75 * S, ro, 20), 0, -.2, caps=(False, True))
    ext(M, CR, FY, arch_ring_pts(0, rc, ro, ro + .2, 20), 0, -.12, caps=(False, True))
    for sg in (-1, 1):
        ext(M, CR, FY, volute(sg * 78 * S, fz(392), .5, 1.3, .14, start=PI * .5 if sg > 0 else PI * .5, direction=-sg), -0.0, -.1, caps=(False, True))
        ext(M, CR, FY, volute(sg * 60 * S, fz(358), .3, 1.2, .1, start=0, direction=sg), 0, -.1, caps=(False, True))
        ext(M, CR, FY, leaf(sg * 88 * S, fz(402), .5, .2, PI / 2 + sg * .5), 0, -.08, caps=(False, True))
    # keystone & lunette studs
    bx(M, CR, -.28, .28, -.28, 0, fz(466) + (ro - .0) - .55 + 0, fz(466) + ro + .3 - .0, skip="kb")
    # base block behind
    bx(M, BR, -hw, hw, T - .2, D, fz(466), zf, skip="fb")
    # belfry walls
    hole = arch_poly(0, zsill, zspr, ho, 12)
    ext(M, BR, FY, rect(-hw, hw, zf, zcap), 0, tw, holes=[hole])
    ext(M, BR, FY, rect(-hw, hw, zf, zcap), D - tw, D, holes=[hole])
    for xs in (-hw, hw - tw):
        ext(M, BR, FX, rect(tw, D - tw, zf, zcap), xs, xs + tw)
    bx(M, BR, -hw, hw, 0, D, zf - .3, zf + .0, skip="")
    # arch hoods
    ring = arch_ring_pts(0, zspr, ho + .02, ho + .5, 12)
    ext(M, CR, FY, ring, 0, -.17, caps=(False, True))
    ext(M, CR, FY, arch_ring_pts(0, zspr, ho + .5, ho + .66, 12), 0, -.1, caps=(False, True))
    ext(M, CR, FY, ring, D, D + .17, caps=(False, True))
    for xs, dd in ((-hw, -.12), (hw, .12)):
        ext(M, CR, FX, arch_ring_pts(D / 2, zspr, .55, 1.15, 12), xs, xs + dd, caps=(False, True))
    # impost blocks and pier faces
    for sg in (-1, 1):
        a, b = sorted((sg * ho, sg * (ho + .5)))
        bx(M, CR, a - .1, b + .1, -.26, 0, zspr - .1, zspr + .22, skip="kb")
        bx(M, CR, a - .1, b + .1, D, D + .26, zspr - .1, zspr + .22, skip="fb")
        for k in range(3):
            xx = sg * (hw - .45)
            ext(M, AS, FY, rect(xx - .2, xx + .2, zf + .35 + k * .85, zf + .8 + k * .85), 0, -.1, caps=(False, True))
    # sill panel with scallops
    for k in range(5):
        xx = -.8 + k * .4
        ext(M, CR, FY, ell(xx, zsill - .45, .15, .22, 8), 0, -.1, caps=(False, True))
    bx(M, CR, -ho - .3, ho + .3, -.2, 0, zsill - .1, zsill + .0, skip="kb")
    # pedestal + statue
    bx(M, CR, -.65, .65, .25, 1.35, zsill, zsill + .35)
    statue(M, 0, .8, zsill + .35)
    # cornice
    steps = [(.14, .0, .26), (.3, .26, .52), (.44, .52, .78)]
    for (o, a, b) in steps:
        bx(M, BR, -hw - o, hw + o, -o, D + o, zcap + a, zcap + b, skip="b")
    for k in range(6):
        u = -hw + .5 + k * (2 * hw - 1.0) / 5
        bx(M, BR, u - .13, u + .13, -.13, 0, zcap - .4, zcap, skip="kb")
        bx(M, BR, u - .13, u + .13, D, D + .13, zcap - .4, zcap, skip="fb")
    zt = zcap + .78
    crown(M, 0, D / 2, zt, 1.3, lant=1.0, cross=True)


def platform():
    M = "PLATFORM"
    cy = -.5
    for (r, h) in ((5.0, Z0), (5.7, .6), (6.4, .3)):
        pts = [(r * math.cos(PI + PI * i / 28), cy + r * math.sin(PI + PI * i / 28)) for i in range(29)]
        pts = pts + [(r, 0.0), (-r, 0.0)]
        ext(M, DS, FZ, pts, 0.0, h, caps=(False, True))
    for sg in (-1, 1):
        a, b = sorted((sg * 5.3, sg * 13.4))
        bx(M, AS, a, b, -2.2, 0, 0, fz(858), skip="")
        bx(M, CR, a - (.1 if sg > 0 else -.1) * 0, b + (.0), -2.34, 0, fz(858), fz(858) + .18, skip="b")
        px = sg * 5.55
        bx(M, AS, px - .38, px + .38, -2.2, -1.45, 0, fz(850) + .85)
        bx(M, CR, px - .46, px + .46, -2.3, -1.35, fz(850) + .85, fz(850) + 1.05)
        lathe(M, CR, px, -1.82, [(.22, fz(850) + 1.05), (.3, fz(850) + 1.2), (.0, fz(850) + 1.55)], n=8)


WN = WH
WA = W - .75
ZA = 8.4
ZE = 12.9
ZR = 16.5
ZAI = 10.4
ZPE = 10.8
ZPR = 13.9
YT = 2 * 87 * S
YC = 37.2
YE = YC + 1.0
YP = YE + 10.0
XP = 6.5
PITCH = (ZR - ZE) / WN
BAYS = [3.0 + 4.2 * k for k in range(9)]
BAYC = [5.1 + 4.2 * k for k in range(8)]
PORTAL = 4


def hole_arch(c, zb, zs, hw):
    return arch_poly(c, zb, zs, hw, 10)


def win_deco(M, fr, face_d, sgn, c, zb, zs, hw, proud=.14, glass_in=.4):
    outer = arch_poly(c, zb - .2, zs, hw + .36, 12)
    ext(M, CR, fr, outer, face_d, face_d + sgn * proud, holes=[hole_arch(c, zb, zs, hw)], caps=(False, True))
    ext(M, GL, fr, hole_arch(c, zb, zs, hw), face_d - sgn * glass_in, face_d - sgn * (glass_in - .05), caps=(False, True))
    k0 = face_d + sgn * proud
    if fr is FX:
        bx(M, CR, min(face_d, face_d + sgn * (proud + .14)), max(face_d, face_d + sgn * (proud + .14)), c - hw - .5, c + hw + .5, zb - .32, zb - .2, skip="")
        bx(M, CR, min(face_d, face_d + sgn * (proud + .1)), max(face_d, face_d + sgn * (proud + .1)), c - .16, c + .16, zs + hw + .2, zs + hw + .5, skip="")
    else:
        bx(M, CR, c - hw - .5, c + hw + .5, min(face_d, face_d + sgn * (proud + .14)), max(face_d, face_d + sgn * (proud + .14)), zb - .32, zb - .2, skip="")
        bx(M, CR, c - .16, c + .16, min(face_d, face_d + sgn * (proud + .1)), max(face_d, face_d + sgn * (proud + .1)), zs + hw + .2, zs + hw + .5, skip="")


def round_deco(M, fr, face_d, sgn, c, zc, r, proud=.14):
    ext(M, CR, fr, ell(c, zc, r + .38, r + .38, 20), face_d, face_d + sgn * proud, holes=[ell(c, zc, r, r, 20)], caps=(False, True))
    ext(M, CR, fr, ell(c, zc, r + .18, r + .18, 20), face_d + sgn * proud, face_d + sgn * (proud + .08), holes=[ell(c, zc, r, r, 20)], caps=(False, True))
    ext(M, GL, fr, ell(c, zc, r, r, 20), face_d - sgn * .4, face_d - sgn * .35, caps=(False, True))


def pilx(M, face, sgn, y, zb, zt, w=.8, proud=.4, mat=CR):
    a, b = sorted((face, face + sgn * proud))
    bx(M, mat, a, b, y - w / 2, y + w / 2, zb, zt - .4, skip="bt")
    a2, b2 = sorted((face, face + sgn * (proud + .1)))
    bx(M, mat, a2, b2, y - w / 2 - .08, y + w / 2 + .08, zt - .4, zt, skip="b")


def band_x(M, face, sgn, y0, y1, z0, z1, proud, mat=CR):
    a, b = sorted((face, face + sgn * proud))
    bx(M, mat, a, b, y0, y1, z0, z1, skip="bk" if False else "")


def buttress(M, face, sgn, y):
    za = 4.8
    a, b = sorted((face - sgn * .1, face + sgn * .7))
    bx(M, AS, a, b, y - .5, y + .5, Z0, za, skip="b")
    a, b = sorted((face - sgn * .1, face + sgn * .46))
    bx(M, AS, a, b, y - .42, y + .42, za, ZA - .6, skip="b")
    prof = [(face - sgn * .1, ZA - .6), (face + sgn * .46, ZA - .6), (face + sgn * .46, ZA - .45), (face - sgn * .1, ZA + .15)]
    ext(M, CR, FY, prof, y - .46, y + .46)
    prof2 = [(face - sgn * .1, za), (face + sgn * .7, za), (face + sgn * .7, za + .15), (face + sgn * .46, za + .35), (face - sgn * .1, za + .35)]
    ext(M, CR, FY, prof2, y - .54, y + .54)


def side_portal(M, sg, c):
    face = sg * WA
    zs = 4.9
    hw = 1.0
    ext(M, CR, FX, arch_ring_pts(c, zs, hw, hw + .42, 14), face, face + sg * .16, caps=(False, True))
    ext(M, CR, FX, arch_ring_pts(c, zs, hw + .42, hw + .62, 14), face, face + sg * .09, caps=(False, True))
    for k in range(7):
        a0 = PI - PI * k / 7 - .02
        a1 = PI - PI * (k + 1) / 7 + .02
        r1, r2 = hw + .42, hw + .62
        pts = [(c + r1 * math.cos(a0), zs + r1 * math.sin(a0)), (c + r2 * math.cos(a0), zs + r2 * math.sin(a0)),
               (c + r2 * math.cos(a1), zs + r2 * math.sin(a1)), (c + r1 * math.cos(a1), zs + r1 * math.sin(a1))]
        ext(M, CR if k % 2 else AS, FX, pts, face, face + sg * (.17 if k % 2 else .13), caps=(False, True))
    for s2 in (-1, 1):
        a, b = sorted((c + s2 * hw, c + s2 * (hw + .62)))
        bx(M, CR, *sorted((face, face + sg * .2)), a, b, Z0, zs, skip="")
    xa, xb = sorted((face - sg * .35, face - sg * .55))
    for s2 in (-1, 1):
        a, b = sorted((c + s2 * .02, c + s2 * hw))
        bx(M, WO, xa, xb, a, b, Z0, zs, skip="")
        mid = (a + b) / 2
        for (z0, z1) in ((Z0 + .3, Z0 + 1.5), (Z0 + 1.7, zs - .25)):
            xa2, xb2 = sorted((face - sg * .35, face - sg * .27))
            bx(M, WO, xa2, xb2, mid - .38, mid + .38, z0, z1)
    nf = 7
    for k in range(nf):
        a0 = PI - PI * k / nf
        a1 = PI - PI * (k + 1) / nf
        pts = [(c + .15 * math.cos(a0), zs + .15 * math.sin(a0)), (c + hw * math.cos(a0), zs + hw * math.sin(a0)),
               (c + hw * math.cos(a1), zs + hw * math.sin(a1)), (c + .15 * math.cos(a1), zs + .15 * math.sin(a1))]
        ext(M, WO, FX, pts, face - sg * .55, face - sg * (.35 if k % 2 == 0 else .27), caps=(False, True))
    bx(M, DS, *sorted((face + sg * .7, face - sg * .5)), c - hw - .62, c + hw + .62, Z0 - .03, Z0 + .08, skip="b")


def modillions(M, face, sg, y0, y1, zt, step=.9):
    y = y0 + .45
    a, b = sorted((face, face + sg * .5))
    while y < y1 - .3:
        bx(M, CR, a, b, y - .16, y + .16, zt - .62, zt - .36, skip="bt")
        y += step


def body_stage():
    M = "NAVE"
    bx(M, AS, -W - .35, W + .35, 0, T + .4, 0, Z0, skip="fb")
    bx(M, AS, -WA - .4, WA + .4, T, YE + .35, 0, Z0, skip="fb")
    bx(M, AS, -XP - .35, XP + .35, YE, YP + .35, 0, Z0, skip="b")
    for sg in (-1, 1):
        face = sg * WA
        door_c = BAYC[PORTAL]
        wins = [(c, 3.3, 5.7, .75) for k, c in enumerate(BAYC) if k != PORTAL]
        zsd = 4.9
        hwd = 1.0
        outline = [(T, Z0), (door_c - hwd, Z0), (door_c - hwd, zsd)] + arc_pts(door_c, zsd, hwd, 14)[1:-1] + [(door_c + hwd, zsd), (door_c + hwd, Z0), (YC, Z0), (YC, ZA), (T, ZA)]
        d0, d1 = (face, face - sg * 1.0)
        ext(M, AS, FX, outline, min(d0, d1), max(d0, d1), holes=[hole_arch(c, zb, zs, hw) for c, zb, zs, hw in wins])
        for c, zb, zs, hw in wins:
            win_deco(M, FX, face, sg, c, zb, zs, hw)
        side_portal(M, sg, door_c)
        for y in BAYS:
            buttress(M, face, sg, y)
        a, b = sorted((face - sg * .1, face + sg * .5))
        bx(M, CR, a, b, T, YE, ZA - .35, ZA, skip="b")
        modillions(M, face, sg, T, YE, ZA, step=1.05)
        a, b = sorted((face - sg * .1, face + sg * .6))
        bx(M, CR, a, b, T, YE, ZA, ZA + .12, skip="b")
        bx(M, CR, *sorted((face, face + sg * .14)), T, YE, Z0, Z0 + .38, skip="b")

        face = sg * WN
        wins = [(c, 10.9, 11.8, .55) for c in BAYC[1:]]
        d0, d1 = (face, face - sg * 1.0)
        ext(M, AS, FX, rect(YT, YC + 1.0, 9.4, ZE), min(d0, d1), max(d0, d1), holes=[hole_arch(c, zb, zs, hw) for c, zb, zs, hw in wins])
        for c, zb, zs, hw in wins:
            win_deco(M, FX, face, sg, c, zb, zs, hw, proud=.12)
        for y in BAYS[1:]:
            pilx(M, face, sg, y, 9.6, ZE, w=.8, proud=.4)
        a, b = sorted((face - sg * .1, face + sg * .55))
        bx(M, CR, a, b, YT, YE, ZE - .36, ZE, skip="b")
        modillions(M, face, sg, YT, YE, ZE, step=1.05)
        a, b = sorted((face - sg * .1, face + sg * .65))
        bx(M, CR, a, b, YT, YE, ZE, ZE + .14, skip="b")

        endp = [(sg * (XP - .2), Z0), (sg * WA, Z0), (sg * WA, ZA + .1), (sg * WN, ZAI), (sg * (XP - .2), ZAI)]
        ext(M, AS, FY, endp, YC, YE, holes=[hole_arch(sg * 10.2, 3.3, 5.7, .7)])
        win_deco(M, FY, YE, 1, sg * 10.2, 3.3, 5.7, .7)
        bx(M, CR, sg * (WA - .45) - .5, sg * (WA - .45) + .5, YE, YE + .4, Z0, ZA - .4, skip="bt")

    ext(M, AS, FY, [(-WN, 9.6), (WN, 9.6), (WN, ZE), (0, ZR), (-WN, ZE)], YC, YE, holes=[ell(0, 14.3, .75, .75, 16)])
    round_deco(M, FY, YE, 1, 0, 14.3, .75)
    rake = [(-WN - .1, ZE + .05), (0, ZR + .05), (WN + .1, ZE + .05)]
    pr = rake + [(p[0], p[1] + .3) for p in reversed(rake)]
    ext(M, CR, FY, pr, YE + .3, YE - .6)

    for sg in (-1, 1):
        face = sg * XP
        yw = (YE + YP) / 2
        d0, d1 = (face, face - sg * 1.0)
        ext(M, AS, FX, rect(YE, YP, Z0, ZPE), min(d0, d1), max(d0, d1), holes=[hole_arch(yw, 3.6, 7.0, .85)])
        win_deco(M, FX, face, sg, yw, 3.6, 7.0, .85)
        for y in (YE + .5, yw - 2.9, yw + 2.9, YP - .5):
            pilx(M, face, sg, y, Z0, ZPE, w=1.0 if y in (YE + .5, YP - .5) else .8, proud=.4)
        a, b = sorted((face - sg * .1, face + sg * .55))
        bx(M, CR, a, b, YE, YP, ZPE - .36, ZPE, skip="b")
        bx(M, CR, *sorted((face, face + sg * .14)), YE, YP, Z0, Z0 + .38, skip="b")
    rear = [(-XP, Z0), (XP, Z0), (XP, ZPE), (0, ZPR), (-XP, ZPE)]
    ext(M, AS, FY, rear, YP - 1.0, YP, holes=[hole_arch(0, 3.4, 7.2, 1.1), hole_arch(-3.7, 4.0, 6.8, .6), hole_arch(3.7, 4.0, 6.8, .6), ell(0, 11.9, .7, .7, 16)])
    win_deco(M, FY, YP, 1, 0, 3.4, 7.2, 1.1, proud=.16)
    win_deco(M, FY, YP, 1, -3.7, 4.0, 6.8, .6)
    win_deco(M, FY, YP, 1, 3.7, 4.0, 6.8, .6)
    round_deco(M, FY, YP, 1, 0, 11.9, .7)
    for x in (-XP + .45, XP - .45):
        bx(M, CR, x - .5, x + .5, YP, YP + .4, Z0, ZPE - .4, skip="bt")
    bx(M, CR, -XP, XP, YP, YP + .5, ZPE - .36, ZPE, skip="b")
    bx(M, CR, -XP, XP, YP, YP + .14, Z0, Z0 + .38, skip="b")
    rake = [(-XP - .1, ZPE + .05), (0, ZPR + .05), (XP + .1, ZPE + .05)]
    pr = rake + [(p[0], p[1] + .28) for p in reversed(rake)]
    ext(M, CR, FY, pr, YP + .3, YP - .6)

    for (cx, cy, cz) in ((0, YE - .2, ZR + .25), (0, YP - .3, ZPR + .25)):
        bx(M, BZ, cx - .06, cx + .06, cy - .06, cy + .06, cz, cz + 1.4)
        bx(M, BZ, cx - .4, cx + .4, cy - .05, cy + .05, cz + .8, cz + .92)
        bx(M, BZ, cx - .22, cx + .22, cy - .04, cy + .04, cz + 1.1, cz + 1.2)
    for sg in (-1, 1):
        lathe(M, CR, sg * (WN + .05), YE - .3, [(.28, ZE - .05), (.22, ZE + .1), (.3, ZE + .3), (.0, ZE + .62)], n=8)
        lathe(M, CR, sg * (XP + .05), YP - .3, [(.26, ZPE - .05), (.2, ZPE + .1), (.28, ZPE + .28), (.0, ZPE + .58)], n=8)
    roofs()
    sanctuary_dome()


def roof_prism(M, profile_top, t, y0, y1, fr=FY, swap=False):
    top = profile_top
    bot = [(p[0], p[1] - t) for p in reversed(top)]
    ext(M, RT, fr, top + bot, y0, y1, swap=swap)


def roofs():
    M = "ROOF"
    ov = .75
    xe = WN + ov
    ze = ZE - PITCH * ov
    t = .28
    roof_prism(M, [(-xe, ze), (0, ZR), (xe, ze)], t, YT, YE + .55)
    xs = 2.6
    zs_ = ZR - PITCH * xs
    roof_prism(M, [(-xs, zs_), (0, ZR), (xs, zs_)], t, T, YT + .1)
    bx(M, RT, -.3, .3, T, YE + .55, ZR - .06, ZR + .22, skip="b")
    for sg in (-1, 1):
        xo = sg * (WA + .6)
        xi = sg * WN
        top = [(xo, ZA - .7), (xi, ZAI)]
        thick = [(xi, ZAI - t), (xo, ZA - .7 - t)]
        ext(M, RT, FY, top + thick, T - .3, YE + .4)
    xp = XP + ov
    pitch_p = (ZPR - ZPE) / XP
    zp = ZPE - pitch_p * ov
    roof_prism(M, [(-xp, zp), (0, ZPR), (xp, zp)], t, YE - .1, YP + .6)
    bx(M, RT, -.28, .28, YE, YP + .6, ZPR - .06, ZPR + .2, skip="b")


def sanctuary_dome():
    M = "SANCTUARY"
    cx, cy = 0.0, YE + 5.0
    r = 3.3
    z0 = 12.4
    z1 = 16.0
    n = 16
    lathe(M, WD, cx, cy, [(r, z0), (r, z1)], n=n, cap1=False)
    lathe(M, WD, cx, cy, [(r + .22, z1 - .35), (r + .22, z1), (r, z1)], n=n)
    hh = 1.75
    prof = [(r, z1)] + [(r * math.cos(PI / 2 * k / 6), z1 + hh * math.sin(PI / 2 * k / 6)) for k in range(1, 7)]
    lathe(M, WD, cx, cy, prof, n=n)
    for k in range(8):
        a = 2 * PI * (k + .5) / 8
        fr = radial_frame(cx, cy, a, r)
        ext(M, GL, fr, arch_poly(0, 13.7, 14.9, .42, 8), -.04, 0.0, caps=(False, True))
        ext(M, CR, fr, arch_poly(0, 13.55, 14.9, .72, 10), -.02, .12, holes=[arch_poly(0, 13.7, 14.9, .42, 8)], caps=(False, True))
    for k in range(8):
        a = 2 * PI * k / 8
        px, py = cx + (r + .05) * math.cos(a), cy + (r + .05) * math.sin(a)
        bx(M, CR, px - .12, px + .12, py - .12, py + .12, z0 + 1.3, z1 - .3, skip="bt")


def facade_stage():
    facade()
    for sg in (-1, 1):
        side_tower("TOWER_W" if sg < 0 else "TOWER_E", sg * 167 * S, sg)
    center_tower()
    platform()
