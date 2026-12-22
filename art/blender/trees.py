"""Forest props: broadleaf trees, pines, autumn trees, boulders and bushes, rendered from the
units' camera (ELEVATION degrees up, the same key light) so they sit in the same world.

Each prop is one 256 px sprite in assets/terrain/, with its base (where it meets the ground) at
ANCHOR in the frame; forest.gd draws them anchored there, sorted top to bottom. A unit's radius r
draws as 0.5 Blender units, so with r = 9 px one Blender unit is 18 world px; a frame spans
ORTHO Blender units.

Canopies are clusters of lumpy leaf clumps (icospheres displaced by noise) with a leafy material
(Voronoi bump and colour variation), lit with ambient occlusion so they read as dense foliage.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/trees.py
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "assets", "terrain")
SIZE = 256
ORTHO = 5.2
LOOK_Z = 1.6  # the camera looks at this height above the base
# Where the base lands in the frame (fraction of width / height), for forest.gd.
ANCHOR = (0.5, 0.5 + LOOK_Z * math.cos(math.radians(C.ELEVATION)) / ORTHO)


def leaf_material(name, dark, light, scale=18.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.75
    bsdf.inputs["Specular"].default_value = 0.25
    coord = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = scale
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.5
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].color = (*light, 1)
    mix = nt.nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.6
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.8
    bump.inputs["Distance"].default_value = 0.06
    nt.links.new(coord.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], mix.inputs[0])
    nt.links.new(noise.outputs["Fac"], mix.inputs[2])
    nt.links.new(mix.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def bark_material(name, rgb):
    m = C.material(name, rgb, rough=0.9)
    nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 30.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def stone_material(name, dark, light):
    m = leaf_material(name, dark, light, scale=6.0)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    return m


_tex = None
_fine = None


def clump(mat, at, radius, lump=0.35, subdiv=4, squash=1.0, fine=1.0):
    """A lumpy ball of foliage (or rock): an icosphere pushed in and out by noise."""
    global _tex
    if _tex is None:
        _tex = bpy.data.textures.new("lumps", "CLOUDS")
        _tex.noise_scale = 0.45
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=radius, location=at)
    o = bpy.context.active_object
    o.scale = (1.0, 1.0, squash)
    d = o.modifiers.new("lumps", "DISPLACE")
    d.texture = _tex
    d.strength = radius * lump
    d.mid_level = 0.5
    d.texture_coords = "GLOBAL"
    global _fine
    if _fine is None:
        _fine = bpy.data.textures.new("leaf_clusters", "CLOUDS")
        _fine.noise_scale = 0.09
    f = o.modifiers.new("clusters", "DISPLACE")
    f.texture = _fine
    f.strength = radius * 0.12 * fine
    f.mid_level = 0.5
    f.texture_coords = "GLOBAL"
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def trunk(mat, top, radius, lean=(0.0, 0.0)):
    base = Vector((0, 0, -0.05))
    tip = Vector((lean[0], lean[1], top))
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=radius * 1.5, radius2=radius * 0.6,
                                    depth=(tip - base).length, location=(base + tip) / 2)
    o = bpy.context.active_object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (tip - base).to_track_quat("Z", "Y")
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    for k in range(3):  # roots flaring out
        a = k * 2.1 + random.uniform(-0.3, 0.3)
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=radius * 0.7, radius2=0.0, depth=radius * 4,
                                        location=(math.cos(a) * radius * 1.6, math.sin(a) * radius * 1.6, 0.05))
        r = bpy.context.active_object
        r.rotation_euler = (math.pi / 2 - 0.35, 0, a - math.pi / 2)
        r.data.materials.append(mat)


def broadleaf(rng, leaves, bark, height=3.6, spread=1.45):
    trunk(bark, height * 0.62, 0.13, (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1)))
    center = Vector((0, 0, height * 0.66))
    for _ in range(rng.randint(40, 50)):
        # Clumps fill a squashed dome: bigger in the middle, smaller and lower at the rim.
        a = rng.uniform(0, math.tau)
        d = math.sqrt(rng.uniform(0, 1))
        p = center + Vector((math.cos(a) * d * spread, math.sin(a) * d * spread,
                             rng.uniform(-0.35, 0.55) * (1.1 - d)))
        clump(leaves, p, rng.uniform(0.38, 0.62) * (1.15 - 0.45 * d), lump=0.45)


def pine(rng, needles, bark, height=4.4):
    trunk(bark, height * 0.9, 0.11)
    tiers = 6
    for i in range(tiers):
        t = i / (tiers - 1)
        z = height * (0.28 + 0.66 * t)
        r = 1.25 * (1.0 - t) + 0.2
        for k in range(7 if t < 0.8 else 3):
            a = k * math.tau / 7 + rng.uniform(-0.4, 0.4) + i
            p = Vector((math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, z))
            clump(needles, p, r * 0.55, lump=0.5, squash=0.55)
    clump(needles, (0, 0, height * 1.0), 0.22, lump=0.4, squash=1.6)


def boulder(rng, rock, moss, size):
    for _ in range(rng.randint(1, 3)):
        p = Vector((rng.uniform(-0.3, 0.3) * size, rng.uniform(-0.3, 0.3) * size, size * 0.25))
        clump(rock, p, size * rng.uniform(0.45, 0.7), lump=0.55, subdiv=4, squash=rng.uniform(0.55, 0.8))
    if moss is not None:
        clump(moss, (0, 0, size * 0.55), size * 0.32, lump=0.6, squash=0.35)


def bush(rng, leaves):
    for _ in range(rng.randint(6, 9)):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0, 0.45)
        clump(leaves, (math.cos(a) * d, math.sin(a) * d, rng.uniform(0.2, 0.45)), rng.uniform(0.25, 0.4), lump=0.5)


def clear_props():
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            mesh = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.meshes.remove(mesh)


def render(name):
    path = os.path.join(OUT, name + ".png")
    C._render(path, SIZE)
    print("rendered", name)


def main():
    C.reset_scene()
    C.setup_stage(look_at=(0.0, 0.0, LOOK_Z), ortho_scale=ORTHO)
    ev = bpy.context.scene.eevee
    ev.gtao_distance = 1.2   # dark gaps between leaf clumps
    ev.gtao_factor = 1.6
    os.makedirs(OUT, exist_ok=True)
    bark = bark_material("bark", (0.04, 0.022, 0.01))
    pine_bark = bark_material("pine_bark", (0.05, 0.02, 0.008))
    greens = [
        leaf_material("leaf_a", (0.006, 0.025, 0.003), (0.075, 0.19, 0.022)),
        leaf_material("leaf_b", (0.008, 0.028, 0.004), (0.10, 0.21, 0.03)),
        leaf_material("leaf_c", (0.005, 0.020, 0.004), (0.06, 0.16, 0.025)),
    ]
    needles = leaf_material("needles", (0.003, 0.014, 0.007), (0.025, 0.085, 0.035), scale=30.0)
    autumn = [
        leaf_material("autumn_a", (0.06, 0.012, 0.002), (0.50, 0.14, 0.012)),
        leaf_material("autumn_b", (0.06, 0.025, 0.002), (0.48, 0.26, 0.02)),
    ]
    rock = stone_material("rock", (0.025, 0.025, 0.022), (0.11, 0.105, 0.09))
    moss = leaf_material("moss", (0.008, 0.025, 0.003), (0.06, 0.14, 0.015), scale=40.0)

    props = []
    for i in range(6):
        props.append((f"tree_{i + 1}", lambda r, i=i: broadleaf(r, greens[i % 3], bark, r.uniform(3.3, 3.9), r.uniform(1.3, 1.55))))
    for i in range(2):
        props.append((f"pine_{i + 1}", lambda r: pine(r, needles, pine_bark, r.uniform(4.0, 4.6))))
    for i in range(2):
        props.append((f"autumn_{i + 1}", lambda r, i=i: broadleaf(r, autumn[i], bark, r.uniform(3.3, 3.8), 1.4)))
    for i in range(3):
        props.append((f"rock_{i + 1}", lambda r, i=i: boulder(r, rock, moss if i != 1 else None, 0.8 + 0.25 * i)))
    for i in range(2):
        props.append((f"bush_{i + 1}", lambda r, i=i: bush(r, greens[i])))

    for k, (name, build) in enumerate(props):
        clear_props()
        build(random.Random(500 + k))
        render(name)
    print("ANCHOR", ANCHOR, "ORTHO", ORTHO)
    print("DONE")


main()
