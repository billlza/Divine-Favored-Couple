"""At the table the camera follows the thread, then tilts to her eyes."""

from math import cos, pi, sin, tau
from random import Random

from canal_city import offices
from craft import column, lantern, moon_gate, roof, stone_lamp
from dark_counter import objects, phone, shelf
from embroidery_desk import desk
from garden import blades, flowers, tree, valley
from geometry import Model, light, track
from inspections import examine
from mountains import wooded_peak
from movement import clip
from needle_pose import END, FLOOR, ORIGIN, stitching
from needlework import embroidery
from quiet_room import cushion
from replay_camera import dolly, moves
from terraces import dais

HEIGHT = 1.71


def frames():
    fold = ((3.411, 15.337, 2.974), (4.433, 13.817, 2.611), 28.71)
    pull = ((4.117, 14.431, 2.817), (4.464, 13.873, 2.618), 21.113)
    loop = ((4.327, 14.371, 2.593), (4.439, 13.881, 2.574), 18.317)
    face = ((4.191, 14.396, 2.697), (4.403, 13.571, 2.794), 17.71)
    resume = ((4.813, 14.431, 2.737), (4.447, 13.831, 2.613), 22.731)
    late = ((5.317, 15.571, 3.213), (4.417, 13.713, 2.577), 31.71)
    keys = {"fold": fold, "draw": pull, "loop": loop, "pause": face, "resume": resume, "log": late}
    for note, lens in keys.items():
        examine(note, *lens)
    dolly(
        "fold",
        moves(
            (0, (2.731, 16.31, 3.491), (4.273, 13.913, 2.477), 41.17),
            (2.17, *fold),
            (3.93, (4.031, 14.531, 2.891), (4.421, 13.857, 2.591), 20.17),
            (5.61, *pull),
            (7.73, *loop),
            (8.71, (4.337, 14.431, 2.661), (4.413, 13.673, 2.741), 29.17),
            (9.83, *face),
            (11.73, (4.321, 14.391, 2.601), (4.405, 13.573, 2.783), 19.31),
            (13.41, (4.613, 14.591, 2.691), (4.443, 13.827, 2.619), 25.717),
            (14.89, *resume),
            (16.37, (4.831, 14.613, 2.977), (4.447, 13.837, 2.591), 24.317),
            (18.117, *late),
            (END, (5.871, 16.671, 3.733), (4.453, 13.891, 2.537), 37.417),
            turn=True,
        ),
    )


def round_window(m, x, y, z, rng):
    """A cut-out, with separate depth for the warm paper and copper rim.
    Branches beyond the opening move against the other bank as the lens turns."""
    radius = 1.037
    mid = z + 1.27
    for side in (-1, 1):
        m.box("elm", (x + side * 1.947, y, mid), (0.071, 0.143, 2.517))
        u = x + side * 1.463
        m.box("linen", (u, y - 0.031, mid), (0.899, 0.049, 2.413))
        for v in range(4):
            m.box("walnut", (x + side * (1.123 + 0.231 * v), y + 0.003, mid), (0.023, 0.057, 2.411))
            for sign in (-1, 1):
                a = x + side * (1.123 + 0.231 * v)
                b = mid + sign * 0.907
                m.cable(
                    "walnut",
                    [
                        (a + 0.103 * cos(tau * i / 4), y + 0.019, b + 0.137 * sin(tau * i / 4))
                        for i in range(4)
                    ],
                    0.011,
                    closed=True,
                )
        for r in (-1, 1):
            m.box("walnut", (u, y + 0.013, mid + r * 0.613), (0.903, 0.057, 0.037))
        for k in range(54):
            panel = []
            for j in (k, k + 1):
                a = pi * (j / 54 - 0.5)
                dx = radius * sin(a)
                panel.extend([(x + dx, y, mid + side * radius * cos(a)), (x + dx, y, mid + side * 1.231)])
            corners = [m.point(panel[j]) for j in (0, 1, 3, 2)]
            m.face("linen", *(corners if side > 0 else reversed(corners)))
    for d, r, h, key in (
        (0, radius, 0.063, "walnut"),
        (0.041, 1.061, 0.021, "bronze"),
        (0.051, 1.001, 0.017, "cedar"),
    ):
        m.rim(key, (x, y + d, mid), r, h, sides=87)
    m.box("walnut", (x, y, mid - 1.177), (3.831, 0.127, 0.157))
    m.box("bronze", (x, y + 0.073, mid - 1.117), (3.791, 0.009, 0.013))
    for side in (-1, 1):
        u = x + side * 1.37
        m.box("stone", (u, y - 1.131, z + 0.043), (1.049, 1.13, 0.137))
        tree(m, (u, y - 1.131, z + 0.117), 2.817 if side < 0 else 2.31, rng, species="peach", fine=True)
        stone_lamp(m, x + side * 0.479, y - 1.17, z, size=0.591)
    light("Moon window", (x - 0.49, y + 0.17, mid + 0.173), 0.937, color=(0.397, 0.717, 1.0))


def home(p, rng):
    m = Model("Three | unlit room")
    island = next(iter(p.islands.values()))
    z = HEIGHT + 0.113
    x, y = dais(m, island, HEIGHT, z, key="elm", curb="concrete")
    left = island.left
    for i in range(4):
        m.box("wornWall", (left + 0.251, y + 2.213 * (i - 1.5), z + 1.717), (0.251, 2.207, 3.417))
        m.box("walnut", (left + 0.397, y + 2.213 * (i - 1.5), z + 0.077), (0.057, 2.207, 0.137))
    m.box("ebony", (x + 0.31, y, z + 0.401), (1.731, 3.13, 0.801))
    m.box("walnut", (x + 0.31, y, z + 0.841), (1.931, 3.31, 0.09))
    for dy in (-0.917, 0, 0.917):
        m.box("walnut", (x + 1.187, y + dy, z + 0.414), (0.017, 0.907, 0.731))
        m.box("iron", (x + 1.241, y + dy, z + 0.631), (0.091, 0.247, 0.031))
    phone(m, x + 1.013, y, z + 0.886)
    objects(m, x + 0.31, y, z + 0.886)
    shelf(m, left + 0.641, y, z)
    m.pole("iron", (x - 0.17, y + 1.113, z + 0.89), (x - 0.17, y + 1.113, z + 1.673), 0.021, sides=12)
    m.put(
        "ebony",
        (x - 0.17, y + 1.113, z + 1.517),
        (0, 0, 1),
        [(0.173, 0), (0.191, 0.019), (0.117, 0.231), (0.101, 0.249)],
        sides=21,
    )
    for side in (-1, 1):
        u = side * 7.43
        m.box("concrete", (u, -32.0, 2.11), (0.51, 35.0, 1.31))
        for i in range(8):
            a = -47.71 + i * 4.117
            m.box("wornWall", (u, a, 4.17), (0.73, 0.437, 5.11))
            m.box("ebony", (u, a + 2.03, 5.917), (0.39, 4.11, 0.43))
            m.box("iron", (u, a + 2.03, 3.037), (0.073, 4.11, 0.071))
        for i in range(4):
            offices(
                m,
                side * (21.137 + 2.37 * i),
                -31.7 - 17.117 * i,
                13.73,
                13.17,
                23.17 + rng.uniform(1, 23),
                rng,
            )
    m.build()
    examine("clock", (x + 1.277, y - 0.087, z + 1.177), (x + 1.013, y, z + 0.899), 27.117)


def lanterns(m, x, y, q, rng):
    for s in (-1, 1):
        for flank in (-1, 1):
            u = x + s * 2.11
            d = y + flank * 5.71
            column(m, u, d, FLOOR, 3.71, 0.117, timber="ebony")
            lantern(m, (u - s * 0.417, d, FLOOR + 2.697), 0.81, "lamp", illuminated=True, fitted=True)
        m.box("walnut", (x + s * 2.11, y, FLOOR + 3.71), (0.211, 11.731, 0.211))
        m.box("ebony", (x, y + s * 5.71, FLOOR + 3.71), (4.71, 0.217, 0.251))
        m.box("bronze", (x, y + s * 5.71, FLOOR + 3.551), (4.71, 0.171, 0.017))
    roof(m, (x, y, FLOOR + 3.91), 6.31, 13.417, 1.17, frame="walnut", accent="ebony")
    round_window(m, x, y - 2.717, FLOOR, rng)
    m.box("bronze", (x, y - 2.717, FLOOR + 2.48), (3.971, 0.137, 0.053))
    m.box("ebony", (x, y - 2.717, FLOOR + 0.031), (3.971, 0.157, 0.063))
    for edge in (q.left + 0.109, q.right - 0.109):
        m.box("brassThread", (edge, y, FLOOR + 0.002), (0.021, 12.27, 0.004))


def pond(m, q, rng, *, planting):
    x, y = dais(m, q, HEIGHT, FLOOR, key="pond")
    for r in (-1, 1):
        m.box("quartz", (x + 2.211 * r, y, FLOOR + 0.031), (0.297, 11.57, 0.073))
        m.box("quartz", (x, y + 5.621 * r, FLOOR + 0.031), (4.631, 0.31, 0.073))
        # Seat the stone and its tree together. Low boughs need space
        # inside the bank even where they do not reach the foot probes.
        u, v = x + r * planting[0], y - r * planting[1]
        m.box("stone", (u, v, FLOOR + 0.091), (1.37, 1.417, 0.271))
        tree(m, (u, v, FLOOR + 0.227), 4.17, rng, species="peach", fine=True)
    for i in range(31):
        a, b = x + rng.uniform(-1.671, 1.67), y + rng.uniform(-3.13, 3.13)
        m.cushion("willow", (a, b, FLOOR + 0.018), (0.117, 0.093, 0.017), yaw=rng.random() * tau)
        if i % 6 == 0:
            flowers(m, (a, b, FLOOR + 0.017), rng, heads=3)


def court(p, rng, *, planting=(1.271, 4.271)):
    m = Model("Three | threshold")
    track(
        m,
        p,
        -53,
        81,
        keys=("stoneWalk", "stoneSteps", "quartz", "grey"),
        columns=6,
        span=1.313,
        bed="stone",
        rng=rng,
    )
    valley(m, p, -53, 81, rng, width=91.0, rise=7.13)
    moon_gate(m, (0, -13.41, HEIGHT - 0.517), 4.31, width=23.71, frame="ebony")
    _, plinth, border = p.islands.values()
    x, y = dais(m, plinth, HEIGHT, FLOOR, key="elm", fillet="bronze")
    lanterns(m, x, y, plinth, rng)
    pond(m, border, rng, planting=planting)
    m.build()
    m = Model("Three | the edge of the pavilion")
    for s in (-1, 1):
        for d in (1, 9, 18, 27, 41, 53, 67):
            x = p.edge(d, s) + s * 1.13
            z = p.elevation(d)
            m.box("stone", (x, d, z - 0.217), (1.31, 1.31, 0.51))
            stone_lamp(m, x, d, z + 0.037, size=0.63)
        for j in range(41):
            d = rng.uniform(-8, 81)
            x = p.edge(d, s) + s * rng.uniform(2.31, 6.317)
            z = p.elevation(d) - 0.213
            if j % 3:
                tree(
                    m,
                    (x, d, z),
                    rng.uniform(2.71, 5.21),
                    rng,
                    species="pine" if j % 4 else "maple",
                    full=j % 5 == 0,
                )
            else:
                blades(m, (x, d, z), 0.83, rng, stems=23)
    # Keep the road footprint independent of the plants on the screen.
    # The eroded base and its leaning edge reach beyond the nominal radius.
    for x, d, z in ((-51, 1, 42), (55, 54, 53), (-49, 71, 57), (23, 127, 61), (-41, 134, 74), (7, 177, 94)):
        peak = Random(f"Needlework | ridge {x} {d}")
        wooded_peak(m, (x, d, z), (25.0, 25.0, z + 13.0), 5.31, peak, 29, resolution=37)
    m.build()


def needle_light(p, rng):
    clip(END, (4.417, 13.817, 2.73), 5.31, still=0)
    home(p, rng)
    court(p, rng)
    cushion(ORIGIN.x, ORIGIN.y, FLOOR)
    desk()
    embroidery()
    stitching()
    frames()
