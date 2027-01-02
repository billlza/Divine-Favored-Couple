"""A silk corner raised at the left pinch. The returning lip is a
woven fold with a different normal on either side of the thread."""

from math import cos, pi, sin, tau

from garment import smooth
from geometry import Model
from mathutils import Vector
from movement import FPS, bind, joint
from needle_pose import (
    AXIS,
    DRAW,
    END,
    ENTRY,
    FIXED,
    HOME,
    NORMAL,
    TAIL,
    TURN,
    mirror,
    orientation,
    stage,
    stitches,
)

ZERO = (0.0, 0.0, 0.0)
PIN_NORMAL = orientation(-1) @ mirror(NORMAL, -1)


def fabric(u, v):
    # u, v in metres across and down from the held corner.
    # The grain is tangent to the two pads where they pinch together.
    x = FIXED.x + u
    y = FIXED.y - v
    n = PIN_NORMAL
    z = FIXED.z - (n.x * u - n.y * v) / n.z
    loose = smooth(0.019, 0.137, v)
    x += loose * (0.027 + 0.013 * sin(v * 17.9 + u * 38.0))
    crease = smooth(0.017, 0.054, u)
    # Meet the upper stitched hole without a jump at the carried edge.
    actual = FIXED.z - (n.x * (ENTRY.x - FIXED.x) + n.y * (ENTRY.y - FIXED.y)) / n.z
    z += (ENTRY.z - actual) * crease
    z += loose * (
        -0.176
        + 0.017 * sin(111.0 * u + 17.0 * v)
        + 0.009 * sin(163.0 * u - 27.0 * v)
        + 0.021 * cos(37.0 * v + 24.0 * u)
    )
    y += loose * (0.011 * sin(49.0 * u + 0.217) + 0.013 * sin(12.0 * v + 37.0 * u))
    return Vector((x, y, z))


def handkerchief():
    m = Model(SWATCH)
    last = None
    for j in range(61):
        v = -0.004 + 0.237 * (j / 60.0) ** 1.31
        row = []
        for i in range(62):
            u = -0.002 + (0.103 + 0.073 * smooth(0.081, 0.157, v)) * i / 61
            p = fabric(u, v)
            row.append(m.mapped(stage(p), u * 2.73, v * 2.73))
        if last:
            m.band("frostBrocade" if j > 3 else "tideWeave", last, row, smooth=True)
        last = row
    return m


THREAD = "Mending | paying out"
NEEDLE = "Mending | silver"
SWATCH = "Mending | silk in hand"
EYE = HOME - AXIS * TAIL
METAL_RADIUS = 0.000387
PULL_RADIUS = 0.00031


def instrument():
    # Shaft, tapered point and a flattened eye with an actual opening.
    tool = Model(NEEDLE)
    a = stage(HOME)
    axis = (stage(HOME + AXIS) - a).normalized()
    tangent = axis.cross(Vector((0.0, 1.0, 0.0))).normalized()
    eye = stage(EYE)
    radius = METAL_RADIUS
    tool.pole("silver", eye + axis * 0.00271, a + axis * 0.0173, radius, radius * 0.89, sides=13)
    tool.pole("silver", a + axis * 0.0173, a + axis * 0.02317, radius * 0.91, 0.000053, sides=13)
    loop = [
        eye + axis * (0.00313 * cos(tau * i / 41)) + tangent * (0.00131 * sin(tau * i / 41)) for i in range(41)
    ]
    tool.cable("brassThread", loop, 0.000313, sides=9, closed=True)
    sequence = []
    for i in range(1 + round(END * FPS)):
        t = i / FPS
        lift, slack = stitches(t)
        sequence.append((t, stage(HOME + lift * DRAW + slack * TURN) - a, ZERO))
    bind(tool.build(), joint("Mending | raise", a, sequence))


def path(a, b, u):
    end = EYE + DRAW * a + TURN * b
    # Lift removes the loose loop first. Between pulls, the slack
    # falls in front of the swatch and curves towards the needle eye.
    sag = sin(pi * u) * (0.009 * (1.0 - a) + 0.037 * b + 0.0037)
    return ENTRY.lerp(end, u) + Vector((0.121 * sag, -0.51 * sag, -sag))


def strand(a, b):
    strand = Model(THREAD)
    last = None
    n = 53
    for i in range(n + 1):
        u = i / n
        point = stage(path(a, b, u))
        dv = (stage(path(a, b, u + 0.001)) - stage(path(a, b, u - 0.001))).normalized()
        across = Vector((1.0, -1.0, 0.0)).cross(dv).normalized()
        section = dv.cross(across)
        if across.length < 0.99 or section.length < 0.99:
            raise ValueError("Degenerate thread frame")
        row = []
        for j in range(8):
            v = tau * j / 8
            p = point + PULL_RADIUS * (across * cos(v) + section * sin(v))
            row.append(strand.mapped(p, u, j / 8))
        if last:
            strand.band("jade", last + [last[0]], row + [row[0]], smooth=True)
        last = row
    return strand


def stitch():
    mesh = strand(0.0, 0.0).build()
    bind(mesh, joint("Mending | tension", stage(ENTRY), [(0.0, ZERO, ZERO), (END, ZERO, ZERO)]))
    mesh.shape_key_add(name="Basis", from_mix=False)
    for index, (key, target) in enumerate((("Gather", strand(1.0, 0.0)), ("Settle", strand(0.0, 1.0)))):
        value = mesh.shape_key_add(name=key, from_mix=False)
        for vertex, point in zip(value.data, target.points, strict=True):
            vertex.co = point
        for i in range(1 + round(END * FPS)):
            value.value = stitches(i / FPS)[index]
            value.keyframe_insert("value", frame=i + 1)


def embroidery():
    m = handkerchief()
    # Separate running stitches. Leave part of the fold unfinished.
    for i in range(21):
        u = 0.007 + 0.00357 * i

        def at(t, start=u):
            p = fabric(start + 0.00283 * t, 0.012)
            return stage(p + PIN_NORMAL * (0.00029 + 0.00053 * sin(pi * t)))

        m.cable("jade", [at(k / 5.0) for k in range(6)], 0.00037, sides=6)
    m.build()
    instrument()
    stitch()
