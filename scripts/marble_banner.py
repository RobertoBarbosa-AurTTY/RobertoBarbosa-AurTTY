"""Render the profile header: a dark marble slab with a raised gold inscription.

    blender -b --factory-startup -P scripts/marble_banner.py -- assets/banner.png [samples] [percent] [seed]

Everything is procedural: the marble is a noise-warped wave texture, so a
different seed gives a different slab.
"""

import math
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/banner.png"
SAMPLES = int(argv[1]) if len(argv) > 1 else 256
PERCENT = int(argv[2]) if len(argv) > 2 else 100
SEED = float(argv[3]) if len(argv) > 3 else 3.0
RES = (1600, 540)
W = 16.0
H = W * RES[1] / RES[0]

NAME = "ROBERTO BARBOSA"
ROLE = "SYSTEMS  ANALYST  ·  BACKEND"
FONT_NAME = "/usr/share/fonts/noto/NotoSerif-Medium.ttf"
FONT_ROLE = "/usr/share/fonts/noto/NotoSerif-Light.ttf"


def marble():
    m = bpy.data.materials.new("marble")
    m.use_nodes = True
    nt = m.node_tree
    n, link = nt.nodes, nt.links.new
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.18
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.04

    coord = n.new("ShaderNodeTexCoord")
    mapping = n.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (SEED * 7.3, SEED * 3.1, SEED)
    mapping.inputs["Rotation"].default_value = (0, 0, math.radians(28))
    link(coord.outputs["Object"], mapping.inputs["Vector"])

    # Warp field: big soft noise that bends the veins.
    warp = n.new("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 0.35
    warp.inputs["Detail"].default_value = 6.0
    warp.inputs["Roughness"].default_value = 0.6
    link(mapping.outputs["Vector"], warp.inputs["Vector"])
    mix = n.new("ShaderNodeMix")
    mix.data_type = "VECTOR"
    mix.inputs["Factor"].default_value = 0.35
    link(mapping.outputs["Vector"], mix.inputs[4])
    link(warp.outputs["Color"], mix.inputs[5])

    def veins(scale, distortion, width, strength):
        """Thin wandering lines: where a warped noise crosses 0.5."""
        noise = n.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.55
        noise.inputs["Distortion"].default_value = distortion
        link(mix.outputs[1], noise.inputs["Vector"])
        sub = n.new("ShaderNodeMath")
        sub.operation = "SUBTRACT"
        sub.inputs[1].default_value = 0.5
        link(noise.outputs["Fac"], sub.inputs[0])
        dist = n.new("ShaderNodeMath")
        dist.operation = "ABSOLUTE"
        link(sub.outputs[0], dist.inputs[0])
        rng = n.new("ShaderNodeMapRange")
        rng.interpolation_type = "SMOOTHSTEP"
        rng.inputs["From Min"].default_value = 0.0
        rng.inputs["From Max"].default_value = width
        rng.inputs["To Min"].default_value = strength
        rng.inputs["To Max"].default_value = 0.0
        link(dist.outputs[0], rng.inputs["Value"])
        return rng.outputs["Result"]

    big = veins(0.5, 0.6, 0.012, 1.0)
    fine = veins(1.6, 1.2, 0.008, 0.35)
    add = n.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    add.inputs["Factor"].default_value = 1.0
    link(big, add.inputs[6])
    link(fine, add.inputs[7])

    # Cloudy base: near-black with faint grey-blue clouds.
    cloud = n.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value = 1.6
    cloud.inputs["Detail"].default_value = 8.0
    link(mapping.outputs["Vector"], cloud.inputs["Vector"])
    base = n.new("ShaderNodeValToRGB")
    e = base.color_ramp.elements
    e[0].position, e[0].color = 0.35, (0.006, 0.006, 0.008, 1)
    e[1].position, e[1].color = 0.75, (0.035, 0.037, 0.045, 1)
    link(cloud.outputs["Fac"], base.inputs["Fac"])

    vein_col = n.new("ShaderNodeMix")
    vein_col.data_type = "RGBA"
    vein_col.inputs[7].default_value = (0.62, 0.60, 0.56, 1)   # vein colour
    link(add.outputs[2], vein_col.inputs["Factor"])
    link(base.outputs["Color"], vein_col.inputs[6])
    link(vein_col.outputs[2], b.inputs["Base Color"])
    return m


def gold():
    m = bpy.data.materials.new("gold")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.92, 0.62, 0.26, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.22
    return m


def text(body, font, size, y, spacing, material):
    bpy.ops.object.text_add(location=(0, y, 0))
    o = bpy.context.object
    o.data.body = body
    o.data.font = bpy.data.fonts.load(font)
    o.data.size = size
    o.data.space_character = spacing
    o.data.align_x = "CENTER"
    o.data.align_y = "CENTER"
    o.data.extrude = 0.025
    o.data.bevel_depth = 0.008
    o.data.bevel_resolution = 2
    o.data.materials.append(material)
    return o


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -0.03))
slab = bpy.context.object
slab.scale = (W * 1.1, H * 1.2, 1)
slab.data.materials.append(marble())

g = gold()
lettering = [text(NAME, FONT_NAME, 1.05, 0.38, 1.12, g), text(ROLE, FONT_ROLE, 0.38, -0.62, 1.35, g)]
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.2, -0.01))
rule = bpy.context.object
rule.scale = (3.2, 0.012, 0.02)
rule.data.materials.append(g)
lettering.append(rule)
gold_parts = bpy.data.collections.new("gold_parts")
scene.collection.children.link(gold_parts)
for o in lettering:
    gold_parts.objects.link(o)

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.025, 1)


def area(loc, rot, size, power, color=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot)
    l = bpy.context.object
    l.data.size, l.data.energy, l.data.color = size, power, color
    l.visible_camera = False
    return l


# Raking key from the upper left: sheen across the polish, light on the gold.
area((-9, 5, 4.5), (math.radians(-45), math.radians(-55), 0), 6, 2600, (1.0, 0.93, 0.82))
# Cool, dim fill from the right so the far side does not go dead.
area((10, -4, 6), (math.radians(35), math.radians(50), 0), 8, 700, (0.75, 0.85, 1.0))
# Soft warm panel overhead, slightly off-axis: the flat gold faces mirror
# it straight into the camera, so the letters read bright.
# Light-linked to the gold only, so the polished slab does not mirror it.
panel = area((-1.5, 1.0, 12), (math.radians(-5), math.radians(-7), 0), 14, 1800, (1.0, 0.92, 0.8))
panel.light_linking.receiver_collection = gold_parts

bpy.ops.object.camera_add(location=(0, 0, 20))
cam = bpy.context.object
cam.data.type = "ORTHO"
cam.data.ortho_scale = W
scene.camera = cam

scene.render.engine = "CYCLES"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.device = "CPU"
scene.render.resolution_x, scene.render.resolution_y = RES
scene.render.resolution_percentage = PERCENT
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("wrote", OUT)
