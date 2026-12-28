"""One articulated casting, reflected around the blade. The two ends
of the flight use the same mesh and continuous angular trajectory.
The cloud, debris and the sword curtain remain separate depth layers.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from garment import smooth
from geometry import Model
from jiange_house import hand_pose, lowered
from movement import FPS, bind, joint
from officer_fist import fist
from ordination import beads, initiate
from palm_fit import blend
from shenjiang import AT, END, STILL, swordsman
from standing_cast import standing

START = 0.25
TURN = 5.875
BACK = 6.75
STRIKE = 9.25
ZERO = (0.0, 0.0, 0.0)
SHORE = Vector((AT.x + 70.0, AT.y, AT.z))
WARD = AT.x + 2.97
TURN_AT = WARD + 2.091
WAVE_HEIGHT = 1000.0 / 3.0
PALM = "Fenkong | flame"
WAVE = "Liyuan | gust"


def line(t):
    a = smooth(START, TURN, t)
    b = smooth(TURN, BACK, t)
    u = max(0.0, min(1.0, (t - BACK) / (STRIKE - BACK)))
    # Decelerate into the parry. Accelerate down through the last
    # metres instead of slowing to a stop before impact.
    x = TURN_AT + (SHORE.x - TURN_AT) * ((1.0 - a) + u**1.671)
    y = SHORE.y + 1.17 * sin(pi * a) - 0.473 * sin(pi * u)
    h = 2.571 + 3.17 * (1.0 - a) + 4.37 * sin(pi * a) + 1.171 * sin(pi * b)
    h += 6.17 * sin(pi * u) - 1.555 * u
    return Vector((x, y, AT.z + h)), (
        0.157 * sin(pi * a) + 0.17 * sin(t * 1.97),
        -pi * b,
        0.017 * sin(t * 3.71),
    )


def flame(rng):
    m = fist("Vajra", 1)
    m.keys = ["wrath"]
    # Palm chart follows the forearm: u runs from knuckles to wrist,
    # negative u is reserved for the filament wakes.
    for i, (x, y, z) in enumerate(m.points):
        u = (y + 0.095) / 0.193
        # Close the wrist into a filament, preserving metacarpals and
        # knuckles. The matching shading ramp begins at the same joint.
        pull = smooth(0.41, 1.0, u)
        r = 19.77 * (1.0 - 0.837 * pull)
        m.points[i] = (y * 19.77, (0.013 - x) * r, z * r + 0.17 * pull)
        m.chart[i] = (u, z * 9.71 + x * 3.71)
    # Wind torn, tapered tongues wound around the bare wrist.
    for k in range(71):
        a = tau * k / 71.0
        last = None
        r = rng.uniform(0.41, 0.91)
        run = rng.uniform(1.19, 1.873)
        width = rng.uniform(0.047, 0.227)
        for j in range(27):
            u = j / 26.0
            theta = a + 0.91 * u + 0.137 * sin(11.0 * u + 3.13 * a)
            x = 0.017 + run * u
            d = r * (1.0 + 0.237 * cos(8.131 * u - a)) * (1.0 - 0.49 * u)
            arc = width * (0.019 + sin(pi * u) ** 0.7)
            row = [
                m.mapped((x, d * cos(theta + v * arc), d * sin(theta + v * arc)), -0.03 - u, a + v * 0.071)
                for v in (-1, 0, 1)
            ]
            if last:
                m.band("fireTrail", last, row, smooth=True)
            last = row
    keys = []
    for i in range(1 + round(END * FPS)):
        t = i / FPS
        centre, angle = line(t)
        keys.append((t, centre, angle))
    bone = joint(PALM, ZERO, keys, appearance=(0.0, 0.27, STRIKE, STRIKE + 0.183))
    bind(m.build(), bone)
    # Trailing filaments shorten to nothing as the fist turns. A long
    # rigid tail would swing through the guard during the half-turn.
    for index, window in enumerate(((0.0, 0.31, 4.371, 5.71), (7.531, 7.917, 9.01, 9.165))):
        trail = Model(f"Wrath | corona {index}")
        for j in range(111):
            a = rng.uniform(0, tau)
            length = rng.uniform(2.81, 8.73)
            phase = rng.uniform(0, tau)
            radius = rng.uniform(0.47, 1.13)
            width = rng.uniform(0.017, 0.157)
            row = None
            for i in range(39):
                u = i / 38
                x = 0.41 + u * length
                d = radius * (1.0 - 0.31 * u) + 0.23 * sin(9.31 * u + phase) * u
                angle = a + 0.771 * x + 0.301 * sin(4.73 * u + phase)
                spread = width * (0.031 + sin(pi * u) ** 0.57)
                new = []
                for k in (-1, 0, 1):
                    theta = angle + spread * k
                    new.append(
                        trail.mapped(
                            (x, d * cos(theta), d * sin(theta) + 0.371 * u * u), -0.117 - u, phase + k * 0.13
                        )
                    )
                if row:
                    trail.band("fireTrail", row, new, smooth=True)
                row = new
        # Park the invisible trail at its nearest valid pose. Even the
        # hidden geometry stays outside the walkable volume on a seek.
        first = max(0, int(window[0] * FPS) - 1)
        last = min(len(keys) - 1, int(window[-1] * FPS) + 2)
        limits = [(t, *keys[min(last, max(first, i))][1:]) for i, (t, _, _) in enumerate(keys)]
        owner = joint(f"Wrath | tail {index}", ZERO, limits, appearance=window)
        bind(trail.build(), owner)


def cast():
    # Mirror the posture of the pass. Contact, not another draw.
    def parry(t):
        wind = smooth(4.31, TURN, t) - smooth(BACK, 8.71, t)
        return STILL - 0.367 * wind

    swordsman(yaw=pi / 2, stroke=parry)
    below = joint(
        "Fenkong | terrace",
        SHORE,
        [(0.0, ZERO, ZERO), (END, ZERO, ZERO)],
        appearance=(0.0, 0.0, STRIKE, STRIKE + 0.093),
    )

    def thrust(side, t):
        if side > 0:
            return lowered(side)
        release = smooth(0.23, 1.713, t) - smooth(5.73, 7.117, t)
        return blend(lowered(side), hand_pose(side, 0.21, -0.537, 1.291, (0.017, -1, 0.31)), release)

    def duck(t):
        look = smooth(6.37, 8.931, t)
        return ((0.091 - 0.213 * look, 0, 0), (-0.17 - 0.317 * look, 0, 0.047 * look))

    standing(
        "Fenkong",
        SHORE,
        -pi / 2,
        END,
        duck,
        thrust,
        "ochreSilk",
        "gold",
        "porter",
        initiate,
        belt="mulberry",
        adornments=beads,
        suspension=below,
    )


def curtain():
    """Separate blade profiles, with a lifted tip and descending tang.
    Beyond the first row the outer tiers fan into the high blast front."""
    m = Model("Liyuan | sword curtain")
    for count, step, height, radius, offset in (
        (43, 0.379, 7.37, 0.055, 0.0),
        (63, 1.71, 39.31, 0.087, 0.123),
        (61, 7.17, WAVE_HEIGHT + 3.17, 0.137, 0.247),
    ):
        for j in range(count):
            a = (j - (count - 1) / 2.0) * step
            phase = j * 2.399 + offset * 137
            top = height if a == 0 else height * (0.87 + 0.113 * sin(phase))
            foot = -4.9 + 1.37 * cos(phase)
            # Blade widths in the chart also identify the bevel. A
            # nonzero final cap keeps the last triangles well conditioned.
            profile = [(0.0, 0.17), (0.09, 0.21), (0.117, 0.77), (0.127, 0.93), (0.161, 1.0)]
            profile.extend((0.17 + 0.71 * i / 13.0, 1.0 - 0.23 * i / 13.0) for i in range(14))
            profile.extend(((0.911, 0.71), (0.973, 0.391), (1.0, 0.031)))
            last = None
            for u, w in profile:
                spread = w * radius
                x = WARD - offset + 0.017 * sin(phase)
                y = AT.y + a * (1.0 + 0.117 * (u - 0.17)) + 0.057 * sin(phase)
                z = AT.z + foot + (top - foot) * u
                ring = [
                    m.mapped((x + abs(k) * spread * 0.57, y + k * spread, z), k, phase) for k in (-1, 0, 1)
                ]
                if last:
                    m.band("shear", last, ring)
                last = ring
    m.build()


def pressure(rng):
    # Store the *maximum* extent of a three-dimensional billow.
    # The vertex stage grows it from the contact point. Each strand
    # can be followed continuously from ground to crest.
    m = Model("Liyuan | hundred zhang")
    for j in range(243):
        a = tau * j / 243
        phase = rng.uniform(0.0, tau)
        height = WAVE_HEIGHT if j == 0 else WAVE_HEIGHT * rng.uniform(0.67, 1.0)
        layer = rng.uniform(0.811, 1.0)
        # A veil of overlapping billows. Break its outline with narrower
        # trails and let the shared turbulent light join the broad folds.
        width = rng.uniform(0.011, 0.037) if j % 3 else rng.uniform(0.047, 0.119)
        last = None
        for i in range(48):
            u = i / 47
            z = AT.z + height * u
            roll = 0.061 * sin(23 * u + 3 * a) + 0.121 * sin(13 * u + phase)
            radius = (SHORE.x - WARD - 0.171) * min(1.0, layer + roll * 0.571 - 0.23 * u)
            angle = a + 0.213 * u + 0.073 * sin(17.17 * u + phase) + 0.031 * cos(36.31 * u + a)
            fade = (0.317 + sin(pi * u) ** 0.47) * (0.97 + 0.37 * sin(23.13 * u + phase))
            new = []
            for k in (-1, 0, 1):
                q = angle + k * width * fade
                x = SHORE.x - radius * cos(q)
                y = SHORE.y + radius * sin(q)
                new.append(m.mapped((x, y, z), k, phase + 0.091 * k))
            if last:
                m.band("pressure", last, new, smooth=True)
            last = new
    carrier = joint(
        WAVE, SHORE, [(0.0, ZERO, ZERO), (END, ZERO, ZERO)], appearance=(STRIKE, STRIKE + 0.073, 13.91, 15.0)
    )
    bind(m.build(), carrier)


def drift(rng):
    """An individual UV clock per fragment, constant across its tips.
    Keep the closest extent on the outer side of the sword wall."""
    m = Model("Liyuan | debris")
    for i in range(1137):
        a = rng.uniform(-0.69, 0.69) if i % 5 else rng.uniform(-pi, pi)
        radius = rng.uniform(47.0, 65.91)
        base = len(m.points)
        c = SHORE + Vector((-radius * cos(a), radius * sin(a), rng.uniform(0.137, 0.31)))
        size = rng.uniform(0.031, 0.211)
        if i % 9 == 0:
            # Pin each blade of grass to its stem even during flight.
            axis = Vector((rng.uniform(-0.23, 0.23), rng.uniform(-0.31, 0.31), rng.uniform(0.13, 0.47)))
            tip = c + axis
            m.pole("tornBough", c, tip, 0.017, sides=5)
            for j in range(5):
                b = c + axis * (0.11 + j * 0.17)
                aim = Vector((0.113 * cos(a + j * 3.07), 0.137 * sin(a + j * 3.07), 0.033))
                m.put(
                    "uprooted",
                    b + aim * 0.71,
                    aim,
                    ((0.021, -0.131), (0.031, -0.037), (0.003, 0.113)),
                    sides=5,
                )
        else:
            m.cushion("silt", c, (size, size * 0.71, size * 0.571), loops=3, sides=5, yaw=a)
        uv = (rng.random(), rng.random())
        for k in range(base, len(m.points)):
            m.chart[k] = uv
    dust = joint(
        "Liyuan | soil",
        SHORE,
        [(0.0, ZERO, ZERO), (END, ZERO, ZERO)],
        appearance=(STRIKE, 9.43, 15.713, 16.31),
    )
    bind(m.build(), dust)


def crossing(rng):
    cast()
    flame(rng)
    curtain()
    pressure(rng)
    drift(rng)
