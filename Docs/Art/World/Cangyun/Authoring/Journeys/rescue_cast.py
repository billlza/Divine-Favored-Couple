"""Chen's boast, the disciple's inference and the memory of a vow."""

from functools import partial
from math import cos, sin

from mathutils import Vector

from garment import smooth
from jade_players import moment
from jasmine import jasmine
from jiange_house import hand_pose, lowered
from native_performance import author
from palm_fit import blend
from quiet_nods import turn
from silver_drape import silver_portrait
from standing_cast import close_face, standing

Z = 17.241
LI = Vector((4.217, 12.417, Z))
CHEN = Vector((4.713, 15.319, Z))
YUN = Vector((6.731, 13.31, Z))
YUE = Vector((6.831, 15.717, Z))
END = 20.0


def think(rest, t):
    listen = moment(t, 0.417, 2.31, 4.217, 5.43)
    plan = moment(t, 4.173, 5.371, 8.171, 8.731)
    help = moment(t, 8.531, 9.413, 10.61, 12.317)
    hear = moment(t, 11.137, 12.171, 13.17, 14.471)
    still = moment(t, 13.73, 15.417, 16.53, 19.171)
    breath = 0.013 * sin(t * 2.193) + 0.003 * cos(7.713 * t)
    lean = 0.011 + 0.037 * plan + 0.064 * help - 0.029 * hear + 0.041 * still
    glance = 0.047 * listen - 0.039 * plan + 0.053 * help - 0.083 * still + 0.039 * hear
    head = turn(glance + breath, -0.157 - 0.19 * help + 0.013 * cos(1.13 * t), 0.081 * plan - 0.021 * help)
    torso = turn(breath - lean, -0.071 - 0.097 * help, 0.023 * plan)
    poses = {
        "offset": Vector(),
        "spine": turn(-lean * 0.51 + breath, -0.037),
        "chest": torso,
        "neck": turn(glance * 0.471 - 0.33 * lean, -0.073 - 0.11 * help, 0.031 * plan),
        "head": head,
    }
    for sign, side in ((1, "L"), (-1, "R")):
        reach = plan if side == "R" else 0.741 * help
        poses["shoulder_" + side] = torso
        poses["upperarm_" + side] = turn(
            0.053 + 0.117 * reach, -0.11 * sign * reach, sign * (0.141 + 0.093 * reach)
        )
        poses["forearm_" + side] = turn(
            0.151 + 0.437 * reach + breath, -0.17 * sign * reach, sign * (0.137 + 0.113 * reach)
        )
        poses["hand_" + side] = turn(0.127 + 0.417 * reach, -0.147 * sign * reach, sign * 0.047)
    for j in range(3):
        delay = t - 0.113 * j
        lag = moment(delay, 4.317, 5.413, 8.973, 10.41)
        poses[f"hair_{j}"] = turn(
            -0.071 - 0.047 * lag + 0.013 * sin(2.31 * delay),
            0.017 * cos(2 * delay),
            -0.417 + 0.051 * j + 0.039 * lag,
        )
    return poses


def boast(t):
    proud = moment(t, 1.737, 3.73, 4.91, 6.373)
    ask = moment(t, 5.317, 7.31, 9.73, 11.137)
    reply = moment(t, 10.937, 11.491, 11.673, 12.237)
    remember = smooth(12.73, 15.373, t)
    look = smooth(16.413, 18.371, t)
    chest = (
        -0.053 - 0.121 * proud + 0.091 * ask + 0.051 * remember + 0.013 * sin(2.141 * t),
        0.019 + 0.057 * proud,
        -0.107 + 0.071 * proud + 0.131 * remember,
    )
    eyes = (
        -0.037 - 0.357 * proud + 0.097 * ask + 0.117 * reply + 0.147 * remember - 0.091 * look,
        0.067 * ask,
        -0.017 + 0.161 * proud + 0.331 * remember - 0.317 * look,
    )
    return chest, eyes


def weight(t):
    # Undo the head's inclination at the nape. The collar carries most
    # of the length even when the chin is raised high.
    chest, head = boast(t)
    return -0.273 - 0.81 * (chest[0] + head[0])


def sleeve(s, t):
    show = moment(t, 0.37, 1.571, 3.137, 5.717)
    aware = moment(t, 12.73, 14.137, 16.71, 18.371) if s > 0 else 0
    gesture = hand_pose(s, 0.431, -0.247, 1.119, (-0.317 * s, -0.913, 0.117))
    consider = hand_pose(s, 0.241, -0.37, 1.237, (-0.417 * s, -0.37, 0.891))
    return blend(blend(lowered(s), gesture, show), consider, aware)


def wait(t):
    startle = moment(t, 1.871, 2.651, 3.471, 5.373)
    follow = moment(t, 5.13, 6.71, 10.37, 12.471)
    hope = smooth(9.031, 10.471, t)
    return (
        (0.031 - 0.117 * startle + 0.043 * hope + 0.009 * sin(t * 1.71), 0.01, 0.073 - 0.171 * follow),
        (
            0.013 - 0.091 * startle + 0.113 * hope,
            -0.071 * follow,
            0.071 - 0.417 * follow + 0.021 * cos(t * 1.913),
        ),
    )


def onlookers():
    for name, at, yaw, cloth, edge, skin, tuck in (
        ("Baiyu", YUN, -2.217, "peacockCloth", "silver", (0.53, 0.317, 0.237), None),
        ("Yue", YUE, -1.21, "tideWeave", "oldLinen", (0.617, 0.351, 0.243), 1),
    ):
        offset = 0.371 if name == "Baiyu" else 0.0
        face = close_face(
            END,
            tuple(t + offset for t in (0.417, 2.31, 4.71, 8.173, 11.137, 14.317, 17.117, 19.13)),
            skin=skin,
            hairstyle=partial(jasmine, formal=True, tucked=tuck),
        )
        standing(
            name,
            at,
            yaw,
            END,
            lambda t, delay=offset: wait(max(0, t - delay)),
            lambda s, t: lowered(s),
            cloth,
            edge,
            "dyer",
            face,
        )


def proposal():
    words = (
        (0.437, 0.21, 0.57),
        (0.731, 0.17, 0.31),
        (1.0, 0.157, 0.873),
        (1.31, 0.17, 0.39),
        (1.73, 0.137, 0.717),
        (1.973, 0.193, 0.43),
        (2.25, 0.183, 1.0),
        (2.57, 0.151, 0.31),
        (2.917, 0.31, 0.0),
        (3.71, 0.61, 0.0),
        (4.061, 0.41, 0.0),
        (4.37, 0.331, 0.13),
        (11.31, 0.217, 0.417),
        (11.71, 0.27, 0.71),
        (12.17, 0.31, 0.237),
    )
    brows = (
        (0, 0.037),
        (1.0, 0.971),
        (1.471, 0.17),
        (2.73, 0.791),
        (4.31, 0.54),
        (5.71, 0.19),
        (7.31, -0.157),
        (10.71, 0.51),
        (12.17, 0.761),
        (15.171, -0.21),
        (18.731, 0.031),
        (END, 0.27),
    )
    face = silver_portrait(
        END,
        (0.817, 2.73, 4.913, 5.873, 9.13, 12.917, 14.171, 16.37, 18.91),
        wind=True,
        words=words,
        brows=brows,
        smile=True,
        compensation=weight,
    )
    standing("Chen", CHEN, -0.131, END, boast, sleeve, "inkSatin", "silver", "porter", face, belt="night")
    onlookers()
    return author(LI, 0.0, END, think, name="bait_plan")
