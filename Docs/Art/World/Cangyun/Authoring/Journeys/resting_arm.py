"""Fit a resting hand to a horizontal surface after the robe has settled."""

from math import cos, sin, tau
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
from company import hand
from felines import rigid
from geometry import Model
from palm_fit import frame
from garment import smooth

DOWN = Vector((0, 0, -1))


def on_robe(hand_points, coat, centre):
    """Vertical support against the final garment including the lapels."""
    mesh = coat.data
    tree = BVHTree.FromPolygons([v.co[:] for v in mesh.vertices], [f.vertices[:] for f in mesh.polygons])
    offset = Vector((*centre, 1.0))
    rest = 1.0
    for point in hand_points:
        hit = tree.ray_cast(offset + point, DOWN, rest)
        if hit[0] is not None:
            rest = hit[-1]
    if rest > 0.87:
        raise ValueError("Palm missed the folded robe")
    offset.z += 0.00137 - rest
    return offset


def fall(m, dye, trim, shoulder, elbow, wrist, side, across):
    """Curved links, with a compressed roll where the back touches rock."""
    axis = (wrist - elbow).normalized()
    upper = (elbow - shoulder).normalized()
    fore = elbow.lerp(wrist, 0.839)
    right = upper.cross(axis)
    if right.length < 0.01:
        raise ValueError("Unresolved sleeve plane")
    right.normalize()
    rings = [
        (shoulder, 0.06, 0.0),
        (shoulder.lerp(elbow, 0.269), 0.087, 0.01),
        (shoulder.lerp(elbow, 0.602), 0.091, 0.071),
        (shoulder.lerp(elbow, 0.853), 0.091, 0.216),
        (elbow, 0.083, 0.485),
        (elbow.lerp(fore, 0.231), 0.082, 0.766),
        (elbow.lerp(fore, 0.511), 0.081, 0.97),
        (elbow.lerp(fore, 0.866), 0.079, 1.0),
        (elbow.lerp(fore, 0.933), 0.081, 1.0),
        (fore, 0.077, 1.0),
        (fore - axis * 0.011, 0.066, 1.0),
        (fore - axis * 0.027, 0.026, 1.0),
    ]
    last = None
    for i, (p, r, t) in enumerate(rings):
        normal = upper.lerp(axis, t).normalized()
        other = normal.cross(right)
        row = []
        for j in range(40):
            a = j * tau / 40
            radius = r * (1 + 0.063 * sin(7 * a + side + 1.7 * t) + 0.03 * cos(11 * a - 0.83 * t))
            q = p + radius * (cos(a) * right + sin(a) * other)
            relax = (1.0 - smooth(0.019, 0.083, q.z)) * (1.0 - 0.7 * t if across else 1.0)
            q.x += 0.026 * relax * side
            q.z = 0.0031 + 0.5 * (q.z + (q.z * q.z + 0.000054) ** 0.5)
            row.append(m.point(q))
        if last is not None:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(row)))
            m.join(trim if 7 < i < 11 else dye, last, row)
        last = row


def lay_arms(index, wardrobe, coat, xyz, yaw, motion):
    for side in (-1, 1):
        across = side == (-1, 1, -1)[index]
        label = coat.name + f" | resting {side:+}"
        shoulder = Vector((0.164 * side, 0.533, 0.132))
        if across:
            # Thumb towards the upper chest. The heel remains clear of the sash.
            rotation = frame((-side, -0.226, -0.379), (0.182 * side, 0.069, -1))
            elbow = Vector((0.324 * side, 0.243, 0.088))
        else:
            rotation = frame((0.107 * side, -1, -0.117), (-0.091 * side, 0, -1))
            elbow = Vector((0.323 * side, 0.263, 0.068))
        palm = Model(label + " | hand")
        hand(palm, "porter", Vector(), (0, -1, 0), (0, 0, 1), side, gesture="rest")
        points = [rotation @ Vector(v) for v in palm.points]
        if across:
            wrist = on_robe(points, coat, (0.127 * side, 0.337 + 0.024 * index))
        else:
            wrist = Vector((side * (0.386 + 0.021 * index), -0.016, 0.0043 - min(p.z for p in points)))
        # Align the original forearm rings to the inside of the sleeve.
        # Keep the pads that we fitted unchanged. Bending a second time
        # at the fingertips would undo the support against the robe.
        if across:
            towards = (elbow - wrist).normalized()
            forward = rotation @ Vector((0, 1, 0))
            turn = forward.rotation_difference(towards)
            for i, (_, distance, _) in enumerate(palm.points):
                if distance <= 0:
                    continue
                # Rotate about the wrist centre on the shortest arc.
                weight = smooth(0, 0.052, distance)
                points[i] = Quaternion().slerp(turn, weight) @ points[i]
        palm.points = [tuple(wrist + v) for v in points]
        sleeve = Model(label + " | sleeve")
        fall(sleeve, wardrobe.dye, wardrobe.binding, shoulder, elbow, wrist, side, across)
        for part in (sleeve, palm):
            rigid(part, xyz, yaw, 1, motion)
