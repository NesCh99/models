"""Measure the editable face across its geometric midline and render a neutral close-up."""

import argparse
import hashlib
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree


PAIR_NAMES = (
    'eye | pearl sclera', 'eye | textured convex iris', 'eye | calligraphic upper lid',
    'eye | fine rose waterline', 'eye | tapered lash 1', 'eye | tapered lash 2',
    'eye | tapered lash 3', 'eyebrow', 'ear | pointed shell', 'ear | inset rose fold',
    'ear | luminous upper rim',
)
CENTER_NAMES = (
    'Face and cranium | sculpted oval', 'Button nose', 'Smile | sculpted open silhouette',
    'Smile | upper lip', 'Smile | lower lip', 'Smile | small upper teeth', 'Smile | curved tongue',
)


def points(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def reflection_error(a, b, axis):
    def directed(source, target):
        kd=KDTree(len(target))
        for i,p in enumerate(target):
            kd.insert(p,i)
        kd.balance()
        return max(kd.find((2*axis-p.x,p.y,p.z))[2] for p in source)
    return max(directed(a,b),directed(b,a))


def pupil(obj):
    data=obj.data
    layer=data.uv_layers.active
    inner={loop.vertex_index for loop in data.loops if layer.uv[loop.index].vector.y < .0001}
    check(inner,'iris has no center UV landmark')
    return sum((obj.matrix_world @ data.vertices[i].co for i in inner),Vector())/len(inner)


def cheek_error(art):
    w,h=art.size
    delta=0
    for j in range(int(.25*h),int(.62*h),9):
        for i in range(w//4,w//2,11):
            a,b=(j*w+i)*4,(j*w+(w-1-i))*4
            delta=max(delta,*(abs(art.pixels[a+k]-art.pixels[b+k]) for k in range(3)))
    return delta


def check(condition,message):
    if not condition:
        raise ValueError(message)


def inspect(scene,baseline):
    portrait=bpy.data.collections['01 · Porcelain and expression']
    face=points(portrait.objects[CENTER_NAMES[0]])
    axis=(min(v.x for v in face)+max(v.x for v in face))/2
    print(f'Face midline: x = {axis:.5f}',flush=True)
    pairs={}
    for name in PAIR_NAMES:
        a,b=(points(portrait.objects[f'{side} {name}']) for side in ('Left','Right'))
        pairs[name]=reflection_error(a,b,axis)
        print(f'  {name}: max reflected vertex offset {pairs[name]:.6f}')
    centered={}
    for name in CENTER_NAMES:
        pts=points(portrait.objects[name])
        centered[name]=reflection_error(pts,pts,axis)
        print(f'  {name}: max self-reflected vertex offset {centered[name]:.6f}')
    if not baseline:
        dimples=[points(portrait.objects[f'{side} dimple']) for side in ('Left','Right')]
        check(reflection_error(*dimples,axis)<.00005,'smile dimples are not mirrored')
    a,b=(pupil(portrait.objects[f'{side} eye | textured convex iris']) for side in ('Left','Right'))
    pupil_xcenter=(a.x+b.x)/2
    print(f'Pupils: spacing {b.x-a.x:.5f}; height difference {abs(a.z-b.z):.6f}; '
          f'midpoint off axis {abs(pupil_xcenter-axis):.6f}')
    cheek=cheek_error(bpy.data.images['01 Porcelain blush and freckles'])
    print(f'Blush/freckles: max paired anterior texture error {cheek:.6f}',flush=True)
    if not baseline:
        check(max(pairs.values())<.00005,'one or more paired features are not mirrored')
        check(max(centered.values())<.001,'one or more central features are not bilaterally shaped')
        check(abs(a.z-b.z)<.00005 and abs(pupil_xcenter-axis)<.00005 and .9<b.x-a.x<1.10,
              'pupil alignment or spacing is incorrect')
        check(cheek<.005,'asymmetric painted cheeks')
    return axis


def nonportrait_signatures():
    root=bpy.data.collections['FAIRY AVATAR · game asset']
    summaries={}
    for group in root.children:
        if group.name.startswith('01 ·'):
            continue
        for obj in group.objects:
            if obj.type!='MESH':
                continue
            # Sort coordinate fingerprints to disregard topology-preserving remesh ordering.
            coords=sorted(tuple(round(c*100000) for c in v) for v in points(obj))
            sha=hashlib.sha256()
            for coord in coords:
                sha.update(struct.pack('!iii',*coord))
            summaries[obj.name]=(sha.digest(),len(obj.data.polygons),
                                 tuple(m.name for m in obj.data.materials))
    return summaries


def neutral_render(scene,axis,path):
    stage=bpy.data.collections['STUDIO ONLY · Cameras, grading and atmosphere']
    stage.hide_render=True
    scene.compositing_node_group=None
    world=scene.world.node_tree.nodes.get('Background')
    world.inputs['Color'].default_value=(.105,.105,.105,1)
    world.inputs['Strength'].default_value=.5
    ca=bpy.data.cameras.new('Neutral face | exact orthographic front')
    ca.type='ORTHO'
    ca.ortho_scale=4.05
    camera=bpy.data.objects.new(ca.name,ca)
    scene.collection.objects.link(camera)
    camera.location=(axis,-13,4.0)
    camera.rotation_euler=(math.pi/2,0,0)
    scene.camera=camera
    check(abs(camera.rotation_euler.x-math.pi/2)<.00001 and not camera.rotation_euler.y and
          not camera.rotation_euler.z and abs(camera.location.x-axis)<.00001,'camera is not exact front')
    for name,x,y,z,power,size in (('Left softbox',-2.8,-5.4,5.15,410,4.2),
                                  ('Right softbox',2.8,-5.4,5.15,410,4.2),
                                  ('Central fill',0,-4.8,3.20,100,3.2)):
        la=bpy.data.lights.new(name,'AREA')
        la.energy=power
        la.shape='DISK'
        la.size=size
        ob=bpy.data.objects.new(name,la)
        scene.collection.objects.link(ob)
        ob.location=(axis+x,y,z)
        ob.rotation_euler=(Vector((axis,0,3.88))-ob.location).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=900
    scene.render.resolution_y=650
    scene.render.resolution_percentage=100
    scene.render.filepath=str(path)
    check('FINISHED' in bpy.ops.render.render(write_still=True) and path.is_file(),'neutral render failed')


def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('blend',type=Path)
    p.add_argument('--baseline',action='store_true',help='report pre-fix measurements without enforcing symmetry')
    p.add_argument('--render',type=Path,help='write an ungraded neutral, level orthographic close-up')
    p.add_argument('--preserve-from',type=Path,help='compare geometry and materials outside the face with an earlier Blend')
    args=p.parse_args(argv)
    if args.preserve_from:
        bpy.ops.wm.open_mainfile(filepath=str(args.preserve_from.resolve()))
        before=nonportrait_signatures()
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    scene=bpy.context.scene
    if args.preserve_from:
        after=nonportrait_signatures()
        changed={name for name in before.keys() | after.keys() if before.get(name)!=after.get(name)}
        check(not changed,f'non-facial geometry changed: {sorted(changed)}')
        print(f'Unchanged non-facial meshes, transforms and material assignments: {len(after)}',flush=True)
    axis=inspect(scene,args.baseline)
    if args.render:
        neutral_render(scene,axis,args.render.resolve())


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
