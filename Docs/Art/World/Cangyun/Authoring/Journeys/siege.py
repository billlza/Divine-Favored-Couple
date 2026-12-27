"""The southern gate, the two-world encampment and the sea of karmic fire.

Positions are Blender metres (Z up). The huge aerial landmarks are staged
at an apparent distance, with independently moving foreground figures.
"""

from math import cos, sin, pi, tau

from mathutils import Quaternion, Vector

from company import attendant, gaze_at, support_hand
from craft import column, hall, lantern, roof, standard
from thermal import brazier
from random import Random
from felines import rigid, world
from geometry import Model, light, track, weather
from inspections import examine
from lettering import lettering
from movement import clip, joint, bind
from orders import rails
from stonework import ring_seal

REST = (0, 0, 0)


def hand_sword(name, centre, *, profile=(1.0, 1.0, 1.0)):
    """The blade, cutting edges, guard and grip share the hand's axis.
    The centre of the wrap is the centre measured from the flexed palm."""
    m = Model(name + " | sword")
    c = Vector(centre)

    def at(x, y, z):
        return c + Vector((x, y, z))

    m.pole("ink", at(0, 0, -0.154), at(0, 0, 0.143), 0.01445, sides=24)
    for j in range(-9, 9):
        z = j * 0.0157
        m.pole("iron", at(0, 0, z), at(0, 0, z + 0.0068), 0.01456, sides=24)
    m.lathe("gold", at(0, 0, -0.196), [(0.011, 0), (0.029, 0.021), (0.024, 0.037), (0.017, 0.046)], sides=23)
    m.cushion("jade", at(0, 0, -0.193), (0.011, 0.011, 0.014), sides=19)
    m.lathe("bronze", c, [(0.016, 0.112), (0.023, 0.122), (0.037, 0.141), (0.039, 0.161), (0.021, 0.176)], sides=18)
    for s in (-1, 1):
        path = [
            at(s * x, 0, z)
            for x, z in (
                (0.013, 0.152),
                (0.038, 0.157),
                (0.061, 0.139),
                (0.089, 0.122),
                (0.121, 0.119),
                (0.137, 0.132),
            )
        ]
        m.cable("gold", path, 0.016, end_radius=0.0061, sides=10)
        m.cable("silver", [u + Vector((0, -0.0076, -0.0047)) for u in path], 0.007, end_radius=0.0016, sides=7)
        m.cushion("jade", at(0.097 * s, 0, 0.119), (0.016, 0.016, 0.016))
        m.cushion("jade", at(0, 0.032 * s, 0.147), (0.016, 0.008, 0.021))
    last = None
    for h, w in (
        (0.161, 0.031),
        (0.183, 0.036),
        (0.268, 0.032),
        (0.419, 0.029),
        (0.793, 0.026),
        (1.081, 0.023),
        (1.197, 0.019),
        (1.304, 0.0011),
    ):
        row = []
        for x, y in (
            (1, 0),
            (0.71, 0.136),
            (0.17, 0.319),
            (-0.17, 0.319),
            (-0.71, 0.136),
            (-1, 0),
            (-0.71, -0.136),
            (-0.17, -0.319),
            (0.17, -0.319),
            (0.71, -0.136),
        ):
            width, depth, length = profile
            row.append(m.point(at(w * x * width, w * y * depth, .161 + (h - .161) * length)))
        if last:
            for j in range(10):
                key = "silver" if j in (0, 1, 5, 6) else "edge" if j in (3, 8) else "blade"
                m.face(key, last[j - 1], last[j], row[j], row[j - 1])
        else:
            m.face("blade", *reversed(row))
        last = row
    m.face("silver", *row)
    return m


def challenger(name, xyz, target, rng, lifts, *, coat="indigo", trim="brocade", height=1.792):
    """Lift about the elbow. Build the blade in the same local coordinates
    as the actor. No interpolation of a separate prop path is involved."""
    yaw = gaze_at(xyz[0], xyz[1], target)
    scale = height / 1.69
    elbow, _, _, centre = support_hand(1.101)
    axis = Vector((cos(yaw), sin(yaw), 0))
    keys = [(t, REST, Quaternion(axis, a).to_euler()) for t, a in lifts]
    raised = joint(name + " | forearm", world(xyz, yaw, scale, elbow), keys)
    neck = joint(
        name + " | follow the point",
        world(xyz, yaw, scale, (0, 0.016, 1.478)),
        [(t, REST, Quaternion(axis, 0.241 * (a - 0.781)).to_euler()) for t, a in lifts],
    )
    attendant(
        name,
        xyz,
        yaw,
        rng,
        role="porter",
        coat=coat,
        trim=trim,
        belt="ink",
        ranked=True,
        height=height,
        together=False,
        gesture="raise",
        wrists={1: raised},
        neck=neck,
    )
    rigid(hand_sword(name, centre), xyz, yaw, scale, raised)


def cloud_floor(m, distance, z):
    last = None
    for j in range(-47, 48):
        row = []
        for i in range(-46, 47):
            x, y = 4.131 * i, distance + 4.037 * j
            h = z + 1.67 * sin(x * 0.071 + y * 0.129) + 0.47 * sin(0.38 * y - 0.36 * x)
            row.append(m.point((x, y, h)))
        if last:
            m.band("cloudSea", last, row, smooth=True)
        last = row


def southern_gate(m, p, rng):
    """Paired rooflines frame the floating platform through the open bay."""
    d = -14.68
    z = p.elevation(d)
    for s in (-1, 1):
        for j in range(4):
            x = s * (6.04 + 8.791 * j)
            top = z + 15.71 - 1.713 * j
            for u in (-2.41, 2.41):
                column(m, x, d + u, z - 1.371, top - z + 1.371, 0.879, timber="lacquer", metal="gold", stone="pale")
                for i in range(5):
                    h = z + 1.37 + i * 1.81
                    m.hoop("bronze", (x, d + u, h), 0.878, 0.047, sides=33)
                for i in (-1, 1):
                    m.pole("lacquer", (x, d + u, top - 3.313), (x + 2.63 * i, d + u, top - 0.33), 0.214, sides=12)
            m.lathe(
                "stone",
                (x, d, z),
                [(0.716, -32), (1.816, -16), (1.139, -4.783), (2.811, -1.816), (2.413, 0.17)],
                sides=12,
            )
            m.box("quartz", (x, d, z - 0.621), (7.86, 9.143, 0.94))
            if j:
                m.box("ebony", (x - s * 4.34, d, top - 0.611), (9.42, 5.173, 1.447))
                roof(
                    m, (x - s * 4.34, d, top), 12.63, 9.274, 3.419, colour="celadon", frame="lacquer", accent="gold"
                )
                lantern(m, (x - s * 2.87, d - 2.741, top - 2.71), 2.25, shade="lamp")
        for y in (-24.346, -6.87, 5.247):
            x = p.edge(y, s) + s * 2.41
            standard(m, x, y, p.elevation(y), s, height=7.441, span=1.53)
    m.box("lacquer", (0, d, z + 14.01), (13.47, 6.37, 2.731))
    m.box("ink", (0, d - 3.292, z + 13.941), (9.271, 0.31, 2.704))
    m.box("bronze", (0, d - 3.24, z + 13.941), (9.487, 0.19, 2.912))
    lettering(m, "南天门", (0, d - 3.521, z + 13.941), 1.997, key="gold")
    roof(m, (0, d, z + 15.376), 21.24, 12.83, 4.137, colour="celadon", frame="lacquer", accent="gold")
    for j in range(-7, 8):
        m.box("bronze", (j * 0.9, d, z + 12.646), (0.213, 6.516, 0.486))
    from mountains import mesa
    from random import Random

    terrain = Random("Nine heavens | karst")
    for side in (-1, 1):
        for j in range(5):
            x = side * (22.783 + 16.34 * j)
            y = rng.uniform(22, 71)
            h = 12 + 16 * abs(sin(1.76 * j))
            mesa(m, (x, y, h - 0.143), (6.974, 7.283, 34.189), terrain, key="basalt", floating=True, resolution=39)
            for i in range(9):
                a = tau * i / 9
                mesa(
                    m,
                    (x + 5.12 * cos(a), y + 5.34 * sin(a), h - terrain.uniform(1.147, 5.13)),
                    (2.731, 2.91, terrain.uniform(11, 31)),
                    terrain,
                    key="shale",
                    floating=True,
                    resolution=13,
                )
            m.lathe(
                "jet",
                (x, y, h),
                [(2.941, -3.07), (5.112, -1.386), (5.741, -1.269), (5.71, -0.91), (5.017, -0.87), (5.073, 0)],
                sides=16,
            )
            m.hoop("bronze", (x, y, h - 0.391), 5.211, 0.093, sides=24)
            for level in range(rng.randint(2, 6)):
                a = h + level * 4.18
                w = 11.31 - 0.91 * level
                m.box("lacquer", (x, y, a + 1.119), (w * 0.53, w * 0.54, 2.38))
                for side_wall in range(4):
                    b = pi * 0.5 * side_wall
                    nx, ny = sin(b), -cos(b)
                    for s in (-2, -1, 0, 1, 2):
                        u = x + w * (0.272 * nx + 0.103 * s * cos(b))
                        v = y + w * (0.272 * ny + 0.103 * s * sin(b))
                        m.box(
                            "lamp" if terrain.random() < 0.36 else "ink",
                            (u, v, a + 1.327),
                            (0.475, 0.047, 1.017),
                            b,
                        )
                        m.box("ebony", (u + nx * 0.061, v + ny * 0.061, a + 1.327), (0.064, 0.067, 1.134), b)
                        m.box("bronze", (u + nx * 0.061, v + ny * 0.061, a + 1.486), (0.531, 0.093, 0.071), b)
                    for s in (-1, 1):
                        u = x + w * (0.294 * nx + 0.287 * s * cos(b))
                        v = y + w * (0.294 * ny + 0.287 * s * sin(b))
                        m.pole("ebony", (u, v, a - 0.572), (u, v, a + 2.42), 0.131, sides=6)
                roof(m, (x, y, a + 2.273), w, w * 0.89, 2.273, colour="celadon")


def scaffold(rng):
    """A multi-storey overhang hangs above the cloud floor. The hollow
    mouth behind the spouts is the origin of the shader's moving vapour."""
    z = 23.21
    d = 67.19
    m = Model("Nine heavens | execution platform")
    m.lathe(
        "cinnabar",
        (0, d, z),
        [
            (1.837, -34.71),
            (3.716, -28.11),
            (6.512, -25.78),
            (7.941, -17.13),
            (11.36, -12.19),
            (10.412, -10.79),
            (12.17, -9.38),
            (11.91, -7.578),
            (14.77, -5.681),
            (14.34, -3.98),
            (15.87, -2.713),
            (15.771, -0.383),
            (16.58, 0.11),
        ],
        sides=64,
    )
    for h, r in (
        (-24.07, 6.927),
        (-17.67, 7.97),
        (-12.14, 11.518),
        (-9.39, 12.36),
        (-5.641, 14.947),
        (-2.414, 16.06),
        (-0.24, 16.18),
    ):
        m.hoop("coal", (0, d, z + h), r, 0.47, sides=61)
        m.hoop("oath", (0, d, z + h + 0.216), r + 0.418, 0.036, sides=94)
    for i in range(32):
        a = tau * i / 32

        def pos(r, h, t=0):
            return (r * sin(a + t), d - r * cos(a + t), z + h)

        m.pole("cinder", pos(4.293, -28.07), pos(11.97, -12.141), 0.317, 0.617, sides=7)
        m.pole("cinnabar", pos(12.23, -10.34), pos(15.03, -4.47), 0.926, 0.71, sides=8)
        m.pole("oath", pos(13.041, -10.23), pos(15.771, -4.14), 0.076, 0.049, sides=6)
        m.pole("coal", pos(15.913, -3.27), pos(16.573, 0.17), 0.629, 0.37, sides=6)
        if i % 2 == 0:
            m.put(
                "coal",
                pos(13.9, -6.87),
                (sin(a), -cos(a), 0.097),
                [(1.17, 0), (0.867, 1.276), (1.339, 1.83), (1.319, 2.341)],
                sides=11,
            )
            m.pole("oath", pos(16.24, -6.65), pos(16.37, -6.64), 0.934, sides=12)
            for k in range(-2, 3):
                u = 0.021 * k
                rise = (0.87**2 - (16 * u) ** 2) ** 0.5
                m.pole("coal", pos(16.536, -6.65 - rise, u), pos(16.536, -6.65 + rise, u), 0.073, sides=6)
            m.pole("bronze", pos(16.517, -6.643, -0.059), pos(16.517, -6.643, 0.059), 0.083, sides=6)
            for k in range(9):
                b = tau * k / 9
                m.pole(
                    "bronze",
                    pos(16.115, -6.65 + 1.14 * sin(b), 0.068 * cos(b)),
                    pos(16.432, -6.65 + 1.14 * sin(b), 0.068 * cos(b)),
                    0.081,
                    sides=6,
                )
        m.pole("obsidian", pos(15.33, 0.13), pos(15.47, rng.uniform(1.317, 3.37)), 0.447, 0.211, sides=5)
        if i % 4 == 0 and i:
            m.pole("cinnabar", pos(12.627, 0.023), pos(12.747, 13.33), 0.903, 0.627, sides=9)
            m.pole("oath", pos(12.717, 13.33), pos(12.741, 15.17), 0.48, 0.026, sides=7)
            m.cable(
                "iron",
                [pos(12.741, 10.716 - 4.63 * sin(k * pi / 24), k * pi / 96) for k in range(25)],
                0.134,
                sides=6,
            )
    # A cut plaque hangs on the near cornice, integrated into the same tremor.
    m.box("coal", (0, d - 16.517, z - 1.643), (16.4, 1.241, 4.613))
    for h in (-3.78, 0.51):
        m.box("bronze", (0, d - 17.173, z + h), (16.371, 0.21, 0.181))
    lettering(m, "斩仙台", (0, d - 17.37, z - 1.649), 3.237, key="oath")
    for x in (-4.38, 4.38):
        column(m, x, d + 3.116, z, 18.357, 1.136, timber="cinnabar", metal="bronze", stone="coal")
    m.box("coal", (0, d + 3.116, z + 17.71), (12.39, 2.063, 1.747))
    for k in range(7):
        m.pole(
            "bronze",
            (-4.84 + k * 1.613, d + 3.13, z + 16.47),
            (-4.81 + k * 1.613, d + 3.13, z + 19.361),
            0.141,
            sides=7,
        )
    ring_seal(
        m, (0, d + 6.721, z + 10.767), 14.096, key="oath", count=29, vertical=True, broken=0.164, offset=4.071
    )
    # A blow at the instant the point comes up. Retain the closed rest pose.
    keys = [(0, REST, REST), (1.542, REST, REST)]
    for i in range(18):
        u = (1 - i / 18) ** 2
        keys.append(
            (
                1.709 + i / 7,
                (0.481 * u * sin(2.42 * i), 0.27 * cos(2.87 * i) * u, 0.697 * (-1) ** i * u),
                (0.0241 * u * cos(1.717 * i), 0.038 * u * sin(2.137 * i), 0.0212 * u * sin(2.87 * i)),
            )
        )
    keys.extend([(4.383, REST, REST), (8.25, REST, REST)])
    bind(m.build(), joint("Gallows | recoil", (0, d, z - 3.32), keys))


def execution_dais(p, rng):
    clip(8.25, (0, 43.63, 17.813), 61.72, still=2.14)
    m = Model("Southern gate | verge of the clouds")
    track(m, p, -46, 20.53, apron=1.719, columns=7, span=1.138, base=0.68, bed="grey", rng=rng)
    for s in (-1, 1):
        rails(m, p, -44, 12.823, s, apron=1.349, key="pale")
        for d in (-36.83, -26.41, -7.13, 4.91, 11.93):
            x = p.edge(d, s) + s * 1.084
            z = p.elevation(d)
            column(m, x, d, z - 1.429, 3.346, 0.267, timber="iron", metal="bronze", stone="stone")
            lantern(m, (x, d, z + 2.211), 1.161, shade="redlamp", illuminated=True)
    southern_gate(m, p, rng)
    cloud_floor(m, 43, -7.923)
    weather(m, "embers", ((-44, 44), (-33, 91), (-6, 43)), 3214, 0.067, rng)
    m.build()
    scaffold(rng)
    light("Execution | rim", (0, 48.7, 20.27), 51.3, color=(1.0, 0.057, 0.029), landmark=True)
    light("Execution | reflected", (-2.571, 19.73, 9.85), 1.73, color=(1.0, 0.183, 0.071))
    challenger(
        "Execution | Chen",
        (-2.641, 17.834, p.elevation(17.834)),
        (2.71, 62.0),
        rng,
        [
            (0, 1.527),
            (0.75, 1.473),
            (1.21, 1.289),
            (1.748, 0.247),
            (2.073, 0.293),
            (2.837, 0.253),
            (4.341, 0.302),
            (6.513, 0.418),
            (8.25, 0.479),
        ],
    )
    examine("answer", (-4.27, 14.723, 9.461), (-2.836, 19.293, 9.551), 46.94)
    examine("breath", (0.637, -1.53, 11.247), (0.171, 3.931, 11.79), 41.78)


# Apparent scale of the lotus beyond the parapet, not a distance in li.
LOTUS = Vector((0.0, 49.267, 11.93))
CYCLES = 12
END = 10.5


def open_lotus(layer, leaf, rng):
    """A cupped lamina. Keep UV along the midrib and down the fluted margins.
    The hinge is at the actual insertion, not at the rosette centre.
    """
    a = tau * (leaf + (0.5 if layer % 2 == 0 else 0)) / CYCLES - pi / 2
    radial = Vector((cos(a), sin(a), 0))
    side = Vector((-sin(a), cos(a), 0))
    origin = LOTUS + (4.11 - layer * 1.217) * radial + Vector((0, 0, -2.716 + 0.917 * layer))
    length = (21.271 - 4.967 * layer) * rng.uniform(0.957, 1.028)
    width = length * 0.197
    m = Model(f"Lotus | petal {layer}.{leaf:02d}")
    lean = rng.uniform(-0.058, 0.053)
    last = None
    edges = [[], []]
    for i in range(45):
        t = i / 44
        s = sin(pi * t)
        scale = width * (0.005 + 0.96 * (s**0.711) + 0.17 * (1 - t))
        row = []
        for j in range(25):
            v = j / 12 - 1
            fold = 0.217 * v * v + 0.019 * sin(17.61 * v + 1.021 * t) + 0.023 * cos(5.57 * t + 8.17 * v)
            curl = length * (-0.079 * sin(t * pi) + 0.064 * t**6) + scale * fold
            across = scale * v + lean * t * t * length
            point = origin + length * t * radial + across * side + Vector((0, 0, curl))
            row.append(m.mapped(point, t, 0.5 + 0.5 * v))
            if j in (0, 24):
                edges[j // 24].append(point)
        if last:
            m.band("scarletBud", last, row, smooth=True)
        last = row
    for edge in edges:
        m.cable("gilt", edge, 0.0291, end_radius=0.0106, sides=5)
    # Variation must fit inside the interval separating adjacent courses.
    onset = 2.47 + 0.37 * layer + 0.12 * (1 + sin(a)) + 0.083 * rng.random()
    closed = (0.813, 1.047, 1.314)[layer] + 0.041 * sin(3 * a)
    opened = (-0.063, 0.136, 0.367)[layer] + (0.296 + 0.126 * layer) * sin(a) + 0.039 * cos(5 * a + 0.317 * layer)
    times = [
        (0, closed),
        (onset, closed),
        (onset + 0.47, closed - 0.073),
        (onset + 1.541, opened - 0.039),
        (onset + 1.88, opened + 0.028),
        (onset + 2.49, opened),
        (8.13, opened + 0.011 * sin(3 * a)),
        (END, opened),
    ]
    turns = [(t, REST, Quaternion(-side, tilt).to_euler()) for t, tilt in times]
    bind(m.build(), joint(f"Lotus | hinge {layer}.{leaf:02d}", origin, turns))


def current(m, rng):
    """A flared skirt of masonry floating over the wave field. Increase
    sampling near the bridge where parallax is greatest."""
    last = None
    for j in range(-121, 122):
        row = []
        d = 16 + j * (0.579 + 0.000078 * j * j)
        for i in range(-101, 102):
            x = i * (0.647 + 0.000114 * i * i)
            h = -0.604 + 0.429 * sin(0.371 * x + 0.133 * d) + 0.197 * sin(0.48 * d - 0.21 * x)
            h += max(0, (abs(x) - 13) * 0.057) * (0.84 + 0.69 * sin(0.076 * x + 0.19 * d))
            row.append(m.point((x, d, h)))
        if last:
            m.band("karmaBed", last, row, smooth=True)
        last = row
    for i in range(154):
        a = tau * i / 154
        r = rng.uniform(21, 65)
        x = cos(a) * r
        y = LOTUS.y + sin(a) * r
        if y < 45 and abs(x) < 14:
            continue
        if i % 4 == 1:
            x = rng.choice((-1, 1)) * rng.uniform(9.961, 21.017)
            y = rng.uniform(-42, 22)
        h = rng.uniform(8.137, 48.83) if y > 35 else rng.uniform(4.713, 16.161)
        plume(m, (x, y), h, rng.uniform(0.117, 0.227) * h, rng)
    # Trails converging on the clouded orange horizon.
    for i in range(87):
        a = rng.uniform(0, tau)
        r = rng.uniform(47, 91)
        z = rng.uniform(8.7, 63.4)
        strand = []
        for j in range(21):
            t = j / 20
            b = a + 0.37 * t
            strand.append((r * cos(b), LOTUS.y + r * sin(b), z + 11.71 * t + 0.76 * sin(7.39 * t + a * 3)))
        m.cable("oath", strand, 0.079, end_radius=0.018, sides=4)


def plume(m, xy, height, width, rng):
    """Tapered whipping tongues over the blood sea, with separate flow seeds."""
    x, y = xy
    phase = rng.random() * tau
    for branch in range(4):
        angle = phase + branch * 2.39996
        reach = 0 if not branch else width * rng.uniform(0.179, 0.729)
        radius = width * (0.411 if not branch else 0.21)
        last = None
        stretch = height * (1 if not branch else rng.uniform(0.48, 0.947))
        for i in range(31):
            t = i / 30
            d = angle + 4.631 * t
            u = x + cos(d) * reach * (1 - t * 0.53) + 0.287 * width * sin(7 * t + phase)
            v = y + sin(d) * reach * (1 - t * 0.53) + 0.141 * width * cos(9 * t + phase)
            z = -2.361 + t * stretch
            r = radius * (1.011 - t) ** 0.71 * (0.821 + 0.179 * cos(t * 23 + angle))
            row = []
            for j in range(10):
                a = tau * j / 10
                p = (u + r * cos(a), v + 0.77 * r * sin(a), z)
                row.append(m.mapped(p, t, 1.0 - angle))
            if last:
                m.band("karmaSpire", last + last[:1], row + row[:1], smooth=True)
            last = row


def retreat(rng):
    # A floating opponent, visible at first above the folded bud.
    root = joint(
        "Minghe | retreat",
        LOTUS,
        [
            (0, (3.893, -23.21, 4.311), (-0.036, 0.026, -0.184)),
            (0.29, (3.894, -22.812, 5.519), (-0.123, 0.093, -0.119)),
            # Clear the full bud before crossing the front tips.
            (0.917, (3.31, -19.731, 16.641), (-0.083, 0.027, -0.062)),
            (1.617, (0.63, -3.617, 17.381), (0.13, -0.099, 0.126)),
            (2.341, (0, 0, 14.317), REST),
            (3.396, (0, 0, 13.741), REST),
            (4.44, (0, 0, 3.011), (0.04, 0.046, -0.11)),
            (5.03, (0, 0, 0.316), REST),
            (6.23, (0, 0, 0.913), REST),
            (8.04, (0, 0, 0.696), REST),
            (END, (0, 0, 0.876), REST),
        ],
    )
    pos = tuple(LOTUS)
    lift = joint(
        "Minghe | invocation",
        world(pos, 0.024, 4.703 / 1.69, (-0.265, -0.077, 1.101)),
        [
            (0, REST, REST),
            (2.79, REST, REST),
            (3.23, REST, (-0.793, 0.071, 0.176)),
            (4.38, REST, (-2.329, -0.047, 0.046)),
            (5.43, REST, (-2.019, 0.091, 0.091)),
            (END, REST, (-2.137, 0, 0.093)),
        ],
        parent=root,
    )
    for obj in attendant(
        "Minghe",
        pos,
        0.024,
        rng,
        role="porter",
        ranked=True,
        coat="plum",
        trim="gold",
        together=False,
        tint="pearl",
        height=4.703,
        wrists={-1: lift},
    ):
        if not obj.parent:
            bind(obj, root)
    disk = Model("Minghe | solar wheel")
    ring_seal(
        disk,
        (0, LOTUS.y + 1.613, LOTUS.z + 3.461),
        5.273,
        key="gilt",
        count=21,
        vertical=True,
        offset=0.083,
        broken=0.127,
    )
    for i in range(27):
        a = tau * i / 27
        disk.pole(
            "oath",
            (5.23 * cos(a), LOTUS.y + 1.617, LOTUS.z + 3.461 + 5.23 * sin(a)),
            (6.09 * cos(a), LOTUS.y + 1.617, LOTUS.z + 3.461 + 6.09 * sin(a)),
            0.081,
            0.029,
            sides=5,
        )
    bind(disk.build(), root)


def lotus_sea(p, rng):
    clip(END, (0, 41.79, 16.93), 41.72, still=6.72)
    m = Model("Lotus | sky causeway")
    track(
        m,
        p,
        -45,
        20.87,
        keys=("shingle", "pale", "quartz", "stone", "wet"),
        span=1.014,
        apron=1.637,
        base=0.61,
        columns=5,
        bed="coal",
        rng=rng,
    )
    sparks = Random("Lotus | censers")
    for s in (-1, 1):
        for y0, y1 in p.bands(-44, 20.871, 0.821):
            for offset, radius in ((0.17, 0.021), (0.29, 0.041), (0.413, 0.016)):

                def edge(t):
                    return (p.edge(t, s) + s * offset, t, p.elevation(t) - 0.003)

                m.pole("bronze", edge(y0), edge(y1), radius, sides=7)
        rails(m, p, -42, -10.16, s, apron=1.207, key="coal")
        for i in range(12):
            d = -38.173 + 4.771 * i
            z = p.elevation(d)
            x = p.edge(d, s) + s * 1.51
            m.pole("obsidian", (x, d, z - 3.197), (x, d, z + 0.11), 0.397, 0.317, sides=9)
            for h in (-1.11, -0.47, 0.006):
                m.pole("bronze", (x, d, z + h), (x, d, z + h + 0.086), 0.439, sides=13)
            if d < 9:
                m.lathe(
                    "coal", (x, d, z), [(0.366, 0.104), (0.196, 0.389), (0.356, 0.51), (0.317, 0.587)], sides=17
                )
                brazier(m, x, d, z + 0.516, sparks)
                m.hoop("bronze", (x, d, z + 0.604), 0.361, 0.044, sides=21)
                for k in range(10):
                    a = tau * k / 10.0
                    m.pole(
                        "gold",
                        (x + 0.334 * cos(a), d + 0.334 * sin(a), z + 0.61),
                        (x + 0.42 * cos(a), d + 0.42 * sin(a), z + 0.77),
                        0.0471,
                        0.006,
                        sides=7,
                    )
            # Remains of pavilions carried on the outer current.
            u = s * rng.uniform(17.173, 31.776)
            y = d + rng.uniform(-1.1, 1.1)
            h = rng.uniform(3.214, 13.417)
            column(m, u, y, -4, h + 4, 1.17, timber="cinnabar", metal="bronze", stone="coal")
            if i % 3 == 1:
                hall(m, (u, y, h), 6.71, 5.917, 3.617, gate=True, lit=True)
            else:
                # The carved capitals are visible long before the flames.
                m.hoop("gold", (u, y, h - 0.641), 1.137, 0.093, sides=27)
                m.lathe(
                    "coal", (u, y, h - 0.39), [(1.03, 0), (1.331, 0.319), (1.36, 0.54), (1.057, 0.557)], sides=23
                )
                for k in range(3):
                    m.box("bronze", (u, y, h + 0.2 + k * 0.09), (2.31 - 0.4 * k, 2.31 - 0.4 * k, 0.09))
    m.lathe(
        "plum", LOTUS, [(1.134, -4.124), (4.71, -2.941), (5.137, -1.637), (3.871, -0.017), (0.13, 0.021)], sides=93
    )
    for i in range(63):
        a = tau * i / 63
        h = rng.uniform(0.43, 1.391)
        pt = LOTUS + Vector((3.73 * cos(a), 3.73 * sin(a), -0.451))
        tip = pt + Vector((0.39 * cos(a), 0.39 * sin(a), h))
        m.pole("bronze", pt, tip, 0.0339, 0.017, sides=7)
        m.cushion("gilt", tip, (0.091, 0.081, 0.13), sides=10)
    m.build()
    tide = Model("Lotus | waves and rising flames")
    current(tide, rng)
    weather(tide, "embers", ((-38, 38), (-28, 64), (1.73, 47)), 6913, 0.049, rng)
    tide.build()
    retreat(rng)
    for i in range(3):
        for j in range(CYCLES):
            open_lotus(i, j, Random(f"Lotus | course {i}.{j}"))
    light("Lotus | breaking light", (0, 45.607, 20.491), 23.3, color=(1, 0.116, 0.039), landmark=True)
    for s in (-1, 1):
        for j, d in enumerate((-28.34, -9.637, 3.17, 18.491)):
            x = p.edge(d, s) + s * 2.31
            light(f"Lotus | cast {s}.{j}", (x, d, p.elevation(d) + 1.17), 2.213, color=(1, 0.235, 0.079))
    challenger(
        "Lotus | Chen",
        (3.067, 16.817, p.elevation(16.817)),
        (0, LOTUS.y),
        rng,
        [
            (0, 1.261),
            (1.31, 1.213),
            (2.43, 0.97),
            (3.136, 0.751),
            (4.023, 0.663),
            (4.73, 0.783),
            (5.637, 0.383),
            (6.136, 0.514),
            (8.31, 0.561),
            (END, 0.537),
        ],
    )
    examine("blaze", (-3.421, 2.791, 14.161), (-3.124, 6.783, 14.471), 39.63)
    examine("blade", (1.213, 15.167, 9.998), (2.931, 18.883, 10.663), 41.13)
