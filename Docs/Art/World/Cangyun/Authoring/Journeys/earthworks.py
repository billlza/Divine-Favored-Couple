"""Earth star. A half-built tower and the street remain in the same model."""

from math import sin, cos, pi
import bpy
from mathutils import Vector

from burial import coffin
from civilian import person
from earth import block
from garden import blades
from geometry import Model, light, track
from inspections import examine
from lettering import lettering
from movement import clip, joint
from watchers import FLOOR, PUPPET, END, STILL, search_party


def tower_crane(m, x, y, z, yaw, rng):
    """Four lattice chords, a travelling hook and concrete counterweight."""
    h = z + 36.91

    def at(a, b, c):
        return (x + a * cos(yaw) - b * sin(yaw), y + a * sin(yaw) + b * cos(yaw), c)

    for side in (-1, 1):
        for d in (-1, 1):
            a, b = side * 0.86, d * 0.86
            m.pole("floorPaint", at(a, b, z), at(a, b, h + 3.44), 0.091)
            m.pole("silver", at(0.52 * side, 0, h + 3.34), at(22.54 if side > 0 else -11.54, 0.1 * side, h), 0.039)
        for i in range(20):
            q = z + 2.01 * i
            sign = (-1) ** i
            m.pole("floorPaint", at(0.86 * side, -0.86 * sign, q), at(0.86 * side, 0.86 * sign, q + 2.01), 0.059)
            m.pole("floorPaint", at(-0.86 * sign, 0.86 * side, q), at(0.86 * sign, 0.86 * side, q + 2.01), 0.059)
    m.box("vinyl", at(0, 0, h - 1.23), (3.013, 2.679, 0.64), yaw)
    m.box("blueglass", at(1.426, 0.892, h - 0.591), (1.561, 1.411, 1.352), yaw)
    for s in (-1, 1):
        m.box("floorPaint", at(6, s * 0.59, h), (38.571, 0.139, 0.167), yaw)
        m.box("floorPaint", at(6, 0, h + 1.117), (38.571, 0.153, 0.13), yaw)
        for i in range(36):
            a = -13.03 + i * 1.061
            m.pole("floorPaint", at(a, s * 0.59, h), at(a + 0.51, 0, h + 1.117), 0.042)
            m.pole("floorPaint", at(a + 1.06, s * 0.59, h), at(a + 0.51, 0, h + 1.117), 0.042)
    for i in range(5):
        m.box("cement", at(-12.471 + 0.37 * i, 0, h - 0.921), (0.361, 1.76, 2.051), yaw)
    for dist in (-12.87, 25.161):
        m.cushion("redlamp", at(dist, 0, h + 1.186), (0.14, 0.14, 0.19))
    for d in (-0.079, 0.079):
        m.pole("iron", at(12.319, d, h), at(12.319, d, h - 15.32), 0.024)
    m.box("floorPaint", at(12.319, 0, h - 15.343), (0.53, 0.471, 0.487), yaw)
    m.rim("iron", at(12.319, 0, h - 15.841), 0.241, 0.043, angle=yaw, sides=24)


def street(m, p, rng):
    # The footway follows every crossfall on the approach from the road.
    track(
        m,
        p,
        -52,
        -19,
        keys=("asphalt", "asphalt", "wet"),
        span=1.614,
        columns=5,
        apron=1.213,
        base=0.552,
        bed="cement",
        rng=rng,
    )
    m.box("asphalt", (0, -38.802, -0.206), (121, 31.41, 0.691))
    m.box("asphalt", (0, -3.17, -0.23), (211, 171, 0.693))
    for s in (-1, 1):
        m.box("brick", (s * 10.11, -20.917, 0.146), (11.93, 3.73, 0.097))
    for i in range(-13, 14):
        m.box("grey", (i * 4.081, -43.991, 0.161), (2.079, 0.128, 0.036))
    for side in (-1, 1):
        for i in range(7):
            x = side * rng.uniform(31.41, 51.237)
            block(
                m,
                x,
                -56 + i * 17.73,
                -0.417,
                rng.uniform(10.5, 16.52),
                11.47,
                rng.randint(6, 15),
                rng,
                frontage_distance=44,
            )
        for i in range(4):
            block(
                m,
                side * (7.611 + 14.46 * i),
                -61.271,
                0,
                12.871,
                12.476,
                rng.randint(8, 19),
                rng,
                frontage_distance=64,
            )
        for i in range(3):
            x = side * (9.761 + 14.83 * i)
            y = -38.201
            m.pole("iron", (x, y, 0.12), (x, y, 6.473), 0.116, 0.061, sides=11)
            m.pole("iron", (x, y, 6.474), (x, y + 1.531, 6.911), 0.064)
            m.box("lamp", (x, y + 1.571, 6.86), (0.472, 1.159, 0.179))
            light("Street | sodium", (x, y + 1.57, 6.381), 17.461, color=(1.09, 0.613, 0.216))
        for i in range(10):
            x = side * (4.061 + i * 2.397) + (2.397 if side > 0 else 0)
            y = -24.806
            m.box("brick", (x, y, 0.357), (2.45, 0.359, 0.582))
            m.box("vinyl", (x, y, 1.761), (2.396, 0.07, 2.47))
            for j in range(18):
                m.box("indigo", (x + (j - 8.5) * 0.132, y, 1.813), (0.076, 0.103, 2.314))
            m.box("teal", (x, y, 2.946), (2.424, 0.15, 0.116))
            m.box("iron", (x + side * 1.187, y, 1.753), (0.117, 0.161, 2.817))
            for j in range(6):
                a = x - 0.931 + j * 0.387
                m.pole("floorPaint", (a - 0.138, y - 0.186, 0.202), (a + 0.037, y - 0.186, 0.581), 0.085, sides=6)
        m.box("cement", (2.883 * side + (2.397 if side > 0 else 0), -24.819, 1.98), (0.543, 0.721, 3.41))
        m.box("redlamp", (2.883 * side + (2.397 if side > 0 else 0), -25.167, 2.881), (0.151, 0.143, 0.347))
    m.box("vinyl", (1.191, -24.81, 3.94), (9.121, 0.619, 0.671))
    lettering(m, "工地", (1.193, -25.146, 3.91), 0.391, "linen")
    # A gatehouse alongside, never in the line from the eyes to the street.
    m.box("concrete", (-6.691, -27.441, 1.663), (4.01, 3.641, 3.171))
    m.box("vinyl", (-6.691, -27.441, 3.352), (4.317, 4.017, 0.287))
    for j in range(4):
        m.box("amberglass", (-7.713 + 0.673 * j, -29.293, 2.016), (0.619, 0.076, 1.064))
    for j in range(3):
        m.box("amberglass", (-4.687, -28.443 + 0.743 * j, 2.076), (0.074, 0.646, 1.098))
    m.box("iron", (-6.824, -29.337, 1.417), (3.329, 0.231, 0.099))
    m.cable(
        "ink",
        [(-7.816, -26.71, 3.501), (-8.71, -24.14, 6.824), (-11.461, -13.821, 5.346), (-16.23, -1.468, 7.487)],
        0.034,
    )
    tower_crane(m, 16.37, -6.48, 0, 0.433, rng)
    tower_crane(m, -18.081, 14.123, 0, -0.679, rng)
    light("Hoarding | inspection post", (-1.97, -26.934, 3.356), 7.681, color=(0.931, 0.62, 0.314))
    for j, x in enumerate((1.037, 2.187, 3.219, 4.167)):
        y = (-33.674, -32.241, -33.117, -31.786)[j]
        z = p.elevation(y) if x < 1.231 else 0.1395
        role = ("dyer", "porter", "porter", "mender")[j]
        coat = ("mulberry", "sandFlax", "indigo", "teal")[j]
        person(
            f"Outside | bystander {j}",
            (x, y, z),
            pi - 0.063 + 0.121 * j,
            rng,
            role=role,
            eased=True,
            hood=j in (0, 2),
            coat=coat,
            trim=("linen", "ink", "fibre", "teal")[j],
            pose=("writing", "raised", "waiting", "at_gate")[j],
            height=(1.672, 1.85, 1.804, 1.611)[j],
        )
    light("Street | threshold spill", (3.821, -29.161, 3.344), 18.521, color=(0.731, 0.893, 1.064), landmark=True)
    light("Street | side light", (1.693, -35.331, 3.596), 11.794, color=(0.789, 0.91, 1.17), landmark=True)


def frame_building(m, p, rng):
    z = FLOOR
    m.box("cement", (0, 10, z - 0.28), (36, 58, 0.413))
    for i in range(27):
        y = -17.971 + i * 2.031
        for j in range(-5, 6):
            x = j * 2.451
            m.panel(
                rng.choice(("wornFloor", "grey", "wet", "shale")) if abs(j) < 4 else "cement",
                (x, y, z - 0.063),
                (2.445, 2.026, 0.126),
                spacing=0.528 if abs(j) < 3 else 2.13,
            )
    # Formwork, column ties, unfinished floor plates and projecting rods.
    for level in range(6):
        h = z + level * 4.526
        m.box("concrete", (0, 8.341, h + 4.382), (24.617, 45.964, 0.29))
        for j in range(7):
            y = -14.01 + 7.13 * j
            m.box("cement", (0, y, h + 4.25), (24.476, 0.54, 0.457))
            for x in (-11.571, -5.111, 5.111, 11.571):
                m.box("cement", (x, y, h + 2.184), (0.639, 0.638, 4.39))
                if level == 0:
                    m.box("vinyl", (x, y, h + 0.326), (0.646, 0.647, 0.609))
                    for u in (-1, 1):
                        m.box("floorPaint", (x, y, h + 0.327 + u * 0.211), (0.653, 0.651, 0.104))
                        for n in range(9):
                            m.cushion(
                                "slag",
                                (x + u * 0.231, y - 0.321, h + 0.144 + n * 0.436),
                                (0.018, 0.015, 0.018),
                                loops=4,
                                sides=7,
                            )
                if level == 5:
                    for s in (-1, 1):
                        for sign in (-1, 1):
                            start = (x + s * 0.194, y + sign * 0.194, h + 4.366)
                            m.pole("iron", start, (*start[:2], h + rng.uniform(5.5, 6.42)), 0.021, sides=6)
                if level < 2 and (j + int(abs(x))) % 3 == 0:
                    h0 = h + 3.976
                    m.pole("iron", (x, y, h0), (x + 0.637, y, h0), 0.027)
                    m.pole("office", (x + 0.571, y, h0), (x + 1.721, y, h0), 0.047, sides=12)
                    light(
                        "Unfinished flat | hanging tube",
                        (x + 1.147, y, h0 - 0.161),
                        rng.uniform(5.6, 11.2),
                        color=(0.513, 0.69, 1.067),
                    )
    for side in (-1, 1):
        x = side * 9.327
        for j in range(54):
            y = -15.061 + j * 0.88
            m.pole("iron", (x, y, z), (x, y, z + 4.201), 0.025, sides=9)
            m.pole("iron", (x, y, z + 0.221), (x, y + 0.871, z + 2.411), 0.017, sides=7)
        for h in (0.367, 1.224, 2.47, 3.767):
            m.pole("iron", (x, -15.13, z + h), (x, 31.76, z + h), 0.036, sides=12)
        # Grilles of battens interrupted by strips of open street light.
        for j in range(4):
            y = -12.241 + j * 11.564
            m.box("brick", (side * 8.719, y, z + 1.669), (0.207, 6.884, 3.356))
            for s in (-1, 1):
                for i in range(8):
                    m.box(
                        "cement",
                        (8.723 * side, y + s * 3.491, z + 0.211 + i * 0.409),
                        (0.297, 0.171 + 0.141 * (i % 2), 0.391),
                    )
            m.box("grey", (side * 7.971, y, z + 1.183), (0.707, 4.167, 2.354))
            for k in range(8):
                m.box("elm", (side * (6.17 + k * 0.068), y + 0.211, z + 1.391), (0.059, 1.839, 2.781))
    for j in range(10):
        d = -12 + j * 4.17
        side = 1 if j % 3 else -1
        x = side * 4.347
        # The stacks of offcuts stay outside the two walking lines.
        for i in range(rng.randint(5, 11)):
            m.box(
                "elm" if i % 3 else "cedar",
                (x, d + rng.uniform(-0.095, 0.113), z + 0.033 + i * 0.064),
                (0.49, rng.uniform(1.231, 1.951), 0.061),
                rng.uniform(-0.117, 0.114),
            )
        for i in range(29):
            m.box(
                rng.choice(("brick", "sienna", "concrete", "coal")),
                (x + rng.uniform(-0.377, 0.381), d + rng.uniform(1.073, 2.074), z + rng.uniform(0.026, 0.064)),
                (rng.uniform(0.051, 0.267), rng.uniform(0.047, 0.14), rng.uniform(0.038, 0.137)),
                rng.uniform(0, pi),
            )
    for j in range(9):
        d = -12 + j * 4.819
        points = []
        for i in range(29):
            u = i / 28
            points.append(
                (
                    -5.04 + 10.08 * u,
                    d + 0.173 * sin(u * 5.836 + j),
                    z + 4.097 - (0.183 + 0.541 * (j % 3) / 2) * sin(pi * u),
                )
            )
        m.cable("ink", points, 0.017, sides=6)
        if j % 2 == 0:
            x, y, h = points[18]
            m.pole("ink", (x, y, h), (x, y, h - 0.361), 0.017)
            m.lathe("vinyl", (x, y, h - 0.491), [(0.193, 0), (0.071, 0.111), (0.039, 0.171)])
            m.cushion("lamp", (x, y, h - 0.497), (0.087, 0.087, 0.104))
            light("Unfinished flat | work bulb", (x, y, h - 0.654), 6.341, color=(1.17, 0.674, 0.306))
    m.box("brick", (0, 30.641, z + 2.07), (23.91, 0.291, 4.31))
    for i in range(117):
        sign = rng.choice((-1, 1))
        blades(
            m,
            (sign * rng.uniform(3.6, 10.717), rng.uniform(-24.11, -19.221), 0.12),
            rng.uniform(0.17, 0.631),
            rng,
            stems=8,
        )


def at_coffin(m, rng):
    coffin("Inscribed coffin", (-1.373, 27.454, FLOOR), 0.411, scale=1.139)
    m.box("mulberry", (-1.37, 27.43, FLOOR + 0.005), (1.817, 2.866, 0.011), 0.411)
    for j in range(7):
        x = -3.591 + 1.271 * j
        d = 29.311 + 0.173 * sin(j * 4.117)
        m.box("ebony", (x, d, FLOOR + 0.721), (0.483, 0.207, 1.437), 0.014 * j)
        for k in range(4):
            m.box(
                "mulberry",
                (x, d - 0.123, FLOOR + 0.531 + k * 0.18),
                (0.32, 0.041, 0.043 + 0.026 * (k % 2)),
                0.014 * j,
            )
        h = FLOOR + 1.501
        m.lathe("iron", (x, d, h - 0.083), [(0.116, 0), (0.093, 0.04), (0.149, 0.137), (0.131, 0.146)])
        m.cushion("redlamp", (x, d, h + 0.124), (0.047, 0.047, 0.121), loops=8, sides=9)
        light("Coffin | votive", (x, d, h + 0.219), 0.96, color=(1.38, 0.171, 0.054))
    light("Coffin | return", (1.619, 26.156, FLOOR + 2.683), 1.844, color=(0.337, 0.617, 0.861), landmark=True)
    hinge = PUPPET + Vector((0, -0.02, 1.451))
    neck = joint(
        "Puppet | hearing",
        hinge,
        [
            (t, (0, 0, 0), (angle, roll, yaw))
            for t, angle, roll, yaw in (
                (0, 0.573, 0.09, 0.191),
                (6.924, 0.573, 0.09, 0.19),
                (8.141, 0.194, -0.043, -0.241),
                (10.581, 0.023, 0.006, 0.038),
                (11.561, 0.008, 0.002, 0.019),
                (13.43, -0.039, -0.034, 0.133),
                (14.76, 0.061, 0.011, -0.153),
                (16.31, 0.037, 0.014, 0.047),
                (END, 0.081, 0.019, 0.011),
            )
        ],
    )
    arms = {}
    for s in (-1, 1):
        pivot = PUPPET + Vector((0.196 * s, 0, 1.338))
        arms[s] = joint(
            f"Puppet | fingers {s}",
            pivot,
            [
                (t, (0, 0, 0), (-reach, 0.126 * s, 0.131 * s))
                for t, reach in (
                    (0, 0),
                    (8.416, 0),
                    (11.383, 0.16),
                    (14.153, 0.232),
                    (15.78, 0.66 if s == 1 else 0.297),
                    (END, 0.37 if s == 1 else 0.111),
                )
            ],
        )
    person(
        "Puppet",
        PUPPET,
        0,
        rng,
        eased=True,
        role="porter",
        height=1.69,
        coat="ink",
        trim="mulberry",
        neck=neck,
        arms=arms,
    )
    # Grey-green glaze across the original skin variation.
    obj = bpy.context.scene.objects["Puppet | face"]
    for attr in obj.data.color_attributes:
        for v in attr.data:
            r, g, b, a = v.color
            v.color = (0.38 * r, 0.813 * g, 0.93 * b, a)


def dead_site(p, rng):
    clip(END, (0, 8.11, FLOOR + 1.162), 26.883, still=STILL)
    m = Model("Work site | road and gatehouse")
    street(m, p, rng)
    m.build()
    m = Model("Work site | six concrete floors")
    frame_building(m, p, rng)
    m.build()
    search_party(rng)
    m = Model("Work site | sealed back wall")
    at_coffin(m, rng)
    m.build()
    examine("four", (1.577, -28.182, 2.119), (2.616, -32.782, 1.172), 37.157)
    examine("search", (0.171, 1.999, 1.864), (-0.081, -2.037, 1.53), 53.716)
    examine("mist", (0.137, 27.268, 2.101), (0.026, 8.996, 1.857), 16.58)
