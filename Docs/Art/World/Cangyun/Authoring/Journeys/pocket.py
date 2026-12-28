"""One crystal in two places. Keep its actual 117.4 mm diameter,
a shared pattern of suspended flecks and a single contact on the screen.
"""

from math import cos, sin, tau
from random import Random

from mathutils import Euler, Vector

from chen_portrait import portrait
from court_dress import lashes
from felines import rigid
from garment import smooth
from geometry import Model
from jade_players import moment
from jiange_house import eyes, hand_pose
from movement import FPS, joint
from night_desk import BASE, PANEL, START, UP, X, Y
from office_cast import stand
from palm_fit import frame, glove, on_palm, sample
from street_actor import HIP, gesture
from transfer_checks import ARRIVAL, DEPARTURE

END = 20
R = 0.0587
LAND = Vector((X, Y + 0.017, PANEL + 0.00039))
FIRST = "Desk"
LAST = "Chen"


def surface(label):
    model = Model(label + " | shell")
    model.cushion("sphere", (0, 0, R), (R, R, R), loops=32, sides=64)
    return model


def crystal(path, *, parent=None):
    returning = parent is not None
    lead = ARRIVAL if returning else DEPARTURE
    window = (9.875, 10, 20, 20) if returning else (0, 0, 7.25, 7.375)
    origin = path[0]
    joint_keys = [(i / FPS, v - origin, (0, 0, 0)) for i, v in enumerate(path)]
    size = joint(lead, origin, joint_keys, parent=parent, appearance=window)
    size["crystal_scale"] = True
    for i in range(1 + FPS * END):
        if returning:
            f = 1 - smooth(177, 204, i) + smooth(237, 261, i)
        else:
            f = 1 - smooth(156, 177, i)
        size.scale = (0.071 + 0.929 * f,) * 3
        size.keyframe_insert(data_path="scale", frame=1 + i)
    rigid(surface(lead), origin, 0, 1, size)
    # A few trapped flakes, not a billboard on the front of the shell.
    m = Model(lead + " | inclusions")
    rng = Random("Single crystal")
    for j in range(61):
        angle = rng.uniform(0, tau)
        d = 0.032 * rng.random() ** 0.7
        z = R + rng.uniform(-0.021, 0.024)
        p = (cos(angle) * d, sin(angle) * d, z)
        r = 0.0011 + rng.random() ** 2 * 0.00317
        key = rng.choice(("jade", "jade", "brassThread", "velvet", "silver"))
        m.cushion(key, p, (r, 0.71 * r, 1.13 * r), loops=7, sides=11, yaw=angle)
    for j in range(7):
        line = []
        for k in range(21):
            t = k / 20
            u = tau * (0.269 * t + j / 7)
            d = 0.039 - 0.007 * cos(7 * t + j)
            line.append((cos(u) * d, sin(u) * d, R + 0.061 * (t - 0.5)))
        m.cable("gold" if j % 3 == 1 else "silver", line, 0.00041, sides=5, end_radius=0.00013)
    rigid(m, origin, 0, 1, size)


def seat(palm):
    shell = surface("Fitting")
    on_palm(palm, shell, along=0.081, offset=0.0037)
    # The first and last poles land on opposite ends of the palm normal.
    return (Vector(shell.points[64]) + Vector(shell.points[-1])) * 0.5


def placement(t):
    high = Vector((X + 0.117, Y + 0.139, PANEL + 0.359))
    view = Vector((X + 0.049, Y + 0.116, PANEL + 0.403))
    hover = LAND + UP * 0.15
    if t < 2.51:
        return high.lerp(view, smooth(0.51, 2.51, t))
    if t < 4.931:
        return view.lerp(hover, smooth(2.51, 4.931, t))
    return hover.lerp(LAND, smooth(4.931, START, t))


def consider(t):
    close = moment(t, 1.11, 2.31, 3.31, 4.371)
    reach = moment(t, 2.913, 5.913, 6.931, 8.53)
    watch = smooth(4.37, 6.17, t)
    return (
        (0.151 + 0.237 * reach + 0.011 * sin(t * 3.17), 0.017 * close, 0.083 + 0.041 * reach),
        (0.097 + 0.081 * close + 0.351 * watch + 0.021 * sin(1.37 * t), -0.077 * close, 0.279 - 0.271 * watch),
    )


def regard(name, base, neck):
    head = portrait(name, base, 1.568)
    head.attach(neck, eyes((0.531, 3.37, 5.11, 7.71, 8.97, 11.71, 14.17, 17.71, 19.13), END))
    lashes(head)


def place(label, base, parent, times, s):
    palm = glove(label, s, role="porter", gesture="rest")
    relaxed = hand_pose(s, 0.271, -0.081, 0.877, (-s * 0.091, -0.19, -1))
    if s < 0:
        held = hand_pose(s, 0.319, 0.087, 0.91, (0.13, -0.171, -1))
        targets = [sample([(0, relaxed), (1.97, held), (6.97, held), (8.917, relaxed)], t) for t in times]
    else:
        axis = Euler((-0.5, 0.78, -0.989)).to_matrix()
        q = frame(axis @ Vector((0, -1, 0)), axis @ -UP)
        centre = seat(palm)
        step = hand_pose(s, 0.331, -0.267, 1.23, (-0.271, -0.93, -0.07))
        away = hand_pose(s, 0.347, -0.071, 1.01, (-0.071, -0.47, -0.89))

        def track(t):
            v = placement(t) + UP * R - q @ centre + UP * (0.149 * smooth(6.5, 7.217, t)) - base
            cancel = Euler(consider(t)[0]).to_quaternion().inverted()
            touch = (HIP + cancel @ (v - HIP), cancel @ q)
            return sample([(0, touch), (7.217, touch), (7.93, step), (8.57, away), (9.317, relaxed)], t)

        targets = [track(t) for t in times]
    gesture(label, base, s, targets, "porter", parent, "litCoat", ribbed=True, palm=palm)


def deposit():
    stand(
        FIRST,
        BASE,
        0,
        END,
        role="porter",
        coat="litCoat",
        pose=consider,
        portrait=regard,
        hood=True,
        animate=place,
    )
    crystal([placement(i / FPS) for i in range(1 + END * FPS)])
