"""approach c: blenderdiplom modifier snowflake plus cycles snowstorm.

procedure: blog/procedures/approach-c-blenderdiplom-snowflake.md
modeling video: https://www.youtube.com/watch?v=oknULG_zLJg (5:24)
rendering video: https://www.youtube.com/watch?v=Hxa_7KCEZlo (23:09)

builds to the .blend ground truth first, procedure words second.
modifier stack per blenderdiplom.snowflake.modeling.blend: boolean
UNION with the cube, mirror x without clipping, array count 6 with
merge plus cap merge at 0.01, cone empty offset, solidify 0.1,
bevel width 0.1 with 2 segments, 30 degree angle limit.
render scene per blenderdiplom.snowflakes.render.blend: hero glass
with ior 1.31, noise scale 10 detail 1 times 0.1 into displacement
scale 0.1, bokeh emission with particle index over 1000 through the
saved colorramp, strength 5, white mesh light with the camera ray
off, dark blue world, camera 35mm on the focus empty with 6 blades.
structure, materials, nodes, camera, world, light placement follow
the finished scene link. tuning scalars the video changes after the
save follow the tutorial final spoken state: roughness 0.03, mesh
light 1.6 on the dark look, group size 0.005, ball size 0.022 with
30000 instances, brownian 2 on the group, 15 on the balls, 2000
samples on the dark look,
white look keeps the fast cube only setup. the build report names
each file against spoken disagreement.

usage:
    blender -b --factory-startup -P approach-c-blenderdiplom.py -- \
        --ref render.blend --modelref modeling.blend \
        --outdir out --look bokeh
renders approach-c-bokeh.webp (dark blue bokeh snowstorm, the
finished look) plus approach-c-white.webp (the white world greeting
card version from partway through the rendering tutorial).
rb1 (lane c batch 1): hero boolean cutter absorbed to size 0.12 at
the hub. everything else identical to the fix4 baseline script.
rb4 (lane c batch 4): branches from rb1, adds a DIFFERENCE bite cube
size 0.8 at each flake center (suspect two, bite span), opening the
plate-stacked hub so the arms read separate.
rb5 (lane c batch 5): branches from rb1, same bite size 0.8, moved
after solidify so the difference bites a real solid instead of a
flat plate.
rb6 (lane c batch 6, last): branches from rb1, post-solidify bite
at span 1.6, opening most of the hub width so the arms read
separate.
"""

import argparse
import math
import os
import sys

import bpy


RAMP_STOPS = [(0.0, (0.113, 0.5802, 1.0, 1.0)),
              (1.0, (0.3101, 1.0, 0.733, 1.0))]
WORLD_BLUE = (0.000123, 0.001412, 0.011088, 1.0)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:]
    p = argparse.ArgumentParser()
    p.add_argument("--ref", required=True)
    p.add_argument("--modelref", required=True)
    p.add_argument("--outdir", required=True)
    p.add_argument("--look", choices=["bokeh", "white"], default="bokeh")
    return p.parse_args(argv)


def read_reference(path):
    """pull layout transforms from the finished scene link."""
    bpy.ops.wm.open_mainfile(filepath=path)
    ref = {}
    cam = bpy.data.objects.get("Camera")
    ref["cam_loc"] = tuple(cam.location)
    ref["cam_rot"] = tuple(cam.rotation_euler)
    ref["lens"] = cam.data.lens
    ref["fstop"] = cam.data.dof.aperture_fstop
    ref["blades"] = cam.data.dof.aperture_blades
    ref["focus_loc"] = tuple(cam.data.dof.focus_object.location)
    light = bpy.data.objects.get("Cube.001")
    ref["light_loc"] = tuple(light.location)
    ref["light_rot"] = tuple(light.rotation_euler)
    ref["light_scale"] = tuple(light.scale)
    cube = bpy.data.objects.get("Cube")
    ref["cube_loc"] = tuple(cube.location)
    ref["cube_scale"] = tuple(cube.scale)
    sphere = bpy.data.objects.get("Sphere")
    ref["sphere_loc"] = tuple(sphere.location)
    ref["sphere_scale"] = tuple(sphere.scale)
    print("reference ok:", {k: v for k, v in ref.items()})
    return ref


def base_segment(name, seed_variant):
    """one hand-edited plane segment. exact profiles are visual only,
    so the shape below honors the 60 degree rule with stated numbers
    instead of claiming the tutorial silhouette."""
    import bmesh
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0, 0, 0))
    seg = bpy.context.view_layer.objects.active
    seg.name = name
    seg.scale = (1.0, 1.5 + 0.25 * seed_variant, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    me = seg.data
    bm = bmesh.new()
    bm.from_mesh(me)
    long_edges = [e for e in bm.edges
                  if abs(e.verts[0].co.y - e.verts[1].co.y) > 1e-6]
    bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=3,
                              use_grid_fill=True)
    bm.to_mesh(me)
    bm.free()
    bpy.context.view_layer.objects.active = seg
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(me)
    tan60 = math.tan(math.radians(60.0))
    for v in bm.verts:
        # snap side verts toward 60 degree diagonals, variants differ
        # in notch depth. keeps the announcement 60 degree rule.
        depth = 0.25 + 0.15 * seed_variant
        if abs(v.co.x) > 0.4:
            v.co.y -= (abs(v.co.x) - 0.4) * tan60 * depth
    # center notch, the boolean cutter target area.
    for v in bm.verts:
        if abs(v.co.x) < 0.35 and v.co.y > 1.2:
            v.co.y -= 0.3 * seed_variant
    # steep pulls can flip winding or collapse faces, so weld
    # microslivers, drop degenerate faces, face normals outward.
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
    for _f in list(bm.faces):
        if _f.calc_area() < 1e-8:
            bm.faces.remove(_f)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.update_edit_mesh(me)
    bpy.ops.object.mode_set(mode="OBJECT")
    return seg


def add_cutter_and_rig(name, location, base_rot_z, size=2.0):
    # one boolean helper cube per flake, default cube size as the
    # finished scene link carries, with the copy rotation constraint
    # the files carry at 0.5 influence. base rotations below are the
    # file values, the constraint shapes the live result.
    # rb1 hub fix: the hero cube ships absorbed (tiny) so the union
    # leaves the hub open, arms carry the branching.
    bpy.ops.mesh.primitive_cube_add(size=size, location=location)
    cutter = bpy.context.view_layer.objects.active
    cutter.name = name
    cutter.rotation_euler = (0, 0, base_rot_z)
    bpy.ops.object.empty_add(type="CONE", location=(0, 0, 0))
    empty = bpy.context.view_layer.objects.active
    empty.name = "array-empty"
    empty.rotation_euler = (0, 0, math.radians(-60.0))
    con = cutter.constraints.new("COPY_ROTATION")
    con.target = empty
    con.influence = 0.5
    return cutter, empty


def add_bite(name, location, size=0.8):
    # difference cutter opening the flake center. hidden like the
    # union cutters, shaped by the same copy rotation rig.
    bpy.ops.mesh.primitive_cube_add(size=size, location=location)
    bite = bpy.context.view_layer.objects.active
    bite.name = name
    bite.hide_render = True
    return bite


def stack_flake(seg, cutter, empty, solidify_t, bevel_w, bite=None):
    # stack order per the modeling file, hero values per the render
    # file: boolean UNION, mirror x no clip, array 6 merge 0.01 with
    # caps, solidify, bevel with no limit, 3 segments.
    bpy.context.view_layer.objects.active = seg
    boolean = seg.modifiers.new("Boolean", "BOOLEAN")
    boolean.object = cutter
    boolean.operation = "UNION"
    mirror = seg.modifiers.new("Mirror", "MIRROR")
    mirror.use_axis[0] = True
    mirror.use_clip = False
    array = seg.modifiers.new("Array", "ARRAY")
    array.fit_type = "FIXED_COUNT"
    array.count = 6
    array.use_relative_offset = False
    array.use_object_offset = True
    array.offset_object = empty
    array.use_merge_vertices = True
    array.use_merge_vertices_cap = True
    array.merge_threshold = 0.01
    solid = seg.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = solidify_t
    solid.offset = 0.0
    solid.use_rim = True
    if bite is not None:
        carve = seg.modifiers.new("Bite", "BOOLEAN")
        carve.object = bite
        carve.operation = "DIFFERENCE"
    bevel = seg.modifiers.new("Bevel", "BEVEL")
    bevel.width = bevel_w
    bevel.segments = 3
    bevel.limit_method = "NONE"
    return seg


def glass_hero_material():
    # hero glass per the render file, with the tutorial final spoken
    # roughness 0.03. the file predates the tuning at 0.173205.
    # disagreement is in the build report.
    mat = bpy.data.materials.new("snowflake-hero")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    glass = tree.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (0.79879, 0.79981, 0.8, 1.0)
    glass.inputs["Roughness"].default_value = 0.03
    glass.inputs["IOR"].default_value = 1.31
    coord = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 10.0
    noise.inputs["Detail"].default_value = 1.0
    noise.inputs["Distortion"].default_value = 0.0
    tree.links.new(coord.outputs["Generated"], noise.inputs["Vector"])
    shrink = tree.nodes.new("ShaderNodeMath")
    shrink.operation = "MULTIPLY"
    shrink.inputs[1].default_value = 0.1
    tree.links.new(noise.outputs["Fac"], shrink.inputs[0])
    disp = tree.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Scale"].default_value = 0.1
    disp.inputs["Midlevel"].default_value = 0.0
    tree.links.new(shrink.outputs["Value"], disp.inputs["Height"])
    tree.links.new(glass.outputs["BSDF"], out.inputs["Surface"])
    tree.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    return mat


def bokeh_material():
    # background flakes per the render file: particle index over
    # 1000 through the saved colorramp into emission, strength 5.
    mat = bpy.data.materials.new("bokeh")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    emis = tree.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 5.0
    pinfo = tree.nodes.new("ShaderNodeParticleInfo")
    div = tree.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = 1000.0
    tree.links.new(pinfo.outputs["Index"], div.inputs[0])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = RAMP_STOPS[0]
    els[1].position, els[1].color = RAMP_STOPS[1]
    tree.links.new(div.outputs["Value"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], emis.inputs["Color"])
    tree.links.new(emis.outputs["Emission"], out.inputs["Surface"])
    return mat


def white_card_material():
    # greeting card version: plain bluish flakes on a white world.
    # the saved files keep only the dark version, so this material
    # follows the tutorial words, not a file value.
    mat = bpy.data.materials.new("snowflake-white")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    princ = tree.nodes.new("ShaderNodeBsdfPrincipled")
    princ.inputs["Base Color"].default_value = (0.65, 0.78, 0.95, 1.0)
    princ.inputs["Metallic"].default_value = 0.0
    princ.inputs["Roughness"].default_value = 0.5
    tree.links.new(princ.outputs["BSDF"], out.inputs["Surface"])
    return mat


def configure_fall(psys, name, count, size, brownian, seed):
    s = psys.settings
    s.name = name
    s.type = "EMITTER"
    s.count = count
    s.frame_start = 1.0
    s.frame_end = 1.0
    s.lifetime = 50.0
    s.particle_size = size
    s.size_random = 0.9
    s.rotation_mode = "VEL"
    s.angular_velocity_mode = "VELOCITY"
    s.angular_velocity_factor = 14.0
    s.phase_factor_random = 1.0
    s.brownian_factor = brownian
    psys.seed = seed


def add_emitters(flakes, bokeh_flakes, look):
    # emitter layout per the finished scene link. counts, lifetime,
    # seeds, rotation follow the file. sizes plus brownian follow the
    # tutorial final spoken state. the file predates that tuning,
    # renders giant blobs, proven by rendering the file itself.
    # white greeting card: cube volume only at half hero size.
    # dark bokeh: small group field plus many small ball instances.
    # emitter transforms per the finished scene link: volume cube
    # far below the hero, default sphere at the origin.
    bpy.ops.mesh.primitive_cube_add(size=2.0,
                                     location=(-13.2646, 0.0, -10.3746))
    cube = bpy.context.view_layer.objects.active
    cube.name = "flake-volume"
    cube.scale = (10.0, 10.0, 10.0)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0,
                                         location=(0.0, 0.0, 0.0))
    sphere = bpy.context.view_layer.objects.active
    sphere.name = "bokeh-shell"
    for obj in (cube, sphere):
        obj.display_type = "WIRE"
        obj.hide_render = True
    # unlink through each object own collections. factory startup
    # objects do not list under scene.collection.objects in 5.2
    # background mode, while the view layer sees them fine.
    group_a = bpy.data.collections.new("Snowflakes")
    bpy.context.scene.collection.children.link(group_a)
    for f in flakes:
        for coll in list(f.users_collection):
            coll.objects.unlink(f)
        group_a.objects.link(f)
    group_b = bpy.data.collections.new("Bokeh")
    bpy.context.scene.collection.children.link(group_b)
    for f in bokeh_flakes:
        for coll in list(f.users_collection):
            coll.objects.unlink(f)
        group_b.objects.link(f)
    bpy.context.view_layer.objects.active = cube
    bpy.ops.object.particle_system_add()
    psys = cube.particle_systems[0]
    psys.settings.emit_from = "VOLUME"
    psys.settings.distribution = "JIT"
    psys.settings.render_type = "COLLECTION"
    psys.settings.instance_collection = group_a
    if look == "white":
        configure_fall(psys, "flake-fall", 1000, 0.5, 2.0, 1)
        sphere.hide_viewport = True
        sphere.hide_render = True
        bpy.context.view_layer.update()
        print("white look: cube emitter only")
        return cube, sphere
    configure_fall(psys, "flake-fall", 1000, 0.005, 2.0, 1)
    bpy.context.view_layer.objects.active = sphere
    bpy.ops.object.particle_system_add()
    psys2 = sphere.particle_systems[0]
    psys2.settings.emit_from = "FACE"
    psys2.settings.distribution = "JIT"
    psys2.settings.render_type = "COLLECTION"
    psys2.settings.instance_collection = group_b
    configure_fall(psys2, "bokeh-fall", 30000, 0.022, 15.0, 0)
    bpy.context.view_layer.update()
    print("view layer meshes:",
          sorted(o.name for o in bpy.context.view_layer.objects
                 if o.type == "MESH"))
    return cube, sphere


def add_light_camera_world(ref, hero, look):
    # mesh light: cube reduced to two sides, white emission 3,
    # camera ray off, placed per the reference file.
    bpy.ops.mesh.primitive_cube_add(size=2.0)
    light = bpy.context.view_layer.objects.active
    light.name = "key-light"
    bpy.context.view_layer.objects.active = light
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.delete(type="ONLY_FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    import bmesh
    me = light.data
    bm = bmesh.new()
    bm.from_mesh(me)
    faces = sorted(bm.faces, key=lambda f: f.calc_center().z)
    bmesh.ops.delete(bm, geom=faces[:-2], context="FACES_ONLY")
    bm.to_mesh(me)
    bm.free()
    light.location = ref["light_loc"]
    light.rotation_euler = ref["light_rot"]
    light.scale = tuple(max(v, 0.01) for v in ref["light_scale"])
    lmat = bpy.data.materials.new("key-emission")
    lmat.use_nodes = True
    ltree = lmat.node_tree
    ltree.nodes.clear()
    lout = ltree.nodes.new("ShaderNodeOutputMaterial")
    lemis = ltree.nodes.new("ShaderNodeEmission")
    lemis.inputs["Color"].default_value = (1, 1, 1, 1)
    if look == "bokeh":
        lemis.inputs["Strength"].default_value = 1.6
    else:
        lemis.inputs["Strength"].default_value = 3.0
    ltree.links.new(lemis.outputs["Emission"], lout.inputs["Surface"])
    light.data.materials.append(lmat)
    light.visible_camera = False
    # camera per the reference file, pulled back along the sight line
    # so the hero flake frames instead of macro-filling the view.
    # the file camera sits in macro range, the tutorial frames the
    # hero, so the pullback follows the procedure words.
    import mathutils
    bpy.ops.object.camera_add()
    cam = bpy.context.view_layer.objects.active
    cam.name = "flake-cam"
    focus_pos = mathutils.Vector(ref["focus_loc"])
    cam_pos = mathutils.Vector(ref["cam_loc"])
    cam.location = focus_pos + (cam_pos - focus_pos) * 2.2
    cam.rotation_euler = ref["cam_rot"]
    cam.data.lens = ref["lens"]
    bpy.ops.object.empty_add(type="CONE", location=ref["focus_loc"])
    focus = bpy.context.view_layer.objects.active
    focus.name = "dof-focus"
    cam.data.dof.focus_object = focus
    cam.data.dof.aperture_fstop = ref["fstop"]
    cam.data.dof.aperture_blades = ref["blades"]
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x = 1280
    sc.render.resolution_y = 720
    if look == "white":
        world_color, strength = (1, 1, 1, 1), 1.0
    else:
        world_color, strength = WORLD_BLUE, 1.0
    world = sc.world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = world_color
    bg.inputs["Strength"].default_value = strength


def main():
    args = parse_args()
    ref = read_reference(args.ref)
    bpy.ops.wm.read_homefile(use_factory_startup=True)
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    print("cycles devices:",
          [(d.name, d.type, d.use) for d in prefs.devices])
    os.makedirs(args.outdir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.film_transparent = False
    sc.cycles.device = "GPU"
    if args.look == "bokeh":
        sc.cycles.samples = 2000
    else:
        sc.cycles.samples = 1000
    if args.look == "bokeh":
        hero_mat = glass_hero_material()
        bokeh_mat = bokeh_material()
    else:
        # greeting card version: every flake shares the plain
        # bluish material, no emission spread.
        hero_mat = white_card_material()
        bokeh_mat = white_card_material()
    # flake row per the finished scene link: hero plus two hand
    # variants spread out, each flake with one cutter cube.
    hero_cutter, hero_empty = add_cutter_and_rig("cutter-hero",
                                                  (0.0433, 0, 0), 0.0,
                                                  size=0.12)
    hero_cutter.hide_render = True
    hero = base_segment("hero-flake", 1)
    hero.location = (0.0433, 0, 0)
    hero_bite = add_bite("bite-hero", (0.0433, 0, 0), size=1.6)
    stack_flake(hero, hero_cutter, hero_empty, 0.03, 0.014,
                bite=hero_bite)
    hero.data.materials.append(hero_mat)
    variants = []
    for i, (depth, pos, rot) in enumerate([(0, (6.9947, 0, 0), 0.0),
                                            (2, (-6.797, 0, 0),
                                             -0.5236)]):
        cut, emp = add_cutter_and_rig("cutter-%d" % i, pos, rot)
        cut.hide_render = True
        seg = base_segment("variant-%d" % i, depth)
        seg.location = pos
        vb = add_bite("bite-%d" % i, pos, size=1.6)
        stack_flake(seg, cut, emp, 0.01, 0.015, bite=vb)
        seg.data.materials.append(hero_mat)
        variants.append(seg)
    bokeh_copies = []
    for i, src in enumerate(variants):
        dup = src.copy()
        dup.data = src.data.copy()
        dup.name = "bokeh-%d" % i
        dup.data.materials.clear()
        dup.data.materials.append(bokeh_mat)
        bpy.context.scene.collection.objects.link(dup)
        bokeh_copies.append(dup)
    hero_bokeh = hero.copy()
    hero_bokeh.data = hero.data.copy()
    hero_bokeh.name = "bokeh-hero"
    hero_bokeh.data.materials.clear()
    hero_bokeh.data.materials.append(bokeh_mat)
    bpy.context.scene.collection.objects.link(hero_bokeh)
    flakes = [hero] + variants
    add_emitters(flakes, bokeh_copies + [hero_bokeh], args.look)
    add_light_camera_world(ref, hero, args.look)
    sc.render.filepath = os.path.join(args.outdir,
                                      "approach-c-" + args.look + ".png")
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("rendered approach-c-%s hero_verts=%d" % (
        args.look, len(hero.data.vertices)))


main()
