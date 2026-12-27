"""Fit a free hand against the actual model rather than a projected mark."""

from bisect import bisect_right
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from arm_ik import FORWARD, UP
from company import hand
from garment import smooth
from geometry import Model

INTO = Vector((0, 1, 0))


def frame(pointing, inward):
    """The flexed palm's X is the direction of curl, -Y follows the fingers."""
    y = (-Vector(pointing)).normalized()
    z = Vector(inward).cross(y)
    if z.length < 0.001:
        raise ValueError("Undefined wrist roll")
    z.normalize()
    return Matrix((y.cross(z), y, z)).transposed().to_quaternion()


def glove(name, side, *, role="dyer", gesture="rest"):
    palm = Model(name + " | palm")
    hand(palm, role, Vector(), FORWARD, UP, side, gesture=gesture)
    roll_wrist(palm, Vector())
    return palm


def roll_wrist(palm, origin):
    # This fitting extends partway along the forearm. Roll the duplicate
    # end under the wrist joint without changing the fingers or thumb.
    for i, vertex in enumerate(palm.points):
        x, y, z = Vector(vertex) - origin
        if y > 0:
            taper = 1 - 0.693 * smooth(0, 0.068, y)
            palm.points[i] = tuple(origin + Vector((x * taper, y * 0.331, z * taper)))


def rest_surface(obj, offset):
    return BVHTree.FromPolygons(
        [v.co + offset for v in obj.data.vertices], [p.vertices[:] for p in obj.data.polygons]
    )


def fit(palm, rotation, x, z, surface, *, clearance=0.00177):
    """Bring the posed pads in from the front, stopping at first contact."""
    finger = [rotation @ Vector(v) for v in palm.points]
    distal = rotation @ Vector(min(palm.points, key=lambda p: p[1]))
    wrist = Vector((x, -0.621, z)) - distal
    travel = 1.0
    for point in finger:
        hit = surface.ray_cast(wrist + point, INTO, travel)
        if hit[0] is not None:
            travel = hit[3]
    if travel >= 0.816:
        raise ValueError("Hand misses contact surface")
    return wrist + INTO * (travel - clearance), rotation


def blend(a, b, t):
    p, q = a
    end, rot = b
    return p.lerp(end, t), q.slerp(rot, t)


def sample(keys, t):
    index = bisect_right([k[0] for k in keys], t) - 1
    if index < 0:
        raise ValueError("Missing initial wrist pose")
    if index == len(keys) - 1:
        return keys[index][1]
    first, a = keys[index]
    last, b = keys[index + 1]
    return blend(a, b, smooth(first, last, t))
