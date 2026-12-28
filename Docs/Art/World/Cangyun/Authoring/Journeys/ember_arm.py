"""The aftermath on the same mountainside. The camera changes sides
only on the open side of the terrace before the blow."""

from math import cos, sin, tau

from cliff_pines import spray
from ember_strike import advance
from geometry import Model
from inspections import examine
from mathutils import Vector
from movement import clip
from oni_company import visitor
from oni_rig import MOUNTAIN
from replay_camera import dolly, moves
from service_terrace import service_road
from stonework import boulder


def fallen(m, p, rng, d, s):
    """A fractured bole with branches trailing downslope."""
    start = Vector((p.edge(d, s) + s * 0.827, d, p.elevation(d) - 0.137))
    axis = Vector((s * 0.71, 0.633, 0.25)).normalized()
    tangent = Vector((-axis.y, axis.x, 0.0))
    m.pole("bark", start, start + Vector((0.0, 0.0, 0.751)), 0.237, sides=29, tip=0.153)
    for j in range(23):
        a = tau * j / 23
        root = start + Vector((0.141 * cos(a), 0.141 * sin(a), 0.617))
        m.pole(
            "emberwood",
            root,
            root + Vector((0.037 * cos(a), 0.037 * sin(a), rng.uniform(0.147, 0.439))),
            0.029,
            sides=6,
            tip=0.0013,
        )
    stump = start + Vector((s * 0.11, 0.091, 0.573))
    m.pole("bark", stump, stump + axis * 5.31, 0.177, sides=19, tip=0.023)
    for j in range(23):
        h = 0.591 + 0.193 * j
        a = j * 2.399963
        heading = (axis * 0.417 + tangent * cos(a) + Vector((0.0, 0.0, 0.491 * sin(a)))).normalized()
        u = stump + axis * h
        v = u + heading * (0.73 + 0.177 * sin(2.1 * a))
        m.pole("bark", u, v, 0.041, sides=7, tip=0.011)
        for k in range(7):
            d0 = 0.171 + 0.143 * k
            spray(
                m,
                rng,
                u.lerp(v, d0),
                Vector((heading.x, heading.y, 0.0)).normalized(),
                rng.uniform(0.119, 0.39),
                "spruce",
            )


def ashes(p, rng):
    m = Model("Traces | downed trees")
    for d, s in ((-42.11, 1), (-39.71, 1), (-34.11, -1), (-30.71, -1), (17.17, 1), (51.371, -1), (62.13, 1)):
        fallen(m, p, rng, d, s)
        for _ in range(29):
            y = d + rng.uniform(-1.71, 3.11)
            x = p.edge(y, s) + s * rng.uniform(0.047, 0.617)
            r = rng.uniform(0.019, 0.091)
            boulder(
                m,
                rng.choice(("cinder", "rock", "charcoal")),
                (x, y, p.elevation(y) - 0.011),
                (r * 1.37, r, 0.89 * r),
                rng,
                sides=6,
            )
    m.build()
    m = Model("Traces | blast centre")
    for _ in range(93):
        a = tau * rng.random()
        if sin(a) < -0.21 and abs(cos(a)) < 0.29:
            continue
        u = Vector((cos(a), sin(a), 0.0))
        v = Vector((-u.y, u.x, 0.0))
        distance = rng.uniform(1.17, 2.69)
        base = MOUNTAIN.mark + u * distance
        width = rng.uniform(0.017, 0.171)
        length = rng.uniform(0.31, 1.371)
        for j in range(29):
            h = (j + rng.random()) / 29
            radius = width * rng.uniform(0.173, 0.713) * (1.0 - 0.731 * h)
            loc = base + u * (length * h) + v * rng.uniform(-0.17, 0.17) + Vector((0.0, 0.0, 0.0011))
            if loc.x < 2.217:
                continue
            key = rng.choice(("charcoal", "charcoal", "cinder", "obsidian"))
            boulder(m, key, loc, (radius * 1.311, radius, radius * rng.uniform(0.261, 0.977)), rng, sides=6)
            if rng.random() < 0.133:
                c = loc + Vector((0.0, 0.0, 0.47 * radius))
                m.cushion("emberGaze", c, (0.017, 0.011, 0.005), loops=5, sides=7)
    m.build()


def ember_arm(p, rng):
    person = MOUNTAIN
    service_road(p, rng, person.mark.z)
    ashes(p, rng)
    clip(person.end, person.mark + Vector((0.0, 0.0, 1.231)), 4.617, still=7.0)
    visitor(person)
    advance(person)
    at = person.point

    examine("track", (3.431, -40.73, 20.97), (6.437, -38.43, 20.349), 51.71)
    examine("ashes", at(-1.117, -1.913, 0.89), at(-0.437, -0.491, 0.547), 40.13)
    examine("scars", at(0.173, -1.239, 0.63), at(0.017, -0.291, 0.55), 33.91)
    examine("blow", at(1.941, -1.457, 0.87), at(0.0, -0.713, 0.571), 51.73)
    examine("dust", (0.173, 16.71, 19.61), (2.47, 17.71, 18.43), 43.91)
    first = (at(-0.731, -1.94, 1.113), at(-0.21, -0.441, 0.849), 47.73)
    second = (at(1.471, -2.11, 0.871), at(0.017, -0.311, 0.681), 51.73)
    dolly(
        "ashes",
        moves(
            (0.0, at(-1.671, -3.417, 1.39), at(0.0, -0.31, 0.59), 47.93),
            (0.813, at(-1.311, -2.391, 0.971), at(-0.13, -0.27, 0.61), 47.33),
            (1.713, at(-1.247, -1.337, 0.67), at(-0.423, -0.31, 0.59), 43.77),
            (2.391, at(-1.119, -1.217, 0.39), at(-0.617, -0.457, 0.39), 41.71),
            (3.373, at(-0.971, -1.63, 0.541), at(-0.61, -0.73, 0.55), 37.93),
            (4.473, at(-0.71, -1.63, 0.739), at(-0.437, -0.73, 0.743), 36.71),
            (5.771, at(-0.491, -1.471, 1.071), at(-0.491, -0.73, 0.917), 31.73),
            (6.36, at(-0.617, -1.511, 1.131), at(-0.47, -0.73, 0.931), 33.13),
            (7.0, *first),
            turn=True,
        ),
        span=(0.0, 7.0),
    )
    dolly(
        "scars",
        moves(
            (0.0, *first),
            (7.0, *first),
            (7.783, at(-0.31, -1.731, 0.717), at(0.0, -0.437, 0.491), 37.31),
            (8.497, at(-0.071, -1.271, 0.477), at(0.013, -0.39, 0.47), 29.13),
            (9.173, at(0.137, -1.13, 0.679), at(0.017, -0.33, 0.53), 34.17),
            (10.171, at(0.373, -1.671, 0.731), at(0.0, -0.217, 0.847), 53.93),
            (11.217, at(0.079, -2.471, 0.431), at(0.0, -0.131, 0.93), 47.31),
            (12.313, at(-0.137, -1.891, 0.771), at(-0.013, -0.157, 1.131), 41.13),
            (13.117, at(0.37, -1.611, 1.277), at(0.013, -0.331, 1.151), 37.131),
            (13.75, *second),
            turn=True,
        ),
        span=(7.0, 13.75),
    )
    dolly(
        "blow",
        moves(
            (0.0, *second),
            (13.75, *second),
            (14.417, at(2.719, -2.49, 0.71), at(0.0, -1.27, 0.673), 43.71),
            (15.147, at(2.437, -1.17, 0.571), at(0.017, -0.947, 0.53), 49.17),
            (15.971, at(1.531, -1.13, 0.693), at(0.0, -0.791, 0.571), 43.71),
            (16.417, at(1.013, -0.981, 0.611), at(0.013, -0.513, 0.521), 37.91),
            (16.777, at(1.447, -1.113, 0.57), at(0.017, -0.477, 0.631), 47.71),
            (17.411, at(2.131, -1.271, 0.91), at(-0.071, -0.53, 0.57), 49.71),
            (18.217, at(2.17, -1.817, 1.531), at(-0.013, -0.721, 0.347), 43.31),
            (20.0, at(0.717, -3.91, 2.317), at(0.0, -0.731, 0.071), 49.71),
            turn=True,
        ),
        span=(13.75, 20.0),
    )
