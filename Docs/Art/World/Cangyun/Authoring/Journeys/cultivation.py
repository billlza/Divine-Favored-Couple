"""Chapter 273. Two end-to-end currents within a single, closed membrane.

The seated portrait and the skin of the cocoon have different pivots.
All distances are under the final Blender transforms, in metres.
"""

from math import cos, pi, sin, tau

import bpy
from chen_portrait import portrait
from civilian import person
from court_dress import lashes
from felines import rigid
from garment import smooth
from geometry import Model, light
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from movement import joint
from orchid import DATES, END, ZERO
from orchid_garden import COURT

CENTRE = Vector((5.317, 31.047, 7.313))
LEVEL = COURT + 0.43
CHAIR = Vector((CENTRE.x + 0.203, CENTRE.y + 0.021, LEVEL - 0.00287))
RADIUS = (0.914, 0.851, 1.013)
YAW = -1.463
SECOND = 9.25


def contemplation(name, base, yaw, drop, look, glazed):
    axis = joint(name + " | seated", base, [(t, ZERO, (0, 0, yaw)) for t in (0, END)])
    h = 1.568 - drop
    pivot = Vector(base) + Vector((0, -0.022, h - 0.107))
    keys = []
    for t in DATES:
        bow = smooth(10.117, 12.793, t)
        steady = smooth(14.141, 17.31, t)
        pitch = look[0] + 0.17 * bow - 0.093 * steady + 0.013 * sin(1.637 * t)
        keys.append((t, ZERO, (pitch, look[1], look[2] + 0.071 * (bow - steady))))
    neck = joint(name + " | inbreath", pivot, keys, parent=axis)
    if glazed:
        raise ValueError("Chen is not wearing spectacles here")
    head = portrait(name, base, h)
    head.attach(neck, ((0, 0.259), (SECOND, 0.259), (10.61, 0.527), (11.14, 1), (END, 1)))
    lashes(head)


def dais():
    m = Model("Cultivation | steps and cushion")
    base = (CENTRE.x, CENTRE.y, COURT)
    m.lathe("grey", base, [(1.427, -0.012), (1.427, 0.111), (1.371, 0.136), (1.313, 0.14)], sides=64)
    m.lathe(
        "ebony",
        base,
        [(1.287, 0.14), (1.31, 0.204), (1.167, 0.304), (1.149, 0.351), (1.213, 0.398), (1.191, 0.43)],
        sides=72,
    )
    for r, z in ((1.358, 0.135), (1.236, 0.249), (1.217, 0.399), (1.057, 0.43), (0.911, 0.43)):
        m.hoop("bronze", Vector(base) + Vector((0, 0, z)), r, 0.0067, sides=81)
    m.lathe(
        "ebony",
        CHAIR,
        [(0.237, 0), (0.25, 0.063), (0.21, 0.112), (0.207, 0.281), (0.269, 0.308)],
        sides=51,
        oval=0.837,
    )
    m.lathe(
        "velvet", CHAIR, [(0.257, 0.304), (0.281, 0.313), (0.268, 0.363), (0.23, 0.36887)], sides=57, oval=0.81
    )
    m.build()


def meridians(name, rng):
    """Trace branches over the actual jacket rather than drawing in screen space."""
    body = bpy.context.scene.objects[name].data
    surface = BVHTree.FromPolygons([v.co for v in body.vertices], [p.vertices[:] for p in body.polygons])
    seam = Model(name + " | dark veins")

    def touch(x, z):
        point = surface.ray_cast((x, -0.197, z), (0, 1, 0), 0.178)[0]
        if point is None:
            raise ValueError(f"Chest has no support at {x}, {z}")
        return point - Vector((0, 0.00059, 0))

    for side in (-1, 1):
        for k in range(3):
            line = []
            phase = rng.uniform(0, tau)
            for j in range(41):
                u = j / 40
                x = 0.024 + 0.0261 * k + 0.037 * u + 0.011 * sin(11 * u + phase)
                z = 0.703 + u * (0.25 - 0.019 * k)
                line.append(touch(side * x, z))
            seam.cable("ink", line, 0.0041, end_radius=0.00073, sides=6)
            for j in (7, 13, 27):
                p = line[j]
                offset = rng.uniform(0.016, 0.031)
                branch = [
                    touch(p.x + side * offset * u, p.z + u * 0.018 + 0.003 * sin(9 * u))
                    for u in (0, 0.191, 0.412, 0.713, 1)
                ]
                seam.cable("ink", branch, 0.0019, end_radius=0.00037, sides=5)
    veil = joint(
        name + " | spreading", CHAIR, [(t, ZERO, ZERO) for t in (0, END)], appearance=(9.719, 11.387, END, END)
    )
    rigid(seam, CHAIR, YAW, 1, veil)


def current(m, key, shift, rng):
    """A tuft of curved, tapered filaments. Both cores share endpoints
    and a plane. No flat cut face where head and tail meet.
    """

    def centre(u):
        a = shift + pi * u
        r = 0.565 + 0.031 * sin(4 * a + 0.17)
        return Vector((r * cos(a), r * sin(a), 0.223 * sin(a + 0.917) + 0.038 * cos(3 * a)))

    def fibre(path, sides, radius, phase):
        start = len(m.points)
        m.cable(key, path, radius, sides=sides)
        for idx in range(start, len(m.points)):
            ring = (idx - start) // sides
            u = ring / (len(path) - 1)
            bulge = 0.137 + 0.83 * sin(pi * u**2.431) ** 0.63
            flare = 1.0 + 0.27 * sin(9.71 * u + phase)
            at = path[ring]
            m.points[idx] = tuple(at.lerp(Vector(m.points[idx]), bulge * flare))
            m.chart[idx] = (u, phase / tau)

    fibre([centre(j / 96) for j in range(97)], 9, 0.012, 0)
    for j in range(22):
        phase = tau * j / 22
        stream = []
        width = rng.uniform(0.021, 0.077)
        for i in range(73):
            u = 0.003 + 0.991 * i / 72
            f = 7.39 * u + phase + 0.41 * sin(13 * u + phase)
            radial = Vector((cos(shift + pi * u), sin(shift + pi * u), 0))
            r = width * sin(pi * u**1.431) ** 0.79
            pt = centre(u) + r * (radial * cos(f) + Vector((0, 0, sin(f))))
            stream.append(pt)
            if rng.random() < 0.072:
                pos = pt + radial * rng.uniform(0.0047, 0.043)
                tangent = (centre(u + 0.003) - centre(u - 0.003)).normalized()
                m.cable(
                    key,
                    [pos, pos + rng.uniform(0.006, 0.037) * tangent],
                    rng.uniform(0.00091, 0.0021),
                    end_radius=0.00061,
                    sides=4,
                )
        fibre(stream, 5, rng.uniform(0.00169, 0.0057), phase)


def enclose(rng):
    boundary = joint(
        "Cocoon | rise", CENTRE, [(t, ZERO, ZERO) for t in (0, END)], appearance=(11.01, 11.117, END, END)
    )
    m = Model("Cocoon | membrane")
    m.cushion("coalescence", ZERO, RADIUS, loops=49, sides=96)
    rigid(m, CENTRE, 0, 1, boundary)
    keys = []
    for t in DATES:
        u = max(t - SECOND, 0)
        angle = 0.713 * u + 0.167 * u * u - 0.015 * max(u - 6, 0) ** 3
        keys.append((t, ZERO, (0, 0, angle)))
    rotor = joint("Cocoon | tail to head", CENTRE, keys, appearance=(9.61, 11.641, END, END))
    for shift, key, name in ((0, "heavenThread", "dragon"), (pi, "beastThread", "beast")):
        m = Model(f"Cocoon | {name} current")
        current(m, key, shift, rng)
        rigid(m, CENTRE, 0, 1, rotor)


def cultivation(rng):
    dais()
    name = "Chen | cultivation"
    person(
        name,
        CHAIR,
        YAW,
        rng,
        seated=True,
        pose="at_rest",
        hood=True,
        coat="nightWool",
        look=(0.051, 0.014, -0.031),
        seated_fit=contemplation,
    )
    meridians(name, rng)
    enclose(rng)
    light(
        "Cultivation | returning warmth", (4.386, 30.317, 7.873), 2.47, color=(1.139, 0.757, 0.569), landmark=True
    )
