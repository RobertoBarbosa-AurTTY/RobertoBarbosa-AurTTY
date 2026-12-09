"""Render an imported .glb model on a transparent background (Cycles).

    blender -b --factory-startup -P scripts/glb_render.py -- model.glb out.png [samples] [percent] [yaw_deg] [frames] [colors] [exposure]

colors repaints materials whose name starts with a prefix, e.g.
"Terracotta=#D97757,Black_eye=#141414" (empty string: keep the model's).
exposure is in stops (default 0); darker materials than marble need less light.

With frames > 0 the model spins once around its vertical axis and out.png
is a frame prefix (out.png0001.png ...); pack them with esp32_spin.py.

The model is centred, scaled to fit, and lit with a soft three-point studio
setup; a shadow catcher keeps its contact shadow.
"""

import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODEL, OUT = argv[0], argv[1]
SAMPLES = int(argv[2]) if len(argv) > 2 else 256
PERCENT = int(argv[3]) if len(argv) > 3 else 100
YAW = math.radians(float(argv[4])) if len(argv) > 4 else math.radians(-30)
FRAMES = int(argv[5]) if len(argv) > 5 else 0
COLORS = dict(c.split("=") for c in argv[6].split(",")) if len(argv) > 6 and argv[6] else {}
EXPOSURE = float(argv[7]) if len(argv) > 7 else 0.0
RES = (1200, 1200)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=MODEL)
scene = bpy.context.scene


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


for m in bpy.data.materials:
    for prefix, hexcol in COLORS.items():
        if m.name.startswith(prefix) and m.use_nodes:
            rgb = [srgb_to_linear(int(hexcol.lstrip("#")[i:i + 2], 16) / 255) for i in (0, 2, 4)]
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            for link in list(b.inputs["Base Color"].links):
                m.node_tree.links.remove(link)
            b.inputs["Base Color"].default_value = (*rgb, 1)

meshes = [o for o in scene.objects if o.type == "MESH"]
roots = [o for o in scene.objects if o.parent is None]
lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
# Exact bounds from the vertices: an object's bound_box under a rotated
# parent (Sketchfab exports have one) is much looser than the mesh.
for o in meshes:
    m = o.matrix_world
    for v in o.data.vertices:
        w = m @ v.co
        lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))

# Pivot at the bottom centre: longest side 2 m, stand on z=0, turn by YAW.
bpy.ops.object.empty_add(location=((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
pivot = bpy.context.object
for o in roots:
    o.parent = pivot
    o.matrix_parent_inverse = pivot.matrix_world.inverted()
s = 2.0 / max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
pivot.location = (0, 0, 0)
pivot.scale = (s, s, s)
pivot.rotation_euler = (0, 0, YAW)
height = (hi.z - lo.z) * s
radius = max(hi.x - lo.x, hi.y - lo.y) * s / 2
if FRAMES:
    # Spinning: every corner of the footprint passes the camera.
    radius = math.hypot(hi.x - lo.x, hi.y - lo.y) * s / 2

bpy.ops.mesh.primitive_plane_add(size=60)
bpy.context.object.is_shadow_catcher = True

world = bpy.data.worlds.new("studio")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.3, 0.32, 0.36, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5

target = Vector((0, 0, height * 0.42))


def area(loc, size, power, color):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.data.size, l.data.energy, l.data.color = size, power, color
    l.rotation_euler = (target - l.location).to_track_quat("-Z", "Y").to_euler()


area((-3, -4, 5), 4, 1500, (1.0, 0.95, 0.88))
area((4, 3, 3), 2.5, 1200, (0.6, 0.8, 1.0))
area((4, -4, 1.5), 4, 400, (0.9, 0.95, 1.0))

bpy.ops.object.camera_add()
cam = bpy.context.object
cam.data.lens = 70
dist = max(height, 2 * radius) * 1.45 / (36 / cam.data.lens)
d = Vector((0, -1, 0.25)).normalized()
cam.location = target + d * dist
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

scene.render.engine = "CYCLES"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.device = "CPU"
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = RES
scene.render.resolution_percentage = PERCENT
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = EXPOSURE
scene.render.filepath = OUT
if FRAMES:
    scene.frame_start, scene.frame_end = 1, FRAMES
    for f in range(1, FRAMES + 1):
        pivot.rotation_euler = (0, 0, YAW + 2 * math.pi * (f - 1) / FRAMES)
        pivot.keyframe_insert("rotation_euler", index=2, frame=f)
    bpy.ops.render.render(animation=True)
else:
    bpy.ops.render.render(write_still=True)
print("wrote", OUT)
