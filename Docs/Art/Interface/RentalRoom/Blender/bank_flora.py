"""Plant the Cangyun willow sculpture and folded rush blades on the measured banks."""

import math

import bpy
import numpy as np

from workshop import MAT, ROOT, mesh, metric_uv, tube


WILLOW = (
    ROOT
    / "Docs/Art/World/Cangyun/Authoring/Candidates/yueying-and-north-gate-2026-11-16/Cangyun_Yueying.blend"
)
TREE = "Willow with pendulous leaf sprays"


def willows(bank):
    with bpy.data.libraries.load(str(WILLOW), link=False) as (library, selected):
        if TREE not in library.objects:
            raise ValueError("The authored Yueying willow is missing")
        selected.objects = [TREE]
    original = selected.objects[0]
    model = original.data.copy()
    model.name = "Yueying willow leaf sprays and forked trunk"
    if len(model.materials) != 4 or not all(
        m.name.startswith("Willow leaf") for m in list(model.materials)[1:]
    ):
        raise ValueError("The willow's bark and leaf domains have changed")
    # The first sixteen vertices are the buried ring at the foot of the trunk.
    foot = np.mean([v.co[:] for v in list(model.vertices)[:16]], axis=0) + np.array([0.0, 0.0, 0.18])
    co = np.empty((len(model.vertices), 3), "f")
    model.vertices.foreach_get("co", co.ravel())
    model.vertices.foreach_set("co", (co - foot).astype("f").ravel())
    for i, name in enumerate(
        ("Willow bark", "Willow leaf shadow", "Willow leaf green", "Willow leaf silver")
    ):
        model.materials[i] = MAT[name]
    model.update()
    original.data = model
    metric_uv(original)
    bpy.data.objects.remove(original, do_unlink=True)
    for i, (u, opposite, setback, scale, rotation) in enumerate(
        [
            (-3.65, False, 0.64, 0.53, -0.02),
            (3.43, True, 0.76, 0.53, 2.44),
            (-5.10, True, 1.05, 0.67, 2.85),
            (8.71, True, 1.12, 0.62, -1.3),
            (-9.6, False, 1.28, 0.63, -2.02),
        ]
    ):
        near, far = bank.margins(u)
        v = far + setback if opposite else near - setback
        base = bank.point(u, v, bank.height(u, v))
        tree = bpy.data.objects.new("Bank willow %02d" % (i + 1), model)
        bpy.context.scene.collection.objects.link(tree)
        tree.location = base
        tree.rotation_euler.z = rotation
        tree.scale = (scale, scale, scale)
        for j in range(4):
            a = rotation + j * 1.61
            path = []
            for t in (0, 0.35, 0.73, 1.0):
                x = u + scale * math.cos(a) * t * 1.12
                y = v + scale * (math.sin(a) * t + 0.17 * math.sin(math.pi * t))
                path.append(bank.point(x, y, bank.height(x, y) + scale * (0.19 * (1 - t) ** 2 - 0.035)))
            root = tube(
                "Root entering cut bank",
                path,
                [0.10 * scale, 0.085 * scale, 0.036 * scale, 0.009 * scale],
                "Willow bark",
                n=7,
            )
            metric_uv(root)


def rushes(bank, rng):
    verts, faces, slots = [], [], []
    for _ in range(105):
        u = rng.uniform(-9, 10)
        near, far = bank.margins(u)
        v = (near if rng.random() < 0.54 else far) + rng.uniform(-0.33, 0.31)
        if np.hypot(u, v) < 0.65:
            continue
        size = rng.uniform(0.15, 0.54)
        for _ in range(rng.randrange(8, 16)):
            base = bank.point(
                u + rng.uniform(-0.08, 0.08), v + rng.uniform(-0.08, 0.08), bank.height(u, v) - 0.035
            )
            a = rng.uniform(0, math.tau)
            radial = np.array([math.cos(a), math.sin(a), 0.0])
            width_axis = np.array([-radial[1], radial[0], 0.0])
            up = np.array([0.0, 0.0, 1.0])
            h = size * rng.uniform(0.6, 1.22)
            spread = rng.uniform(0.23, 0.87)
            width = rng.uniform(0.004, 0.010)
            start = len(verts)
            slot = rng.randrange(3)
            for t, w in ((0, 0.52), (0.32, 1.0), (0.70, 0.74)):
                pos = base + h * (up * (t - 0.42 * t * t) + radial * spread * t**1.6)
                verts.extend(
                    [
                        pos - width_axis * width * w,
                        pos + radial * width * w * 0.53,
                        pos + width_axis * width * w,
                        pos - radial * width * w * 0.21,
                    ]
                )
            tip = len(verts)
            verts.append(base + h * (up * 0.54 + radial * spread))
            faces.append(tuple(start + k for k in (3, 2, 1, 0)))
            slots.append(slot)
            for j in range(4):
                k = (j + 1) % 4
                faces.extend(
                    [
                        (start + j, start + k, start + 4 + k, start + 4 + j),
                        (start + 4 + j, start + 4 + k, start + 8 + k, start + 8 + j),
                        (start + 8 + j, start + 8 + k, tip),
                    ]
                )
                slots.extend([slot] * 3)
    leaves = mesh("Folded sedge and rush blades", verts, faces, "Sedge shadow", smooth=True)
    leaves.data.materials.append(MAT["Sedge green"])
    leaves.data.materials.append(MAT["Spent sedge"])
    leaves.data.polygons.foreach_set("material_index", slots)


def foothill_groves(bank, rng):
    names = ["Near pine 1", "Near pine 2", "Distant pine 1", "Distant pine 2"]
    with bpy.data.libraries.load(str(WILLOW), link=False) as (library, selected):
        if not set(names).issubset(library.objects):
            raise ValueError("Missing the authored Cangyun pine meshes")
        selected.objects = names
    models = []
    for source in selected.objects:
        model = source.data.copy()
        for i, name in enumerate(["Pine bark", *(f"Pine needles {j}" for j in range(3))]):
            model.materials[i] = MAT[name]
        models.append(model)
        bpy.data.objects.remove(source, do_unlink=True)

    def plant(model, u, v, scale):
        ob = bpy.data.objects.new("Lower hillside pine", model)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = bank.point(u, v, bank.planting_height(u, v) - 0.025)
        ob.scale = (scale, scale, scale * rng.uniform(0.90, 1.08))
        ob.rotation_euler.z = rng.uniform(0, math.tau)

    # Nearby crowns have forked boughs and modelled needle sprays. Coarser
    # meshes are confined to the hills behind them.
    for u, v, scale, model in [
        (-4.3, 8.1, 0.31, 0),
        (-5.15, 9.3, 0.25, 1),
        (4.6, 8.8, 0.29, 1),
        (7.7, 9.1, 0.32, 0),
    ]:
        plant(models[model], u, v, scale)
    for centre, radius, count in [(-9.2, 3.1, 12), (-4.8, 1.7, 7), (5.6, 1.8, 9), (11.4, 2.8, 11)]:
        for _ in range(count):
            u = centre + rng.uniform(-radius, radius)
            v = rng.uniform(11.0, 17.6)
            plant(rng.choice(models[2:]), u, v, rng.uniform(0.105, 0.235))
