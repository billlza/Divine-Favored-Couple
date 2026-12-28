"""Two separately fitted jade slips. Their uninterrupted world curves
drive both sets of hands, including the interval of shared support.
"""

from math import cos, pi, sin, tau

from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

from arm_ik import carried
from brief_chart import FLOOR
from felines import rigid
from geometry import Model
from jade_players import moment
from lettering import lettering
from lin_portrait import SCALE
from movement import FPS
from palm_fit import frame, sample
from street_actor import HIP

END = 16
X, Y = 4.573, 10.471
ORIGIN = Vector((X, Y, FLOOR))
CHEN = ORIGIN + Vector((0, 0.537, 0))
LIN = ORIGIN - Vector((0, 0.431, 0))
SLOTS = (-1, 1)
STRIKE = 3.25
LET_GO = 3.83
UP = Vector((0, 0, 1))
NAMES = {-1: "焚决", 1: "凤朝阳"}


def stone(m, key):
    """Round the four corners and cut two fine shoulders on either edge."""
    rim = []
    for height, inset, finish in (
        (0.0, 0.0021, key),
        (0.0011, 0.00063, "celadon"),
        (0.00273, 0.0, key),
        (0.0113, 0.0, key),
        (0.0121, 0.00037, "brassThread"),
        (0.013, 0.0, key),
        (0.01471, 0.00073, "celadon"),
        (0.016, 0.0021, key),
    ):
        ring = []
        for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for k in range(7):
                a = (i + k / 6) * pi * 0.5
                r = 0.0061 - inset
                ring.append(m.point((x * 0.0284 + r * cos(a), y * 0.1144 + r * sin(a), height)))
        if rim:
            m.band(finish, rim + [rim[0]], ring + [ring[0]], smooth=True)
        else:
            m.face(key, *reversed(ring))
        rim = ring
    m.face(key, *rim)


def carved(side):
    m = Model(f"Manual | tablet {side:+}")
    key = "jade" if side < 0 else "teal"
    stone(m, key)
    for s in SLOTS:
        m.box("gold", (0.031 * s, 0, 0.0163), (0.0013, 0.213, 0.0011))
        m.box("brassThread", (0, 0.101 * s, 0.0163), (0.063, 0.0017, 0.0011))
        for y in (-0.113, 0.113):
            m.cushion("celadon", (0.024 * s, y, 0.0167), (0.0033, 0.0033, 0.0017), loops=6, sides=9)
    m.hoop("gold", (0, 0.079, 0.017), 0.014, 0.0011, sides=31)
    for k in range(7):
        a = tau * k / 7
        m.cable(
            "brassThread",
            [
                (0.006 * cos(a), 0.079 + 0.006 * sin(a), 0.017),
                (0.012 * cos(a + 0.537), 0.079 + 0.012 * sin(a + 0.537), 0.0173),
            ],
            0.0011,
            sides=5,
        )
    start = len(m.points)
    lettering(m, NAMES[side], (0, -0.017, 0.0), 0.041, "gold", vertical=True)
    for i in range(start, len(m.points)):
        x, y, z = m.points[i]
        m.points[i] = (x, z - 0.019, -y)
    return m


def motion(s, t):
    home = (Vector((s * 0.187, 0.093, 1.227)), Euler((0.097, 0, -s * 0.093)).to_quaternion())
    ready = (Vector((s * 0.143, 0.037, 1.291)), Euler((0.027, 0, 0)).to_quaternion())
    shared = (Vector((s * 0.131, 0, 1.067)), Euler((0, 0, 0)).to_quaternion())
    setback = moment(t, 4.13, 5.71, 10.13, 11.73)
    presentation = moment(t, 5.37, 6.91, 10.71, 12.117)
    read = moment(
        t, 5.47 if s < 0 else 7.73, 6.37 if s < 0 else 8.67, 7.17 if s < 0 else 9.471, 7.91 if s < 0 else 10.31
    )
    dest = (
        Vector(
            (
                s * (0.121 + 0.033 * read),
                -0.071 - 0.013 * setback,
                1.041 + 0.069 * presentation + 0.061 * read + 0.003 * sin(t * 2.17),
            )
        ),
        Euler((0.177 * presentation + 0.23 * read, 0.051 * s * read, -0.117 * s * read)).to_quaternion(),
    )
    return sample(
        [
            (0, home),
            (1.813, home),
            (2.797, ready),
            (STRIKE, shared),
            (LET_GO, shared),
            (4.719, dest),
            (END, dest),
        ],
        t,
    )


def tablets():
    for s in SLOTS:
        m = carved(s)
        keys = [motion(s, i / FPS) for i in range(1 + END * FPS)]
        pos, rotation = keys[0]
        m.points = [tuple(rotation @ Vector(p)) for p in m.points]
        carrier = carried(f"Manual | flight {s:+}", ORIGIN, keys)
        rigid(m, ORIGIN + pos, 0, 1, carrier)


class Contact:
    """Fit the lower face to the posed fingers. Respect the receiver's
    actual scale. The thumbs pass alongside the narrow polished sides.
    """

    def __init__(self, palm, side, giving):
        direction = 1 if giving else -1
        self.scale = 1.0 if giving else SCALE
        self.origin = CHEN if giving else LIN
        self.yaw = Euler((0, 0, 0 if giving else pi)).to_quaternion()
        self.side = side * direction
        self.q = frame((-0.071 * self.side, -direction, 0), UP)
        points = [self.q @ Vector(v) * self.scale for v in palm.points]
        # The two sets of tips stop short of each other.
        offset = 0.014 - min(p.y * direction for p in points)
        skin = BVHTree.FromPolygons(points, palm.faces)
        body = carved(self.side)

        def hits(h):
            surface = [(x, y - direction * offset, z + h) for x, y, z in body.points]
            return bool(skin.overlap(BVHTree.FromPolygons(surface, body.faces)))

        h = max(p.z for p in points) + 0.003
        for _ in range(100):
            if hits(h - 0.001):
                break
            h -= 0.001
        else:
            raise ValueError("No support under jade slip")
        low = h - 0.001
        for _ in range(10):
            mid = 0.5 * (h + low)
            if hits(mid):
                low = mid
            else:
                h = mid
        self.wrist = Vector((0, direction * offset, -h - 0.00047))

    def pose(self, t, body, drop=0.0):
        p, q = motion(self.side, t)
        centre = ORIGIN + p + q @ self.wrist - UP * drop
        base = self.origin - UP * (0.00297 * self.scale)
        local = self.yaw.inverted() @ (centre - base) / self.scale
        chest = Euler(body).to_quaternion().inverted()
        return HIP + chest @ (local - HIP), chest @ self.yaw.inverted() @ q @ self.q
