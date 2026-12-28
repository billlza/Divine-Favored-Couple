"""Close details on the passenger side and the pilot's curved canopy."""

from math import cos, sin


def lining(m):
    # Recessed passenger-side wall panel. The door opening stays clear.
    for j in range(5):
        x = (j - 2) * 0.391
        m.box("seatGrey", (x, -0.733, 0.571), (0.367, 0.047, 0.697))
        m.box("jet", (x, -0.704, 0.913), (0.281, 0.041, 0.019))
        m.box("slateGlass", (x, -0.728, 1.413), (0.331, 0.031, 0.641))
        m.box("iron", (x + 0.191, -0.693, 1.317), (0.023, 0.041, 1.191))
    m.box("silver", (0, -0.679, 1.073), (2.113, 0.026, 0.037))
    m.box("ink", (0, -0.663, 1.797), (2.013, 0.041, 0.077))
    for x in (-0.69, -0.37, 0.377, 0.68):
        m.cable(
            "beltWeb",
            [(x, -0.61, 1.927), (x - 0.033, -0.533, 1.784), (x + 0.039, -0.54, 1.779), (x + 0.043, -0.601, 1.943)],
            0.019,
            sides=6,
        )
        m.pole("silver", (x - 0.039, -0.543, 1.781), (x + 0.047, -0.543, 1.781), 0.016)
    for side in (-1, 1):
        for j in range(3):
            y = -0.401 + 0.34 * j
            m.box("seatGrey", (side * 1.134, y, 1.071), (0.059, 0.316, 1.627))
            m.box("vinyl", (side * 1.097, y, 0.83), (0.027, 0.237, 0.017))
    for x in (-0.941, 0.943):
        m.box("bronze", (x, 0.437, 0.188), (0.017, 0.757, 0.0011))
    for i in range(18):
        x = -0.912 + 0.106 * i
        m.box("floorPaint", (x, 0.812, 0.188), (0.057, 0.031, 0.0013), 0.137)


def skin(m):
    for s in (-1, 1):
        # Fitted pilot-side frames, two service covers and a round latch.
        for x, w, h, offset in ((-1.273, 0.889, 1.091, 0.0), (-1.993, 0.84, 1.103, 0.11)):
            m.cable(
                "iron",
                [
                    (x, s * (w - 0.071), h - 0.449),
                    (x, s * (w + 0.006), h),
                    (x, s * (w - 0.023), h + 0.354),
                    (x, s * (w - 0.127 - offset * 0.61), h + 0.663),
                    (x, s * (w - 0.483), h + 0.879 - offset),
                ],
                0.021,
                sides=7,
            )
        line = [
            (-2.683, 0.614 * s, 0.797),
            (-2.371, 0.753 * s, 0.709),
            (-1.841, 0.854 * s, 0.681),
            (-1.231, 0.846 * s, 0.69),
        ]
        m.cable("oyster", line, 0.017, sides=7)
        m.cable("floorPaint", [(x, y, z - 0.036) for x, y, z in line], 0.009, sides=6)
        for i in range(16):
            x = -2.3 + i * 0.071
            m.cushion("silver", (x, 0.87 * s, 1.057), (0.008, 0.011, 0.009), sides=7, loops=4)
        for j in range(2):
            x = 1.33 + 0.383 * j
            y = s * (0.869 - 0.041 * j)
            m.box("vinyl", (x, y, 1.47), (0.343, 0.039, 0.417))
            for i in range(6):
                m.box("iron", (x, y + 0.024 * s, 1.317 + 0.059 * i), (0.297, 0.031, 0.024))
    m.cable("jet", [(-2.133, 0.571, 1.661), (-2.531, 0.613, 1.579), (-2.717, 0.371, 1.544)], 0.019, sides=6)
    m.cable("jet", [(-2.613, 0.579, 1.419), (-2.661, 0.507, 1.491), (-2.683, 0.423, 1.674)], 0.011, sides=6)
    m.cable("iron", [(-2.417, -0.071, 0.437), (-2.661, -0.071, 0.116), (-2.739, -0.071, 0.071)], 0.013, sides=8)


def fittings(m):
    # Recessed sliding track, grip backing plate and an inset in the door.
    m.box("iron", (-0.773, 0.968, 0.739), (0.367, 0.019, 0.117))
    for x in (-0.86, 0.86):
        m.pole("iron", (x, 0.974, 0.899), (x, 0.974, 1.68), 0.016, sides=7)
    for x in (-0.679, 0.719):
        m.box("slateGlass", (x, 0.974, 1.936), (0.183, 0.067, 0.111))
        m.cushion("silver", (x, 0.993, 1.936), (0.047, 0.033, 0.039), loops=7, sides=13)
    for x in (-0.621, 0, 0.621):
        m.box("hull", (x, 0.967, 0.621), (0.381, 0.019, 0.213))
        m.box("jet", (x, 0.977, 0.581), (0.271, 0.009, 0.031))


def sweep(m, ray, cross, up, factor, tail):
    # The outer blade covers the largest arc during a 1/100 s exposure.
    # Run the shutter trail in *rotor space* so the two axes and their
    # bank, scale and spin remain attached in an oblique shot.
    sweep = 0.3311 if tail else -0.2317
    prev = None
    for j in range(9):
        u = j / 8
        a = sweep * u
        along = cos(a) * ray + sin(a) * cross
        tangent = cos(a) * cross - sin(a) * ray
        row = []
        for reach, offset, z in (
            (0.97, 0, 0.047),
            (3.73, -0.071, 0.114),
            (4.81, -0.117, 0.153),
            (4.96, -0.129, 0.167),
            (5.211, -0.191, 0.174),
        ):
            point = factor * (reach * along + offset * tangent + z * up)
            row.append(m.mapped(point, u, reach / 5.22))
        if prev:
            m.band("rotorWake", prev, row)
        prev = row
