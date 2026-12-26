"""Shared helpers for building units in Blender and rendering them to sprite sheets.

A unit script builds its model with the part helpers below (facing +X, Z up, standing on
Z = 0), then calls render_unit(). Each sheet holds DIRECTIONS frames in a COLS-wide grid,
read left to right, top to bottom. Frame i faces Godot angle i * TAU / DIRECTIONS
(0 = right, increasing clockwise on screen), so the frame for a facing vector is
    i = wrapi(roundi(facing.angle() / TAU * DIRECTIONS), 0, DIRECTIONS)

Every unit gets three sheets, so one render serves every player:
  <name>.png        the colour render; team-coloured parts are rendered light grey
  <name>_team.png   only the team-coloured parts (the colour render, faded out elsewhere)
  <name>_flash.png  a white silhouette, for the hit flash
The game draws <name>.png, then <name>_team.png modulated by the team colour on top.
"""
import bpy
import bmesh
import math
import time
import os
import numpy as np
from mathutils import Euler, Matrix, Vector

DIRECTIONS = 16
COLS = 4
FRAME = 128          # pixels per frame in the sheets
# Big units are drawn larger on screen than a 128 px frame, so they're rendered finer:
# `-- --frame 256` (the unit's type then needs "frame_px": 256 in unit_types.gd).
import sys as _sys
if "--frame" in _sys.argv:
    FRAME = int(_sys.argv[_sys.argv.index("--frame") + 1])
ELEVATION = 55.0     # camera angle above the ground, in degrees
TEAM_GREY = (0.62, 0.62, 0.62)

_team_materials = set()


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _team_materials.clear()


# ---------------------------------------------------------------- materials

def material(name, rgb, metal=0.0, rough=0.5, emit=0.0, team=False):
    """A Principled material. team=True marks it as team-coloured (rendered grey + masked)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*(TEAM_GREY if team else rgb), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit > 0.0:
        b.inputs["Emission" if "Emission" in b.inputs else "Emission Color"].default_value = (*rgb, 1)  # (renamed in Blender 4)
        b.inputs["Emission Strength"].default_value = emit
    if team:
        _team_materials.add(m.name)
    return m


def _flat(name, value):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    nodes.clear()
    e = nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (value, value, value, 1)
    out = nodes.new("ShaderNodeOutputMaterial")
    m.node_tree.links.new(e.outputs[0], out.inputs[0])
    return m


# ---------------------------------------------------------------- parts

class Builder:
    """Creates parts parented to one root empty, so the whole unit turns together."""

    def __init__(self, name):
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.tumble = bpy.data.objects.new(name + "_tumble", None)  # the whole figure, for falling over (people.topple)
        bpy.context.scene.collection.objects.link(self.tumble)
        self.tumble.parent = self.root
        self.tumble["at"] = (0.0, 0.0, 0.0)
        self.ground = bpy.data.objects.new(name + "_ground", None)  # what has left its hands: it falls its own way
        bpy.context.scene.collection.objects.link(self.ground)
        self.ground.parent = self.root
        self.ground["at"] = (0.0, 0.0, 0.0)
        self.parts = []
        self._parent = self.tumble
        self._parent_at = Vector()
        self._group = None      # list collecting parts made inside `with b.rebuild(...)`
        self._groups = {}
        self.mask = None        # (white, black) while rendering the team mask, else None

    def rebuild(self, key):
        """Deletes the parts last made under this key, then collects the parts made inside the
        `with` block under it. Lets a pose function rebuild arms and weapons for every frame."""
        builder = self

        class _Rebuild:
            def __enter__(self):
                for o in builder._groups.get(key, []):
                    builder.parts.remove(o)
                    mesh = o.data
                    bpy.data.objects.remove(o, do_unlink=True)
                    bpy.data.meshes.remove(mesh)
                builder._groups[key] = []
                self.saved = builder._group
                builder._group = builder._groups[key]

            def __exit__(self, *exc):
                builder._group = self.saved
        return _Rebuild()

    def pivot(self, name, at, parent=None):
        """A joint at world point `at` (built unrotated), optionally inside another pivot. Parts made
        inside `with b.under(pivot):` turn with it; turn it with pivot.rotation_euler."""
        e = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(e)
        e.parent = parent or self.tumble
        base = Vector(parent["at"]) if parent is not None else Vector()
        e.location = Vector(at) - base
        e["at"] = tuple(at)
        return e

    def under(self, pivot):
        builder = self

        class _Under:
            def __enter__(self):
                self.saved = (builder._parent, builder._parent_at)
                builder._parent = pivot
                builder._parent_at = Vector(pivot["at"])

            def __exit__(self, *exc):
                builder._parent, builder._parent_at = self.saved
        return _Under()

    def scale_group(self, key, about, k):
        """Scales the parts made under `key` about a point (they must hang straight off the figure)."""
        about = Vector(about)
        for o in self._groups[key]:
            o.location = about + (o.location - about) * k
            o.scale = o.scale * k

    def _finish(self, o, mat, bevel=0.0, smooth=True):
        if tuple(o.scale) != (1.0, 1.0, 1.0) or o.matrix_basis.to_quaternion().angle > 0.0:
            bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        if self.mask is not None:  # made during the mask pass: use the mask's flat materials
            mat = self.mask[0] if mat.name in _team_materials else self.mask[1]
        o.data.materials.append(mat)
        if smooth:
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
            if hasattr(o.data, "use_auto_smooth"):
                o.data.use_auto_smooth = True
                o.data.auto_smooth_angle = math.radians(35)
            else:  # Blender 4.1 and later
                o.data.set_sharp_from_angle(angle=math.radians(35))
        if bevel > 0.0:
            mod = o.modifiers.new("bevel", "BEVEL")
            mod.width = bevel
            mod.segments = 3
            mod.limit_method = "ANGLE"
            mod.harden_normals = True
        o.parent = self._parent
        o.matrix_parent_inverse = Matrix.Translation(self._parent_at).inverted()
        self.parts.append(o)
        if self._group is not None:
            self._group.append(o)
        return o

    def _shape(self, make, at, turn):
        """A part from a bmesh, already turned and scaled. The same shapes bpy.ops makes, without its going over the
        whole scene for each one: figures that are rebuilt for every pose have hundreds."""
        bm = bmesh.new()
        make(bm)
        bmesh.ops.transform(bm, matrix=turn, verts=bm.verts)
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("part", me)
        o.location = at
        bpy.context.scene.collection.objects.link(o)
        return o

    def box(self, mat, center, dims, bevel=0.03, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=rot)
        o = bpy.context.active_object
        o.scale = dims
        return self._finish(o, mat, bevel)

    def blob(self, mat, center, radii, rot=(0, 0, 0)):
        ball = bpy.data.meshes.get("ball")
        if ball is None:                                     # one, copied for each
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1)
            ball = bpy.data.meshes.new("ball")
            bm.to_mesh(ball)
            bm.free()
        me = ball.copy()
        me.transform(Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*radii, 1.0)))
        o = bpy.data.objects.new("part", me)
        o.location = center
        bpy.context.scene.collection.objects.link(o)
        return self._finish(o, mat)

    def rod(self, mat, a, b, radius, verts=16, bevel=0.0):
        """A cylinder from point a to point b."""
        a, b = Vector(a), Vector(b)
        bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=(b - a).length, vertices=verts,
                                            location=(a + b) / 2)
        o = bpy.context.active_object
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
        return self._finish(o, mat, bevel)

    def cone(self, mat, base, tip, radius, verts=12, radius2=0.0, smooth=False):
        """A cone from a circular base at `base` to `tip`; radius2 > 0 cuts it off flat there."""
        a, b = Vector(base), Vector(tip)
        o = self._shape(lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=radius, radius2=radius2, depth=(b - a).length),
                        (a + b) / 2, (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4())
        return self._finish(o, mat, smooth=smooth)

    def ring(self, mat, center, major, minor, axis="X"):
        rot = {"X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0), "Z": (0, 0, 0)}[axis]
        bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=24,
                                         minor_segments=8, location=center, rotation=rot)
        return self._finish(bpy.context.active_object, mat)


# ---------------------------------------------------------------- scene and rendering

def setup_stage(look_at=(0, 0, 0.9), ortho_scale=3.2):
    scene = bpy.context.scene
    lights = (
        ("key", 3.5, (math.radians(45), 0, math.radians(-40))),   # upper left, in front
        ("fill", 1.2, (math.radians(65), 0, math.radians(150))),
        ("rim", 2.5, (math.radians(-60), 0, math.radians(20))),   # from behind, outlines the top
    )
    for name, energy, rot in lights:
        data = bpy.data.lights.new(name, "SUN")
        data.energy = energy
        data.angle = math.radians(8)
        o = bpy.data.objects.new(name, data)
        o.rotation_euler = rot
        scene.collection.objects.link(o)
    scene.world = bpy.data.worlds.new("world")
    scene.world.color = (0.22, 0.23, 0.26)
    if bpy.app.version >= (5, 0, 0):  # worlds are always made of nodes now
        nt = scene.world.node_tree
        bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None) or nt.nodes.new("ShaderNodeBackground")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None) or nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(bg.outputs[0], out.inputs[0])
        bg.inputs["Color"].default_value = (0.22, 0.23, 0.26, 1)
        bg.inputs["Strength"].default_value = 1.0

    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = ortho_scale
    c = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(c)
    e = math.radians(ELEVATION)
    c.location = Vector(look_at) + Vector((0, -math.cos(e), math.sin(e))) * 20.0
    c.rotation_euler = (math.pi / 2 - e, 0, 0)
    scene.camera = c

    r = scene.render
    engines = [e.identifier for e in r.bl_rna.properties["engine"].enum_items]
    r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    r.film_transparent = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    ev = scene.eevee
    for key, value in (("use_gtao", True), ("gtao_distance", 0.4), ("use_soft_shadows", True), ("shadow_cascade_size", "2048")):
        if hasattr(ev, key):  # (Blender 4.2 and later do without these)
            setattr(ev, key, value)
    ev.taa_render_samples = 32


def _render(path, size):
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def _load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1]  # top row first


def _save(px, path):
    h, w = px.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(px[::-1]).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    for wait in (0.5, 1.0, 2.0, 4.0, 0.0):      # Windows can hold a file for a moment after something has read it
        try:
            img.save()
            break
        except RuntimeError:
            if not wait:
                raise
            time.sleep(wait)
    bpy.data.images.remove(img)


def _mask_mode(builder, on, saved):
    if on:
        white, black = _flat("mask_white", 1.0), _flat("mask_black", 0.0)
        builder.mask = (white, black)
        for o in builder.parts:
            saved[o.name] = list(o.data.materials)
            for i, m in enumerate(o.data.materials):
                o.data.materials[i] = white if m.name in _team_materials else black
    else:
        builder.mask = None
        for o in builder.parts:
            if o.name in saved:  # parts rebuilt during the mask pass get rebuilt again by the next pose
                for i, m in enumerate(saved[o.name]):
                    o.data.materials[i] = m
        saved.clear()


def tint(color, mask, team):
    """The same blend the game shader uses: multiply the grey armour by the team colour."""
    out = color.copy()
    m = mask[..., :1]
    out[..., :3] = color[..., :3] * (1 - m) + np.clip(color[..., :3] * np.array(team) * 1.3, 0, 1) * m
    return out


def render_unit(builder, name, out_dir, preview_dir, tmp_dir, preview_frames=(14, 2, 6)):
    """Renders the colour and mask sheets, plus a large tinted preview for checking the model."""
    for d in (out_dir, preview_dir, tmp_dir):
        os.makedirs(d, exist_ok=True)
    rows = math.ceil(DIRECTIONS / COLS)
    sheets = {}
    saved = {}
    for mode in ("color", "mask"):
        _mask_mode(builder, mode == "mask", saved)
        sheet = np.zeros((rows * FRAME, COLS * FRAME, 4), dtype=np.float32)
        for i in range(DIRECTIONS):
            # Blender turns counter-clockwise seen from above; Godot angles turn clockwise on screen.
            builder.root.rotation_euler = (0, 0, -i * math.tau / DIRECTIONS)
            path = os.path.join(tmp_dir, f"{name}_{mode}_{i:02d}.png")
            _render(path, FRAME)
            y, x = (i // COLS) * FRAME, (i % COLS) * FRAME
            sheet[y:y + FRAME, x:x + FRAME] = _load(path)
        if mode == "mask":
            _mask_mode(builder, False, saved)
        sheets[mode] = sheet
    color, mask = sheets["color"], sheets["mask"]
    team = color.copy()
    team[..., 3] *= mask[..., 0]
    flash = color.copy()
    flash[..., :3] = 1.0
    _save(color, os.path.join(out_dir, f"{name}.png"))
    _save(team, os.path.join(out_dir, f"{name}_team.png"))
    _save(flash, os.path.join(out_dir, f"{name}_flash.png"))

    # Preview: a few facings at 4x size, tinted blue and red.
    big = 512
    tiles = []
    for team in ((0.2, 0.45, 1.0), (1.0, 0.25, 0.2)):
        row = []
        for i in preview_frames:
            builder.root.rotation_euler = (0, 0, -i * math.tau / DIRECTIONS)
            layers = {}
            for mode in ("color", "mask"):
                _mask_mode(builder, mode == "mask", saved)
                path = os.path.join(tmp_dir, f"{name}_preview_{mode}.png")
                _render(path, big)
                layers[mode] = _load(path)
                if mode == "mask":
                    _mask_mode(builder, False, saved)
            row.append(tint(layers["color"], layers["mask"], team))
        tiles.append(np.concatenate(row, axis=1))
    preview = np.concatenate(tiles, axis=0)
    bg = np.array([0.16, 0.2, 0.14, 1.0], dtype=np.float32)  # grass-ish backdrop
    a = preview[..., 3:4]
    preview = preview * a + bg * (1 - a)
    preview[..., 3] = 1.0
    _save(preview, os.path.join(preview_dir, f"{name}_preview.png"))

    # Contact sheet of all facings, tinted blue, at sheet size.
    sheet = tint(sheets["color"], sheets["mask"], (0.2, 0.45, 1.0))
    a = sheet[..., 3:4]
    sheet = sheet * a + bg * (1 - a)
    sheet[..., 3] = 1.0
    _save(sheet, os.path.join(preview_dir, f"{name}_directions.png"))


def render_animation(builder, name, frames, pose, out_dir, preview_dir, tmp_dir, preview_dir_index=2, dirs=DIRECTIONS):
    """Renders an animation as <name>.png / _team.png / _flash.png: one row per facing (DIRECTIONS
    rows), one column per frame. pose(t) sets the model for t in [0, 1); a pose with .per_facing set
    is called as pose(t, facing) for each direction instead. Also writes a preview strip of one
    facing's frames at 2x size."""
    per_facing = getattr(pose, "per_facing", False)
    for d in (out_dir, preview_dir, tmp_dir):
        os.makedirs(d, exist_ok=True)
    sheets = {}
    saved = {}
    for mode in ("color", "mask"):
        _mask_mode(builder, mode == "mask", saved)
        sheet = np.zeros((dirs * FRAME, frames * FRAME, 4), dtype=np.float32)
        for f in range(frames):
            if not per_facing:
                pose(f / frames)  # once per frame: posing may rebuild parts
            for i in range(dirs):
                if per_facing:
                    pose(f / frames, i)
                builder.root.rotation_euler = (0, 0, -i * math.tau / dirs)
                path = os.path.join(tmp_dir, f"{name}_{mode}.png")
                _render(path, FRAME)
                sheet[i * FRAME:(i + 1) * FRAME, f * FRAME:(f + 1) * FRAME] = _load(path)
        if mode == "mask":
            _mask_mode(builder, False, saved)
        sheets[mode] = sheet
    pose(0.0)
    color, mask = sheets["color"], sheets["mask"]
    team = color.copy()
    team[..., 3] *= mask[..., 0]
    flash = color.copy()
    flash[..., :3] = 1.0
    _save(color, os.path.join(out_dir, f"{name}.png"))
    _save(team, os.path.join(out_dir, f"{name}_team.png"))
    _save(flash, os.path.join(out_dir, f"{name}_flash.png"))

    # Preview: one facing's frames side by side, tinted blue, on grass, at 2x.
    bg = np.array([0.16, 0.2, 0.14, 1.0], dtype=np.float32)
    row = slice(preview_dir_index * FRAME, (preview_dir_index + 1) * FRAME)
    strip = tint(color[row], mask[row], (0.2, 0.45, 1.0))
    a = strip[..., 3:4]
    strip = strip * a + bg * (1 - a)
    strip[..., 3] = 1.0
    strip = strip.repeat(2, axis=0).repeat(2, axis=1)
    _save(strip, os.path.join(preview_dir, f"{name}_preview.png"))
