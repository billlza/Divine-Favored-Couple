"""White cranes crossing Kunlun. Local flight direction is negative Y."""

from math import cos, sin, pi, tau
from mathutils import Vector
from felines import rigid, world
from geometry import Model
from movement import joint

ZERO = (0, 0, 0)


def feather(m, key, a, b, width, camber):
    a, b = Vector(a), Vector(b)
    axis = b - a
    chord = Vector((axis.y, -axis.x, 0)).normalized()
    last = None
    shaft = []
    for j in range(7):
        v = j / 6
        center = a + axis * v + Vector((0, 0, camber * sin(pi * v)))
        shaft.append(center)
        w = width * (0.061 + sin(pi * v) ** 0.673)
        row = [m.point(center + chord * w * u + Vector((0, 0, -0.143 * w * u * u))) for u in (-1.0, 0.0, 1.0)]
        if last:
            m.band(key, last, row, smooth=True)
        last = row
    m.cable(key, shaft, 0.0081, end_radius=0.0021, sides=4)


def wing(m, s):
    shoulder = (0.149 * s, -0.211, 0.103)
    elbow = (0.871 * s, 0.011, 0.371)
    wrist = (1.471 * s, -0.181, 0.189)
    m.cable("craneWing", [shoulder, elbow, wrist], 0.168, end_radius=0.066, sides=13)
    # Secondaries along the ulna and the separately tapered dark primaries.
    for i in range(24):
        v = i / 23
        root = Vector(shoulder).lerp(elbow, 2 * v) if v <= 0.5 else Vector(elbow).lerp(wrist, 2 * v - 1.0)
        feather(
            m,
            "craneWing" if i >= 11 else "ink",
            root,
            (s * (0.183 + 1.74 * v), 0.821 - 0.424 * v, 0.154 + 0.237 * sin(4.3 * v)),
            0.113,
            0.046,
        )
    for i in range(10):
        v = i / 9
        feather(m, "ink", wrist, (s * (1.76 + 0.746 * v), 0.614 - 0.896 * v, -0.047 - 0.271 * v * v), 0.112, 0.087)
    for i in range(18):
        v = i / 17
        root = Vector(shoulder).lerp(elbow, 2 * v) if v <= 0.5 else Vector(elbow).lerp(wrist, 2 * v - 1.0)
        feather(
            m,
            "craneWing",
            root - Vector((0, 0.079, -0.074)),
            (s * (0.213 + 1.79 * v), 0.377 - 0.359 * v, 0.239 + 0.217 * sin(3.61 * v)),
            0.12,
            0.063,
        )


def crane(m):
    m.cushion("craneWing", (0, 0.036, 0), (0.273, 0.811, 0.239), sides=27, loops=13)
    m.cable(
        "craneWing",
        [(0, -0.413, 0.093), (0, -0.849, 0.139), (0, -1.231, 0.161), (0, -1.464, 0.298), (0, -1.693, 0.347)],
        0.139,
        end_radius=0.064,
        sides=13,
    )
    m.cable(
        "ink",
        [(0, -0.789, 0.037), (0, -1.231, 0.101), (0, -1.46, 0.241), (0, -1.691, 0.314)],
        0.053,
        end_radius=0.034,
        sides=8,
    )
    m.cushion("craneWing", (0, -1.738, 0.374), (0.091, 0.137, 0.096), sides=17, loops=11)
    m.cushion("vermillion", (0, -1.747, 0.449), (0.056, 0.071, 0.021), sides=11)
    m.pole("bronze", (0, -1.827, 0.384), (0, -2.36, 0.37), 0.054, 0.002, 11)
    for s in (-1, 1):
        m.cushion("ink", (0.077 * s, -1.759, 0.396), (0.014, 0.039, 0.026), loops=5, sides=9)
        m.cushion("gold", (0.093 * s, -1.776, 0.403), (0.007, 0.01, 0.01))
        m.cable(
            "ink",
            [(s * 0.109, 0.41, -0.061), (s * 0.143, 0.96, -0.143), (s * 0.093, 1.687, -0.11)],
            0.037,
            end_radius=0.013,
        )
        for i in range(3):
            m.pole("ink", (s * 0.093, 1.676, -0.11), (s * 0.093 + 0.069 * (i - 1), 1.926, -0.134), 0.014, 0.003, 5)
        for j in range(7):
            feather(
                m,
                "craneWing",
                (0.041 * s, 0.413, 0.117),
                (0.057 * j * s, 1.319 - 0.05 * j, 0.117 - 0.114 * cos(j * 0.31)),
                0.077,
                0.066,
            )


def rider(m, rank):
    # Low straddling seat, reins and a cross wind lifting the rear panels.
    coat = ("jade", "indigo", "mulberry")[rank % 3]
    m.cushion(coat, (0, -0.019, 0.283), (0.163, 0.143, 0.111))
    m.lathe(
        coat,
        (0, -0.061, 0),
        [(0.153, 0.284), (0.127, 0.467), (0.179, 0.703), (0.146, 0.751), (0.08, 0.801)],
        sides=16,
        oval=0.726,
    )
    m.hoop("gold", (0, -0.061, 0.466), 0.134, 0.014, sides=16, oval=0.761)
    m.cushion("skin", (0, -0.097, 0.878), (0.077, 0.099, 0.114), loops=11, sides=17)
    m.cushion("ink", (0, -0.043, 0.916), (0.093, 0.094, 0.116), loops=9, sides=17)
    m.cushion("ink", (0, -0.027, 1.039), (0.047, 0.057, 0.053))
    m.cable(
        "ink",
        [(0, 0.012, 0.911), (0.061, 0.244, 0.781), (-0.037, 0.634, 0.74), (0.223, 1.068, 0.876)],
        0.061,
        end_radius=0.013,
        sides=8,
    )
    for s in (-1, 1):
        m.cable(
            coat,
            [(s * 0.067, 0, 0.311), (s * 0.271, -0.126, 0.171), (s * 0.293, 0.161, -0.186)],
            0.113,
            end_radius=0.059,
            sides=11,
        )
        m.cable(
            coat,
            [(s * 0.167, -0.049, 0.691), (s * 0.207, -0.166, 0.531), (s * 0.127, -0.366, 0.493)],
            0.071,
            end_radius=0.061,
            sides=10,
        )
        m.cushion("skin", (s * 0.121, -0.391, 0.481), (0.039, 0.054, 0.04), sides=9)
        m.cable(
            "gold",
            [(s * 0.121, -0.397, 0.481), (s * 0.141, -0.591, 0.247), (s * 0.071, -0.874, 0.156)],
            0.007,
            sides=5,
        )
        last = None
        for j in range(27):
            v = j / 26
            row = []
            for i in range(7):
                u = i / 6
                row.append(
                    m.point(
                        (
                            s * (0.143 + 0.186 * v + 0.236 * u + 0.091 * sin(v * 9)),
                            0.047 + 1.297 * v,
                            0.313 - 0.193 * u + 0.151 * v + 0.147 * v * sin(v * 7.6 + u * 3.177 + rank),
                        )
                    )
                )
            if last:
                m.band(coat, last, row, smooth=True)
            last = row
    m.pole("bronze", (-0.26, -0.291, 0.303), (0.247, -0.758, 0.766), 0.027, 0.021, 9)
    m.pole("silver", (0.247, -0.758, 0.766), (0.683, -1.23, 1.197), 0.029, 0.002, 5)
    for i in range(3):
        prev = None
        for j in range(44):
            v = j / 43
            w = 0.041 * (1.0 - 0.986 * v)
            row = [
                m.mapped(
                    (
                        0.673 + 0.057 * i + 0.51 * v * sin(7.6 * v + i),
                        -1.231 + v * 11.851,
                        1.19 + 0.07 * i + 0.237 * v * sin(v * 9.6 + rank) + w * (k - 1),
                    ),
                    v,
                    k * 0.5,
                )
                for k in range(3)
            ]
            if prev:
                m.band("cloudTrace", prev, row, smooth=True)
            prev = row


def crossing(xyz, yaw, size, rank, seconds, speed, *, mounted):
    name = f"Crane {rank:02d}"
    phase = 2.399 * rank

    def flap(t):
        return tau * (0.73 + 0.031 * (rank % 3)) * t + phase

    keys = []
    for j in range(49):
        v = j / 48
        t = seconds * v
        glide = t * speed
        offset = (sin(yaw) * glide, -cos(yaw) * glide, 1.341 * sin(4.1 * v) + 0.261 * cos(flap(t)) + 0.76 * v)
        roll = 0.159 * sin(v * 6.237 + phase)
        keys.append((t, offset, (roll * sin(yaw), -roll * cos(yaw), 0.073 * sin(4 * v))))
    flight = joint(name + " | glide", xyz, keys)
    body = Model(name + " | plumage")
    crane(body)
    if mounted:
        rider(body, rank)
    rigid(body, xyz, yaw, size, flight)
    for s in (-1, 1):
        keys = []
        for j in range(89):
            t = seconds * j / 88
            # A short powerful downstroke, then a longer recovery and glide.
            beat = flap(t)
            sweep = s * (0.143 + 0.553 * sin(beat) - 0.111 * sin(2 * beat))
            keys.append((t, ZERO, (-sweep * sin(yaw), sweep * cos(yaw), s * 0.096 * cos(beat))))
        shoulder = joint(
            f"{name} | wing {s:+}", world(xyz, yaw, size, (s * 0.147, -0.211, 0.103)), keys, parent=flight
        )
        m = Model(f"{name} | pinions {s:+}")
        wing(m, s)
        rigid(m, xyz, yaw, size, shoulder)
