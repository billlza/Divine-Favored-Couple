"""Sit, transfer weight, take four steps, draw the silk, and emerge.
The fitted clothes and speaking face are separate dense surfaces.
"""

from math import cos, exp, sin, sqrt

from arm_ik import free_hand
from court_dress import mistress
from garment import sculpt, smooth
from jiange_house import eyes, hand_pose, lowered
from movement import FPS
from offering import finery
from palm_fit import glove, sample
from procession import ProcessionPath, pleats, procession

END = 17
FLOOR = 16.473
X = 4.917
Y = 19.127
DROP = 0.314
SETBACK = 0.366
ROUTE = ProcessionPath(X, Y, 15.783, 207, 10, 10, rest=(4, 284))
AT_SCREEN = ROUTE.runs()[0].last
SCREEN = AT_SCREEN - 0.471
COAT = "keeperSilk"
EDGE = "gold"
WORDS = (
    (2.971, 0.219, 0.213),
    (3.297, 0.291, 0.71),
    (3.663, 0.227, 0.934),
    (4, 0.273, 0),
    (4.344, 0.233, 0.617),
    (4.694, 0.261, 0.84),
    (4.963, 0.181, 0.316),
    (6.546, 0.271, 0.136),
    (6.911, 0.26, 0.823),
    (7.274, 0.241, 0.346),
    (13.681, 0.241, 0.837),
    (13.929, 0.173, 0.147),
    (14.25, 0.231, 1),
    (14.577, 0.191, 0.441),
    (14.931, 0.279, 0.823),
    (15.247, 0.231, 0.343),
    (15.667, 0.297, 0.691),
    (16.051, 0.214, 0.141),
    (16.416, 0.241, 0.931),
)
BROWS = (
    (0, 0.119),
    (1.831, 0.11),
    (2.661, 1),
    (3.911, 0.571),
    (4.681, 0.86),
    (5.97, 0.211),
    (6.811, 0.96),
    (7.604, 0.311),
    (10.491, 0.21),
    (12.741, 0.696),
    (13.796, 0.396),
    (14.254, 1),
    (15.56, 0.481),
    (16.442, 0.916),
    (END, 0.521),
)


def seated(t):
    return 1 - smooth(7.211, 8.347, t)


def lift(t, *, curve=seated):
    f = curve(t)
    # The pelvis moves over the feet before the knees finish
    # straightening. Keep the shins fixed through this forward transfer.
    advance = 0.047 * 4 * f * (1 - f)
    return (0, SETBACK * f - advance, -DROP * f), 0.084 * f


def lap(x, y, z):
    # Lead with the knees. The higher back drape stays on the
    # seat while the forward panels hang in front of the shins.
    free = 1 - smooth(0.541, 0.927, z)
    front = smooth(0.161, -0.21, y)
    lift = smooth(0.217, 0.681, z) * free
    seat = smooth(0.407, 0.583, z)
    length = (0.71 + seat * 0.83) * free + (1 - free)
    a = (
        x * (1 + 0.101 * lift),
        y * length - SETBACK * free + 0.149 * lift,
        z + DROP * min(1, max(0, (0.927 - z) / 0.382)),
    )
    # Convert the travelling flare into a supported apron. In the
    # seated key the hip moves back, but the knees stay over the toes.
    # A soft limit rolls the leading panel over the two kneecaps while
    # preserving the smaller pleats and leaving the cushion seam alone.
    ax, ay, az = a
    band = smooth(0.227, 0.523, z) * (1 - smooth(0.649, 0.843, z))
    knees = exp(-(((abs(x) - 0.109) / 0.073) ** 2))
    held = smooth(0.039, -0.113, y)
    excess = -(ay + SETBACK) - (0.109 + 0.019 * knees)
    return_fold = 0.5 * (excess + sqrt(excess**2 + 0.00041))
    gather = smooth(0.341, 0.533, z) * (1 - smooth(0.643, 0.893, z))
    edge = 1 - smooth(0.104, 0.367, z)
    a = (
        ax,
        ay + held * (0.871 * band * return_fold + 0.007 * gather * sin(31 * x + 7.1 * z)),
        az + gather * held * (0.023 + 0.011 * knees + 0.0049 * sin(34 * x - 11 * z))
        - edge * (0.053 + 0.007 * cos(27 * x + 13 * y)),
    )
    # A silk wake trails the legs as each step lands. The full
    # fringe and the silver piping ride on this continuous strip.
    swell = 1 - smooth(0.286, 0.881, z)
    b = (
        x + 0.037 * swell * cos(4.77 * z + 3 * x),
        y + (0.066 + 0.027 * sin(31 * x + 2 * z)) * swell * (1 - 1.72 * front),
        z + swell * (0.016 + 0.015 * sin(21 * x + 8 * y)),
    )
    return a, b


def transfer(hem, walk, *, path=ROUTE, curve=seated):
    pleats(hem, lift=0.031, stride=(Y - path.last) / path.steps)

    def weights(i):
        return curve(i / FPS), max(walk[i])

    sculpt(hem, lap, weights, len(walk))


def mood(t):
    listen = smooth(1.513, 2.39, t)
    dismay = smooth(2.063, 2.691, t) * (1 - smooth(2.781, 3.839, t))
    insist = smooth(3.126, 4.117, t) * (1 - smooth(4.761, 5.871, t))
    rise = smooth(6.681, 7.437, t) * (1 - smooth(7.57, 8.614, t))
    swing = ROUTE.swing(t)
    halt = smooth(10.21, 10.67, t) * (1 - smooth(11.831, 12.261, t))
    accuse = smooth(12.967, 14.16, t)
    sharp = smooth(13.919, 14.309, t) * (1 - smooth(14.521, 15.347, t))
    chest = (
        0.041
        - 0.093 * dismay
        + 0.071 * insist
        + 0.291 * rise
        + 0.013 * sin(2.41 * t)
        + 0.116 * sharp,
        0.026 * swing + 0.047 * dismay - 0.03 * sharp,
        -0.237 * (1 - listen) - 0.074 * insist - 0.098 * swing - 0.119 * accuse,
    )
    head = (
        0.079
        - 0.149 * listen
        - 0.111 * dismay
        - 0.091 * rise
        + 0.089 * sharp
        + 0.029 * sin(t * 2.817),
        0.081 - 0.094 * listen - 0.064 * dismay + 0.091 * insist + 0.117 * sharp,
        -0.271 * (1 - listen)
        - 0.129 * insist
        + 0.078 * swing
        + 0.341 * halt
        - 0.151 * accuse
        + 0.119 * sin(t * 0.876),
    )
    return tuple(z * (1 - halt) for z in chest), head


def gesture(s, t, pull):
    sit = hand_pose(s, 0.343, -0.235, 1.091, (-0.23 * s, -0.64, -0.651))
    ask = hand_pose(
        s, 0.317, -0.41, 1.218, (-0.21 * s, -0.714, 0.097), (-0.371 * s, -0.12, 0.631)
    )
    ready = hand_pose(s, 0.369, -0.214, 0.969, (0.09 * s, -0.681, -0.767))
    point = hand_pose(
        s, 0.263, -0.507, 1.367, (-0.081, -0.811, 0.283), (0.63, -0.27, -0.777)
    )
    lower = hand_pose(
        s, 0.346, -0.439, 1.244, (-0.417, -0.821, -0.011), (0.413, -0.378, -0.639)
    )
    beat = ROUTE.swing(t) * s
    stride = hand_pose(
        s,
        0.364,
        -0.137 + 0.111 * beat,
        0.862 + 0.084 * abs(beat),
        (-0.094 * s, -0.371 + 0.421 * beat, -1),
    )
    start = [(0, sit), (2.347, sit)]
    if s < 0:
        return sample(
            [
                *start,
                (3.318, ask),
                (4.749, ask),
                (5.871, sit),
                (6.879, sit),
                (7.417, ready),
                (8.714, stride),
                (12.28, stride),
                (13.487, ask),
                (14.223, point),
                (14.547, point),
                (15.341, lower),
                (16.137, point),
                (16.416, point),
                (END, lower),
            ],
            t,
        )
    # Roll the forearm through palm-down before presenting the pad.
    # Interpolating directly from a swinging wrist can switch the
    # quaternion arc when the forward reach is nearly antiparallel.
    turn = hand_pose(
        s, 0.279, -0.253, 1.128, (0.091, -0.931, 0.019), (0.071, -0.121, -0.931)
    )
    return sample(
        [
            *start,
            (6.979, sit),
            (7.413, ready),
            (8.718, stride),
            (9.691, stride),
            (10.107, turn),
            *pull,
            (12.171, turn),
            (12.883, stride),
            (14.161, stride),
            (15.611, lowered(s)),
        ],
        t,
    )


def sleeves(name, base, chest, times):
    from silk_screen import draw

    for s in (-1, 1):
        label = f"{name} | arm {s:+}"
        palm = glove(label, s, role="mender", gesture="indicate" if s < 0 else "rest")
        pull = draw(palm) if s > 0 else []
        poses = [gesture(s, t, pull) for t in times]
        free_hand(
            label,
            base,
            s,
            poses,
            COAT,
            EDGE,
            chest,
            role="mender",
            palm=palm,
            tied=True,
            layered=True,
            phase=1.71 + 0.891 * s,
            outward=1.171,
            setback=0.091 if s > 0 else 0.089,
        )


def mistress_exit(p):
    lids = eyes((0.516, 2.136, 4.247, 6.274, 7.79, 9.673, 12.316, 15.62), END)
    face = mistress(lids, END, lambda t: mood(t)[1], words=WORDS, brows=BROWS)
    return procession(
        "Yuyao",
        ROUTE,
        p.elevation,
        END,
        mood,
        face,
        sleeves,
        role="mender",
        coat=COAT,
        edge=EDGE,
        belt="teal",
        adornments=finery,
        prelude=lift,
        drape=transfer,
    )
