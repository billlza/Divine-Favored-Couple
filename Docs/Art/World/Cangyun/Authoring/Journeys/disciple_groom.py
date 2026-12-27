"""A bound knot, finer hairline and restrained gaze for Duan Feng."""

from math import pi, tau, sin, cos
from random import Random

from mathutils import Vector, Quaternion

from geometry import Model
from fine_hair import strand
from unbound_hair import crown
from felines import rigid
from garment import smooth


def downcast(head, blinks, end):
    """Let the upper lid settle with the gaze after Su's rebuke.
    The iris rotates about its own centre and stays under both lids.
    """
    for obj in head.pieces:
        if "Hazel eye" in obj.name:
            centre = sum((v.co for v in obj.data.vertices), Vector()) / len(obj.data.vertices)
            # Sampling is dense at the iris. Its centroid is forward of
            # the anatomical pivot, so use the poles of the globe instead.
            centre.y = (min(v.co.y for v in obj.data.vertices) + max(v.co.y for v in obj.data.vertices)) * 0.5
            look = Quaternion((1, 0, 0), 0.069)
            for vertex in obj.data.vertices:
                vertex.co = centre + look @ (vertex.co - centre)
            obj.data.update()
    times = sorted({t for t, _ in blinks} | {3.826, 4.911, 5.316, 6.214, 7.131, end})
    values = []
    for t in times:
        amount = next((v for k, v in blinks if k == t), 0)
        dropped = 0.369 * smooth(3.826, 5.316, t) - 0.147 * smooth(6.214, 7.131, t)
        values.append((t, amount + (1 - amount) * dropped))
    return values


def tied_knot(head, neck):
    rng = Random("Wuqing | Duan Feng")
    root = crown(head)
    centre = Vector((0.003, 0.014, 1.707))
    bun = Model(head.name + " | bound knot")
    bun.cushion("hair", centre, (0.056, 0.051, 0.061), sides=29, loops=18)
    bun.cushion("hair", (0, 0.014, 1.66), (0.051, 0.046, 0.041), sides=29, loops=14)
    for j in range(9):
        z = 1.675 + 0.00271 * j
        bun.hoop(
            "deepBand" if j not in (1, 8) else "silver",
            (0, 0.014, z),
            0.058 + 0.0023 * sin(j * 0.7),
            0.00383,
            sides=44,
        )
    bun.pole("ebony", (-0.102, 0.016, 1.698), (0.112, 0.013, 1.716), 0.00471, 0.0027, sides=15)
    bun.cushion("silver", (-0.099, 0.016, 1.698), (0.014, 0.009, 0.01), sides=13)
    bun.cushion("jade", (-0.104, 0.009, 1.698), (0.007, 0.004, 0.006), sides=11)
    for j in range(47):
        a = tau * j / 47
        path = []
        for i in range(18):
            t = i / 17
            v = a + 1.894 * t
            r = 0.055 * sin(0.183 + 2.93 * t)
            path.append(centre + Vector((r * cos(v), 0.921 * r * sin(v), -0.061 * cos(0.183 + 2.93 * t))))
        bun.cable("hair", path, 0.00341, sides=5, end_radius=0.0013)
    rigid(bun, head.origin, 0, 1, neck)
    locks = Model(head.name + " | temple wisps")
    for s in (-1, 1):
        for j in range(151):
            family = j % 6
            a = (0.046, 0.053, 0.059, 0.061, 0.062, 0.063)[family] + rng.uniform(-0.003, 0.003)
            y = -0.071 + 0.0063 * family + rng.uniform(-0.005, 0.004)
            start = root(s * a, y)
            loose = family in (0, 1, 4)
            length = rng.uniform(0.106, 0.173) if loose else rng.uniform(0.119, 0.205)
            x = rng.uniform(-0.0047, 0.0047)
            wave = rng.uniform(0, tau)
            path = []
            for i in range(19):
                u = i / 18
                w = 1 - (1 - u) ** 5
                curl = 0.0037 * sin(6.487 * u + wave) * u
                target = Vector(
                    (
                        s * (0.077 + x + 0.0037 * family / 6 + 0.0091 * sin(4.791 * u) + curl),
                        -0.068
                        + 0.0046 * family
                        + 0.013 * sin(5.937 * u + pi)
                        + 0.0031 * sin(wave)
                        - (0.014 * u if loose else 0.007 * u),
                        start.z - length * u,
                    )
                )
                c = start.lerp(target, w)
                c.z = start.z - length * u**1.49 + 0.011 * sin(pi * u)
                path.append(c)
            strand(
                locks,
                path,
                rng.uniform(0.00023, 0.000591),
                rng.uniform(0.000057, 0.000093),
                pigment="inkHair" if j % 9 else "tawnyHair",
                density=rng.uniform(0.673, 0.913),
            )
    rigid(locks, head.origin, 0, 1, neck)
