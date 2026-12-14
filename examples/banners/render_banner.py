"""render a readme section banner in blender: extruded lowercase title plus a small procedural emblem, on a
transparent film, with the emblem easing back and forth in a seamless loop.

    $BLENDER -P render_banner.py -- --title "the opinion" --emblem gpu --out out/opinion [--frames 24] [--size 1200x200]

emblems: gpu, cloud, monitor, braces, stack, suzanne, bulb, key. colors read on github light and dark themes:
aws orange text with a charcoal bevel, and mid-grey emblem metal.
"""

import argparse
import math
import sys

import bpy
from mathutils import Vector

ORANGE = (1.0, 0.32, 0.0, 1.0)
CHARCOAL = (0.012, 0.016, 0.022, 1.0)
METAL = (0.42, 0.46, 0.52, 1.0)
TEAL = (0.0, 0.45, 0.42, 1.0)


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--title", required=True)
    p.add_argument("--emblem", default="gpu")
    p.add_argument("--out", required=True)
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--size", default="1200x200")
    p.add_argument("--samples", type=int, default=48)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


def bounds(scene, frames):
    """world-space bounding box around every visible mesh and text, over four points of the loop."""
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for f in (1, 1 + frames // 4, 1 + frames // 2, 1 + 3 * frames // 4):
        scene.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        for o in scene.objects:
            if o.type in ("MESH", "FONT", "META", "CURVE"):
                ev = o.evaluated_get(deps)
                for c in ev.bound_box:
                    v = ev.matrix_world @ Vector(c)
                    lo, hi = Vector(map(min, lo, v)), Vector(map(max, hi, v))
    return lo, hi


def mat(name, color, metallic=0.0, rough=0.35, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = color
        b.inputs["Emission Strength"].default_value = emit
    return m


def link(obj, *materials):
    for m in materials:
        obj.data.materials.append(m)
    return obj


def cube(loc, scale, m, bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.scale = scale
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments = bevel, 3
    return link(o, m)


def cyl(loc, r, depth, m, rot=(math.radians(90), 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=48)
    return link(bpy.context.active_object, m)


def emblem(kind, mats):
    root = bpy.data.objects.new("emblem", None)
    bpy.context.scene.collection.objects.link(root)
    parts = []
    metal, orange, dark, teal = mats
    if kind == "gpu":
        parts += [cube((0, 0, 0), (1.1, 0.12, 0.5), metal)]
        for x in (-0.5, 0.5):
            parts += [cyl((x, -0.14, 0), 0.36, 0.06, dark), cyl((x, -0.17, 0), 0.1, 0.05, orange)]
        parts += [cube((0, 0.0, -0.58), (0.8, 0.06, 0.08), orange, 0.01)]
    elif kind == "cloud":
        mb = bpy.data.metaballs.new("cloud")
        mb.resolution = 0.05
        o = bpy.data.objects.new("cloud", mb)
        bpy.context.scene.collection.objects.link(o)
        for loc, r in (((-0.55, 0, -0.1), 0.42), ((0, 0, 0.12), 0.55), ((0.55, 0, -0.08), 0.42), ((0.2, 0, -0.2), 0.4), ((-0.2, 0, -0.22), 0.4)):
            e = mb.elements.new()
            e.co, e.radius = loc, r
        mb.materials.append(metal)
        parts += [o]
    elif kind == "monitor":
        parts += [cube((0, 0, 0.15), (1.0, 0.06, 0.6), dark), cube((0, -0.07, 0.15), (0.9, 0.01, 0.5), teal, 0.005),
                  cube((0, 0, -0.55), (0.08, 0.05, 0.15), metal), cube((0, 0, -0.7), (0.4, 0.15, 0.03), metal)]
    elif kind == "braces":
        bpy.ops.object.text_add(location=(0, 0, -0.35), rotation=(math.radians(90), 0, 0))
        t = bpy.context.active_object
        t.data.body = "{ }"
        t.data.extrude, t.data.size, t.data.align_x = 0.08, 1.2, "CENTER"
        parts += [link(t, teal)]
    elif kind == "stack":
        for i, m in enumerate((metal, teal, orange)):
            parts += [cube((0, 0, -0.45 + i * 0.38), (0.75 - i * 0.12, 0.45 - i * 0.07, 0.15), m)]
    elif kind == "suzanne":
        bpy.ops.mesh.primitive_monkey_add(size=1.2, rotation=(0, 0, math.radians(180)))
        o = bpy.context.active_object
        o.modifiers.new("smooth", "SUBSURF").levels = 2
        bpy.ops.object.shade_smooth()
        parts += [link(o, orange)]
    elif kind == "bulb":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.45, location=(0, 0, 0.15))
        bpy.ops.object.shade_smooth()
        parts += [link(bpy.context.active_object, mat("glow", (1.0, 0.75, 0.2, 1.0), emit=2.0)),
                  cyl((0, 0, -0.4), 0.2, 0.3, metal, rot=(0, 0, 0))]
    elif kind == "key":
        parts += [cyl((-0.45, 0, 0), 0.32, 0.1, orange), cyl((-0.45, -0.01, 0), 0.14, 0.12, dark),
                  cube((0.35, 0, 0), (0.55, 0.05, 0.07), orange, 0.01), cube((0.75, 0, -0.14), (0.05, 0.05, 0.1), orange, 0.01),
                  cube((0.55, 0, -0.12), (0.05, 0.05, 0.08), orange, 0.01)]
    for p in parts:
        p.parent = root
    return root


def main():
    a = args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mats = (mat("metal", METAL, metallic=0.9, rough=0.3), mat("orange", ORANGE, rough=0.35),
            mat("dark", CHARCOAL, rough=0.5), mat("teal", TEAL, rough=0.4))

    bpy.ops.object.text_add(location=(-2.3, 0, -0.3), rotation=(math.radians(90), 0, 0))
    t = bpy.context.active_object
    t.data.body = a.title
    t.data.extrude, t.data.bevel_depth, t.data.bevel_resolution = 0.06, 0.012, 3
    t.data.size = 0.9
    link(t, mats[1])
    bpy.context.view_layer.update()
    if t.dimensions.x > 6.2:
        f = 6.2 / t.dimensions.x
        t.scale = (f, f, f)
        t.location.z = -0.3 * f

    root = emblem(a.emblem, mats)
    root.location = (-3.4, 0, 0)
    root.scale = (0.75, 0.75, 0.75)
    frames = a.frames
    for f in range(1, frames + 2):
        ph = 2 * math.pi * (f - 1) / frames
        root.rotation_euler = (math.radians(6) * math.sin(ph), 0, math.radians(18) * math.sin(ph))
        root.location.z = 0.06 * math.sin(ph)
        root.keyframe_insert("rotation_euler", frame=f)
        root.keyframe_insert("location", frame=f)

    # frame what was built: the emblem's full swing plus the title, with a margin. the image keeps the height from
    # --size and takes its width from the content, so nothing clips and no half of the banner sits empty.
    lo, hi = bounds(scene, frames)
    w_px, h_px = (int(x) for x in a.size.split("x"))
    span_x, span_z = (hi.x - lo.x) * 1.08, (hi.z - lo.z) * 1.35
    w_px = min(w_px, int(round(h_px * span_x / span_z / 2)) * 2)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(span_x, span_z * w_px / h_px)
    cam.location = ((lo.x + hi.x) / 2, -10, (lo.z + hi.z) / 2)
    cam.rotation_euler = (math.radians(90), 0, 0)
    scene.collection.objects.link(cam)
    scene.camera = cam
    for name, e, loc in (("key", 900, (-3, -5, 4)), ("fill", 300, (5, -4, -1)), ("rim", 600, (0, 4, 3))):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.size = e, 5
        o = bpy.data.objects.new(name, d)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(o)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.55, 0.62, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    scene.world = world

    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    optix = [d for d in prefs.devices if d.type == "OPTIX"]
    for d in prefs.devices:
        d.use = d in optix
    scene.cycles.device = "GPU" if optix else "CPU"
    scene.cycles.samples = a.samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = w_px, h_px
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.frame_start, scene.frame_end = 1, frames
    scene.render.filepath = a.out.rstrip("/") + "/f_"
    bpy.ops.render.render(animation=True)
    print(f"BANNER {a.title!r} emblem={a.emblem} frames={frames}")


main()
