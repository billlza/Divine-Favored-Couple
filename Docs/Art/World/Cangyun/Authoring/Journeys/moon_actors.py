"""A half-finished approach, the second thought and the figure in the air."""

from math import cos, pi, sin, tau

from company import gaze_at
from garment import smooth
from jiange_house import arm_path, hand_pose, lowered
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
from moon_marks import CHEN, CLOUD, END, PAUSE, QINGRAN, STEPS, TIME, WALK
from mountain_walk import stroll
from movement import joint
from standing_cast import close_face, standing


def approach():
    def look(t):
        lean = smooth(0.31, 1.237, t) * (1.0 - smooth(2.501, 2.793, t))
        caught = smooth(2.357, 2.541, t) * (1.0 - smooth(2.541, 2.947, t))
        think = smooth(2.691, 3.734, t) * (1.0 - smooth(5.041, 6.671, t))
        glance = smooth(4.067, 4.931, t) * (1.0 - smooth(5.21, 6.631, t))
        up = smooth(8.271, 10.13, t)
        close = smooth(1.0, 2.5, t) * (1.0 - up)
        chest = Euler(
            (
                0.016 * sin(t * 2.31) - 0.117 * lean + 0.057 * caught - 0.061 * think,
                0.043 * glance - 0.031 * up,
                0.081 * close - 0.617 * up,
            )
        )
        neck = (
            0.063 + 0.121 * lean + 0.236 * think - 0.461 * up,
            -0.093 * think,
            0.09 + 0.081 * close - 0.33 * glance - 1.013 * up,
        )
        return chest, neck

    stroll(
        CHEN,
        TIME,
        STEPS,
        WALK,
        2,
        look,
        blinks=(0.31, 2.517, 3.83, 6.271, 8.671, 13.514, 17.53),
        yaw=pi,
        staggered=True,
    )


def scrolls(body, belt, coat, trim):
    """Paired cloud scrolls, couched to the folds of the outer coat."""
    front = BVHTree.FromPolygons(body.points, body.faces)

    def surface(x, h):
        p = front.ray_cast((x, -0.41, h), (0, 1, 0), 0.416)[0]
        if p is None:
            raise ValueError(f"Detached cloud scroll at {x},{h}")
        return p + Vector((0, -0.00117, 0))

    for side in (-1, 1):
        for row in range(3):
            angle = 0.35 + pi * (row % 2)
            middle = 1.161 + 0.071 * row
            phase = 0.23 + 0.47 * row
            x = 0.076 + 0.013 * row
            for w in (0.0, 0.0047):
                loop = []
                for i in range(67):
                    u = i / 66
                    a = angle + tau * 1.53 * u
                    r = 0.0037 + 0.029 * u + w
                    loop.append(surface(side * (x + r * cos(a)), middle + r * 0.81 * sin(a)))
                body.cable(trim if w == 0 else "seaThread", loop, 0.00117, sides=6, end_radius=0.00083)
            tail = [
                surface(side * (x + 0.037 * cos(phase + j * 0.09)), middle + 0.017 + 0.019 * sin(phase + j * 0.09))
                for j in range(18)
            ]
            body.cable("linen", tail, 0.00117, end_radius=0.00031, sides=5)
        path = [surface(side * (0.052 + 0.005 * sin(j * 0.6)), 1.113 + 0.006 * j) for j in range(37)]
        body.cable("gold", path, 0.00153, sides=6)
        for j in range(3, 35, 4):
            body.cushion("jade", path[j], (0.0037, 0.0036, 0.0067), sides=8, loops=5)


def suspended():
    def fold(t):
        descend = smooth(8.31, 10.417, t)
        lift = smooth(11.179, 12.716, t) - smooth(13.17, 14.37, t)
        laugh = smooth(13.791, 14.87, t) - smooth(15.61, 16.81, t)
        return (
            (0.047 * (1.0 - descend) + 0.013 * sin(2.37 * t), 0.033 * lift, -0.079 * lift),
            (
                0.257 + 0.047 * lift - 0.153 * laugh,
                0.077 * laugh,
                0.039 - 0.049 * descend + 0.007 * sin(2.411 * t),
            ),
        )

    def wrist(s, t):
        down = lowered(s)
        if s > 0:
            return down
        loose = hand_pose(s, 0.371, -0.193, 1.014, (0.23, -0.671, -0.83))
        open_hand = hand_pose(s, 0.374, -0.356, 1.201, (0.151, -0.973, 0.31), (0.31, 0.187, 0.971))
        return arm_path(
            s,
            t,
            [
                (11.17, down),
                (12.13, loose),
                (12.773, open_hand),
                (14.137, open_hand),
                (15.811, loose),
                (17.271, down),
            ],
        )

    arrival = []
    for t in TIME:
        flight = 1.0 - smooth(PAUSE, 10.917, t)
        arrival.append((t, (7.13 * flight, 3.117 * flight, 3.871 * flight), (0.0, 0.0, 0.08 * flight)))
    anchor = joint("Luo | descent", CLOUD, arrival, appearance=(PAUSE, 8.667, END, END))
    toward = gaze_at(*CLOUD.xy, (QINGRAN + CHEN) * 0.5)
    # As he pauses above them, his brows rise before the corners of the
    # lips turn up. Do not open the mouth before the stop.
    words = (
        (12.917, 0.233, 0.37),
        (13.437, 0.184, 0.641),
        (14.0, 0.26, 1.0),
        (14.371, 0.317, 0.21),
        (15.33, 0.879, 0.0),
        (16.41, 0.739, 0.037),
        (17.29, 0.231, 0.41),
        (17.643, 0.177, 0.24),
    )
    brows = (
        (0.0, 0.0),
        (12.31, 0.067),
        (13.41, 0.39),
        (14.117, 1.0),
        (14.761, 0.63),
        (15.411, 0.31),
        (16.714, 0.537),
        (18.917, 0.171),
        (END, 0.09),
    )
    face = close_face(
        END,
        (8.741, 11.913, 14.011, 16.41, 19.33),
        skin=(0.463, 0.251, 0.159),
        words=words,
        brows=brows,
        smile=True,
    )
    standing(
        "Luo",
        CLOUD,
        toward,
        END,
        fold,
        wrist,
        "fadedIndigo",
        "gold",
        "porter",
        face,
        belt="deepBand",
        adornments=scrolls,
        suspension=anchor,
    )
