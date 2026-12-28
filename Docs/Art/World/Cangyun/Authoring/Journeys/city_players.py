"""An unworried basket carrier continues walking straight past
a cultivator who recoils as the sealing strokes close over the road.
"""

from math import cos, sin

from mathutils import Vector

from garment import smooth
from herb_gatherers import basket_sleeves
from jade_players import moment
from jiange_house import hand_pose, lowered
from palm_fit import blend
from procession import ProcessionPath, procession
from standing_cast import close_face, standing
from wine_court import END, Z

ALARM = Vector((4.731, 14.937, Z - 0.00371))
CARRIER = ProcessionPath(3.073, 18.431, 11.677, 251, 16, 12)


def pass_by(p):
    def stride(t):
        beat = CARRIER.swing(t)
        travel = CARRIER.effort(t)
        return (0.051 * travel + 0.011 * sin(2.31 * t), 0.021 * beat, -0.093 * beat), (
            0.069 * travel - 0.031,
            -0.011 * cos(t * 1.713),
            0.053 * beat + 0.049 * sin(0.873 * t),
        )

    face = close_face(END, (2.371, 5.31, 7.91, 10.77, 13.73, 17.31, 19.71), skin=(0.663, 0.393, 0.241))
    procession(
        "Seller",
        CARRIER,
        p.elevation,
        END,
        stride,
        face,
        basket_sleeves(CARRIER, "hemp", "teal"),
        role="dyer",
        coat="hemp",
        edge="teal",
        belt="deepBand",
        shaped=False,
    )


def recoil(t):
    notice = smooth(11.371, 12.31, t)
    stop = moment(t, 11.971, 12.71, 13.07, 14.313)
    call = moment(t, 13.441, 14.731, 15.713, 16.631)
    follow = smooth(16.07, 18.91, t)
    return (
        0.063 - 0.181 * notice - 0.127 * stop + 0.173 * call + 0.01 * sin(2.7 * t),
        0.057 * stop,
        -0.21 * follow + 0.139 * call,
    ), (
        0.067 - 0.617 * notice - 0.117 * stop + 0.571 * call + 0.011 * cos(2.13 * t),
        -0.091 * call + 0.043 * stop,
        -0.147 * notice + 0.537 * call - 0.31 * follow + 0.019 * cos(1.07 * t),
    )


def warn(s, t):
    start = moment(t, 11.917, 12.917, 15.717, 18.171)
    lift = moment(t, 12.71, 14.117, 14.617, 16.73)
    if s < 0:
        high = hand_pose(s, 0.343, -0.387, 1.181 + 0.201 * lift, (-0.271, -0.743, 0.437), (0.21, -0.33, 0.91))
    else:
        high = hand_pose(s, 0.237, -0.47, 1.371 + 0.103 * lift, (0.137, -0.417, 0.633), (0.91, -0.237, -0.261))
    return blend(lowered(s), high, start)


def street(p):
    pass_by(p)
    face = close_face(
        END, (1.371, 4.77, 8.031, 10.471, 11.83, 12.27, 14.937, 17.371, 19.411), skin=(0.563, 0.313, 0.217)
    )
    standing("Rover", ALARM, -0.791, END, recoil, warn, "keeperSilk", "gold", "porter", face, pointing=1)
