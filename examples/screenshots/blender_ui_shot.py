"""take real screenshots of the blender interface running on an ec2 instance with no monitor.

    mkdir -p fb && XVFB_FBDIR=$PWD/fb __GLX_VENDOR_LIBRARY_NAME=mesa \
      xvfb-run -a -s "-screen 0 1600x900x24 -fbdir $PWD/fb" blender --factory-startup --enable-autoexec <file.blend> \
        -P blender_ui_shot.py -- --out out/ui [--rig RIG-rain] [--spec rain-wave.json]
    for f in out/ui/*.xwd; do python3 xwd2png.py "$f" "${f%.xwd}.webp" && rm "$f"; done

the instance has no display, so xvfb provides a virtual one and the interface draws with mesa's software opengl.
__GLX_VENDOR_LIBRARY_NAME=mesa keeps the nvidia driver's glx library from claiming a display the nvidia driver cannot drive. that
is fine for a screenshot: the render step still goes through the a10g with cycles optix.

writes three xwd captures once the interface has drawn:
  viewport      the 3d viewport in material preview, the rig in pose mode, the sidebar open
  preferences   preferences > system: the cycles render devices blender found (optix and the a10g)
  render        a cycles render of the open file on the gpu, shown in the image editor
"""

import argparse
import json
import math
import os
import shutil
import sys

import bpy
from mathutils import Vector


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--rig", default="")
    p.add_argument("--spec", default="", help="a pose_loop.py spec: the spec props, base rotations and camera are used")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


A = args()
STEP = {"n": 0}


def biggest_area(kind=None):
    areas = list(bpy.context.window.screen.areas)
    if kind:
        areas = [x for x in areas if x.type == kind] or areas
    return max(areas, key=lambda x: x.width * x.height)


def shot(name):
    """copy the x screen as xvfb last drew the screen. blender's own screen.screenshot read back an all-black buffer under
    xvfb, and amazon linux 2023 packages neither xwd nor imagemagick, so xvfb is started with -fbdir and keeps the
    framebuffer in a file (Xvfb_screen0, xwd format). xwd2png.py turns the copies into images afterwards."""
    os.makedirs(A.out, exist_ok=True)
    win = bpy.context.window
    win.cursor_warp(win.width - 2, 2)  # xvfb draws the pointer into the framebuffer: park the pointer in a corner
    bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=3)
    src = os.path.join(os.environ["XVFB_FBDIR"], "Xvfb_screen0")
    dst = f"{A.out.rstrip('/')}/{name}.xwd"
    shutil.copyfile(src, dst)
    print(f"UI_SHOT {name} bytes={os.path.getsize(dst)}")


def apply_spec():
    """pose the rig from a pose_loop.py spec (no oscillation) so the screenshots never show the rest pose."""
    if not A.spec:
        return {}
    spec = json.load(open(A.spec))
    rig = bpy.data.objects[spec["rig"]]
    for bone, kv in spec.get("props", {}).items():
        for k, v in kv.items():
            rig.pose.bones[bone][k] = v
    for name, b in spec.get("bones", {}).items():
        pb = rig.pose.bones.get(name)
        if pb is not None:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = [math.radians(x) for x in b.get("rot", [0, 0, 0])]
    bpy.context.view_layer.update()
    return spec


SPEC = {}


def frame_rig():
    SPEC.update(apply_spec())
    area = biggest_area("VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    space = area.spaces.active
    space.shading.type = "MATERIAL"
    space.show_region_ui = True
    rig = bpy.data.objects.get(A.rig) if A.rig else None
    with bpy.context.temp_override(window=bpy.context.window, area=area, region=region):
        if rig is not None:
            for o in bpy.context.view_layer.objects:
                o.select_set(False)
            bpy.context.view_layer.objects.active = rig
            rig.select_set(True)
            bpy.ops.object.mode_set(mode="POSE")
        bpy.ops.view3d.view_axis(type="FRONT")
        bpy.ops.view3d.view_all(center=False)


def show_prefs():
    area = biggest_area("VIEW_3D")
    area.type = "PREFERENCES"
    bpy.context.preferences.active_section = "SYSTEM"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
        print(f"UI_DEVICE {d.type} {d.name} use={d.use}")


def render_and_show():
    area = biggest_area()
    area.type = "VIEW_3D"
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 32
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1280, 720, 50
    cam_spec = SPEC.get("camera", {})
    target = Vector(cam_spec.get("target", (0, 0, 1.0)))
    cam = bpy.data.objects.new("ui-shot-cam", bpy.data.cameras.new("ui-shot-cam"))
    cam.data.lens = cam_spec.get("lens", 50)
    cam.location = target + Vector(cam_spec.get("offset", (0, -4.0, 0.2)))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    if not any(o.type == "LIGHT" for o in scene.objects):
        key = bpy.data.objects.new("ui-shot-key", bpy.data.lights.new("ui-shot-key", "AREA"))
        key.data.energy, key.data.size = 400, 3
        key.location = target + Vector((1.6, -2.4, 1.6))
        key.rotation_euler = (target - key.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(key)
    bpy.ops.render.render()
    area.type = "IMAGE_EDITOR"
    area.spaces.active.image = bpy.data.images["Render Result"]


# (step, seconds to wait before the next one). material preview compiles the shaders in software opengl, which
# takes a while on a production rig, so the viewport gets the longest wait.
STEPS = [(frame_rig, 25.0), (lambda: shot("viewport"), 2.0), (show_prefs, 3.0), (lambda: shot("preferences"), 2.0),
         (render_and_show, 4.0), (lambda: shot("render"), 2.0)]


def tick():
    i = STEP["n"]
    if i >= len(STEPS):
        bpy.ops.wm.quit_blender()
        return None
    step, wait = STEPS[i]
    try:
        step()
    except Exception as e:  # keep going: one failed shot should not lose the others
        print(f"UI_SHOT_FAIL step={i} {e!r}")
    STEP["n"] = i + 1
    return wait


bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(tick, first_interval=6.0)
