"""Lin's line of attack and Zhao's measured squeeze.
Metres, Z up. Until impact the shoulders drive the arm, after it the
elbow yields first. Gaze catches up with the hand a few frames later.
"""

from math import pi, sin

from mathutils import Vector

from arm_ik import carried
from brief_chart import FLOOR
from felines import rigid
from garment import smooth
from jacket_pose import cuff
from jiange_house import hand_pose
from lin_portrait import SCALE, lin_face
from office_cast import stand
from officer_fist import fist
from palm_fit import blend, tuck_tail
from preparation import kitchen_portrait
from street_actor import gesture, jacket_arm

LIN = Vector((4.137, 3.831, FLOOR))
ZHAO = Vector((3.941, 9.337, FLOOR))
END = 16
HIT = 3.25


def move(t):
    draw = smooth(1.417, 2.917, t) - smooth(2.917, HIT, t)
    drive = smooth(2.917, HIT, t) - smooth(3.391, 4.23, t)
    return draw, drive


def behind(t):
    draw, drive = move(t)
    shock = smooth(3.337, 4.073, t) - smooth(4.177, 5.871, t)
    study = smooth(4.417, 6.131, t) - smooth(6.813, 7.811, t)
    check = smooth(7.311, 8.471, t) - smooth(10.717, 12.673, t)
    waist = (
        0.013 * sin(2.981 * t) - 0.061 * draw + 0.213 * drive - 0.181 * shock + 0.11 * study,
        0.037 * draw - 0.057 * drive,
        0.253 * draw - 0.253 * drive + 0.213 * check,
    )
    gaze = (
        0.147 * draw - 0.127 * drive + 0.13 * shock + 0.223 * study + 0.093 * sin(1.37 * t),
        0.087 * shock - 0.091 * study,
        -0.177 * draw + 0.211 * drive + 1.137 * check,
    )
    return waist, gaze


def strike(s, t):
    draw, drive = move(t)
    raise_arm = smooth(0.271, 1.477, t) - smooth(6.771, 8.27, t)
    investigate = smooth(4.231, 5.713, t) - smooth(6.871, 7.671, t)
    low = hand_pose(s, 0.283, -0.103, 0.839, (-s * 0.17, -0.271, -1))
    high = hand_pose(s, 0.243, -0.337, 1.357 + 0.057 * s, (-0.24 * s, -0.917, 0.313), (-0.31 * s, -0.13, -1))
    pose = blend(low, high, raise_arm)
    if s < 0:
        return blend(pose, hand_pose(s, 0.237, -0.197, 1.193, (0.217, -0.61, 0.671)), drive)
    back = hand_pose(s, 0.277, -0.167, 1.241, (-0.33, -1, 0.21), (-0.43, -0.071, -1))
    straight = hand_pose(s, 0.291, -0.561, 1.421, (0.161, -1, 0.19), (-0.137, -0.171, -0.97))
    read = hand_pose(s, 0.083, -0.393, 1.271, (-0.713, -0.071, 0.613), (-0.67, -0.81, -0.117))
    return blend(blend(blend(pose, back, draw), straight, drive), read, investigate)


def punch(label, base, waist, times, s):
    cuff(label, base, s, waist, fist(label, s), [strike(s, t) for t in times], "agencyBlue")


def follow(t):
    lean = smooth(1.41, 3.231, t) - smooth(3.231, 3.791, t)
    up = smooth(7.071, 9.13, t) - smooth(13.37, 14.731, t)
    squeeze = smooth(10.13, 11.317, t) - smooth(12.33, 13.337, t)
    return (0.037 + 0.073 * lean + 0.011 * sin(t * 2.373), -0.077 * up, -0.31 * up), (
        0.217 + 0.247 * up + 0.071 * squeeze,
        0.071 * lean - 0.057 * squeeze,
        0.27 - 0.131 * lean + 0.113 * up,
    )


def raised(s, t):
    up = smooth(7.771, 9.733, t) - smooth(13.271, 15.27, t)
    flex = smooth(10.43, 11.37, t) - smooth(12.37, 13.11, t)
    down = hand_pose(s, 0.277, -0.131, 0.851, (-0.17 * s, -0.39, -1))
    guard = hand_pose(s, 0.181, -0.391, 1.213, (-0.731, -0.41, 0.671), (-0.137, 0.93, 0.231))
    return blend(
        down,
        blend(guard, hand_pose(s, 0.167, -0.359, 1.291, (-0.517, -0.211, 0.871), (-0.371, 0.73, 0.217)), flex),
        up,
    )


def curl(t):
    """The intermediate key has full weight on the way in and out."""
    a = smooth(9.5, 10.25, t) - smooth(12.875, 13.5, t)
    b = smooth(10.25, 11.25, t) - smooth(12.25, 12.875, t)
    return a - b, b


def squeeze(label, base, waist, times, s):
    coat = "nightWool"
    if s == -1:

        def rest(t):
            return hand_pose(s, 0.271, -0.139, 0.863 + 0.013 * sin(t * 2.37), (0.29, -0.33, -1))

        gesture(label, base, s, [rest(t) for t in times], "dyer", waist, coat, ribbed=True)
        return
    clenching_hand(label, base, waist, times, s, coat, raised, curl)


def clenching_hand(label, base, waist, times, s, coat, path, weights):
    """Bind the same three finger poses to a measured wrist path."""
    poses = [path(s, t) for t in times]
    hinge = carried(label + " | wrist", base, poses, parent=waist)
    start, rotation = poses[0]

    def fitted(release):
        palm = fist(label, s, release=release)
        tuck_tail(palm, Vector())
        palm.points = [tuple(start + rotation @ Vector(v)) for v in palm.points]
        return palm

    hand = rigid(fitted(1), base, 0, 1, hinge)
    hand.shape_key_add(name="Basis", from_mix=False)
    for i, (key, w) in enumerate((("Curl", 0.51), ("Clench", 0))):
        pose = hand.shape_key_add(name=key, from_mix=False)
        for v, q in zip(pose.data, fitted(w).points, strict=True):
            v.co = q
        for k, t in enumerate(times):
            pose.value = weights(t)[i]
            pose.keyframe_insert("value", frame=k + 1)
    jacket_arm(label, base, s, [p for p, _ in poses], waist, coat, ribbed=True)


def try_strength():
    def lin(name, base, neck):
        words = (
            (3.93, 0.213, 0.439),
            (4.37, 0.197, 0.73),
            (4.693, 0.233, 0.41),
            (5.0, 0.201, 1),
            (5.23, 0.173, 0.47),
            (5.927, 0.171, 0.619),
            (6.25, 0.217, 0.919),
            (6.437, 0.123, 0.39),
            (6.75, 0.209, 0),
        )
        brows = (
            (0, 0),
            (2.71, -0.21),
            (3.213, -0.43),
            (3.711, 1),
            (4.317, 0.77),
            (5.217, 0.97),
            (6.31, 0.531),
            (7.437, 0.117),
            (9.317, 0.317),
            (END, 0.031),
        )
        lin_face(
            name,
            base,
            neck,
            END,
            (0.317, 2.33, 3.431, 4.791, 6.973, 9.31, 12.471, 15.317),
            words=words,
            brows=brows,
        )

    stand(
        "Lin",
        LIN,
        pi / 2,
        END,
        scale=SCALE,
        role="dyer",
        coat="agencyBlue",
        pose=behind,
        portrait=lin,
        hood=True,
        animate=punch,
    )
    stand(
        "Zhao Ying",
        ZHAO,
        -0.313,
        END,
        role="dyer",
        coat="nightWool",
        pose=follow,
        portrait=kitchen_portrait(END, False),
        hood=True,
        animate=squeeze,
    )
