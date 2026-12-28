"""A final look at the family home. The tears travel on the fitted cheek,
independently of the neck and upper-body performance.
"""

from math import pi, sin

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from felines import rigid
from garment import smooth
from geometry import Model
from jiange_house import hand_pose
from movement import FPS, joint
from office_cast import stand
from palm_fit import blend
from street_portrait import contemporary

FLOOR = 3.517
OWNER = Vector((4.173, 4.73, FLOOR))
END = 19.5
EYES = 1.568


def tear(s, face, base, neck, onset):
    """Intersect the portrait in object space. The bead is a shallow lens
    half embedded in the face. The bead settles before the turn towards the door."""
    face.calc_loop_triangles()
    skin = BVHTree.FromPolygons(
        [v.co for v in face.vertices], [tri.vertices[:] for tri in face.loop_triangles], all_triangles=True
    )

    def cheek(k):
        x = s * (0.0383 + 0.0141 * k - 0.0177 * k * k + 0.0017 * sin(pi * k))
        z = EYES - 0.0097 - (0.053 if s == 1 else 0.063) * k
        pt, _, _, _ = skin.ray_cast((x, -0.23, z), (0, 1, 0), 0.16)
        if pt is None:
            raise ValueError(f"No cheek at {s},{k}")
        return pt

    # The wet film follows the moving lens. Short segments become visible
    # only after the lens has run across that section of cheek. Use the
    # same fall curve to position and time them, including in the atlas.
    def fall(f):
        u = smooth(0, 1, f)
        return u * (0.619 + 0.381 * u)

    hold = 3.731
    samples = 13
    for i in range(samples):
        u, v = i / samples, (i + 1) / samples
        t = onset + hold * u
        start_fade = t + 0.031
        stop_fade = t + hold * (v - u)
        marker = joint(
            f"Wang Rui | track {s:+}.{i:02}",
            base,
            [(a, (0, 0, 0), (0, 0, 0)) for a in (0, END)],
            parent=neck,
            appearance=(start_fade, stop_fade, END, END),
        )
        wet = Model(f"Wang Rui | film {s:+}.{i:02}")
        path = [cheek(fall(u + (v - u) * j / 4)) for j in range(5)]
        wet.cable("tearFilm", path, 0.00051 - 0.00023 * u, end_radius=0.00051 - 0.00023 * v, sides=9)
        rigid(wet, base, 0, 1, marker)
    start = cheek(0)
    keys = []
    for i in range(round(FPS * END) + 1):
        t = i / FPS
        k = fall((t - onset) / hold)
        keys.append((t, cheek(k) - start, (0, 0, 0)))
    bead = joint(f"Wang Rui | tear {s:+}", base + start, keys, parent=neck)
    m = Model(f"Wang Rui | meniscus {s:+}")
    m.cushion("tearFilm", (0, 0, 0), (0.00109, 0.00089, 0.00213), loops=10, sides=17)
    for i, (x, y, z) in enumerate(m.points):
        width = 1 - 0.379 * smooth(-0.0013, 0.0019, z)
        m.points[i] = (x * width, y * width, z)
    rigid(m, base + start, 0, 1, bead)


def portrait(name, base, neck):
    strands = Model(name + " | single hairs")
    head = contemporary(name, base, EYES, iris="irisGlaze", flyaways=strands)
    rigid(strands, base, 0, 1, neck)
    face = next(o for o in head.pieces if o.name.endswith(" | visage"))
    for s in (-1, 1):
        tear(s, face.data, base, neck, 4.071 + s * 0.753)
    head.attach(
        neck,
        (
            (0, 0.081),
            (0.93, 0.033),
            (1.021, 1),
            (1.241, 0.091),
            (3.11, 0.11),
            (3.27, 1),
            (3.571, 0.971),
            (4.017, 0.24),
            (4.613, 0.177),
            (6.731, 0.093),
            (6.891, 0.971),
            (7.173, 0.141),
            (8.137, 0.061),
            (11.91, 0.117),
            (12.061, 1),
            (12.277, 0.11),
            (END, 0.071),
        ),
    )


def response(t):
    inhale = smooth(1.11, 3.23, t) - smooth(3.433, 4.817, t)
    watch = smooth(5.317, 10.171, t)
    nod = smooth(9.731, 11.23, t) - smooth(11.53, 13.83, t)
    breath = 0.019 * sin(t * 2.311) + 0.007 * inhale * sin(t * 15.17)
    return (0.13 + breath - 0.077 * inhale - 0.064 * watch, 0.031 * watch, -0.317 * watch), (
        0.037 + 0.093 * inhale - 0.191 * watch + 0.117 * nod + 0.017 * sin(1.93 * t),
        0.117 * inhale - 0.057 * watch,
        0.1 - 0.74 * smooth(6.713, 9.417, t),
    )


def hesitate(s, t):
    low = hand_pose(s, 0.261, -0.113, 0.829, (-s * 0.11, -0.277, -1))
    high = hand_pose(s, 0.211, -0.39, 1.111, (-s * 0.371, -1, 0.47))
    lift = smooth(7.937, 10.771, t) - smooth(11.717, 13.91, t)
    return blend(low, high, lift * (0.113 if s == 1 else 0.91))


def last_look():
    stand(
        "Wang Rui",
        OWNER,
        -0.87,
        END,
        role="porter",
        coat="tailoredWool",
        pose=response,
        portrait=portrait,
        hands=hesitate,
    )
