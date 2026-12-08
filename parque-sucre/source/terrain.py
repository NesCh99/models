"""Curb, open park paving, eight beds, and the four recessed seating bays."""

import math
import struct
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


SPAN = 71.0
HALF = SPAN / 2
CURB_PIXELS = ((21, 5), (974, 3), (941, 924), (65, 952))


def _calibration():
    rows = []
    values = []
    for (u, v), (x, y) in zip(CURB_PIXELS, ((-HALF, HALF), (HALF, HALF), (HALF, -HALF), (-HALF, -HALF))):
        rows.extend(((u, v, 1, 0, 0, 0, -u*x, -v*x), (0, 0, 0, u, v, 1, -u*y, -v*y)))
        values.extend((x, y))
    return np.linalg.solve(rows, values)


_H = _calibration()


def to_world(u, v):
    a, b, c, d, e, f, g, h = _H
    scale = g*u + h*v + 1
    return float((a*u + b*v + c) / scale), float((d*u + e*v + f) / scale)


FOUNTAIN_XY = to_world(505, 477)


def smooth01(t):
    t = min(1.0, max(0.0, t))
    return t*t*(3-2*t)


def ground(x, y):
    # A gentle site fall, not a reconstruction of survey elevations.
    # The outer corner crossings ease down into the curb rather than rising as stairways.
    corner = smooth01((min(abs(x), abs(y))-29.0) / 5.5)
    return 0.22 + 0.0007*x - 0.0016*y - (0.13 + 0.0007*x - 0.0016*y)*corner


def trace(start, *commands, spacing=0.43):
    points = [start]
    for command in commands:
        p = points[-1]
        if len(command) == 2:
            q = command
            n = max(1, math.ceil(math.dist(p, q)*0.076/spacing))
            points.extend((p[0] + (q[0]-p[0])*i/n, p[1]+(q[1]-p[1])*i/n) for i in range(1, n+1))
        else:
            q, r, s = command[:2], command[2:4], command[4:]
            n = max(3, math.ceil((math.dist(p, q)+math.dist(q, r)+math.dist(r, s))*0.076/spacing))
            for i in range(1, n+1):
                t = i/n
                z = 1-t
                points.append(tuple(z**3*p[k]+3*z*z*t*q[k]+3*z*t*t*r[k]+t**3*s[k] for k in range(2)))
    return [to_world(*p) for p in points]


# The start point in each trace follows the outer corner clockwise around the park.
# Control points under canopies continue the adjacent visible curb; the paths themselves
# are the continuously open spaces left between the differently shaped islands.
ISLANDS = (
    ("North bay and taper", (247, 102), (
        (271, 98, 350, 99, 406, 98), (420, 143, 449, 159, 492, 158),
        (529, 158, 556, 139, 568, 96), (653, 93, 714, 96, 743, 96),
        (754, 98, 758, 112, 746, 122), (640, 153, 551, 215, 498, 296),
        (432, 219, 342, 159, 253, 132), (240, 128, 237, 113, 247, 102))),
    ("Northeast inner lawn", (783, 165), (
        (794, 163, 801, 171, 800, 182), (772, 283, 724, 370, 650, 430),
        (641, 438, 630, 417, 612, 397), (592, 373, 561, 358, 540, 345),
        (533, 337, 560, 306, 582, 283), (631, 225, 723, 181, 783, 165))),
    ("East palm crescent", (841, 204), (
        (853, 193, 867, 204, 869, 224), (876, 275, 882, 340, 876, 379),
        (833, 396, 817, 431, 813, 466), (808, 506, 838, 532, 882, 547),
        (888, 590, 890, 674, 887, 725), (886, 734, 876, 735, 870, 722),
        (845, 655, 798, 572, 732, 518), (714, 503, 698, 491, 687, 479),
        (680, 475, 691, 465, 702, 454), (781, 380, 813, 301, 835, 218),
        (836, 213, 838, 208, 841, 204))),
    ("Southeast inner lawn", (653, 509), (
        (661, 504, 671, 516, 678, 524), (750, 592, 798, 680, 820, 749),
        (825, 763, 816, 774, 799, 773), (689, 747, 612, 694, 552, 630),
        (540, 617, 539, 611, 551, 601), (593, 571, 625, 544, 647, 517),
        (649, 514, 650, 511, 653, 509))),
    ("South bay and taper", (513, 653), (
        (567, 721, 665, 781, 763, 809), (775, 813, 781, 830, 765, 839),
        (734, 845, 662, 844, 604, 847), (592, 816, 573, 799, 548, 794),
        (506, 784, 472, 810, 463, 848), (400, 850, 320, 851, 277, 839),
        (263, 835, 259, 823, 272, 815), (374, 785, 453, 724, 508, 659),
        (510, 656, 512, 653, 513, 653))),
    ("Southwest inner lawn", (348, 517), (
        (357, 514, 364, 530, 374, 543), (399, 575, 439, 600, 469, 626),
        (475, 632, 467, 643, 456, 654), (399, 718, 315, 770, 236, 787),
        (223, 790, 211, 785, 214, 770), (231, 692, 268, 610, 314, 551),
        (327, 534, 340, 521, 348, 517))),
    ("West palm crescent", (151, 215), (
        (166, 265, 195, 332, 232, 379), (258, 414, 294, 441, 314, 462),
        (322, 472, 309, 483, 293, 497), (232, 553, 181, 643, 161, 719),
        (158, 734, 142, 738, 136, 720), (131, 655, 130, 567, 131, 533),
        (174, 524, 196, 500, 194, 467), (194, 436, 155, 411, 118, 412),
        (113, 359, 102, 277, 112, 228), (113, 210, 135, 199, 151, 215))),
    ("Northwest inner lawn", (193, 170), (
        (276, 185, 383, 242, 451, 316), (464, 331, 466, 335, 453, 340),
        (417, 356, 387, 381, 363, 414), (353, 428, 348, 433, 334, 421),
        (266, 371, 215, 289, 185, 188), (181, 178, 184, 173, 193, 170))),
)

BAYS = (
    ("North", (406, 98), ((420, 143, 449, 159, 492, 158), (529, 158, 556, 139, 568, 96), (406, 98))),
    ("East", (876, 379), ((833, 396, 817, 431, 813, 466), (808, 506, 838, 532, 882, 547), (876, 379))),
    ("South", (604, 847), ((592, 816, 573, 799, 548, 794), (506, 784, 472, 810, 463, 848), (604, 847))),
    ("West", (131, 533), ((174, 524, 196, 500, 194, 467), (194, 436, 155, 411, 118, 412), (131, 533))),
)


def _polygon(start, commands):
    coords = trace(start, *commands)
    return coords[:-1]


def _inside(x, y, poly):
    inside = False
    xa, ya = poly[-1]
    for xb, yb in poly:
        if (ya > y) != (yb > y) and x < (xb-xa)*(y-ya)/(yb-ya)+xa:
            inside = not inside
        xa, ya = xb, yb
    return inside


def _ccw(coords):
    shoelace = sum(x*t-s*y for (x,y),(s,t) in zip(coords, coords[1:]+coords[:1]))
    return coords if shoelace > 0 else coords[::-1]


def _grid(poly, interval):
    # The 2D boundary is constrained exactly; the interior points resolve subtle mounds
    # without creating paving seams or overlapping geometry.
    loop = _ccw(poly)
    xmin, xmax = min(x for x, _ in loop), max(x for x, _ in loop)
    ymin, ymax = min(y for _, y in loop), max(y for _, y in loop)
    pts = loop + [(i*interval, j*interval) for i in range(math.ceil(xmin/interval), math.ceil(xmax/interval))
                  for j in range(math.ceil(ymin/interval), math.ceil(ymax/interval))
                  if _inside(i*interval, j*interval, loop)]
    return pts, list(range(len(loop)))


_MOUNDS = tuple((to_world(u,v), a, b, h) for u,v,a,b,h in (
    (361, 107, 3.2, 2.8, 0.57), (610, 129, 2.4, 2.3, 0.31),
    (779, 481, 3.7, 3.5, 0.70), (137, 357, 2.3, 3.2, 0.56),
    (440, 826, 3.4, 2.7, 0.32), (107, 248, 2.0, 2.3, 0.16),
))


def planting_ground(x, y):
    """Landscape module adds the 0.14 m bed height to this underlying grade."""
    return ground(x,y) + sum(h*(1-r2)**2 for (cx,cy),a,b,h in _MOUNDS
                             if (r2 := ((x-cx)/a)**2+((y-cy)/b)**2) < 1)


def _mat(name, base, roughness=.85):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*base,1)
    material.use_nodes = True
    node = material.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*base,1)
    node.inputs["Roughness"].default_value = roughness
    return material


def _png_chunk(tag, data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))


def _texture(name, rgb, roughness=.83):
    # A generated, photographic-scale texture; no source media is embedded.
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    h, w, _ = rgb.shape
    png = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR",struct.pack(">2I5B",w,h,8,2,0,0,0))
    scan = b"".join(b"\0"+row.tobytes() for row in rgb)
    png += _png_chunk(b"IDAT",zlib.compress(scan,7)) + _png_chunk(b"IEND",b"")
    with TemporaryDirectory(prefix="sucre-texture-") as tmp:
        path = Path(tmp) / (name+".png")
        path.write_bytes(png)
        img = bpy.data.images.load(str(path))
        img.pack()
        img.filepath = "//"+path.name
    mat = _mat(name, (.32,.31,.29), roughness)
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "REPEAT"
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    mat.node_tree.links.new(tex.outputs["Color"],bsdf.inputs["Base Color"])
    return mat


def _noise(rng, size, samples):
    coarse = rng.random((samples, samples))
    a = np.arange(size)*samples/size
    i = a.astype(int)
    t = a-i
    t = t*t*(3-2*t)
    x = coarse[:, i]*(1-t)+coarse[:,(i+1)%samples]*t
    return x[i,:]*(1-t[:,None])+x[(i+1)%samples,:]*t[:,None]


def _slate():
    rng = np.random.default_rng(413700)
    n, pitch = 1024, 64
    y,x = np.indices((n,n))
    col,row = x//pitch,y//pitch
    palette = np.array(((112,115,114),(126,131,127),(107,113,115),(116,118,116),
                        (122,118,115),(134,136,130),(100,109,112),(123,128,128),
                        (117,113,113),(107,109,108),(130,124,121),(96,99,102)))
    p = palette[rng.choice(len(palette), size=(16,16), p=(.17,.10,.12,.19,.09,.04,.04,.08,.04,.06,.04,.03))]
    grain = rng.normal(0,1.9,(n,n))+9*(_noise(rng,n,33)-.5)+5*(_noise(rng,n,128)-.5)
    grain += 9*(_noise(rng,n,6)-.5)
    # Small seams and worn arrises, not a contrasting checkerboard.
    dark = (x%pitch==0) | (y%pitch==0)
    light = ((x%pitch==1) | (y%pitch==1)) & ~dark
    grain += light*3-dark*14
    return _texture("Granite flags - grey, blue and warm ash",p[row,col]+grain[:,:,None])


def _setts():
    rng = np.random.default_rng(136)
    n, pitch = 512, 32
    y,x = np.indices((n,n))
    row, col = y//pitch, ((x + (y//pitch%2)*16) % n)//pitch
    gran = rng.normal(0,9,(16,16))[row,col]
    gran += rng.normal(0,2,(n,n))+13*(_noise(rng,n,104)-.5)
    seam = ((x+(row%2)*16)%pitch < 2) | (y%pitch < 2)
    gran -= seam*22
    return _texture("Weathered quarry setts - seating bays",np.array((111,105,96))+gran[:,:,None])


def _grass():
    rng = np.random.default_rng(9177)
    n = 1024
    variation = .66*_noise(rng,n,7)+.23*_noise(rng,n,29)+.11*_noise(rng,n,97)
    dry = np.clip((variation-.25)/.55,0,1) ** 1.18
    green = np.array((100,112,64))
    tawny = np.array((151,135,90))
    fleck = 14*(_noise(rng,n,165)-.5)+rng.normal(0,4.5,(n,n))
    return _texture("Close-cut turf - olive green with dry ochre patches",
                    green + dry[:,:,None]*(tawny-green)+fleck[:,:,None], .96)


def _soil():
    rng = np.random.default_rng(614311)
    n = 512
    noise = rng.normal(0,4,(n,n))+13*(_noise(rng,n,13)-.5)+9*(_noise(rng,n,88)-.5)
    return _texture("Compacted garden earth",np.array((96,77,55))+noise[:,:,None],.96)


def _uv(mesh, fn):
    uv = mesh.uv_layers.new(name="Stone and ground UV")
    for loop in mesh.loops:
        uv.data[loop.index].uv = fn(mesh.vertices[loop.vertex_index].co)


def _mesh(collection, name, verts, faces, materials, slots=None, uv=None, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    if mesh.validate():
        raise ValueError(f"{name}: invalid terrain mesh")
    for m in materials:
        mesh.materials.append(m)
    for i, face in enumerate(mesh.polygons):
        if slots:
            face.material_index = slots[i]
        if smooth:
            face.use_smooth = True
    if uv:
        _uv(mesh,uv)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    return obj


def _rotate_uv(co, angle, repeat):
    x,y = co[:2]
    c,s = math.cos(angle),math.sin(angle)
    return (c*x-s*y)/repeat, (s*x+c*y)/repeat


def _top(pts, boundary):
    verts, _, faces, *_ = delaunay_2d_cdt([Vector(v) for v in pts], [], [boundary], 1, 0.00002, False)
    return verts, faces


def _curb(collection, outline, upper, lower, stone, joint, width):
    # Coping follows the traced curb with segment joints. The upper edge is bevelled
    # rather than depending on blend-only modifiers or tiles laid over a vertical face.
    p = _ccw(outline)
    n = len(p)
    verts, faces, inds = [], [], []
    for i, (x,y) in enumerate(p):
        xa,ya = p[i-1]
        xb,yb = p[(i+1)%n]
        incoming, outgoing = Vector((x-xa,y-ya)).normalized(),Vector((xb-x,yb-y)).normalized()
        t = (incoming+outgoing).normalized()
        out = Vector((t.y,-t.x))
        scale = max(.5, incoming.dot(t))
        high, low = upper(x,y),lower(x,y)
        for offset,z in ((width,low), (width,high-.026), (width*.72,high-.007), (0,high), (0,low)):
            verts.append((x+out.x*offset/scale,y+out.y*offset/scale,z))
    for i in range(n):
        a,b = 5*i,5*((i+1)%n)
        for j in range(4):
            faces.append((a+j,b+j,b+j+1,a+j+1))
            inds.append(1 if i%7==3 and j==0 else 0)
    obj = _mesh(collection,"Bedded dark andesite curb",verts,faces,[stone,joint],inds)
    return obj


def _ribbon(collection, name, points, width, offset, mat, repeat, dz=.006):
    verts, faces = [], []
    arclength = [0.]
    for i,(x,y) in enumerate(points):
        p,q = points[max(0,i-1)], points[min(len(points)-1,i+1)]
        tx,ty = Vector((q[0]-p[0],q[1]-p[1])).normalized()
        for side in (-1,1):
            delta = side*width/2 + offset
            sx,sy = x-ty*delta,y+tx*delta
            verts.append((sx,sy,ground(sx,sy)+dz))
        if i:
            arclength.append(arclength[-1]+math.dist(points[i-1],points[i]))
            faces.append((2*i-2,2*i,2*i+1,2*i-1))
    obj = _mesh(collection,name,verts,faces,[mat])
    uv = obj.data.uv_layers.new(name="Longitudinal joints")
    for loop in obj.data.loops:
        index = loop.vertex_index
        uv.data[loop.index].uv = arclength[index//2]/repeat, (index%2)*width/repeat


def _planted_pockets(collection, soil, edge, face):
    # These four dark/bare outlines are visible even where the aerial foliage
    # or low planting obscures the smaller leaves inside the circular beds.
    for label,u,v,rx,ry in (
        ("North bare circle",422,177,24,24),
        ("South bare circle",473,745,25,26),
        ("West round soil pocket",239,520,24,25),
        ("East shaded soil pocket",838,355,20,20),
    ):
        xy = [to_world(u+rx*math.cos(i*math.tau/48),v+ry*math.sin(i*math.tau/48)) for i in range(48)]
        xy = _ccw(xy)
        verts = [(x,y,planting_ground(x,y)+.152) for x,y in xy]
        center = len(verts)
        x,y = to_world(u,v)
        verts.append((x,y,planting_ground(x,y)+.147))
        faces = [(center,i,(i+1)%center) for i in range(center)]
        _mesh(collection,label+" | exposed earth",verts,faces,[soil],uv=lambda p:(p.x/3.6,p.y/3.6))
        _curb(collection,xy,lambda x,y: planting_ground(x,y)+.188,
              lambda x,y: planting_ground(x,y)+.140,edge,face,.065)


def _north_insets(collection, stone, metal):
    def inset(name,u,v,w,l,height,mat):
        coords = [to_world(u+i*w/2,v+j*l/2) for i,j in ((-1,-1),(-1,1),(1,1),(1,-1))]
        verts = [(x,y,planting_ground(x,y)+.14+dz) for dz in (0,height) for x,y in coords]
        _mesh(collection,"North taper | "+name,verts,
              [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],[mat])
    # The overhead gives footprints for these low stone and dark rectangular
    # details. Faces and markings are not clear enough to reconstruct.
    inset("three small stone bases · left",482,190,10,9,.20,stone)
    inset("three small stone bases · center",497,186,12,15,.36,stone)
    inset("three small stone bases · east",508,192,9,10,.18,stone)
    inset("west blue-grey inset",462,208,13,12,.12,stone)
    inset("east blue-grey inset",512,226,13,12,.12,stone)
    inset("western narrow footing",451,224,5,29,.08,metal)
    inset("eastern narrow footing",523,238,5,28,.08,metal)
    inset("southern narrow footing",480,252,4,21,.07,metal)
    path = [to_world(*q) for q in ((489,274),(503,263),(503,226),(494,226),(494,260),(484,269))]
    path = _ccw(path)
    _mesh(collection,"North taper | shallow blue-grey inset strip",
          [(x,y,planting_ground(x,y)+.152) for x,y in path],[tuple(range(len(path)))],[stone])


def build_terrain():
    col = bpy.data.collections.new("01 | Terrain, stonework and turf")
    bpy.context.scene.collection.children.link(col)
    slate, setts, turf,soil = _slate(), _setts(), _grass(), _soil()
    outer = _mat("Perimeter curb - worn grey andesite",(.175,.17,.159))
    edging = _mat("Garden coping - dark andesite",(.099,.094,.084))
    face = _mat("Andesite - shaded vertical face",(.066,.065,.060))
    seam = _mat("Fine cream stone inlay",(.34,.30,.23))
    red = _mat("Muted oxide verge strip",(.17,.135,.124))
    insert = _mat("Blue-grey dressed insets",(.105,.191,.205))
    # Open diagonal approaches lead around the lawn tips; the cardinal insets are
    # seating recesses, not four extra paths cut straight through the lawns.
    axis = _polygon((195,144),((245,130,307,98,365,99),
                             (747,95,752,105,822,153),
                             (872,205,887,306,875,440),
                             (886,557,893,679,851,760),
                             (789,829,701,845,604,855),
                             (488,856,325,858,248,831),
                             (164,779,126,706,128,602),
                             (123,489,116,367,110,281),
                             (109,209,124,179,195,144)))
    # The paved field is one continuous surface; rotate the stone bond at the
    # edge of the inner field without either z-fighting or cracks.
    outline = [(-HALF+i,-HALF) for i in range(71)] + [(HALF,-HALF+i) for i in range(71)]
    outline += [(HALF-i,HALF) for i in range(71)] + [(-HALF,HALF-i) for i in range(71)]
    inside = _ccw(axis)
    pts = outline + inside + [(x,y) for x in range(-35,36,3) for y in range(-35,36,3)]
    inside_start = len(outline)
    edges = [(inside_start+i,inside_start+(i+1)%len(inside)) for i in range(len(inside))]
    vertices, _, triangles, *_ = delaunay_2d_cdt([Vector(v) for v in pts],edges,
                                                 [list(range(len(outline)))],1,0.00002,False)
    paved = _mesh(col,"Continuous plaza and promenades",
                  [(x,y,ground(x,y)) for x,y in vertices],triangles,[slate])
    uv = paved.data.uv_layers.new(name="Separate diagonal and perimeter stone bonds")
    for poly in paved.data.polygons:
        center = sum((paved.data.vertices[i].co for i in poly.vertices), Vector((0,0,0)))/len(poly.vertices)
        angle = math.radians(42 if _inside(*center[:2],inside) else 0)
        for li in poly.loop_indices:
            uv.data[li].uv = _rotate_uv(paved.data.vertices[paved.data.loops[li].vertex_index].co,angle,7.36)

    # A closed curb-bounded slab puts the lowest physical surface on Z=0.
    n = len(outline)
    verts = [(x,y,ground(x,y)) for x,y in outline] + [(x,y,0.0) for x,y in outline]
    sides = [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    slab_bottom = outline.index((-HALF,-HALF)), outline.index((HALF,-HALF)), \
        outline.index((HALF,HALF)),outline.index((-HALF,HALF))
    sides.append(tuple(i+n for i in reversed(slab_bottom)))
    _mesh(col,"Park perimeter curb and base - excludes street",verts,sides,[outer])

    for i,(name,start,commands) in enumerate(ISLANDS):
        loop = _polygon(start,commands)
        coords, ring = _grid(loop,.61)
        vertices, triangles = _top(coords,ring)
        _mesh(col,name+" | graded turf",[(x,y,planting_ground(x,y)+.14) for x,y in vertices],
              triangles,[turf],uv=lambda p,i=i: (p.x/14.13+i*.267,p.y/14.13+i*.173),smooth=True)
        _curb(col,loop,lambda x,y: planting_ground(x,y)+.149,ground,edging,face,.115)
    _planted_pockets(col,soil,edging,face)
    _north_insets(col,insert,face)

    for name,start,commands in BAYS:
        loop = _polygon(start,commands)
        coords, ring = _grid(loop,1.15)
        vertices, triangles = _top(coords,ring)
        angle = math.radians(18 if name in {"North","South"} else 92)
        _mesh(col,name+" | recessed setts",[(x,y,ground(x,y)+.008) for x,y in vertices],
              triangles,[setts],uv=lambda p,a=angle:_rotate_uv(p,a,1.84))

    for start,commands in (
        ((25,78),((77,133,132,155,185,173),)),
        ((34,177),((77,166,135,166,185,178),)),
        ((967,71),((923,105,859,155,800,171),)),
        ((967,160),((908,148,848,153,800,176),)),
        ((949,792),((905,778,858,754,824,759),)),
        ((872,925),((869,867,853,796,818,761),)),
        ((69,814),((121,795,171,782,212,779),)),
        ((146,941),((153,877,182,812,214,780),)),
    ):
        line = trace(start,*commands,spacing=.22)
        _ribbon(col,"Corner path | small granite setts",line,.23,0,setts,1.84,dz=.020)
        for offset in (-.165,.165):
            _ribbon(col,"Corner path | double cream inlay",line,.075,offset,seam,1.84,dz=.023)

    # A restrained warm row is visible in the long outside promenade.
    for x in (-32.30,32.45):
        pts = [(x,-28.0+i*.4) for i in range(143)]
        _ribbon(col,"Perimeter | muted oxide paver course",pts,.35,0,red,7.36,dz=.012)
