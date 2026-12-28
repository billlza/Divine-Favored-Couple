"""The fighters halt first. The cloth follows the last two accelerations.

A bowed coat is not a rigid flight transform. Each hem has its own pleat,
independent timing and boot clearance. The first two swings peak at
different moments for the advancing and retreating actors.
"""

from math import atan2, sin

from garment import sculpt, smooth
from lake_companions import TIMES, ZERO
from mathutils import Vector
from movement import joint


def wake(actor, tick):
    def arc(start, crest, finish):
        return smooth(start, crest, tick) * (1 - smooth(crest, finish, tick))

    if actor > 0:
        return arc(344, 378, 395) + 0.23 * arc(419, 424, 434), arc(395, 406, 419)
    return arc(364, 386, 399) + 0.191 * arc(424, 430, 441), arc(399, 413, 424)


def relax(actor, x, y, z):
    # The beltline stays fixed. Let the outer edge lift and ripple more
    # than the panels trapped next to the two shins.
    u = smooth(0.93, 0.03, z)
    a = atan2(y, x)

    def fold(direction):
        swing = (0.183 if direction > 0 else 0.239) * u
        arc = 0.071 * sin(4 * a + actor * 1.173 + direction * z * 3.1) * u * u
        slip = (0.037 * actor + 0.117 * direction) * u
        width = 1 + 0.32 * u + arc
        return (
            x * width + slip,
            y * (width + 0.137 * u) + swing * actor + 0.043 * direction * x * u,
            z + u * (0.027 + 0.051 * x * direction) + 0.413 * arc,
        )

    return fold(1), fold(-1)


def keepsake(_body, hem, _coat, _trim):
    """Hang the jade from the mobile belt. The braid shares both
    displacements with the fabric in front of the shin.
    """
    hem.cable(
        "silver",
        [(0.117, -0.091, 0.971), (0.133, -0.122, 0.933), (0.147, -0.147, 0.874), (0.162, -0.169, 0.77)],
        0.0033,
        sides=7,
    )
    hem.rim("celadon", (0.162, -0.169, 0.741), 0.031, 0.0079, sides=24)
    hem.rim("silver", (0.162, -0.169, 0.741), 0.019, 0.0023, sides=21)
    for k in range(11):
        u = (k - 5) / 5
        line = [
            (
                0.163 + 0.0161 * t * u + 0.016 * t * t,
                -0.169 - 0.047 * t + 0.0021 * u,
                0.717 - t * (0.163 + 0.017 * sin(k * 4.71)),
            )
            for t in (0.0, 0.147, 0.317, 0.563, 0.763, 1.0)
        ]
        hem.cable("sandFlax" if k % 3 else "warmred", line, 0.0029, end_radius=0.00081, sides=5)


def footwear(boot, x, side):
    x *= 0.819
    centre = (x, -0.014 + 0.017 * side, 0.044)
    boot.cushion("ink", centre, (0.047, 0.116, 0.041), loops=8, sides=18, yaw=side * 0.097)
    boot.cushion("ebony", (x, centre[1], 0.019), (0.049, 0.117, 0.021), sides=15, yaw=side * 0.097)
    boot.pole("ink", (x, 0.029, 0.051), (x * 0.71, 0.003, 0.483), 0.041, 0.051, sides=13)


def trails(name, pivot, root, actor):
    hem = joint(name + " | current", pivot, [(t, ZERO, ZERO) for t in (0, TIMES[-1])], parent=root)
    feet = {}
    for side in (-1, 1):
        poses = []
        for k, t in enumerate(TIMES):
            a, b = wake(actor, k)
            ankle = (0.197 * a + 0.249 * b) * actor
            twist = (0.129 * b - 0.093 * a) - 0.041 * actor * (a + b)
            poses.append((t, ZERO, (ankle + side * 0.047 * (a + b), twist, 0.113 * side * (a + b))))
        feet[side] = joint(f"{name} | trail {side}", pivot + Vector((0, 0, 0.931)), poses, parent=root)
    return {"waist": root, "hem": hem, "feet": feet, "boot_cut": footwear, "adornments": keepsake}


def pleats(pieces, name, actor):
    hem = next(p for p in pieces if p.name == name + " | hem and shoes")
    sculpt(hem, lambda x, y, z: relax(actor, x, y, z), lambda tick: wake(actor, tick), len(TIMES))
