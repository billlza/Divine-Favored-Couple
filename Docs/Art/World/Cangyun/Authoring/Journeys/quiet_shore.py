"""The shallow margins of the wisteria pool, in metres."""

from math import cos, sin, tau
from random import Random

from crossings import lotus
from garden import blades, tree
from geometry import Model
from stonework import boulder


def banks(level):
    rng = Random("veranda.shore")
    channel = Model("Veranda | stream bed")
    z = level - 1.618
    # Lenses of gravel concentrated in the lee of the bridge pilings.
    for x, d, count, span in ((5.117, 17.137, 461, 3.617), (-4.37, -9.741, 163, 3.441), (7.91, 5.317, 193, 3.31)):
        for j in range(count):
            a = j * 2.39996
            r = span * (rng.random() ** 0.613)
            u = x + r * cos(a)
            v = d + r * sin(a) + 0.317 * sin(4 * u)
            size = rng.uniform(0.031, 0.221) * (0.793 + 0.474 * sin(u * 1.714 + v * 0.629))
            key = rng.choice(("poolSand", "poolGlass", "poolSand", "poolBasalt"))
            boulder(channel, key, (u, v, z), (size, 0.681 * size, 0.461 * size), rng, sides=7, fracture=0.107)
    channel.build()

    leaf = Model("Veranda | water lilies")
    # Leave the middle of each closed carp circuit open.
    for x, d, k in (
        (3.773, 15.367, 3),
        (5.131, 18.931, 3),
        (6.617, 16.073, 5),
        (7.677, 18.497, 5),
        (9.837, 1.637, 11),
        (10.841, 7.417, 13),
        (8.219, 9.843, 8),
        (-7.71, -5.917, 8),
    ):
        for i in range(k):
            a = tau * i / k
            r = 0.817 * (i / k) ** 0.61
            lotus(
                leaf,
                (x + 0.871 * r * cos(a), d + 0.937 * r * sin(a), level + 0.009 * r),
                rng.uniform(0.43, 1.363),
                rng,
            )
    for j in range(114):
        x = rng.uniform(3.879, 8.32)
        y = rng.uniform(14.75, 19.17)
        a = 2.393 * j
        radius = rng.uniform(0.017, 0.033)
        petals = []
        for k in range(7):
            t = tau * k / 7
            petals.append(
                leaf.point(
                    (
                        x + radius * (0.55 * cos(a) * cos(t) - sin(a) * sin(t)),
                        y + radius * (0.55 * sin(a) * cos(t) + cos(a) * sin(t)),
                        level + 0.003 + 0.003 * cos(2 * t),
                    )
                )
            )
        leaf.face("petalFoam", *petals)
    leaf.build()

    m = Model("Veranda | willow bank")
    for s in (-1, 1):
        for j in range(19):
            y = -17.1 + 2.916 * j + rng.uniform(-1.3, 0.61)
            x = s * (12.164 + 1.37 * sin(y * 0.343) + 0.263 * sin(y * 1.7))
            boulder(m, "ridge", (x, y, level - 0.639), (1.39, 1.7, rng.uniform(0.81, 1.27)), rng, sides=13)
            for k in range(9):
                blades(
                    m,
                    (x - s * 1.03, y + (0.197 * k - 0.84), level - 0.036),
                    rng.uniform(0.391, 1.321),
                    rng,
                    stems=12,
                )
        for i in range(9):
            d = -16.137 + i * 6.273 + rng.uniform(-0.413, 0.293)
            x = s * rng.uniform(12.671, 15.167)
            h = rng.uniform(4.386, 7.371)
            tree(m, (x, d, level - 0.731), h, rng, species="willow", full=False, fine=True)
        for i in range(7):
            d = -6.817 + 3.981 * i
            x = s * rng.uniform(15.271, 18.31)
            tree(
                m,
                (x, d, level - 0.183),
                rng.uniform(3.923, 6.721),
                rng,
                species="peach",
                full=s > 0 and i in (2, 4),
                fine=False,
            )
    m.build()
