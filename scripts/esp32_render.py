"""Model and render a generic 30-pin ESP32 dev board in Blender (Cycles).

Run headless:

    blender -b --factory-startup -P scripts/esp32_render.py -- assets/esp32.png [samples]

Units are millimetres. The background is transparent; a shadow catcher
keeps the soft contact shadow under the board.
"""

import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/esp32.png"
SAMPLES = int(argv[1]) if len(argv) > 1 else 256
FRAMES = int(argv[2]) if len(argv) > 2 else 0       # >0: turntable, OUT is a frame prefix
PERCENT = int(argv[3]) if len(argv) > 3 else 100    # resolution percentage
RES = (1600, 1200)

# Board geometry (mm).
BL, BW, BT = 51.0, 28.4, 1.6          # board length, width, thickness
PITCH = 2.54
NPINS = 15


# ------------------------------------------------------------- helpers ----

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color, metallic=0.0, rough=0.5, coat=0.0, emit=None, emit_strength=0.0, aniso=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
    if aniso and "Anisotropic" in b.inputs:
        b.inputs["Anisotropic"].default_value = aniso
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    return m


def box(name, size, loc, material, bevel=0.0, segments=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = bool(bevel)
    return o


def cyl(name, r, h, loc, material, verts=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=verts, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o


def text(body, loc, size, material, rot_z=0.0, align="CENTER", extrude=0.01):
    bpy.ops.object.text_add(location=loc, rotation=(0, 0, rot_z))
    o = bpy.context.object
    o.data.body = body
    o.data.size = size
    o.data.align_x = align
    o.data.align_y = "CENTER"
    o.data.extrude = extrude
    o.data.materials.append(material)
    return o


# --------------------------------------------------------------- scene ----

def build():
    soldermask = mat("soldermask", (0.012, 0.014, 0.018), rough=0.35, coat=0.6)
    fr4_edge = mat("fr4", (0.32, 0.30, 0.18), rough=0.7)
    gold = mat("gold", (1.0, 0.76, 0.33), metallic=1.0, rough=0.22)
    solder = mat("solder", (0.82, 0.83, 0.85), metallic=1.0, rough=0.12)
    tin = mat("tin", (0.80, 0.80, 0.82), metallic=1.0, rough=0.28, aniso=0.5)
    plastic = mat("plastic", (0.015, 0.015, 0.015), rough=0.45)
    ic = mat("ic", (0.02, 0.02, 0.022), rough=0.55)
    silk = mat("silk", (0.92, 0.92, 0.9), rough=0.6)
    module_pcb = mat("module_pcb", (0.02, 0.06, 0.12), rough=0.35, coat=0.5)
    ceramic = mat("ceramic", (0.55, 0.45, 0.30), rough=0.5)
    resistor = mat("resistor", (0.03, 0.03, 0.03), rough=0.5)
    btn_body = mat("btn_body", (0.75, 0.75, 0.78), metallic=1.0, rough=0.3)
    btn_cap = mat("btn_cap", (0.02, 0.02, 0.02), rough=0.6)
    led_red = mat("led_red", (0.9, 0.05, 0.03), rough=0.2, emit=(1.0, 0.05, 0.02), emit_strength=6.0)
    led_blue = mat("led_blue", (0.1, 0.2, 0.9), rough=0.2)
    engrave = mat("engrave", (0.45, 0.46, 0.48), metallic=1.0, rough=0.55)

    z0 = 9.0                     # board bottom sits on top of the header pins
    ztop = z0 + BT

    # PCB with a thin FR4-coloured edge.
    box("pcb", (BL, BW, BT), (0, 0, z0 + BT / 2), soldermask, bevel=0.25)
    box("pcb_edge", (BL - 0.2, BW - 0.2, BT * 0.6), (0, 0, z0 + BT / 2), fr4_edge)

    # Header rows along both long edges.
    y_rows = (BW / 2 - 1.4, -BW / 2 + 1.4)
    x_start = -((NPINS - 1) * PITCH) / 2
    for side, y in enumerate(y_rows):
        # plastic spacer under the board
        box(f"header_{side}", (NPINS * PITCH, 2.5, 2.5), (0, y, z0 - 1.25), plastic, bevel=0.15)
        for i in range(NPINS):
            x = x_start + i * PITCH
            box(f"pin_{side}_{i}", (0.64, 0.64, 9.5), (x, y, z0 - 4.6), gold, bevel=0.08)
            # round pad + solder fillet on top
            cyl(f"pad_{side}_{i}", 0.85, 0.06, (x, y, ztop + 0.03), gold)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.75, location=(x, y, ztop + 0.05), segments=24, ring_count=12)
            s = bpy.context.object
            s.scale = (1, 1, 0.55)
            s.data.materials.append(solder)
            bpy.ops.object.shade_smooth()
            box(f"pintip_{side}_{i}", (0.64, 0.64, 1.2), (x, y, ztop + 0.6), gold, bevel=0.1)

    # ESP32 module at the +X end; its antenna section overhangs the edge.
    m_x0, m_x1 = 2.0, BL / 2 + 2.0          # module spans 25.5 mm along X
    mx = (m_x0 + m_x1) / 2
    zm = ztop + 0.8
    box("module", (m_x1 - m_x0, 18.0, 0.8), (mx, 0, ztop + 0.4), module_pcb, bevel=0.1)
    # meandered PCB antenna on the overhanging part
    ax0 = m_x1 - 6.0
    for k in range(7):
        y = -7.2 + k * 2.4
        box(f"ant_v{k}", (0.45, 2.85 if k < 6 else 0.45, 0.04), (ax0 + (4.6 if k % 2 == 0 else 0.4), y + 1.2, zm + 0.02), gold)
        box(f"ant_h{k}", (4.6, 0.45, 0.04), (ax0 + 2.5, y, zm + 0.02), gold)
    # castellated pads along the module's long edges
    for k in range(14):
        x = m_x0 + 0.8 + k * 1.27
        for sgn in (-1, 1):
            box(f"cast_{k}_{sgn}", (0.7, 0.9, 0.82), (x, sgn * 8.75, ztop + 0.41), gold)
    # metal shield can
    can_h = 2.4
    cx = m_x0 + 0.4 + 17.6 / 2
    box("shield", (17.6, 16.0, can_h), (cx, 0, zm + can_h / 2), tin, bevel=0.35, segments=3)
    text("ESP32", (cx, 1.8, zm + can_h + 0.005), 3.4, engrave, extrude=0.008)
    text("2.4 GHz  Wi-Fi + Bluetooth", (cx, -2.4, zm + can_h + 0.005), 1.05, engrave, extrude=0.006)
    text("dual-core  240 MHz", (cx, -4.2, zm + can_h + 0.005), 1.05, engrave, extrude=0.006)

    # USB port at the -X end.
    ux = -BL / 2 + 2.6
    box("usb", (5.6, 8.0, 3.0), (ux, 0, ztop + 1.5), tin, bevel=0.4, segments=3)
    box("usb_hole", (0.6, 6.6, 1.6), (ux - 2.6, 0, ztop + 1.5), plastic, bevel=0.3)

    # EN / BOOT buttons either side of the USB port.
    for name, y in (("EN", 8.6), ("BOOT", -8.6)):
        bx = ux + 2.0
        box(f"btn_{name}", (3.6, 4.2, 1.6), (bx, y, ztop + 0.8), btn_body, bevel=0.2)
        cyl(f"btncap_{name}", 0.95, 0.9, (bx, y, ztop + 2.0), btn_cap)
        text(name, (bx, y - math.copysign(3.4, y), ztop + 0.01), 1.1, silk, extrude=0.005)

    # USB-UART bridge, regulator, LEDs and passives.
    box("uart", (5.0, 5.0, 1.0), (-8.0, 0.5, ztop + 0.5), ic, bevel=0.1)
    cyl("pin1", 0.35, 0.02, (-9.8, 2.3, ztop + 1.01), mat("dot", (0.1, 0.1, 0.1), rough=0.3))
    for k in range(5):
        for sgn in (-1, 1):
            box(f"uart_leg_a{k}{sgn}", (0.25, 0.6, 0.25), (-9.6 + k * 0.8, 0.5 + sgn * 2.75, ztop + 0.15), tin)
            box(f"uart_leg_b{k}{sgn}", (0.6, 0.25, 0.25), (-8.0 + sgn * 2.75, -1.1 + k * 0.8, ztop + 0.15), tin)
    box("ldo", (6.5, 3.5, 1.6), (-1.0, -6.2, ztop + 0.8), ic, bevel=0.08)
    box("ldo_tab", (3.0, 1.2, 0.2), (-1.0, -8.3, ztop + 0.1), tin)
    for k in range(3):
        box(f"ldo_leg{k}", (0.7, 1.4, 0.25), (-3.0 + k * 2.0, -3.8, ztop + 0.12), tin)
    box("led_pwr", (1.6, 0.8, 0.6), (-3.5, 6.8, ztop + 0.3), led_red, bevel=0.1)
    box("led_io", (1.6, 0.8, 0.6), (-1.0, 6.8, ztop + 0.3), led_blue, bevel=0.1)
    passives = [(-13.5, 5.2), (-13.5, -5.2), (-4.5, 3.2), (-4.5, -2.4), (2.0, 4.0), (2.0, -1.5), (-11.8, -2.8),
                (-11.8, 3.6), (0.2, 6.8), (2.6, 6.8)]
    for k, (x, y) in enumerate(passives):
        body = ceramic if k % 2 == 0 else resistor
        box(f"smd_{k}", (1.6, 0.8, 0.5), (x, y, ztop + 0.3), body, bevel=0.05)
        for sgn in (-1, 1):
            box(f"smd_cap_{k}{sgn}", (0.3, 0.82, 0.52), (x + sgn * 0.68, y, ztop + 0.3), tin)

    # Silkscreen pin labels.
    top_row = ["VIN", "GND", "D13", "D12", "D14", "D27", "D26", "D25", "D33", "D32", "D35", "D34", "VN", "VP", "EN"]
    bot_row = ["3V3", "GND", "D15", "D2", "D4", "RX2", "TX2", "D5", "D18", "D19", "D21", "RX0", "TX0", "D22", "D23"]
    for row, y, sgn in ((top_row, y_rows[0] - 2.3, 1), (bot_row, y_rows[1] + 2.3, -1)):
        for i, label in enumerate(row):
            x = x_start + i * PITCH
            text(label, (x, y, ztop + 0.006), 0.85, silk, rot_z=math.pi / 2 * sgn, extrude=0.004)

    return ztop


def lights_camera(ztop):
    scene = bpy.context.scene

    # Shadow catcher floor.
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
    floor = bpy.context.object
    floor.is_shadow_catcher = True

    # World: soft studio gradient for reflections on the metal parts.
    world = bpy.data.worlds.new("studio")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky") if False else None
    grad = nt.nodes.new("ShaderNodeTexGradient")
    mapn = nt.nodes.new("ShaderNodeMapping")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mapn.inputs["Rotation"].default_value = (0, -math.pi / 2, 0)
    nt.links.new(coord.outputs["Generated"], mapn.inputs["Vector"])
    nt.links.new(mapn.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].color = (0.02, 0.02, 0.025, 1)
    ramp.color_ramp.elements[1].color = (0.55, 0.58, 0.65, 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.6

    def area(name, loc, size, power, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.name = name
        l.data.size = size
        l.data.energy = power
        l.data.color = color
        d = Vector((0, 0, ztop)) - l.location
        l.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return l

    area("key", (-60, -80, 120), 70, 2.2e5, (1.0, 0.97, 0.92))
    area("rim", (90, 70, 50), 40, 1.2e5, (0.75, 0.85, 1.0))
    area("fill", (-90, 60, 40), 60, 4.0e4, (1.0, 0.95, 0.9))
    area("top", (0, 0, 160), 80, 6.0e4)

    # Camera: three-quarter view from the front left.
    bpy.ops.object.camera_add(location=(-105, -140, 120))
    cam = bpy.context.object
    target = Vector((2.0, 0.0, ztop - 1.0))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 85
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (target - cam.location).length
    cam.data.dof.aperture_fstop = 11
    cam.data.clip_start = 1
    cam.data.clip_end = 2000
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


def turntable(frames):
    """Parent the board to an empty at its centre and spin it once."""
    scene = bpy.context.scene
    bpy.ops.object.empty_add(location=(0, 0, 0))
    pivot = bpy.context.object
    for o in scene.objects:
        if o is pivot or o.type in {"CAMERA", "LIGHT"} or o.is_shadow_catcher:
            continue
        if o.parent is None:
            o.parent = pivot
    scene.frame_start, scene.frame_end = 1, frames
    # One key per frame: a constant-speed spin that loops without a repeated
    # frame, and no dependence on the action/F-curve API.
    for f in range(1, frames + 1):
        pivot.rotation_euler = (0, 0, 2 * math.pi * (f - 1) / frames)
        pivot.keyframe_insert("rotation_euler", index=2, frame=f)
    return pivot


reset()
ztop = build()
lights_camera(ztop)
if FRAMES:
    turntable(FRAMES)
    bpy.context.scene.render.filepath = OUT
    bpy.ops.render.render(animation=True)
else:
    bpy.ops.render.render(write_still=True)
print("wrote", OUT)
