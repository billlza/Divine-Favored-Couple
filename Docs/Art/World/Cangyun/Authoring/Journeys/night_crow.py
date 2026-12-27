"""A hooked, feathered silhouette circling above the graves.
The descending point is the parent of the shadow. The wrist and body
can pitch into the cut without moving its tip off the measured blade.
"""

from math import sin, cos, pi, tau
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from civilian import tube
from felines import rigid
from geometry import Model
from garment import smooth
from movement import FPS, joint
from night_blade import END, HIT, RELEASE, sword_axis, UP
from white_cranes import feather

ZERO = (0, 0, 0)
ONYX = ("featherInk", "night", "wingBlue", "featherInk", "wingBlue")
WING = Vector((0.276, 1.611, 0.826))


def hook(m, root, tip, bend, key):
    a, b, c = map(Vector, (tip, bend, root))
    spine = []
    for i in range(25):
        u = i / 24
        p = (1 - u) ** 2 * a + 2 * u * (1 - u) * b + u * u * c
        spine.append((p, 0.0021 + 0.034 * u**0.891))
    tube(m, key, spine, sides=13)
    for s in (-1, 1):
        m.cable(
            "blade", [p + Vector((s * r * 0.91, 0, 0)) for p, r in spine[2:]], 0.0029, sides=5, end_radius=0.0043
        )


def hand(m):
    # One cutting point and three supporting digits with separate claws.
    m.cushion("night", (0.039, 0.389, 0.311), (0.197, 0.236, 0.107), sides=29, loops=12)
    for j in (-1, 0, 1):
        x = j * 0.121
        z = 0.231
        lower = (x, 0.169, z)
        tube(
            m,
            "featherInk",
            [
                ((0.52 * x, 0.461, 0.321), 0.061),
                ((0.89 * x, 0.281, 0.337), 0.058),
                ((x, 0.181, 0.327), 0.051),
                (lower, 0.043),
            ],
            sides=17,
        )
        for h in (0.271, 0.292, 0.313):
            m.hoop("wingBlue", (x, 0.181, h), 0.051, 0.0049, sides=14)
        hook(m, lower, (x * 1.264, 0.089 * abs(j), 0.063 * abs(j)), (x, 0.025, 0.213), "blackSteel")
    m.pole("night", (0.144, 0.426, 0.294), (0.217, 0.346, 0.167), 0.063, 0.046)
    hook(m, (0.217, 0.346, 0.167), (0.159, 0.297, 0.052), (0.227, 0.193, 0.099), "blackSteel")


def shroud(m, rng):
    tube(
        m,
        "featherInk",
        [((0.014, 0.404, 0.341), 0.113), ((-0.189, 0.847, 0.64), 0.142), ((-0.138, 1.42, 0.861), 0.219)],
        sides=29,
    )
    # Work downward from the shoulder with overlapping rows of coverts.
    for j in range(29):
        u = j / 29
        a = tau * u
        start = Vector((-0.131 + 0.201 * sin(a), 1.516, 0.829 + 0.163 * cos(a)))
        feather(
            m, ONYX[j % 5], start, start + Vector((0.112 * sin(a), -0.631, 0.087 * cos(a) - 0.138)), 0.063, 0.041
        )
    m.cushion("night", (0.237, 1.828, 0.627), (0.531, 0.694, 0.481), sides=37, loops=17)
    m.cushion("featherInk", (0.251, 1.47, 0.933), (0.381, 0.358, 0.357), sides=38, loops=16)
    # Far arm reaches back to balance the striking claw.
    tube(
        m,
        "featherInk",
        [
            ((0.537, 1.461, 0.79), 0.188),
            ((0.97, 1.637, 0.549), 0.151),
            ((1.132, 1.596, 0.317), 0.131),
            ((1.181, 1.511, 0.191), 0.091),
        ],
        sides=21,
    )
    for j in (-1, 0, 1):
        x = 1.182 + 0.068 * j
        hook(m, (x, 1.518, 0.232), (x, 1.581, -0.12 + 0.021 * j), (x + 0.019, 1.337, 0.06), "featherInk")
    for i in range(63):
        u = (i - 31) * 0.031
        h = rng.uniform(-0.17, 0.12)
        feather(
            m,
            rng.choice(ONYX),
            (0.237 + 0.421 * u, 1.69, 0.667 + h),
            (0.213 + 0.918 * u, 3.131 + 0.44 * (1 - u * u) + rng.uniform(0, 0.39), 0.096 + h - 0.311 * u * u),
            0.14,
            rng.uniform(0.013, 0.147),
        )
    # Two visible boot lines below a tattered train.
    for s in (-1, 1):
        tube(
            m,
            "night",
            [
                ((0.26 + s * 0.209, 1.867, 0.416), 0.183),
                ((0.224 + 0.276 * s, 2.574, 0.073), 0.114),
                ((0.27 + s * 0.333, 3.167, -0.099), 0.092),
                ((0.27 + s * 0.328, 3.379, -0.201), 0.047),
            ],
        )


def mask(m, rng):
    c = Vector((0.267, 1.171, 1.123))
    m.cushion("night", c, (0.269, 0.317, 0.309), sides=36, loops=18)
    m.cushion("featherInk", c + Vector((0, -0.203, -0.051)), (0.231, 0.168, 0.241), sides=36, loops=17)
    for s in (-1, 1):
        # Ridged dark mask and a single narrow, pale reflection.
        eye = c + Vector((s * 0.091, -0.352, -0.041))
        m.cushion("bloodIris", eye, (0.049, 0.018, 0.013), sides=18, loops=7)
        m.cable(
            "blackSteel",
            [
                c + Vector((s * a, d, h))
                for a, d, h in (
                    (0.007, -0.366, -0.043),
                    (0.088, -0.349, -0.012),
                    (0.183, -0.271, 0.033),
                    (0.241, -0.156, 0.073),
                )
            ],
            0.031,
            end_radius=0.061,
            sides=9,
        )
        for i in range(39):
            a = rng.uniform(-0.66, 0.731)
            p = c + Vector((s * (0.187 + 0.04 * cos(a)), a * 0.21, 0.197 * sin(a * 1.9)))
            feather(
                m,
                rng.choice(ONYX),
                p,
                p + Vector((s * rng.uniform(0.014, 0.176), rng.uniform(0.281, 0.463), a * 0.287)),
                0.053,
                0.038,
            )
    tube(
        m,
        "blackSteel",
        [
            (c + Vector(v), r)
            for v, r in [
                ((0, -0.281, -0.03), 0.082),
                ((0, -0.38, -0.112), 0.061),
                ((0, -0.429, -0.211), 0.026),
                ((0, -0.389, -0.291), 0.004),
            ]
        ],
        sides=10,
    )


def plumage(inner, outer, side, rng):
    # A flexible secondary fan at the elbow, then separate primaries
    # turning about the wrist with a short lag.
    def point(x, y, h):
        return WING + Vector((x * side, y, h))

    elbow = point(0.971, 0.181, 0.361)
    wrist = point(1.792, -0.26, 0.241)
    tube(
        inner,
        "featherInk",
        [(point(0.09, 0, 0), 0.274), (point(0.516, -0.031, 0.227), 0.226), (elbow, 0.163), (wrist, 0.107)],
        sides=29,
    )
    for row in range(3):
        for i in range(24):
            u = i / 23
            a = 0.11 + u * 1.743
            p = point(a, 0.114 * sin(u * pi * 1.13) - 0.161 * u * u, 0.28 * sin(u * 2.14) + 0.117 * row)
            b = p + Vector((side * (0.48 * u - 0.241), 1.461 - 0.361 * row - 0.43 * u, -0.073 - 0.28 * u))
            feather(inner, rng.choice(ONYX), p, b, 0.133 - 0.013 * row, 0.119 + 0.041 * row)
    for row in range(3):
        for i in range(14):
            u = i / 13
            slope = -0.353 + u * 1.821
            size = 1.714 - 0.376 * row + 0.263 * sin(u * pi * 1.62)
            a = wrist + Vector((0.134 * side * u, 0.041 + u * 0.379, 0.083 * row))
            b = a + Vector((side * size * cos(slope), size * sin(slope), -0.071 - 0.321 * u + 0.101 * row))
            feather(outer, rng.choice(ONYX), a, b, 0.149 - 0.019 * row, 0.188 - 0.03 * row)
    return wrist


def path(i, contacts):
    t = i / FPS
    if t < HIT:
        u = min(1, t / HIT)
        travel = HIT - t
        arc = sin(pi * u)
        p = contacts[0] + Vector(
            (7.641 * arc * arc - 4.781 * (1 - u), travel * (2.86 + 1.761 * u), travel * (1.67 + 2.076 * u))
        )
        return p, (0.351 * arc, -0.509 * arc * arc, 0.44 * arc)
    if t <= RELEASE:
        return contacts[i - round(HIT * FPS)], ZERO
    u = t - RELEASE
    rear = smooth(0, 3.467, u)
    cast = smooth(0.831, 4.27, u)
    p = contacts[-1] + Vector(
        (-13.76 * rear - 16.66 * cast, 2.01 * u + 3.99 * rear, 4.634 * u - 0.39 * u * u + 3.021 * rear)
    )
    return p, (0.61 * sin(3.16 * rear), -0.671 * sin(3.141 * rear), -2.19 * rear)


def edge_contacts(body, claw):
    scene = bpy.context.scene
    surface = BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices[:] for p in body.data.polygons])
    pivot, rotation = sword_axis(0)
    axis = rotation @ UP
    # The blade presents its ridge to the incoming claw. Ray cast from
    # the far side to avoid a gap proportional to the thickness of the steel.
    result = []
    normal = Vector((0, 1, 0.37)).normalized()
    try:
        for i in range(round(HIT * FPS), round(RELEASE * FPS) + 1):
            scene.frame_set(i + 1)
            world = body.matrix_world
            direction = -(world.to_3x3().inverted() @ normal)
            p = surface.ray_cast(pivot + axis * 0.637 - direction * 0.39, direction, 0.621)[0]
            if p is None:
                raise ValueError("Talon missed cutting edge")
            # A centre-line hit still hides the thickness of the outer
            # keratin ridge. Sweep its whole tip to first visible contact.
            inverse = world.to_3x3().inverted()
            point = p - direction * 0.101
            run = 0.19
            for vertex in claw.points:
                if vertex[1] > 0.164 or vertex[2] > 0.151:
                    continue
                dist = surface.ray_cast(point + inverse @ Vector(vertex), direction, run)[3]
                if dist is not None:
                    run = dist
            if run > 0.104:
                raise ValueError("No part of the claw touched the blade")
            result.append(world @ (point + direction * (run - 0.00179)))
    finally:
        scene.frame_set(scene["chapter_still"])
    print("Clash |", result[0], result[-1])
    return result


def descent(body, rng):
    claw = Model("Night crow | hook")
    hand(claw)
    contacts = edge_contacts(body, claw)
    sparks(contacts[0], rng)
    begin = contacts[0]
    heading = []
    head = []
    shoulders = {s: [] for s in (-1, 1)}
    wrists = {s: [] for s in (-1, 1)}
    for i in range(round(END * FPS) + 1):
        t = i / FPS
        p, r = path(i, contacts)
        heading.append((t, p - begin, r))
        land = smooth(3.47, 4.83, t) * (1 - smooth(5.123, 5.867, t))
        head.append((t, ZERO, (0.46 - 0.18 * land, -0.076 * sin(t * 1.614), -0.343 * (1 - land) * sin(t * 1.534))))
        for s in (-1, 1):
            reach = sin(t * 4.961 + 0.71)
            stroke = 0.272 * reach * (1 - 0.691 * land) + 0.29 * land
            shoulders[s].append((t, ZERO, (-0.067 * land, -s * stroke, s * (0.217 * reach - 0.316 * land))))
            wrists[s].append(
                (t, ZERO, (0.126 * reach, -s * (0.367 * sin(t * 4.961 + 0.284) + 0.211 * land), s * 0.33 * reach))
            )
    trajectory = joint("Night crow | strike", begin, heading, appearance=(0, 0, 9.037, 9.671))
    rigid(claw, begin, 0, 1, trajectory)
    m = Model("Night crow | robe")
    shroud(m, rng)
    rigid(m, begin, 0, 1, trajectory)
    gaze = joint("Night crow | neck", begin + Vector((0.251, 1.39, 1.012)), head, parent=trajectory)
    m = Model("Night crow | mask")
    mask(m, rng)
    rigid(m, begin, 0, 1, gaze)
    for s in (-1, 1):
        a = Model(f"Night crow | secondaries {s:+}")
        b = Model(f"Night crow | primaries {s:+}")
        wrist = plumage(a, b, s, rng)
        swivel = joint(f"Night crow | shoulder {s}", begin + WING, shoulders[s], parent=trajectory)
        flex = joint(f"Night crow | wrist {s}", begin + wrist, wrists[s], parent=swivel)
        rigid(a, begin, 0, 1, swivel)
        rigid(b, begin, 0, 1, flex)


def sparks(origin, rng):
    # Ballistic filings and the shorter-lived hot centre share no
    # billboard. The velocity vector sets each taper's orientation.
    for j in range(16):
        a = j * tau / 16 + rng.uniform(-0.16, 0.16)
        release = HIT + (j % 3) / FPS
        speed = rng.uniform(2.114, 5.73)
        direction = Vector((cos(a), rng.uniform(0.171, 0.947), sin(a))).normalized()
        # The marked walk is east of the blade. Limit the eastward
        # component for the entire 0.625 s flight, including the dark tail.
        if direction.x > 0:
            speed = min(speed, 3.41 / direction.x)
        velocity = direction * speed
        lifetime = rng.uniform(0.28, 0.531)
        if velocity.z < 0:
            lifetime = 0.247
        keys = []
        for i in range(1 + round(0.611 * FPS)):
            t = i / FPS
            delta = velocity * t - Vector((0, 0, 4.903 * t * t))
            tangent = velocity - Vector((0, 0, 9.806 * t))
            # A short glowing shaving arcs away under gravity.
            angles = direction.rotation_difference(tangent).to_euler()
            keys.append((release + t, delta, angles))
        fade = (release, release + 0.022, release + 0.136, release + lifetime)
        node = joint(f"Steel | scatter {j:02}", origin, keys, appearance=fade)
        m = Model(f"Steel | grain {j:02}")
        m.pole("strikeGold", -direction * rng.uniform(0.046, 0.134), direction * 0.01, 0.0031, 0.012, sides=8)
        for sign in (-1, 1):
            v = direction.orthogonal().normalized() * (sign * rng.uniform(0.017, 0.094))
            m.pole("strikeGold", v - direction * 0.051, v, 0.0019, 0.0047, sides=6)
        rigid(m, origin, 0, 1, node)
