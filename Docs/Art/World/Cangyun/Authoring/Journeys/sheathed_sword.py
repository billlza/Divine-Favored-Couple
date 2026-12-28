"""Lacquered sheath. The cord, guard, ferrules and inlay are sized to the hand."""

from math import pi, sin, tau

from array_mark import QINGRAN, TIME
from geometry import Model
from mathutils import Matrix, Vector
from movement import bind, joint
from native_performance import METRES, bones, rest_pose
from sheathed_pose import PIVOT, SHAFT, legs, travel


def world(shift):
    x, y, z = shift
    return Vector((-x, z, y)) * METRES


def inlay(m):
    # The throat and chape have softened corners. Burnished edges are
    # modelled in the section rather than painted on the dark sheath.
    for k, a, b, w, h in (
        ("lacquer", 0.103, 0.991, 0.0213, 0.0111),
        ("silver", 0.103, 0.137, 0.0231, 0.0129),
        ("silver", 0.177, 0.184, 0.0224, 0.0122),
        ("silver", 0.744, 0.757, 0.0217, 0.0116),
        ("silver", 0.943, 1.007, 0.0223, 0.0127),
    ):
        m.lathe(
            k,
            (0, 0, a),
            [(w - 0.00071, 0), (w, 0.0011), (w, b - a - 0.0011), (w - 0.00091, b - a)],
            oval=h / w,
            sides=28,
        )
    for sign in (-1, 1):
        for side in (-1, 1):
            m.cable(
                "bronze",
                [(sign * 0.0161, side * 0.0077, q) for q in (0.128, 0.354, 0.797, 0.961)],
                0.00079,
                sides=5,
            )
        for j in range(11):
            h = 0.225 + j * 0.053
            line = []
            for i in range(18):
                u = i / 17
                x = 0.009 * sign * sin(tau * u)
                line.append((x, sign * 0.0113 * (1.0 - 0.083 * abs(x / 0.009)), h + u * 0.047))
            m.cable("silver", line, 0.00068, sides=5, end_radius=0.00029)
    m.cushion("silver", (0, 0, 0.097), (0.047, 0.018, 0.011), loops=7, sides=21)
    for sign in (-1, 1):
        claw = []
        for i in range(32):
            t = i / 31
            a = 1.16 * pi * t
            claw.append((sign * (0.013 + 0.048 * t + 0.008 * sin(a * 2)), 0, 0.096 - 0.024 * sin(a)))
        m.cable("silver", claw, 0.0059, end_radius=0.0023, sides=9)
        m.cable("gold", [(x, y - 0.0049, z) for x, y, z in claw], 0.00104, end_radius=0.00048, sides=6)
        m.cushion("jade", (sign * 0.062, 0, 0.104), (0.0041, 0.0051, 0.0041), sides=10)
        m.cushion("jade", (0, 0.017 * sign, 0.096), (0.0081, 0.0037, 0.0081), sides=13)
    m.lathe(
        "silver",
        (0, 0, -0.114),
        [(0.004, -0.012), (0.0181, -0.005), (0.0181, 0.003), (0.015, 0.01), (0.015, 0.017)],
        sides=24,
    )
    m.rim("gold", (0, 0, -0.128), 0.009, 0.0023, sides=14)
    m.cushion("jade", (0, 0, -0.128), (0.0047, 0.0043, 0.0061), sides=12)


def weapon():
    m = Model("Qingran | bound silk and silver guard")
    m.pole("lacquer", (0, 0, -0.103), (0, 0, 0.094), 0.01394, sides=36)
    for j in range(49):
        z = -0.093 + 0.00363 * j
        m.lathe(
            "silkHem" if j in (0, 1, 46, 47) else "ink",
            (0, 0, z),
            [(0.01387, -0.00167), (0.01429, -0.00081), (0.01429, 0.00099), (0.01387, 0.00168)],
            sides=32,
        )
    inlay(m)
    along = SHAFT.normalized()
    top = along.cross(Vector((1, 0, 0))).normalized()
    side = top.cross(along)
    basis = Matrix((side, top, along)).transposed()
    m.points = [tuple(QINGRAN + world(PIVOT + basis @ Vector(p))) for p in m.points]
    rest = rest_pose(bones())
    keys = []
    for t in TIME:
        step = travel(t)[0] * 1.064
        offset = world(legs(rest, t)["offset"]) - Vector((0, step, 0))
        keys.append((t, offset, (0, 0, 0)))
    control = joint("Qingran | carried sheath", QINGRAN + world(PIVOT), keys)
    bind(m.build(), control)
