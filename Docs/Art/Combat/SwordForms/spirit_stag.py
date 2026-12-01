"""Editable white stag spirit. Coordinates below are lateral, height and travel in metres."""

import math
import bpy
from mathutils import Vector


def build():
    verts, landed, faces, slots = [], [], [], []
    palette = [
        ("Ivory coat", (0.84, 0.92, 0.88)),
        ("Pearl belly", (0.94, 0.98, 0.94)),
        ("Antler ivory", (1.0, 0.78, 0.42)),
        ("Slate hooves", (0.23, 0.42, 0.44)),
        ("Dark eyes", (0.025, 0.075, 0.087)),
        ("Inner ear", (0.68, 0.59, 0.46)),
    ]

    def blender(v):
        return (v[0], -v[2], v[1])

    def rings(centers):
        result = []
        for i, (x, h, d, w, v) in enumerate(centers):
            axis = (
                Vector(centers[min(i + 1, len(centers) - 1)][:3]) - Vector(centers[max(0, i - 1)][:3])
            ).normalized()
            side = Vector((1, 0, 0))
            if abs(axis.dot(side)) > 0.94:
                side = Vector((0, 1, 0))
            side = (side - axis * axis.dot(side)).normalized()
            other = axis.cross(side).normalized()
            for j in range(12):
                t = j * math.tau / 12
                result.append(
                    blender(Vector((x, h, d)) + side * w * math.cos(t) + other * v * math.sin(t))
                )
        return result

    def loft(points, material, extended=None):
        base = len(verts)
        nv = len(points) * 12
        a = rings(points)
        verts.extend(a)
        landed.extend(rings(extended) if extended is not None else a)
        for k in range(len(points) - 1):
            for j in range(12):
                i = base + k * 12 + j
                n = base + k * 12 + (j + 1) % 12
                faces.append((i, n, n + 12, i + 12))
                slots.append(material)
        faces.extend((tuple(reversed(range(base, base + 12))), tuple(range(base + nv - 12, base + nv))))
        slots.extend((material, material))

    # Haunch, tucked waist, deep chest, arched neck and a tapering muzzle.
    loft(
        [
            (0, 0.70, -0.64, 0.03, 0.05),
            (0, 0.74, -0.57, 0.13, 0.18),
            (0, 0.74, -0.38, 0.21, 0.25),
            (0, 0.73, -0.14, 0.185, 0.20),
            (0, 0.73, 0.05, 0.20, 0.235),
            (0, 0.77, 0.22, 0.21, 0.29),
            (0, 0.79, 0.34, 0.17, 0.25),
            (0, 0.87, 0.42, 0.10, 0.145),
        ],
        0,
    )
    loft(
        [
            (0, 0.69, 0.27, 0.15, 0.16),
            (0, 0.90, 0.34, 0.155, 0.17),
            (0, 1.06, 0.39, 0.115, 0.14),
            (0, 1.19, 0.49, 0.085, 0.095),
            (0, 1.24, 0.57, 0.075, 0.08),
        ],
        1,
    )
    loft(
        [
            (0, 1.25, 0.43, 0.05, 0.075),
            (0, 1.28, 0.51, 0.12, 0.12),
            (0, 1.24, 0.62, 0.105, 0.105),
            (0, 1.20, 0.72, 0.077, 0.075),
            (0, 1.19, 0.82, 0.054, 0.044),
        ],
        0,
    )
    loft(
        [(0, 1.188, 0.795, 0.055, 0.042), (0, 1.19, 0.838, 0.049, 0.034), (0, 1.188, 0.85, 0.033, 0.022)],
        3,
    )
    loft(
        [(0, 0.81, -0.55, 0.071, 0.076), (0, 0.87, -0.68, 0.060, 0.057), (0, 0.96, -0.79, 0.018, 0.023)],
        1,
    )
    for sign in (-1, 1):

        def side(seq):
            return [(sign * x, h, d, w, v) for x, h, d, w, v in seq]

        loft(
            side(
                [
                    (0.065, 1.33, 0.49, 0.05, 0.04),
                    (0.154, 1.385, 0.40, 0.064, 0.027),
                    (0.245, 1.45, 0.33, 0.009, 0.011),
                ]
            ),
            0,
        )
        loft(
            side(
                [
                    (0.11, 1.362, 0.486, 0.014, 0.012),
                    (0.17, 1.399, 0.415, 0.040, 0.010),
                    (0.229, 1.437, 0.350, 0.006, 0.006),
                ]
            ),
            5,
        )
        loft(
            side(
                [
                    (0.094, 1.273, 0.610, 0.016, 0.019),
                    (0.110, 1.275, 0.613, 0.020, 0.018),
                    (0.119, 1.277, 0.612, 0.014, 0.015),
                ]
            ),
            4,
        )
        # Main beam plus three distinct tines on each side.
        loft(
            side(
                [
                    (0.065, 1.35, 0.50, 0.033, 0.031),
                    (0.09, 1.48, 0.48, 0.031, 0.026),
                    (0.16, 1.57, 0.38, 0.026, 0.024),
                    (0.22, 1.65, 0.26, 0.020, 0.017),
                    (0.27, 1.76, 0.19, 0.012, 0.012),
                    (0.29, 1.83, 0.18, 0.003, 0.003),
                ]
            ),
            2,
        )
        for branch in [
            [
                (0.10, 1.48, 0.47, 0.023, 0.022),
                (0.13, 1.55, 0.53, 0.014, 0.014),
                (0.15, 1.64, 0.58, 0.003, 0.003),
            ],
            [
                (0.16, 1.57, 0.38, 0.019, 0.017),
                (0.18, 1.65, 0.43, 0.014, 0.014),
                (0.21, 1.74, 0.47, 0.003, 0.003),
            ],
            [
                (0.22, 1.66, 0.26, 0.016, 0.015),
                (0.24, 1.73, 0.31, 0.010, 0.010),
                (0.28, 1.82, 0.34, 0.003, 0.003),
            ],
        ]:
            loft(side(branch), 2)
        phase = 0.07 * sign
        for front in (True, False):
            d = 0.26 if front else -0.40
            if front:
                joints = [
                    (0.72, d),
                    (0.55, d + 0.005),
                    (0.47, d + 0.25 + phase),
                    (0.60, d + 0.47 + phase),
                ]
                hooves = [
                    (0.72, d),
                    (0.50, d + 0.10),
                    (0.23, d + 0.26 + phase),
                    (0.065, d + 0.34 + phase),
                ]
            else:
                joints = [(0.75, d), (0.50, d + 0.15), (0.38, d - 0.23 + phase), (0.31, d - 0.39 + phase)]
                hooves = [(0.75, d), (0.46, d + 0.14), (0.28, d - 0.22 + phase), (0.17, d - 0.43 + phase)]

            def leg(coords):
                return [
                    (sign * 0.127, h, z, w, v)
                    for (h, z), (w, v) in zip(
                        coords, [(0.085, 0.108), (0.060, 0.073), (0.033, 0.039), (0.026, 0.031)]
                    )
                ]

            loft(leg(joints), 0, leg(hooves))

            def hoof(end):
                h, z = end
                return [
                    (sign * 0.127, h + 0.024, z - 0.015, 0.030, 0.034),
                    (sign * 0.127, h - 0.01, z + 0.015, 0.042, 0.040),
                    (sign * 0.127, h - 0.032, z + 0.071, 0.025, 0.023),
                ]

            loft(hoof(joints[-1]), 3, hoof(hooves[-1]))
    mesh = bpy.data.meshes.new("White stag with four articulated hooves")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("白鹿青崖 · 前蹄踏落", mesh)
    bpy.context.collection.objects.link(obj)
    obj.location.x = 2.3
    for name, color in palette:
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*color, 1)
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", slots)
    for p in mesh.polygons:
        p.use_smooth = True
    obj["sword_stag"] = True
    obj.shape_key_add(name="Basis")
    key = obj.shape_key_add(name="Hooves descend")
    for v, co in zip(key.data, landed):
        v.co = co
    for frame, value in ((1, 0), (19, 0), (31, 0.25), (39, 1), (51, 1), (58, 0)):
        key.value = value
        key.keyframe_insert(data_path="value", frame=frame)


def bake(scene):
    obj = next(o for o in scene.objects if o.get("sword_stag"))
    mesh = obj.data
    mesh.calc_loop_triangles()
    shapes = mesh.shape_keys.key_blocks

    def vec(v):
        return [round(float(c), 5) for c in (v.x, v.z, -v.y)]

    mat_by_vertex = {i: p.material_index for p in mesh.polygons for i in p.vertices}
    vertices = []
    for v in mesh.vertices:
        pos = shapes["Basis"].data[v.index].co
        delta = shapes["Hooves descend"].data[v.index].co - pos
        material = mesh.materials[mat_by_vertex[v.index]]
        vertices.append(
            vec(pos) + vec(delta) + vec(v.normal) + [round(c, 4) for c in material.diffuse_color[:3]]
        )
    return dict(vertices=vertices, indices=[int(i) for tri in mesh.loop_triangles for i in tri.vertices])
