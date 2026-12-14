"""render an amazon sumerian host playing one of the host animation clips, headless.

    $BLENDER -P render_host.py -- --rig fiona/fiona.gltf --anim stand_idle.glb --out out/frames \
        [--frames 48] [--step 2] [--size 540x720]

the rigs, the clips come from aws-samples/amazon-sumerian-hosts (branch mainline2.0), under
packages/demos-babylon/src/character-assets/. every host in a bucket (adult_female, adult_male) shares one
skeleton, so any clip from that bucket plays on any host in that bucket.
"""

import argparse
import math
import sys

import bpy
from mathutils import Vector


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--rig", required=True)
    p.add_argument("--anim", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--frames", type=int, default=48)
    p.add_argument("--step", type=int, default=2)
    p.add_argument("--size", default="540x720")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


def empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def import_gltf(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def main():
    a = args()
    scene = empty_scene()

    host = import_gltf(a.rig)
    arm = next(o for o in host if o.type == "ARMATURE")
    actions_before = set(bpy.data.actions)
    clip = import_gltf(a.anim)
    actions = [x for x in bpy.data.actions if x not in actions_before]
    if not actions:
        raise SystemExit(f"no animation in {a.anim}")
    # the longest action in the clip file is the body motion; the short ones are pose layers.
    action = max(actions, key=lambda x: x.frame_range[1] - x.frame_range[0])
    for o in clip:
        bpy.data.objects.remove(o, do_unlink=True)

    ad = arm.animation_data or arm.animation_data_create()
    ad.action = action
    if hasattr(ad, "action_slot") and getattr(action, "slots", None):
        ad.action_slot = action.slots[0]
    start = int(action.frame_range[0])
    scene.frame_start = start
    scene.frame_end = min(int(action.frame_range[1]), start + a.frames - 1)
    scene.frame_step = a.step

    # frame the upper body from the front. gltf forward is +z, which blender imports as -y.
    meshes = [o for o in host if o.type == "MESH"]
    corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    top = max(c.z for c in corners)
    target = Vector((0.0, 0.0, top * 0.78))
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = target + Vector((0.0, -2.6, 0.05))
    cam.rotation_euler = (math.radians(89), 0.0, 0.0)
    scene.camera = cam

    key = bpy.data.lights.new("key", "AREA")
    key.energy = 400
    key.size = 2.0
    key_obj = bpy.data.objects.new("key", key)
    key_obj.location = (1.2, -2.0, top + 0.4)
    key_obj.rotation_euler = (math.radians(55), 0.0, math.radians(30))
    scene.collection.objects.link(key_obj)

    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.11, 0.13, 0.19, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    scene.world = world

    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    w, h = (int(x) for x in a.size.split("x"))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = a.out.rstrip("/") + "/f_"
    bpy.ops.render.render(animation=True)
    print(f"HOST_RENDER action={action.name} frames={scene.frame_start}-{scene.frame_end} step={a.step}")


main()
