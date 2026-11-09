import bpy, os, sys, math, importlib
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import catlib, catmat
importlib.reload(catlib)
importlib.reload(catmat)
catlib.BUFS.clear()
import build_catedral as B

OUT = B.OUT

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for d in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
    for x in list(d):
        d.remove(x)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 1.8
scene.world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
scene.world.color = (0, 0, 0)

MATS = catmat.make_materials()
if os.environ.get('CAT_CULL'):
    for m in MATS.values():
        m.use_backface_culling = True
stage = os.environ.get("CAT_STAGE", "all")
B.facade_stage()
if stage == "all":
    B.body_stage()

meshes = catlib.finalize()
root = bpy.data.objects.new("CHURCH_ROOT", None)
scene.collection.objects.link(root)
mods = {}
tris = 0
for (mod, mat), me in sorted(meshes.items()):
    if mod not in mods:
        e = bpy.data.objects.new("MODULE_" + mod, None)
        scene.collection.objects.link(e)
        e.parent = root
        mods[mod] = e
    o = bpy.data.objects.new(f"{mod}__{mat}", me)
    me.materials.append(MATS[mat])
    scene.collection.objects.link(o)
    o.parent = mods[mod]
    tris += sum(len(p.vertices) - 2 for p in me.polygons)
    print("OBJ", mod, mat, len(me.polygons))
print("TRIS", tris, "OBJS", len(meshes))

rig = bpy.data.collections.new("RenderRig")
scene.collection.children.link(rig)


def add_area(name, loc, energy, size, color, target=(0, 22, 10)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    o = bpy.data.objects.new(name, data)
    rig.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


add_area("Key_Light", (-28, -38, 38), 6200, 18, (1.0, .78, .62))
add_area("Fill_Light", (30, -20, 24), 5200, 16, (.55, .7, 1.0))
add_area("Side_Light", (20, 32, 30), 5800, 14, (1.0, .8, .65))
add_area("Rim_Light", (-8, 60, 24), 3800, 14, (.75, .8, 1.0))


def render_view(name, loc, target, ortho, res=(900, 900), samples=24):
    scene.eevee.taa_render_samples = samples
    data = bpy.data.cameras.new(name + "_Camera")
    cam = bpy.data.objects.new(name + "_Camera", data)
    rig.objects.link(cam)
    scene.camera = cam
    cam.location = loc
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    data.type = "ORTHO"
    data.ortho_scale = ortho
    data.clip_end = 400
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


views = os.environ.get("CAT_VIEWS", "front").split(",")
HI = os.environ.get("CAT_HI")
q = 64 if HI else 24
r1 = 1400 if HI else 900
if "front" in views:
    render_view("catedral-front", (0, -100, 14.5), (0, 0, 14.5), 31, (r1, r1), q)
if "side" in views:
    render_view("catedral-side", (-100, 24.5, 14.5), (0, 24.5, 14.5), 62, (r1 * 2, r1), q)
if "back" in views:
    render_view("catedral-back", (0, 120, 14.5), (0, 24.5, 14.5), 40, (r1, r1), q)
if "persp" in views:
    render_view("catedral-perspective", (-48, -66, 34), (0, 22, 11), 54, (r1, r1), q)
if "persp2" in views:
    render_view("persp2", (50, -60, 30), (0, 20, 12), 54, (r1, r1), q)
if "top" in views:
    render_view("crop_top", (0, -100, 22), (0, 0, 22), 12, (1200, 1000))
if "mid" in views:
    render_view("crop_mid", (0, -100, 10), (0, 0, 10), 18, (1400, 1000))
if "low" in views:
    render_view("crop_low", (0, -100, 4), (0, 0, 4), 20, (1400, 800))
if "save" in views:
    cdata = bpy.data.cameras.new("Preview_Camera")
    cdata.type = "ORTHO"
    cdata.ortho_scale = 54
    cdata.clip_end = 400
    cam = bpy.data.objects.new("Preview_Camera", cdata)
    rig.objects.link(cam)
    cam.location = (-48, -66, 34)
    cam.rotation_euler = (Vector((0, 22, 11)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = scene.render.resolution_y = 1400
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "catedral.blend"))
    rig.hide_viewport = True
    rig.hide_render = True
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT, "catedral.glb"),
        export_format="GLB",
        export_cameras=False,
        export_lights=False,
        export_apply=True,
        export_yup=True,
    )
    rig.hide_viewport = False
    rig.hide_render = False
    print("SAVED", OUT)
