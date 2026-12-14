"""play an amazon sumerian host gesture the way the hosts engine does, and render the result on a transparent background.

    $BLENDER -P render_gesture.py -- --rig fiona/fiona.gltf --idle stand_idle.glb --gestures gesture.glb \
        --gesture wave --out out/frames [--size 640x800] [--step 2] [--samples 64]

the hosts engine plays gestures on an additive layer over the idle: each gesture frame is applied as the change
from the gesture's own first frame. playing a gesture clip raw on the bind pose leaves every bone the clip does not
move in the rig's rest pose, which looks broken. this script bakes idle + (gesture - gesture[0]) into one action,
then renders with cycles on the gpu, a shadow catcher and a transparent film.
"""

import argparse
import math
import sys

import bpy
from mathutils import Quaternion, Vector


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--rig", required=True)
    p.add_argument("--idle", required=True)
    p.add_argument("--gestures", required=True)
    p.add_argument("--gesture", default="wave")
    p.add_argument("--out", required=True)
    p.add_argument("--size", default="640x800")
    p.add_argument("--step", type=int, default=2)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--still", default="")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


def import_gltf(path):
    before_o, before_a = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before_o], [a for a in bpy.data.actions if a not in before_a]


def fcurves(action):
    """flat fcurve list for both legacy and slotted (layered) actions."""
    if getattr(action, "layers", None):
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    out += list(bag.fcurves)
        if out:
            return out
    return list(getattr(action, "fcurves", []))


def sampler(action):
    curves = {}
    for fc in fcurves(action):
        if not fc.data_path.startswith('pose.bones["'):
            continue
        bone = fc.data_path.split('"')[1]
        prop = fc.data_path.rsplit(".", 1)[1]
        curves.setdefault(bone, {}).setdefault(prop, {})[fc.array_index] = fc

    def at(bone, prop, frame, n):
        chans = curves.get(bone, {}).get(prop)
        if not chans:
            return None
        default = (1.0, 0.0, 0.0, 0.0) if prop == "rotation_quaternion" else (1.0, 1.0, 1.0) if prop == "scale" else (0.0, 0.0, 0.0)
        return [chans[i].evaluate(frame) if i in chans else default[i] for i in range(n)]

    return curves, at


def main():
    a = args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30

    host, _ = import_gltf(a.rig)
    arm = next(o for o in host if o.type == "ARMATURE")
    idle_objs, idle_actions = import_gltf(a.idle)
    gest_objs, gest_actions = import_gltf(a.gestures)
    idle = max(idle_actions, key=lambda x: x.frame_range[1] - x.frame_range[0])
    gest = next((x for x in gest_actions if x.name == a.gesture), None)
    if gest is None:
        raise SystemExit(f"no gesture {a.gesture}; have {[x.name for x in gest_actions]}")
    for o in idle_objs + gest_objs:
        bpy.data.objects.remove(o, do_unlink=True)

    idle_curves, idle_at = sampler(idle)
    gest_curves, gest_at = sampler(gest)
    i0, i1 = idle.frame_range
    g0, g1 = gest.frame_range
    idle_len = max(1.0, i1 - i0)

    baked = bpy.data.actions.new(f"{a.gesture}_over_idle")
    arm.animation_data_create()
    arm.animation_data.action = baked
    frames = list(range(int(g0), int(g1) + 1, a.step))
    for out_f, f in enumerate(frames, start=1):
        fi = i0 + ((f - g0) % idle_len)
        for pb in arm.pose.bones:
            name = pb.name
            if name not in idle_curves and name not in gest_curves:
                continue
            pb.rotation_mode = "QUATERNION"
            base_q = idle_at(name, "rotation_quaternion", fi, 4)
            base_l = idle_at(name, "location", fi, 3)
            q = Quaternion(base_q) if base_q else pb.rotation_quaternion.copy()
            l = Vector(base_l) if base_l else pb.location.copy()
            gq, gq0 = gest_at(name, "rotation_quaternion", f, 4), gest_at(name, "rotation_quaternion", g0, 4)
            if gq and gq0:
                q = q @ (Quaternion(gq0).inverted() @ Quaternion(gq))
            gl, gl0 = gest_at(name, "location", f, 3), gest_at(name, "location", g0, 3)
            if gl and gl0:
                l = l + (Vector(gl) - Vector(gl0))
            pb.rotation_quaternion = q
            pb.location = l
            pb.keyframe_insert("rotation_quaternion", frame=out_f)
            pb.keyframe_insert("location", frame=out_f)
    scene.frame_start, scene.frame_end = 1, len(frames)

    meshes = [o for o in host if o.type == "MESH"]
    corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    top = max(c.z for c in corners)
    target = Vector((0.0, 0.0, top * 0.52))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 50
    scene.collection.objects.link(cam)
    cam.location = target + Vector((0.6, -3.7, 0.1))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    for name, energy, off, size in (("key", 420, (1.6, -2.0, 1.2), 2.0), ("fill", 140, (-2.2, -1.5, 0.3), 2.5), ("rim", 360, (-0.6, 2.2, 1.6), 1.5)):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.size = energy, size
        o = bpy.data.objects.new(name, d)
        o.location = target + Vector(off)
        o.rotation_euler = (target - o.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(o)
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.84, 0.9, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    scene.world = world

    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, min(c.z for c in corners)))
    bpy.context.active_object.is_shadow_catcher = True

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
    w, h = (int(x) for x in a.size.split("x"))
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    todo = [int(x) for x in a.still.split(",")] if a.still else range(1, len(frames) + 1)
    for f in todo:
        scene.frame_set(f)
        scene.render.filepath = f"{a.out.rstrip('/')}/f_{f:04d}.png"
        bpy.ops.render.render(write_still=True)
    print(f"GESTURE {a.gesture} over {idle.name}: {len(frames)} frames from {g0:.0f}-{g1:.0f} step {a.step}, idle {i0:.0f}-{i1:.0f}")


main()
