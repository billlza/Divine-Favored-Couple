"""Shared rig for the mountain avatar and the rooftop body.

Offsets are in the local frame of the supporting hip. Local -Y faces the
observer. The shadow joints use the same sampled transforms as the colour
pass. Only the mountain apparition has an entrance or departure window.
"""

from dataclasses import dataclass
from math import sin

from felines import rigid
from garment import smooth
from geometry import Model
from mathutils import Euler, Quaternion, Vector
from movement import FPS, joint

HIT = 16.417
VANISH = (16.431, 17.11)
UPPER = (0.791, 2.341)
LOWER = (2.121, 3.791)
PALM = (3.533, 4.847)
DIGITS = (4.47, 5.713)
DROP = Vector((0.0, 0.0, -1.0))
ZERO = Vector()


@dataclass(frozen=True)
class Visitor:
    mark: Vector
    yaw: float
    hip: float
    end: float
    avatar: bool

    @property
    def origin(self):
        return self.mark + Vector((0.0, 0.0, self.hip))

    @property
    def clock(self):
        return tuple(i / FPS for i in range(round(self.end * FPS) + 1))

    def point(self, x, y, z):
        return self.origin + Quaternion((0.0, 0.0, 1.0), self.yaw) @ Vector((x, y, z))


MOUNTAIN = Visitor(Vector((5.653, 0.713, 18.31)), -0.817, 0.811, 20.0, True)
ROOF = Visitor(Vector((4.713, 0.11, 74.13)), -0.891, 1.313, 17.5, False)


class Cast:
    def __init__(self, person):
        self.person = person
        self.origin = person.origin
        self.avatar = person.avatar
        self.end = person.end
        self.clock = person.clock
        self.root = joint(
            "Oni | station",
            self.origin,
            [(t, ZERO, (0.0, 0.0, person.yaw)) for t in (0.0, self.end)],
            appearance=(0.0, 0.0, *VANISH) if self.avatar else None,
        )

    def hinge(self, name, point, parent, pose, growth=None):
        pivot = self.origin + Vector(point)
        keys = []
        previous = None
        for t in self.clock:
            q = pose(t)
            if isinstance(q, Quaternion):
                angle = q.to_euler("XYZ", previous) if previous is not None else q.to_euler()
            else:
                angle = Euler(q)
                if previous is not None:
                    angle.make_compatible(previous)
            keys.append((t, ZERO, angle))
            previous = angle
        window = (*growth, *VANISH) if self.avatar and growth else None
        return joint("Oni | " + name, pivot, keys, parent=parent, appearance=window)

    def bind(self, mesh, frame, *, length=None):
        # The two colour channels below have zero alpha. The first holds
        # the formation distance in both GPU passes. Keep the original
        # surface UVs available for the weave and the etched metal.
        if length is not None and self.avatar:
            if not 0.0 < length < 0.71 or mesh.paint:
                raise ValueError("Invalid length or conflicting corner colour on growing limb")
            for i, p in enumerate(mesh.points):
                u = min(0.997, max(0.003, -p[2] / length))
                mesh.paint[i] = (u, 0.0, 0.0, 0.0)
        return rigid(mesh, frame["chapter_pivot"], 0.0, 1.0, frame)

    def impact(self, t):
        return smooth(HIT, HIT + 0.47, t) if self.avatar else 0.0

    def breath(self, t):
        return 0.019 * sin(t * 2.417) + 0.007 * sin(t * 5.371)

    def chest(self, t):
        if self.avatar:
            shock = smooth(0.0, 1.31, t) - smooth(3.3, 5.611, t)
            writhe = smooth(6.77, 7.917, t) - smooth(8.473, 9.577, t)
            rage = smooth(9.31, 11.373, t) - smooth(12.771, 14.173, t)
            brace = smooth(14.413, 16.13, t)
            hit = self.impact(t)
            return (
                0.157
                + 0.143 * shock
                + 0.163 * writhe
                - 0.249 * rage
                + 0.083 * brace
                - 0.621 * hit
                + self.breath(t),
                0.047 + 0.093 * writhe - 0.073 * rage - 0.117 * hit,
                0.081 * shock - 0.161 * writhe - 0.136 * brace + 0.23 * hit,
            )
        study = smooth(0.713, 2.31, t) - smooth(7.173, 9.07, t)
        turn = smooth(9.73, 12.137, t)
        return (0.041 + 0.17 * study - 0.091 * turn + self.breath(t), -0.041 * study, 0.19 * study - 0.51 * turn)

    def regard(self, t):
        if self.avatar:
            bend = smooth(1.31, 2.81, t) - smooth(5.63, 6.91, t)
            inspect = smooth(7.11, 8.21, t) - smooth(9.171, 10.213, t)
            flare = smooth(9.717, 10.497, t) - smooth(12.79, 13.63, t)
            fix = smooth(14.1, 15.91, t)
            return (
                0.071 + 0.061 * bend + 0.217 * inspect - 0.231 * flare - 0.071 * fix - 0.171 * self.impact(t),
                -0.141 * bend + 0.061 * flare,
                -0.677 * bend + 0.151 * inspect + 0.141 * fix,
            )
        glance = smooth(0.37, 1.817, t) - smooth(7.37, 8.97, t)
        trace = smooth(3.117, 6.41, t)
        horizon = smooth(9.37, 11.73, t)
        return (
            0.041 + 0.47 * glance - 0.073 * horizon + 0.5 * self.breath(t),
            0.079 * glance,
            0.311 * glance - 0.73 * trace * glance - 0.417 * horizon,
        )


def model(label):
    return Model("Oni | " + label)
