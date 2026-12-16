"""Chen reaches towards the loose cord, without taking the charm out of the player's hands."""

import numpy as np
from hand_anatomy import fit_phalanges, pose_hand
from hand_cuff import cuff, knit
from hand_material import skin
from hand_topology import hand_source
from mathutils import Euler, Matrix, Vector
from wanqing.gestures import palm
from wanqing_parcel import ORIGIN
from workshop import empty

WRIST = np.array((.22184, .1982, .07329))
ELBOW = np.array((.493, .099, .184))
# Distal joint targets relative to the wrist, in mm. All fifteen lengths come from the licensed hand.
REACH = (
    ((-43, 56, 17), (-55, 86, 27), (-49, 104, 42)),
    ((-27, 122, 4), (-28, 142, 15), (-28, 156, 32)),
    ((1, 127, 6), (1, 147, 24), (0, 154, 48)),
    ((20, 116, 6), (21, 130, 23), (22, 133, 46)),
    ((38, 100, 3), (38, 110, 17), (39, 112, 34)),
)
MARKS = (
    (1, 5, (.417, .126, .181), (.041, .223, -.186)),
    (25, 30, (.258, .206, .106), (.018, .056, -.029)),
    (44, 57, WRIST, (0, 0, 0)),
    (81, 81, (.421, .114, .176), (-.041, .168, -.024)),
)
LAST = MARKS[-1][1]


def pose(frame):
    """A 24 Hz reach, a short hesitation above the paper, and a turn away from the knot."""
    prev, position, rotation = 0, Vector(MARKS[0][2]), Euler(MARKS[0][3]).to_quaternion()
    for start, end, point, angles in MARKS:
        target = Vector(point)
        turn = Euler(angles).to_quaternion()
        if frame < start:
            t = (frame - prev) / (start - prev)
            weight = t ** 3 * (10 + t * (6 * t - 15))
            return position.lerp(target, weight) - Vector(ORIGIN), rotation.slerp(turn, weight)
        if frame <= end:
            return target - Vector(ORIGIN), turn
        prev, position, rotation = end, target, turn
    raise ValueError(f"Frame {frame} outside the reaching action")


def approach(opened):
    source = hand_source()
    skin(source, "ChenHand")
    knit()
    hand = empty("Reaching", WRIST - ORIGIN, opened)
    axes = palm("R", (-.926, .352, -.161), (.05, -.374, -.897))
    # Supinate at the wrist, so the pad of the index reaches the cord before the curled middle finger.
    axes = axes @ np.asarray(Matrix.Rotation(-.57, 3, Vector(axes[1]))).T
    targets = fit_phalanges(source[2], np.asarray(REACH) * .001) @ axes
    pose_hand("Chen's right hand", hand, source, np.zeros(3), axes, targets, "ChenHand", elbow=ELBOW - WRIST)
    cuff(hand, ELBOW - WRIST)
    hand.rotation_mode = "QUATERNION"
    for frame in range(1, LAST + 1):
        hand.location, hand.rotation_quaternion = pose(frame)
        for channel in ("location", "rotation_quaternion"):
            if not hand.keyframe_insert(data_path=channel, frame=frame, group="Approach"):
                raise RuntimeError(f"Hand keyframe failed at {frame}")
    return hand
