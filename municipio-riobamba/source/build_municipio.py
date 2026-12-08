"""Rebuild Municipio Riobamba in Blender 5.2; outputs .blend, .glb and four PNGs."""

import argparse
import math
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from architecture import (  # noqa: E402
    MATS, Frame, arch, arched, block, ellipse, face, finish, lathe,
    make_materials, prism, rect, ring, strip,
)


NAME = "municipio-riobamba"
W, D = 35.1, 33.65
X0, X1 = -W/2, W/2
SPRING, STORY, TOP = 3.04, 4.77, 9.30
ARCADE_BACK = 3.19
FRONT = Frame((X0, 0, 0), (1, 0, 0), (0, 1, 0))
INNER = Frame((X0, ARCADE_BACK, 0), (1, 0, 0), (0, 1, 0))
LEFT = Frame((X0, 0, 0), (0, 1, 0), (1, 0, 0))
RIGHT = Frame((X1, 0, 0), (0, 1, 0), (-1, 0, 0))
BACK = Frame((X0, D, 0), (1, 0, 0), (0, -1, 0))
PL = "Ochre plaster"
RP = "Recess plaster"
PW = "Party wall render"
IV = "Ivory painted masonry"
WH = "Warm-white mouldings"
ST = "Gray-brown ashlar"
WD = "Dark timber"
WI = "Inset timber"
WG = "Gray painted timber"
GL = "Window glazing"
GW = "Window glazing warm"
FE = "Iron lettering"
TL = "Weathered clay tile"
TC = "Clay ridge cap"
FL = "Weathered flashing"
CR = "Crest - wine enamel"
CB = "Crest - blue rim"
CG = "Crest - bronze"
CS = "Crest - pale metal"
CL = "Crest - laurel"

# Reading direction is left to right on the front and corner to rear on the side.
FRONT_X = (1.91, 5.15, 8.53, 12.12, 15.72, 19.38, 22.98, 26.57, 29.95, 33.19)
LEFT_Y = (1.34, 3.64, 5.83, 7.72, 9.67, 11.59, 13.52, 15.47,
          17.43, 19.40, 21.67, 24.14, 26.45, 28.63, 30.72, 32.67)
FRONT_END = {0, 1, 8, 9}
LEFT_SPECIAL = {0, 1, 10, 11}
LEFT_BALCONIES = {0, 1, 4, 7, 10, 11, 14}


def lower_wall(g, fr, length, openings, mat=PL, depth=.58, top=STORY+.01, start=0):
    outline = [(start, 0)]
    for x, rr, sp, rise in openings:
        outline += [(x-rr, 0)] + arch(x, rr, sp, rise) + [(x+rr, 0)]
    outline += [(length, 0), (length, top), (start, top)]
    prism(g, mat, fr, outline, 0, depth)


def stone_plinth(g, fr, length, openings, height=.77, start=0):
    prev = start
    for x, rr, *_ in [*openings, (length, 0)]:
        block(g, ST, fr, prev, x-rr, 0, height, -.065, .012)
        prev = x+rr


def arch_detail(g, fr, x, r, sp, rise, ornate=False, base=.73):
    t = .25 if ornate else .115
    ring(g, IV if ornate else WH, fr, x, r, sp, rise, t, -.12, .016, n=12, joints=ornate)
    if ornate:
        ring(g, WH, fr, x, r+.249, sp, rise+.249, .079, -.165, -.085, n=12)
    for s in (-1, 1):
        a, b = sorted((x+s*r, x+s*(r+t)))
        block(g, IV if ornate else WH, fr, a, b, base, sp, -.12, .015)
        if ornate:
            block(g, WH, fr, a-.061, b+.061, sp-.17, sp-.005, -.215, -.09)
            block(g, WH, fr, a-.03, b+.03, sp-.24, sp-.175, -.158, -.08)
            block(g, ST, fr, a-.11, b+.11, .0, base, -.19, -.035)
        else:
            block(g, IV, fr, a-.07, b+.07, sp-.13, sp-.006, -.19, -.10)
            block(g, ST, fr, a-.07, b+.07, 0, base, -.142, -.038)


def quoin_rows(g, fr, bounds, openings, start=.78, end=4.49):
    count = 11
    for row in range(count):
        z0 = start + (end-start)*row/count + .032
        z1 = start + (end-start)*(row+1)/count - .026
        intervals = [bounds]
        for x, r, sp, rise in openings:
            ext = .362
            if z0 >= sp + rise + ext:
                continue
            at = 0 if z0 <= sp else min(1, (z0-sp)/(rise+ext))
            dia = (r+ext)*math.sqrt(1-at*at) + .022
            intervals = [(l, h) for a, b in intervals
                         for l, h in ((a, min(b, x-dia)), (max(a, x+dia), b)) if h-l > .075]
        for a, b in intervals:
            width = .48 if row % 2 else .65
            joints = sorted({a, b} | {k*width + (.14 if row % 2 else 0)
                                      for k in range(math.floor(a/width), math.ceil(b/width)+1)
                                      if a+.14 < k*width + (.14 if row % 2 else 0) < b-.14})
            for l, r in zip(joints, joints[1:]):
                block(g, IV, fr, l+.017, r-.017, z0, z1, -.081-(row % 3)*.008, -.005)


def door(g, fr, x, r, spring, rise, depth, kind=WD, special=False, bottom=.08):
    width = r-.035
    z1 = spring-.055
    lower = spring-(.62 if special else .49)
    prism(g, GL, fr, arched(x, width, lower, spring, rise-.038), depth, depth+.026)
    block(g, kind, fr, x-width, x+width, bottom, lower+.06, depth-.008, depth+.054)
    ring(g, kind, fr, x, width-.084, spring, rise-.092, .081, depth-.09, depth+.052, n=8)
    for s in (-1, 1):
        a, b = sorted((x+s*(width-.083), x+s*(width+.02)))
        block(g, kind, fr, a, b, bottom, z1+.055, depth-.09, depth+.037)
    block(g, kind, fr, x-width, x+width, lower-.032, lower+.067, depth-.095, depth+.037)
    block(g, kind, fr, x-.029, x+.029, lower, spring+rise-.09, depth-.072, depth+.018)
    if special:
        for i in range(1, 8):
            theta = math.pi*i/8
            tip = (x + (width-.07)*math.cos(theta), spring+(rise-.08)*math.sin(theta))
            strip(g, kind, fr, (x, lower+.09), tip, .019, depth-.075, depth-.013)
        prism(g, kind, fr, ellipse(x, lower+.085, .20, .09, 12), depth-.079, depth-.022)
    else:
        for t in (-.68, -.34, .34, .68):
            dx = width*t
            maxz = spring + (rise-.09)*math.sqrt(1-t*t)
            block(g, kind, fr, x+dx-.018, x+dx+.018, lower, maxz, depth-.061, depth-.01)
        block(g, kind, fr, x-width+.04, x+width-.04, spring-.04, spring+.016, depth-.069, depth-.015)
    for s in (-1, 1):
        a, b = sorted((x+s*.098, x+s*(width-.141)))
        panel = WG if kind == WG else WI
        for t0, t1 in ((.10, .36), (.43, .73), (.79, .93)):
            za, zb = bottom+(lower-bottom)*t0, bottom+(lower-bottom)*t1
            block(g, panel, fr, a, b, za, zb, depth-.027, depth-.009)
            block(g, kind, fr, a-.029, b+.029, za-.028, za+.005, depth-.056, depth-.017)
            block(g, kind, fr, a-.029, b+.029, zb-.005, zb+.026, depth-.055, depth-.017)
        block(g, kind, fr, x+s*.035-.018, x+s*.035+.018, bottom, lower, depth-.066, depth-.012)
        knob = x+.113*s
        prism(g, CG, fr, ellipse(knob, bottom+.97, .024, .023, 8), depth-.092, depth-.056)


def window_outline(x, classic, is_front):
    r = (.73 if classic else .80) if is_front else (.59 if classic else .64)
    sill = STORY + (.09 if is_front else .54)
    sp = 7.31 if classic else 7.92
    rise = (.71 if is_front else .63) if classic else .23
    return r, sill, sp, rise


def window(g, fr, x, classic, is_front, balcony_on):
    r, sill, sp, rise = window_outline(x, classic, is_front)
    inlay = -.12 if classic else -.095
    jamb = .16 if classic else .122
    ring(g, IV, fr, x, r, sp, rise, jamb, inlay, .025, n=12)
    ring(g, WH, fr, x, r+jamb-.009, sp, rise+jamb-.012, .051, inlay-.052, .005, n=8)
    for s in (-1, 1):
        a, b = sorted((x+s*r, x+s*(r+jamb+.042)))
        block(g, WH, fr, a, b, sill-.026, sp-.008, inlay, .015)
        block(g, IV, fr, a-.052, b+.052, sill-.048, sill+.18, inlay-.08, -.035)
        block(g, WH, fr, a-.047, b+.047, sp-.16, sp+.014, inlay-.097, -.046)
        if classic:
            xx = x+s*(r+.264)
            block(g, IV, fr, xx-.135, xx+.135, sill+.055, sp+.40, -.168, -.036)
            for za, zb, span, near in ((sp+.316, sp+.477, .18, -.223),
                                       (sp+.477, sp+.575, .217, -.267)):
                block(g, WH, fr, xx-span, xx+span, za, zb, near, -.09)
    if classic:
        edge = r+.40
        for dz, h, near in ((.19, .070, -.205), (.258, .098, -.256), (.356, .08, -.285)):
            block(g, WH, fr, x-edge-.3*dz, x+edge+.3*dz, sp+rise+dz, sp+rise+dz+h, near, .015)
    else:
        steps = 3 if is_front else 2
        for i in range(steps):
            ring(g, WH if i != 1 else IV, fr, x, r+.192+.035*i, sp+.108+.073*i,
                 rise+.066+.007*i, .066, -.175-.042*i, -.075, n=8)

    # Opaque dark glazing, deep reveals, timber rails, and a glazed fanlight.
    d = .19
    prism(g, WD, fr, arched(x, r-.005, sill, sp, rise-.005), d+.039, d+.079)
    glazing_bottom = sill+(.76 if is_front else .14)
    prism(g, GL if int(x)%2 else GW, fr, arched(x, r-.087, glazing_bottom, sp, rise-.071), d, d+.027)
    for s in (-1, 1):
        a, b = sorted((x+s*(r-.1), x+s*(r-.028)))
        block(g, WD, fr, a, b, sill, sp, d-.055, d+.037)
    ring(g, WD, fr, x, r-.095, sp, rise-.073, .080, d-.06, d+.04, n=8)
    block(g, WD, fr, x-.038, x+.038, sill, sp+rise-.07, d-.086, d+.012)
    for s in (-1, 1):
        xx = x+s*(r-.09)*.52
        block(g, WD, fr, xx-.021, xx+.021, glazing_bottom, sp+.028, d-.051, d+.01)
    courses = 5 if is_front else 4
    for i in range(courses+1):
        z = glazing_bottom + (sp-glazing_bottom)*i/courses
        thick = .043 if i in (0, courses) else .027
        block(g, WD, fr, x-r+.045, x+r-.045, z-thick, z+thick, d-.076, d+.010)
    if classic:
        for i in range(1, 6):
            theta = math.pi*i/6
            tip = (x+(r-.101)*math.cos(theta), sp+(rise-.088)*math.sin(theta))
            strip(g, WD, fr, (x, sp+.02), tip, .018, d-.074, d-.011)
    else:
        block(g, WD, fr, x-r+.06, x+r-.06, sp+.045, sp+.086, d-.047, d+.011)
    if is_front:
        for i in range(1, 8):
            xx = x-r+.067+i*(2*r-.134)/8
            block(g, WI, fr, xx-.013, xx+.013, sill+.091, glazing_bottom-.028, d+.006, d+.036)
    block(g, WH, fr, x-r-.21, x+r+.21, sill-.114, sill-.022, -.237, .024)
    if not is_front and not balcony_on:
        block(g, IV, fr, x-r-.14, x+r+.14, sill-.46, sill-.117, -.115, .022)
        block(g, PL, fr, x-r+.019, x+r-.019, sill-.378, sill-.202, -.128, -.111)
        block(g, WH, fr, x-r-.19, x+r+.19, sill-.476, sill-.403, -.17, -.095)


def upper_wall(g, fr, length, xs, specialty, balconies, front):
    holes = [arched(x, r, sill, sp, rise) for i, x in enumerate(xs)
             for r, sill, sp, rise in (window_outline(x, i in specialty, front),)]
    prism(g + " | ochre wall", PL, fr, rect(0, length, STORY+.01, TOP), 0, .51, holes)
    for i, x in enumerate(xs):
        window(g + " | window joinery and surrounds", fr, x, i in specialty, front, i in balconies)
        if i in balconies:
            balcony(g + " | stone balconies", fr, x, 1.03 if front else (.82 if i in specialty else .76),
                    .84 if front else (.65 if i in specialty else .53))


def balcony(g, fr, x, half, depth):
    z = STORY-.035
    for za, zb, width, d in ((-.23, -.15, half-.01, depth-.12),
                             (-.15, -.06, half+.10, depth+.019),
                             (-.06, .04, half+.15, depth+.065)):
        block(g, WH, fr, x-width, x+width, z+za, z+zb, -d, .045)
    for s in (-1, 1):
        xx = x+s*(half-.19)
        for i, (w, dep) in enumerate(((.14, .21), (.16, .34), (.185, .54), (.207, depth-.055))):
            zb = z-.20-(3-i)*.112
            block(g, IV, fr, xx-w, xx+w, zb-.107, zb, -dep, .04)
    near, far = -depth+.014, -depth+.19
    for za, zb, extra in ((.04, .134, .044), (.506, .579, .064), (.579, .622, .037)):
        block(g, WH, fr, x-half-extra, x+half+extra, z+za, z+zb, near-extra, far+extra)
        for s in (-1, 1):
            xx = x+s*half
            block(g, WH, fr, xx-.086-extra, xx+.086+extra, z+za, z+zb, far+extra, .027)
    for s in (-1, 1):
        xx = x+s*half
        block(g, IV, fr, xx-.11, xx+.11, z+.079, z+.527, near-.026, far+.032)
    profile = [(.068, z+.128), (.067, z+.179), (.038, z+.243), (.056, z+.331),
               (.051, z+.387), (.033, z+.438), (.063, z+.515)]
    count = 7 if half > .95 else 6
    for i in range(count):
        xx = x-half+.245 + i*(2*half-.49)/(count-1)
        lathe(g, WH, fr, xx, (near+far)/2, profile, n=5, caps=False)
    for d in (-depth*.48, -depth*.20):
        for s in (-1, 1):
            lathe(g, WH, fr, x+s*half, d, profile[::2], n=4, caps=False)


def cornice(g, fr, length):
    for z0, z1, out in ((8.60, 8.66, .089), (8.65, 8.78, .162),
                        (8.78, 9.058, .205), (9.054, 9.136, .34),
                        (9.136, 9.235, .436), (9.235, 9.309, .49)):
        block(g, WH if z0 > 9.0 else IV, fr, -.023, length+.023, z0, z1, -out, .028)
    count = round((length-.40)/.423)
    for i in range(count+1):
        x = .22+i*(length-.44)/count
        block(g, WH, fr, x-.080, x+.080, 8.794, 9.061, -.341, -.203)
        block(g, IV, fr, x-.088, x+.088, 8.756, 8.81, -.288, -.199)
    for a, b, n in ((4.513, 4.60, -.142), (4.60, 4.68, -.207), (4.68, 4.746, -.241),
                    (4.746, 4.80, -.263)):
        block(g, WH, fr, -.02, length+.02, a, b, n, .022)


def pediment(g, fr, x, half, rise=1.04):
    b = 9.21
    top = b+rise
    prism(g, PL, fr, [(x-half, b), (x+half, b), (x, top)], -.38, .68)
    for s in (-1, 1):
        strip(g, IV, fr, (x+s*half, b+.022), (x, top+.024), .085, -.504, -.27)
        strip(g, WH, fr, (x+s*(half+.052), b+.104), (x, top+.104), .059, -.568, -.477)
        strip(g, WH, fr, (x+s*(half+.124), b+.19), (x, top+.19), .046, -.601, -.528)
    block(g, WH, fr, x-half-.075, x+half+.075, b-.046, b+.054, -.555, -.086)
    cz = b+.45*rise
    prism(g, WH, fr, ellipse(x, cz, .318, .307), -.475, -.347,
          [ellipse(x, cz, .225, .213)])
    prism(g, IV, fr, ellipse(x, cz, .231, .219), -.452, -.347,
          [ellipse(x, cz, .169, .157)])
    prism(g, GL, fr, ellipse(x, cz, .18, .167), -.41, -.379)
    lathe(g, WH, fr, x, -.168, [(.17, top+.10), (.17, top+.23), (.102, top+.31),
          (.125, top+.39), (.148, top+.54), (.126, top+.65),
          (.077, top+.74), (.039, top+.80), (.012, top+.84)], n=9)


def facades():
    front_open = [(x, 1.184 if i in FRONT_END else 1.31, SPRING-.30 if i in FRONT_END else SPRING,
                   1.065 if i in FRONT_END else .646) for i, x in enumerate(FRONT_X)]
    side_open = [(y, .805 if i == 0 else .814 if i in LEFT_SPECIAL else .685,
                  2.71 if i in LEFT_SPECIAL else 3.04, .78 if i in LEFT_SPECIAL else .255)
                 for i, y in enumerate(LEFT_Y)]
    for name, fr, length, op, special in (("01 Front arcade", FRONT, W, front_open, FRONT_END),
                                          ("04 Exposed left", LEFT, D, side_open, LEFT_SPECIAL)):
        lower_wall(name + " | openings cut through masonry", fr, length, op)
        stone_plinth(name + " | stone base", fr, length, op)
        for i, (x, r, sp, v) in enumerate(op):
            arch_detail(name + " | arch mouldings", fr, x, r, sp, v, i in special,
                        base=.77 if name.startswith("01") or i in special else .23)
        cornice(name + " | cornices and dentils", fr, length)

    front_q = "01 Front arcade | painted rustication"
    quoin_rows(front_q, FRONT, (.035, 6.93), front_open[:2])
    quoin_rows(front_q, FRONT, (W-6.93, W-.035), front_open[-2:])
    side_q = "04 Exposed left | painted rustication"
    quoin_rows(side_q, LEFT, (.039, 5.06), side_open[:2])
    quoin_rows(side_q, LEFT, (20.36, 25.55), side_open[10:12])
    for i, (y, r, sp, rise) in enumerate(side_open):
        if i == 0:
            continue  # The reference corner arch opens into the return of the front loggia.
        door("04 Exposed left | doors and fanlights", LEFT, y, r, sp, rise,
             .35 if i in LEFT_SPECIAL else .236,
             WG if i in (5, 8, 11) else WD, i in LEFT_SPECIAL)
    upper_wall("03 Front upper storey", FRONT, W, FRONT_X, FRONT_END, FRONT_END, True)
    upper_wall("04 Exposed left upper storey", LEFT, D, LEFT_Y, LEFT_SPECIAL | {14},
               LEFT_BALCONIES, False)
    block("03 Front upper storey | ochre wall", PL, FRONT, -.17, .19, STORY+.014, 8.766, -.093, .105)
    block("04 Exposed left upper storey | ochre wall", PL, LEFT, .107, .27, STORY+.014, 8.764, -.155, .025)
    pediment("06 Pediments and finials", FRONT, 3.53, 3.26)
    pediment("06 Pediments and finials", FRONT, W-3.53, 3.26)
    pediment("06 Pediments and finials", LEFT, 2.52, 2.49, .85)

    # Actual sheltered return: no face, glazing plane or blocker closes the front arches.
    go = "02 Recessed loggia | inner wall, doors, and soffit"
    arch_back = [(x, r*.715, 2.79 if i in FRONT_END else 2.77,
                  .68 if i in FRONT_END else .31)
                 for i, (x, r, _, _) in enumerate(front_open)]
    lower_wall(go, INNER, W-.49, arch_back, RP, depth=.44, top=4.45, start=.51)
    stone_plinth(go, INNER, W-.49, arch_back, height=.86, start=.51)
    for i, (x, r, sp, rise) in enumerate(arch_back):
        arch_detail(go, INNER, x, r, sp, rise, base=.24)
        door(go, INNER, x, r, sp, rise, .155, WI if i in (4, 5) else WD,
             special=i in FRONT_END, bottom=.095)
    block(go, RP, FRONT, .045, W-.015, 4.435, 4.64, .04, ARCADE_BACK+.46)
    block("02 Recessed loggia | recessed threshold", ST, FRONT, .033, W-.015,
          0, .075, .12, ARCADE_BACK+.11)
    for x in (11.98, 19.52, 26.67):
        block(go, FL, INNER, x-.21, x+.21, 1.74, 1.92, -.078, -.02)


def text_object(label, value, scale, space, x, z, y, collection, root):
    curve = bpy.data.curves.new(label, "FONT")
    curve.body, curve.align_x, curve.align_y = value, "CENTER", "CENTER"
    curve.space_character = space
    curve.size, curve.extrude = scale, .016
    curve.resolution_u = 4
    obj = bpy.data.objects.new(label, curve)
    collection.objects.link(obj)
    obj.location = (x, y, z)
    obj.rotation_euler = (math.pi/2, 0, 0)
    obj.parent = root
    obj.data.materials.append(MATS[FE])
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    return bpy.context.object


def crest():
    g, fr = "05 Municipal crest | colored bas-relief", FRONT
    x, z = W/2, 6.82

    def rel(m, pts, d=.30, t=.045):
        prism(g, m, fr, [(x+u, z+v) for u, v in pts], -d-t, -d)

    def oval(m, u, v, rx, rz, d=.32):
        rel(m, ellipse(u, v, rx, rz, 18), d)

    def line(m, a, b, r, d=.40):
        strip(g, m, fr, (x+a[0], z+a[1]), (x+b[0], z+b[1]), r, -d-.034, -d)

    shield = [(-.55, .482), (-.46, .451), (-.31, .452), (0, .497), (.31, .452), (.46, .451),
              (.55, .482), (.488, -.253), (.431, -.411), (.295, -.522), (0, -.635),
              (-.295, -.522), (-.431, -.411), (-.488, -.253)]
    rel(FE, [(u*1.11, v*1.08) for u, v in shield], .204, .13)
    rel(CG, [(u*1.064, v*1.035) for u, v in shield], .325)
    rel(CB, shield, .375, .050)
    rel(CR, [(u*.879, v*.874-.008) for u, v in shield], .422, .027)
    for s in (-1, 1):
        oval(FE, s*.575, -.033, .148, .484, .213)
        for i, (dx, dz) in enumerate(((.61, .47), (.62, .29), (.61, .08),
                                       (.64, -.14), (.57, -.33), (.47, -.48))):
            oval(CR if i % 2 else CG, s*dx, dz, .085, .12, .281+i*.004)
            line(CS if i % 2 else FE, (s*(dx-.051), dz-.042), (s*(dx+.046), dz+.027), .018, .327)
        for i in range(4):
            zz = .465+i*.103
            xx = .604+i*.031
            line(CL, (s*(xx-.065), zz-.105), (s*xx, zz+.012), .016, .189)
            rel(CL, [(s*xx, zz-.02), (s*(xx+.112), zz+.073),
                     (s*(xx+.041), zz+.055), (s*(xx-.031), zz+.019)], .23, .017)
            rel(CL, [(s*(xx-.021), zz-.027), (s*(xx-.093), zz+.099),
                     (s*(xx-.069), zz+.021)], .232, .014)
        line(CS, (s*.262, .189), (-s*.182, -.143), .020, .459)
        line(CG, (-s*.182, -.143), (-s*.232, -.203), .034, .459)
        line(CS, (-s*.140, -.181), (-s*.223, -.106), .019, .476)
        rel(FE, [(s*.405, .49), (s*.599, .574), (s*.387, .645), (s*.262, .563)], .30)
    oval(CS, 0, .312, .067, .055, .454)
    oval(FE, .03, -.257, .13, .112, .455)
    oval(CG, .03, -.259, .102, .090, .501)
    for u, v in ((-.011, -.23), (.054, -.231), (.034, -.286)):
        oval(CS, u, v, .022, .018, .535)
    rel(CS, [(-.633, -.448), (-.448, -.558), (-.189, -.637), (.148, -.646), (.46, -.548),
             (.64, -.437), (.563, -.586), (.266, -.706), (-.18, -.739), (-.456, -.671),
             (-.598, -.560)], .364)
    rel(CG, [(-.46, -.584), (-.224, -.65), (.12, -.667), (.413, -.593), (.40, -.637),
             (.128, -.71), (-.227, -.706)], .412, .014)
    oval(FE, 0, .58, .205, .126, .298)
    oval(CS, -.025, .712, .135, .166, .323)
    rel(CS, [(-.144, .716), (-.206, .679), (-.111, .604), (.059, .61), (.111, .696)], .355)
    line(FE, (-.159, .686), (-.031, .664), .024, .405)
    for u, v, m in ((.06, .849, CS), (.12, .91, CR), (.047, .948, FE),
                    (-.052, .915, CS), (-.087, .86, CS)):
        oval(m, u, v, .077, .042, .323)
    for offset in (-3.39, 3.39):
        prism(g, FE, fr, ellipse(x+offset, 4.272, .052, .051, 12), -.16, -.100)


# The roof schematic is traced in aerial pixel space (north at the top). Vertices
# are shared between roof planes; the court rims are holes in both roof and body.
def xy(px, py):
    return (X0+(px-8)*W/971, (998-py)*D/868)


def build_roof():
    e = 9.316
    def apron(y):
        return 9.44+(y-600)*.00622

    points = {
        "sw": (4, 1002, e), "sw_in": (40, 1002, e), "sw_hip": (16, 793, e),
        "se": (981, 1002, e), "se_in": (790, 1002, e),
        "w_tail": (4, 130, e), "w_ridge_rear": (116, 130, 11.45),
        "w_rear_in": (256, 130, e), "nw_v": (390, 130, e),
        "notch_line": (505, 130, e), "notch": (505, 173, 9.77), "ne_v": (620, 130, e),
        "e_rear_in": (729, 130, e), "e_tail": (979, 130, e),
        "w_ridge": (116, 315, 11.45), "junction": (505, 310, 11.45),
        "e_ridge": (894, 285, 11.45), "mid_apron": (509, 845, apron(845)),
        "w_front_ridge": (116, 921, apron(921)), "e_front_ridge": (883, 921, apron(921)),
        "e_corner": (979, 921, e),
        "c1_nw": (261, 416, 9.44), "c1_ne": (386, 416, 9.44),
        "c1_sw": (261, 605, apron(605)), "c1_se": (386, 605, apron(605)),
        "c2_nw": (617, 408, 9.44), "c2_ne": (730, 408, 9.44),
        "c2_sw": (617, 596, apron(596)), "c2_se": (730, 596, apron(596)),
    }
    loc = {key: Vector((*xy(px, py), z)) for key, (px, py, z) in points.items()}
    faces = [
        ("wx", "sw sw_hip w_front_ridge sw_in"), ("wy", "sw_in w_front_ridge e_front_ridge se_in"),
        ("wy", "se_in e_front_ridge e_corner se"),
        ("wx", "sw_hip w_tail w_ridge_rear w_ridge w_front_ridge"),
        ("ex", "w_front_ridge w_ridge c1_nw c1_sw"),
        ("ny", "w_ridge_rear w_rear_in w_ridge"),
        ("ny", "w_ridge w_rear_in nw_v junction"),
        ("sy", "w_ridge junction c1_ne c1_nw"),
        ("wx", "junction mid_apron c1_se c1_ne"),
        ("sy", "w_front_ridge c1_sw c1_se mid_apron c2_sw c2_se e_front_ridge"),
        ("ex", "e_front_ridge c2_se e_corner"),
        ("wx", "c2_ne c2_se e_corner e_tail e_ridge"),
        ("ex", "junction c2_nw c2_sw mid_apron"),
        ("sy", "junction e_ridge c2_ne c2_nw"),
        ("ny", "junction ne_v e_rear_in e_ridge"),
        ("ex", "e_ridge e_rear_in e_tail"),
        ("ny", "junction nw_v notch"), ("ny", "junction notch ne_v"),
        ("ny", "nw_v notch_line notch"), ("ny", "notch_line ne_v notch"),
    ]
    for direction, path in faces:
        vertices = [loc[k] for k in path.split()]
        planar = [Vector((p.x, p.y, 0)) for p in vertices]
        for tri in tessellate_polygon([planar]):
            ps = [vertices[j] for j in tri]
            norm = (ps[1]-ps[0]).cross(ps[2]-ps[0])
            if norm.length < 1e-8:
                continue
            norm = norm.normalized()
            if norm.z < 0:
                norm.negate()
            fall = Vector({"wx": (-1, 0, 0), "ex": (1, 0, 0),
                           "ny": (0, 1, 0), "sy": (0, -1, 0), "wy": (0, -1, 0)}[direction])
            fall = (fall - norm*fall.dot(norm)).normalized()
            cross = fall.cross(norm).normalized()
            face("07 Roof | interlocking hipped tile planes", TL, ps, (0, 0, 1), (cross, fall))

    def edges(path, mat=TC, radius=.112):
        for a, b in zip(path.split(), path.split()[1:]):
            p, q = loc[a], loc[b]
            across = (q-p).cross(Vector((0, 0, 1))).normalized()
            length = (q-p).length
            step = 1.56 if mat == TC else 3.4
            count = max(1, round(length/step))
            for i in range(count):
                aa = p.lerp(q, i/count)
                bb = p.lerp(q, (i+1)/count)
                rings = [[v + across*radius*math.cos(math.pi*j/6)
                          + Vector((0, 0, .022+radius*.79*math.sin(math.pi*j/6)))
                          for j in range(7)] for v in (aa, bb)]
                for j in range(6):
                    pts = [rings[0][j], rings[0][j+1], rings[1][j+1], rings[1][j]]
                    out = (pts[0]+pts[1]-2*aa)/2
                    face("07 Roof | caps and flashings", mat, pts, out)

    for path in ("sw_in w_front_ridge e_front_ridge se_in",
                 "w_front_ridge w_ridge w_ridge_rear", "w_ridge junction e_ridge", "junction mid_apron"):
        edges(path)
    for path in ("sw_hip w_front_ridge c1_sw", "w_rear_in w_ridge c1_nw", "nw_v junction c1_ne",
                 "ne_v junction c2_nw", "e_rear_in e_ridge c2_ne", "c1_se mid_apron c2_sw",
                 "c2_se e_corner", "nw_v notch ne_v", "e_front_ridge e_corner"):
        edges(path, FL, .039)

    for path in ("sw sw_in se_in se e_corner e_tail e_rear_in ne_v notch_line nw_v "
                 "w_rear_in w_ridge_rear w_tail sw_hip sw",
                 "c1_nw c1_ne c1_se c1_sw c1_nw", "c2_nw c2_ne c2_se c2_sw c2_nw"):
        for a, b in zip(path.split(), path.split()[1:]):
            p, q = loc[a], loc[b]
            face("07 Roof | tile edge thickness", TC,
                 (p, q, q-Vector((0, 0, .145)), p-Vector((0, 0, .145))),
                 (q-p).cross(Vector((0, 0, 1))))
    return loc


def body(loc):
    g = "08 Solid right and rear party walls"
    block(g, PW, RIGHT, 0, D, 0, 9.28, 0, .48)
    # Flat rear plane, closed up to the silhouette of the three rear roof runs.
    roof_edge = "w_tail w_ridge_rear w_rear_in nw_v notch_line ne_v e_rear_in e_tail".split()
    path = [(0, 0), (W, 0)]
    path += [(min(W, max(0, loc[n].x-X0)), loc[n].z-.018) for n in roof_edge[::-1]]
    prism(g, PW, BACK, path, 0, .48)
    slab = [Vector((x, y, 0)) for x, y in ((X0, 3.26), (X1, 3.26), (X1, D), (X0, D))]
    rings = [slab]
    for i in (1, 2):
        cs = [loc[f"c{i}_{p}"] for p in ("nw", "ne", "se", "sw")]
        rings.append([Vector((p.x, p.y, 0)) for p in cs])
        center = sum(cs, Vector())/4
        for a, b in zip(cs, cs[1:] + cs[:1]):
            inward = (center-(a+b)/2)
            shift = Vector((-inward.x, -inward.y, 0)).normalized()*.24
            # Ring aperture wall starts exactly at the eave and remains open to the base.
            lo, hi = Vector((a.x, a.y, 0)), Vector((b.x, b.y, 0))
            face("09 Courtyards | open masonry wells", RP, (a, b, hi, lo), inward)
            face("09 Courtyards | open masonry wells", RP, (a, lo, lo+shift, a+shift), a-b)
            face("09 Courtyards | open masonry wells", RP, (b, b+shift, hi+shift, hi), b-a)
            face("09 Courtyards | open masonry wells", RP, (a+shift, b+shift, hi+shift, lo+shift), -inward)
            z = Vector((0, 0, .77))
            face("09 Courtyards | open masonry wells", ST, (lo, hi, hi+z, lo+z), inward)
            # Flashing protects the inner roof edge without bridging the opening.
            recess = Vector((inward.x, inward.y, 0)).normalized()*.055
            face("09 Courtyards | open masonry wells", FL,
                 (a, a+recess, b+recess, b), (0, 0, 1))
    vertices = [p for ring_path in rings for p in ring_path]
    for tri in tessellate_polygon(rings):
        for z, sign in ((0, -1), (.112, 1)):
            face("10 Structural slab | pierced by courts", ST,
                 [vertices[i]+Vector((0, 0, z)) for i in tri], (0, 0, sign))


def stage(scene):
    rig = bpy.data.collections.new("Presentation · not exported")
    scene.collection.children.link(rig)
    scene.world = bpy.data.worlds.new("Neutral studio sky")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.31, .36, .44, 1)
    scene.world.node_tree.nodes.get("Background").inputs[1].default_value = .64
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"

    def light(label, kind, power, color, loc, point, size):
        data = bpy.data.lights.new(label, kind)
        data.energy, data.color = power, color
        if kind == "SUN":
            data.angle = size
        else:
            data.shape, data.size = "DISK", size
        obj = bpy.data.objects.new(label, data)
        rig.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (Vector(point)-obj.location).to_track_quat("-Z", "Y").to_euler()
    light("Soft daylight", "SUN", 1.92, (1, .923, .81), (-32, -40, 56), (0, 12, 2), .19)
    light("Cool front fill", "AREA", 2800, (.81, .89, 1), (14, -17, 18), (0, 0, 3), 25)
    light("Arcade bounce", "AREA", 930, (1, .94, .84), (0, -8, 2.0), (0, 2.7, 2), 17)
    light("Rear fill", "AREA", 2600, (.83, .91, 1), (3, 43, 23), (0, 29, 6), 29)

    cams = {}
    configs = {
        "front": ((0, -46, 2.4), (0, 0, 5.53), 40.9, 2048, 816),
        "side": ((-72, D/2, 5.42), (0, D/2, 5.42), 38.4, 2048, 816),
        "back": ((0, D+73, 7.60), (0, D, 5.51), 39.9, 2048, 816),
        "perspective": ((-51, -43, 63), (0, 15.5, 4.0), 53.0, 1840, 1600),
    }
    for name, (pos, at, framing, w, h) in configs.items():
        data = bpy.data.cameras.new(name.title())
        if name == "front":
            data.type, data.lens = "PERSP", 36*46/framing
        else:
            data.type, data.ortho_scale = "ORTHO", framing
        obj = bpy.data.objects.new(name.title(), data)
        rig.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (Vector(at)-obj.location).to_track_quat("-Z", "Y").to_euler()
        cams[name] = (obj, w, h)
    return cams


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--render", nargs="*", default=["front", "side", "back", "perspective"])
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--asset-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = bpy.data.collections.new("Municipio Riobamba · meters")
    scene.collection.children.link(col)
    root = bpy.data.objects.new("MUNICIPIO_RIOBAMBA", None)
    col.objects.link(root)
    root.empty_display_size = 1
    root["Scale"] = "One unit = one meter; proportions inferred from references, not survey dimensions."
    root["Front"] = "Ten arches; real recessed arcade, with a return through the first left bay."
    root["Exposed side"] = "Sixteen bays."
    root["Roof"] = "Interlocking hip pitches and two uncovered courtyards."
    with tempfile.TemporaryDirectory(prefix="riobamba-maps-") as work:
        make_materials(Path(work))
    facades()
    crest()
    roof = build_roof()
    body(roof)
    meshes = finish(col, root)
    meshes.append(text_object("05 RIOBAMBA | raised iron letters", "RIOBAMBA", .73, 1.53,
                              0, 4.256, -.133, col, root))
    meshes.append(text_object("05 GADM | secondary lettering", "GADM", .265, 1.14,
                              0, 5.733, -.100, col, root))
    cams = stage(scene)
    if args.preview:
        scene.cycles.samples = 12
    scene.camera, scene.render.resolution_x, scene.render.resolution_y = cams["perspective"]
    bpy.ops.object.select_all(action="DESELECT")
    if not args.preview:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(output / (NAME + ".blend")))
        for obj in [root, *meshes]:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.ops.export_scene.gltf(
            filepath=str(output / (NAME + ".glb")), export_format="GLB",
            use_selection=True, export_animations=False, export_normals=True,
            export_tangents=True, export_cameras=False, export_lights=False,
            export_extras=True, export_yup=True,
        )
    if not args.asset_only:
        scene.render.resolution_percentage = 53 if args.preview else 100
        for name in args.render:
            scene.camera, scene.render.resolution_x, scene.render.resolution_y = cams[name]
            scene.render.filepath = str(output / f"{NAME}-{name}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
