"""The two camps in the audience react at different times."""

from math import pi, sin, tau
from random import Random

from arm_ik import UP
from auction_marks import BIDDER, CHEN, CLOCK, DEBIAO, LEVEL
from civilian import person
from company import attendant, gaze_at
from garment import smooth
from mathutils import Quaternion, Vector
from movement import joint

RING = (
    (6.317, -2.613, "sandFlax", 1.741),
    (7.173, -1.691, "mulberry", 1.613),
    (7.583, -0.417, "linen", 1.761),
    (7.871, 1.057, "ink", 1.713),
    (5.377, 3.573, "brocade", 1.681),
    (4.03, 3.977, "nightWool", 1.81),
    (6.873, 2.831, "indigo", 1.673),
    (7.473, -3.431, "tailoredWool", 1.77),
)


def reaction(i, x, y, yaw):
    """Start facing Chen. Follow his hand, then glance at the bidder.
    Wrap the relative angle before limiting the neck's excursion.
    """
    wait = 0.11 * (i % 3) + 0.03 * i

    def towards(mark):
        a = gaze_at(x, y, mark) - yaw
        return max(-0.97, min(0.97, (a + pi) % tau - pi))

    recipient = towards(DEBIAO)
    reply = towards(BIDDER)

    def profile(time):
        t = time - wait
        shock = smooth(2.21, 2.497, t) - smooth(3.47, 4.687, t)
        nod = smooth(3.31, 3.717, t) - smooth(3.731, 4.07, t)
        glance = smooth(4.17, 4.71, t) - smooth(5.41, 6.13, t)
        follow = smooth(11.613, 12.31, t) - smooth(14.13, 14.719, t)
        answer = smooth(14.37, 15.071, t) - smooth(17.73, 18.39, t)
        lean = 0.021 * sin(2.33 * t + i) + (-0.157 * shock if i < 3 else 0.139 * nod)
        tilt = 0.083 * glance + 0.047 * shock
        turn = (1 if i % 2 else -1) * glance * 0.61 + recipient * follow + reply * answer
        local = Quaternion((1, 0, 0), lean) @ Quaternion((0, 1, 0), tilt)
        rot = Quaternion(UP, yaw + turn) @ local @ Quaternion(UP, -yaw)
        return (time, (0.0, 0.0, 0.0), rot.to_euler())

    return [profile(t) for t in CLOCK]


def audience():
    rng = Random("Mountain bids")
    for i, (x, y, coat, h) in enumerate(RING):
        name = f"Camp | spectator {i}"
        robed = i < 4 or i == 6
        scale = h / 1.69
        floor = LEVEL - 0.006 * scale + 0.00071 if robed else LEVEL - 0.003 * scale + 0.00071
        base = Vector((x, y, floor))
        yaw = gaze_at(x, y, CHEN)
        neck = base + Quaternion(UP, yaw) @ Vector((0.0, -0.017, 1.43)) * scale
        see = joint(name + " | gaze", neck, reaction(i, x, y, yaw))
        if robed:
            attendant(
                name,
                base,
                yaw,
                rng,
                role="mender" if i == 1 else "porter",
                height=h,
                coat=coat,
                trim="bronze",
                neck=see,
                ranked=True,
                together=i % 2 == 0,
            )
        else:
            person(name, base, yaw, rng, coat=coat, height=h, pose="at_rest", neck=see, eased=True)
