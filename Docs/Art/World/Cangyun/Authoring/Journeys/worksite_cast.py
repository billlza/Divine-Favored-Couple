"""The same observer from the roof, now on the ground with Chen."""

from math import cos, pi, sin

from chen_portrait import MOUTH, portrait
from court_dress import lashes
from garment import smooth
from geometry import Model
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Vector
from night_saber import START, attached, saber
from office_cast import stand
from roof_wine import DRINKER
from speaking import act
from standing_cast import close_face, standing
from tide_spider import still
from tide_voices import END, beat, say
from weight_sword import palms

FLOOR = 0.763

REN = Vector((8.113, 12.937, FLOOR))
CHEN = Vector((8.137, 9.317, FLOOR))
SIZE = 0.66123
TURN = pi * 5 / 32
# Rotate about the pierced forehead, not the spider's midsection. The
# folded front legs must clear both boots and the blade as it drops.
SPIDER = REN + Vector((
    START.x + 0.019 + 0.381 * SIZE * sin(TURN),
    START.y - 0.117 - 0.381 * SIZE * cos(TURN),
    0,
))


def ren(t):
    study = 1 - smooth(1.917, 4.113, t)
    surprise = beat(t, 1.731, 2.53, 3.273, 4.431)
    measure = beat(t, 3.917, 4.73, 5.937, 7.13)
    effort = beat(t, 5.217, 6.43, 7.93, 9.473)
    free = beat(t, 9.017, 10.371, 11.13, 13.971)
    offer = beat(t, 11.731, 13.37, 16.31, 18.113)
    chest = (
        0.073 + 0.123 * study + 0.013 * sin(t * 2.1) + 0.13 * effort - 0.137 * free + 0.077 * offer,
        -0.037 * effort + 0.047 * free,
        -0.17 * effort + 0.091 * free - 0.097 * offer,
    )
    gaze = (
        0.493 * study - 0.13 * surprise - 0.107 * measure + 0.123 * effort - 0.073 * offer,
        0.023 + 0.061 * surprise - 0.097 * offer,
        -0.173 * study + 0.117 * measure + 0.471 * effort - 0.131 * free + 0.137 * offer,
    )
    return chest, gaze


def reach(s, t):
    if s > 0:
        return attached(ren(t)[0], t)
    rest = lowered(s)
    brush = hand_pose(s, 0.297, -0.357, 1.097, (0.137, -0.831, 0.271))
    point = hand_pose(s, 0.271, -0.451, 1.271, (0.231, -0.971, 0.151), (0.071, 0.071, 0.973))
    return arm_path(s, t, [
        (10.13, rest), (11.73, brush), (12.93, point), (14.71, point),
        (15.933, brush), (17.731, rest),
    ])


def invitation():
    body = Model("Worksite | fallen spider")
    still(body, SPIDER, SIZE, pi + TURN, fallen=True, detailed=True)
    body.build()
    face = close_face(
        END,
        (0.73, 1.87, 3.71, 6.11, 8.37, 11.317, 14.73, 17.617, 19.31),
        skin=(0.491, 0.271, 0.191),
        open_mouth=True,
        words=say(
            (108, (0.331, 0.917, 0.511, 0.773, 0.141, 0.913, 0.411, 0.771, 0.131, 0.471, 0)),
            (224, (0.731, 0.471, 0.91, 0.231, 0.417, 0.713, 0.17, 0.41, 0)),
            (291, (0.313, 0.93, 0.17, 0.73, 0.411, 1, 0.23, 0.713, 0.131, 0.613, 0)),
            (357, (0.77, 0.37, 0.89, 0.171, 0.51, 0.73, 0.17, 0.893, 0)),
        ),
        brows=((0, 0.13), (1.53, 0.237), (2.53, 1.0), (3.41, 0.531),
               (4.433, 0.153), (6.171, 0.417), (9.117, 0.313), (12.17, 0.731),
               (13.57, 0.417), (15.331, 0.81), (18.171, 0.231), (END, 0.131)),
    )
    standing(
        DRINKER, REN, 0, END, ren, reach, "deepBand", "bronze", "porter", face,
        hand_fit=palms, prop=saber, outward=1.417,
    )


def reaction(t):
    tip = beat(t, 5.137, 7.117, 9.397, 11.173)
    check = beat(t, 12.347, 13.971, 15.331, 17.113)
    incredulous = smooth(15.31, 17.613, t)
    return (
        (0.047 + 0.013 * sin(t * 2.131) + 0.073 * tip - 0.103 * incredulous, 0.031 * check, -0.057 * check),
        (0.091 + 0.217 * tip - 0.173 * incredulous, 0.071 * check - 0.117 * incredulous,
         -0.137 * tip + 0.137 * check - 0.223 * incredulous + 0.117 * smooth(18.531, 19.73, t)),
    )


def waiting():
    def mask(name, base, neck):
        head = portrait(name, base, 1.568)
        # A caught breath at the sales pitch, no invented spoken reply.
        words = say((393, (0.097, 0.377, 0.83, 1.0, 0.73, 0.23, 0.0)))
        brow = ((0, 0.13), (3.731, 0.173), (7.37, 0.137), (11.53, 0.197),
                (15.317, 0.27), (16.471, 1.0), (17.237, 0.73), (18.971, 0.23), (END, 0.31))
        act(head, neck, END, name, words, brow, mouth=MOUTH, astonished=True)
        head.attach(neck, eyes((1.317, 3.43, 6.113, 8.731, 11.173, 14.231, 16.37, 18.717), END))
        lashes(head)

    def arm(s, t):
        rest = lowered(s)
        if s > 0:
            return rest
        lift = hand_pose(s, 0.251, -0.327, 1.097, (0.571, -0.831, 0.313))
        return arm_path(s, t, [(15.317, rest), (16.731, lift), (17.517, lift), (19.431, rest)])

    stand("Chen", CHEN, pi, END, role="porter", coat="litCoat", hood=True, pose=reaction, hands=arm, portrait=mask)
