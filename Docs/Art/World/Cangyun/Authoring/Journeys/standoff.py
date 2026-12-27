"""Return from the greater realm. Revisit the same pair of bronze gates,
this time walking out from them. The crowd parts around the narrow aisle.
"""

from math import sin, cos, pi, tau
from random import Random
from mathutils import Vector
from geometry import Model, track, weather
from movement import FPS, clip, joint
from garment import smooth
from jiange_house import ORIGIN, Bearing, elder, master, hand_pose, lowered, arm_path
from inspections import examine
from replay_camera import dolly
from sanctuary import island, gate
from craft import standard, hall, stone_lamp
from mountains import watershed
from garden import tree
from stonework import blade, ring_seal
from crowd import standing
from company import attendant, gaze_at

H = 5.61
SU = Vector((-3.871, 15.356, H))
# The flight proceeds through the greater door. Times below for the
# spoken exchange are relative to the end of its approach.
APPROACH = 2.0
END = APPROACH + 15.5
STILL = APPROACH + 10.75
LAND = APPROACH + 3.75
ELDERS = tuple((-5.541 - 1.487 * i, 15.273 + 0.197 * i, H) for i in range(4))


def terrace(p, rng):
    watershed(
        rng, base=-32.0, radii=(86.0, 141.0, 262.0), heights=(49.0, 88.0, 146.0), terrain="spires", window=83.0
    )
    world = Model("Zhongzhou | outlying peaks")
    island(world, (0.0, -11.36, H - 0.296), 59.372, 51.91, rng)
    for j in range(19):
        a = tau * j / 19 + 0.073
        r = rng.uniform(54.0, 86.0)
        scale = rng.uniform(5.261, 13.173)
        x, y, h = cos(a) * r, sin(a) * r - 12.17, rng.uniform(-3.34, 21.74)
        island(world, (x, y, h), scale, scale * 1.76, rng)
        if j % 3 == 1:
            tree(world, (x, y, h), 8.731, rng, full=False)
        if j % 5 == 1:
            hall(world, (x, y, h), scale * 0.746, scale * 0.537, 3.71, timber="cedar", roof_key="celadon")
    world.build()
    # Walk out of Zhongzhou in the opposite direction. Rotate both
    # door leaves and their light sources about the same point.
    exit = Model("Zhongzhou | both exits")
    lamps = [
        gate(exit, -6.1, 18.073, H - 0.107, 2.464, small=True),
        gate(exit, 4.903, 18.792, H - 0.096, 5.062, small=False),
    ]
    gates = exit.build()
    gates.rotation_euler.z = pi
    gates.location.y = -35.17
    for lamp in lamps:
        x, y, z = lamp.location
        lamp.location = gates.location + Vector((-x, -y, z))
    paving = Model("Dispute | court of the visiting sects")
    paving.box("shale", (0, -12, H - 0.271), (38.84, 85.6, 0.41))
    for side in (-1, 1):
        for row in range(42):
            y = -52.969 + 1.981 * row
            for j in range(8):
                x = side * (1.202 + 2.409 * j)
                paving.box(
                    rng.choice(("shale", "grey", "jet", "rock", "shale")), (x, y, H - 0.127), (2.396, 1.97, 0.239)
                )
        for j in range(8):
            y = -45.316 + j * 9.97
            standard(paving, 13.785 * side, y, H, side, cloth="banner", height=5.7)
            stone_lamp(paving, 12.819 * side, y - 0.471, H, 1.27)
        for y in (-36.617, -23.117, -10.364, 2.867, 16.346):
            hall(paving, (21.76 * side, y, H - 0.083), 9.142, 8.681, 5.397, timber="cedar", roof_key="celadon")
    track(paving, p, -47.0, 24.0, span=1.213, columns=4, apron=0.391, rng=rng)
    hall(paving, (-6.977, 30.061, H - 0.04), 15.73, 7.27, 6.337, timber="cedar", gate=True, roof_key="celadon")
    ring_seal(paving, (-6.751, 19.717, H + 0.008), 3.217, key="bronze", count=13)
    for x in (-11.751, -2.977):
        standard(paving, x, 24.473, H, -1, height=5.712)
        stone_lamp(paving, x, 23.716, H, 1.033)
    for i in range(6):
        tree(paving, (4.713 + 2.334 * i, 27.11 + 0.721 * cos(i), H - 0.24), rng.uniform(7.0, 12.0), rng, full=False)
    weather(paving, "stars", ((-13.0, 14.0), (-48.711, -42.661), (H + 0.164, H + 14.362)), 617, 0.041, rng)
    paving.build()


def scar(m, rng):
    """Chipped stone in the direction of the blow. Discarded weapons
    and a snapped standard are staging details, not named relics."""
    for side in (-1, 1):
        x0, y0 = side * 4.861, -34.716 + side * 0.761
        for j in range(7):
            start = Vector((x0 + side * 0.317 * j, y0 + 0.261 * j, H + 0.003))
            fringe = []
            for i in range(11):
                point = start + Vector(
                    (
                        side * rng.uniform(-0.073, 0.083) + i * 0.183 * side,
                        i * 0.193 + rng.uniform(-0.071, 0.071),
                        0,
                    )
                )
                fringe.append(point)
                r = rng.uniform(0.021, 0.151)
                m.cushion(
                    rng.choice(("shale", "rock", "grey")),
                    point,
                    (r, r * 0.77, r * 0.531),
                    loops=4,
                    sides=5,
                    yaw=rng.random() * pi,
                )
            m.cable("jet", fringe, 0.047, end_radius=0.018, sides=6)
        butt = Vector((x0 + side * 0.857, y0 - 1.346, H + 0.074))
        fall = Vector((0.861 * side, 0.773, 0.013)).normalized()
        m.pole("ebony", butt, butt + fall * 2.431, 0.059, 0.049, sides=11)
        m.pole("bronze", butt + fall * 2.417, butt + fall * 2.753, 0.077, 0.004, sides=12)
        for j in range(6):
            tip = butt + Vector((0, 0, 0.041 + 0.012 * j))
            m.pole("elm", tip, tip - fall * rng.uniform(0.091, 0.261), 0.013, 0.003, sides=5)
        blade(m, (x0 - side * 0.743, y0 - 1.841, H + 0.046), (side * 0.624, 0.781, -0.071), scale=1.197)
        blade(m, (x0 + side * 2.774, y0 - 1.131, H + 0.384), (side * 0.263, 0.477, -0.784), scale=1.077)


def flight(t, delay=0.0, order=0):
    """Ease away from the gate, brake horizontally, then settle vertically.
    There is no displacement after the first grounded pose."""
    a = LAND + delay
    speed = smooth(0.02 + delay * 0.51, a - 0.57, t)
    high = smooth(0.011, a - 2.49, t)
    descent = smooth(a - 2.09, a, t)
    z = 7.16 + 3.11 * high - 10.27 * descent
    # Narrow file inside the aperture. Spread out only after the outer
    # leaves. At rest the opaque vortex completely conceals all five.
    drift = -0.261 + 0.537 * order
    x = drift * (1.0 - speed) + 0.371 * sin(pi * speed)
    return x, -(75.571 + 0.729 * order) * (1.0 - speed), z


def response(seconds):
    t = seconds - APPROACH
    glance = smooth(4.047, 5.14, t) * (1.0 - smooth(5.719, 6.83, t))
    air = 1.0 - smooth(2.869, 3.763, t)
    pitch = smooth(3.439, 3.963, t) * (1 - smooth(3.977, 4.397, t))
    question = smooth(7.12, 7.849, t) * (1 - smooth(8.841, 9.67, t))
    threat = smooth(11.173, 11.763, t) * (1 - smooth(13.361, 14.371, t))
    breath = 0.008 * sin(3.176 * t)
    return Bearing(
        displacement=flight(seconds),
        yaw=2.893 * air + 0.317,
        chest=(
            0.187 * pitch + 0.086 * question + 0.091 * threat + breath + 0.171 * air,
            0.012 * sin(1.89 * t),
            0.873 * glance - 0.227 * threat,
        ),
        head=(
            0.217 * air + 0.105 * pitch + 0.037 * question + 0.033 - 0.078 * threat + 0.013 * sin(4.731 * t),
            0.055 * glance,
            1.37 * glance - 0.191 * question - 0.33 * threat,
        ),
        roll=(0.017 * air, 0.019 * air),
    )


def protest(s, t, palm):
    def pose(x, y, z, u, v):
        return hand_pose(s, x, y, z, (s * u, -1, v))

    keys = [
        (0.841, pose(0.423, -0.164, 0.987, 0.731, -0.987)),
        (2.623, pose(0.629, -0.094, 1.174, 1.421, -0.391)),
        (3.697, pose(0.573, -0.21, 1.199, 1.323, -0.319)),
        (4.184, pose(0.431, -0.219, 1.006, 0.761, -0.713)),
        (5.323, pose(0.316, -0.217, 0.949, 0.351, -1.416)),
        (6.511, pose(0.361, -0.279, 1.047, -0.314, -0.351)),
    ]
    if s < 0:
        keys += [
            (7.513, pose(0.313, -0.433, 1.306, -0.133, 0.517)),
            (8.471, pose(0.341, -0.496, 1.27, 0.361, 0.303)),
            (10.623, pose(0.265, -0.331, 1.113, -0.461, -0.038)),
            (12.637, pose(0.551, -0.277, 1.218, 1.317, -0.131)),
            (14.89, pose(0.493, -0.257, 1.114, 1.247, -0.063)),
        ]
    else:
        keys += [
            (7.271, pose(0.321, -0.338, 1.131, -0.364, -0.419)),
            (9.731, lowered(s)),
            (11.917, pose(0.467, -0.284, 1.186, 0.876, 0.314)),
            (12.643, pose(0.624, -0.192, 1.238, 1.613, 0.127)),
            (14.917, pose(0.593, -0.164, 1.142, 1.721, -0.039)),
        ]
    return arm_path(s, max(0, t - APPROACH), keys)


WORDS = (
    (6.79, 0.16, 0.67),
    (7.012, 0.203, 0.444),
    (7.2917, 0.189, 1.0),
    (7.62, 0.21, 0.316),
    (7.897, 0.176, 0.871),
    (8.123, 0.263, 0.651),
    (8.423, 0.25, 0.109),
    (8.726, 0.197, 0.771),
    (9.147, 0.291, 0.143),
    (9.427, 0.213, 0.48),
    (9.619, 0.203, 0.939),
    (9.961, 0.261, 0.14),
    (10.317, 0.261, 0.57),
    (11.51, 0.26, 0.16),
    (11.8333, 0.231, 0),
    (12.474, 0.3, 0.341),
    (12.713, 0.21, 0.681),
    (13.116, 0.271, 0.213),
    (13.341, 0.193, 0.85),
    (13.672, 0.274, 0.277),
    (14.01, 0.217, 0.017),
    (14.32, 0.247, 0.41),
    (14.621, 0.223, 0.117),
    (14.917, 0.227, 0.723),
)
BROWS = (
    (0, -0.37),
    (2.879, -0.453),
    (3.813, -0.731),
    (4.951, 0.061),
    (5.87, 0.041),
    (6.869, -0.71),
    (8.61, -0.51),
    (10.573, -0.834),
    (12.517, -0.63),
    (14.327, -0.41),
    (END - APPROACH, -0.771),
)


def return_party():
    master(
        SU,
        END,
        response,
        protest,
        blinks=[APPROACH + q for q in (1.461, 3.706, 5.721, 8.31, 11.81, 14.12)],
        words=[(APPROACH + t, span, value) for t, span, value in WORDS],
        brows=[(APPROACH + t if t else 0, h) for t, h in BROWS],
    )
    rng = Random("Jiange.elders")
    for k, base in enumerate(ELDERS):
        delay = 0.117 * (k + 1)
        keys = []
        turn = []
        for j in range(1 + round(END * FPS)):
            t = j / FPS
            u = t - delay - APPROACH
            air = 1.0 - smooth(2.643, 3.697, u)
            brace = smooth(3.282, 3.863, u) * (1 - smooth(3.927, 4.577, u))
            survey = smooth(4.711, 5.413, u) * (1 - smooth(5.897, 6.81, u))
            forward = smooth(10.727, 11.761, u)
            keys.append((t, flight(t, delay, k + 1), (0.019 * air, 0.013 * air, 3.107 * air)))
            turn.append(
                (
                    t,
                    (
                        0.223 * brace + 0.104 * air + 0.047 * forward + 0.011 * sin(3.31 * t + k),
                        0,
                        0.321 * survey + 0.053 * forward + 0.034 * sin(t * 2.147 + k),
                    ),
                )
            )
        root = joint(f"Elder {k} | descent", base, keys)
        pieces = elder(k, base, 0.237 - 0.03 * k, rng, root=root, turn=turn)
        for s in (-1, 1):
            sole = next(o for o in pieces if o.name == f"Elder {k} | boot {s}")
            sole["sole_marks"] = (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)


def witness(label, position, target, rng, *, disciple=False, lead=False, footprints=False):
    x, y = position
    xyz = Vector((x, y, H))
    yaw = gaze_at(x, y, target)
    lag = rng.uniform(-0.146, 0.226)
    side = -1 if x < SU.x else 1

    def bend(angle, turn):
        return angle * cos(yaw), angle * sin(yaw), turn * side

    if disciple:
        changes = (
            (0, 0.124, 0.161, 0.117, 0.053),
            (2.396, -0.087, 0.081, -0.336, 0.1),
            (3.713, 0.054, -0.026, -0.164, -0.013),
            (4.527, 0.036, 0.048, -0.097, 0.123),
            (6.043, 0.113, 0.011, 0.037, 0.033),
            (7.746, 0.057, -0.037, -0.009, -0.061),
            (11.417, -0.027, -0.11, -0.041, -0.139),
            (14.82, 0.019, 0.028, -0.076, 0.049),
        )
    else:
        changes = (
            (0, 0.094, 0.041, 0.078, -0.072),
            (1.914, 0.106, -0.133, 0.011, -0.163),
            (3.175, -0.156, -0.107, -0.471, -0.073),
            (4.381, -0.091, 0.067, -0.093, 0.137),
            (7.041, 0.041, 0.023, 0.047, -0.127),
            (9.723, 0.047, 0.056, 0.071, 0.136),
            (10.453, 0.241, -0.073, 0.063, -0.119),
            (11.393, 0.223, 0.051, -0.116, 0.031),
            (12.363, -0.114, 0.093, -0.031, 0.091),
            (14.89, -0.013, 0.079, -0.037, 0.036),
        )
    chest = joint(
        label + " | shift",
        xyz + Vector((0, 0, 0.983)),
        [(APPROACH + q + lag if q else 0, ORIGIN, bend(a, b)) for q, a, b, _, _ in changes],
    )
    neck = joint(
        label + " | gaze",
        xyz + Vector((0, 0, 1.433)),
        [(APPROACH + q + lag if q else 0, ORIGIN, bend(c, d)) for q, _, _, c, d in changes],
        parent=chest,
    )
    pieces = attendant(
        label,
        xyz,
        yaw,
        rng,
        height=1.69,
        neck=neck,
        waist=chest,
        role="porter" if lead else rng.choice(("dyer", "porter", "porter", "mender")),
        coat="iceSilk" if disciple else ("mulberry" if lead else rng.choice(("sandFlax", "deepBand", "indigo"))),
        trim="deepBand" if disciple else "bronze",
        belt="ink",
        weapon=not lead,
        ranked=lead,
        together=disciple,
        brocade=lead,
    )
    if footprints:
        skirt = next(item for item in pieces if item.name.endswith(" | hem and shoes"))
        skirt["sole_marks"] = [v for s in (-1, 1) for v in (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)]


def crowd(rng):
    bodies = Model("Opposing sects | assembly")
    scar(bodies, rng)
    for side in (-1, 1):
        for i in range(8):
            y = -31.8 + i * 4.927
            total = rng.randrange(4, 10)
            origin = side * (4.49 + 0.311 * sin(i * 3.72))
            for j in range(total):
                x = origin + side * (j % 4) * 1.227
                d = y + 1.391 * (j // 4) + rng.uniform(-0.287, 0.287)
                if i == 7 and side < 0 and x > -5.7:
                    continue
                target = (side * 4.316, -34.19) if i < 2 else SU
                if not j and i in (0, 5):
                    witness(f"Outer ring {side} {i}", (x, d), target, rng)
                    continue
                standing(
                    bodies,
                    (x, d, H - 0.009),
                    gaze_at(x, d, target) + rng.uniform(-0.216, 0.197),
                    rng,
                    coat=rng.choice(("mulberry", "deepBand", "sandFlax", "hemp")),
                    trim="bronze",
                    sword=True,
                    middle=abs(x) < 6.4,
                )
    # Leave the centre open. Su and the four elders land between ranks.
    for i in range(5):
        x = -3.361 - i * 1.881
        y = 18.723 + 0.113 * cos(1.271 * i)
        witness(f"Encircled {i}", (x, y), (-4.81, 11.123), rng, disciple=True, footprints=i < 3)
        x = -3.587 - i * 1.687
        y = 8.892 + 0.693 * sin(0.631 * i)
        witness(f"Accuser {i}", (x, y), SU, rng, lead=i == 0, footprints=i < 4)
    for i in range(7):
        for j in range(4):
            x = -3.471 - i * 1.29 + 0.1 * cos(j * 1.721 + i)
            d = 20.234 + j * 1.07 + 0.187 * sin(i * 1.832 + j)
            standing(
                bodies,
                (x, d, H - 0.007),
                gaze_at(x, d, SU),
                rng,
                coat=rng.choice(("riverFlax", "iceSilk", "moonFlax")),
                trim="deepBand",
                hats=False,
                middle=True,
                sword=True,
            )
    for side in (-1, 1):
        for i in range(3):
            for j in range(13):
                x = 3.487 + i * 1.181 if side > 0 else -11.923 - 1.171 * i
                d = 6.382 + j * 1.251 + rng.uniform(-0.117, 0.127)
                if side < 0 and i == 1 and j == 8:
                    continue
                x += rng.uniform(-0.181, 0.218)
                if i == 0 and j == 6:
                    witness(f"Flank {side}", (x, d), SU, rng)
                    continue
                standing(
                    bodies,
                    (x, d, H - 0.007),
                    gaze_at(x, d, SU) + rng.uniform(-0.086, 0.201),
                    rng,
                    sword=True,
                    middle=i == 0,
                )
    bodies.build()


def follow(t, scene):
    # Stand off the centre line so the return overhead remains a single
    # continuous pan. Pull back again for the last appeal to the crowd.
    wide = smooth(1.55, 3.51, t) * (1 - smooth(4.9, 7.23, t))
    close = smooth(5.31, 12.8, t)
    away = smooth(14.13, 17.5, t)
    eye = Vector((1.01, 4.413, 8.29)).lerp(Vector((-2.631, 12.641, H + 1.441)), close - 0.28 * away)
    company = 1 - smooth(6.25, 10.49, t) + 0.36 * away
    target = scene.objects["Su | neck"].matrix_world.translation + Vector(
        (-1.68 * company, 0, -0.122 - 0.4 * company)
    )
    return eye, target, 35 + 31 * wide - 10 * close + 12 * away


def sect_standoff(p, rng):
    clip(END, (-4.011, 13.741, H + 2.331), 21.0, still=STILL)
    terrace(p, rng)
    crowd(Random("Zhongzhou.trapped"))
    return_party()
    examine("exit", (0.169, -31.711, H + 1.78), (-1.471, -40.831, H + 3.31), 43.657)
    examine("circle", (-0.164, -5.873, H + 3.27), (-4.241, 0.837, H + 1.891), 33.576)
    examine("return", (-2.631, 12.641, H + 1.441), (-4.031, 15.341, H + 1.343), 22.17)
    dolly("return", follow)
