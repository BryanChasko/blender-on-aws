"""seeded snowflakes, scripted form of the hand-modeled flow.

usage:
    blender -b --factory-startup -P snowflakes.py -- --outdir out --size 900 --look all

one half arm gets modeled from seed values, mirrored across the arm
axis, rotated into six copies, merged by distance, thickened, finished
with bevel plus auto smooth plus weighted normal. the arm build plus
the finish follow the hand-modeling tutorial. exposed seed plus stage
inputs follow the generator tutorial, which exposes points count, seed
pattern, rotation in the modifier. top look: flat plate, ortho camera,
principled icy blue, no emission. glow look: perspective camera, sun
plus area fill, emission mixed over principled. stills only, no animated webp.
"""
import argparse
import math
import os
import random
import sys

import bpy


def args():
    p = argparse.ArgumentParser()
    p.add_argument('--outdir', required=True)
    p.add_argument('--size', type=int, default=900)
    p.add_argument('--look', choices=('top', 'glow', 'all'), default='all')
    return p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


def base_world():
    world = bpy.data.worlds['World']
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.008, 0.02, 0.06, 1.0)
    bg.inputs['Strength'].default_value = 1.0


def base_lights():
    bpy.ops.object.light_add(type='SUN', location=(5, -2, 4))
    sun = bpy.context.active_object
    sun.data.energy = 4.0
    bpy.ops.object.light_add(type='AREA', location=(-5, 4, 5))
    fill = bpy.context.active_object
    fill.data.energy = 150.0
    fill.data.size = 4.0


def top_camera():
    bpy.ops.object.camera_add(location=(0.0, 0.0, 8.0))
    cam = bpy.context.active_object
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 5.2
    cam.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.scene.camera = cam


def glow_camera():
    bpy.ops.object.camera_add(location=(2.8, -3.4, 6.8))
    cam = bpy.context.active_object
    cam.data.type = 'PERSP'
    cam.data.lens = 50.0
    from mathutils import Vector
    d = Vector((0.0, 0.0, 0.0)) - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam


def top_material():
    mat = bpy.data.materials.new('flake_top')
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes['Material Output']
    bsdf = nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (0.62, 0.83, 1.0, 1.0)
    bsdf.inputs['Metallic'].default_value = 0.85
    bsdf.inputs['Roughness'].default_value = 0.3
    noise = nodes.new(type='ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 4.0
    noise.inputs['Detail'].default_value = 2.0
    links.new(noise.outputs['Fac'], bsdf.inputs['Roughness'])
    links.new(bsdf.outputs[0], out.inputs[0])
    return mat


def glow_material():
    mat = bpy.data.materials.new('flake_glow')
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes['Material Output']
    bsdf = nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (0.62, 0.83, 1.0, 1.0)
    bsdf.inputs['Metallic'].default_value = 0.65
    bsdf.inputs['Roughness'].default_value = 0.32
    noise = nodes.new(type='ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 4.0
    noise.inputs['Detail'].default_value = 2.0
    links.new(noise.outputs['Fac'], bsdf.inputs['Roughness'])
    emis = nodes.new(type='ShaderNodeEmission')
    emis.inputs['Color'].default_value = (0.62, 0.83, 1.0, 1.0)
    emis.inputs['Strength'].default_value = 1.25
    mix = nodes.new(type='ShaderNodeMixShader')
    mix.inputs['Fac'].default_value = 0.22
    links.new(bsdf.outputs[0], mix.inputs[1])
    links.new(emis.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs[0])
    return mat


def setup_scene(size, look):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    base_world()
    if look == 'top':
        top_camera()
    else:
        glow_camera()
    base_lights()
    if look == 'top':
        return top_material()
    return glow_material()


class Outline:
    """flat flake outline, verts deduped so copies merge by distance."""

    def __init__(self):
        self.key = {}
        self.verts = []
        self.faces = []

    def pt(self, x, y):
        k = (round(x, 4), round(y, 4))
        i = self.key.get(k)
        if i is None:
            i = len(self.verts)
            self.key[k] = i
            self.verts.append((x, y, 0.0))
        return i

    def quad(self, a, b, c, d):
        self.faces.append((a, b, c, d))

    def strip(self, spine, widths):
        """ribbon along spine points, mirrored across the arm axis."""
        top, bot = [], []
        for (x, y), w in zip(spine, widths):
            top.append(self.pt(x, y + w))
            bot.append(self.pt(x, y - w))
        for i in range(len(spine) - 1):
            self.quad(top[i], top[i + 1], bot[i + 1], bot[i])

    def arm(self, length, segs, branch_segs, branch_ang, branch_f):
        """one arm along +x: tapered stem plus two-segment side twigs."""
        radii = [0.10 + (length - 0.10) * i / segs for i in range(segs + 1)]
        widths = [0.060 * (1 - 0.12 * i) for i in range(segs + 1)]
        spine = [(r, 0.0) for r in radii]
        self.strip(spine, widths)
        for i in branch_segs:
            if i > segs:
                continue
            bx, bw = radii[i], widths[i] * 0.68
            for side in (1, -1):
                ba = side * branch_ang
                dx, dy = math.cos(ba), math.sin(ba)
                seg = bw / math.sin(math.radians(28)) + 0.10
                p0 = (bx, 0.0)
                p1 = (bx + seg * dx * branch_f, seg * dy * branch_f)
                p2 = (p1[0] + seg * 0.7 * dx * branch_f, p1[1] + seg * 0.7 * dy * branch_f)
                self.strip([p0, p1, p2], [bw, bw * 0.6, bw * 0.3])


def build_flake(seed, max_seg, mat):
    rng = random.Random(seed)
    out = Outline()
    ring = [(0.18 * math.cos(math.radians(60 * j)),
             0.18 * math.sin(math.radians(60 * j))) for j in range(6)]
    out.faces.append(tuple(out.pt(x, y) for x, y in ring))
    arm_len = rng.uniform(1.6, 2.1)
    branch_ang = math.radians(rng.uniform(30, 60))
    branch_f = rng.uniform(0.5, 0.9)
    branch_segs = sorted(rng.sample([2, 3, 4, 5], k=rng.randint(2, 4)))
    for k in range(6):
        rot = math.radians(60 * k + rng.uniform(-0.8, 0.8))
        arm = Outline()
        arm.arm(arm_len, max_seg, [s for s in branch_segs if s <= max_seg],
                branch_ang, branch_f)
        ca, sa = math.cos(rot), math.sin(rot)
        remap = {}
        for (x, y, z) in arm.verts:
            remap[(round(x, 4), round(y, 4))] = out.pt(x * ca - y * sa, x * sa + y * ca)
        for f in arm.faces:
            pts = [arm.verts[i][:2] for i in f]
            out.faces.append(tuple(
                remap[(round(x, 4), round(y, 4))] for x, y in pts))
    mesh = bpy.data.meshes.new(f'flake_{seed}_{max_seg}')
    mesh.from_pydata(out.verts, [], out.faces)
    mesh.update()
    o = bpy.data.objects.new(f'flake_{seed}_{max_seg}', mesh)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    sol = o.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness = 0.055
    sol.offset = 0.0
    bev = o.modifiers.new('edge', 'BEVEL')
    bev.width = 0.014
    bev.segments = 2
    bpy.ops.object.shade_smooth()
    bpy.ops.object.shade_auto_smooth()
    wn = o.modifiers.new('weightnorm', 'WEIGHTED_NORMAL')
    wn.weight = 50
    return o


def clear_flakes():
    bpy.ops.object.select_all(action='DESELECT')
    for o in list(bpy.data.objects):
        if o.type == 'MESH':
            o.select_set(True)
    bpy.ops.object.delete(use_global=False)


def render_group(outdir, look, jobs, mat):
    scene = bpy.context.scene
    for seed, max_seg, name in jobs:
        clear_flakes()
        flake = build_flake(seed, max_seg, mat)
        scene.render.filepath = os.path.join(outdir, name + '.png')
        bpy.ops.render.render(write_still=True)
        print(f'rendered {name} verts={len(flake.data.vertices)}')
    return len(jobs)


def main():
    a = args()
    os.makedirs(a.outdir, exist_ok=True)
    seeds = [11, 22, 33, 44, 55, 66]
    top_jobs = [(s, 6, f'flake-top-{i + 1:02d}-seed-{s}') for i, s in enumerate(seeds)]
    top_jobs += [(7, st, f'growth-top-seed-7-stage-{n + 1:02d}') for n, st in enumerate([2, 3, 4, 5, 6])]
    glow_jobs = [(s, 6, f'flake-glow-{i + 1:02d}-seed-{s}') for i, s in enumerate(seeds)]
    total = 0
    if a.look in ('top', 'all'):
        mat = setup_scene(a.size, 'top')
        total += render_group(a.outdir, 'top', top_jobs, mat)
    if a.look in ('glow', 'all'):
        mat = setup_scene(a.size, 'glow')
        total += render_group(a.outdir, 'glow', glow_jobs, mat)
    print(f'done: {total} stills in {a.outdir}')


main()
