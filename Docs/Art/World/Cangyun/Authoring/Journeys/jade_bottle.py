"""Dan Bai shows a single pink pellet, visible inside the open ceramic neck."""

from math import sin, cos, tau, hypot
from geometry import Model

# Inner recess is concentric with the neck. Both the foot and the inside
# floor have real faces. Keep a small gap between the lathe and the pellet.
PROFILE = (
    (0.0267, 0),
    (0.028, 0.0017),
    (0.027, 0.004),
    (0.027, 0.007),
    (0.031, 0.011),
    (0.0369, 0.023),
    (0.039, 0.032),
    (0.0384, 0.043),
    (0.0361, 0.053),
    (0.029, 0.066),
    (0.025, 0.072),
    (0.025, 0.079),
    (0.0268, 0.081),
    (0.0268, 0.084),
    (0.0251, 0.0852),
    (0.0227, 0.0852),
    (0.0219, 0.0844),
    (0.0214, 0.063),
    (0.0196, 0.057),
    (0.015, 0.054),
)
FLOOR = PROFILE[-1][1]
PELLET = 0.0124
RIM = PROFILE[14][1]
NAME = "Dan Bai | bottle"


def flask(palm):
    """Loop the ornament around the shoulder and solve the base height
    from the actual finger pads, accounting for the bulge of the belly.
    Local +X is the upturned palm normal. -Y is along the fingers.
    """
    m = Model(NAME)
    m.lathe("pearlGlaze", (0, 0, 0), PROFILE, sides=64)
    for z, r, key, w in (
        (0.0037, 0.02758, "jade", 0.00097),
        (0.0081, 0.02837, "gold", 0.00071),
        (0.019, 0.0357, "jade", 0.00089),
        (0.054, 0.03568, "jade", 0.00091),
        (0.057, 0.03404, "gold", 0.00054),
        (0.0743, 0.02507, "jade", 0.00068),
        (0.0828, 0.02679, "gold", 0.00091),
    ):
        m.hoop(key, (0, 0, z), r, w, sides=64)
    for j in range(10):
        a = tau * j / 10
        stem = []
        for i in range(15):
            u = i / 14
            ang = a + 0.223 * sin(4.917 * u)
            z = 0.021 + 0.031 * u
            r = 0.03912 - 0.00288 * ((z - 0.036) / 0.016) ** 2
            stem.append((r * cos(ang), r * sin(ang), z))
        m.cable("celadon", stem, 0.00094, sides=7, end_radius=0.00037)
        m.cushion("gold", stem[9], (0.00169, 0.00169, 0.00211), loops=7, sides=11)
        for sign in (-1, 1):
            leaf = []
            for i in range(11):
                v = i / 10
                u = 0.224 + 0.277 * v
                ang = a + 0.223 * sin(4.917 * u) + sign * 0.124 * sin(v * 2.839)
                z = 0.021 + 0.031 * u
                r = 0.03911 - 0.00278 * ((z - 0.036) / 0.016) ** 2
                leaf.append((r * cos(ang), r * sin(ang), z))
            m.cable("jade", leaf, 0.00089, sides=6, end_radius=0.00034)
    m.cushion("rosePellet", (0, 0, FLOOR + PELLET + 0.00019), (PELLET,) * 3, loops=23, sides=43)

    y0, z0 = -0.079, 0.0038

    def clearance(x, y, z):
        r = hypot(y - y0, z - z0)
        # Piecewise lower envelope through the ceramic and foot rings.
        for limit, h in ((0.028, 0), (0.031, 0.0069), (0.0369, 0.011), (0.0395, 0.021)):
            if r <= limit:
                return x - h
        return -1.0

    bottom = max(clearance(*p) for p in palm.points) + 0.00063
    m.points = [(bottom + z, y0 + x, z0 + y) for x, y, z in m.points]
    return m
