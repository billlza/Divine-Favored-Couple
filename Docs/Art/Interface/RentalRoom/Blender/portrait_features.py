"""Surface-seated brows and a recessed, skinned oral aperture on the fitted portrait."""

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from illustration_strands import Shells, surface
from portrait_reference import Registration


class FaceSurface:
    def __init__(self, head):
        self.view = Registration(head)
        self.inverse = np.linalg.pinv(self.view.matrix[:3])
        data = head.data
        self.bvh = BVHTree.FromPolygons([v.co for v in data.vertices], [p.vertices[:] for p in data.polygons])

    def point(self, x, y):
        start = (np.array([x, y]) - self.view.matrix[3]) @ self.inverse + 2.5 * self.view.back
        hit = self.bvh.ray_cast(Vector(start), Vector(-self.view.back))[0]
        if hit is None:
            raise ValueError(f"Facial guide missed the skin at {x:.1f}, {y:.1f}")
        return np.asarray(hit)


def brows(surface_fit, collection, rig):
    old = [ob for ob in collection.objects if ob.name.startswith("Fitted brow fibres")]
    for ob in old:
        bpy.data.objects.remove(ob, do_unlink=True)
    shell = Shells()
    rng = np.random.default_rng(509)
    colors = [
        surface("Brow root", (0.031, 0.016, 0.012), 0.68, "hair"),
        surface("Brow fibre", (0.057, 0.028, 0.019), 0.62, "hair"),
    ]
    for guide in [
        [(407, 312), (392, 313), (374, 314), (356, 319), (343, 325)],
        [(457, 306), (473, 303), (491, 299), (505, 299), (518, 303)],
    ]:
        points = np.array(guide)
        t = np.linspace(0, 1, len(points))
        for u in np.linspace(0.012, 0.984, 158):
            x, y = [np.interp(u, t, points[:, i]) for i in range(2)]
            breadth = 1.0 + 2.6 * np.sin(np.pi * (u * 0.92 + 0.035)) ** 0.65 * (1 - 0.5 * u)
            root_shift = rng.uniform(-0.72, 1) * breadth
            direction = np.sign(points[-1, 0] - points[0, 0])
            reach = rng.uniform(3.8, 6.8) * (0.45 + 0.55 * u)
            lift = rng.uniform(2.1, 4.0) * (1 - 0.58 * u)
            along = np.linspace(0, 1, 6)
            path = np.array(
                [
                    surface_fit.point(x + direction * reach * f, y + root_shift - lift * f + 0.45 * f * f)
                    for f in along
                ]
            )
            path += (0.0002 + 0.00019 * np.sin(np.pi * along))[:, None] * surface_fit.view.back
            width = rng.uniform(0.00019, 0.00030) * np.interp(
                along, [0, 0.30, 0.68, 1], [0.35, 1, 0.72, 0.045]
            )
            shell.tube(path, width, width * 0.62, (0, -1, 0), int(rng.integers(2)), 5)
    return shell.build(collection, rig, "Registered brow hairs", colors, "face")


def lip_line(x):
    return np.interp(
        x,
        [412, 421, 433, 443, 451, 459, 468, 479, 486],
        [440, 441, 441, 440.5, 438.5, 435, 432, 428.8, 426.3],
    )


def mouth(head, surface_fit, collection, rig):
    base = head.data.shape_keys.reference_key
    pts = np.array([v.co[:] for v in base.data])
    px = surface_fit.view.image(pts)
    # Open a small connected band on the visible lip surface. FACE_ONLY preserves
    # the original control points, skin weights, UVs and the four morph domains.
    selected = []
    for f in head.data.polygons:
        u, v = px[list(f.vertices)].mean(0)
        if not 423 < u < 474:
            continue
        t = (u - 423) / 51
        half = 2.10 * np.sin(np.pi * t) ** 0.70
        mid = lip_line(u) - 0.78
        if abs(v - mid) >= half:
            continue
        center = pts[list(f.vertices)].mean(0)
        if abs((center - surface_fit.point(u, v)) @ surface_fit.view.back) < 0.003:
            selected.append(f.index)
    if len(selected) < 12:
        raise ValueError("Oral seam could not be located")
    bm = bmesh.new()
    bm.from_mesh(head.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in selected], context="FACES_ONLY")
    bm.to_mesh(head.data)
    bm.free()
    head.data.update()
    if len(base.data) != len(pts) or len(head.data.vertices) != len(pts):
        raise ValueError("Oral cut changed the head vertex domain")
    muscle = head.data.shape_keys.key_blocks["Embouchure"]
    # The pursed lips meet while the neutral portrait has a narrow opening.
    x, y = px.T
    center = lip_line(x) - 0.78
    gate = np.exp(-(((x - 448) / 22) ** 4) - ((y - center) / 5) ** 2)
    current = np.asarray([v.co[:] for v in muscle.data])
    toward = -np.tanh((y - center) / 0.9) * 0.00115 * gate
    muscle.data.foreach_set("co", (current - toward[:, None] * surface_fit.view.up).astype("f").ravel())
    mats = [
        surface("Inner oral mucosa", (0.065, 0.013, 0.017), 0.70, "skin"),
        surface("Incisal enamel", (0.56, 0.46, 0.37), 0.53, "skin"),
    ]
    vs = []
    fs = []
    materials = []

    def patch(xrange, rows, mat, opening):
        start = len(vs)
        w = len(xrange)
        for j, v in enumerate(rows):
            for i, u in enumerate(xrange):
                yy, depth = opening(u, v)
                vs.append(surface_fit.point(u, yy) - depth * surface_fit.view.back)
                if j and i:
                    k = start + j * w + i
                    fs.append((k - w - 1, k - 1, k, k - w))
                    materials.append(mat)

    patch(np.linspace(415, 482, 48), np.linspace(-1, 1, 9), 0, lambda x, v: (lip_line(x) + 8 * v, 0.0051))
    # Overlapping upper incisors sit behind the vermilion, in front of the dark cavity.
    for a, z in [(436.5, 448.4), (448.2, 459.7)]:

        def enamel(x, v):
            arch = 1 - ((2 * x - a - z) / (z - a)) ** 4
            return lip_line(x) - 1.05 - 4.6 * (1 - v) - 0.43 * (1 - arch), 0.0030 + 0.00035 * (1 - arch)

        patch(np.linspace(a, z, 12), np.linspace(0, 1, 5), 1, enamel)
    mesh = bpy.data.meshes.new("Inset mouth")
    mesh.from_pydata(vs, [], fs)
    mesh.update()
    ob = bpy.data.objects.new("Inset mouth and upper incisors", mesh)
    collection.objects.link(ob)
    for mat in mats:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", materials)
    mesh.polygons.foreach_set("use_smooth", [True] * len(fs))
    ob.parent = rig
    ob["group"] = "face"
    g = ob.vertex_groups.new(name="head")
    g.add(list(range(len(vs))), 1, "REPLACE")
    mod = ob.modifiers.new("Head binding", "ARMATURE")
    mod.object = rig
    return len(selected)


def detail(head, collection, rig):
    view = FaceSurface(head)
    brows(view, collection, rig)
    count = mouth(head, view, collection, rig)
    print("Portrait oral aperture", count, "faces")
