"""Wang receives the gesture. The bidder answers a moment later."""

from math import sin

from auction_marks import BIDDER, CHEN, CLOCK, DEBIAO, END
from company import gaze_at
from court_dress import lashes
from garment import smooth
from jacket_pose import cuff, standing_jacket
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Euler
from palm_fit import glove
from parted_hair import side_part
from speaking import act
from standing_cast import close_face, standing


def recipient():
    def observe(t):
        surprise = smooth(2.171, 2.643, t) - smooth(3.371, 4.771, t)
        wait = smooth(5.131, 6.319, t) - smooth(9.57, 10.37, t)
        receive = smooth(11.731, 12.237, t) - smooth(13.813, 14.913, t)
        listen = smooth(14.417, 15.53, t) - smooth(17.29, 18.71, t)
        eyes = 0.187 * listen + 0.219 * wait
        return (
            (
                0.013 * sin(2.517 * t) - 0.051 * surprise + 0.061 * receive,
                0.047 * surprise,
                0.361 * listen - 0.21 * wait,
            ),
            (
                0.071 * receive - 0.13 * surprise + 0.037 * wait + 0.017 * sin(2.11 * t),
                -0.031 * receive + 0.049 * listen,
                0.691 * listen - 0.471 * wait - eyes * 0.257,
            ),
        )

    def hands(s, t):
        first = hand_pose(s, 0.403, -0.217, 1.031, (0.193 * s, -0.671, -0.387))
        near = hand_pose(s, 0.267, -0.347, 1.191, (-0.581 * s, -0.371, 0.13))
        return arm_path(
            s,
            t,
            [
                (2.13, lowered(s)),
                (2.77, first),
                (3.61, first),
                (5.33, lowered(s)),
                (11.71, lowered(s)),
                (12.047, first),
                (12.773, near if s < 0 else first),
                (13.817, first),
                (15.41, lowered(s)),
            ],
        )

    face = close_face(
        END, (0.731, 2.17, 2.837, 5.27, 7.977, 10.31, 12.141, 14.411, 17.119, 19.391), skin=(0.497, 0.29, 0.181)
    )
    standing("Wang", DEBIAO, gaze_at(*DEBIAO.xy, CHEN), END, observe, hands, "brocade", "gold", "porter", face)


def bidder():
    def pose(t):
        hear = smooth(2.41, 3.39, t) - smooth(4.631, 5.587, t)
        glance = smooth(5.71, 6.737, t) - smooth(8.17, 9.31, t)
        watch = smooth(11.771, 12.973, t) - smooth(13.67, 14.641, t)
        object_ = smooth(13.817, 14.633, t) - smooth(16.413, 18.037, t)
        turn = watch + 0.79 * glance
        lean = 0.13 * object_ + 0.071 * hear + 0.013 * sin(t * 2.77)
        return (
            Euler((lean, 0.037 * object_, -0.397 * turn + 0.091 * object_)),
            Euler(
                (
                    0.173 * hear - 0.077 * object_ - 0.021 * turn + 0.017 * sin(t * 3.13),
                    0.127 * turn,
                    -0.83 * turn - 0.091 * object_,
                )
            ),
        )

    def face(name, origin, neck):
        head = side_part(name, origin, 1.568, spectacles=True)
        phrases = (
            (14.453, 0.137, 0.53),
            (14.751, 0.211, 0.913),
            (15.041, 0.217, 0.391),
            (15.353, 0.15, 0.71),
            (15.583, 0.141, 0.413),
            (15.833, 0.167, 1.0),
            (16.127, 0.191, 0.34),
            (16.377, 0.191, 0.813),
            (16.617, 0.221, 0.517),
            (16.861, 0.173, 0.813),
            (17.163, 0.187, 0.51),
            (17.417, 0.171, 0.0),
        )
        brows = (
            (0.0, 0.173),
            (2.47, 0.257),
            (3.23, 0.763),
            (4.71, 0.47),
            (5.913, 0.173),
            (7.47, 0.52),
            (11.71, 0.273),
            (12.977, 0.77),
            (13.497, 0.71),
            (14.417, 1.0),
            (16.123, 0.671),
            (17.73, 0.911),
            (19.17, 0.173),
            (END, 0.19),
        )
        act(head, neck, END, name, phrases, brows, astonished=True)
        head.attach(neck, eyes((1.43, 3.31, 4.137, 7.31, 10.71, 12.41, 13.91, 16.91, 18.33, 18.79), END))
        lashes(head)

    cloth = "tailoredWool"
    waist = standing_jacket(
        "Bidder",
        BIDDER,
        gaze_at(*BIDDER.xy, CHEN),
        CLOCK,
        pose,
        face,
        fabric=cloth,
        trim="nightWool",
        hood=False,
        trouser="nightWool",
    )
    for s in (-1, 1):
        palm = glove(f"Bidder | hand {s}", s, role="porter", gesture="clap" if s == -1 else "rest")
        ready = hand_pose(s, 0.317, -0.337, 1.071, (0.013, -0.597, -0.317))
        price = hand_pose(s, 0.377, -0.191, 1.589, (-0.037 * s, -0.147, 0.93), (0.013, -0.877, -0.057))
        urgency = hand_pose(s, 0.293, -0.431, 1.471, (-0.037 * s, -0.41, 0.857), (0.017, -0.813, -0.477))
        poses = [
            arm_path(
                s,
                t,
                [
                    (2.77, lowered(s)),
                    (3.33, ready),
                    (4.627, ready),
                    (5.47, lowered(s)),
                    (13.737, lowered(s)),
                    (14.137, ready),
                    (14.61, price if s < 0 else ready),
                    (15.833, urgency if s < 0 else ready),
                    (16.82, price if s < 0 else ready),
                    (17.637, ready),
                    (19.711, lowered(s)),
                ],
            )
            for t in CLOCK
        ]
        cuff(f"Bidder | arm {s}", BIDDER, s, waist, palm, poses, cloth)
