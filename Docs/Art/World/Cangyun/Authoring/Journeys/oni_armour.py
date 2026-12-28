"""Iron scales, the two blade paths and a separate network of hairline
fractures carried by the same moving torso."""

from math import cos, pi, sin, tau
from random import Random

from company import sew
from garment import smooth
from mathutils import Vector
from oni_rig import ZERO, model

GILT = "oldGilt"
LACQUER = "oxblood"
IRON = "riverIron"


def shell(a, h, extra=0.0):
    rise = smooth(0.11, 0.641, h)
    fall = smooth(0.67, 0.873, h)
    w = 0.213 + 0.151 * rise - 0.211 * fall
    d = 0.179 + 0.071 * rise - 0.137 * fall
    fold = 0.013 * cos(6.0 * a) * sin(3.91 * h) ** 2
    return Vector(((w + extra) * sin(a), -(d + extra + fold) * cos(a), h))


def band(m, fn, low, high, key, *, turn=0.0, lift=0.0, count=85):
    """Roll the upper and lower edges inward. The quarter round carries
    a separate highlight around the entire outside of each plate.
    """
    rows = []
    for h, e in (
        (low + 0.013, -0.013),
        (low + 0.003, -0.007),
        (low, 0.0),
        (low + 0.007, 0.007),
        (high - 0.007, 0.013),
        (high, 0.009),
        (high - 0.002, -0.003),
        (high - 0.016, -0.013),
    ):
        row = []
        for k in range(count):
            a = tau * k / count
            row.append(fn(a, h + turn * cos(2 * a) + lift * cos(a), e))
        rows.append(row)
    sew(m, key, rows)
    for j in (2, 5):
        m.cable(GILT if j == 2 else IRON, rows[j], 0.0037 if j == 2 else 0.0027, sides=6, closed=True)


def lamellae(m):
    def body(a, h, e):
        return shell(a, h, e + 0.011)

    for i in range(4):
        low = 0.053 + 0.071 * i
        band(m, body, low, low + 0.093, LACQUER if i % 2 else IRON, turn=0.007, lift=-0.011)
        for k in range(31):
            a = tau * k / 31
            m.cushion(GILT, body(a, low + 0.037, 0.019), (0.0073, 0.0073, 0.0073), loops=4, sides=7)
    for h in (0.317, 0.829):
        seam = [shell(tau * k / 91, h, 0.0061) for k in range(91)]
        m.cable(GILT, seam, 0.0071, closed=True, sides=7)
    for s in (-1, 1):
        for j in range(3):
            path = []
            for i in range(39):
                u = i / 38
                a = s * (0.793 + 0.141 * j + 0.43 * sin(u * pi))
                h = 0.327 + 0.471 * u
                path.append(shell(a, h, 0.013 + 0.007 * sin(tau * u)))
            m.cable("charredBraid" if j == 1 else GILT, path, 0.0091, sides=9, end_radius=0.0037)
            for idx in (4, 17, 31):
                m.cushion(GILT, path[idx], (0.013, 0.013, 0.013), loops=6, sides=10)
    # Shoulder tabs sit on the breastplate itself. Actual overlapping
    # upper-arm scales turn independently under the two tabs.
    for i in range(19):
        a = 0.17 + i * (tau - 0.34) / 18
        m.cushion("jadePatina", shell(a, 0.787, 0.013), (0.021, 0.017, 0.027), loops=7, sides=11)


def crossed(m):
    for s in (-1, 1):
        count = 111
        edge = [[], [], [], [], []]
        last = None
        for j in range(count):
            t = j / (count - 1)
            a = s * (-0.759 + t * 1.491) + 0.033 * sin(5.0 * t + 1.3 * s)
            h = 0.353 + 0.411 * t + 0.019 * s
            lip = (0.0011 + 0.0131 * sin(pi * t) ** 0.71) * (1.0 + 0.21 * sin(61 * t))
            for k in range(5):
                q = (k - 2) * lip
                extra = 0.018 - abs(k - 2) * 0.0061
                ridge = shell(a + 2.71 * q, h - s * 0.87 * q, extra + 0.0023 * s + 0.00131 * sin(73 * t))
                edge[k].append(ridge)
            ring = [m.mapped(line[-1], k / 4, 1.0 - t) for k, line in enumerate(edge)]
            if last:
                m.band("swordMark", last, ring, smooth=True)
            last = ring
        for k in (0, 4):
            m.cable("silver", edge[k], 0.00371, sides=7, end_radius=0.00171)
        m.cable("blackSteel", edge[2], 0.0021, sides=6, end_radius=0.00097)


def fissures(m):
    rng = Random("Pressure fractures")

    def fork(a, z, u, v, depth):
        path = []
        for j in range(14):
            t = j / 13
            h = z + t * v + 0.011 * sin(21 * t) * sin(t * pi)
            angle = a + u * t + rng.uniform(-0.051, 0.051) * sin(t * pi)
            path.append(shell(angle, h, 0.017))
            if depth and j in (3, 7, 10):
                fork(
                    angle,
                    h,
                    rng.uniform(-0.21, 0.19) + 0.47 * u,
                    0.241 * v + 0.037 * rng.uniform(-1.0, 1.0),
                    depth - 1,
                )
        m.cable("emberRift", path, 0.0018 + depth * 0.0017, sides=7, end_radius=0.00081)

    for a, h, u, v in (
        (-0.17, 0.373, 0.51, 0.411),
        (0.021, 0.517, -0.61, 0.233),
        (0.21, 0.431, 0.47, 0.227),
        (-0.91, 0.72, 0.33, -0.331),
    ):
        fork(a, h, u, v, 2)


def carapace(rig):
    body = rig.hinge("breath", ZERO, rig.root, rig.chest)
    m = model("breastplate")
    sew(m, IRON, [[shell(tau * j / 117, i * 0.0091) for j in range(117)] for i in range(95)], ends=True)
    m.lathe(
        "ravenCloth",
        (0.0, -0.039, 0.707),
        [(0.137, 0.01), (0.131, 0.131), (0.109, 0.231), (0.093, 0.319)],
        sides=31,
    )
    lamellae(m)
    rig.bind(m, body)
    marks = model("crossed cuts" if rig.avatar else "echoes")
    if rig.avatar:
        crossed(marks)
    else:
        fissures(marks)
    rig.bind(marks, body)
    return body


def hip_plates(m, s):
    for j in range(5):
        ring = []
        for h, d in (
            (0.041, -0.011),
            (0.039, 0.003),
            (0.017, 0.013),
            (-0.033, 0.019),
            (-0.037, 0.009),
            (-0.026, -0.009),
        ):
            row = []
            for i in range(24):
                t = i / 23
                a = s * (0.39 + 2.471 * t)
                r = 0.239 + 0.011 * j + d
                z = 0.013 + h - j * 0.053 + 0.017 * sin(3 * t) - 0.017 * cos(6.1 * t)
                row.append((r * sin(a), -0.831 * r * cos(a), z))
            ring.append(row)
        sew(m, IRON if j % 2 else LACQUER, ring, closed=False)
        m.cable(GILT, ring[4], 0.0047, sides=6)
        for i in (2, 6, 17, 21):
            m.cushion(GILT, ring[2][i], (0.0091, 0.0081, 0.0081), sides=7, loops=5)


def cuisse(m, a, b, thigh):
    axis = (b - a).normalized()
    distance = (b - a).length
    h = 0.119 if thigh else 0.097
    m.put(
        "ravenCloth",
        a,
        axis,
        [
            (h * r, distance * u)
            for r, u in (
                (0.817, -0.041),
                (1.09, 0.053),
                (1.137, 0.291),
                (0.991, 0.63),
                (0.891, 0.89),
                (0.717, 1.11),
            )
        ],
        sides=27,
    )
    for i in range(6):
        t = (i + 1) / 8
        length = distance * 0.151
        r = h * (1.167 - 0.243 * t + 0.057 * sin(t * 3.73))
        origin = a + (b - a) * t
        m.put(
            IRON if i % 3 else LACQUER,
            origin,
            axis,
            [(r * 0.93, -0.011), (r, 0.0), (r * 1.041, 0.013), (r * 0.981, length - 0.007), (r * 0.891, length)],
            sides=23,
        )
        m.pole(GILT, origin, origin + axis * 0.007, r * 1.043, sides=23)


def legs(rig):
    m = model("lower armour")
    hip = rig.person.hip
    m.cushion("ravenCloth", (0.0, 0.0, 0.031), (0.263, 0.211, 0.193), sides=37, loops=17)
    m.lathe(IRON, (0.0, 0.0, -0.013), [(0.247, -0.013), (0.263, 0.027), (0.247, 0.113)], oval=0.843, sides=51)
    for h in (0.003, 0.049, 0.083):
        m.hoop(GILT, (0.0, 0.0, h), 0.253, 0.0071, oval=0.86, sides=51)
    m.cushion("jadePatina", (0.0, -0.221, 0.051), (0.079, 0.023, 0.061), sides=21, loops=11)
    m.rim(GILT, (0.0, -0.241, 0.051), 0.069, 0.0073, width=0.817, sides=37)
    rig.bind(m, rig.root)
    for s in (-1, 1):
        planted = rig.avatar and s == 1
        m = model(f"leg {s}")
        hip_plates(m, s)
        hip_bone = Vector((0.157 * s, 0.017, 0.019))
        if planted:
            knee = Vector((0.247, -0.063, 0.1337 - hip))
            ankle = Vector((0.289, 0.581, 0.127 - hip))
        elif rig.avatar:
            knee = Vector((-0.417, -0.589, 0.761 - hip))
            ankle = Vector((-0.331, -0.627, 0.117 - hip))
        else:
            knee = Vector((0.273 * s, -0.107, 0.723 - hip))
            ankle = Vector((0.339 * s, 0.077 * s, 0.117 - hip))
        cuisse(m, hip_bone, knee, True)
        cuisse(m, knee, ankle, False)
        m.cushion(IRON, knee, (0.139, 0.151, 0.131), sides=32, loops=20)
        m.cushion(LACQUER, knee + Vector((0.0, -0.119, 0.0)), (0.099, 0.071, 0.103), sides=23, loops=14)
        m.rim(GILT, knee + Vector((0.0, -0.169, 0.0)), 0.079, 0.0063, sides=31, width=1.1)
        heading = pi if planted else s * 0.213
        sole = ankle + Vector((0.0, 0.073 if planted else -0.073, 0.061 - hip - ankle.z))
        m.cushion("ebony", sole, (0.107, 0.223, 0.059), loops=12, sides=32, yaw=heading)
        m.cushion(IRON, sole + Vector((0.0, 0.0, 0.061)), (0.099, 0.217, 0.081), loops=16, sides=29, yaw=heading)
        for j in range(4):
            m.hoop(GILT, ankle + Vector((0.0, 0.0, 0.013 + 0.027 * j)), 0.101, 0.006, sides=21)
        boot = rig.bind(m, rig.root)
        boot["sole_marks"] = [*sole.xy, 0.002 - hip, heading]
