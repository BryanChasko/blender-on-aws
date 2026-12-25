"""procedural unique snowflakes for the blender on ec2 post.

usage:
    blender -b --factory-startup -P snowflakes.py -- --outdir /tmp/snowflakes

builds 6-fold symmetric flakes from tapered cuboids. arms match inside
one flake. seeds differ across flakes. renders top-down
orthographic stills, one per variant plus a 5-stage growth sequence of
seed 7. stills only, no animated webp, for builder center limits.
"""
import argparse
import math
import os
import random
import sys

import bpy


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--outdir", required=True)
    p.add_argument("--size", type=int, default=900)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def setup_scene(size):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    world = bpy.data.worlds["World"]
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.008, 0.02, 0.06, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    bpy.ops.object.camera_add(location=(0, 0, 8))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 5.2
    scene.camera = cam
    bpy.ops.object.light_add(type="SUN", location=(3, -2, 5))
    sun = bpy.context.active_object
    sun.data.energy = 3.0
    mat = bpy.data.materials.new("flake_ice")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.85, 0.93, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Metallic"].default_value = 0.1
    return mat


def bar(p0, p1, width, mat):
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    if length < 1e-6:
        return
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    bpy.ops.mesh.primitive_cube_add(location=(mx, my, 0))
    o = bpy.context.active_object
    o.scale = (length / 2, width, 0.03)
    o.rotation_euler = (0, 0, ang)
    o.data.materials.append(mat)


def polar(r, a):
    return (r * math.cos(a), r * math.sin(a))


def build_flake(seed, max_seg, mat):
    rng = random.Random(seed)
    arm_len = rng.uniform(1.7, 2.0)
    branch_ang = math.radians(rng.uniform(32, 58))
    branch_f = rng.uniform(0.45, 0.7)
    tip_f = rng.uniform(0.5, 0.75)
    n_seg = 6
    branch_segs = sorted(rng.sample([2, 3, 4, 5], k=3))
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.16, depth=0.06, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(mat)
    for k in range(6):
        base = math.radians(k * 60 + rng.uniform(-1.5, 1.5))
        radii = [0.14 + (arm_len - 0.14) * i / n_seg for i in range(n_seg + 1)]
        pts = [polar(r, base) for r in radii]
        for i in range(min(max_seg, n_seg)):
            w = 0.055 * (1 - 0.09 * i)
            bar(pts[i], pts[i + 1], w, mat)
            if (i + 1) in branch_segs and (i + 1) <= max_seg:
                for side in (1, -1):
                    ba = base + side * branch_ang
                    bl = (radii[i + 1] - radii[i]) * branch_f * 2.2
                    j0 = pts[i + 1]
                    j1 = (j0[0] + bl * math.cos(ba), j0[1] + bl * math.sin(ba))
                    bar(j0, j1, w * 0.7, mat)
                    t1 = (j1[0] + bl * tip_f * math.cos(ba - side * 0.25),
                          j1[1] + bl * tip_f * math.sin(ba - side * 0.25))
                    bar(j1, t1, w * 0.45, mat)
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = f"flake_{seed}_{max_seg}"
    return joined


def clear_flakes():
    bpy.ops.object.select_all(action="DESELECT")
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            o.select_set(True)
    bpy.ops.object.delete(use_global=False)


def main():
    a = args()
    os.makedirs(a.outdir, exist_ok=True)
    mat = setup_scene(a.size)
    scene = bpy.context.scene
    jobs = [(s, 6, f"flake-{i + 1:02d}-seed-{s}") for i, s in enumerate([11, 22, 33, 44, 55, 66])]
    jobs += [(7, st, f"growth-seed-7-stage-{n + 1:02d}") for n, st in enumerate([2, 3, 4, 5, 6])]
    for seed, max_seg, name in jobs:
        clear_flakes()
        build_flake(seed, max_seg, mat)
        scene.render.filepath = os.path.join(a.outdir, name + ".png")
        bpy.ops.render.render(write_still=True)
        print(f"rendered {name}")
    print(f"done: {len(jobs)} stills in {a.outdir}")


main()
