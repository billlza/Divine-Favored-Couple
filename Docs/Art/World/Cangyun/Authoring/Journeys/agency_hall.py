"""The briefing room, passage and an open walkway past the assembled staff."""

from math import cos, pi, sin

from avenue import office
from brief_chart import DAIS, FLOOR
from garden import blades, tree
from geometry import Model, light, track
from lettering import lettering

EDGE = 11.34


def lobby(m, d, x, w, height):
    """Only the two wings of each partition are solid."""
    for sign in (-1, 1):
        inside = x + sign * w / 2
        outside = EDGE * sign
        span = abs(outside - inside)
        mid = (inside + outside) / 2
        m.box("panel", (mid, d, FLOOR + height / 2), (span, 0.244, height))
        for j in range(5):
            post = inside + (outside - inside) * (j + 0.51) / 5
            m.box("walnut", (post, d, FLOOR + 0.57), (span / 5 - 0.034, 0.321, 1.114))
        m.box("ebony", (inside, d, FLOOR + 1.84), (0.191, 0.33, 3.68))
        m.box("bronze", (inside, d, FLOOR + 1.177), (0.209, 0.347, 0.019))
        for face in (-1, 1):
            m.box("jet", (mid, d + 0.151 * face, FLOOR + 1.144), (span, 0.031, 0.055))
    m.box("ebony", (x, d, FLOOR + 3.663), (w + 0.151, 0.311, 0.131))
    if height > 3.731:
        m.box("panel", (x, d, FLOOR + (height + 3.719) / 2), (w, 0.244, height - 3.719))


def pendant(m, x, d, h, *, amber=False):
    z = FLOOR + h
    for sign in (-1, 1):
        m.pole("vinyl", (x + 0.813 * sign, d, z - 0.917), (x + 0.813 * sign, d, z), 0.0117, sides=6)
    m.box("ebony", (x, d, z - 0.934), (2.367, 0.37, 0.119))
    m.box("studio" if amber else "office", (x, d, z - 1.013), (2.227, 0.271, 0.061))
    light(
        "Hall | desk light",
        (x, d, z - 1.263),
        4.13,
        color=(0.976, 0.813, 0.659) if amber else (0.713, 0.887, 1.043),
    )


def wall(m, side):
    x = EDGE * side
    for i in range(10):
        mid = -11.78 + 3.031 * i
        m.box("walnut", (x, mid, FLOOR + 0.464), (0.367, 3.037, 0.928))
        m.box("cement", (x, mid, FLOOR + 4.911), (0.34, 3.037, 1.693))
        m.box("ebony", (x, mid - 1.471, FLOOR + 2.587), (0.36, 0.133, 3.47))
        m.box("iron", (x, mid, FLOOR + 3.616), (0.173, 3.036, 0.047))
        for t in (-1, 0, 1):
            m.box("iron", (x, mid + t * 0.723, FLOOR + 2.371), (0.097, 0.04, 3.267))
        # Pull the shade partway down. Leave an open strip of daylight
        # between the lower rail and the seat backs.
        for k in range(11):
            a = mid - 1.33 + 0.266 * k
            m.box("oyster", (x - 0.213 * side, a, FLOOR + 3.743), (0.137, 0.237, 0.874), 0.37)
        for k in (0, 1.134):
            m.box("bronze", (x - 0.197 * side, mid, FLOOR + 0.341 + k * 0.567), (0.047, 3.031, 0.033))
    for i in range(5):
        d = -11.791 + i * 6.06
        m.box("walnut", (x - 0.29 * side, d, FLOOR + 2.874), (0.531, 0.413, 5.748))
        m.box("ceramic", (x - 0.58 * side, d, FLOOR + 1.917), (0.071, 0.271, 0.817))
        m.box("studio", (x - 0.647 * side, d, FLOOR + 1.924), (0.079, 0.203, 0.61))


def entrance(m, plants):
    """Break up the long walls with recessed storage and low aisle light."""
    for i in range(38):
        x = 5.376 + (i - 18.5) * 0.214
        m.box("walnut", (x, 16.973, FLOOR + 2.731), (0.159, 0.071, 5.417))
        m.box("bronze", (x, 16.916, FLOOR + 0.041), (0.093, 0.097, 0.071))
    for side in (-1, 1):
        for d in (-22.131, -18.731, 24.731, 33.617):
            x = (5.373 if side == 1 else 4.97) * side
            m.box("walnut", (x, d, FLOOR + 0.173), (1.09, 2.361, 0.347))
            m.box("ink", (x, d, FLOOR + 0.339), (1.113, 2.371, 0.039))
            m.box("earth", (x, d, FLOOR + 0.381), (1.043, 2.37, 0.054))
            for k in range(5):
                blades(m, (x + 0.251 * cos(k), d + 0.367 * (k - 2), FLOOR + 0.383), 0.827, plants, stems=23)
        for j in range(9):
            d = -10.89 + j * 2.6
            x = 2.641 * side
            m.box("bronze", (x, d, FLOOR + 0.004), (0.021, 2.477, 0.009))
            if j % 2 == 0:
                m.box("office", (x, d, FLOOR + 0.008), (0.049, 0.174, 0.011))
    for d in (-26.72, -15.181):
        for i in range(2):
            x = 4.871
            h = FLOOR + 0.25 + i * 0.501
            m.box("ebony", (x, d, h), (2.61, 0.611, 0.501))
            for j in range(5):
                xx = x + (j - 2) * 0.504
                m.box("walnut", (xx, d - 0.306, h), (0.473, 0.037, 0.473))
                m.box("bronze", (xx, d - 0.349, h + 0.047), (0.13, 0.048, 0.016))


def seats_and_stage(m, rng):
    # The aluminium stand bears on the same raised platform as Lin.
    m.panel("walnut", (4.946, 10.71, FLOOR + DAIS / 2), (4.971, 3.574, DAIS), spacing=0.154)
    for step in range(2):
        h = DAIS * (2 - step) / 3
        m.box("walnut", (4.946, 8.763 - step * 0.32, FLOOR + h / 2), (4.971, 0.321, h))
        m.box("bronze", (4.946, 8.641 - step * 0.32, FLOOR + h), (4.971, 0.027, 0.009))
    for i in range(29):
        x = 2.661 + i * 0.168
        m.box("cedar", (x, 8.931, FLOOR + 0.467), (0.053, 0.051, 0.14))
    for side in (-1, 1):
        for j in range(4):
            d = -8.69 + 3.341 * j
            x = side * 6.031
            top = FLOOR + 0.763
            m.box("walnut", (x, d + 0.919, top - 0.029), (5.957, 0.71, 0.058))
            m.box("ebony", (x, d + 1.214, top - 0.291), (5.747, 0.064, 0.541))
            m.box("bronze", (x, d + 1.25, top - 0.417), (5.716, 0.011, 0.014))
            for dx in (-2.717, 0, 2.717):
                m.box("iron", (x + dx, d + 0.991, FLOOR + 0.363), (0.064, 0.484, 0.726))
            for slot in range(4):
                xx = x + (slot - 1.5) * 1.436
                a = rng.uniform(-0.173, 0.173)
                m.box("fibre", (xx, d + 0.881, top + 0.014), (0.329, 0.237, 0.027), a)
                m.box("oldLinen", (xx, d + 0.881, top + 0.031), (0.297, 0.217, 0.009), a)
                m.pole(
                    "ink",
                    (xx + 0.07, d + 0.873, top + 0.041),
                    (xx + 0.043, d + 0.997, top + 0.041),
                    0.0057,
                    sides=8,
                )
                if slot % 2 or j == 2:
                    m.lathe(
                        "oyster",
                        (xx + 0.361, d + 0.817, top),
                        [(0.033, 0), (0.041, 0.087), (0.043, 0.117), (0.039, 0.121), (0.033, 0.087)],
                        sides=18,
                    )
                    m.cushion(
                        "broth", (xx + 0.361, d + 0.817, top + 0.092), (0.037, 0.037, 0.003), sides=17, loops=4
                    )


def assembly(*, feature_lamps):
    m = Model("Briefing | raised ceiling and window wall")
    lobby(m, -29.617, 0.413, 5.713, 3.91)
    lobby(m, -13.437, -0.871, 4.713, 5.816)
    lobby(m, 17.117, -1.013, 4.79, 5.816)
    lobby(m, 39.417, 2.217, 4.717, 4.113)
    for side in (-1, 1):
        wall(m, side)
        for d, span, h in ((-21.51, 16.057, 3.89), (28.267, 22.161, 4.113)):
            x = 6.141 * side
            m.box("concrete", (x, d, FLOOR + 0.401), (0.314, span, 0.803))
            m.box("ebony", (x, d, FLOOR + 0.869), (0.351, span, 0.131))
            for i in range(12):
                y = d + (i - 5.5) * span / 12
                m.box("slateGlass", (x, y, FLOOR + 0.729), (0.33, span / 12 - 0.036, 0.137))
                m.box("iron", (x, y, FLOOR + h / 2), (0.116, 0.111, h))
    for d, span, h in ((-21.51, 16.247, 3.893), (1.831, 30.617, 5.711), (28.267, 22.36, 4.113)):
        m.box("panel", (0, d, FLOOR + h + 0.153), (23.14, span, 0.311))
        for side in (-1, 1):
            for n in range(round(span / 2.3)):
                mid = d - span / 2 + 1.11 + n * 2.3
                m.box("fibre", (5.71 * side, mid, FLOOR + h - 0.037), (11.427, 0.063, 0.117))
                if n % 2 == 0:
                    pendant(m, side * (5.31 if h > 5 else 3.914), mid, h, amber=n % 4 == 0)
    lettering(m, "斩妖司", (4.892, -29.79, FLOOR + 2.31), 0.527, "bronze")
    lettering(m, "溙山", (5.131, 16.896, FLOOR + 3.781), 0.781, "walnut")
    m.build()
    light("Meeting | map lamp", (4.617, 9.37, FLOOR + 3.41), 4.19, color=(1.13, 0.991, 0.814), landmark=feature_lamps)
    light("Meeting | aisle", (1.741, 7.631, FLOOR + 2.581), 5.87, color=(0.617, 0.789, 0.987), landmark=feature_lamps)


def buildings(p, rng, *, forecourt=None, feature_hall=True, rain=False):
    m = Model("Agency | ramp, forecourt and sky bridge")
    if forecourt is None:
        track(m, p, -49, -33, apron=4.39, span=0.934, columns=6, bed="concrete", rng=rng)
    else:
        forecourt(m, p)
    for a, b, key in (
        (-33, -13.43, "wornFloor"),
        (-13.43, 17.117, "carpetTile"),
        (17.117, 39.417, "concrete"),
        (39.417, 56, "wornFloor"),
    ):
        m.panel(key, (0, (a + b) / 2, FLOOR - 0.241), (23.19, b - a, 0.482), spacing=0.52)
    for s in (-1, 1):
        for j in range(3):
            d = 42.241 + 5.497 * j
            x = 7.317 * s
            m.box("concrete", (x, d, FLOOR + 0.31), (1.21, 5.47, 0.621))
            m.box("earth", (x, d, FLOOR + 0.637), (1.163, 5.43, 0.044))
            for k in range(17):
                blades(
                    m, (x + rng.uniform(-0.39, 0.39), d + 0.296 * (k - 8), FLOOR + 0.634), 0.581, rng, flower="bud"
                )
            tree(m, (x, d, FLOOR + 0.583), 4.697, rng, full=False)
        for j in range(8):
            d = -47.31 + 13.14 * j
            x = s * (22.1 + rng.uniform(0, 11))
            office(m, x, d, -3.11, 12.73, 12.13, rng.randint(4, 9), rng)
            tree(m, (s * 13.69, d, 0.027), 9.7, rng, full=rain and d < -29)
        for j in range(10):
            phase = pi * (j + 0.5) / 10
            office(m, 87 * cos(phase), s * 113 * sin(phase), -5.41, 15.71, 15.71, rng.randint(4, 13), rng)
    m.box("asphalt", (0, 0, -0.477), (196, 247, 0.954))
    m.build()
    assembly(feature_lamps=feature_hall)
    m = Model("Meeting | seating and platform")
    seats_and_stage(m, rng)
    entrance(m, rng)
    m.build()
