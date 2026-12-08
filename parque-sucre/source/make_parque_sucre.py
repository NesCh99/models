"""Reproduce the editable park, embedded glTF, and comparison cameras.

Run: blender -b --python make_parque_sucre.py -- --output-dir /path/to/output
The build is self-contained and neither imports nor embeds the private media.
"""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

SOURCE = Path(__file__).resolve().parent
sys.path.insert(0,str(SOURCE))
from terrain import FOUNTAIN_XY, build_terrain, ground, planting_ground, to_world


def _aim(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def camera(collection, name, location, target, *, lens=42, ortho=None):
    data = bpy.data.cameras.new(name)
    data.clip_end = 450
    data.lens = lens
    if ortho is not None:
        data.type = "ORTHO"
        data.ortho_scale = ortho
    obj = bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    obj.location = location
    _aim(obj,target)
    return obj


def _light(collection, name, kind, energy, color, loc, target, span):
    data = bpy.data.lights.new(name,kind)
    data.energy = energy
    data.color = color
    if kind == "SUN":
        data.angle = math.radians(span)
    else:
        data.shape = "DISK"
        data.size = span
    light = bpy.data.objects.new(name,data)
    collection.objects.link(light)
    light.location = loc
    _aim(light,target)


def set_cameras():
    collection = bpy.data.collections.new("05 | Cameras and lighting (Blender only)")
    bpy.context.scene.collection.children.link(collection)
    x,y = FOUNTAIN_XY
    z = ground(x,y)
    plan = camera(collection,"Plan | North up",(0,0,94),(0,0,0),ortho=76.8)
    plan.rotation_euler = (0,0,0)
    perspective = camera(collection,"Park | Southeast overview",
                         (81,-108,113),(0,0,1.8),ortho=109)
    fountain = camera(collection,"Fountain | Northwest three-quarter view",
                      (x-10.7,y+7.8,3.55+z),(x,y,1.85+z),lens=31)
    for label, direction in (
        ("NE",(7.3,11.0)), ("NW",(-10.7,7.8)), ("SE",(7.5,-11.2)), ("SW",(-11.5,-6.2)),
    ):
        dx,dy = direction
        camera(collection,f"Compare | Fountain {label}",
               (x+dx,y+dy,2.65+z),(x,y,1.68+z),lens=30)
    for label, loc, target in (
        ("North",(5,44,2.0),(2,11,3.2)),
        ("East",(44,2,2.0),(10,-1,3.5)),
        ("South",(-6,-45,2.0),(-3,-8,3.6)),
        ("West",(-43,-3,2.0),(-13,2,3.2)),
    ):
        camera(collection,f"Compare | Ground {label}",loc,target,lens=23)
    _light(collection,"Andean daylight","SUN",2.4,(1.0,.955,.86),(-40,52,81),(0,0,0),7)
    _light(collection,"Cool skylight fill","AREA",12400,(.80,.89,1.0),(14,-13,36),(0,0,0),42)
    _light(collection,"Fountain reflected daylight","AREA",1300,(.92,.96,1.0),(x-9,y+3,10),(x,y,1.8),14)
    return plan,perspective,fountain


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Parque Sucre | Riobamba"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    scene["North in Blender"] = "+Y"
    scene["North in glTF"] = "-Z"
    scene["Extent"] = "Park curb only; grade and dimensions estimated from reference views"
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .42
    scene.render.film_transparent = False
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("Soft overcast blue-grey")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (.44,.53,.59,1)
    sky.inputs["Strength"].default_value = .64
    return scene


def render(scene, cam, file, size):
    scene.camera = cam
    scene.render.resolution_x,scene.render.resolution_y = size
    scene.render.filepath = str(file)
    result = bpy.ops.render.render(write_still=True)
    if 'FINISHED' not in result or not file.is_file():
        raise RuntimeError(f"could not render {file}")


def refine_components(landscape, furnishings, fountain, center):
    # Keep buried surface roots within the thickness of the curb-bounded slab.
    for obj in landscape.all_objects:
        if obj.type == "MESH":
            bottom = min((obj.matrix_world @ Vector(v)).z for v in obj.bound_box)
            if bottom < 0:
                obj.location.z -= bottom

    # The fountain module's workshop dimensions were taken from ground views.
    # Reconcile the XY envelope with the rectified overhead; the modeled profiles
    # and sculpture retain their observed heights.
    origin = Matrix.Translation(Vector(center))
    scale = origin @ Matrix.Diagonal((1.29,1.29,1.0,1.0)) @ origin.inverted()
    for obj in fountain.all_objects:
        obj.matrix_world = scale @ obj.matrix_world

    # Re-topologize dense fused casting surfaces without coarsening hand-modeled
    # silhouettes or removing the small hands, staff, and waterworks.
    for collection,budget in ((fountain,7200),(furnishings,1550)):
        # Evaluating a modifier can invalidate Blender's RNA collection iterator.
        for obj in list(collection.all_objects):
            if obj.type != "MESH":
                continue
            mesh = obj.data
            mesh.calc_loop_triangles()
            triangles = len(mesh.loop_triangles)
            target = budget*4 if obj.name.startswith("Neptune | seated") else budget
            if "angular rock strata" in obj.name:
                target = 4200
            if "dolphin fins" in obj.name:
                target = 4500
            if triangles < target*1.25 or "cyan water surface" in obj.name:
                continue
            simplify = obj.modifiers.new("Preserve sculpted silhouette with indexed triangles","DECIMATE")
            simplify.ratio = target/triangles
            simplify.use_collapse_triangulate = True
            graph = bpy.context.evaluated_depsgraph_get()
            simplified = bpy.data.meshes.new_from_object(obj.evaluated_get(graph),depsgraph=graph)
            # Collapse can generate coincident panels where trim intersects the
            # underlying furniture; remove degeneracies before either export.
            simplified.validate(verbose=False)
            simplified.update()
            obj.data = simplified
            simplified.name = obj.name
            obj.modifiers.remove(simplify)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=SOURCE.parent)
    parser.add_argument("--geometry-only",action="store_true",help="skip preview renders")
    parser.add_argument("--comparison-dir",type=Path,help="also render the eight source-comparison angles")
    args = parser.parse_args(argv)
    out = args.output_dir.resolve()
    out.mkdir(parents=True,exist_ok=True)

    scene = new_scene()
    build_terrain()
    from landscape import build_landscape
    from furniture import build_furniture
    from fountain import build_fountain

    landscape = build_landscape(to_world,planting_ground)
    furnishings = build_furniture(to_world,ground)
    x,y = FOUNTAIN_XY
    center = (x,y,ground(x,y))
    fountain = build_fountain(*center)
    bpy.context.view_layer.update()
    refine_components(landscape,furnishings,fountain,center)
    plan,perspective,fountain = set_cameras()
    scene.camera = perspective
    scene.render.resolution_x,scene.render.resolution_y = 1600,1300
    scene.render.filepath = "//parque-sucre-perspective.png"
    bpy.context.preferences.filepaths.save_version = 0
    if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(out/"parque-sucre.blend"),compress=True):
        raise RuntimeError("Blender scene not saved")
    if 'FINISHED' not in bpy.ops.export_scene.gltf(
        filepath=str(out/"parque-sucre.glb"),export_format="GLB",
        export_yup=True,export_apply=True,export_cameras=False,export_lights=False,
        export_texcoords=True,export_normals=True,export_materials="EXPORT",
        export_image_format="AUTO",export_extras=False,
    ):
        raise RuntimeError("GLB export failed")
    if not args.geometry_only:
        for cam,label,size in (
            (plan,"plan",(1500,1500)),
            (perspective,"perspective",(1600,1300)),
            (fountain,"fountain",(1600,1100)),
        ):
            scene.view_settings.exposure = .18 if label == "plan" else .42
            render(scene,cam,out/f"parque-sucre-{label}.png",size)
    if args.comparison_dir:
        compare = args.comparison_dir.resolve()
        compare.mkdir(parents=True,exist_ok=True)
        for obj in scene.objects:
            if obj.type == "CAMERA" and obj.name.startswith("Compare | "):
                label = obj.name.split(" | ")[1].lower().replace(" ","-")
                render(scene,obj,compare/f"{label}.png",(960,560))
    print(f"BUILT Parque Sucre in {out}",flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
