"""Convert the fitted portrait's front groom without turning the visible tips into solid wedges."""

from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from portrait_reference import Registration
from illustration_paint import PORTRAIT, read_rgb

SOURCE = (
    Path(__file__).resolve().parents[5]
    / "LiQingran/Character3D/Deliverables/Likeness_2026-11-12/LiQingran_Likeness.blend"
)


class FringeSilhouette:
    def __init__(self, view):
        source = bpy.data.images.load(str(PORTRAIT), check_existing=False)
        try:
            rgb = read_rgb(source)
        finally:
            bpy.data.images.remove(source)
        self.view = view
        # Monochrome coverage is used to trim real three-dimensional strands.
        # No photograph or coverage plate is exported on a camera-facing surface.
        lum = rgb @ np.array([0.299, 0.587, 0.114])
        self.cover = np.clip((0.615 - lum) / 0.448, 0, 1)

    def follow(self, points, threshold):
        t = np.linspace(0, 1, len(points))
        sample = np.linspace(0, 1.12, 100)
        path = np.column_stack([np.interp(np.minimum(sample, 1), t, points[:, i]) for i in range(3)])
        path += np.maximum(sample - 1, 0)[:, None] * (points[-1] - points[-3]) / (t[-1] - t[-3])
        xy = self.view.image(path)
        x, y = xy.T
        u = np.clip(np.rint(x).astype(int), 0, self.cover.shape[1] - 1)
        v = np.clip(np.rint(y).astype(int), 0, self.cover.shape[0] - 1)
        density = np.convolve(np.pad(self.cover[v, u], (2, 2), mode="edge"), np.ones(5) / 5, mode="valid")
        eligible = (x > 337) & (x < 515) & (y > 243) & (sample > 0.47)
        low = (density < threshold) & eligible
        exits = np.flatnonzero(low[:-3] & low[1:-2] & low[2:-1] & low[3:])
        if len(exits):
            end = sample[exits[0]]
        elif eligible[-10] and density[-10] > 0.58:
            end = 1.055
        else:
            return points
        end = np.clip(end, 0.56, 1.075)
        mapped = t + np.clip((t - 0.46) / 0.54, 0, 1) * (end - 1)
        pts = np.column_stack([np.interp(mapped, sample, path[:, k]) for k in range(3)])
        return pts


def front_groom(collection, rig):
    from illustration_strands import Shells, surface

    # The same transform was used to assemble the face and the original groom.
    fit = Matrix.Translation((0.008, -0.013, 1.292)) @ Matrix.Rotation(0.13, 4, "Y") @ Matrix.Scale(0.49, 4)
    old = [ob for ob in collection.objects if ob.name.startswith("Fringe lock ")]
    with bpy.data.libraries.load(str(SOURCE), link=False) as (src, dst):
        dst.objects = sorted(name for name in src.objects if name.startswith("Fringe lock "))
    locks = list(dst.objects)
    if len(locks) != 27 or len(old) != len(locks) or any(ob.type != "CURVES" for ob in locks):
        raise ValueError("The registered 520 fringe must contain its 27 guide groups")
    for ob in old:
        bpy.data.objects.remove(ob, do_unlink=True)
    from hair_sections import Sections, section_material

    head = collection.objects["LiQingran_FaceNeck"]
    view = Registration(head)
    back = view.back
    cap = next(o for o in collection.objects if o.name.startswith("Scalp underlayer"))
    silhouette = FringeSilhouette(view)
    surfaces = [
        BVHTree.FromPolygons([v.co for v in ob.data.vertices], [f.vertices[:] for f in ob.data.polygons])
        for ob in (head, cap)
    ]

    def clear_skin(points):
        lift = np.zeros(len(points))
        for j, pt in enumerate(points):
            hits = [tree.ray_cast(Vector(pt + 0.16 * back), Vector(-back))[0] for tree in surfaces]
            distances = [np.dot(np.asarray(hit) - pt, back) for hit in hits if hit is not None]
            nearby = [d for d in distances if -0.006 < d < 0.034]
            if nearby:
                lift[j] = max(0, max(nearby) + 0.00125)
        smooth = np.convolve(np.pad(lift, (1, 1), mode="edge"), [0.22, 0.56, 0.22], mode="valid")
        return points + np.maximum(lift, smooth)[:, None] * back

    cores = Sections()
    fibers = Shells()
    rng = np.random.default_rng(520)
    materials = [
        surface(name, color, 0.49, "hair")
        for name, color in [
            ("Chestnut shadow", (0.010, 0.006, 0.005)),
            ("Natural dark fibre", (0.022, 0.013, 0.010)),
            ("Brown guard hair", (0.034, 0.023, 0.018)),
            ("Chestnut sheen", (0.046, 0.032, 0.027)),
        ]
    ]
    for index, ob in enumerate(locks):
        lock_density = 0.40 + 0.09 * np.sin(index * 1.79)
        transform = fit @ ob.matrix_world
        linear = np.asarray(transform.to_3x3())
        origin = np.asarray(transform.translation)
        paths = []
        radii = []
        # The source has about 3500 splines. Keep independent tapered fibres across
        # the width of each lock instead of decimating its last quarter into a point.
        step = 3
        for strand in list(ob.data.curves)[::step]:
            pts = list(strand.points)
            pick = np.unique(np.r_[np.arange(0, len(pts) - 1, 4), len(pts) - 1])
            coords = np.array([pts[int(j)].position[:] for j in pick])
            rad = np.array([pts[int(j)].radius for j in pick]) * transform.to_scale().x
            curve = coords @ linear.T + origin
            radius = rad * np.sqrt(step) * 1.32
            if index < 11:
                curve = silhouette.follow(curve, np.clip(lock_density + rng.normal(0, 0.035), 0.23, 0.59))
            paths.append(clear_skin(curve))
            radii.append(radius)
        paths = np.asarray(paths)
        radii = np.asarray(radii)
        n = paths.shape[1]
        middle = paths[:, n // 2]
        major = np.linalg.svd(middle - middle.mean(0), full_matrices=False)[2][0]
        order = np.argsort(middle @ major)
        # An inset core supports only the grouped upper length. Individual fibres
        # continue past it and govern the shape against the forehead and temples.
        for part, ids in enumerate(np.array_split(order, 3)):
            bundle = paths[ids]
            centre = np.median(bundle, axis=0)
            # Combing brings neighbouring fibres together near the tips. Keep
            # occasional flyaways with their original silhouette and full length.
            t = np.linspace(0, 1, n)
            pull = (0.08 + 0.46 * t**1.6) * np.sin(t * np.pi * 0.63)
            for strand in ids:
                if strand % 9 != 0:
                    paths[strand] += (centre - paths[strand]) * pull[:, None]
            cores.add(paths[ids], index, part, back)
        for i, (points, rad) in enumerate(zip(paths, radii)):
            slot = int(rng.choice(4, p=[0.19, 0.53, 0.24, 0.04]))
            fibers.tube(points, rad, rad * 0.85, (0, -1, 0), slot, 4)
        bpy.data.objects.remove(ob, do_unlink=True)
    from portrait_crown import crown

    material = section_material(Path(__file__).resolve().parent)
    cores.build(collection, rig, material)
    crown(collection, cap, material)
    return fibers.build(collection, rig, "Portrait fringe fibres", materials, "hair")
