"""Verify the binary package, transparent wing artwork and Blender re-import.

    blender -b --python-exit-code 1 --python validate_fairy.py -- ASSET_DIR
"""

import argparse
import json
import math
import struct
import sys
from pathlib import Path

import bpy


def check(condition, message):
    if not condition:
        raise ValueError(message)


def parse_glb(path):
    data=path.read_bytes()
    magic,version,length=struct.unpack_from('<4sII',data)
    check((magic,version,length)==(b'glTF',2,len(data)), 'invalid GLB header')
    offset=12
    chunks={}
    while offset<len(data):
        size,name=struct.unpack_from('<I4s',data,offset)
        offset+=8
        check(name not in chunks and offset+size<=len(data) and size%4==0,'invalid GLB chunk')
        chunks[name]=data[offset:offset+size]
        offset+=size
    return json.loads(chunks[b'JSON']),chunks[b'BIN\0']


def inspect_glb(path):
    d,bin_chunk=parse_glb(path)
    check(len(d['buffers'])==1 and not d['buffers'][0].get('uri'), 'GLB has an external buffer')
    check(d['buffers'][0]['byteLength']<=len(bin_chunk), 'binary buffer is truncated')
    check(not any(d.get(k) for k in ('cameras','animations','skins')), 'render-only or animation data leaked')
    check('KHR_lights_punctual' not in d.get('extensionsUsed',[]),'studio lights leaked')
    check(not any('Studio' in o.get('name','') or 'Embers' in o.get('name','') or
                  'Glints' in o.get('name','') for o in (*d['nodes'],*d['materials'],*d['images'])),
          'presentation object or material leaked')
    for img in d['images']:
        check('uri' not in img and img.get('mimeType')=='image/png', 'image is not embedded PNG')
        view=d['bufferViews'][img['bufferView']]
        off=view.get('byteOffset',0)
        check(bin_chunk[off:off+8]==b'\x89PNG\r\n\x1a\n','embedded image has no PNG signature')
    names=[img.get('name','') for img in d['images']]
    for channel in ('Porcelain blush','Teal radial iris','Woven mantle','Solar curl','Pearlescent strand'):
        check(any(channel in name for name in names),f'missing exported artwork: {channel}')
    blends={i for i,mat in enumerate(d['materials']) if mat.get('alphaMode')=='BLEND'}
    check(len(blends)==2,'expected one blended material for each wing pair')
    for i in blends:
        m=d['materials'][i]
        check(m.get('doubleSided') and 'emissiveTexture' in m,'wing must be two-sided and textured emissive')
        tid=m['pbrMetallicRoughness']['baseColorTexture']['index']
        img=d['images'][d['textures'][tid]['source']]
        off=d['bufferViews'][img['bufferView']].get('byteOffset',0)
        check(bin_chunk[off+25]==6,'wing texture has no RGBA channel')
    triangle_count=0
    primitive_count=0
    wing_count=0
    for me in d['meshes']:
        for pr in me['primitives']:
            primitive_count+=1
            wing_count+=pr['material'] in blends
            a=d['accessors'][pr['attributes']['POSITION']]
            check(all(math.isfinite(x) for x in (*a['min'],*a['max'])),'invalid position bounds')
            check(pr.get('mode',4)==4 and 'NORMAL' in pr['attributes'],'expected smooth indexed triangles')
            m=d['materials'][pr['material']]
            if any(k in m.get('pbrMetallicRoughness',{}) for k in ('baseColorTexture','metallicRoughnessTexture')) or 'emissiveTexture' in m:
                check('TEXCOORD_0' in pr['attributes'],f'texture UVs lost: {m["name"]}')
            n=d['accessors'][pr['indices']]['count']
            check(n%3==0,'incomplete triangle')
            triangle_count+=n//3
    check(wing_count==4,'expected four separately sortable wing membranes')
    check(triangle_count<300000,f'exceeds runtime mesh triangle budget: {triangle_count:,}')
    print(f'GLB package: {len(d["nodes"])} nodes, {primitive_count} primitives, {triangle_count:,} triangles, '
          f'{len(d["images"])} embedded PNGs, {wing_count} RGBA blended wing membranes')
    return len(d['images'])


def import_clean(path, expected_images):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    check('FINISHED' in bpy.ops.import_scene.gltf(filepath=str(path)),'Blender import did not complete')
    objects=list(bpy.context.scene.objects)
    check(objects and all(o.type in ('MESH','EMPTY') for o in objects),'expected only geometry')
    bounds=[ob.matrix_world @ v.co for ob in objects if ob.type=='MESH' for v in ob.data.vertices]
    check(bounds and all(math.isfinite(i) for co in bounds for i in co),'nonfinite post-import coordinates')
    mins=[min(v[axis] for v in bounds) for axis in range(3)]
    maxs=[max(v[axis] for v in bounds) for axis in range(3)]
    check(5.0<maxs[0]-mins[0]<5.8 and 2.0<maxs[1]-mins[1]<2.5 and
          .07<mins[2]<.22 and 5.85<maxs[2]<6.20,
          f'unexpected re-import envelope: {mins}, {maxs}')
    imgs=[i for i in bpy.data.images if i.packed_file]
    check(len(imgs)==expected_images,'lost packed images on import')
    wings=[i for i in imgs if 'celluloid' in i.name]
    check(len(wings)==2,'missing decoded wing artwork')
    for img in wings:
        w,h=img.size
        alpha=[img.pixels[(j*w+i)*4+3] for j in range(0,h,19) for i in range(0,w,17)]
        check(min(alpha)<.32 and max(alpha)>.65 and max(alpha)-min(alpha)>.36,
              'expected spatially variable wing transparency')
        print(f'{img.name}: {w} × {h}, sampled alpha {min(alpha):.2f}–{max(alpha):.2f}')
    print('Blender re-import envelope:',*[tuple(round(v,3) for v in x) for x in (mins,maxs)])


def inspect_blend(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc=bpy.context.scene
    check(sc.camera and 'Front' in sc.camera.name,'editable file does not open on its front camera')
    root=bpy.data.collections.get('FAIRY AVATAR · game asset')
    check(root and len(root.children)==6,'missing editable asset collections')
    check(all(i.packed_file for i in bpy.data.images if i.source=='FILE'),
          'editable file has an external texture dependency')
    print(f'Editable .blend: {len(root.all_objects)} individually editable objects in {len(root.children)} collections')


def round_trip_render(asset_dir,preview):
    bpy.ops.wm.open_mainfile(filepath=str(asset_dir/'fairy-avatar.blend'))
    root=bpy.data.collections['FAIRY AVATAR · game asset']
    for ob in list(root.all_objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.import_scene.gltf(filepath=str(asset_dir/'fairy-avatar.glb'))
    sc=bpy.context.scene
    sc.render.resolution_percentage=60
    sc.render.filepath=str(preview)
    result=bpy.ops.render.render(write_still=True)
    check('FINISHED' in result and preview.is_file(),'could not render the imported asset')


def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('asset_dir',type=Path)
    p.add_argument('--roundtrip-front',type=Path)
    args=p.parse_args(argv)
    folder=args.asset_dir.resolve()
    glb=folder/'fairy-avatar.glb'
    textures=inspect_glb(glb)
    import_clean(glb,textures)
    inspect_blend(folder/'fairy-avatar.blend')
    for view in ('front','perspective','back'):
        full=(folder/f'fairy-avatar-{view}.png').read_bytes()
        check(full[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack_from('!II',full,16)==(960,1080),
              f'{view}: missing full-resolution preview')
    if args.roundtrip_front:
        round_trip_render(folder,args.roundtrip_front.resolve())
    print('Fairy Avatar validation passed.')


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
