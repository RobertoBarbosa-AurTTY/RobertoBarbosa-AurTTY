"""Model and render a retro CRT terminal with a keyboard in Blender (Cycles).

Draw the screen texture first, then render:

    python scripts/crt_screen.py /tmp/crt_screen.png
    blender -b --factory-startup -P scripts/crt_render.py -- /tmp/crt_screen.png assets/crt.png [samples] [percent]

Units are centimetres. The background is transparent; a shadow catcher
keeps the contact shadows and the screen's glow on the floor.
"""

import math
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SCREEN = argv[0] if argv else "/tmp/crt_screen.png"
OUT = argv[1] if len(argv) > 1 else "/tmp/crt.png"
SAMPLES = int(argv[2]) if len(argv) > 2 else 256
PERCENT = int(argv[3]) if len(argv) > 3 else 100
RES = (1400, 1200)


# ------------------------------------------------------------- helpers ----

def mat(name, color, metallic=0.0, rough=0.5, coat=0.0, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.05
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    return m


def bevel(o, width, segments=3):
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def box(name, size, loc, material, bev=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    if bev:
        bevel(o, bev)
    return o


def cyl(name, r, h, loc, material, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o


def frustum(name, front, back, material, bev=0.0):
    """Box whose front and back faces differ: each is (y, x0, x1, z0, z1)."""
    verts = []
    for y, x0, x1, z0, z1 in (front, back):
        verts += [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(material)
    if bev:
        bevel(o, bev)
    return o


def text(body, loc, size, material, rot=(math.pi / 2, 0, 0), extrude=0.03):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = body
    o.data.size = size
    o.data.align_x = "CENTER"
    o.data.align_y = "CENTER"
    o.data.extrude = extrude
    o.data.materials.append(material)
    return o


# --------------------------------------------------------------- scene ----

def screen_material():
    m = bpy.data.materials.new("screen")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.004, 0.006, 0.005, 1)
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Emission Strength"].default_value = 4.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(SCREEN)
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
    return m


def build():
    case = mat("case", (0.60, 0.55, 0.45), rough=0.42)
    case_dark = mat("case_dark", (0.42, 0.38, 0.31), rough=0.5)
    recess = mat("recess", (0.05, 0.05, 0.05), rough=0.6)
    badge = mat("badge", (0.75, 0.74, 0.72), metallic=1.0, rough=0.3)
    led = mat("led", (0.2, 1.0, 0.4), rough=0.2, emit=(0.25, 1.0, 0.45), emit_strength=25.0)
    key = mat("key", (0.66, 0.61, 0.50), rough=0.5)
    key_dark = mat("key_dark", (0.30, 0.28, 0.25), rough=0.5)

    zb = 4.0              # bottom of the monitor (top of the stand)
    W, H, D = 40.0, 34.0, 4.0
    zc = zb + H / 2

    # Front bezel: a beveled slab with the screen opening cut out. The
    # opening sits high, leaving a thicker chin for the controls.
    top_bar, chin, side = 3.5, 6.5, 4.0
    ow, oh = W - 2 * side, H - top_bar - chin
    oz = zb + chin + oh / 2
    bez = box("bezel", (W, D, H), (0, 0, zc), case)
    cut = box("cut", (ow, D * 3, oh), (0, 0, oz), case)
    mod = bez.modifiers.new("cut", "BOOLEAN")
    mod.object = cut
    mod.operation = "DIFFERENCE"
    bpy.context.view_layer.objects.active = bez
    bpy.ops.object.modifier_apply(modifier="cut")
    bpy.data.objects.remove(cut)
    bevel(bez, 0.9, 4)

    # Dark surround inside the opening, so the tube looks set back.
    box("surround", (ow + 0.2, 1.0, oh + 0.2), (0, 1.6, oz), recess)

    # Tube face: a grid bulging slightly towards the viewer.
    sw, sh = ow - 1.4, (ow - 1.4) * 0.75
    sh = min(sh, oh - 1.0)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=36, size=1, calc_uvs=True,
                                    location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
    scr = bpy.context.object
    scr.name = "screen"
    scr.scale = (sw, sh, 1)
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    for v in scr.data.vertices:
        u, w = v.co.x / (sw / 2), v.co.z / (sh / 2)
        v.co.y = 1.0 - 0.9 * (1 - 0.5 * (u * u + w * w))
        v.co.z += oz
    scr.data.materials.append(screen_material())
    bpy.ops.object.shade_smooth()

    # Housing: the tapering back of the CRT.
    frustum("housing", (D / 2 - 0.1, -W / 2 + 1, W / 2 - 1, zb, zb + H - 1.5),
            (27.0, -12.0, 12.0, zb + 1.5, zb + 20.0), case, bev=1.2)
    # Vent slots on the housing's top.
    for k in range(7):
        y = 7.0 + k * 2.2
        t = (y - 2) / 25
        z = (zb + H - 1.5) * (1 - t) + (zb + 20.0) * t
        rot = (-math.atan2((zb + H - 1.5) - (zb + 20.0), 25.0), 0, 0)
        box(f"vent{k}", (16.0 - k * 0.8, 0.7, 0.3), (0, y, z + 0.05), recess, rot=rot)

    # Controls on the chin.
    chin_z = zb + chin / 2
    cyl("led", 0.35, 0.3, (14.0, -D / 2 - 0.05, chin_z), led, rot=(math.pi / 2, 0, 0))
    for i, x in enumerate((9.0, 11.4)):
        cyl(f"knob{i}", 0.75, 0.8, (x, -D / 2 - 0.3, chin_z), case_dark, rot=(math.pi / 2, 0, 0))
    text("TTY-1", (-13.0, -D / 2 - 0.02, chin_z), 1.5, badge)

    # Swivel stand.
    box("stand", (22.0, 20.0, zb), (0, 10.0, zb / 2), case_dark, bev=1.0)

    # Keyboard in front of the monitor, turned slightly.
    bpy.ops.object.empty_add(location=(-2.0, -24.0, 0))
    kb = bpy.context.object
    kb.rotation_euler = (0, 0, math.radians(-6))
    body = box("kb_body", (40.0, 14.0, 2.2), (0, 0, 1.1), case, bev=0.6)
    body.parent = kb
    pitch, size = 2.55, 2.15
    cols, rows = 14, 4
    x0 = -(cols - 1) * pitch / 2
    for r in range(rows):
        y = (rows - 1) / 2 * pitch - r * pitch
        c = 0
        while c < cols:
            if r == rows - 1 and c == 4:          # space bar
                span = 6
            else:
                span = 1
            w = size + (span - 1) * pitch
            x = x0 + (c + (span - 1) / 2) * pitch
            dark = (r, c) in {(0, 0), (1, 13), (2, 13), (3, 0), (3, 13)}
            k = box(f"key_{r}_{c}", (w, size, 1.0), (x, y, 2.2 + 0.5), key_dark if dark else key, bev=0.25)
            k.parent = kb
            c += span


def lights_camera():
    scene = bpy.context.scene

    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 0))
    bpy.context.object.is_shadow_catcher = True

    world = bpy.data.worlds.new("studio")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.25, 0.27, 0.32, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

    target = Vector((0, -6, 16))

    def area(name, loc, size, power, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.name = name
        l.data.size = size
        l.data.energy = power
        l.data.color = color
        l.rotation_euler = (target - l.location).to_track_quat("-Z", "Y").to_euler()

    area("key", (-110, -90, 140), 80, 1.6e5, (1.0, 0.95, 0.88))
    area("rim", (110, 90, 70), 50, 1.0e5, (0.7, 0.82, 1.0))
    area("fill", (90, -120, 40), 70, 2.5e4, (0.9, 0.95, 1.0))

    bpy.ops.object.camera_add(location=(-100, -132, 66))
    cam = bpy.context.object
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 86
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector((0, -2, 20)) - cam.location).length
    cam.data.dof.aperture_fstop = 8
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
    scene.render.filepath = OUT


bpy.ops.wm.read_factory_settings(use_empty=True)
build()
lights_camera()
bpy.ops.render.render(write_still=True)
print("wrote", OUT)
