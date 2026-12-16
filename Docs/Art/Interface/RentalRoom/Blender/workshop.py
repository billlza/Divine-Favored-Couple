"""Measured scene-building tools. All positions and profile dimensions are metres."""

import math
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RES = ROOT / "Sources/DivineFavoredCoupleApp/Resources"
MAT = {}
GRAIN_UV = "Grain"


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    MAT.clear()


def material(name, rgb, rough=0.65, metal=0.0, texture=None, emission=0):
    data = bpy.data.materials.new(name)
    p = data.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    data.diffuse_color = (*rgb, 1)
    if texture:
        pic = bpy.data.images.load(str(RES / "CangyunWalk" / texture), check_existing=True)
        node = data.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = pic
        data.node_tree.links.new(node.outputs["Color"], p.inputs["Base Color"])
        data["uv_meters"] = 0.6 if "wood" in texture else 1.45
    if emission:
        p.inputs["Emission Color"].default_value = (*rgb, 1)
        p.inputs["Emission Strength"].default_value = emission
    MAT[name] = data
    return name


def palette():
    material("Timber", (0.23, 0.12, 0.066), 0.64, texture="rough_wood_diff_2k.jpg")
    material("Plaster", (0.52, 0.46, 0.36), 0.86, texture="worn_plaster_wall_diff_2k.jpg")
    material("Stone", (0.19, 0.18, 0.16), 0.85, texture="rock_01_diff_2k.jpg")
    material("Bark", (0.085, 0.05, 0.027), 0.89, texture="chinese_cedar_bark_diff_2k.jpg")
    for name, rgb, rough, metal in [
        ("Walnut", (0.145, 0.073, 0.034), 0.52, 0),
        ("Oak", (0.31, 0.18, 0.085), 0.66, 0),
        ("Ink", (0.021, 0.029, 0.031), 0.47, 0.08),
        ("Rubber", (0.019, 0.020, 0.020), 0.85, 0),
        ("Nickel", (0.35, 0.36, 0.34), 0.37, 0.78),
        ("ScrapedEdge", (0.51, 0.49, 0.43), 0.38, 0.72),
        ("Bronze", (0.36, 0.23, 0.107), 0.39, 0.65),
        ("Enamel", (0.57, 0.63, 0.56), 0.27, 0.04),
        ("CeramicRim", (0.19, 0.34, 0.35), 0.21, 0.13),
        ("Paper", (0.73, 0.66, 0.50), 0.87, 0),
        ("Print", (0.068, 0.058, 0.045), 0.83, 0),
        ("Linen", (0.30, 0.35, 0.29), 0.94, 0),
        ("Cord", (0.33, 0.092, 0.055), 0.83, 0),
        ("Skin", (0.54, 0.324, 0.235), 0.50, 0),
        ("Nail", (0.68, 0.42, 0.35), 0.39, 0),
        ("Roof", (0.28, 0.218, 0.119), 0.91, 0),
        ("Thatch", (0.43, 0.34, 0.19), 0.92, 0),
        ("Wetland", (0.058, 0.094, 0.081), 0.87, 0),
        ("Water", (0.081, 0.15, 0.17), 0.18, 0.24),
        ("Wolf", (0.070, 0.078, 0.080), 0.91, 0),
        ("WolfMuzzle", (0.121, 0.128, 0.123), 0.86, 0),
    ]:
        material(name, rgb, rough, metal)
    material("LampFilament", (1, 0.69, 0.30), 0.22, 0, emission=3.8)
    material("WindowGlow", (0.64, 0.43, 0.22), 0.7, 0, emission=0.7)
    material("Embers", (1, 0.24, 0.035), 0.75, 0, emission=3)
    material("PhoneGlass", (0.017, 0.028, 0.033), 0.23, 0.2)
    material("TVGlass", (0.051, 0.091, 0.091), 0.19, 0.22)


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    o.empty_display_size = 0.06
    return o


def finish(o, name, loc, mat, parent=None):
    o.name = name
    o.parent = parent
    o.location = loc
    if mat:
        o.data.materials.append(MAT[mat])
    return o


def mesh(name, vs, faces, mat, parent=None, loc=(0, 0, 0), smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vs, [], faces)
    data.update()
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    finish(o, name, loc, mat, parent)
    for poly in data.polygons:
        poly.use_smooth = smooth
    return o


def metric_uv(o):
    m = o.data
    tile = m.materials[0].get("uv_meters")
    if not tile:
        return
    layer = m.uv_layers.active or m.uv_layers.new(name=GRAIN_UV)
    for f in m.polygons:
        a = max(range(3), key=lambda i: abs(f.normal[i]))
        for li in f.loop_indices:
            p = m.vertices[m.loops[li].vertex_index].co
            coords = (p.y, p.z) if a == 0 else ((p.x, p.z) if a == 1 else (p.x, p.y))
            layer.data[li].uv = (coords[0] / tile + 0.11, coords[1] / tile + 0.23)


def soften_edges(o, bevel):
    mod = o.modifiers.new("Worn arrises", "BEVEL")
    mod.width = bevel
    mod.segments = 3
    mod = o.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    mod.keep_sharp = True


class Blocks:
    """Batch disconnected masonry, panes or distant windows by surface finish."""

    def __init__(self):
        self.groups = defaultdict(lambda: ([], []))

    def brick(self, centre, dimensions, name):
        x, y, z = centre
        a, b, c = (size * .5 for size in dimensions)
        verts, faces = self.groups[name]
        k = len(verts)
        for h in (-c, c):
            verts.extend(((x - a, y - b, z + h), (x + a, y - b, z + h), (x + a, y + b, z + h), (x - a, y + b, z + h)))
        for d in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            faces.append(tuple(k + i for i in d))

    def card(self, corners, name):
        verts, faces = self.groups[name]
        n = len(verts)
        verts.extend(corners)
        faces.append(tuple(range(n, n + len(corners))))

    def build(self, parent, *, prefix="", bevel=0.):
        for name, (verts, faces) in self.groups.items():
            obj = mesh(prefix + name, verts, faces, name, parent)
            if bevel:
                metric_uv(obj)
                soften_edges(obj, bevel)


def box(name, loc, dims, mat, bevel=0.0, parent=None):
    x, y, z = (a * 0.5 for a in dims)
    vs = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    o = mesh(
        name, vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, parent, loc
    )
    metric_uv(o)
    if bevel:
        soften_edges(o, bevel)
    return o


def ellipsoid(name, loc, radii, mat, parent=None, segments=24, rings=14):
    vs = [(0, 0, -radii[2])]
    faces = []
    for j in range(1, rings):
        lat = -math.pi / 2 + math.pi * j / rings
        for k in range(segments):
            a = 2 * math.pi * k / segments
            vs.append(
                (
                    radii[0] * math.cos(lat) * math.cos(a),
                    radii[1] * math.cos(lat) * math.sin(a),
                    radii[2] * math.sin(lat),
                )
            )
    vs.append((0, 0, radii[2]))
    top = len(vs) - 1
    for k in range(segments):
        q = (k + 1) % segments
        faces.append((0, 1 + q, 1 + k))
        for j in range(rings - 2):
            i = 1 + j * segments
            faces.append((i + k, i + q, i + q + segments, i + k + segments))
        i = 1 + (rings - 2) * segments
        faces.append((i + k, i + q, top))
    return mesh(name, vs, faces, mat, parent, loc, True)


def lathe(name, loc, profile, mat, parent=None, n=48):
    vs = []
    faces = []
    for r, h in profile:
        for i in range(n):
            a = 2 * math.pi * i / n
            vs.append((r * math.cos(a), r * math.sin(a), h))
    for j in range(len(profile) - 1):
        for i in range(n):
            k = j * n + i
            q = j * n + (i + 1) % n
            faces.append((k, q, q + n, k + n))
    o = mesh(name, vs, faces, mat, parent, loc, True)
    return o


def tube_geometry(points, radii, n=10, *, guide=None):
    """Build one tapered sweep. Related sweeps can share a single mesh and material."""
    points = [Vector(v) for v in points]
    vs = []
    fs = []
    for j, p in enumerate(points):
        axis = (points[min(j + 1, len(points) - 1)] - points[max(j - 1, 0)]).normalized()
        if guide is None:
            base = Vector((0, 0, 1)) if abs(axis.z) < 0.87 else Vector((0, 1, 0))
        else:
            # A continuous reference for bent metal and cords, including vertical tangents.
            base = Vector(guide)
            if axis.cross(base).length < 0.0001:
                raise ValueError(f"Tube guide parallel to axis at station {j}")
        u = axis.cross(base).normalized()
        v = axis.cross(u).normalized()
        r = radii[j] if isinstance(radii, list) else radii
        for k in range(n):
            angle = 2 * math.pi * k / n
            vs.append(tuple(p + r * (math.cos(angle) * u + math.sin(angle) * v)))
        if j:
            for k in range(n):
                a = (j - 1) * n + k
                b = (j - 1) * n + (k + 1) % n
                fs.append((a, b, b + n, a + n))
    fs.extend([tuple(reversed(range(n))), tuple(range((len(points) - 1) * n, len(points) * n))])
    return vs, fs


def tube(name, points, radii, mat, parent=None, n=10, *, guide=None):
    vs, fs = tube_geometry(points, radii, n, guide=guide)
    return mesh(name, vs, fs, mat, parent, smooth=True)


def rod(name, a, b, r, mat, parent=None):
    return tube(name, [a, b], r, mat, parent, 12)


def textmesh(name, words, loc, size, mat, parent=None, flat=True, *, printed=False, font=None):
    c = bpy.data.curves.new(name, "FONT")
    c.body = words
    c.size = size
    c.align_x = "CENTER"
    c.align_y = "CENTER"
    if font is None:
        font = Path("/System/Library/Fonts/Supplemental/Songti.ttc")
    if not font.is_file():
        raise FileNotFoundError(f"Chinese lettering requires {font}")
    c.font = bpy.data.fonts.load(str(font), check_existing=True)
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    c.materials.append(MAT[mat])
    if printed:
        c.resolution_u = 3
    else:
        c.extrude = 0.00004
    if not flat:
        o.rotation_euler.x = math.pi / 2
    dg = bpy.context.evaluated_depsgraph_get()
    data = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    matrix = o.matrix_local.copy()
    bpy.data.objects.remove(o, do_unlink=True)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.matrix_local = matrix
    return obj


def light(name, loc, target, power, rgb, size=1):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = rgb
    data.shape = "DISK"
    data.size = size
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


def camera(name, eye, aim, focal):
    empty(name + "Eye", eye)
    empty(name + "Aim", aim)
    data = bpy.data.cameras.new(name)
    data.lens = focal
    data.clip_start = 0.006
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.location = eye
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


def save_set(name, cam, actor_mark=None):
    from actor import export_usdz

    scene = bpy.context.scene
    scene.camera = cam
    scene.world = bpy.data.worlds.new("Rain and practicals")
    scene.world.color = (0.11, 0.14, 0.17)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    export_usdz(name)
    if actor_mark is not None:
        with bpy.data.libraries.load(str(HERE / "Qingran_Performance.blend"), link=True) as (_, dst):
            dst.collections = ["LiQingran full body"]
        inst = empty("LiQingran", actor_mark)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = dst.collections[0]
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / (name + ".blend")), compress=True)
    # Linked character paths are relative, so the production scene opens as a folder on another Mac.
    if actor_mark is not None:
        for lib in bpy.data.libraries:
            lib.filepath = bpy.path.relpath(lib.filepath)
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE / (name + ".blend")), compress=True)
