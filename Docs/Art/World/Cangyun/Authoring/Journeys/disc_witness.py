"""The handover request and the owner's reaction, on separate intervals."""

from math import sin
from random import Random

from mathutils import Vector

from brief_chart import FLOOR
from felines import rigid
from garment import smooth
from geometry import Model
from jiange_house import eyes, hand_pose
from movement import FPS
from office_cast import stand
from palm_fit import blend
from preparation import kitchen_portrait
from speaking import act
from street_portrait import cropped, glasses, untrimmed

END = 20
BREAK = 9.5
TABLE = Vector((4.731, 21.83, FLOOR + 0.961))
TOKUGAWA = (4.973, 22.887, FLOOR)


def lift(t, a, b, c, d):
    return smooth(a, b, t) * (1 - smooth(c, d, t))


def older_man(name, base, neck, h, *, grey):
    head = untrimmed(name, base, h, spectacles=grey, iris="irisGlaze")
    m = Model(name + " | brushed hair")
    loose = Model(name + " | escaped strands")
    cropped(m, h, grey, flyaways=loose)
    rigid(loose, base, 0, 1, neck)
    if grey:
        for i, (x, y, z) in enumerate(m.points):
            m.paint[i] = (0.173, 0.164, 0.147, 0.87 if abs(x) > 0.051 else 0.59)
        rng = Random("The grey visitor")
        for s in (-1, 1):
            for _ in range(37):
                x = s * rng.uniform(0.069, 0.082)
                z = h + rng.uniform(0.021, 0.071)
                m.cable(
                    "ashHair",
                    [(x, -0.013, z), (x, -0.036, z - 0.027), (x, -0.039, z - 0.069)],
                    0.00091,
                    end_radius=0.00031,
                    sides=5,
                )
        glasses(m, h)
    rigid(m, base, 0, 1, neck)
    return head


def guest(name, base, neck):
    head = older_man(name, base, neck, 1.568, grey=True)
    beats = (
        (0.931, 0.217, 0.313),
        (1.367, 0.219, 0.79),
        (1.673, 0.137, 0.37),
        (2.231, 0.117, 0.831),
        (61 / FPS, 0.193, 1),
        (2.941, 0.217, 0.36),
        (3.323, 0.213, 0.79),
        (3.731, 0.131, 0.183),
        (4.117, 0.217, 0.51),
        (4.71, 0.191, 0.879),
        (5.13, 0.213, 0.623),
        (132 / FPS, 0.197, 0),
    )
    brows = (
        (0, 0),
        (1.391, 0.731),
        (2.47, -0.211),
        (3.617, 0.413),
        (4.71, 0.617),
        (6.37, 0.211),
        (7.931, 0),
        (END, 0),
    )
    act(head, neck, END, name, beats, brows, smile=True)
    head.attach(neck, eyes((0.39, 2.17, 4.647, 6.637, 8.173), END))


def shock(name, base, neck):
    head = older_man(name, base, neck, 1.568, grey=False)
    words = (
        (12.411, 0.213, 0.539),
        (12.89, 0.173, 0.731),
        (13.44, 0.221, 0.341),
        (334 / FPS, 0.241, 1),
        (14.371, 0.174, 0.37),
        (14.917, 0.231, 0.873),
        (15.319, 0.213, 0.73),
        (15.681, 0.166, 0.241),
        (16.11, 0.217, 0.93),
        (398 / FPS, 0.213, 0),
    )
    brows = (
        (0, 0),
        (10.73, 0),
        (11.171, 1),
        (12.13, 0.711),
        (13.717, 0.947),
        (15.37, 0.313),
        (16.317, 0.651),
        (17.37, -0.31),
        (END, 0.13),
    )
    act(head, neck, END, name, words, brows, astonished=True)
    head.attach(neck, eyes((10.173, 11.371, 13.627, 15.131, 16.911, 19.341), END))


def questioning(t):
    incline = lift(t, 0.31, 2.17, 3.67, 5.77)
    press = lift(t, 3.871, 4.571, 5.071, 6.317)
    look = lift(t, 2.771, 3.711, 4.47, 5.713)
    breath = 0.019 * sin(t * 2.73)
    return (0.037 + 0.151 * incline - 0.071 * press + breath, 0.027 * press, 0.091 * look), (
        0.047 - 0.131 * incline,
        0.127 * press,
        0.071 + 0.379 * look + 0.041 * sin(t * 1.73),
    )


def startled(t):
    fall = smooth(10.917, 11.097, t)
    start = lift(t, 10.813, 11.171, 11.361, 12.313)
    study = lift(t, 11.73, 13.671, 16.17, 18.31)
    despair = smooth(16.37, 18.41, t)
    return (
        0.11 - 0.311 * start + 0.231 * study + 0.093 * despair,
        0.071 * start - 0.017 * study,
        0.039 * study,
    ), (
        0.241 + 0.147 * fall + 0.171 * start - 0.317 * study + 0.107 * despair,
        0.041 + 0.119 * start - 0.173 * study,
        0.047 + 0.061 * sin(t * 1.91) * fall,
    )


def hands(s, t, *, surprise=False):
    down = hand_pose(s, 0.271, -0.213, 0.861, (-s * 0.19, -0.571, -0.97))
    if surprise:
        fly = lift(t, 10.9, 11.171 + 0.03 * s, 11.47, 12.917)
        reach = smooth(11.441, 13.147 + 0.317 * s, t)
        # Keep the fingers clear as he leans over the far edge of the desk.
        down = hand_pose(s, 0.289, -0.207, 1.141, (-0.29 * s, -0.861, -0.071))
        catch = hand_pose(s, 0.373, -0.319, 1.217, (-0.137 * s, -1, 0.141))
        study = hand_pose(
            s, 0.213, -0.481, 1.351 + 0.013 * s, (-0.317 * s, -0.93, 0.027), (-0.41 * s, -0.187, -0.83)
        )
        return blend(blend(down, catch, fly), study, reach)
    if s < 0:
        return blend(
            down, hand_pose(s, 0.171, -0.343, 1.041, (0.731, -0.337, -0.61)), lift(t, 1.237, 2.417, 4.31, 6.17)
        )
    up = hand_pose(s, 0.331, -0.271, 1.181, (-0.061, -1, 0.47), (-0.47, -0.137, 0.771))
    offer = hand_pose(s, 0.157, -0.493, 1.117, (-0.31, -1, -0.17), (-0.21, 0.217, 0.91))
    return blend(
        down, blend(up, offer, lift(t, 2.63, 4.117, 5.331, 6.713)), lift(t, 0.617, 2.241, 5.57, 7.327)
    )


def reply(t, small):
    t -= 0.347 * small
    stiff = smooth(2.13, 3.817, t)
    sharp = lift(t, 4.371, 5.273, 5.411, 6.117)
    glance = lift(t, 6.671, 7.313, 7.417, 8.317)
    return (0.039 - 0.081 * stiff + 0.113 * sharp + 0.01 * sin(2.17 * t), 0.03 * sharp, 0.113 * glance), (
        -0.067 * stiff + 0.067 * sharp,
        0.047 * stiff - 0.13 * glance,
        0.033 * sin(1.39 * t) + (0.63 if small else -0.531) * glance,
    )


def staff(s, t):
    down = hand_pose(s, 0.247, -0.137, 0.831, (-s * 0.23, -0.33, -1))
    draw = hand_pose(s, 0.231, -0.271, 0.977, (-s * 0.433, -0.117, -0.841))
    return blend(down, draw, lift(t, 3.71 + 0.71 * s, 5.637 + 0.71 * s, 6.771, 8.331))


def testimony():
    stand(
        "Visitor",
        (5.391, -10.47, FLOOR),
        -0.617,
        END,
        role="porter",
        coat="tailoredWool",
        pose=questioning,
        portrait=guest,
        hands=hands,
    )
    for small, (who, x, y, yaw, key) in enumerate(
        (
            ("Zhao Ying", 3.663, -11.971, 2.207, "nightWool"),
            ("Xiang Xiaoyuan", 5.133, -12.871, 3.081, "seaThread"),
        )
    ):
        stand(
            who,
            (x, y, FLOOR),
            yaw,
            END,
            role="dyer",
            coat=key,
            hood=True,
            pose=lambda t, small=small: reply(t, small),
            portrait=kitchen_portrait(END, small),
            hands=staff,
        )
    stand(
        "Tokugawa",
        TOKUGAWA,
        -0.191,
        END,
        role="porter",
        coat="nightWool",
        pose=startled,
        portrait=shock,
        hands=lambda s, t: hands(s, t, surprise=True),
    )
