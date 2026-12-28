"""The order and the flow of qi are shown on different scales.
One closed brass case opens in the gallery, then the visitor can look
inside the circulation without displaying a second actor in the court.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from breath_dragon import CENTRE, END, UP, ZERO
from geometry import Model, light
from lettering import lettering
from movement import bind, joint
from stonework import ring_seal

TABLET = Vector((4.711, -14.37, 10.943))


def order():
    stand = Model("Order | cabinet")
    stand.box("ebony", TABLET + Vector((0.197, 0, -0.067)), (0.247, 1.411, 1.947))
    for s in (-1, 1):
        stand.box("bronze", TABLET + Vector((0.037, s * 0.711, 0)), (0.274, 0.131, 1.926))
        stand.box("bronze", TABLET + UP * (0.927 * s), (0.43, 1.563, 0.123))
        stand.box("elm", TABLET + Vector((0.197, s * 0.397, -1.237)), (0.183, 0.173, 0.734))
        stand.box("ebony", TABLET + Vector((0.161, s * 0.397, -1.531)), (0.973, 0.347, 0.143))
    for h in (-0.71, -0.645, 0.657, 0.73):
        stand.box("gold", TABLET + Vector((0.051, 0, h)), (0.031, 1.417, 0.017))
    ring_seal(
        stand, TABLET + Vector((0.051, 0, 0)), 0.553, key="bronze", count=19, vertical=True, angle=pi / 2
    )
    stand.build()
    # Hinge axes are fixed to the two jambs. A scroll on each lower
    # panel separates the two leaves visually before they part.
    for s in (-1, 1):
        m = Model(f"Order | folding leaf {s}")
        origin = TABLET + Vector((-0.173, 0.627 * s, 0))
        m.box("lacquer", origin + Vector((0, -0.31 * s, 0)), (0.05, 0.613, 1.67))
        for dz in (-0.763, -0.511, 0.51, 0.767):
            m.box("ormolu", origin + Vector((-0.029, -0.311 * s, dz)), (0.014, 0.601, 0.017))
        for i in range(8):
            q = origin + Vector((-0.031, -s * (0.05 + 0.073 * i), 0))
            m.box("ebony", q, (0.017, 0.039, 1.457))
            for h in (-0.68, 0.68):
                m.cushion("ormolu", q + UP * h, (0.027, 0.017, 0.017), loops=5, sides=8)
        ring_seal(
            m,
            origin + Vector((-0.057, -0.31 * s, -0.051)),
            0.273,
            key="ormolu",
            count=13,
            vertical=True,
            angle=pi / 2,
        )
        m.rim(
            "brassThread", origin + Vector((-0.077, -0.531 * s, 0.031)), 0.059, 0.011, angle=pi / 2, sides=27
        )
        m.cushion("gold", origin + Vector((-0.057, -0.531 * s, 0.091)), (0.047, 0.019, 0.017))
        for h in (-0.71, 0.0, 0.71):
            m.lathe(
                "bronze",
                origin + UP * h,
                [(0.037, -0.109), (0.045, -0.071), (0.043, 0.071), (0.037, 0.097)],
                sides=13,
            )
        hinge = joint(
            f"Order | hinge {s}",
            origin,
            [
                (t, ZERO, (0, 0, -a * s))
                for t, a in (
                    (0, 0),
                    (0.477, 0),
                    (1.157, 0.391),
                    (2.231, 1.727),
                    (2.673, 1.587),
                    (3.45, 1.667),
                    (7, 1.667),
                    (END, 1.667),
                )
            ],
        )
        bind(m.build(), hinge)
    order_medallion()
    light("Order | keyhole", TABLET + Vector((-1.37, -0.37, 0.73)), 3.7, landmark=True)


def order_medallion():
    m = Model("Order | framed jade and carved script")
    m.box("jade", TABLET, (0.079, 0.411, 1.141))
    for s in (-1, 1):
        m.box("ormolu", TABLET + Vector((0, s * 0.196, 0)), (0.096, 0.037, 1.177))
        m.box("bronze", TABLET + UP * (s * 0.571), (0.097, 0.449, 0.043))
        m.box("brassThread", TABLET + Vector((-0.043, s * 0.147, 0)), (0.014, 0.019, 1.077))
        for z in (-0.49, 0.49):
            m.cushion("moonstone", TABLET + Vector((-0.047, 0.146 * s, z)), (0.021, 0.021, 0.021), sides=14)
    m.rim("bronze", TABLET + UP * 0.656, 0.084, 0.016, angle=pi / 2, sides=36)
    m.cushion("gold", TABLET + UP * 0.654, (0.037, 0.039, 0.037), sides=14)
    lettering(m, "宗门召集令", TABLET + Vector((-0.047, 0, 0)), 0.169, "gilt", vertical=True, yaw=-pi / 2)
    display = joint(
        "Order | bearer",
        TABLET,
        [
            (0, ZERO, ZERO),
            (1.947, ZERO, ZERO),
            (3.417, (-0.653, -0.031, 0.037), (0.093, -0.117, 0.19)),
            (4.217, (-0.67, -0.011, 0.043), (-0.027, 0.017, -0.131)),
            (5.731, (-0.537, 0, 0.037), (0.011, -0.061, 0.027)),
            (7, (-0.53, 0, 0.017), ZERO),
            (END, (-0.53, 0, 0.017), ZERO),
        ],
    )
    bind(m.build(), display)
    top = TABLET - UP * 0.58
    for s in (-1, 1):
        f = Model(f"Order | knotted pendant {s}")
        p = top + Vector((0, 0.051 * s, 0))
        f.cable("cerise", [p, p - UP * 0.03 + Vector((0.013, 0, 0)), p - 0.087 * UP], 0.017, sides=9)
        f.cushion("gold", p - 0.097 * UP, (0.027, 0.034, 0.031), loops=7, sides=11)
        for k in range(21):
            a = tau * k / 21
            d = Vector((cos(a), sin(a), 0))
            f.cable(
                "cerise" if k % 3 else "charredBraid",
                [
                    p - 0.107 * UP + 0.014 * d,
                    p - 0.157 * UP + 0.021 * d,
                    p - (0.231 + 0.011 * sin(k)) * UP + 0.029 * d,
                ],
                0.0037,
                end_radius=0.0013,
                sides=4,
            )
        free = joint(
            f"Order | swing {s}",
            p,
            [
                (t, ZERO, (s * a, 0.7 * a, 0))
                for t, a in (
                    (0, 0),
                    (2.06, 0),
                    (2.88, 0.047),
                    (3.73, -0.33),
                    (4.623, 0.219),
                    (5.497, -0.144),
                    (6.071, 0.073),
                    (6.73, -0.029),
                    (7, 0),
                    (END, 0),
                )
            ],
            parent=display,
        )
        bind(f.build(), free)


def breath(index, t):
    """The incoming and strengthened pulses share the central endpoint."""
    a = tau * index / 5
    near = t <= 0.5
    u = 1.0 - 2 * t if near else 2 * t - 1.0
    twist = a + 1.471 * u + 0.117 * sin(5 * u)
    radius = (0.147 + 0.231 * u) * u if near else (1.91 + 0.77 * sin(a)) * u
    z = -1.193 * u if near else 0.51 * u + 0.437 * sin(4 * u + a) * u
    return Vector((radius * cos(twist), radius * sin(twist), z))


def circulation():
    core = Model("Inner vision | collecting chamber")
    core.cushion("moonstone", CENTRE, (0.124, 0.125, 0.124), loops=14, sides=31)
    for i in range(7):
        core.rim("ormolu", CENTRE, 0.186, 0.0047, vertical=True, angle=i * pi / 7, sides=47, width=1.123)
    core.build()
    for i in range(5):
        # Cold light arrives from below and the warm strand runs outwards.
        # Their overlap occurs inside the opaque pearl and never on its skin.
        start = 8.03 + 0.417 * i
        for incoming in (True, False):
            tag = "draw" if incoming else "release"
            key = "soul" if incoming else "gilt"
            m = Model(f"Inner vision | {tag} {i}")
            path = [CENTRE + breath(i, (j / 64 + (0 if incoming else 1)) * 0.5) for j in range(65)]
            m.cable(key, path, 0.013, end_radius=0.0041, sides=6)
            for j in range(5, 62, 7):
                m.cushion(key, path[j], (0.014, 0.014, 0.014), loops=5, sides=7)
            when = start if incoming else start + 2
            lightpath = joint(
                f"Meridian | {tag} {i}",
                CENTRE,
                [(0, ZERO, ZERO), (END, ZERO, ZERO)],
                appearance=(when, when + 1.167, 17.141, 18.773),
            )
            bind(m.build(), lightpath)
            for wave in range(2):
                pulse = Model(f"Pulse | {tag} {i}.{wave}")
                pulse.cushion(
                    "silverline" if incoming else "gilt", CENTRE, (0.043, 0.041, 0.043), loops=9, sides=13
                )
                rise = when + wave * 3.67
                keys = []
                for j in range(25):
                    t = j / 24
                    keys.append((rise + t * 2, breath(i, 0.5 * (t + (0 if incoming else 1))), ZERO))
                track = joint(
                    f"Pulse | {tag} {i}.{wave}",
                    CENTRE,
                    keys,
                    appearance=(rise, rise + 0.16, rise + 1.83, rise + 2),
                )
                bind(pulse.build(), track)
    light("Dragon | core", CENTRE, 3.67, color=(1.17, 0.71, 0.197), landmark=True)
