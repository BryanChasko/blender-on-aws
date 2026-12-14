"""animate a production rig through its own fk controls and render a seamless loop, headless.

    $BLENDER --enable-autoexec <file.blend> -P pose_loop.py -- --spec spec.json --out out/frames
        [--frames 48] [--still 1,13,25] [--size 640x800] [--samples 64] [--engine cycles|eevee]

spec.json:
    {
      "rig": "RIG-rain",
      "props": {"Properties_IKFK": {"ik_arm_left": 0.0, "ik_arm_right": 0.0}},
      "bones": {
        "FK-Upperarm.L": {"rot": [0, 0, -70]},
        "FK-Forearm.R": {"rot": [0, 0, 40], "osc": [[2, 18, 0.0]]}
      },
      "camera": {"target": [0, 0, 1.0], "offset": [0.0, -3.2, 0.25], "lens": 70},
      "world": {"transparent": true, "strength": 1.0, "rotation_deg": 0},
      "shadow_catcher": true
    }

"rot" is the base local euler rotation in degrees. every "osc" entry is [axis, amplitude_deg, phase_turns]:
the bone swings sin(2*pi*(t/frames + phase)) on that axis, so frame 1 and frame frames+1 match and the loop
has no seam. two cycles per loop: give a phase entry with a fourth value, [axis, amp, phase, cycles].
"""

import argparse
import json
import math
import sys

import bpy
from mathutils import Euler, Vector


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--frames", type=int, default=48)
    p.add_argument("--still", default="")
    p.add_argument("--size", default="640x800")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--engine", choices=("cycles", "eevee"), default="cycles")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


def set_props(rig, props):
    for bone, kv in props.items():
        pb = rig.pose.bones.get(bone)
        if pb is None:
            print(f"POSE_WARN no props bone {bone}")
            continue
        for k, v in kv.items():
            pb[k] = v


def key_bones(rig, bones, frames):
    for name, spec in bones.items():
        pb = rig.pose.bones.get(name)
        if pb is None:
            print(f"POSE_WARN no bone {name}")
            continue
        pb.rotation_mode = "XYZ"
        base = [math.radians(v) for v in spec.get("rot", [0, 0, 0])]
        osc = spec.get("osc", [])
        loc = spec.get("loc")
        step = 2 if osc else frames
        for f in range(1, frames + 2, step):
            r = list(base)
            for o in osc:
                axis, amp, phase = int(o[0]), math.radians(o[1]), float(o[2])
                cycles = float(o[3]) if len(o) > 3 else 1.0
                r[axis] += amp * math.sin(2 * math.pi * (cycles * (f - 1) / frames + phase))
            pb.rotation_euler = Euler(r, "XYZ")
            pb.keyframe_insert("rotation_euler", frame=f)
            if loc:
                pb.location = Vector(loc)
                pb.keyframe_insert("location", frame=f)


def visible_bounds(scene):
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in scene.objects:
        if o.type == "MESH" and o.visible_get() and not o.hide_render:
            ev = o.evaluated_get(deps)
            pts += [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))


def setup_camera(scene, spec):
    if spec.get("use_file_camera") and scene.camera:
        cam = scene.camera
        if "lens" in spec:
            cam.data.lens = spec["lens"]
        if "offset" in spec:
            cam.location = Vector(spec["offset"])
        return cam
    data = bpy.data.cameras.new("loop_cam")
    data.lens = spec.get("lens", 60)
    cam = bpy.data.objects.new("loop_cam", data)
    scene.collection.objects.link(cam)
    target = Vector(spec.get("target", [0, 0, 1]))
    cam.location = target + Vector(spec.get("offset", [0, -3, 0.2]))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def setup_world(scene, spec):
    scene.render.film_transparent = bool(spec.get("transparent", False))
    w = scene.world
    if w is None:
        w = bpy.data.worlds.new("loop_world")
        scene.world = w
    if w.node_tree:
        for n in w.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBackground" and "strength" in spec:
                n.inputs[1].default_value = spec["strength"]
            if n.bl_idname == "ShaderNodeMapping" and "rotation_deg" in spec:
                n.inputs["Rotation"].default_value[2] = math.radians(spec["rotation_deg"])
        if "rotation_deg" in spec and not any(n.bl_idname == "ShaderNodeMapping" for n in w.node_tree.nodes):
            env = next((n for n in w.node_tree.nodes if n.bl_idname == "ShaderNodeTexEnvironment"), None)
            if env is not None:
                tc = w.node_tree.nodes.new("ShaderNodeTexCoord")
                mp = w.node_tree.nodes.new("ShaderNodeMapping")
                mp.inputs["Rotation"].default_value[2] = math.radians(spec["rotation_deg"])
                w.node_tree.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
                w.node_tree.links.new(mp.outputs["Vector"], env.inputs["Vector"])


def show_environment(w):
    """lookdev worlds often hide the hdri from camera rays. wire the hdri straight to the output instead."""
    nt = w.node_tree
    env = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeTexEnvironment"), None)
    out = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputWorld" and n.is_active_output), None)
    if env is None or out is None:
        return
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    vis = getattr(w, "cycles_visibility", None)
    if vis is not None:
        for k in ("camera", "diffuse", "glossy", "transmission", "scatter"):
            if hasattr(vis, k):
                setattr(vis, k, True)
    if hasattr(w, "visible_camera"):
        w.visible_camera = True
    return bg


def ground_projection(scene, env_image, height, rotation_deg, z, radius=30.0):
    """a floor disc that shows the hdri ground as seen from the capture point, so feet stand on the photographed
    ground. lookup direction = normalize(position - capture point), rotated like the world."""
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=radius, fill_type="NGON", location=(0, 0, z))
    disc = bpy.context.active_object
    disc.name = "hdri_ground"
    mat = bpy.data.materials.new("hdri_ground")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.0, 0.0, z + height)
    norm = nt.nodes.new("ShaderNodeVectorMath")
    norm.operation = "NORMALIZE"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[2] = math.radians(rotation_deg)
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = env_image
    emit = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(geo.outputs["Position"], sub.inputs[0])
    nt.links.new(sub.outputs[0], norm.inputs[0])
    nt.links.new(norm.outputs[0], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs[0], out.inputs["Surface"])
    disc.data.materials.append(mat)
    return disc


def add_lights(scene, spec, center, radius):
    for name, (energy, offset) in spec.items():
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.size = energy, radius
        o = bpy.data.objects.new(name, d)
        o.location = center + Vector(offset)
        o.rotation_euler = (center - o.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(o)


def add_shadow_catcher(scene, z):
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, z))
    plane = bpy.context.active_object
    plane.name = "shadow_catcher"
    plane.is_shadow_catcher = True
    return plane


def main():
    a = args()
    spec = json.load(open(a.spec))
    scene = bpy.context.scene
    rig = bpy.data.objects[spec["rig"]]
    if rig.animation_data:
        rig.animation_data.action = None
    set_props(rig, spec.get("props", {}))
    key_bones(rig, spec.get("bones", {}), a.frames)
    scene.frame_start, scene.frame_end, scene.frame_step = 1, a.frames, 1
    scene.frame_set(1)

    lo, hi = visible_bounds(scene)
    setup_camera(scene, spec.get("camera", {}))
    setup_world(scene, spec.get("world", {}))
    if spec.get("lights"):
        add_lights(scene, spec["lights"], (lo + hi) / 2, max(hi - lo))
    if spec.get("shadow_catcher"):
        add_shadow_catcher(scene, spec.get("floor_z", lo.z))

    if spec.get("world", {}).get("show_env"):
        bg = show_environment(scene.world)
        if bg is not None and "strength" in spec["world"]:
            bg.inputs[1].default_value = spec["world"]["strength"]
    plate = spec.get("plate")
    if plate:
        env_node = next(n for n in scene.world.node_tree.nodes if n.bl_idname == "ShaderNodeTexEnvironment")
        disc = ground_projection(scene, env_node.image, plate["capture_height"], spec["world"].get("rotation_deg", 0), lo.z)
        if plate.get("pass") == "background":
            for o in scene.objects:
                if o.type == "MESH" and o is not disc:
                    o.hide_render = True
        else:
            disc.is_shadow_catcher = True
            scene.render.film_transparent = True
    if spec.get("panorama"):
        cam = scene.camera
        cam.data.type = "PANO"
        cam.data.panorama_type = "EQUIRECTANGULAR"
        cam.location = Vector(spec["panorama"])
        cam.rotation_euler = (math.radians(90), 0, 0)

    w, h = (int(x) for x in a.size.split("x"))
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    if a.engine == "cycles":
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
    else:
        engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if scene.render.film_transparent else "RGB"

    frames = [int(x) for x in a.still.split(",")] if a.still else list(range(1, a.frames + 1))
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = f"{a.out.rstrip('/')}/f_{f:04d}.png"
        bpy.ops.render.render(write_still=True)
    print(f"POSE_LOOP rig={rig.name} frames={len(frames)} engine={scene.render.engine} floor_z={lo.z:.3f} top_z={hi.z:.3f}")


main()
