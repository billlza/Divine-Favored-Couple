"""Audience placement and the unbroken exchange between the two speakers."""

import numpy as np
from assembly import FLOOR
from assembly_guests import COUNT
from book import BASIS
from mathutils import Vector
from prop_contact import moving_meshes


def verify_assembly(scene):
    guests = [o for o in scene.objects if "assembly_guest" in o]
    if len(guests) != COUNT or {o["assembly_guest"] for o in guests} != set(
        range(COUNT)
    ):
        raise ValueError("Missing an assembled cultivator")
    positions = np.asarray([o["assembly_mark"] for o in guests])
    clear = np.linalg.norm(positions[:, None, :2] - positions[None, :, :2], axis=2)
    if np.min(clear + np.eye(COUNT) * 100) < 0.873:
        raise ValueError("Repeated or overlapping audience mark")
    for index, obj in enumerate(guests):
        if obj.type != "MESH" or len(obj.data.polygons) < 160 or obj.hide_render:
            raise ValueError(f"Missing silhouette: {obj.name}")
        shape = np.asarray([obj.matrix_world @ Vector(p) for p in obj.bound_box])
        centre = shape.mean(axis=0)
        if (
            abs(centre[0]) < 2.259
            or abs(shape[:, 2].min() - FLOOR) > 0.071
            or np.linalg.norm(centre[:2] - positions[index, :2]) > 0.483
            or np.ptp(shape[:, 2]) < 0.751
        ):
            raise ValueError(
                f"Displaced audience member: {obj.name} {centre} {shape[:, 2].min()} ... {shape[:, 2].max()}"
            )
    names = [
        "Su | beard",
        "Su | visage",
        "Chen | chest",
        "Chen | visage",
        "Su | arm +1 | palm",
        "Su | arm -1 | palm",
        "Chen | arm +1 | fingers",
        "Chen | arm -1 | fingers",
    ]
    objects, count = moving_meshes(scene, names.__contains__)
    beard, face, coat, chen, r, l, a, b = [objects[key] for key in names]
    back = scene.objects["Chen | chest"].matrix_world.to_quaternion() @ Vector(
        (0, 1, 0)
    )
    back_axis = BASIS @ np.asarray(back)
    start = face.points.mean(0)
    movement = []
    for i in range(count):
        for obj in objects.values():
            obj.step(i)
        for p, q in (
            (r, l),
            (r, beard),
            (l, beard),
            (r, face),
            (l, face),
            (a, b),
            (a, coat),
            (b, coat),
            (a, chen),
            (b, chen),
        ):
            if p.crosses(q):
                raise ValueError(f"Contact between {p.name} + {q.name} at {i}/48")
        # Both wrists stay on the far side of the jacket in the local
        # frame, independent of the camera and the short turn towards Su.
        direction = (coat.motion[0][i] @ back_axis) @ BASIS
        for wrist in (a, b):
            separation = (wrist.points.mean(0) - coat.points.mean(0)) @ direction
            if separation < 0.131:
                raise ValueError(f"Hand leaves Chen's back at {i}/48")
        movement.append(np.linalg.norm(face.points.mean(0) - start))
    peak = np.max(movement[7 * 48 : 9 * 48])
    if peak < 0.1 or movement[-1] > 0.051:
        raise ValueError("Missing turn or reset after the correction")
    print(
        "Guests",
        len(guests),
        "interval",
        round(np.min(clear + np.eye(COUNT) * 100), 3),
        "poses",
        count,
        "turn",
        round(max(movement), 3),
    )
