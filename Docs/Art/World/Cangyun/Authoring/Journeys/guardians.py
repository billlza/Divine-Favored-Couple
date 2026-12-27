"""Two different towers. The Qinling threshold and the lower storey in Yun."""

from math import pi, tau, cos, sin
from mathutils import Euler, Vector

from company import gaze_at
from craft import stone_lamp
from felines import groom, mandible, paw, rigid, skull, young_cat
from garden import tree, valley, fringe
from geometry import Model, track, weather, light
from mountains import watershed, mesa
from movement import bind, clip, joint
from stonework import boulder, ring_seal


REST = (0, 0, 0)


def octagon(m, x, y, z, r, span, layers, rng):
    # Half-sector offset puts an entire bay over the entrance.
    for level in range(layers):
        base = z + level * span
        radius = r * 0.897**level
        angles = [tau * i / 8 + pi / 8 for i in range(8)]
        m.lathe(
            "midnight",
            (x, y, base),
            [
                (radius * 0.871, 0),
                (radius * 0.831, span * 0.83),
                (radius * 0.921, span * 0.871),
                (radius * 1.057, span * 0.93),
                (radius * 1.067, span),
            ],
            sides=8,
        )
        for j, a in enumerate(angles):
            b = a + pi / 4
            point = Vector((x, y, base))
            radial = Vector((cos(a), sin(a), 0))
            end = Vector((cos(b), sin(b), 0))
            u = point + radial * radius
            v = point + end * radius
            forward = (radial + end).normalized()
            width = (v - u).length
            middle = (u + v) * 0.5
            m.box("obsidian", middle + Vector((0, 0, span * 0.433)), (width, 0.516, span * 0.87), a + pi * 0.625)
            m.pole("ink", u, u + Vector((0, 0, span * 0.914)), 0.471, 0.383, 10)
            for k in range(4):
                h = span * (0.798 + 0.046 * k)
                m.pole(
                    "bronze" if k == 1 else "ebony",
                    u + Vector((0, 0, h)),
                    v + Vector((0, 0, h)),
                    0.146 + 0.022 * k,
                    sides=6,
                )
            if j != 5 or level > 0:
                for slot in (-0.27, 0, 0.27):
                    c = u.lerp(v, 0.5 + slot) + forward * 0.261 + Vector((0, 0, span * 0.414))
                    m.box("ink", c, (width * 0.119, 0.176, span * 0.39), a + pi * 0.625)
                    if rng.random() < 0.341:
                        m.box("cinder", c + forward * 0.126, (width * 0.059, 0.091, span * 0.364), a + pi * 0.625)
                    for k in (-1, 1):
                        post = c + (v - u) * (0.061 * k) + forward * 0.143
                        m.pole(
                            "bronze",
                            post - Vector((0, 0, span * 0.201)),
                            post + Vector((0, 0, span * 0.201)),
                            0.043,
                        )
            else:
                d = middle.y - 0.311
                m.box("ebony", (x, d, base + 3.674), (7.171, 0.356, 7.483))
                for s in (-1, 1):
                    m.box("midnight", (x + s * 1.74, d - 0.244, base + 3.47), (3.437, 0.211, 6.881))
                    m.box("bronze", (x + s * 3.541, d - 0.231, base + 3.67), (0.24, 0.389, 7.59))
                    for i in range(7):
                        for k in range(4):
                            m.cushion(
                                "bronze",
                                (x + s * (0.391 + 0.841 * k), d - 0.381, base + 0.586 + i * 0.967),
                                (0.097, 0.067, 0.091),
                                loops=4,
                                sides=8,
                            )
                    m.rim("iron", (x + s * 0.669, d - 0.537, base + 2.94), 0.369, 0.048)
                ring_seal(m, (x, d - 0.494, base + 4.796), 1.733, key="bronze", vertical=True, count=13)
                m.box("gold", (x, d - 0.236, base + 7.311), (7.17, 0.294, 0.187))
            # A flared, ribbed skirt of roof tiles around each octagonal floor.
            previous = None
            for k in range(15):
                f = k / 14
                p = radial.lerp(end, f)
                edge = abs(f - 0.5) * 2
                top = point + p * radius * 0.803 + Vector((0, 0, span * 1.092))
                middle = point + p * radius * 1.047 + Vector((0, 0, span * 0.914))
                toe = point + p * radius * 1.219 + Vector((0, 0, span * (0.831 + 0.131 * edge**5)))
                line = [top, middle, toe]
                m.cable("ebony" if k else "bronze", line, 0.126, sides=6)
                row = [m.point(q) for q in line]
                if previous is not None:
                    m.band("obsidian", previous, row)
                else:
                    m.pole("bronze", toe, toe + Vector((0, 0, -0.537)), 0.031)
                    m.lathe(
                        "bronze", toe - Vector((0, 0, 0.877)), [(0.197, 0), (0.126, 0.196), (0.041, 0.347)], sides=9
                    )
                previous = row
    last = r * 0.897 ** (layers - 1)
    m.lathe(
        "ink",
        (x, y, z + layers * span),
        [(last * 1.19, -0.663), (last * 0.681, 2.173), (last * 0.293, 5.061), (0.291, 6.34)],
        sides=8,
    )
    m.pole("bronze", (x, y, z + layers * span + 5.87), (x, y, z + layers * span + 9.871), 0.34, 0.019, 12)


def throwing_spear(m, point, height, serial):
    x, y, z = point
    m.pole("ebony", point, (x, y, z + height - 0.76), 0.102, 0.086, 10)
    m.lathe(
        "ink",
        (x, y, z + height - 1.113),
        [(0.099, 0), (0.161, 0.151), (0.18, 0.241), (0.117, 0.349), (0.006, 1.113)],
        sides=7,
    )
    for k in range(7):
        m.hoop("bronze", (x, y, z + height - 1.296 - 0.051 * k), 0.093, 0.013, sides=11)
    for i in range(2):
        path = []
        for j in range(36):
            a = tau * 2.579 * j / 35 + pi * i + 0.431 * serial
            path.append(
                (x + (0.143 + 0.047 * i) * sin(a), y + 0.183 * cos(a), z + 1.816 + j * (height - 2.769) / 35)
            )
        m.cable("wraith", path, 0.036, end_radius=0.014, sides=5)
        if i == 0:
            m.cushion("slateFur", path[19], (0.122, 0.096, 0.167), loops=6, sides=11)
            for s in (-1, 1):
                m.cushion(
                    "sulphur",
                    (path[19][0] + s * 0.053, path[19][1] - 0.088, path[19][2] + 0.031),
                    (0.027, 0.019, 0.016),
                )


def mountain_lord(y, z):
    m = Model("Lord of the mountain | folded legs and tiger mantle")
    for s in (-1, 1):
        knee = (1.09 * s, y - 0.433, z + 0.317)
        m.cable(
            "sable",
            [
                (s * 0.265, y + 0.071, z + 0.407),
                (0.818 * s, y - 0.143, z + 0.363),
                knee,
                (0.703 * s, y - 0.828, z + 0.296),
                (0.224 * s, y - 1.03, z + 0.241),
            ],
            0.326,
            end_radius=0.206,
            sides=19,
        )
        m.cushion("ochreFur", knee, (0.394, 0.311, 0.33), sides=18, loops=10)
        paw(m, -s * 0.302, y - 0.967, z + 0.04, 0.316, "ochreFur")
        m.cushion("stripe", (s * 0.914, y - 0.489, z + 0.439), (0.251, 0.267, 0.059), yaw=0.41 * s)
    m.cushion("sable", (0, y - 0.32, z + 0.68), (0.789, 0.573, 0.467), sides=26, loops=12)
    m.lathe(
        "ink",
        (0, y, z),
        [
            (0.743, 0.182),
            (0.824, 0.43),
            (0.656, 0.961),
            (0.619, 1.23),
            (0.887, 1.537),
            (0.921, 1.747),
            (0.837, 2.231),
            (0.59, 2.41),
            (0.374, 2.647),
        ],
        sides=31,
        oval=0.749,
        irregular=0.034,
    )
    for i in range(7):
        h = z + 1.171 + i * 0.134
        for j in range(11):
            a = (j - 5) * 0.212
            x = 0.929 * sin(a)
            d = y - 0.691 * cos(a)
            m.box("bronze" if i % 3 == 1 else "iron", (x, d, h), (0.187, 0.079, 0.219), a)
            m.cushion(
                "gold", (x + 0.061 * sin(a), d - 0.061 * cos(a), h - 0.024), (0.029, 0.031, 0.032), loops=4, sides=7
            )
    m.hoop("gold", (0, y, z + 1.021), 0.741, 0.063, oval=0.781, sides=32)
    m.cushion("bronze", (0, y - 0.546, z + 1.014), (0.261, 0.093, 0.157), loops=7, sides=21)
    m.cushion("vermillion", (0, y - 0.638, z + 1.024), (0.137, 0.048, 0.087), sides=17, loops=6)
    for s in (-1, 1):
        m.cushion("ochreFur", (s * 0.797, y + 0.013, z + 2.123), (0.444, 0.349, 0.423), sides=21, loops=12)
        m.pole("ochreFur", (s * 0.786, y, z + 2.24), (s * 1.254, y - 0.13, z + 1.514), 0.319, 0.281, 18)
        for i in range(4):
            m.cushion(
                "stripe", (s * 1.017, y - 0.226, z + 1.991 - 0.157 * i), (0.226, 0.097, 0.057), sides=17, loops=5
            )
        if s < 0:
            m.cable(
                "ochreFur",
                [(-1.223, y - 0.143, z + 1.551), (-1.199, y - 0.397, z + 1.163), (-1.08, y - 0.681, z + 0.913)],
                0.264,
                end_radius=0.237,
                sides=17,
            )
            paw(m, -1.047, y - 0.647, z + 0.703, 0.256, "ochreFur")
        for i in range(29):
            u = s * (0.104 + 0.029 * i)
            d = y - 0.517 + 0.271 * (i / 29) ** 2
            h = z + 2.371 + 0.13 * sin(i * 0.614)
            key = "ivoryFur" if i < 7 else "stripe" if i % 7 == 0 else "ochreFur"
            m.cable(
                key,
                [(u, d + 0.111, h + 0.191), (u, d - 0.053, h), (1.16 * u, d - 0.119, h - 0.274 - 0.124 * sin(i))],
                0.092,
                end_radius=0.0047,
                sides=6,
            )
    # Curved, broad-bladed dao set across the knees. Its flats are separate
    # from the reground edge, the fullered spine and the cord-wrapped hilt.
    d = y - 0.998
    h = z + 0.751
    m.pole("ebony", (-1.671, d, h), (-0.596, d, h), 0.067, 0.063, 13)
    for i in range(16):
        m.pole(
            "bronze" if i % 5 else "gold", (-1.633 + i * 0.063, d, h), (-1.608 + i * 0.063, d, h), 0.074, sides=11
        )
    m.pole("bronze", (-0.671, d, h), (-0.581, d, h), 0.237, sides=21)
    prev = None
    for x, r, b in (
        (-0.58, 0.126, 0),
        (-0.417, 0.136, 0),
        (1.01, 0.179, 0.017),
        (1.49, 0.187, 0.063),
        (1.819, 0.121, 0.197),
        (1.963, 0.011, 0.341),
    ):
        row = [
            m.point((x, d + v, h + b + a * r))
            for (a, v) in ((1, -0.043), (0.3, -0.051), (-1, 0), (0.3, 0.051), (1, 0.043))
        ]
        if prev:
            for i in range(5):
                m.face("silver" if i in (2, 3) else "blade", prev[i - 1], prev[i], row[i], row[i - 1])
        prev = row
    groom(m, 353, 0.067)
    m.build()
    neck = joint(
        "Mountain lord | watches the sky",
        (0, y, z + 2.417),
        [
            (0, REST, (0.421, 0, -0.211)),
            (1.819, REST, (0.337, 0, 0.231)),
            (2.631, REST, (-0.271, 0, -0.31)),
            (4.83, REST, (-0.591, 0, 0.133)),
            (7.19, REST, (0.273, 0, -0.184)),
            (9.0, REST, (0.229, 0, -0.26)),
        ],
    )
    at = (0, y - 0.043, z + 2.817)
    m = Model("Mountain lord | striped brow")
    skull(m)
    groom(m, 2804, 0.042, facial=True)
    rigid(m, at, 0, 1.747, neck)
    jaw = joint(
        "Mountain lord | reply",
        (0, y - 0.217, z + 2.61),
        [
            (0, REST, REST),
            (1.471, REST, (0.436, 0, 0)),
            (1.791, REST, (0.084, 0, 0)),
            (2.136, REST, (0.426, 0, 0)),
            (2.439, REST, REST),
            (4.1, REST, (0.49, 0, 0)),
            (5.467, REST, REST),
        ],
        parent=neck,
    )
    m = Model("Mountain lord | lower jaw")
    mandible(m, False)
    rigid(m, at, 0, 1.747, jaw)
    return (1.253, y - 0.131, z + 1.517)


def cast_javelin(y, z):
    pivot = mountain_lord(y, z)
    # An independent shaft departs the grip at the top of the shoulder arc.
    toss = [
        (0, REST, REST),
        (2.411, REST, REST),
        (3.347, REST, (-0.58, -0.191, 0)),
        (4.079, REST, (0.73, 0.084, 0)),
    ]
    arm = joint(
        "Mountain lord | cast",
        pivot,
        toss
        + [
            (4.349, REST, (1.171, 0.153, 0.041)),
            (5.493, REST, (-0.78, 0.119, 0)),
            (8.741, REST, (-0.836, -0.19, -0.247)),
        ],
    )
    point = (1.391, y - 0.936, z + 1.883)
    m = Model("Mountain lord | casting arm")
    m.cable("ochreFur", [pivot, (1.411, y - 0.521, z + 1.701), point], 0.271, end_radius=0.193, sides=17)
    for i in range(4):
        h = z + 1.724 + 0.103 * i
        m.cable(
            "ochreFur",
            [(1.243, y - 0.889, h), (1.221, y - 1.044, h), (1.367, y - 1.093, h), (1.469, y - 1.051, h)],
            0.067,
            end_radius=0.029,
        )
    m.cable(
        "ivoryFur",
        [(1.489, y - 0.854, z + 1.823), (1.507, y - 1.071, z + 1.911), (1.379, y - 1.13, z + 2.017)],
        0.064,
        end_radius=0.031,
    )
    groom(m, 1193, 0.054)
    bind(m.build(), arm)
    spear = joint(
        "Javelin | release",
        pivot,
        toss
        + [
            (4.481, (0.89, -6.747, 6.44), (0.78, 0.084, 0)),
            (5.651, (3.48, -38.376, 34.97), (0.831, 0.079, 0)),
            (6.81, (6.367, -68.941, 57.414), (0.957, 0.072, 0)),
            (9.0, (12.671, -126.0, 88.661), (1.37, 0.067, 0)),
        ],
    )
    m = Model("Javelin | eighteenth")
    throwing_spear(m, (point[0], point[1], z + 0.037), 11.89, 18)
    bind(m.build(), spear)
    tip = Vector((point[0], point[1], z + 0.037 + 11.89))
    impact = (
        Vector(pivot)
        + Vector((3.48, -38.376, 34.97))
        + Euler((0.831, 0.079, 0)).to_matrix() @ (tip - Vector(pivot))
    )
    broken_prow(impact)


def tiger_spire(p, rng):
    watershed(rng, base=-17, radii=(63, 117, 223), heights=(71, 151, 212), columns=279, rows=25)
    m = Model("Qinling | track along the foothills")
    valley(m, p, -57, 44, rng, rise=2.41, apron=6.831, floor="earth")
    track(m, p, -41, 1, apron=0.64, columns=4, span=0.746, bed="earth", keys=("old", "jet", "old", "grey"), rng=rng)
    fringe(m, p, -40, -4, rng, density=2.08, left=0.81, right=3.116)
    for s in (-1, 1):
        for i in range(16):
            y = -46.38 + 3.31 * i
            x = p.edge(y, s) + s * rng.uniform(2.36, 6.24)
            # The upward view over the plaza must clear the last two crowns.
            if s == 1 and y > -11:
                x += 8.91
            tree(m, (x, y, p.elevation(y) - 0.61), rng.uniform(7.677, 13.473), rng, species="pine", full=i % 4 == 1)
            boulder(m, "shale", (x, y, p.elevation(y) - 0.364), (1.717, 1.87, rng.uniform(0.831, 3.687)), rng)
        for j in range(14):
            y = rng.uniform(-46, 51)
            x = s * rng.uniform(22, 48)
            mesa(m, (x, y, rng.uniform(9, 34)), (rng.uniform(5, 11), rng.uniform(7, 16), 49.0), rng, resolution=21)
    for i in range(18):
        d = -31.31 + i * 0.981
        x = p.centre(d) + (-1 if i % 2 else 1) * 0.331
        h = p.elevation(d) + 0.009
        m.cushion("ink", (x, d, h), (0.17, 0.137, 0.008), loops=4, sides=17)
        for n in range(4):
            a = n - 1.5
            m.cushion(
                "ink",
                (x + 0.091 * a, d + 0.219 - 0.031 * a * a, h + 0.019),
                (0.039, 0.061, 0.012),
                loops=4,
                sides=11,
                yaw=-0.169 * a,
            )
    m.build()

    z = 3.76
    m = Model("Qinling | black eight-sided tower")
    m.box("jet", (0, 23.487, z - 1.77), (38.51, 44.98, 3.316))
    for i in range(17):
        for j in range(19):
            key = "midnight" if i in (5, 11) else "shale" if j % 3 else "jet"
            m.panel(key, ((i - 8) * 2.047, 2.11 + j * 2.23, z - 0.122), (2.036, 2.217, 0.241), spacing=0.51)
    octagon(m, 0, 38.767, z, 13.813, 8.437, 7, rng)
    for side in (-1, 1):
        for j in range(5):
            stone_lamp(m, side * 5.811, 2.973 + 2.67 * j, z, 1.127, lit=j % 2 == 0)
    m.build()
    for i in range(17):
        a = i * pi / 16
        x = (4.796 + 0.49 * sin(i * 1.935)) * cos(a)
        y = 21.479 + 3.187 * sin(a)
        m = Model(f"Planted javelin {i + 1:02d}")
        throwing_spear(m, (x, y, z - 0.037), rng.uniform(9.84, 12.71), i + 1)
        m.build()
    light("Qinling | fire", (0, 19.381, z + 4.713), 6.66, color=(1.34, 0.39, 0.073))
    clip(9, (0, 22, z + 4.416), 13.74, still=2.643)
    cast_javelin(22.358, z)
    young_cat("Cub | question", (-1.923, 19.639, z), 1.922, 0.673)
    young_cat("Cub | answering roar", (1.796, 19.759, z), -1.981, 0.567, call=True)
    report(-3.863, 19.373, z)


def beast(x, y, z, size, delay, rng, *, winged=False):
    """Hunters turn in from the outer ring, claws ahead of the shoulders."""
    m = Model("Yun | hound at the threshold")
    m.cushion("prey", (0, 0.021, 0.663), (0.297, 0.682, 0.283), loops=8, sides=14)
    m.cushion("prey", (0, -0.446, 0.741), (0.32, 0.361, 0.397), loops=7, sides=13)
    m.cushion("prey", (0, -0.713, 0.964), (0.247, 0.293, 0.236), loops=9, sides=14)
    m.cushion("spine", (0, -0.951, 0.891), (0.139, 0.271, 0.109), sides=11)
    m.cushion("prey", (0, -1.191, 0.941), (0.108, 0.051, 0.061), sides=11)
    for j in range(8):
        v = -0.47 + j * 0.136
        m.pole("spine", (0, v, 0.917), (0, v + 0.17, 1.203 - 0.016 * j), 0.073, 0.003, 5)
    for s in (-1, 1):
        m.cushion("nightEye", (s * 0.144, -0.931, 0.986), (0.068, 0.047, 0.031), sides=11, loops=5, yaw=s * 0.29)
        m.cable(
            "spine",
            [
                (s * 0.151, -0.847, 1.037),
                (s * 0.219, -0.697, 1.211),
                (s * 0.263, -0.536, 1.217),
                (s * 0.349, -0.431, 1.317),
            ],
            0.066,
            end_radius=0.004,
            sides=7,
        )
        m.cable(
            "prey",
            [
                (s * 0.217, -0.481, 0.819),
                (s * 0.269, -0.417, 0.563),
                (s * 0.247, -0.671, 0.236),
                (s * 0.238, -0.731, 0.09),
            ],
            0.124,
            end_radius=0.069,
        )
        m.cable(
            "prey",
            [
                (s * 0.18, 0.429, 0.717),
                (s * 0.221, 0.21, 0.446),
                (s * 0.219, 0.597, 0.274),
                (s * 0.236, 0.549, 0.116),
            ],
            0.161,
            end_radius=0.039,
        )
        for x_paw, forward in ((s * 0.238, -0.737), (s * 0.236, 0.549)):
            m.cushion("prey", (x_paw, forward, 0.086), (0.097, 0.157, 0.081), sides=9, loops=4)
            for i in range(3):
                u = x_paw + 0.056 * (i - 1)
                m.pole("spine", (u, forward - 0.081, 0.081), (u, forward - 0.193, 0.023), 0.018, 0.002, 4)
        if winged:
            root = (s * 0.207, -0.193, 0.897)
            apex = (s * 0.61, -0.109, 1.614)
            m.cable("spine", [root, apex, (s * 1.52, 0.157, 1.31)], 0.047, end_radius=0.013)
            prev = None
            for j in range(9):
                t = j / 8
                v = (s * (0.511 + t * 1.037), 0.569 - 0.169 * t, 0.816 + 0.308 * sin(t * 7.26))
                m.pole("prey", apex, v, 0.037, 0.011, 5)
                if prev is not None:
                    m.face("prey", m.point(prev), m.point(apex), m.point(v))
                prev = v
    m.cable(
        "prey",
        [(0, 0.539, 0.67), (0.15, 0.841, 0.973), (0.24, 1.026, 1.217), (0.11, 1.117, 1.437), (-0.11, 1.23, 1.534)],
        0.071,
        end_radius=0.011,
        sides=6,
    )
    phase = rng.random()
    m.chart = {i: (delay, phase) for i in range(len(m.points))}
    rigid(m, (x, y, z), gaze_at(x, y, (0, 18.56)), size)


def chain(m, first, last, dip):
    # Alternate the plane of interlocking oval links along a sagging curve.
    a, b = Vector(first), Vector(last)
    n = int((b - a).length / 0.291) + 1
    for i in range(n + 1):
        t = i / n
        o = a.lerp(b, t) - Vector((0, 0, dip * 4 * t * (1 - t)))
        axis = (b - a - Vector((0, 0, dip * 4 * (1.0 - 2 * t)))).normalized()
        cross = axis.cross(Vector((0, 0, 1))).normalized()
        if i % 2:
            cross = axis.cross(cross)
        m.cable(
            "iron" if i % 9 else "bronze",
            [o + 0.202 * cos(tau * j / 12) * axis + 0.101 * sin(tau * j / 12) * cross for j in range(12)],
            0.027,
            sides=5,
            closed=True,
        )


def cell_block(m, x, y, z, side):
    m.box("midnight", (x + 1.189 * side, y, z + 4.147), (1.617, 6.897, 9.781))
    for i in range(16):
        d = y - 3.12 + 0.414 * i
        m.pole("ink", (x, d, z), (x, d, z + 6.16), 0.062, sides=8)
        for height in (1.76, 3.198):
            m.hoop("bronze", (x, d, z + height), 0.077, 0.026, sides=9)
    for h in (0.0, 6.016, 7.311, 7.916):
        m.box("cinder", (x, y, z + h), (0.782, 6.841, 0.774 if h != 6.016 else 0.596))
    for h in (1.69, 3.127):
        m.box("ink", (x - 0.038 * side, y, z + h), (0.137, 6.863, 0.206))
    m.lathe(
        "obsidian",
        (x, y + 3.363, z),
        [
            (0.797, -0.341),
            (0.693, 0.428),
            (0.551, 0.709),
            (0.532, 6.134),
            (0.671, 6.318),
            (0.763, 7.351),
            (0.87, 7.45),
        ],
        sides=8,
    )
    m.lathe("bronze", (x - 0.426 * side, y + 3.363, z + 3.067), [(0.18, 0), (0.263, 0.517), (0.19, 0.73)], sides=8)
    m.cushion("redlamp", (x - 0.657 * side, y + 3.363, z + 3.967), (0.129, 0.123, 0.386))
    m.box("bronze", (x - 0.114 * side, y, z + 2.941), (0.113, 0.823, 0.674))
    m.rim("iron", (x - 0.266 * side, y, z + 2.681), 0.178, 0.034, angle=pi / 2, sides=15)


def demon_tower(p, rng):
    z = 1.31
    m = Model("Yun | lower landing")
    track(
        m, p, -43, -3, keys=("old", "coal", "jet", "coal"), span=0.683, columns=5, apron=0.449, bed="ink", rng=rng
    )
    m.box("midnight", (0, -5.369, -0.078), (45.21, 87.71, 2.61))
    for s in (-1, 1):
        last = None
        for j in range(24):
            d = -40.0 + 1.5381 * j
            x = p.edge(d, s) + s * 0.296
            h = p.elevation(d)
            m.pole("ink", (x, d, h - 0.27), (x, d, h + 1.079), 0.079, sides=7)
            m.cushion("bronze", (x, d, h + 1.066), (0.137, 0.137, 0.168))
            if last:
                for a in (0.477, 0.998):
                    delta = Vector((0, 0, a))
                    m.pole("ink", Vector(last) + delta, Vector((x, d, h)) + delta, 0.059)
            last = x, d, h
        for i in range(6):
            cell_block(m, s * 10.021, -41.0 + i * 6.782, z, s)
        for i in range(5):
            q = i * 6.801
            for h in (z, z + 7.594):
                cell_block(m, s * 15.274, 0.424 + q, h, s)
            if i % 2 == 0:
                chain(m, (s * 15.137, q + 1, 14.93), (s * 5.832, q - 4, 8.167), 1.657)
        for i in range(4):
            y = -36.431 + 6.569 * i
            x = p.edge(y, s) + s * 1.549
            h = p.elevation(y) + 1.984
            m.pole("cinder", (x, y, z), (x, y, 20.36), 0.574, sides=9)
            m.lathe(
                "bronze", (x, y, h - 1.266), [(0.614, 0), (0.593, 0.586), (0.651, 0.694), (0.649, 0.863)], sides=10
            )
            m.cushion("lamp", (x - s * 0.624, y, h), (0.121, 0.117, 0.439))
            if (i + s) < 2:
                light("Yun | descent", (x - s * 1.068, y, h), 5.611, color=(1.27, 0.28, 0.069))
    m.box("ink", (0, 34.8, 9.43), (36.76, 1.93, 24.46))
    for side in (-1, 1):
        m.box("midnight", (side * 17.671, -4, 11.246), (2.914, 83.147, 22.861))
        m.box("ink", (side * 10.347, -24, 14.51), (1.487, 41.073, 12.89))
        m.box("ink", (side * 13.741, -2, 11.4), (6.34, 1.433, 22.211))
    m.box("midnight", (0, -43, 10.81), (39.787, 1.151, 24.191))
    m.box("midnight", (0, -4, 20.47), (43.71, 81.98, 0.886))
    for i in range(11):
        m.box("ink", (0, -41 + 7 * i, 18.791), (32.941, 1.29, 2.86))
    # Tiled hall, converging rings of grooves under the besieged host.
    for j in range(18):
        for k in range(-7, 8):
            m.panel(
                "obsidian" if (j + k) % 5 else "jet",
                (k * 2.063, -1.973 + j * 2.037, z - 0.108),
                (2.056, 2.031, 0.215),
                spacing=0.506,
            )
    for r in (3.41, 3.63, 5.37, 7.263, 7.471):
        m.hoop("bronze" if r < 5 else "ink", (0, 20.176, z - 0.003), r, 0.023, sides=101)
    for i in range(17):
        x = (i - 8) * 1.767
        m.pole("ebony", (x, 30.731, z), (x, 30.731, 18.91), 0.446, 0.376, 9)
        for j in range(3):
            bottom = z + 1.21 + j * 5.79
            for side in (-1, 1):
                d = x + side * 0.429
                m.pole("cellLight", (d, 31.437, bottom), (d, 31.437, bottom + 3.711), 0.084, 0.147, 8)
            m.hoop("bronze", (x, 30.731, bottom), 0.461, 0.089, sides=13)
            m.hoop("bronze", (x, 30.731, bottom + 3.77), 0.461, 0.129, sides=13)
            m.box("cinder", (x, 30.644, bottom - 0.341), (1.783, 0.681, 0.583))
    ring_seal(m, (0, 30.04, 9.041), 5.437, key="cellLight", vertical=True, count=13)
    for s in (-1, 1):
        chain(m, (s * 13.734, 21, 15.4), (s * 0.163, 30.81, 6.016), 3.26)
        for x, y, h, power, color in (
            (8.093, 2.94, 5.161, 9.371, (0.803, 0.206, 0.044)),
            (6.14, 16.369, 4.369, 9.176, (0.967, 0.209, 0.046)),
            (2.893, 22.441, 6.461, 7.911, (0.394, 0.817, 1.941)),
        ):
            light("Yun | enclosure", (s * x, y, h), power, color=color)
    weather(m, "embers", ((-16, 16), (-22, 31), (1.71, 10.73)), 2119, 0.027, rng)
    m.build()

    light("Yun | reflected glow", (-2.13, 15.54, 5.967), 6.29, color=(0.613, 0.787, 1.346))
    clip(7.25, (0, 19, 3.51), 16.481, still=0.58)
    young_cat("Wu E | borrowed host", (0, 20.816, z), 0, 2.141, call=True, onyx=True)
    for s in (-1, 1):
        for j in range(12):
            y = 7.412 + 1.68 * j + rng.uniform(-0.397, 0.397)
            x = 5.04 + 1.49 * (j % 2) + rng.uniform(0.0, 0.836)
            beast(s * x, y, z, rng.uniform(0.849, 1.269), rng.uniform(1.363, 2.314), rng, winged=j % 4 == 2)
        # These attackers are beyond his reach. They must remain afterwards.
        for j in range(15):
            y = 1.34 + j * 1.914 + rng.uniform(-0.433, 0.398)
            x = rng.uniform(9.11, 11.898) if j >= 3 else 5.734 + j * 0.911
            beast(s * x, y, z, rng.uniform(1.113, 1.467), 99.0, rng, winged=j % 3 == 0)


def report(x, y, z):
    """Knees on the threshold. The messenger bends only after the strike."""
    xyz = (x, y, z)
    yaw = gaze_at(x, y, (0, 22.39))
    m = Model("Tiger guard | shins folded under the hips")
    for s in (-1, 1):
        m.cable(
            "sable",
            [
                (s * 0.147, 0.087, 0.469),
                (s * 0.167, -0.337, 0.213),
                (s * 0.213, -0.38, 0.134),
                (s * 0.207, 0.101, 0.118),
                (s * 0.162, 0.314, 0.106),
            ],
            0.139,
            end_radius=0.083,
            sides=11,
        )
        paw(m, s * 0.163, 0.327, 0, 0.131, "ochreFur")
        m.cushion("iron", (s * 0.214, -0.373, 0.176), (0.123, 0.144, 0.124), sides=13)
    m.cable(
        "ochreFur",
        [(0, 0.111, 0.354), (0.167, 0.647, 0.369), (0.529, 0.63, 0.146), (0.641, 0.93, 0.171)],
        0.086,
        end_radius=0.029,
    )
    rigid(m, xyz, yaw, 1.0)
    bow = joint(
        "Messenger | bow",
        (x, y, z + 0.414),
        [
            (0, REST, REST),
            (5.369, REST, REST),
            (6.844, REST, (-0.17, 0.277, 0)),
            (7.241, REST, (-0.204, 0.326, 0.031)),
            (8.67, REST, (-0.089, 0.121, 0.014)),
        ],
    )
    m = Model("Tiger guard | bronze scale coat")
    m.lathe(
        "ink",
        (0, 0, 0),
        [(0.334, 0.276), (0.283, 0.49), (0.227, 0.54), (0.314, 0.939), (0.259, 1.089), (0.159, 1.136)],
        oval=0.79,
        sides=22,
    )
    for j in range(4):
        for i in range(22):
            a = tau * i / 22
            w = 0.243 + 0.019 * j
            m.box(
                "bronze" if (i + j) % 5 else "iron",
                (w * sin(a), -0.819 * w * cos(a), 0.641 + 0.117 * j),
                (0.087, 0.047, 0.134),
                a,
            )
    for s in (-1, 1):
        m.cable(
            "ochreFur",
            [
                (s * 0.294, -0.011, 0.999),
                (s * 0.36, -0.147, 0.686),
                (s * 0.246, -0.407, 0.816),
                (s * 0.074, -0.476, 0.851),
            ],
            0.111,
            end_radius=0.079,
            sides=13,
        )
        m.cushion("bronze", (s * 0.317, 0, 1.043), (0.177, 0.189, 0.127), sides=15)
        paw(m, s * 0.077, -0.449, 0.788, 0.093, "ochreFur")
    rigid(m, xyz, yaw, 1.0, bow)
    look = joint(
        "Messenger | report",
        (x, y, z + 1.088),
        [
            (0, REST, REST),
            (5.517, REST, (0.064, -0.213, 0.23)),
            (6.77, REST, (-0.043, 0.219, 0.04)),
            (7.857, REST, (0.093, -0.162, 0.131)),
            (8.646, REST, (0.036, -0.241, -0.071)),
        ],
        parent=bow,
    )
    m = Model("Tiger guard | bowed head")
    skull(m)
    mandible(m, False)
    groom(m, 773, 0.031, facial=True)
    rigid(m, (x, y, z + 1.279), yaw, 0.746, look)


def broken_prow(target):
    """The two sheer strakes and stem separate as the spear reaches them."""
    from voyage import sail

    x, y, z = target
    impact = 136 / 24
    # Travel together through the impact. Once free, each half is in
    # world space. The stern's roll must not swing debris onto the path.
    approach = [
        (0, (17.2, -6.41, 2.6), (0.016, 0, 1.143)),
        (4.73, (3.13, -1.41, 0.611), (0.016, 0.03, 1.176)),
        (impact, REST, (0, 0, 1.193)),
    ]
    stern = joint(
        "Cloud barge | plunges",
        target,
        approach
        + [
            (6.013, (-1.23, 0.613, 0.417), (0.147, 0.292, 1.244)),
            (7.361, (-7.71, 3.213, -4.98), (-0.161, 0.634, 1.367)),
            (9.0, (-11.69, 5.921, -21.461), (-0.514, 0.857, 1.514)),
        ],
    )
    m = Model("Cloud barge | aft of the break")
    for s in (-1, 1):
        for i in range(26):
            t = i / 26
            d = y - 3.31 - 1.173 * i
            w = 3.91 + 1.76 * sin(pi * t) - 1.513 * t**6
            if s == 1:
                m.box("elm", (x, d, z + 2.817), (2 * w, 1.267, 0.367))
            for j in range(6):
                u = 0.217 + 0.151 * j
                m.box(
                    "bronze" if j == 4 else "cedar",
                    (x + s * w * u**0.54, d, z - 1.067 + 4.13 * u),
                    (0.623, 1.321, 0.831),
                )
            m.box("ink", (x + s * w, d, z + 3.74), (0.287, 1.184, 0.673))
            if i % 3 == 1:
                m.cushion("lamp", (x + s * (w + 0.094), d, z + 3.67), (0.271, 0.314, 0.372))
        sail(m, x + s * 2.941, y - 13.96, z + 3.013, s, 13.743, 7.119)
        sail(m, x + s * 2.341, y - 24.91, z + 3.013, s, 10.63, 4.821)
    m.box("ebony", (x, y - 17.017, z - 0.238), (3.447, 29.837, 2.793))
    bind(m.build(), stern)
    for s in (-1, 1):
        hinge = joint(
            f"Cloud barge | severed side {s:+}",
            target,
            approach
            + [
                (6.129, (-3.749 + s * 3.641, 0.471 + s * 2.341, 1.311), (-0.116, s * 0.541, 1.193 - s * 0.139)),
                (7.344, (-7.613 + s * 9.88, 2.071 + s * 7.411, -8.47), (-0.953, s * 1.363, 1.193 - s * 0.691)),
                (9.0, (-10.37 + s * 24.143, 5.31 + s * 12.737, -44.318), (-2.173, s * 3.216, 1.193 - s * 1.831)),
            ],
        )
        m = Model("Cloud barge | broken stem")
        for j in range(8):
            u = j / 7
            w = 2.017 + 1.98 * u
            m.cable(
                "gold" if j in (2, 7) else "elm",
                [
                    (x + s * w, y - 3.157, z - 0.741 + u * 4.219),
                    (x + s * 0.831 * w, y + 0.041, z - 0.674 + u * 4.317),
                    (x + s * 0.359 * w, y + 3.171, z + 0.377 + u * 4.991),
                    (x + s * 0.241, y + 5.319, z + 1.678 + u * 5.197),
                ],
                0.473,
                end_radius=0.349,
                sides=7,
            )
            m.box("cedar", (x + s * w * 0.417, y - 0.471, z - 0.614 + u * 4.419), (w * 0.847, 4.914, 0.534))
        m.pole("bronze", (x + s * 0.327, y + 4.63, z + 5.9), (x + s * 2.98, y + 7.134, z + 9.697), 0.369, 0.04, 7)
        bind(m.build(), hinge)
