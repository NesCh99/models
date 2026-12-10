"""Reusable spline, surface, color and embedded-image primitives for the fairy."""

import math
import struct
import zlib
from pathlib import Path

import bpy
from mathutils import Vector

TAU = math.tau
PI = math.pi
sin, cos, sqrt, exp = math.sin, math.cos, math.sqrt, math.exp


def clamp(x, a=0., b=1.):
    return min(b, max(a, x))


def mix(a, b, t):
    if isinstance(a, (tuple, list)):
        return tuple(mix(x, y, t) for x, y in zip(a, b))
    return a + (b-a)*t


def smooth(a, b, x):
    x = clamp((x-a)/(b-a))
    return x*x*(3-2*x)


def rgb(s):
    return tuple(int(s[i:i+2], 16)/255 for i in (0, 2, 4))


def lin(s):
    return (*tuple(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb(s)), 1.)


def stops(t, keys):
    for (a, c), (b, d) in zip(keys, keys[1:]):
        if t <= b:
            return mix(c, d, clamp((t-a)/(b-a)))
    return keys[-1][1]


def image(name, w, h, sample, scratch):
    """Encode an sRGB artwork into a lossless, packed PNG without external libraries."""
    data = bytearray()
    for j in range(h):
        data.append(0)
        for i in range(w):
            rgba = sample((i+.5)/w, 1-(j+.5)/h)
            if len(rgba) == 3:
                rgba = (*rgba, 1.)
            data.extend(round(clamp(v)*255) for v in rgba)

    def chunk(t, data):
        return struct.pack('!I', len(data))+t+data+struct.pack('!I', zlib.crc32(t+data))

    path = Path(scratch)/(name+'.png')
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('!2I5B', w,h,8,6,0,0,0))+
                     chunk(b'IDAT', zlib.compress(data, 7))+chunk(b'IEND', b''))
    tex = bpy.data.images.load(str(path), check_existing=False)
    tex.name = name
    tex.pack()
    tex.filepath = '//'+path.name
    return tex


def material(name, color='FFFFFF', *, metal=0, rough=.42, glow=0, texture=None,
             emit=None, alpha=False, coat=0, subsurface=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = lin(color)
    m.roughness, m.metallic = rough, metal
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = lin(color)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Subsurface Weight'].default_value = subsurface
    if subsurface:
        p.inputs['Subsurface Radius'].default_value = (.31, .12, .07)
        p.inputs['Subsurface Scale'].default_value = .18
    if texture:
        tex = m.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = texture
        m.node_tree.links.new(tex.outputs['Color'], p.inputs['Base Color'])
        if alpha:
            m.surface_render_method = 'BLENDED'
            m.node_tree.links.new(tex.outputs['Alpha'], p.inputs['Alpha'])
    if glow:
        p.inputs['Emission Color'].default_value = lin(color)
        p.inputs['Emission Strength'].default_value = glow
        if emit is not None:
            e = tex if emit is texture else m.node_tree.nodes.new('ShaderNodeTexImage')
            e.image = emit
            m.node_tree.links.new(e.outputs['Color'], p.inputs['Emission Color'])
    return m


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def mesh(name, verts, faces, mat, coll, uv=None, flip=False, flat=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], [tuple(reversed(f)) for f in faces] if flip else faces)
    data.validate(verbose=False)
    data.update()
    data.materials.append(mat)
    if uv:
        layer = data.uv_layers.new(name='Artwork UV')
        for poly in data.polygons:
            for li in poly.loop_indices:
                layer.uv[li].vector = uv[data.loops[li].vertex_index]
    if not flat:
        for poly in data.polygons:
            poly.use_smooth = True
    ob = bpy.data.objects.new(name, data)
    coll.objects.link(ob)
    return ob


def grid(name, nu, nv, fn, mat, coll, *, flip=False):
    verts, uvs, faces = [], [], []
    for i in range(nu+1):
        for j in range(nv+1):
            u, v = i/nu, j/nv
            verts.append(fn(u, v))
            uvs.append((u, v))
            if i and j:
                k = len(verts)-1
                faces.append((k-nv-2, k-1, k, k-nv-1))
    return mesh(name, verts, faces, mat, coll, uvs, flip=flip)


def spline(points, t):
    """Piecewise Catmull–Rom; supports shape widths as additional dimensions."""
    i = min(len(points)-2, int(clamp(t)*(len(points)-1)))
    f = clamp(t)*(len(points)-1)-i
    a,b,c,d = [points[min(max(j,0),len(points)-1)] for j in (i-1,i,i+1,i+2)]
    return tuple(.5*(2*y+(z-x)*f+(2*x-5*y+4*z-w)*f*f+
                       (3*y-x-3*z+w)*f*f*f) for x,y,z,w in zip(a,b,c,d))


def sweep(name, points, mat, coll, *, count=44, sides=14, axis=(0,1,0), ribbon=0):
    """Closed eccentric profile around an organic centerline."""
    verts, faces, uvs = [], [], []
    for i in range(count+1):
        t = i/count
        p = spline(points, t)
        tangent = (Vector(spline(points, t+.001)[:3])-Vector(spline(points, t-.001)[:3])).normalized()
        a = Vector(axis).cross(tangent)
        if a.length < .00001:
            a = Vector((0,0,1)).cross(tangent)
        a.normalize()
        b = tangent.cross(a).normalized()
        for j in range(sides+1):
            angle = j/sides*TAU
            x = max(.001, p[3])*cos(angle)
            y = max(.001, p[4])*sin(angle)*(1+ribbon*cos(2*angle))
            verts.append(Vector(p[:3])+a*x+b*y)
            uvs.append((j/sides,t))
            if i and j:
                k = len(verts)-1
                faces.append((k-sides-2,k-sides-1,k,k-1))
    # Cap the endpoints; the longitudinal UV seam uses coincident vertices.
    faces.extend((tuple(reversed(range(sides))), tuple(count*(sides+1)+j for j in range(sides))))
    return mesh(name, verts, faces, mat, coll, uvs)


def stroke(name, points, width, mat, coll, *, count=None, sides=8, axis=(0,1,0)):
    pr = [tuple(p[:3])+((p[3] if len(p)>3 else width),)*2 for p in points]
    return sweep(name,pr,mat,coll,count=count or min(64,max(10,len(points)*4)),sides=sides,axis=axis)


def ellipsoid(name, center, radii, mat, coll, *, segments=36, rings=20, basis=None):
    verts, faces, uv = [], [], []
    xyz = tuple(Vector(a) for a in (basis or ((1,0,0),(0,1,0),(0,0,1))))
    center = Vector(center)
    for j in range(1,rings):
        p = -PI/2+PI*j/rings
        for i in range(segments):
            a = TAU*i/segments
            v = (sin(a)*cos(p)*radii[0], -cos(a)*cos(p)*radii[1], sin(p)*radii[2])
            verts.append(center + sum((n*d for n,d in zip(xyz,v)),Vector()))
            uv.append((i/segments,j/rings))
            if j > 1:
                k=(j-1)*segments+i
                l=(j-1)*segments+(i+1)%segments
                faces.append((k-segments,l-segments,l,k))
    for p, face_set in ((-1,range(segments)),(1,range((rings-2)*segments,(rings-1)*segments))):
        center_i = len(verts)
        verts.append(center+xyz[2]*radii[2]*p)
        uv.append((.5,.5+p*.5))
        idx = list(face_set)
        for i in range(segments):
            start,end = idx[i],idx[(i+1)%segments]
            faces.append((end,start,center_i) if p < 0 else (start,end,center_i))
    return mesh(name,verts,faces,mat,coll,uv)
