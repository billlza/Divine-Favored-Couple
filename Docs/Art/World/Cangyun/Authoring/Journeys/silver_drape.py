"""The same silver-haired swordsman under the moon and at the river pass.
Drape the long locks from separate, measured patches on the scalp. In
the pass the hem and the hair must have no wind response at all.
"""

from dataclasses import replace
from math import cos, sin, tau
from random import Random

from mathutils import Vector

from court_dress import lashes
from felines import rigid
from fine_hair import strand
from garment import smooth
from geometry import Model
from jiange_house import eyes, lowered
from movement import FPS, joint
from seated_portrait import Portrait, heads
from speaking import act
from standing_cast import standing
from unbound_hair import crown


def fall(head, neck, end, *, wind, compensation, support=None):
    """Each lock gets its own phase. The root-to-nape arc clothes the
    volume at the back of the head before the free length begins."""
    root = crown(head)
    rng = Random("Old snow | Chen")
    for j in range(9):
        offset = (j - 4) * 0.0129
        x = offset
        y = 0.0331 + 0.0061 * cos(j * 2.31)
        start = root(x, y)
        anchor = neck
        if wind or support:
            keys = []
            for tick in range(1 + round(end * FPS)):
                t = tick / FPS
                # No translation at the scalp. Lower-frequency drift and
                # a shorter delayed ripple travel differently through the locks.
                breeze = 0.0
                shift = 0.0
                if wind:
                    breeze = 0.041 * sin(2.031 * t + j * 0.313) + 0.013 * sin(4.17 * t + j * 0.47)
                    shift = 0.0093 * cos(3.17 * t - 0.31 * j)
                counter = support or compensation
                if counter:
                    shift += counter(max(0, t - 0.071 - 0.013 * j))
                keys.append((t, (0, 0, 0), (shift, breeze, 0.3 * breeze)))
            anchor = joint(f"{head.name} | nape {j}", head.origin + start, keys, parent=neck)
        m = Model(f"{head.name} | grey lock {j}")
        phase = 1.737 * j
        length = 0.957 + 0.117 * sin(j * 1.47) - abs(offset) * 1.13
        centre = start.copy()
        for k in range(139):
            a = rng.random() * tau
            spread = rng.random() ** 0.5
            dx = 0.0067 * spread * cos(a)
            dy = 0.0097 * spread * sin(a)
            start = root(x + dx, y + dy)
            strand_length = length * rng.uniform(0.83, 1.047)
            way = []
            for i in range(31):
                v = i / 30
                u = v * (0.361 + 0.639 * v)
                n = smooth(0, 0.153, u)
                drop = smooth(0.133, 0.937, u)
                swish = 0.009 * sin(10 * u + phase) + 0.0043 * sin(19 * u + a)
                wave = 0.0063 * sin(8.41 * u + phase) + 0.0021 * sin(13.713 * u + a)
                dx1 = (0.27 + 0.51 * drop) * offset + swish + dx * (1.13 + 1.31 * drop)
                # The neck inclines towards the moon, so compensate that
                # angle in bind space to keep the falling tail vertical.
                fall = u * strand_length
                dy1 = (
                    0.117
                    + 0.153 * fall
                    + 0.099 * smooth(0.07, 0.317, u)
                    + 0.171 * fall * wind
                    + wave
                    + dy * 1.71
                )
                point = Vector(
                    (
                        start.x + n * dx1,
                        start.y + n * dy1 + 0.037 * sin(min(1, u / 0.157) * 3.14159),
                        start.z - fall,
                    )
                )
                if compensation:
                    # Converge the roots around their measured patch.
                    # The rest of the strand can still open into a fan.
                    point += (centre - start) * (0.79 * (1 - n))
                    point.z -= 0.00171 * (1 - n)
                way.append(point)
            colour = "pewterHair" if k % 7 == 0 else "moonHair" if (k + j) % 3 else "riverHair"
            strand(
                m,
                way,
                rng.uniform(0.000331, 0.001171),
                rng.uniform(0.000057, 0.00017),
                pigment=colour,
                density=0.813,
            )
        rigid(m, head.origin, 0, 1, anchor)
    temples = Model(head.name + " | silver temples")
    for s in (-1, 1):
        for i in range(107):
            x = rng.uniform(0.043, 0.061)
            y = rng.uniform(-0.069, -0.039)
            at = root(s * x, y)
            length = rng.uniform(0.139, 0.33)
            phase = rng.uniform(0, tau)
            way = []
            for k in range(21):
                u = k / 20
                curl = sin(9.17 * u + phase)
                edge = 0.083 + 0.0041 * curl + 0.007 * cos(4.1 * u)
                temp = Vector((s * edge, -0.061 - 0.053 * u + 0.009 * cos(5.7 * u + phase), at.z - length * u))
                point = at.lerp(temp, smooth(0, 0.413, u))
                point.z = at.z - length * u * (0.43 + 0.57 * u)
                way.append(point)
            strand(
                temples,
                way,
                rng.uniform(0.00027, 0.00079),
                0.000057,
                pigment="moonHair" if i % 3 else "riverHair",
            )
    side_lock = neck
    if compensation:
        # The temples must pass in front of the lapel as he tips his
        # chin back down. The loose tips respond later than the neck.
        onset = head.origin + Vector((0, -0.067, head.h + 0.063))
        keys = []
        for i in range(round(end * FPS) + 1):
            t = i / FPS
            tilt = compensation(max(0, t - 0.051))
            keys.append((t, (0, 0, 0), (min(0.0, tilt), 0.017 * sin(t * 2.17) if wind else 0, 0)))
        side_lock = joint(head.name + " | temple fall", onset, keys, parent=neck)
    rigid(temples, head.origin, 0, 1, side_lock)


def silver_portrait(end, blinks, *, wind, words=(), brows=(), smile=False, compensation=None, support=None):
    def fit(name, role, base, neck, h):
        head = Portrait(name, role, base, h, iris="irisGlaze")
        head.pattern = replace(head.pattern, skin=(0.531, 0.337, 0.231), hair=(0.43, 0.47, 0.537))
        heads.build(head, beard=False, headwear=False)
        fall(head, neck, end, wind=wind, compensation=compensation, support=support)
        if words:
            act(head, neck, end, name, words, brows, smile=smile, astonished=True)
        head.attach(neck, eyes(blinks, end))
        lashes(head)

    return fit


def longing(t):
    settle = smooth(3.71, 7.41, t)
    breathe = 0.0093 * sin(t * 1.937 + 0.53)
    return (
        (-0.031 - 0.043 * settle + breathe, 0.033, -0.103 + 0.031 * settle),
        (
            -0.213 - 0.051 * settle + 0.019 * cos(1.73 * t),
            -0.053 + 0.027 * settle,
            0.137 + 0.027 * sin(1.071 * t),
        ),
    )


def watching(at, end):
    face = silver_portrait(end, (1.03, 3.41, 5.617, 8.717, 11.37, 13.31, 16.417, 17.617), wind=True)
    standing(
        "Chen",
        at,
        0.591,
        end,
        longing,
        lambda s, t: lowered(s),
        "inkSatin",
        "silver",
        "porter",
        face,
        belt="night",
    )
