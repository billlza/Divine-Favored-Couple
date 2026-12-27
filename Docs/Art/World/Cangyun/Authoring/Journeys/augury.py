"""A worked bronze divination mirror, a messenger and the assembly on deck."""

from math import cos, sin, tau

from company import attendant, gaze_at
from crowd import standing as background
from garment import smooth
from geometry import light
from jiange_house import hand_pose, lowered
from mathutils import Quaternion, Vector
from movement import joint
from palm_fit import sample
from phoenix_exit import END, FLOOR, X, Y
from standing_cast import close_face, standing
from stonework import ring_seal

GLASS = Vector((4.193, 5.563, FLOOR + 1.511))
RADIUS = 0.761
YAW = 1.106
REPORT = Vector((4.437, 11.461, FLOOR - 0.006))
SEAT = (X, Y, FLOOR)


def mirror(m):
    right = Vector((cos(YAW), sin(YAW), 0))
    normal = Vector((-right.y, right.x, 0))
    up = Vector((0, 0, 1))

    def at(x, y, z):
        return GLASS + right * x + normal * y + up * z

    def disk(key, v, r, facing):
        centre = m.mapped(at(0, v, 0), 0.5, 0.5)
        row = []
        for j in range(128):
            a = tau * j / 128
            row.append(
                m.mapped(
                    at(r * cos(a), v, r * sin(a)),
                    0.5 + 0.5 * cos(a),
                    0.5 + 0.5 * sin(a),
                )
            )
        for i, j in enumerate(row):
            m.face(key, centre, *((j, row[i - 1]) if facing else (row[i - 1], j)))

    disk("oracleGlass", 0.02, RADIUS, True)
    disk("blackSteel", -0.063, RADIUS, False)
    for r, v, rim, coat in (
        (0.779, -0.008, 0.073, "bronze"),
        (0.741, 0.034, 0.014, "brassThread"),
        (0.797, 0.049, 0.013, "gold"),
        (0.873, 0, 0.037, "brassThread"),
        (0.969, 0, 0.017, "blackSteel"),
    ):
        m.rim(coat, at(0, v, 0), r, rim, angle=YAW, sides=96)
    ring_seal(m, at(0, 0.034, 0), 0.929, key="gold", count=32, angle=YAW, vertical=True)
    ring_seal(
        m,
        at(0, -0.078, 0),
        0.724,
        key="brassThread",
        count=24,
        angle=YAW,
        vertical=True,
    )

    def mark(angle, radius, shift):
        return at(radius * cos(angle + shift), 0.04, radius * sin(angle + shift))

    for j in range(24):
        a = tau * j / 24
        key = "jade" if j % 3 == 0 else "brassThread"
        m.cushion(
            key,
            at(0.865 * cos(a), 0.067, 0.865 * sin(a)),
            (0.049, 0.049, 0.049),
            loops=6,
            sides=15,
        )
        if j % 3 != 0:
            continue
        for k in range(-1, 2):
            u = a + 0.065 * k

            if (j + k) % 2:
                for s in (-1, 1):
                    m.pole(
                        "gold",
                        mark(u, 0.916, 0.038 * s),
                        mark(u, 0.96, 0.038 * s),
                        0.009,
                        sides=7,
                    )
            else:
                m.pole(
                    "gold",
                    mark(u, 0.943, -0.041),
                    mark(u, 0.943, 0.041),
                    0.0089,
                    sides=7,
                )
    # A pivot axle on either edge and a crossed timber support.
    for s in (-1, 1):
        m.pole("gold", at(0.927 * s, 0, 0), at(1.163 * s, 0, 0), 0.044, 0.08, sides=17)
        for k in (-1, 1):
            m.pole(
                "ebony",
                at(1.217 * s, 0.337 * k, -1.511),
                at(1.09 * s, 0, 0.227),
                0.053,
                0.044,
                sides=13,
            )
        m.cable(
            "brassThread",
            [
                at(1.172 * s, 0.25, -1.037),
                at(1.09 * s, 0.064, 0.053),
                at(1.062 * s, 0, 0.294),
            ],
            0.013,
        )
    m.pole(
        "lacquer", at(-1.174, 0.263, -1.33), at(1.174, 0.263, -1.33), 0.057, sides=16
    )
    light(
        "Mirror | silver bounce", at(0, 0.561, 0.296), 1.319, color=(0.43, 0.771, 1.167)
    )


def announce(t):
    catch = smooth(0.317, 1.148, t) * (1 - smooth(1.341, 2.947, t))
    retreat = smooth(4.417, 5.47, t)
    look = smooth(7.017, 9.171, t) * (1 - smooth(10.033, 11.413, t))
    lower = smooth(13.831, 14.781, t)
    return (
        (
            0.041
            + 0.127 * catch
            + 0.068 * retreat
            + 0.119 * lower
            + 0.017 * sin(t * 2.137),
            0.013 * look,
            0.211 * look,
        ),
        (
            0.031 + 0.089 * catch - 0.119 * look - 0.077 * retreat + 0.154 * lower,
            0.073 * catch,
            0.24 * look + 0.016 * sin(2.61 * t),
        ),
    )


def report(s, t):
    fold = hand_pose(s, 0.147, -0.323, 1.147, (-0.557 * s, -0.638, 0.377))
    high = hand_pose(s, 0.106, -0.386, 1.298, (-0.39 * s, -0.287, 0.83))
    return sample(
        [
            (0, fold),
            (0.27, fold),
            (1.173, high),
            (1.397, high),
            (2.976, fold),
            (5.02, fold),
            (5.984, high),
            (6.732, high),
            (8.437, lowered(s)),
            (11.694, lowered(s)),
            (13.74, fold),
            (14.971, high),
            (END, high),
        ],
        t,
    )


def listener(name, xyz, yaw, rng, i, elder):
    x, y, z = xyz
    axis = Vector((cos(yaw), sin(yaw), 0))

    def bow(amount):
        return tuple(Quaternion(axis, amount).to_euler())

    recoil = 13.651 + 0.137 * i
    pivot = joint(
        name + " | waist",
        (x, y, z + 0.983),
        [
            (t, (0, 0, 0), bow(p))
            for t, p in (
                (0, 0.017),
                (3.07, 0.031),
                (6.416, 0.083),
                (9.61, 0.019),
                (recoil, 0.034),
                (recoil + 0.413, -0.041),
                (recoil + 1.174, 0.14 if elder else 0.227),
                (END, 0.13 if elder else 0.196),
            )
        ],
    )
    neck = joint(
        name + " | brow",
        (x, y, z + 1.425),
        [
            (t, (0, 0, 0), bow(p))
            for t, p in (
                (0, 0.041),
                (2.93, 0.079),
                (6.83, 0.117),
                (11.613, -0.06),
                (recoil + 0.114, -0.033),
                (recoil + 0.978, 0.143),
                (END, 0.131),
            )
        ],
        parent=pivot,
    )
    attendant(
        name,
        xyz,
        yaw,
        rng,
        role="mender" if elder else "dyer",
        height=1.69,
        coat="iceSilk" if elder else "tideWeave",
        trim="gold" if elder else "keeperSilk",
        waist=pivot,
        neck=neck,
        ranked=elder,
        brocade=True,
        together=True,
    )


def retinue(m, rng):
    mirror(m)
    standing(
        "Herald",
        REPORT,
        gaze_at(*REPORT[:2], SEAT),
        END,
        announce,
        report,
        "iceSilk",
        "seaThread",
        "dyer",
        close_face(
            END,
            (0.39, 3.63, 5.041, 8.923, 11.647, 13.293, 16.281),
            skin=(0.686, 0.412, 0.314),
        ),
    )
    for i, (x, y) in enumerate(
        (
            (6.091, 12.143),
            (3.271, 10.914),
            (6.191, 10.071),
            (4.684, 9.867),
            (5.973, 8.543),
            (4.28, 7.991),
        )
    ):
        listener(
            f"Retinue {i}",
            (x, y, FLOOR - 0.006),
            gaze_at(x, y, (X, 15.9)),
            rng,
            i,
            i in (0, 2, 5),
        )
    for i in range(5):
        for x in (-3.617, -5.059):
            y = 6.146 + 1.611 * i + rng.uniform(-0.214, 0.27)
            background(
                m,
                (x, y, FLOOR),
                gaze_at(x, y, SEAT),
                rng,
                coat=rng.choice(("keeperSilk", "moonFlax", "seaThread")),
                trim="gold",
                hats=False,
                middle=True,
                hairpin=True,
            )
