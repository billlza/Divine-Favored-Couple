"""Danyun weighs the result of her first trial at Yaochi. A shallow
saucer with a small amount of clear grit shares the hand's rigid space.
"""

from math import sin, cos, tau, hypot
from random import Random
from mathutils import Euler, Vector
from arm_ik import UP
from garment import smooth
from geometry import Model
from palm_fit import frame, sample
from danyun import STUDY, brace, captive

LIDS = (
    (0, 0.271),
    (1.513, 0.183),
    (1.662, 1),
    (1.816, 0.16),
    (3.836, 0.177),
    (4.018, 0.851),
    (4.162, 0.173),
    (5.715, 0.217),
    (6.874, 0.113),
    (7.110, 0.249),
    (7.43, 0.113),
    (9.18, 0.056),
    (9.324, 1),
    (9.493, 0.073),
    (STUDY, 0.119),
)


def bowl(m, center, scale=1.0, *, foot=False):
    x, y, z = center

    def h(dz):
        return (x, y, z + scale * dz)

    profile = (
        (0.036, 0),
        (0.044, 0.0037),
        (0.049, 0.0091),
        (0.055, 0.019),
        (0.061, 0.024),
        (0.062, 0.026),
        (0.06, 0.028),
        (0.057, 0.027),
        (0.053, 0.021),
        (0.047, 0.013),
        (0.041, 0.0071),
        (0.034, 0.005),
    )
    m.lathe("porcelain", center, [(scale * r, scale * height) for r, height in profile], sides=56)
    m.hoop("bronze", h(0.0267), 0.0612 * scale, 0.00087 * scale, sides=56)
    m.hoop("celadon", h(0.0143), 0.05277 * scale, 0.0013 * scale, sides=56)
    if foot:
        m.hoop("jade", h(0.006), 0.0453 * scale, 0.0021 * scale, sides=56)


def powder(m, center, rng, scale=1):
    """Seat each grain on the ceramic or on the irregular mound beneath.
    The side of the saucer rises above its flat central well."""
    from mathutils.bvhtree import BVHTree

    x, y, z = center
    crown = m.point((x, y, z + 0.0141 * scale))
    last = None
    for j in range(1, 13):
        row = []
        t = j / 12
        for k in range(40):
            a = tau * k / 40
            r = t * (0.0231 + 0.0024 * sin(3 * a) + 0.0031 * cos(4 * a) + 0.0013 * sin(9 * a))
            h = (
                0.00481
                + 0.0092 * (1 - t**1.24)
                + 0.00163 * t * (1 - t) * sin(3 * a + t)
                + rng.uniform(-0.00073, 0.00063) * sin(3.14159 * t)
            )
            row.append(m.point((x + scale * r * cos(a), y + scale * r * 0.815 * sin(a), z + h * scale)))
        if last is None:
            for i, idx in enumerate(row):
                m.face("powder", crown, row[i - 1], idx)
        else:
            m.join("powder", row, last)
        last = row
    bed = BVHTree.FromPolygons(m.points, m.faces)
    for i in range(494):
        theta = tau * rng.random()
        u = rng.random() ** 0.61
        r = rng.uniform(0.00017, 0.00083) * scale
        a = 0.038 * u * cos(theta)
        b = 0.026 * u * sin(theta)
        top = bed.ray_cast((x + a * scale, y + b * scale, z + 0.061 * scale), (0, 0, -1), 0.063 * scale)[0]
        if top is None:
            raise ValueError(f"Lost the saucer under grain {i}")
        key = "silver" if i % 17 == 0 else "powder"
        m.cushion(key, top, (r, 0.86 * r, 1.11 * r), sides=5, loops=3, yaw=theta)


def saucer(palm):
    """Fit the convex outer profile to the fingers in palm space.
    X is up, the wrist is at zero, and the fingers point down -Y."""
    y0 = -0.077
    z0 = 0.007

    def clearance(x, y, z):
        r = hypot(y - y0, z - z0)
        wall = max(0, (r - 0.036) * 0.462, (r - 0.044) * 1.084, (r - 0.047) * 1.476)
        return x - wall

    floor = max(clearance(*p) for p in palm.points) + 0.000614
    dish = Model("Danyun | glazed saucer")
    bowl(dish, (0, 0, 0))
    powder(dish, (0, 0, 0), Random("Yaochi.saucer"))
    dish.points = [(floor + z, y0 + x, z0 + y) for x, y, z in dish.points]
    return dish


def measuring(t):
    lift = smooth(0.931, 3.461, t) * (1 - smooth(8.817, 11.413, t))
    turn = smooth(1.117, 3.381, t) * (1 - smooth(9.214, 11.791, t))
    recall = smooth(4.113, 5.116, t) * (1 - smooth(5.644, 6.641, t))
    stop = smooth(6.739, 7.826, t) * (1 - smooth(8.948, 10.317, t))
    body = Euler(
        (0.114 - 0.078 * lift + 0.093 * recall + 0.0091 * sin(t * 3.16), 0.019 * turn, 0.164 + 0.206 * recall)
    )
    gaze = Euler(
        (
            0.489 - 0.191 * lift + 0.111 * recall - 0.171 * stop + 0.016 * sin(3.761 * t),
            -0.087 * turn + 0.171 * stop,
            0.344 - 0.303 * turn + 0.391 * recall + 0.051 * sin(2.643 * t),
        )
    )
    return body, gaze


def careful(s, t, palm):
    start = brace(s, 0, palm)
    if s < 0:
        reach = Vector((-0.19, -0.424, 1.227)), frame((0.316, -0.693, -0.476), (0.997, 0.467, -0.543))
        question = Vector((-0.209, -0.433, 1.319)), frame((0.821, -0.671, 0.641), (0.513, -0.581, -0.843))
        return sample(
            [
                (0, start),
                (3.117, start),
                (4.769, reach),
                (5.671, reach),
                (7.113, question),
                (7.937, question),
                (10.48, start),
                (STUDY, start),
            ],
            t,
        )
    # Keep the normal close to vertical as the shoulders change pitch.
    lift = smooth(0.913, 3.497, t) * (1 - smooth(8.918, 11.414, t))
    pause = smooth(3.811, 4.976, t) * (1 - smooth(5.883, 6.816, t))
    study = smooth(6.314, 7.241, t) * (1 - smooth(7.517, 8.367, t))
    palm_up = Euler((-0.109 + 0.187 * study, -0.079 * pause, 0.163 - 0.179 * lift)).to_quaternion() @ frame(
        (-0.73, -0.81, 0), UP
    )
    orientation = measuring(t)[0].to_quaternion().inverted() @ palm_up
    p = Vector(
        (
            0.241 - 0.116 * lift + 0.071 * pause,
            -0.298 - 0.067 * lift - 0.054 * pause,
            1.144 + 0.211 * lift - 0.068 * pause - 0.029 * study + 0.0061 * sin(2.67 * t),
        )
    )
    return p, orientation


def observe():
    captive(STUDY, measuring, careful, LIDS, saucer=saucer)
