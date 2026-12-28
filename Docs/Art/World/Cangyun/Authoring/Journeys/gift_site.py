"""A shaded walk on a high spur and an open bluff above the town."""

from math import cos, sin
from random import Random

from cliff_pines import ledges, roots
from garden import blades, tree
from geometry import Model, light, track
from hill_tracks import edges, ramble, wear
from mathutils import Vector
from porcelain import CHEN, GROUND, SU
from stonework import boulder, cliff_path
from timber_bridge import FAR, NEAR, suspension
from valley_town import BOTTOM, township


def shelf(p, rng):
    """Retain a continuous floor from the path to the marked stone."""
    m = Model("Pass | ridge trail")
    for a, b in ((-61, NEAR), (FAR, -12), (12, 71)):
        cliff_path(m, p, a, b, rng, apron=1.73, depth=44.0)
        edges(p, a + 0.21, b - 0.21, sparse=True)
        if a != 12:
            ramble(m, p, a, b, 1.23)
    for a, b in ((12, 21), (31, 41), (51, 71)):
        ramble(m, p, a, b, 1.29)
    for a, b in ((21, 31), (41, 51)):
        track(
            m,
            p,
            a,
            b,
            rng=rng,
            apron=1.123,
            keys=("rock", "stoneSteps", "rock"),
            bed="shale",
            columns=4,
            span=0.371,
            split=0.019,
            bevel=0.017,
        )
        for i, (u, v) in enumerate(p.bands(a, b, 0.377)):
            for s in (-1, 1):
                x = p.edge(u, s) + s * 0.27
                z = p.elevation(u)
                m.box(
                    "moss" if i % 4 == 1 else "shale", (x, (u + v) * 0.5, z - 0.03), (0.237, v - u - 0.011, 0.181)
                )
    for a, b in p.bands(-12, 12, 0.461):
        row = []
        for d, s in ((a, -1), (a, 1), (b, 1), (b, -1)):
            radius = 1.271 if s < 0 else 1.43 + 4.37 * (1.0 - (d / 12) ** 2) ** 2
            row.append((p.edge(d, s) + s * radius, d, GROUND - 0.017))
        m.slab("earth", row, GROUND - 0.63, bevel=0.017)
    cliff_path(m, p, -12, 12, rng, apron=1.31, depth=43.0)
    for i in range(39):
        d = -8.71 + i * 0.451
        x = 4.71 - 0.061 * d * d
        boulder(
            m,
            rng.choice(("shale", "ridge", "moss")),
            (x, d, GROUND - 17.491),
            (2.81, 2.311, 16.971),
            rng,
            lean=0.091,
            sides=11,
        )
    # A strip of rutted soil crosses the open side of the slate. Stop the
    # rut at the join so that no stone and dirt surfaces fight over a pixel.
    last = []
    for d in [a for a, _ in p.bands(-12, 12, 0.167)] + [12.0]:
        row = []
        x = p.edge(d, -1) - 1.041
        for j in range(29):
            u = j / 28
            v = x + (2.341 - x) * u
            h = GROUND - 0.011 + 0.004 * sin(13.0 * v + 1.731 * d)
            i = m.point((v, d, h))
            row.append(i)
            m.paint[i] = wear(v, d, 0.29 + 0.79 * (u - 0.317) ** 2)
        if last:
            m.band("earth", last, row, smooth=True)
        last = row
    m.build()

    m = Model("Pass | flagstone")
    rim = [
        (2.131, -2.733),
        (3.611, -3.317),
        (5.931, -2.79),
        (6.713, -1.071),
        (6.833, 1.27),
        (6.177, 2.731),
        (4.247, 3.27),
        (2.113, 2.391),
    ]
    m.slab("rock", [(x, d, GROUND) for x, d in rim], GROUND - 0.471, bevel=0.053)
    for i, point in enumerate(m.points):
        x, d, h = point
        m.paint[i] = wear(x, d, 0.11)
    m.build()


def parapet(m, p):
    """Close the far rail and key its ends into two lower rock steps."""
    d = p.d[-1]
    x = p.centre(d)
    z = p.elevation(d)
    m.box("shale", (x, d + 0.39, z - 0.183), (6.71, 0.81, 0.359))
    m.box("ridge", (x, d + 0.631, z - 13.71), (6.35, 0.371, 27.21))
    for k in range(7):
        u = x + (k - 3) * 1.061
        m.pole("shale", (u, d + 0.37, z - 0.39), (u, d + 0.37, z + 1.01), 0.089, 0.068, sides=9)
        m.cushion("quartz", (u, d + 0.37, z + 1.013), (0.119, 0.119, 0.057), sides=9)
        if k < 6:
            m.pole("walnut", (u, d + 0.37, z + 0.939), (u + 1.061, d + 0.37, z + 0.939), 0.073, sides=9)
            for j in range(3):
                v = u + (j + 1) * 0.265
                m.box("rock", (v, d + 0.37, z + 0.447), (0.059, 0.091, 0.853))
            m.box("shale", (u + 0.531, d + 0.37, z + 0.239), (1.057, 0.161, 0.173))


def crowns(m, p, rng):
    """Slope the near branches over the viewer, and reserve a distant view
    to the north. A separate random stream keeps the trail edges fixed.
    """
    for s in (-1, 1):
        for i in range(41):
            d = -59.71 + 3.171 * i + rng.uniform(-0.73, 0.63)
            if NEAR - 0.47 < d < FAR + 0.71 or (s > 0 and -9.0 < d < 8.0):
                continue
            x = p.edge(d, s) + s * rng.uniform(1.01, 1.441)
            z = p.elevation(d)
            if i % 4 and d < 58.0:
                h = rng.uniform(2.191, 5.393)
                roots(m, x, d, z, s, h, Random(f"root {s}/{i}"))
            z -= 0.13
            boulder(
                m,
                rng.choice(("moss", "ridge", "rock")),
                (x, d, z),
                (rng.uniform(0.217, 0.573), rng.uniform(0.351, 0.717), rng.uniform(0.31, 1.19)),
                rng,
            )
        for i in range(13):
            d = -43.61 + i * 1.413
            x = p.edge(d, s) + s * rng.uniform(1.13, 3.137)
            h = rng.uniform(8.0, 18.617)
            tree(m, (x, d, BOTTOM - 0.019), h, rng, full=False)

    for i in range(11):
        d = -6.973 + 1.41 * i
        x = 5.91 + 0.047 * i - 0.0437 * d * d
        z = GROUND - 0.03
        if i in (0, 1, 8, 9, 10):
            tree(m, (x, d, z), rng.uniform(3.17, 6.71), rng, full=True, fine=True)
        for j in range(17):
            v = d + rng.uniform(-0.57, 0.57)
            a = x + rng.uniform(-0.67, 0.81)
            if a < 6.91 and abs(v) < 3.41:
                continue
            blades(m, (a, v, z), rng.uniform(0.27, 0.871), rng, stems=13, flower="blush" if j % 3 == 1 else None)
    for d in (-5.11, 5.471):
        for j in range(13):
            x = 2.073 + 0.281 * j
            v = d + rng.uniform(-0.73, 0.71)
            boulder(
                m,
                rng.choice(("moss", "shale", "coal")),
                (x, v, GROUND - 0.11),
                (0.413, 0.391, rng.uniform(0.173, 0.607)),
                rng,
            )
            for k in range(7):
                blades(
                    m,
                    (x + rng.uniform(-0.161, 0.171), v + 0.41 * sin(k), GROUND - 0.039),
                    rng.uniform(0.39, 0.817),
                    rng,
                    stems=9,
                    flower="blush" if k % 4 == 1 else None,
                )


def viewpoint(p):
    m = Model("Pass | shelter at the summit")
    parapet(m, p)
    for s in (-1, 1):
        for a, b in p.bands(55.0, 71.0, 1.537):
            x = p.edge(a, s) + s * 0.43
            u = p.edge(b, s) + s * 0.43
            h = p.elevation(a)
            v = p.elevation(b)
            m.pole("quartz", (x, a, h - 0.327), (x, a, h + 1.117), 0.137, 0.103, sides=7)
            m.cushion("coal", (x, a, h + 1.107), (0.171, 0.171, 0.079), sides=9)
            for layer in (0.273, 0.717):
                line = []
                for j in range(13):
                    t = j / 12
                    line.append(
                        (x + (u - x) * t, a + (b - a) * t, h + (v - h) * t + 0.117 * (cos(t * 6.2832) - 1) + layer)
                    )
                m.cable("iron", line, 0.023, sides=7)
        for h in (0.273, 0.717):
            z = p.elevation(71.0)
            start = (p.edge(71.0, s) + s * 0.43, 71.0, z + h)
            end = (p.centre(71.0) + 3.183 * s, 71.37, z + h)
            m.pole("iron", start, end, 0.023, sides=7)
    m.build()


def setting(p, rng):
    shelf(p, rng)
    suspension(p, Random("Planks"))
    viewpoint(p)
    township()
    m = Model("Pass | close pines")
    crowns(m, p, Random("Bluff"))
    m.build()
    m = Model("Pass | near walls and folded spurs")
    stream = Random("Erosion")
    for x, d, z, a, b in (
        (-27.0, -57.0, 21.0, 11.0, 15.0),
        (31.0, -42.0, 23.0, 13.0, 17.0),
        (-31.0, -31.0, 14.0, 11.0, 13.0),
        (-29.0, -7.0, 19.0, 14.0, 13.0),
        (31.0, 11.0, 16.0, 11.0, 21.0),
        (-17.0, 27.0, 19.0, 8.0, 12.0),
        (27.0, 42.0, 27.0, 9.0, 14.0),
        (-31.0, 57.0, 17.0, 13.0, 17.0),
        (41.0, 67.0, 14.0, 11.0, 14.0),
    ):
        ledges(m, x, d, z, a, b, stream)
    m.build()
    light(
        "Pass | scattered qi",
        CHEN + Vector((0.211, -0.231, 1.437)),
        0.831,
        color=(0.39, 0.731, 1.29),
        landmark=True,
    )
    light("Pass | rim", SU + Vector((-0.93, -1.17, 2.113)), 1.613, color=(1.21, 0.871, 0.571), landmark=True)
