"""Onlookers and attendants. Face and wrist fittings are the existing Pingxi studies."""

from functools import lru_cache
from math import atan2, cos, pi, sin, tau

import numpy as np
from mathutils import Vector

from book import HERE
from geometry import Model
from stonework import blade


@lru_cache(maxsize=3)
def fittings(role):
    source = HERE.parent / "Candidates/pingxi-woodland-road/townsfolk/fittings.npz"
    with np.load(source, allow_pickle=False) as pack:
        return {
            key: pack[role + "_" + key].astype(float if key in ("head", "eyes", "hand") else "i")
            for key in ("head", "quads", "lips", "ears", "eyes", "hand")
        } | {"fingers": pack["palm_quads"]}


def sew(m, key, rows, *, closed=True, ends=False):
    prev = None
    for row in rows:
        ids = [m.point(point) for point in row]
        if prev:
            if closed:
                m.smooth.extend(range(len(m.faces), len(m.faces) + len(ids)))
                m.join(key, prev, ids)
            else:
                m.band(key, prev, ids, smooth=True)
        elif ends:
            m.face(key, *reversed(ids))
        prev = ids
    if ends:
        m.face(key, *prev)


def face(m, role, eyes, z, rng, *, masked=False):
    """Fit a scalp to the brow and the nape. Keep the neck inside the lapels."""
    spec = fittings(role)
    x, y, h = spec["head"].T
    warmth = rng.uniform(0.85, 1.02)
    older = role == "mender"
    man = role == "porter"
    jaw = 1.0 - 0.84 * np.clip((-h - 0.094) / 0.066, 0, 1)
    chin = 1 + rng.uniform(-0.07, 0.06) * np.exp(-(((h + 0.065) / 0.036) ** 2))
    width = rng.uniform(0.961, 1.027)
    cheek = np.exp(-(((abs(x) - 0.033) / 0.024) ** 2) - ((h + 0.024) / 0.016) ** 2) * np.clip(1.0 - y * 30, 0, 1)
    orbital = np.exp(-(((abs(x) - 0.029) / 0.025) ** 2) - ((h - 0.001) / 0.013) ** 2) * np.clip(1.0 - y * 30, 0, 1)
    tint = np.array((0.458, 0.252, 0.157) if man or older else (0.633, 0.371, 0.261)) * warmth
    coords = np.column_stack((x * chin * width * jaw, (y - 0.086) * jaw - 0.014, z + h))
    pigment = np.clip(
        tint * (1.0 - 0.39 * orbital[:, None]) + cheek[:, None] * np.array((0.06, -0.032, -0.033)), 0, 1
    )
    pigment[spec["lips"] > 0] *= (0.83, 0.436, 0.51)
    pigment[spec["ears"] > 0] *= (0.97, 0.78, 0.75)
    base = len(eyes.points)
    for point, colour in zip(coords, pigment):
        eyes.paint[eyes.point(point)] = colour
    for f in spec["quads"] + base:
        eyes.smooth.append(len(eyes.faces))
        eyes.face("skin", *f)

    for eye in spec["eyes"]:
        side = 1 if eye[0] > 0 else -1
        u, v = eye[0] * width, -0.101
        radius = 0.0136 if man else 0.01245
        m.cushion("linen", (u, v, z), (radius,) * 3, sides=12, loops=9)
        m.cushion("hazel", (u, v - radius + 0.00093, z), (0.0057, 0.00176, 0.0059), sides=11)
        m.cushion("ink", (u, v - radius - 0.00081, z), (0.00258, 0.00042, 0.00289), sides=10)
        m.cushion(
            "pearl", (u - 0.0019, v - radius - 0.0012, z + 0.0021), (0.00091, 0.00032, 0.00086), sides=6, loops=4
        )
        brow = [
            (side * a * width, -0.114 + (a - 0.025) * 0.173, z + b)
            for a, b in ((0.012, 0.016), (0.023, 0.019), (0.037, 0.022), (0.048, 0.021), (0.056, 0.015))
        ]
        m.cable("hair", brow, 0.00276, end_radius=0.00089)
        if not man:
            m.pole("gold", (0.073 * side, -0.026, z - 0.04), (0.072 * side, -0.026, z - 0.075), 0.0019, sides=5)
            m.cushion("jade", (0.072 * side, -0.026, z - 0.077), (0.004, 0.004, 0.009), loops=4, sides=7)
    if masked:
        rows = []
        for t in range(9):
            f = t / 8
            row = []
            for j in range(25):
                a = (j - 12) / 12
                row.append(
                    (
                        0.081 * a * (0.85 + 0.15 * f),
                        -0.145 - 0.014 * sin(pi * f) + 0.085 * a * a,
                        z + 0.055 - (1.0 - 0.26 * a * a) * 0.134 * (1.0 - f),
                    )
                )
            rows.append(row)
        for i in range(8):
            for j in range(24):
                if i in (4, 5) and abs(abs(j - 11.5) - 4.5) < 2.1:
                    continue
                m.face(
                    "silver",
                    *[m.point(p) for p in (rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j])],
                )
        m.cable("bronze", rows[0], 0.0038, sides=5)

    # The front of the hairline stays above the brows, while the two wings
    # tuck behind the ears and lengthen towards the nape.
    def crown(a, f, r=0.0874):
        angle = -0.04 + 1.604 * f
        front = cos(a)
        scallop = 0.0048 * sin(6 * a) + 0.0031 * cos(11 * a)
        low = 0.068 * front + 0.019 * front * front - 0.053 + scallop
        return (
            r * sin(a) * cos(angle),
            -0.019 - r * 1.184 * cos(a) * cos(angle),
            z + 0.005 + 0.106 * sin(angle) + low * (1.0 - f) ** 1.46,
        )

    sew(m, "hair", [[crown(tau * j / 28, i / 7) for j in range(28)] for i in range(8)])
    m.cushion("hair", (0, 0.012, z + 0.032), (0.086, 0.079, 0.092), loops=9, sides=19)
    m.cushion("hair", (0, 0.038, z - 0.012), (0.073, 0.066, 0.091), loops=8, sides=18)
    for i in range(16):
        a = tau * i / 16
        points = [crown(a + 0.24 * j / 7, j / 7, 0.0878 + rng.uniform(0.0003, 0.0011)) for j in range(7)]
        m.cable("hair", points, 0.0032, sides=4, end_radius=0.005)
    m.cushion("hair", (0, 0.013, z + 0.107), (0.053, 0.055, 0.042), loops=7)
    m.hoop("bronze", (0, 0.011, z + 0.094), 0.053, 0.0069, sides=16)
    if not man:
        m.pole("gold", (-0.098, 0.013, z + 0.11), (0.102, 0.013, z + 0.13), 0.0047, 0.0028, sides=6)
        m.cushion("jade", (-0.094, 0.013, z + 0.111), (0.013, 0.01, 0.012), loops=5, sides=8)
        if not older:
            m.cable(
                "hair",
                [
                    (0, 0.034, z + 0.097),
                    (0, 0.071, z + 0.028),
                    (0, 0.068, z - 0.087),
                    (0.008, 0.124, z - 0.273),
                    (0.031, 0.147, z - 0.466),
                    (0.01, 0.166, z - 0.576),
                ],
                0.045,
                end_radius=0.018,
                sides=9,
            )
    elif rng.random() < 0.55:
        m.cable(
            "hair",
            [(0, -0.11, z - 0.091), (0, -0.114, z - 0.132), (0.003, -0.127, z - 0.168)],
            0.018,
            end_radius=0.002,
        )
        for side in (-1, 1):
            m.cable(
                "hair",
                [
                    (side * 0.004, -0.126, z - 0.047),
                    (side * 0.015, -0.12, z - 0.051),
                    (side * 0.026, -0.109, z - 0.064),
                ],
                0.0034,
                end_radius=0.0015,
            )


def robe(m, role, coat, trim, belt, rng, *, together, weapon, ranked, escort, writing):
    man = role == "porter"
    scale = 1.055 if man else 0.98
    phase = rng.random() * tau
    # Hem, three levels of fluting, hip, waist and chest are one continuous garment.
    widths = [
        (0.087, 0.311, 0.236, 0.026),
        (0.116, 0.307, 0.236, 0.027),
        (0.229, 0.299, 0.215, 0.025),
        (0.383, 0.258, 0.189, 0.019),
        (0.737, 0.215, 0.132, 0.016),
        (0.927, 0.156, 0.109, 0.01),
        (0.978, 0.159, 0.104, 0.007),
        (1.024, 0.151, 0.097, 0.005),
        (1.136, 0.163, 0.11, 0.012),
        (1.222, 0.182, 0.126, 0.008),
        (1.332, 0.196, 0.115, 0.011),
        (1.384, 0.182, 0.085, 0.008),
        (1.419, 0.096, 0.081, 0.003),
        (1.428, 0.071, 0.066, 0.001),
    ]

    def point(a, z, w, d, f):
        fold = sin(17 * a + 0.83 * z + phase) * f + 0.51 * sin(23 * a + 1.37 * z + phase) * f
        return ((w + fold) * sin(a) * scale, -(d + fold) * cos(a) + 0.009, z + f * 0.447 * cos(7 * a + 0.3))

    angles = [tau * j / 64 for j in range(64)]
    panels = [[point(a, *row) for a in angles] for row in widths]
    sew(m, coat, panels)
    sew(m, trim, [[(x * 1.013, y * 1.013, z - 0.001) for x, y, z in row] for row in panels[:2]])
    for side in (-1, 1):
        seam = [
            (side * 0.061, -0.058, 1.443),
            (side * 0.072, -0.103, 1.37),
            (side * 0.046, -0.126, 1.304),
            (-side * 0.04, -0.135, 1.218),
            (-side * 0.101, -0.101, 1.118),
            (-side * 0.141, -0.057, 1.029),
        ]
        m.cable(trim, seam, 0.021 if side > 0 else 0.014, sides=6, end_radius=0.015)
        if ranked:
            m.cable("gold", [(x, y - 0.021, z) for x, y, z in seam], 0.003, sides=4)
    for rad, z, h, key in [(0.18, 0.941, 0.063, belt), (0.179, 1.0, 0.033, trim), (0.181, 0.95, 0.009, trim)]:
        m.lathe(key, (0, 0.009, z), [(scale * rad, 0), (scale * (rad - 0.002), h)], sides=28, oval=0.696)
    m.cushion("bronze", (0, -0.124, 0.985), (0.054, 0.017, 0.037), loops=5)
    m.cushion("jade", (0, -0.138, 0.986), (0.024, 0.009, 0.022), loops=5, sides=8)
    if ranked:
        m.cable("gold", [(0.122, -0.097, 0.962), (0.166, -0.118, 0.873), (0.163, -0.141, 0.76)], 0.004)
        m.rim("jade", (0.163, -0.141, 0.742), 0.033, 0.009, sides=14)
        m.pole(trim, (0.163, -0.141, 0.729), (0.188, -0.158, 0.557), 0.006, 0.019)
    for side in (-1, 1):
        x = 0.107 * side
        m.cushion("ink", (x, -0.052 + 0.046 * side, 0.057), (0.054, 0.134, 0.051), yaw=side * 0.133)
        m.pole("ink", (x, 0.019, 0.048), (x * 0.87, 0.003, 0.393), 0.044, 0.062)
        joint = Vector((side * 0.179, 0, 1.325))
        elbow = Vector((side * 0.265, -0.077, 1.101))
        wrist = (
            Vector((side * 0.086, -0.292, 1.137 + side * 0.021))
            if together
            else Vector((side * 0.278, -0.104, 0.806))
        )
        if writing:
            elbow = Vector((side * 0.231, -0.123, 1.253))
            wrist = Vector((side * 0.174, -0.371, 1.279 if side > 0 else 1.226))
        if escort and side < 0:
            elbow = Vector((-0.248, -0.087, 1.081))
            wrist = Vector((-0.377, 0.011, 1.016))
        axis = (wrist - elbow).normalized()
        across = Vector((1, 0, 0))
        if together:
            across = Vector((axis.y, -axis.x, 0)).normalized()
        down = axis.cross(across).normalized()
        across = down.cross(axis)
        sleeve = []
        knot = elbow - joint
        for f, w in ((-0.13, 0.031), (0, 0.083), (0.24, 0.1), (0.61, 0.103), (0.93, 0.129)):
            base = joint + knot * f
            sleeve.append([base + Vector((cos(a) * w, sin(a) * w, 0.014 * sin(a))) for a in angles[::4]])
        sew(m, coat, sleeve, ends=True)
        cuff = []
        for f, r in ((-0.14, 0.102), (0.09, 0.124), (0.32, 0.101), (0.77, 0.088), (0.96, 0.091), (1.0, 0.095)):
            base = elbow.lerp(wrist, f)
            row = []
            for a in angles[::4]:
                dr = r + 0.009 * sin(6 * a + 0.72 * f + phase)
                wave = dr * (cos(a) * across + sin(a) * down)
                wave.z -= max(0.0, f) ** 0.45 * 0.083 * (1.0 - 0.6 * sin(a))
                row.append(base + wave)
            cuff.append(row)
        sew(m, coat, cuff)
        sew(m, trim, [[p + axis * 0.0015 for p in row] for row in cuff[-2:]])
        m.pole("ink", wrist - axis * 0.063, wrist - axis * 0.013, 0.058, 0.063, sides=11)
        spec = fittings(role)
        hand = spec["hand"]
        lateral = across * side
        positions = hand @ np.array((lateral, down, axis)) + np.array(wrist - axis * 0.022)
        start = len(m.points)
        for pos in positions:
            m.point(pos)
        for row in spec["fingers"] + start:
            m.smooth.append(len(m.faces))
            m.face("tanned" if man else "skin", *(row if side > 0 else row[::-1]))
    if weapon:
        blade(m, (0.177, 0.117, 1.207), (-0.331, 0.026, -0.963), scale=1.12)


def attendant(
    name,
    xyz,
    yaw,
    rng,
    *,
    coat="linen",
    trim="teal",
    belt="ink",
    role=None,
    weapon=False,
    ranked=False,
    together=None,
    masked=False,
    height=None,
    lean=0.0,
    anchor=None,
    tint=None,
    seated=False,
    writing=False,
):
    role = role or rng.choice(("dyer", "porter", "porter", "mender"))
    if height is None:
        height = rng.uniform(1.68, 1.89) if role == "porter" else rng.uniform(1.54, 1.715)
    z = 1.568
    body, head = Model(name), Model(name + " | visage")
    face(body, role, head, z, rng, masked=masked)
    robe(
        body,
        role,
        coat,
        trim,
        belt,
        rng,
        together=rng.random() < 0.57 if together is None else together,
        weapon=weapon,
        ranked=ranked,
        escort=anchor == "escort",
        writing=writing,
    )
    for piece in (body, head):
        if tint and "hair" in piece.keys:
            piece.keys[piece.keys.index("hair")] = tint
        if seated:
            posed = []
            for a, b, h in piece.points:
                bend = min(1.0, max(0.0, (h - 0.386) / 0.553))
                settled = min(1.0, max(0.0, h / 0.967))
                posed.append((a, b - 0.392 * (1.0 - bend), h - 0.416 * settled))
            piece.points = posed
        obj = piece.build()
        if anchor:
            obj["anchor"] = anchor
        obj.location = xyz
        obj.rotation_euler = (lean, 0, yaw)
        obj.scale = (height / 1.69,) * 3


def gaze_at(x, y, target):
    return atan2(target[0] - x, y - target[1])
