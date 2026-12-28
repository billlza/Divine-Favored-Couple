"""One curved blade with both support patches in its own rigid frame."""

from math import cos, sin, tau

from geometry import Model
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from palm_fit import frame
from rite_marks import RACK


def blade():
    m = Model("Rite | blade")
    # Mild taper, a thick back ridge and a changing temper line near
    # the polished edge. The last few centimetres turn up into the point.
    last = None
    for j in range(159):
        t = j / 158
        x = 0.129 - 0.957 * t
        nose = max(0.0, (t - 0.923) / 0.077)
        c = 0.047 * t * t + 0.013 * nose * nose
        span = (0.021 - 0.0041 * t) * (1.0 - 0.93 * nose * nose)
        h = (0.0043 - 0.0013 * t) * (1.0 - 0.91 * nose * nose)
        mist = 0.64 + 0.059 * sin(117 * t) + 0.047 * cos(49 * t)
        ring = [
            m.point((x, c + u * span, v * h))
            for u, v in (
                (1.0, -0.61),
                (1.0, 0.61),
                (0.391, 1.0),
                (-mist, 0.53),
                (-1.0, 0.027),
                (-1.0, -0.027),
                (-mist, -0.53),
                (0.391, -1.0),
            )
        ]
        if last:
            for i, key in enumerate(
                ("blade", "silver", "blackSteel", "blade", "silver", "silver", "silver", "blade")
            ):
                m.smooth.append(len(m.faces))
                m.face(key, last[i - 1], last[i], ring[i], ring[i - 1])
        else:
            m.face("blade", *reversed(ring))
        last = ring
    m.face("silver", *last)
    m.pole("blackSteel", (0.113, 0, 0), (0.539, 0, 0), 0.017, 0.0147, sides=17)
    # Alternating crossings keep the dark leather diamonds visible
    # between the two windings.
    for s in (-1, 1):
        # Cross the binding in alternate directions. Local height
        # switches every half turn so the cords weave over and under.
        braid = []
        for j in range(337):
            t = j / 336
            phase = tau * 12 * t
            a = phase * s
            r = 0.0191 - 0.0023 * t + 0.00181 * s * cos(phase)
            braid.append((0.137 + 0.379 * t, r * cos(a), r * sin(a)))
        m.cable("ebony", braid, 0.00373, sides=8)
    for j in range(11):
        x = 0.153 + 0.03159 * j
        m.cushion("bronze", (x, 0.0, 0.01697 - 0.00167 * j / 11), (0.0047, 0.0037, 0.00131), loops=6, sides=11)
    for x, w, r, key in (
        (0.099, 0.018, 0.024, "bronze"),
        (0.117, 0.011, 0.067, "blackSteel"),
        (0.128, 0.013, 0.023, "bronze"),
        (0.511, 0.029, 0.019, "bronze"),
    ):
        m.pole(key, (x, 0.0, 0.0), (x + w, 0.0, 0.0), r, sides=32)
    for x in (0.116, 0.129):
        for i in range(9):
            a = tau * i / 9
            y, z = 0.047 * cos(a), 0.047 * sin(a)
            m.cable(
                "bronze",
                [(x, y + 0.013 * cos(tau * j / 17), z + 0.013 * sin(tau * j / 17)) for j in range(17)],
                0.00161,
                sides=6,
                closed=True,
            )
    return m


def cradle(steel, palm, side):
    """Raise one upturned hand to first contact, then retain that local fit.
    A face intersection query also covers edges passing between the pads.
    """
    q = frame((-0.073 * side, -1.0, 0.103), (0.073 * side, 0.13, 1.0))
    x = 0.267 * side
    y = 0.106 if side > 0 else 0.123

    def hand(h):
        p = Vector((x, y, h))
        return BVHTree.FromPolygons([p + q @ Vector(v) for v in palm.points], palm.faces)

    lo = -0.143
    for i in range(1, 72):
        hi = lo + 0.003
        if hand(hi).overlap(steel):
            break
        lo = hi
    else:
        raise ValueError("No support under the sword")
    for _ in range(17):
        h = (lo + hi) / 2
        if hand(h).overlap(steel):
            hi = h
        else:
            lo = h
    return Vector((x, y, lo - 0.00071)), q


def stand(steel):
    """Cantilevered brackets keep the uprights outside the sleeve arc."""
    m = Model("Rite | rests")
    for side in (-1, 1):
        x = 0.491 * side
        post = 0.677 * side
        d = 0.021 if side < 0 else 0.0
        y = RACK.y + d
        # Both windings on the hilt project lower than the central shaft.
        # Measure the full width of each support against that fitted shape.
        hits = []
        for i in range(-13, 14):
            for j in range(-13, 14):
                hit = steel.ray_cast((x + i * 0.0012, d + j * 0.0012, -0.131), (0.0, 0.0, 1.0), 0.211)[0]
                if hit is not None:
                    hits.append(hit.z)
        if not hits:
            raise ValueError("No blade above the rest")
        p = RACK.z + min(hits) - 0.00093
        m.box("ebony", (post, y, 0.033), (0.097, 0.377, 0.066))
        m.pole("ebony", (post, y, 0.031), (post, y, p - 0.019), 0.029, 0.017, sides=11)
        for h in (0.119, 0.719, p - 0.109):
            m.pole("bronze", (post, y, h), (post, y, h + 0.023), 0.031, sides=13)
        m.pole("bronze", (post, y, p - 0.141), (0.543 * side, y, p - 0.023), 0.0091, sides=11)
        m.box("ebony", ((x + post) * 0.5, y, p - 0.029), (0.221, 0.049, 0.028))
        m.box("deepBand", (x, y, p - 0.009), (0.031, 0.031, 0.018))
    return m
