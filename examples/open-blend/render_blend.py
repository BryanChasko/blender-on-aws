"""open any .blend headless and render a turntable of the visible meshes.

    $BLENDER --enable-autoexec <file.blend> -P render_blend.py -- --out out/turn [--frames 24] [--size 720x720]
        [--engine eevee|cycles] [--collection NAME] [--simplify LEVELS]

made for production character files such as the blender studio character library (studio.blender.org/characters)
and the fuzzypixel short-film rigs in aws-samples/nimblestudio-demo-assets. those files ship rigs, not shots: there
is often no camera and no light, and rig ui scripts need --enable-autoexec to build their drivers.

the script frames the bounding box of every visible mesh, orbits a new camera around that bounding box once, and adds a three-point
light rig only when the file has no lights.
"""

import argparse
import math
import sys

import bpy
from mathutils import Vector


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--size", default="720x720")
    p.add_argument("--engine", choices=("eevee", "cycles"), default="eevee")
    p.add_argument("--collection", default="")
    p.add_argument("--simplify", type=int, default=-1, help="cap subdivision levels at render time")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


def visible_meshes(scene, collection):
    pool = bpy.data.collections[collection].all_objects if collection else scene.objects
    return [o for o in pool if o.type == "MESH" and o.visible_get() and not o.hide_render]


def bounds(objs):
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        ev = o.evaluated_get(deps)
        pts += [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def add_light(scene, name, energy, loc, size=2.0):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.size = energy, size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    c = o.constraints.new("TRACK_TO")
    c.target = scene.camera.parent
    c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    scene.collection.objects.link(o)


def main():
    a = args()
    scene = bpy.context.scene
    if a.simplify >= 0:
        # production rigs subdivide at render time; on a 16 gb instance that alone can exhaust memory.
        scene.render.use_simplify = True
        scene.render.simplify_subdivision_render = a.simplify
        scene.render.simplify_subdivision = min(scene.render.simplify_subdivision, a.simplify)
    objs = visible_meshes(scene, a.collection)
    if not objs:
        raise SystemExit("no visible meshes to frame")
    lo, hi = bounds(objs)
    center, size = (lo + hi) / 2, hi - lo
    radius = max(size.x, size.y, size.z) * 1.9

    pivot = bpy.data.objects.new("turn_pivot", None)
    pivot.location = center
    scene.collection.objects.link(pivot)
    cam = bpy.data.objects.new("turn_cam", bpy.data.cameras.new("turn_cam"))
    cam.data.lens = 50
    cam.data.clip_end = radius * 10
    cam.parent = pivot
    cam.location = (0.0, -radius, size.z * 0.08)
    track = cam.constraints.new("TRACK_TO")
    track.target = pivot
    track.track_axis, track.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    scene.collection.objects.link(cam)
    scene.camera = cam

    if not any(o.type == "LIGHT" and not o.hide_render for o in scene.objects):
        r = radius
        add_light(scene, "key", 60 * r * r, center + Vector((r * 0.8, -r * 0.9, r * 0.7)))
        add_light(scene, "fill", 20 * r * r, center + Vector((-r, -r * 0.6, r * 0.2)))
        add_light(scene, "rim", 40 * r * r, center + Vector((0.0, r, r * 0.8)))

    scene.frame_start, scene.frame_end, scene.frame_step = 1, a.frames, 1
    pivot.rotation_euler = (0.0, 0.0, 0.0)
    pivot.keyframe_insert("rotation_euler", index=2, frame=1)
    pivot.rotation_euler = (0.0, 0.0, math.tau * (a.frames - 1) / a.frames)
    pivot.keyframe_insert("rotation_euler", index=2, frame=a.frames)
    action = pivot.animation_data.action
    for fc in getattr(action, "fcurves", []) or []:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"

    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    if a.engine == "cycles":
        scene.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        optix = [d for d in prefs.devices if d.type == "OPTIX"]
        for d in prefs.devices:
            d.use = d in optix
        # a cpu instance has no optix device: render on the cpu instead of failing.
        scene.cycles.device = "GPU" if optix else "CPU"
        scene.cycles.samples = 64
    else:
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    w, h = (int(x) for x in a.size.split("x"))
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = a.out.rstrip("/") + "/f_"
    bpy.ops.render.render(animation=True)
    print(f"TURNTABLE file={bpy.data.filepath} meshes={len(objs)} frames={a.frames} engine={scene.render.engine}")


main()
