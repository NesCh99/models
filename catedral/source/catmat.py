import bpy, math, os
import numpy as np
from mathutils import Vector


def _blur(a, k=3):
    for _ in range(k):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5.0
    return a


def tex_ashlar(N=1024, tile_m=3.2, seed=7):
    rng = np.random.default_rng(seed)
    img = np.zeros((N, N, 3), np.float32)
    ppm = N / tile_m
    hs = rng.uniform(.30, .44, size=9)
    hs = np.round(hs / hs.sum() * N).astype(int)
    hs[-1] += N - hs.sum()
    mortar = np.array([.30, .29, .27], np.float32)
    img[:] = mortar
    y = 0
    for h in hs:
        ws = []
        tot = 0
        while tot < tile_m - .3:
            w = rng.uniform(.5, 1.2)
            ws.append(w)
            tot += w
        ws = np.array(ws)
        ws = np.round(ws / ws.sum() * N).astype(int)
        ws[-1] += N - ws.sum()
        x = 0
        for w in ws:
            base = np.array([.585, .565, .535]) * (1 + rng.normal(0, .075))
            base = base + rng.normal(0, .003, 3) + np.array([.008, .002, -.008]) * rng.normal()
            xs = np.arange(x, x + w) % N
            ys = np.arange(y, y + h) % N
            blk = np.ones((h, w, 3), np.float32) * base
            grad = np.linspace(.05, -.06, h)[:, None, None]
            blk = blk + grad
            e = 3
            blk[:e, :, :] *= .6
            blk[:, :e, :] *= .6
            blk[-2:, :, :] *= .85
            blk[:, -2:, :] *= .85
            img[np.ix_(ys, xs)] = blk
            x += w
        y += h
    noise = rng.normal(0, .02, (N, N, 1)).astype(np.float32)
    low = _blur(rng.normal(0, .05, (N, N)), 6)[:, :, None].astype(np.float32)
    img = np.clip(img + noise * .9 + low * 0.8, 0, 1)
    return img


def tex_brick(N=512, tile_m=1.0, seed=3):
    rng = np.random.default_rng(seed)
    img = np.zeros((N, N, 3), np.float32)
    img[:] = np.array([.66, .58, .48], np.float32)
    rows = 10
    bh = N // rows
    bw = N // 4
    m = 4
    for r in range(rows):
        off = (bw // 2) if r % 2 else 0
        for c in range(4):
            col = np.array([.56, .35, .26]) * (1 + rng.normal(0, .09)) + rng.normal(0, .006, 3)
            x0 = (c * bw + off) % N
            ys = np.arange(r * bh + m // 2, (r + 1) * bh - m // 2)
            xs = np.arange(x0 + m // 2, x0 + bw - m // 2) % N
            blk = np.ones((len(ys), len(xs), 3), np.float32) * col
            blk[:2] *= 1.1
            blk[-2:] *= .85
            img[np.ix_(ys, xs)] = blk
    img = np.clip(img + rng.normal(0, .025, (N, N, 1)).astype(np.float32), 0, 1)
    return img


def tex_tile(N=512, tile_m=1.6, seed=5):
    rng = np.random.default_rng(seed)
    cols = 8
    cw = N // cols
    rows = 4
    rh = N // rows
    img = np.zeros((N, N, 3), np.float32)
    u = np.arange(N)[None, :]
    v = np.arange(N)[:, None]
    stripe = (v % cw) / cw
    prof = .82 + .22 * np.sin(stripe * math.pi)
    rowp = (u % rh) / rh
    shade = np.clip(.55 + .6 * rowp ** 2.2, 0, 1.0)
    shade = np.where(rowp > .93, .45, shade)
    base = np.array([.55, .27, .17], np.float32)
    var = rng.normal(0, .07, (cols * 2, rows * 2))
    ci = (np.arange(N) // cw)
    ri = (np.arange(N) // rh)
    vv = (1 + var[ci[:, None], ri[None, :]])
    tone = (prof * shade * vv)[:, :, None]
    img = base[None, None, :] * (tone * 1.15) + rng.normal(0, .015, (N, N, 1))
    return np.clip(img.astype(np.float32), 0, 1)


def make_image(name, arr):
    N = arr.shape[0]
    img = bpy.data.images.new(name, N, N, alpha=False)
    rgba = np.ones((N, N, 4), np.float32)
    rgba[:, :, :3] = arr
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    d = os.environ.get("CAT_TEX", os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures"))
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "sRGB"
    img.pack()
    return img


def mat(name, color, rough=.8, metallic=0.0, image=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    lin = lambda c: c ** 2.2
    b.inputs["Base Color"].default_value = (lin(color[0]), lin(color[1]), lin(color[2]), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    m.diffuse_color = (lin(color[0]), lin(color[1]), lin(color[2]), 1)
    if image is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image
        t.interpolation = "Linear"
        t.extension = "REPEAT"
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return m


def make_materials():
    im_a = make_image("ashlar_grey.png", tex_ashlar())
    im_b = make_image("brick_terracotta.png", tex_brick())
    im_r = make_image("roof_tile.png", tex_tile())
    M = {}
    M["M_Ashlar_Stone"] = mat("M_Ashlar_Stone", (.56, .55, .52), .93, image=im_a)
    M["M_Carved_Relief"] = mat("M_Carved_Relief", (.66, .625, .565), .82)
    M["M_Brick_Terracotta"] = mat("M_Brick_Terracotta", (.62, .33, .21), .9, image=im_b)
    M["M_White_Dome"] = mat("M_White_Dome", (.86, .86, .88), .55)
    M["M_Wood_Door"] = mat("M_Wood_Door", (.68, .45, .22), .72)
    M["M_Bronze_Dark"] = mat("M_Bronze_Dark", (.14, .15, .14), .42, metallic=.55)
    M["M_Glass_Dark"] = mat("M_Glass_Dark", (.07, .08, .1), .22, metallic=.0)
    M["M_Roof_Tile"] = mat("M_Roof_Tile", (.62, .30, .19), .88, image=im_r)
    M["M_Dark_Stone"] = mat("M_Dark_Stone", (.30, .30, .31), .93)
    return M
