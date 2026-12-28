"""Three witnesses and the curved threads seen with the heavenly eye."""

from math import cos, sin, tau
from random import Random

from arm_ik import UP
from company import attendant, gaze_at
from garment import smooth
from geometry import Model
from mathutils import Quaternion, Vector
from movement import joint
from sight_marks import BENEFICIARIES, CLOCK, PILLAR, Z


def threads(name, x, y, height, rng):
    # A pair of narrow inner ribbons and a diffuse outer edge are given
    # their own non-intersecting radii. V runs towards the broken tip.
    m = Model(name + " | talent")
    for i in range(23):
        a = tau * i / 23
        start = rng.uniform(0.53, 1.11)
        end = height + rng.uniform(0.37, 1.31)
        phase = rng.uniform(0.11, 4.0)
        radius = rng.uniform(0.347, 0.611)
        width = rng.uniform(0.019, 0.079)
        last = None
        for k in range(49):
            t = k / 48
            turn = a + 2.713 * t + 0.113 * sin(8.31 * t + phase)
            r = radius * (1.0 + 0.171 * sin(4.37 * t + phase)) * (1.0 - 0.47 * t * t)
            half = width * (0.61 + 0.371 * sin(6.17 * t + phase))
            rise = start + (end - start) * t
            base = Vector((x + cos(turn) * r, y + sin(turn) * r, Z + rise))
            across = Vector((-sin(turn), cos(turn), -0.73 * r))
            row = [m.mapped(base + across * ((j - 2) * half / 2), j / 4, 1.0 - t) for j in range(5)]
            if last:
                m.band("talent", last, row, smooth=True)
            last = row
    m.build()


def notice(time, i, yaw):
    t = time - 0.41 * i
    rise = smooth(0.317, 1.917, t) - smooth(3.63, 5.173, t)
    puzzled = smooth(8.41, 9.371, t) - smooth(14.131, 16.713, t)
    nod = smooth(11.367, 11.917, t) - smooth(12.013, 13.571, t)
    pitch = 0.017 * sin(2.37 * t) - 0.283 * rise + 0.173 * puzzled + 0.079 * nod
    glance = (i - 1) * 0.49 * rise + (-0.721 if i == 2 else 0.737) * puzzled
    rot = Quaternion(UP, yaw + glance) @ Quaternion((1, 0, 0), pitch) @ Quaternion(UP, -yaw)
    return time, (0.0, 0.0, 0.0), rot.to_euler()


def witnesses():
    rng = Random("Spirit and aptitude")
    for i, ((x, y), h, coat) in enumerate(
        zip(BENEFICIARIES, (1.791, 1.633, 1.741), ("indigo", "mulberry", "sandFlax"), strict=True)
    ):
        name = f"Receiving | {i}"
        scale = h / 1.69
        base = Vector((x, y, Z - 0.006 * scale + 0.00071))
        yaw = gaze_at(x, y, PILLAR) + (1.0 - i) * 0.517
        neck = base + Quaternion(UP, yaw) @ Vector((0.0, -0.017, 1.43)) * scale

        follow = joint(name + " | watching", neck, [notice(t, i, yaw) for t in CLOCK])
        attendant(
            name,
            base,
            yaw,
            rng,
            height=h,
            role=("porter", "dyer", "mender")[i],
            neck=follow,
            coat=coat,
            trim=("brocade", "indigo", "teal")[i],
            ranked=i == 0,
            together=i != 2,
        )
        threads(name, x, y, h, rng)
