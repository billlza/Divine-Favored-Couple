"""Lingxi Valley at dawn and the sword gathering on the bank of Qingshui."""

from math import sin
import bpy

from afterglow import cascade
from company import attendant, gaze_at
from craft import hall, roof, stone_lamp, column
from forest_landing import pine_stand
from garden import tree, fringe, blades, flowers, valley
from geometry import Model, weather, light
from movement import bind, joint, clip
from mountains import watershed, mesa
from stonework import boulder, ring_seal
from travellers import approach

REST = (0, 0, 0)


def valley_floor(m, p, start, end, rng, *, apron=1.0, marks=()):
    """Follow every station and keep the two edges of the trail continuous."""
    prev = None
    for y in [a for a, b in p.bands(start, end, 0.541)] + [end]:
        a = p.edge(y, -1) - apron
        b = p.edge(y, 1) + apron
        row = []
        for j in range(23):
            u = j / 22
            x = a + (b - a) * u
            detail = sin(2.61 * x - 0.583 * y) * 0.007 + rng.uniform(-0.007, 0.007)
            for mark in marks:
                # A flat footprint anchored in the gravel, with the same
                # continuous elevation outside the two standing places.
                distance = (x - mark.x)**2 + (y - mark.y)**2
                detail *= max(0, min(1, distance - 1.08))
            row.append(m.point((x, y, p.elevation(y) + detail)))
        if prev:
            m.band("earth", prev, row, smooth=True)
        prev = row


def descending(p, rng):
    """Yue walks along the right shoulder. Her glance anticipates the impact."""
    x, y = 4.321, -27.14
    start = (x, y, p.elevation(y))
    end = (5.547, -20.041, p.elevation(-20.041))
    body, feet, yaw = approach("Yue Qianchi", start, end, 0.167, 5.625, 13, ground=lambda _, d: p.elevation(d))
    neck = joint(
        "Yue | glance at the path",
        (x, y, start[2] + 1.438),
        [
            (0, REST, (0, 0, 0.117)),
            (1.316, REST, (0.071, 0, 0.498)),
            (3.17, REST, (0.076, 0.014, 0.184)),
            (4.41, REST, (0, 0.017, -0.051)),
            (5.627, REST, (-0.161, -0.027, 0.25)),
            (6.621, REST, (-0.14, -0.017, 0.19)),
            (7.713, REST, (-0.237, -0.013, 0.443)),
            (9.11, REST, (-0.107, 0, 0.37)),
            (12.5, REST, (-0.081, 0, 0.267)),
        ],
        parent=body,
    )
    for item in attendant(
        "Yue Qianchi",
        start,
        yaw,
        rng,
        coat="whiteCloth",
        trim="mulberry",
        belt="indigo",
        height=1.688,
        role="dyer",
        weapon=True,
        neck=neck,
        feet=feet,
        together=False,
    ):
        if not item.parent:
            bind(item, body)


def illusion(x, y, z, rng):
    """The object in the gate is seen here as a lozenge against the dawn."""
    center = (x, y, z)
    mount = Model("Valley | stone throat and sun gate")
    for s in (-1, 1):
        column(mount, x + s * 5.21, y, 2.06, 10.846, radius=0.48, timber="lacquer", metal="bronze")
        column(mount, x + s * 4.16, y - 1.938, 2.398, 8.471, radius=0.311)
        for off in (-1, 1):
            mount.pole(
                "bronze",
                (x + s * 4.16, y - 1.938, 9.789 + off * 0.061),
                (x + s * 5.21, y, 11.1 + off * 0.061),
                0.059,
            )
        for j in range(5):
            t = j / 4
            h = 10.37 - 3.88 * t
            xx = x + s * (7.1 + 4.29 * t)
            boulder(mount, "shale", (xx, y, 2.16), (1.69, 2.13, h), rng, sides=14)
        light("Hidden glyph", (x + s * 3.36, y - 1.47, 5.71), 2.61, color=(0.124, 1, 0.897))
    for i in range(3):
        key = ("jade", "gold", "silverline")[i]
        circle = Model(f"Valley | seal {i + 1}")
        ring_seal(circle, center, 4.647 - 0.832 * i, key=key, count=17 - i * 3, vertical=True, offset=0.17 * i)
        s = 1 if i % 2 == 0 else -1
        turn = joint(
            f"Valley | counterturn {i}",
            center,
            [
                (0, REST, REST),
                (6, REST, (0, 0.113 * s, 0)),
                (6.872, REST, (0, 0.457 * s, 0)),
                (7.931, REST, (0, 1.737 * s, 0)),
                (8.124, REST, (0, 1.931 * s, 0)),
                (8.498, REST, (0, 1.741 * s, 0)),
                (9.338, REST, (0, 1.863 * s, 0)),
                (12.5, REST, (0, 1.997 * s, 0)),
            ],
        )
        bind(circle.build(), turn)
    roof(mount, (x, y, 12.676), 13.58, 4.726, 1.874, frame="lacquer")
    mount.build()

    hull = Model("Gate | dark rhombus against the morning light")
    rows = []
    for dz, w, l in (
        (-1.279, 0.361, 1.693),
        (-0.37, 2.29, 4.1),
        (0, 2.681, 5.01),
        (0.36, 2.419, 4.314),
        (0.916, 0.373, 1.87),
    ):
        row = [hull.point((x + u, y + v, z + dz)) for u, v in ((-w, 0), (0, -l), (w, 0), (0, l))]
        if rows:
            hull.join("bronze" if abs(dz) < 0.4 else "jade", rows[-1], row)
        rows.append(row)
    hull.face("jade", *reversed(rows[0]))
    hull.face("lacquer", *rows[-1])
    for s in (-1, 1):
        hull.cable("edge", [(x, y - 5.01, z), (x + s * 2.681, y, z), (x, y + 5.01, z)], 0.077)
        hull.cable(
            "gold",
            [
                (x + s * 0.041, y - 4.722, z + 0.164),
                (x + s * 2.51, y, z + 0.229),
                (x + s * 0.071, y + 4.31, z + 0.275),
            ],
            0.051,
        )
    pivot = joint(
        "Gate | arrested by the formation",
        center,
        [
            (0, (9.31, -49, 22), (0.21, 0.166, -0.131)),
            (6.17, (9.31, -49, 22), (0.21, 0.166, -0.131)),
            (7.27, (4.17, -19, 7.1), (-0.17, 0.211, -0.13)),
            (7.858, (0.57, -1.633, 0.571), (-0.137, 0.048, -0.06)),
            (8.042, (0, 0.391, -0.29), (-0.142, -0.146, 0.053)),
            (8.379, (-0.173, -0.344, 0.084), (-0.179, 0.087, 0.03)),
            (8.857, (0, 0, 0.011), (-0.16, -0.041, 0.007)),
            (10.173, REST, (-0.127, -0.02, -0.03)),
            (12.5, REST, (-0.139, -0.029, -0.034)),
        ],
    )
    bind(hull.build(), pivot)


def medicine_beds(m, rng, *, attended=True):
    for s in (-1, 1):
        for j in range(3):
            x = s * (4.271 + j * 2.927)
            for k in range(4):
                y = 11.49 + k * 6.311
                z = 2.012
                m.panel("earth", (x, y, z), (1.91, 4.791, 0.402), spacing=0.437)
                for side in (-1, 1):
                    m.box("bark", (x + side * 0.969, y, z + 0.113), (0.113, 4.881, 0.31))
                    m.box("elm", (x, y + side * 2.41, z + 0.113), (1.953, 0.157, 0.32))
                # Rows of different plants with narrow feeder ditches.
                for rank in (-1, 0, 1):
                    for i in range(8):
                        pos = (x + rank * 0.526 + rng.uniform(-0.091, 0.091), y + i * 0.576 - 1.96, z + 0.191)
                        blades(
                            m,
                            pos,
                            rng.uniform(0.361, 0.734),
                            rng,
                            stems=7,
                            keys=("reed", "spruce", "willow") if j != 2 else ("bud", "willow", "autumn"),
                        )
                        if i % 3 == 1 and j < 2:
                            flowers(m, pos, rng, heads=3)
            m.box("stone", (x + s * 1.416, 21.1, 1.803), (0.521, 26.67, 0.417))
            m.box("pond", (x + s * 1.416, 21.1, 2.023), (0.487, 26.54, 0.101))
        if not attended:
            continue
        for j in range(4):
            x = s * (5.721 + 2.879 * (j % 2))
            y = 10.16 + j * 5.731
            attendant(
                "Herbalist",
                (x, y, 2.08),
                gaze_at(x, y, (x - s * 1.14, y + 0.276)),
                rng,
                coat="teal",
                trim="hemp",
                role="dyer",
                height=1.657,
                together=True,
            )
    if not attended:
        return
    for j in range(4):
        x = -5.612 + j * 1.219
        y = 41.047
        m.cushion("hemp", (x, y, 2.047), (0.639, 0.439, 0.112))
        attendant(
            "Dawn meditation",
            (x, y, 2.141),
            0.04,
            rng,
            coat="hemp",
            trim="indigo",
            height=1.644,
            role="dyer",
            together=True,
            seated=True,
        )


def headwater(m, rng):
    """Layered ledges and rills carry the small high room above the plunge pool."""
    import math

    center = 7.72
    # A continuous face keeps sky from showing through gaps in the scree.
    last = None
    for j in range(46):
        z = 0.346 + j * 0.483
        row = []
        for i in range(65):
            x = center + (i - 32) * 0.388
            core = max(0.0, 1.0 - abs(x - center) / 4.77)
            offset = (1 - core) * (1.271 * math.sin(x * 0.857 + 0.226 * z) + 0.446 * math.cos(2.13 * x - 0.496 * z))
            front = 49.941 + offset - 1.774 * (1 - j / 45) + rng.uniform(-0.091, 0.091)
            row.append(m.point((x, front, z)))
        if last:
            m.band("shale", last, row, smooth=True)
        last = row
    for side in (-1, 1):
        for k in range(9):
            z = 2.13 + k * 2.47
            shoulder = center + side * (5.21 + 0.674 * math.sin(k * 1.89))
            for j in range(4):
                x = shoulder + side * j * 1.913
                y = 47.671 + 0.487 * j + rng.uniform(-0.836, 0.966) + 0.051 * z
                h = rng.uniform(1.214, 2.436)
                boulder(
                    m,
                    "rock" if (j + k) % 3 else "shale",
                    (x, y, z),
                    (2.183, 1.839, h),
                    rng,
                    sides=13,
                    fracture=0.144,
                )
                if (j + 2 * k) % 4 == 0:
                    boulder(m, "moss", (x, y - 0.337, z + 0.537 * h), (1.684, 1.623, 0.463), rng, sides=11)
                    pine_stand(m, (x, y - 0.783, z + 0.446 * h), rng.uniform(2.113, 4.037), rng, 2)
                    blades(m, (x - 0.379, y - 1.017, z + 0.437 * h), 0.923, rng, stems=11)
        for i in range(26):
            x = center + side * rng.uniform(4.21, 9.61)
            y = rng.uniform(40.163, 46.41)
            boulder(m, "moss" if i % 2 else "wet", (x, y, 1.663), (1.063, 1.421, rng.uniform(0.573, 1.439)), rng)
    m.box("shale", (center, 56.714, 11.375), (15.317, 13.57, 20.97))
    m.box("moss", (center, 56.71, 21.911), (16.51, 14.197, 0.427))
    hall(m, (7.17, 55.317, 22.117), 12.81, 9.71, 5.633, timber="lacquer")
    for side in (-1, 1):
        tree(m, (center + side * 7.691, 51.242, 21.936), 5.174, rng, species="pine")
        stone_lamp(m, center + side * 4.16, 50.141, 22.093, 1.143)
    # Different lips give the streams distinct widths and initial velocities.
    m.box("pond", (center, 49.941, 21.99), (5.619, 2.116, 0.34))
    for x, y, w in ((6.287, 49.013, 2.331), (8.376, 48.92, 1.383), (10.261, 49.17, 0.653)):
        cascade(m, (x, y, 22.12), w, 20.263, rng)
    m.box("pond", (center, 44.88, 1.923), (13.41, 9.26, 0.527))
    for i in range(162):
        x = rng.uniform(4.376, 11.239)
        y = 44.447 + rng.uniform(-1.071, 1.363)
        scale = rng.uniform(0.096, 0.491)
        m.cushion("poolSpray", (x, y, 2.173), (0.573 * scale, scale, 0.816 * scale), loops=4, sides=7)
    for s in (-1, 1):
        for j in range(9):
            a = rng.uniform(0, math.tau)
            x = center + s * 2.373 + math.cos(a) * 1.31
            y = 43.314 + math.sin(a) * 0.941
            m.hoop("poolSpray", (x, y, 2.193), rng.uniform(0.193, 0.716), 0.011, sides=19, oval=0.71)


def lingxi(p, rng):
    from inspections import examine

    clip(12.5, (0.12, -11.1, 8.746), 24.16, still=8.967)
    bpy.context.scene["mist_bank"] = [-13.96, 2.93, 3.26, 0.071]
    watershed(rng, base=-7.3, heights=(56.3, 108.21, 156.31), radii=(86.4, 147.67, 247.13))
    descending(p, rng)
    illusion(-1.29, 0.461, 9.049, rng)
    m = Model("Lingxi | the long descent")
    valley_floor(m, p, -64, 61, rng, apron=2.1)
    valley(m, p, -64, 69, rng, apron=8.61, rise=9.1, width=54)
    m.panel("fern", (0, 26.16, 1.873), (28.84, 36.31, 0.386), spacing=1.317)
    for s in (-1, 1):
        for j in range(13):
            y = -49 + j * 4.033
            x = p.edge(y, s) + s * rng.uniform(4.17, 8.47)
            z = p.elevation(y)
            boulder(m, "moss", (x, y, z - 0.77), (1.76, 2.77, 1.636), rng)
            tree(
                m,
                (x, y, z - 0.716),
                rng.uniform(5.84, 10.38),
                rng,
                species=rng.choice(("pine", "maple", "pine")),
                full=j % 4 == 0,
            )
            if j in (2, 5, 8):
                stone_lamp(m, p.edge(y, s) + s * 0.976, y, z - 0.047, 0.747)
        for j in range(11):
            y = rng.uniform(-39.7, 51)
            x = s * rng.uniform(15.67, 26.31)
            pine_stand(m, (x, y, p.elevation(y) - 1.673), rng.uniform(6.462, 12.14), rng, 2)
        for j in range(3):
            hall(m, (s * 17.67, 11.26 + j * 13.741, 2.069), 9.17, 7.369, 4.611, timber="elm")
    fringe(m, p, -45, -1.48, rng, left=0.136, right=0.879, density=2.327)
    fringe(m, p, 2, 38, rng, left=0.373, right=0.96, density=2.74)
    for i in range(14):
        x = 5.61 + (i % 2) * rng.uniform(-5.7, 8.4)
        y = rng.uniform(66, 79)
        mesa(m, (x, y, rng.uniform(17, 25)), (8, 9, 37), rng, key="shale", resolution=27)
    # Yun Suxin's room looks down over a real waterfall and the medicine plots.
    headwater(m, rng)
    hall(m, (-9.873, 51.27, 2.146), 15.31, 9.367, 6.817, gate=True)
    medicine_beds(m, rng)
    weather(m, "petals", ((-12, 12), (-29, 49), (2.74, 15.13)), 641, 0.102, rng)
    m.build()
    examine("plants", (2.836, 20.633, 3.681), (4.273, 23.06, 2.191), 38)
    examine("falls", (-1.861, 25.4, 6.731), (0.01, 30.3, 7.916), 64.1)


def salute(name, xyz, yaw, rng, when, coat, trim, *, weapon=True, portrait=None, fitted=False):
    """Clasp, incline at the waist, look up and only then lower the hands."""
    from math import cos
    from mathutils import Quaternion

    x, y, z = xyz
    across = (cos(yaw), sin(yaw), 0.0)

    def bend(f):
        return tuple(Quaternion(across, f).to_euler())

    def keys(timing):
        return [(0, REST, REST)] + [(when + dt, REST, bend(angle)) for dt, angle in timing]

    torso = joint(
        name + " | bow",
        (x, y, z + 0.984),
        keys(
            (
                (0, 0),
                (0.37, -0.021),
                (0.91, 0.273),
                (1.141, 0.351),
                (1.41, 0.333),
                (1.96, 0.084),
                (2.4, -0.031),
                (2.83, 0),
            )
        ),
    )
    neck = joint(
        name + " | return gaze",
        (x, y, z + 1.423),
        keys(
            (
                (0, 0.033),
                (0.33, 0.091),
                (0.71, 0.136),
                (1.16, 0.093),
                (1.487, -0.021),
                (1.9, -0.047),
                (2.394, -0.016),
                (2.81, 0.044),
                (3.1, 0.027),
            )
        ),
        parent=torso,
    )
    if portrait:
        # Simple heads inherit the attendant's baked yaw. A workshop head
        # follows a neck in world space, so give it that same facing once.
        neck = joint(
            name + " | portrait yaw", (x, y, z + 1.423),
            [(t, REST, (0, 0, yaw)) for t in (0, when + 3.1)], parent=neck,
        )
    # One rigid frame for both cuffs keeps the palms together during the bow.
    pivot = (x + 0.077 * sin(yaw), y - 0.077 * cos(yaw), z + 1.101)
    forearm = joint(
        name + " | joined hands",
        pivot,
        keys(
            (
                (0, 0.267),
                (0.41, -0.261),
                (0.837, -0.481),
                (1.23, -0.509),
                (1.47, -0.454),
                (2, -0.277),
                (2.59, 0.207),
                (2.81, 0.263),
            )
        ),
        parent=torso,
    )
    attendant(
        name,
        xyz,
        yaw,
        rng,
        role="porter",
        coat=coat,
        trim=trim,
        height=1.69,
        weapon=weapon,
        portrait=portrait,
        together=True,
        waist=torso,
        gesture="thanks" if fitted else "salute",
        brocade=fitted,
        neck=neck,
        wrists={-1: forearm, 1: forearm},
    )


def gathering(m, p, rng):
    from stonework import blade

    z = p.elevation(20)
    at = (-1.231, 24.089, z)
    other = (1.363, 24.289, z)
    salute("Mu Congyu", at, 1.337, rng, 0.377, "whiteCloth", "teal")
    salute("Lin Dong", other, -1.246, rng, 2.541, "indigo", "linen")
    for s in (-1, 1):
        for j in range(7):
            x = s * (3.26 + rng.uniform(0, 0.297) + 0.313 * sin(0.717 * j))
            y = 11.11 + j * 2.206 + rng.uniform(-0.227, 0.227)
            attendant(
                "Gathering | guest",
                (x, y, z),
                gaze_at(x, y, (0.17, 24.21)),
                rng,
                coat=rng.choice(("linen", "hemp", "teal", "brocade", "ink")),
                trim="hemp" if j % 2 else "bronze",
                weapon=True,
                role="dyer" if j % 3 == 1 else "porter",
                height=rng.uniform(1.61, 1.83),
            )
        for j in range(4):
            x = s * (3.683 + rng.uniform(-0.21, 0.617))
            y = 6.343 - 2.119 * j
            m.pole("elm", (x, y - 0.146, z - 0.097), (x, y - 0.146, z + 0.96), 0.064, sides=7)
            m.pole("elm", (x, y - 0.441, z + 0.793), (x, y + 0.331, z + 0.793), 0.034, sides=7)
            blade(
                m,
                (x - s * 0.263, y - 0.34, z + 1.289),
                (0.187 * s, -0.013, -0.991),
                guard="bronze" if j % 2 else "jade",
            )
            blade(m, (x + s * 0.223, y + 0.211, z + 1.131), (-0.119 * s, 0.04, -0.997), guard="bronze")


def clear_pool(p, rng):
    from math import cos, tau
    from voyage import field
    from inspections import examine

    clip(6.75, (0, 24.21, 2.383), 4.87, still=1.5417)
    watershed(rng, base=-10.78, radii=(93.7, 176.34, 283.5), heights=(37.8, 88.7, 157.4), window=0.063)
    shore = Model("Qingshui | summer islet")
    field(shore, "pond", 147, 137, 104, 115, 0.671)
    valley_floor(shore, p, -51, 26.37, rng, apron=1.113)
    valley(shore, p, -54, -13, rng, gully=False, width=27, rise=7.47, apron=1.1)
    # A strip of bank pitches down into the water at both sides.
    for side in (-1, 1):
        last = None
        for lo, high in p.bands(-32, 27.41, 0.618):
            for y in [lo, high] if last is None else [high]:
                x = p.edge(y, side)
                h = p.elevation(y)
                extent = 4.947 + 0.311 * sin(y * 0.441) + 0.273 * cos(y * 0.753)
                row = []
                for j in range(13):
                    t = j / 12
                    lip = max(0.0, (t - 0.66) / 0.34)
                    a = x + side * (t * extent + 0.053)
                    b = y + 0.076 * sin(7 * t + y) * t
                    depth = lip * lip * (h - 0.19)
                    row.append(shore.point((a, b, h - 0.043 + lip * rng.uniform(-0.153, 0.137) - depth)))
                if last:
                    shore.band("fern", *((row, last) if side < 0 else (last, row)), smooth=True)
                last = row
        for j in range(8):
            y = -37 + j * 3.931
            x = p.edge(y, side) + side * rng.uniform(3.86, 6.38)
            tree(
                shore,
                (x, y, p.elevation(y) - 0.59),
                rng.uniform(5.04, 9.56),
                rng,
                species=("pine", "willow", "pine")[j % 3],
                full=j % 3 == 1,
            )
        fringe(shore, p, -39, -14, rng, left=0.37, right=4.72, density=0.78)
        for j in range(124):
            y = rng.uniform(-18, 26)
            x = p.edge(y, side) + side * rng.uniform(3.51, 6.037)
            boulder(
                shore,
                ("wet", "shale", "moss")[j % 3],
                (x, y, 0.781),
                (rng.uniform(0.51, 1.19), 0.684, 0.769),
                rng,
                sides=7,
            )
            blades(shore, (x, y, 0.951), rng.uniform(0.57, 1.183), rng, stems=8)
        for j in range(9):
            y = rng.uniform(1, 25)
            x = side * rng.uniform(7.53, 12.63)
            for k in range(7):
                a = 2.4 * k
                u = x + 0.226 * cos(a) * k**0.57
                v = y + 0.194 * sin(a) * k**0.57
                shore.cushion("willow", (u, v, 0.702), (0.136, 0.169, 0.014), loops=4, sides=9, yaw=a)
            # A small opening flower near the ripples.
            for k in range(14):
                a = tau * k / 14
                shore.cushion(
                    "lotus",
                    (x + 0.064 * cos(a), y + 0.064 * sin(a), 0.794),
                    (0.113, 0.033, 0.061),
                    loops=5,
                    sides=8,
                    yaw=a,
                )
            shore.cushion("pollen", (x, y, 0.823), (0.067, 0.061, 0.058))
    # The end of the path is a weathered platform rather than a permanent hall.
    shore.panel("shale", (0, 13.446, 1.237), (8.91, 24.976, 0.341), spacing=0.277)
    for j in range(53):
        x = (j % 9 - 4) * 1.1
        y = 25.841 + rng.uniform(-0.367, 1.861)
        boulder(shore, "shale" if j % 2 else "wet", (x, y, 0.713), (1.037, 0.938, 0.606), rng)
    for j in range(47):
        a = tau * j / 47
        x = 62.21 * cos(a)
        y = 19.83 + (88.51 if sin(a) < 0 else 55.41) * sin(a)
        height = rng.uniform(2.413, 12.341)
        mesa(shore, (x, y, height), (11.67, 14.337, 23.04), rng, resolution=21)
        pine_stand(shore, (x, y, height - 0.731), rng.uniform(4.29, 9.6), rng, 3)
    for j in range(4):
        x = 6.77 + 1.716 * j
        y = 38.19 + 3.61 * j
        boulder(shore, "rock", (x, y, 0.271), (2.744, 3.387, 1.679), rng, sides=9)
    tree(shore, (7.916, 39.917, 1.611), 7.716, rng, species="pine", fine=True)
    # Irregular banks break up the reflected horizon behind the two men.
    for i in range(19):
        x = -17.351 + 0.893 * i
        y = 41.31 + 1.931 * sin(i * 1.317)
        h = rng.uniform(1.18, 2.76)
        boulder(shore, "shale" if i % 3 else "wet", (x, y, 0.191), (2.241, 2.741, h), rng, sides=11)
        if i % 4 == 1:
            tree(
                shore,
                (x, y, 0.371 * h),
                rng.uniform(4.07, 7.96),
                rng,
                species="willow" if i % 2 else "pine",
                full=False,
            )
        blades(shore, (x, y - 1.674, 0.586), 1.13, rng)
    shore.build()
    company = Model("Lakeside | unfastened scabbards")
    gathering(company, p, rng)
    weather(company, "petals", ((-7.741, 7.741), (-7.13, 33.17), (1.817, 12.37)), 293, 0.054, rng)
    company.build()
    examine("bow", (-0.419, 21.331, 2.914), (-1.168, 24.035, 2.541), 39.3)
