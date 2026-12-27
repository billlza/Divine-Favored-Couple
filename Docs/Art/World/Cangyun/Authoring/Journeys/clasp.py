"""A travelling cultivator returns thanks, left palm around right fist."""

from math import cos, sin

import numpy as np
from mathutils import Vector
from tailoring import sleeve
from townsfolk.fitting_math import phalanges, smooth, unit


def fingers(points, joints, fist):
    posed = points.copy()
    _, weights = phalanges(points, joints)
    for i, chain in enumerate(joints):
        if i == 0:
            base = chain[0]
            along = unit(chain[-1] - base)
            offset = points - base
            weight = weights[:, i] * smooth(0.009, 0.053, offset @ along)
            u, v, w = offset.T
            # Oppose the thumb over the index without bending its base through the palm.
            tilt = -0.883 if fist else -0.1
            roll = 0.282 if fist else 0.126
            u, v = u * cos(tilt) + v * sin(tilt), -u * sin(tilt) + v * cos(tilt)
            v, w = v * cos(roll) + w * sin(roll), w * cos(roll) - v * sin(roll)
            posed += weight[:, None] * (np.column_stack((u, v, w)) - offset)
            continue
        # Every interphalangeal angle is relative to its moving parent.
        flex = (0.833, 0.911, 0.473) if fist else (0.063, 0.088, 0.048)
        base = chain[0]
        direction = unit(chain[-1] - base)
        q = points - base
        along = q @ direction
        amount = weights[:, i] * smooth(-0.011, 0.022, along)
        tilt = -np.arctan2(direction[0], direction[2]) * (0.53 if fist else 0.68)
        x, y, z = q.T
        q = np.column_stack(
            (x * cos(tilt) + z * sin(tilt), y, z * cos(tilt) - x * sin(tilt))
        )
        for j in (2, 1, 0):
            pivot = chain[j] - base
            pivot = np.array(
                [
                    pivot[0] * cos(tilt) + pivot[2] * sin(tilt),
                    pivot[1],
                    pivot[2] * cos(tilt) - pivot[0] * sin(tilt),
                ]
            )
            a = flex[j] * smooth(-0.014, 0.015, along - (chain[j] - base) @ direction)
            y, z = (q - pivot).T[1:]
            q[:, 1] = pivot[1] + y * np.cos(a) + z * np.sin(a)
            q[:, 2] = pivot[2] + z * np.cos(a) - y * np.sin(a)
        posed += amount[:, None] * (q - (points - base))
    return posed


def fold(spec, side, angle, wrist):
    posed = fingers(spec["hand"], spec["knuckles"], side < 0)
    direction = Vector((-side * cos(angle), -sin(angle), 0.071)).normalized()
    up = Vector((0, 0, 1))
    inward = direction.cross(up) * side
    inward.normalize()
    up = side * inward.cross(direction)
    # Parent the wrist below the cuff, including the inside of the seam.
    return posed @ np.asarray((up, inward, direction)) + np.asarray(
        Vector(wrist) - 0.022 * direction
    )


def gather(spec, side, angle, wrist, axis):
    # The neutral study includes half of the forearm. Roll the sleeve
    # end of this extension into the cuff and align it to the forearm
    # without disturbing the knuckles above the cuff opening.
    p = fold(spec, side, angle, wrist)
    t = spec["hand"][:, 2] - 0.022
    outer = smooth(0.013, 0.067, t)
    across = np.array([axis.y, -axis.x, 0.0])
    across /= np.linalg.norm(across)
    vertical = unit(np.cross(across, axis))
    taper = (0.513 + 0.084 * smooth(-0.033, 0.044, t))[:, None]
    radial = spec["hand"][:, :2] @ np.asarray([vertical, side * across])
    q = np.array(wrist) + t[:, None] * np.asarray(axis) * 0.876 + radial * taper
    return q + (p - q) * outer[:, None]


def clasp(body, forearm, spec, coat, trim, side, phase):
    # Wrist rolls are in the chest frame. The left palm wraps across the
    # closed right fingers. Both solve in the same frame as the lifted cuffs.
    if side < 0:
        angle = 0.441
        wrist = Vector((-0.085, -0.324, 1.17))
    else:
        angle = 0.323
        wrist = Vector((0.109, -0.355048, 1.177))
    elbow = Vector((0.268 * side, -0.117 - 0.023 * side, 1.118))
    shoulder = Vector((0.179 * side, 0, 1.325))
    axis = (wrist - elbow).normalized()
    across = Vector((axis.y, -axis.x, 0)).normalized()
    sleeve(
        body,
        forearm,
        coat,
        trim,
        shoulder,
        elbow,
        wrist,
        side,
        phase,
        across,
        tied=True,
        layered=True,
        cuff_setback=0.041,
    )
    pose = gather(spec, side, angle, wrist, axis)
    start = len(forearm.points)
    for pos in pose:
        forearm.point(pos)
    for quad in spec["fingers"] + start:
        forearm.smooth.append(len(forearm.faces))
        forearm.face("tanned", *(quad if side > 0 else quad[::-1]))


def verify_clasp(scene):
    """Reject a fingertip-only touch. Test both digit rolls for
    self-intersections and require contact across the width of the fist.
    The two cuffs are statically bound to the same verified rigid joint.
    """
    import numpy as np
    from action_contact import at, local
    from mathutils.bvhtree import BVHTree

    surfaces = []
    for side in (-1, 1):
        obj = scene.objects[f"Wanderer | cuff {side}"]
        faces = [
            tuple(f.vertices)
            for f in obj.data.polygons
            if obj.data.materials[f.material_index].name == "tanned"
        ]
        points = at(obj, local(obj))
        surface = BVHTree.FromPolygons(points, faces)
        for i, j in surface.overlap(surface):
            if set(faces[i]).isdisjoint(faces[j]):
                raise ValueError(f"{obj.name}: fingers cross at faces {i}, {j}")
        # The gathered wrist ends on the dark inside binding. The outer
        # sleeve must never show a skin patch through the silk.
        contact = set()
        for mat in obj.data.materials:
            if mat.name == "tanned":
                continue
            shell = [
                tuple(f.vertices)
                for f in obj.data.polygons
                if obj.data.materials[f.material_index] == mat
            ]
            if shell and surface.overlap(BVHTree.FromPolygons(points, shell)):
                contact.add(mat.name)
        if contact != {"deepBand"}:
            raise ValueError(
                f"{obj.name}: wrist must seat only inside the binding: {contact}"
            )
        surfaces.append((surface, points[sorted({i for row in faces for i in row})]))
    (knuckles, _), (_, palm) = surfaces
    near = np.array([v for v in palm if knuckles.find_nearest(v)[3] < 0.004])
    if len(near) < 30 or np.linalg.norm(np.ptp(near, axis=0)) < 0.064:
        raise ValueError("Clasp is balanced on the fingertips")
    print(
        f"Lingxi | left palm covers right knuckles at {len(near)} samples within 4 mm"
    )
