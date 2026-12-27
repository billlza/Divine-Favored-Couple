"""A tense question with an unexpectedly ordinary answer (chapter 303)."""

from math import pi, sin

from company import attendant
from craft import column, hall, lantern, roof, screen, stone_lamp
from garden import blades, tree, valley
from garment import smooth
from geometry import Model, light, track
from inspections import examine
from jiange_house import arm_path, hand_pose, lowered
from mountains import watershed
from movement import clip
from provisions import caddy, pouch
from replay_camera import dolly, moves
from standing_cast import close_face, standing

END = 13.5
FLOOR = 5.941
STUDENT = (4.367, 13.804, FLOOR - 0.006)
VISITOR = (4.267, 11.262, FLOOR - 0.006)
WORDS = (
    (1.31, 0.311, 0.223),
    (1.637, 0.251, 0.464),
    (2.031, 0.351, 0.241),
    (5.625, 0.281, 0.087),
    (5.972, 0.323, 0.714),
    (6.331, 0.281, 0.297),
    (6.792, 0.312, 0.854),
    (7.211, 0.256, 0.316),
    (7.876, 0.287, 0.836),
    (8.183, 0.261, 0.327),
    (8.739, 0.33, 1),
    (9.184, 0.298, 0.511),
    (9.617, 0.261, 0.194),
    (9.987, 0.291, 0.717),
    (10.479, 0.331, 0.55),
    (10.862, 0.316, 0.257),
    (11.241, 0.264, 0.734),
    (11.62, 0.216, 0.189),
    (12.125, 0.247, 0),
    (12.441, 0.304, 0.759),
)
BROWS = (
    (0, 0.13),
    (1.31, 0.89),
    (2.113, 0.417),
    (3.62, 0.14),
    (4.567, 1.51),
    (5.614, -0.47),
    (6.477, 0.014),
    (8.311, 0.32),
    (10.41, 0.05),
    (12.471, 0.789),
    (END, 0.27),
)


def student(t):
    hold = smooth(0.121, 1.34, t)
    exhale = smooth(4.53, 5.954, t)
    recover = smooth(6.37, 8.76, t)
    show = smooth(7.38, 9.56, t) * (1 - smooth(11.47, 12.53, t))
    breath = sin(2.637 * t)
    chest = (
        0.034 - hold * 0.081 + 0.267 * exhale - 0.126 * recover + 0.011 * breath,
        -0.052 * exhale + 0.034 * show,
        0.04 + 0.191 * show,
    )
    answer = smooth(6.577, 7.323, t) * (1 - smooth(7.44, 7.991, t))
    head = (
        0.014
        - 0.086 * hold
        + 0.179 * exhale
        - 0.084 * recover
        + 0.071 * answer
        + 0.021 * breath,
        -0.096 * hold + 0.132 * exhale + 0.036 * sin(3.317 * t),
        0.013 + 0.109 * answer + 0.273 * show + 0.021 * sin(1.797 * t),
    )
    return chest, head


def reaction(t):
    ask = smooth(0.746, 2.637, t)
    stare = smooth(3.173, 4.231, t)
    pause = smooth(5.662, 6.487, t)
    study = smooth(9.091, 10.568, t)
    puzzled = smooth(10.931, 12.319, t)
    return (
        (
            0.082 * ask - 0.066 * pause + 0.009 * sin(2.37 * t),
            0.009 * sin(1.797 * t),
            0.086 * study,
        ),
        (
            0.11 * stare - 0.098 * pause + 0.08 * study + 0.013 * sin(2.417 * t),
            -0.051 * ask + 0.179 * puzzled,
            0.077 + 0.173 * study - 0.079 * puzzled + 0.017 * sin(1.371 * t),
        ),
    )


def offer(s, t):
    strict = hand_pose(s, 0.274, -0.213, 0.869, (0.091 * s, -0.129, -1))
    spread = hand_pose(s, 0.421, -0.238, 0.941, (0.389 * s, -0.476, -0.793))
    at_shelf = hand_pose(
        s, 0.463, -0.384, 1.214, (0.713, -0.88, 0.268), (-0.191, 0.13, 1)
    )
    ask = hand_pose(
        s, 0.126, -0.44, 1.121, (-0.371 * s, -0.78, 0.211), (0.17 * s, 0.21, 1)
    )
    return arm_path(
        s,
        t,
        [
            (1.47, strict),
            (4.56, strict),
            (5.331, spread),
            (6.834, ask if s < 0 else lowered(s)),
            (7.921, lowered(s)),
            (9.276, at_shelf if s > 0 else lowered(s)),
            (10.743, at_shelf if s > 0 else lowered(s)),
            (12.18, ask),
            (12.799, ask),
            (END, spread),
        ],
    )


def request(s, t):
    chest = hand_pose(s, 0.071, -0.262, 1.147, (-0.83 * s, -0.51, 0.371))
    insist = hand_pose(
        s, 0.164, -0.443, 1.284, (0.171 * s, -0.91, 0.297), (-0.663 * s, -0.14, 0.92)
    )
    tilt = hand_pose(
        s, 0.128, -0.327, 1.089, (-0.608 * s, -0.754, 0.211), (-0.51 * s, 0.371, 0.83)
    )
    if s < 0:
        return arm_path(
            s,
            t,
            [
                (0.917, chest),
                (5.133, chest),
                (7.131, tilt),
                (10.779, tilt),
                (12.79, chest),
            ],
        )
    return arm_path(
        s,
        t,
        [
            (1.118, lowered(s)),
            (2.411, insist),
            (4.241, insist),
            (6.716, lowered(s)),
            (10.38, lowered(s)),
            (12.48, tilt),
        ],
    )


def awning(m, x, y, z, side, rng):
    # Dyers' and apothecaries' open fronts face the lane, not the camera.
    m.box("wornWall", (x + side * 2.75, y, z + 0.976), (1.964, 7.52, 7.63))
    m.box("stone", (x + side * 0.87, y, z - 0.212), (3.981, 7.581, 0.401))
    roof(
        m,
        (x + side * 1.58, y, z + 4.391),
        6.371,
        8.381,
        1.816,
        colour="tile",
        frame="walnut",
    )
    for k in (-1, 1):
        column(m, x - side * 0.961, y + k * 3.477, z, 4.331, 0.143, "walnut")
        beam = x - side * 1.126
        m.box("walnut", (beam, y + k * 3.477, z + 3.475), (1.361, 0.179, 0.274))
        m.pole(
            "cedar",
            (beam + side * 0.16, y + k * 3.477, z + 2.89),
            (beam - side * 0.524, y + k * 3.477, z + 3.448),
            0.076,
        )
        screen(
            m,
            x + 1.649 * side,
            y + 1.68 * k,
            z + 0.287,
            3.124,
            0.11,
            3.163,
            pi / 2,
            "cedar",
        )
        lantern(
            m,
            (beam - side * 0.48, y + 2.771 * k, z + 2.967),
            0.693,
            shade="lamp" if side == 1 else "redlamp",
            illuminated=True,
        )
    for k in range(17):
        v = y + (k - 8) * 0.419
        drape = 0.681 + 0.143 * sin(k * 2.73)
        m.box(
            "teal" if side < 0 else "indigo",
            (x - side * 1.109, v, z + 3.924 - drape / 2),
            (0.051, 0.407, drape),
        )
        m.box("gold", (x - side * 1.11, v, z + 3.974 - drape), (0.052, 0.408, 0.023))
    for j in range(4):
        m.box(
            "walnut", (x + 0.873 * side, y, z + 0.57 + 0.446 * j), (1.17, 5.928, 0.081)
        )
        for k in range(11):
            if rng.random() < 0.73:
                caddy(
                    m,
                    (x + side * 0.47, y + (k - 5) * 0.492, z + 0.611 + 0.446 * j),
                    rng,
                    scale=rng.uniform(0.773, 1.411),
                )


def display(m):
    x, y = 3.933, 20.281
    z = FLOOR + 0.851
    m.panel("walnut", (x, y, z - 0.046), (0.907, 2.173, 0.092), spacing=0.063)
    for a in (-1, 1):
        for b in (-1, 1):
            m.box(
                "ebony",
                (x + 0.317 * a, y + 0.947 * b, FLOOR + 0.391),
                (0.081, 0.081, 0.791),
            )
        m.box("gold", (x + a * 0.454, y, z - 0.022), (0.004, 2.171, 0.011))
    for i in range(4):
        u = y + (i - 1.5) * 0.449
        m.box("lacquer", (x, u, z + 0.016), (0.646, 0.387, 0.032))
        for j in range(3):
            pouch(
                m,
                (x + (j - 1) * 0.197, u + 0.01 * sin(i + j), z + 0.032),
                flavour=i,
                yaw=0.22 * sin(1.57 * j + i),
                size=1.316,
            )


def courtyards(m, p, rng):
    # The pavement continues in the side alleys. A second strip of shops
    # and garden walls carries the skyline across each gap between stalls.
    for s in (-1, 1):
        for j in range(7):
            y = -29 + 9.913 * j
            z = p.elevation(y)
            hall(
                m,
                (s * rng.uniform(16.7, 19.3), y, z - 0.472),
                8.77,
                8.36,
                rng.uniform(5.13, 9.112),
                timber="walnut",
            )
            m.box("jet", (s * 12.147, y, z - 0.19), (0.716, 10.09, 0.761))
            m.box("plasterwork", (s * 12.147, y, z + 1.36), (0.413, 10.05, 2.667))
            m.box("tile", (s * 12.147, y, z + 2.733), (0.717, 10.11, 0.119))
            for k in range(22):
                a = y - 4.84 + k * 0.447
                m.pole(
                    "tile",
                    (s * 11.726, a, z + 2.742),
                    (s * 12.513, a, z + 2.746),
                    0.103,
                    sides=6,
                )
            for k in (-1, 1):
                tree(
                    m,
                    (s * rng.uniform(10.38, 11.193), y + k * 2.63, z - 0.493),
                    rng.uniform(4.387, 10.87),
                    rng,
                    full=False,
                )
        for y in (-25.94, -15.71, -5.93, 5.27, 15.37, 25.11):
            z = p.elevation(y)
            m.box("pale", (s * 9.14, y, z - 0.117), (6.023, 2.911, 0.17))
            for i in range(10):
                m.box(
                    rng.choice(("old", "grey", "shingle")),
                    (s * (6.23 + 0.574 * i), y, z - 0.067),
                    (0.55, 2.911, 0.117),
                )
    for i in range(15):
        y = 5.493 + i * 1.403
        for x in (2.781, 5.171):
            m.box("tile", (x, y, FLOOR + 0.002), (0.108, 1.399, 0.014))
        m.box("shingle", (4.371, y, FLOOR - 0.029), (1.47, 1.369, 0.046))
        m.box("shingle", (3.187, y, FLOOR - 0.029), (0.681, 1.369, 0.046))
    # Through the entrance and exit gates the walk continues into the hill.
    for s in (-1, 1):
        for i in range(4):
            x = (i - 1.52) * 4.723
            z = p.elevation(48 * s)
            y = s * 51.37
            m.box("plasterwork", (x, y, z + 1.14), (5.37, 0.53, 4.74))
            tree(
                m,
                (x, y - 0.71 * s, z - 0.391),
                rng.uniform(7.14, 13.483),
                rng,
                full=False,
            )
    m.box("stone", (0, 47.197, p.elevation(44) - 0.51), (17, 16, 0.97))
    m.box("stone", (0, -45.413, p.elevation(-46) - 0.5), (17, 15, 0.937))


def lane(p, rng):
    watershed(rng, radii=(67, 131, 211), heights=(64, 91, 158), base=-6)
    m = Model("Dan sect | shop fronts and the sealers bench")
    valley(m, p, -58, 55, rng, width=71, rise=6.719, apron=11.641)
    track(
        m,
        p,
        -41,
        41,
        span=0.773,
        columns=6,
        keys=("grey", "old", "shingle", "quartz"),
        apron=1.331,
        bed="brick",
        rng=rng,
    )
    m.panel("grey", (0.81, 11.27, FLOOR - 0.115), (16.31, 28.633, 0.187), spacing=0.913)
    # One continuous piece of pale paving under the two real pairs of feet.
    m.panel("pale", (4.217, 12.61, FLOOR - 0.071), (1.136, 4.132, 0.142), spacing=0.122)
    for side in (-1, 1):
        for y in (-31, -21, -11, 0, 10, 20.4, 30.5):
            x = side * (6.317 + rng.random()) + p.centre(y) * 0.35
            h = p.elevation(y)
            if y in (-21, 10, 20.4):
                awning(m, x, y, h, side, rng)
            else:
                hall(
                    m,
                    (x + side * 2.89, y, h - 0.187),
                    7.39,
                    7.13,
                    rng.uniform(4.179, 6.84),
                    timber="cedar",
                    lit=True,
                )
                tree(
                    m,
                    (x - side * 1.61, y + 0.537, h - 0.49),
                    rng.uniform(4.374, 8.671),
                    rng,
                    species="pine",
                )
                stone_lamp(m, x - side * 1.334, y - 3.451, h, 0.793)
            for i in range(11):
                blades(
                    m,
                    (
                        x - side * rng.uniform(0.611, 1.181),
                        y + rng.uniform(-3, 3),
                        h - 0.036,
                    ),
                    rng.uniform(0.181, 0.552),
                    rng,
                )
    hall(m, (0.4, 45, 4.517), 24, 11, 8.614, gate=True)
    hall(m, (-4, -49, 2.124), 21.73, 12, 7.461, gate=True)
    courtyards(m, p, rng)
    display(m)
    m.build()
    light(
        "Reflected light from pale pavement",
        (3.317, 12.714, 7.943),
        3.717,
        color=(1, 0.82, 0.713),
    )
    for i, (x, y, a) in enumerate(
        (
            (-5.63, -18.21, 1.32),
            (p.edge(-19.481, -1) - 0.619, -19.481, -2.176),
            (-3.711, 16.17, 1.896),
        )
    ):
        attendant(
            f"Neighbour {i}",
            (x, y, p.elevation(y) - 0.023),
            a,
            rng,
            coat=("sandFlax", "deepBand", "seaThread")[i],
        )


def lenses():
    examine("order", (-2.191, -16.171, 7.071), (-4.97, -18.938, 6.648), 32.751)
    examine("question", (3.437, 12.534, 7.53), (4.298, 13.723, 7.341), 27.731)
    examine("flavours", (3.177, 20.472, 7.638), (3.931, 20.284, 6.83), 61.3)
    dolly(
        "question",
        moves(
            (0, (1.171, 13.76, 7.247), (4.111, 13.271, 7.139), 38),
            (1.59, (2.616, 14.031, 7.513), (4.513, 13.911, 7.371), 26),
            (3.284, (3.197, 13.184, 7.511), (4.236, 11.34, 7.423), 21.7),
            (4.714, (2.333, 12.94, 7.318), (4.491, 13.837, 7.312), 31.746),
            (6.271, (3.37, 12.653, 7.393), (4.28, 13.73, 7.327), 33.313),
            (8.736, (2.137, 12.911, 7.471), (4.491, 13.846, 7.122), 36),
            (10.941, (1.877, 13.334, 7.476), (4.231, 12.711, 7.246), 37),
            (12.37, (3.141, 13.756, 7.441), (4.234, 11.339, 7.421), 22),
            (END, (3.513, 13.074, 7.491), (4.226, 11.347, 7.427), 19.377),
            turn=True,
        ),
    )


def hidden_errand(p, rng):
    lane(p, rng)
    clip(END, (4.177, 12.956, 7.294), 27, still=7.5)
    standing(
        "Dan pupil",
        STUDENT,
        -0.164,
        END,
        student,
        offer,
        "sandFlax",
        "deepBand",
        "porter",
        close_face(
            END,
            (1.534, 4.713, 6.361, 9.622, 12.375),
            skin=(0.574, 0.322, 0.227),
            words=WORDS,
            brows=BROWS,
            open_mouth=True,
        ),
    )
    standing(
        "Seeker",
        VISITOR,
        -2.881,
        END,
        reaction,
        request,
        "iceSilk",
        "silver",
        "dyer",
        close_face(
            END,
            (1.137, 3.116, 6.11, 9.121, 11.337),
            skin=(0.716, 0.442, 0.347),
            formal=True,
        ),
    )
    lenses()
