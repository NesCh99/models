"""Reproduce the Fairy Avatar asset and studio PNGs in Blender 5.2.

    blender -b --python-exit-code 1 --python build_fairy.py -- --output-dir DEST
"""

import argparse
import random
import sys
import tempfile
from pathlib import Path

SOURCE=Path(__file__).resolve().parent
sys.path.insert(0,str(SOURCE))
from fairy_geometry import *
from fairy_face import hair, portraits
from fairy_costume import body, cape, circlet, metals
from fairy_wings import build_wings


def aim(ob, target):
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()


def camera(coll,name,pos,target,*,ortho=None,lens=57):
    ca=bpy.data.cameras.new(name)
    if ortho is not None:
        ca.type='ORTHO'
        ca.ortho_scale=ortho
    ca.lens=lens
    ca.clip_end=120
    ob=bpy.data.objects.new(name,ca)
    coll.objects.link(ob)
    ob.location=pos
    aim(ob,target)
    return ob


def light(coll,name,pos,target,energy,color,size):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=energy
    data.color=color
    data.shape='DISK'
    data.size=size
    ob=bpy.data.objects.new(name,data)
    coll.objects.link(ob)
    ob.location=pos
    aim(ob,target)


def join(objs):
    if len(objs)<2:
        return
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.join()


def compact(root):
    # Consolidate only repeated small details in the runtime kit; the .blend stays individually editable.
    for c in root.children:
        groups={}
        for ob in c.objects:
            if ob.type=='MESH':
                key=ob.name
                if key.rsplit('.',1)[-1].isdecimal():
                    key=key.rsplit('.',1)[0]
                groups.setdefault((key,ob.data.materials[0].name if ob.data.materials else ''),[]).append(ob)
        for obs in groups.values():
            join(obs)


def export_runtime(root, out):
    compact(root)
    targets=[]
    for ob in list(root.all_objects):
        if ob.type!='MESH':
            continue
        data=ob.data
        data.calc_loop_triangles()
        if len(data.loop_triangles)<1100:
            continue
        # Preserve UVs and articulated silhouettes with Blender's quadric-error simplifier.
        modifier=ob.modifiers.new('Runtime triangulation','DECIMATE')
        modifier.ratio=.52 if 'Face and cranium' in ob.name or 'membrane' in ob.name else .45
        modifier.use_collapse_triangulate=True
        targets.append((ob,modifier,data))
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    simplified=[bpy.data.meshes.new_from_object(ob.evaluated_get(graph),preserve_all_data_layers=True,depsgraph=graph)
                for ob,_,_ in targets]
    for (ob,modifier,data),reduced in zip(targets,simplified):
        reduced.validate(verbose=False)
        reduced.update()
        ob.data=reduced
        ob.modifiers.remove(modifier)
        if data.users==0:
            bpy.data.meshes.remove(data)
        reduced.name=ob.name
    # One opaque batch per material and feature; each translucent wing remains independently sortable.
    for c in root.children:
        batches={}
        for ob in c.objects:
            if ob.type=='MESH' and len(ob.data.materials)==1:
                mat=ob.data.materials[0]
                if mat.surface_render_method!='BLENDED':
                    batches.setdefault(mat.name,[]).append(ob)
        for name,obs in batches.items():
            if len(obs)>1:
                join(obs)
                obs[0].name=f'{c.name[5:]} · {name}'
    bpy.ops.object.select_all(action='DESELECT')
    for ob in root.all_objects:
        ob.select_set(True)
    result=bpy.ops.export_scene.gltf(
        filepath=str(out/'fairy-avatar.glb'),export_format='GLB',use_selection=True,
        export_animations=False,export_cameras=False,export_lights=False,export_yup=True)
    if 'FINISHED' not in result:
        raise RuntimeError('GLB export failed')


def presentation(scene,scratch,draft):
    stage=collection('STUDIO ONLY · Cameras, grading and atmosphere')
    front=camera(stage,'01 | Front portrait',(-.08,-16.2,3.126),(-.08,0,3.126),ortho=6.82)
    angle=camera(stage,'02 | Three-quarter portrait',(7.40,-14.5,4.52),(-.065,.03,3.15),lens=82)
    rear=camera(stage,'03 | Back portrait',(-.08,16.3,3.126),(-.08,0,3.126),ortho=6.82)
    side=camera(stage,'04 | Sculpture inspection',(-15.5,-.51,3.53),(.02,0,3.16),ortho=6.82)
    for spec in [
        ('Softbox | warm key',(-4.3,-5.7,7.9),(0,0,3.3),582,(1,.82,.69),5.4),
        ('Softbox | cool face fill',(4.4,-5.0,4.7),(.1,0,3.7),406,(.70,.83,1),4.4),
        ('Softbox | upper pearlescent rim',(1.4,2.0,7.0),(.1,0,4.1),890,(1,.71,.44),3.7),
        ('Softbox | rear violet',(-4.2,4.5,4.2),(0,.2,3.6),555,(.72,.76,1),4.6),
        ('Softbox | warm rear fill',(3.5,5.2,3.1),(0,.3,3.0),355,(1,.79,.60),3.5),
        ('Bounce | parchment',(.2,-2.8,.30),(0,0,2.55),72,(1,.70,.58),3.0)
    ]:
        light(stage,*spec)

    def background(u,v):
        soft=exp(-(((u-.51)/.52)**2+((v-.45)/.72)**2)*1.42)
        amber=exp(-(((u-.31)/.36)**2+((v-.4)/.43)**2)*1.23)
        blue=exp(-(((u-.73)/.43)**2+((v-.63)/.54)**2))
        c=mix(rgb('191527'),rgb('4E3743'),soft*.77)
        c=mix(c,rgb('77604A'),amber*.34)
        c=mix(c,rgb('35354A'),blue*.35)
        grain=(sin(u*4431+v*857)*sin(u*1893-v*1771)+sin(u*7573+v*3591))*.0018
        return tuple(ch+grain for ch in c)

    tex=image('14 Studio backdrop | muted plum and amber',448,512,background,scratch)
    back=bpy.data.materials.new('Studio | no exported background')
    back.use_nodes=True
    n=back.node_tree.nodes
    shade=n.new('ShaderNodeEmission')
    shade.inputs['Strength'].default_value=1
    img=n.new('ShaderNodeTexImage')
    img.image=tex
    back.node_tree.links.new(img.outputs['Color'],shade.inputs['Color'])
    back.node_tree.links.new(shade.outputs[0],n.get('Material Output').inputs[0])
    backdrops=[]
    for ca in (front,angle,rear,side):
        size=13.0 if ca==angle else 7.07
        panel=grid('Studio backdrop · '+ca.name,1,1,lambda u,v:(size*(u-.5),size*(v-.5),-29),back,stage)
        panel.parent=ca
        panel.hide_render=ca!=front
        panel.hide_set(ca!=front)
        backdrops.append(panel)

    amber=material('Studio | amber ember','FFC176',rough=.58,glow=3.0)
    ivory=material('Studio | warm stardust','FFF2CD',rough=.42,glow=4.2)
    rng=random.Random(92187)
    # Presentation atmosphere, made of coherent 3D points so all portrait views agree.
    dust=[]
    for i in range(157):
        if i<62:
            a=rng.uniform(-PI,PI)
            d=rng.uniform(.39,1)
            x=-.36+1.24*sin(a)*d
            z=.73+.64*cos(a)*d+rng.uniform(-.12,.15)
            y=rng.uniform(-.98,.93)
        else:
            x,z,y=rng.uniform(-2.87,2.81),rng.uniform(.24,5.96),rng.uniform(-1.65,2.6)
            if abs(x-.22)<1.07 and 3.19<z<4.64 and y<.7:
                continue
        r=rng.uniform(.004,.012)*rng.uniform(.69,1.3)
        dust.append(ellipsoid('Embers · studio only',(x,y,z),(r,r*.71,r),
                              amber if i%3==0 else ivory,stage,segments=8,rings=5))
    for x,y,z,s in [(-2.35,.17,3.31,.102),(2.485,.20,3.85,.115),(-1.69,-.32,1.02,.12),
                    (.02,-.48,.53,.127),(-2.11,.22,4.82,.094),(1.54,.12,5.49,.088),
                    (1.85,.41,1.72,.094),(-1.56,.75,2.64,.073)]:
        for dx,dy,dz in ((s*.69,0,0),(0,0,s),(0,s*.60,0)):
            dust.append(stroke('Glints · studio only',[(x-dx,y-dy,z-dz,.001),
                        (x,y,z,s*.092),(x+dx,y+dy,z+dz,.001)],.013,ivory,stage,count=12,sides=5))
        dust.append(ellipsoid('Glints · studio only',(x,y,z),(s*.19,)*3,ivory,stage,segments=10,rings=6))
    groups=[[ob for ob in dust if ob.data.materials[0]==mat] for mat in (amber,ivory)]
    for group in groups:
        join(group)

    comp=bpy.data.node_groups.new('Fairy | restrained optical halation','CompositorNodeTree')
    scene.compositing_node_group=comp
    comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    renders=comp.nodes.new('CompositorNodeRLayers')
    glow=comp.nodes.new('CompositorNodeGlare')
    glow.inputs['Type'].default_value='Fog Glow'
    glow.inputs['Quality'].default_value='High'
    if 'Threshold' in glow.inputs:
        glow.inputs['Threshold'].default_value=.73
    if 'Strength' in glow.inputs:
        glow.inputs['Strength'].default_value=.56
    if 'Size' in glow.inputs:
        glow.inputs['Size'].default_value=.28
    out=comp.nodes.new('NodeGroupOutput')
    comp.links.new(renders.outputs['Image'],glow.inputs['Image'])
    comp.links.new(glow.outputs['Image'],out.inputs['Image'])
    scene.camera=front
    scene.render.resolution_x=960
    scene.render.resolution_y=1080
    scene.render.resolution_percentage=54 if draft else 100
    return (front,angle,rear,side),backdrops


def create_scene(draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='Fairy Avatar · Sunweaver'
    sc['Asset orientation']='Blender front -Y, up +Z; glTF front +Z, up +Y'
    sc['Description']='Winged fairy with four luminous membranes, a woven mantle and a floating curled tail.'
    sc['Export']='Only FAIRY AVATAR subtree is exported. Studio materials, cameras and dust are not part of the GLB.'
    sc.render.engine='BLENDER_EEVEE'
    sc.eevee.taa_render_samples=24 if draft else 80
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.film_transparent=False
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.17
    sc.world=bpy.data.worlds.new('Studio | warm-neutral ambience')
    sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.105,.075,.112,1)
    bg.inputs['Strength'].default_value=.55
    bpy.context.preferences.filepaths.save_version=0
    return sc


def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path,default=SOURCE.parent)
    p.add_argument('--draft',action='store_true',help='small previews; no editable or GLB output')
    p.add_argument('--front-only',action='store_true',help='render only the front image')
    p.add_argument('--inspect-side',action='store_true',help='also render the side inspection image')
    p.add_argument('--reexport',action='store_true',help='rebuild only the GLB from the saved editable scene')
    args=p.parse_args(argv)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    if args.reexport:
        bpy.ops.wm.open_mainfile(filepath=str(args.output_dir/'fairy-avatar.blend'))
        export_runtime(bpy.data.collections['FAIRY AVATAR · game asset'],args.output_dir)
        return
    with tempfile.TemporaryDirectory(prefix='fairy-artwork-') as scratch:
        scene=create_scene(args.draft)
        root=collection('FAIRY AVATAR · game asset')
        skin,nail=portraits(root,scratch)
        hair(root,scratch)
        gold=metals()
        circlet(root,gold,scratch)
        for ob in root.all_objects:
            ob.location.z+=.025 if ob.name=='Neck' else .059
        cape(root,gold,scratch)
        body(root,skin,nail,scratch)
        build_wings(root,gold,scratch)
        cameras,backdrops=presentation(scene,scratch,args.draft)
        if not args.draft:
            bpy.ops.object.select_all(action='DESELECT')
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type=='VIEW_3D':
                        area.spaces.active.region_3d.view_perspective='CAMERA'
            scene.render.filepath='//fairy-avatar-front.png'
            bpy.ops.wm.save_as_mainfile(filepath=str(args.output_dir/'fairy-avatar.blend'),compress=True)
        for i,label in enumerate(('front','perspective','back','side')):
            if (args.front_only and i) or (i==3 and not args.inspect_side):
                continue
            for j,ob in enumerate(backdrops):
                ob.hide_render=i!=j
            scene.camera=cameras[i]
            scene.render.filepath=str(args.output_dir/f'fairy-avatar-{label}.png')
            if 'FINISHED' not in bpy.ops.render.render(write_still=True):
                raise RuntimeError(f'{label} render failed')
        if not args.draft:
            export_runtime(root,args.output_dir)


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
