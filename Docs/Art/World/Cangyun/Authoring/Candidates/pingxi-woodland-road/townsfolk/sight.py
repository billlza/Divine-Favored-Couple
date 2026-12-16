"""Independent checks on the four lids, both eye globes and the actual face mesh."""

import numpy as np
from landscape import require
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .eyelids import CLOSED, SWEEP, TIMING


def coordinates(vertices):
    points = np.empty((len(vertices), 3), np.float32)
    vertices.foreach_get("co", points.ravel())
    return points.astype(float)


def surface(obj, points):
    return BVHTree.FromPolygons(points.tolist(), [list(p.vertices) for p in obj.data.polygons])


def close(lid, axis, fraction):
    """Evaluate the hinge before the rigid turn of the whole head."""
    pivot = np.asarray(lid["blink_pivot"])
    points = coordinates(lid.data.vertices)
    sweep = np.empty(len(points), np.float32)
    lid.data.attributes[SWEEP].data.foreach_get("value", sweep)
    require(np.isfinite(sweep).all() and np.max(np.abs(sweep)) < 1.25, "Invalid lid rotation")
    offset = points - pivot
    radial = offset - (offset @ axis)[:, None] * axis
    turn = fraction * sweep[:, None]
    result = points + (np.cos(turn) - 1) * radial + np.sin(turn) * np.cross(axis, radial)
    if fraction == 1:
        key = lid.data.shape_keys.key_blocks[CLOSED]
        require(key.value == 0. and np.max(np.abs(result - coordinates(key.data))) < .000001,
                f"Arc differs from the sculpted closure of {lid.name}")
    return result


def check_blink(root):
    """Count the exposed corneal samples from front and either side. No iris may peek through closed lids."""
    role, yaw = root["resident"], root["face_yaw"]
    eyes = [obj for obj in root.children if obj.get("detail") == "Hazel eye"]
    lids = [obj for obj in root.children if "blink_pivot" in obj]
    face, = (obj for obj in root.children if obj.get("detail") == "Face and neck")
    require(len(eyes) == 2 and len(lids) == 4 and len({tuple(obj["blink_pivot"]) for obj in lids}) == 1,
            f"Incomplete or unaligned eyelids for {role}")
    require(all(np.allclose(obj["blink_timing"], TIMING[role]) and obj.get("looks_at_road") for obj in lids),
            f"Invalid timing or unbound lid on {role}")
    skin = surface(face, coordinates(face.data.vertices))
    axis = np.array([np.cos(yaw), np.sin(yaw), 0.])
    rays = [Vector((np.sin(yaw + angle), -np.cos(yaw + angle), .018)).normalized() for angle in (-.53, 0., .53)]
    samples = [coordinates(eye.data.vertices) for eye in eyes]
    seen = []
    for fraction in (0., .3, .6, .85, 1.):
        cover = [skin, *(surface(o, close(o, axis, fraction)) for o in lids)]
        counts = []
        for ray in rays:
            for points in samples:
                visible = 0
                for p in points:
                    origin = Vector(p) + .12 * ray
                    if all(b.ray_cast(origin, -ray, .119965)[0] is None for b in cover):
                        visible += 1
                counts.append(visible)
        seen.append(counts)
    require(min(seen[0]) > 100 and np.all(np.diff(seen, axis=0) < 0) and not any(seen[-1]),
            f"Incomplete or non-monotone blink on {role}: {seen}")
    return {"open": seen[0], "closed": seen[-1]}
