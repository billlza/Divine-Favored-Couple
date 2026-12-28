"""The listeners occupy both banks of desks. Chen is the sole delegate."""

from math import atan2, cos, pi, sin

from brief_chart import DATES, END, FLOOR, ZERO
from chen_portrait import portrait
from civilian import person
from court_dress import lashes
from garment import smooth
from geometry import Model
from jiange_house import eyes
from mathutils import Euler, Quaternion, Vector
from movement import joint


def chair(m, x, d, z, a):
    def at(u, v, h):
        return (x + u * cos(a) - v * sin(a), d + v * cos(a) + u * sin(a), z + h)

    m.box("walnut", at(0, 0.017, 0.291), (0.554, 0.419, 0.067), a)
    m.cushion("tailoredWool", at(0, -0.019, 0.34), (0.311, 0.247, 0.031), yaw=a, loops=8, sides=26)
    for sign in (-1, 1):
        for side in (-1, 1):
            m.pole(
                "ebony",
                at(0.243 * sign, 0.191 * side, 0),
                at(0.221 * sign, 0.181 * side, 0.274),
                0.016,
                0.026,
                sides=9,
            )
        m.pole("ebony", at(0.246 * sign, 0.149, 0.301), at(0.243 * sign, 0.217, 1.046), 0.026, 0.019, sides=9)
    m.box("walnut", at(0, 0.223, 0.816), (0.511, 0.073, 0.474), a)
    m.cushion("vinyl", at(0, 0.193, 0.83), (0.251, 0.027, 0.217), loops=7, sides=19, yaw=a)


def front_row(name, base, yaw, drop, look, glazed):
    if glazed:
        raise ValueError("No spectacles on the delegate")
    station = joint(name + " | facing", base, [(t, ZERO, (0, 0, yaw)) for t in (0, END)])
    keys = []
    for t in DATES:
        grip = smooth(0.467, 2.671, t)
        turn = smooth(4.87, 6.61, t) - smooth(10.571, 12.71, t)
        follow = smooth(7.31, 8.917, t) * (1 - smooth(9.431, 10.871, t))
        pitch = 0.13 - 0.187 * grip + 0.081 * follow + 0.017 * cos(t * 2.14)
        keys.append((t, ZERO, (pitch, -0.036 * turn, 0.047 - 0.193 * turn + 0.11 * follow)))
    h = 1.568 - drop
    neck = joint(name + " | track pointer", base + Vector((0, -0.022, h - 0.107)), keys, parent=station)
    head = portrait(name, base, h)
    head.attach(neck, eyes((1.214, 3.746, 7.314, 10.611, 13.717), END))
    lashes(head)


def listener(label, mark, yaw, rng):
    # Let each row follow the top bar, then the tip of the pointer. Use
    # a separate response time per observer so their attention can drift.
    base = Quaternion((0, 0, 1), yaw)
    pivot = mark + base @ Vector((0, -0.022, 1.052))
    lag = rng.uniform(0.061, 0.574)
    target = atan2(4.63 - mark.x, mark.y - 10.971) % (2 * pi)
    turn = (target - yaw) * rng.uniform(0.521, 0.971)
    glance = rng.uniform(-0.114, 0.127)
    reaction = rng.uniform(0.019, 0.147)
    keys = []
    for t in DATES:
        a = t - lag
        watch = smooth(0.43, 2.413, a) * (1 - smooth(10.631, 12.481, a))
        listen = smooth(4.71, 6.17, a) - smooth(8.731, 10.141, a)
        pitch = 0.014 + 0.127 * (1 - watch) + reaction * sin(1.17 * a + mark.x) * 0.297
        angles = Euler((pitch, 0.014 * sin(t * 1.71 + mark.y), turn + 0.067 * listen + glance * (1 - watch)))
        keys.append((t, ZERO, (base @ angles.to_quaternion() @ base.inverted()).to_euler()))
    return joint(label + " | attention", pivot, keys)


def audience(rng):
    m = Model("Meeting | thirty-two chairs")
    order = 0
    for bank in (-1, 1):
        for row in range(4):
            d = -8.69 + 3.341 * row
            for slot in range(4):
                x = bank * 6.031 + (slot - 1.5) * 1.436
                delegate = (bank, row, slot) == (1, 3, 0)
                # The chairs stay on the axis of the desk, with a small
                # turn towards the speaker along the outside edges.
                angle = atan2(3.917 - x, -10.674 + d)
                yaw = pi + 0.211 * ((angle % (2 * pi)) - pi)
                mark = Vector((x, d, FLOOR - 0.00287))
                chair(m, x, d, FLOOR, yaw)
                if delegate:
                    person(
                        "Chen | delegate",
                        mark,
                        yaw,
                        rng,
                        seated=True,
                        pose="at_rest",
                        hood=True,
                        coat="nightWool",
                        look=ZERO,
                        seated_fit=front_row,
                    )
                else:
                    order += 1
                    role = rng.choice(("porter", "porter", "dyer", "mender"))
                    coat = rng.choice(("tailoredWool", "indigo", "vinyl", "fadedIndigo", "fibre"))
                    label = f"Meeting | listener {order:02}"
                    neck = listener(label, mark, yaw, rng)
                    person(
                        label,
                        mark,
                        yaw,
                        rng,
                        coat=coat,
                        trim="ink",
                        role=role,
                        seated=True,
                        hood=order % 3 != 0,
                        pose="at_rest",
                        neck=neck,
                    )
    m.build()
