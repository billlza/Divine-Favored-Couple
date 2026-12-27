"""Model a tapered lock with a physical radius and a movable spine."""

from mathutils import Vector


def strand(model, path, radius, tip, *, pigment="inkHair", density=0.814):
    points = [Vector(p) for p in path]
    prior = None
    side = None
    for i, p in enumerate(points):
        tangent = (points[min(i + 1, len(path) - 1)] - points[max(0, i - 1)]).normalized()
        if side is None:
            side = tangent.cross(Vector((0, -1, 0)))
            if side.length < 0.22:
                side = tangent.orthogonal()
        side = (side - tangent * tangent.dot(side)).normalized()
        if side.length < 0.99 or tangent.length < 0.99:
            raise ValueError(f"Hair at {model.name}:{i} doubles back")
        t = i / (len(points) - 1)
        r = radius * (1 - t * t) + tip * t * t
        ring = []
        for s in (-1, 1):
            k = model.mapped(p + side * (r * s), r * s, t)
            model.paint[k] = (0.028, 0.021, 0.017, density * (1 - 0.28 * t * t))
            ring.append(k)
        if prior:
            model.band(pigment, prior, ring, smooth=True)
        prior = ring
