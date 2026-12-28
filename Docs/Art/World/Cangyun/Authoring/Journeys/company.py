"""Onlookers and attendants. Face and wrist fittings are the existing Pingxi studies."""

from functools import lru_cache
from math import atan2, cos, pi, sin, tau

import numpy as np
from mathutils import Vector
from townsfolk.fitting_math import bend as flex

from book import HERE
from geometry import Model
from tailoring import sleeve
from stonework import blade


@lru_cache(maxsize=3)
def fittings(role):
    source = HERE.parent / "Candidates/pingxi-woodland-road/townsfolk/fittings.npz"
    with np.load(source, allow_pickle=False) as pack:
        return {
            key: pack[role + "_" + key].astype(float if key in ("head", "eyes", "hand", "knuckles") else "i")
            for key in ("head", "quads", "lips", "ears", "eyes", "hand", "knuckles")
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


def face(m, role, eyes, z, rng, *, masked=False, topknot=True, hair_colour=None, asleep=False, plain=False):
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
    if topknot:
        colour = {"brocade": (0.34, 0.373, 0.417), "linen": (0.63, 0.614, 0.517)}
        scalp = np.array(colour.get(hair_colour, (0.023, 0.017, 0.014)))
        temple = np.clip((abs(x) - 0.024) * 24, 0, 1)
        hairline = 0.039 - 0.018 * temple - 0.099 * np.clip((y - 0.024) * 10.6, 0, 1)
        roots = np.clip((h - hairline + 0.003 * np.sin(161 * x)) / 0.006, 0, 1)
        pigment += (scalp - pigment) * roots[:, None]
    else:
        # The high temples fall outside the central crown on some fittings.
        # The pigment of the cropped roots follows each skull, not a sphere.
        temple = np.clip((abs(x) - 0.037) * 33, 0, 1)
        hairline = 0.051 - 0.026 * temple - 0.083 * np.clip((y - 0.042) * 11, 0, 1)
        roots = np.clip((h - hairline + 0.009 * np.sin(101 * x)) / 0.011, 0, 1)
        pigment += (np.array((0.022, 0.016, 0.014)) - pigment) * roots[:, None]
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
        if asleep:
            colour = "tanned" if man else "skin"
            m.cushion(colour, (u, v, z), (radius * 1.09, radius * 0.831, radius * 0.607), sides=16, loops=8)
            seam = []
            for i in range(-6, 7):
                t = i / 6
                seam.append((u + radius * t, v - radius * (0.853 - 0.47 * t * t), z - 0.0028 + 0.0031 * t * t))
            m.cable("hair", seam, 0.00137, sides=5, end_radius=0.0008)
        else:
            m.cushion("linen", (u, v, z), (radius,) * 3, sides=12, loops=9)
            m.cushion("hazel", (u, v - radius + 0.00093, z), (0.0057, 0.00176, 0.0059), sides=11)
            m.cushion("ink", (u, v - radius - 0.00081, z), (0.00258, 0.00042, 0.00289), sides=10)
            m.cushion(
                "pearl",
                (u - 0.0019, v - radius - 0.0012, z + 0.0021),
                (0.00091, 0.00032, 0.00086),
                sides=6,
                loops=4,
            )
        brow = [
            (side * a * width, -0.114 + (a - 0.025) * 0.173, z + b)
            for a, b in ((0.012, 0.016), (0.023, 0.019), (0.037, 0.022), (0.048, 0.021), (0.056, 0.015))
        ]
        m.cable("hair", brow, 0.00276, end_radius=0.00089)
        if not man and not plain:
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
    def crown(a, f, r=0.0891):
        angle = -0.04 + 1.604 * f
        front = cos(a)
        scallop = 0.0048 * sin(6 * a) + 0.0031 * cos(11 * a)
        low = 0.068 * front + 0.019 * front * front - 0.053 + scallop
        return (
            r * sin(a) * cos(angle),
            -0.019 - r * 1.184 * cos(a) * cos(angle),
            z + 0.005 + 0.114 * sin(angle) + low * (1.0 - f) ** 1.46,
        )

    sew(m, "hair", [[crown(tau * j / 28, i / 7) for j in range(28)] for i in range(8)])
    m.cushion("hair", (0, 0.012, z + 0.032), (0.086, 0.079, 0.092), loops=9, sides=19)
    m.cushion("hair", (0, 0.038, z - 0.012), (0.073, 0.066, 0.091), loops=8, sides=18)
    for i in range(16):
        a = tau * i / 16
        points = [crown(a + 0.24 * j / 7, j / 7, 0.0898 + rng.uniform(0.0003, 0.0011)) for j in range(7)]
        m.cable("hair", points, 0.0032, sides=4, end_radius=0.005)
    if not topknot:
        for i in range(37):
            a = (i - 18) * 0.069
            length = 0.129 - 0.027 * cos(1.671 * a)
            u = 0.081 * sin(a)
            m.cable(
                "hair",
                [
                    (0.021 + 0.3 * u, -0.021, z + 0.116),
                    (0.026 + 0.61 * u, -0.086 + 0.051 * abs(a), z + 0.099),
                    (0.011 + 0.89 * u, -0.119 + 0.063 * a * a, z + 0.079),
                    (u, -0.128 + 0.061 * a * a, z + 0.057 - 0.023 * abs(a)),
                    (u - 0.013, -0.129 + 0.064 * a * a, z + 0.137 - length + 0.005 * sin(11 * i)),
                ],
                0.00341 + 0.0018 * cos(2.1 * i),
                sides=5,
                end_radius=0.00063,
            )
        return
    m.cushion("hair", (0, 0.013, z + 0.107), (0.053, 0.055, 0.042), loops=7)
    if plain:
        return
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


def support_hand(h=0.657):
    """Forearm parallel to the floor. Return the centre of an upright grip
    from the flexed fingers in the porter's loaded hand, in world metres.
    """
    elbow = Vector((0.28, -0.045, h))
    wrist = Vector((0.348, -0.302, h))
    axis = (wrist - elbow).normalized()
    across = Vector((0, 0, 1))
    center = wrist + axis * (0.073 - 0.022) - axis.cross(across) * 0.052
    return elbow, wrist, across, center


def mirror_hand():
    """Turn the seated hand thumb-up. The shaft centre is measured in
    the fitted hand frame before the common seat displacement.
    """
    elbow, wrist, upright, _ = support_hand(1.293)
    axis = (wrist - elbow).normalized()
    centre = wrist + axis * (0.065 - 0.022) + axis.cross(upright) * 0.044
    return elbow, wrist, -upright, centre


def hand(m, role, wrist, axis, across, side, *, gesture=None):
    """Wrist frame shared by the robe, uniform and loose sleeve fittings."""
    axis = Vector(axis).normalized()
    down = axis.cross(Vector(across)).normalized()
    across = down.cross(axis)
    if down.length < 0.999:
        raise ValueError("Invalid wrist frame")
    man = role == "porter"
    spec = fittings(role)
    hand = spec["hand"]
    if gesture is not None:
        curls, gather = {
            "clap": ((-0.11, -0.134, -0.131, -0.143, -0.189), 0.761),
            "indicate": ((0.644, -0.311, 1.047, 1.169, 1.237), 0.317),
            "reflect": ((0.317, -0.311, 1.247, 1.311, 1.371), 0.491),
            "play": ((0.233, 0.083, 0.029, -0.374, -0.22), 0.27),
            "tap": ((0.287, 0.011, -0.39, -0.371, -0.311), 0.39),
            "mirror": ((0.53, 1.205, 1.17, 1.105, 0.855), 0.631),
            "brace": ((0.67, 0.878, 0.927, 0.917, 0.958), 0.37),
            "grip": ((1.091, 0.951, 1.112, 1.051, 1.093), 0.041),
            "rest": ((0.131, 0.212, 0.297, 0.364, 0.423), 0.43),
        }[gesture]
        hand, _ = flex(hand, spec["knuckles"], curls, gather)
        # The source hand's Y axis points into the palm. Turn it towards
        # the board instead of retaining the palm-up carrying pose.
        across = -across
        down = -down
    lateral = across * side
    positions = hand @ np.array((lateral, down, axis)) + np.array(wrist - axis * 0.022)
    start = len(m.points)
    for pos in positions:
        m.point(pos)
    for row in spec["fingers"] + start:
        m.smooth.append(len(m.faces))
        m.face("tanned" if man else "skin", *(row if side > 0 else row[::-1]))


def robe(
    m,
    role,
    coat,
    trim,
    belt,
    rng,
    *,
    together,
    weapon,
    ranked,
    escort,
    writing,
    forearms,
    gesture,
    seated,
    kneeling,
    train,
    footwear,
    boot_cut,
    base,
    mobile_sides,
    brocade,
    plain,
    adornments,
):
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
    if seated:
        from tailoring import lap

        panels = lap(angles, phase, scale) + panels[5:]
    if kneeling:
        from tailoring import kneeling_fold

        panels = kneeling_fold(angles, phase, scale, train=train) + panels[5:]
    if base is m:
        sew(m, coat, panels)
    else:
        # The two robe sections overlap only under the broad sash. Let the
        # chest bend at the waist while the hem and both feet stay planted.
        waist = len(panels) - 8
        if brocade:
            from tailoring import brocade_skirt

            brocade_skirt(base, coat, widths, point)
        else:
            sew(base, coat, panels[: waist + 1])
        hidden = [(x * 0.84, y * 0.84, z - 0.036) for x, y, z in panels[waist]]
        sew(m, coat, [hidden] + panels[waist:])
    if not brocade:
        sew(base, trim, [[(x * 1.013, y * 1.013, z - 0.001) for x, y, z in row] for row in panels[:2]])
    if gesture == "mirror" or brocade or plain or kneeling:
        from tailoring import crossed_silk

        crossed_silk(m, panels, unadorned=plain)
    else:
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
        base.lathe(key, (0, 0.009, z), [(scale * rad, 0), (scale * (rad - 0.002), h)], sides=28, oval=0.696)
    if not plain:
        base.cushion("bronze", (0, -0.124, 0.985), (0.054, 0.017, 0.037), loops=5)
        base.cushion("jade", (0, -0.138, 0.986), (0.024, 0.009, 0.022), loops=5, sides=8)
    if ranked and adornments is None:
        m.cable("gold", [(0.122, -0.097, 0.962), (0.166, -0.118, 0.873), (0.163, -0.141, 0.76)], 0.004)
        m.rim("jade", (0.163, -0.141, 0.742), 0.033, 0.009, sides=14)
        m.pole(trim, (0.163, -0.141, 0.729), (0.188, -0.158, 0.557), 0.006, 0.019)
    for side in (-1, 1):
        x = 0.107 * side
        leg = footwear.get(side, base)
        if kneeling:
            from tailoring import kneeling_boot

            kneeling_boot(leg, x, side)
        elif boot_cut:
            boot_cut(leg, x, side)
        else:
            leg.cushion("ink", (x, -0.052 + 0.046 * side, 0.057), (0.054, 0.134, 0.051), yaw=side * 0.133)
            leg.pole("ink", (x, 0.019, 0.048), (x * 0.87, 0.003, 0.393), 0.044, 0.062)
        if side in mobile_sides:
            continue
        if gesture == "thanks":
            from clasp import clasp

            clasp(m, forearms[side], fittings(role), coat, trim, side, phase)
            continue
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
        raised = gesture in ("raise", "mirror") and side == 1
        if raised:
            elbow, wrist, vertical, _ = mirror_hand() if gesture == "mirror" else support_hand(1.101)
        elif gesture == "mirror":
            elbow = Vector((-0.224, -0.104, 1.248))
            wrist = Vector((-0.154, -0.371, 1.284))
        elif gesture == "salute":
            # Local +X is the left hand, laid over the right fist.
            wrist = Vector((side * 0.079, -0.292 - side * 0.011, 1.137 + side * 0.032))
        elif gesture and side < 0:
            elbow = Vector((-0.267, -0.013, 1.186))
            wrist = Vector((-0.174, -0.198, 1.034))
        if escort and side < 0:
            elbow = Vector((-0.248, -0.087, 1.081))
            wrist = Vector((-0.377, 0.011, 1.016))
        axis = (wrist - elbow).normalized()
        across = Vector((1, 0, 0))
        if together:
            across = Vector((axis.y, -axis.x, 0)).normalized()
        down = axis.cross(across).normalized()
        across = down.cross(axis)
        forearm = forearms.get(side, m)
        sleeve(m, forearm, coat, trim, joint, elbow, wrist, side, phase, across, tied=plain)
        if gesture == "salute":
            shape = "rest" if side > 0 else "grip"
        else:
            shape = "rest" if side < 0 and gesture else gesture
        pose = "brace" if raised and gesture == "raise" else shape
        if plain and pose is None:
            pose = "rest"
        hand(forearm, role, wrist, axis, vertical if raised else across, side, gesture=pose)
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
    kneeling=False,
    train=False,
    writing=False,
    gesture=None,
    wrists=None,
    neck=None,
    feet=None,
    boot_cut=None,
    waist=None,
    hem=None,
    portrait=None,
    separate_arms=False,
    free_side=None,
    brocade=False,
    topknot=True,
    asleep=False,
    plain=False,
    adornments=None,
):
    role = role or rng.choice(("dyer", "porter", "porter", "mender"))
    if height is None:
        height = rng.uniform(1.68, 1.89) if role == "porter" else rng.uniform(1.54, 1.715)
    z = 1.568
    body, head = Model(name), Model(name + " | visage")
    scalp = Model(name + " | crown") if neck is not None else body
    if plain and (weapon or ranked):
        raise ValueError(f"{name}: a plain robe cannot carry equipment")
    if asleep and portrait is not None:
        raise ValueError(f"{name}: fitted eyelids require their own closure")
    if portrait is None:
        face(
            scalp, role, head, z, rng, masked=masked, hair_colour=tint, topknot=topknot, asleep=asleep, plain=plain
        )
    elif neck is None or (seated and yaw) or lean or height != 1.69 or anchor or masked:
        raise ValueError(f"{name}: the fitted portrait needs an independent neck and unscaled sleeves")
    else:
        portrait(name, role, xyz, neck, z - 0.416 if seated else z)
    if train and not kneeling:
        raise ValueError(f"{name}: trailing panels need folded shins")
    if kneeling and (seated or not waist or not hem or brocade or height != 1.69):
        raise ValueError(f"{name}: kneeling needs separate anchored legs and an unscaled waist")
    if brocade and (not waist or seated):
        raise ValueError(f"{name}: a woven skirt needs an upright sash and a separate waist joint")
    if free_side is not None and (type(free_side) is not int or free_side not in (-1, 1) or separate_arms):
        raise ValueError(f"{name}: expected one independently posed sleeve")
    mobile_sides = (-1, 1) if separate_arms else (() if free_side is None else (free_side,))
    if mobile_sides and (wrists or gesture or writing or together):
        raise ValueError(f"{name}: independently rigged arms cannot use a fixed hand pose")
    wrists = wrists or {}
    feet = feet or {}
    if not set(feet).issubset({-1, 1}) or (feet and seated):
        raise ValueError(f"{name}: invalid walking pose")
    if boot_cut and (not callable(boot_cut) or set(feet) != {-1, 1} or kneeling):
        raise ValueError(f"{name}: fitted boots need two independent feet")
    boots = {s: Model(f"{name} | boot {s}") for s in feet}
    if not set(wrists).issubset({-1, 1}):
        raise ValueError(f"{name}: unknown wrist")
    sleeves = {side: Model(f"{name} | cuff {side}") for side in wrists}
    if gesture == "raise" and (together or role != "porter" or 1 not in wrists):
        raise ValueError(f"{name}: sword requires an articulated grip")
    if gesture == "thanks" and (role != "porter" or set(wrists) != {-1, 1} or separate_arms):
        raise ValueError(f"{name}: return thanks requires the fitted pair of wrists")
    if gesture in ("salute", "thanks") and (not together or writing or anchor):
        raise ValueError(f"{name}: the clasp needs both wrists free")
    if gesture == "mirror" and (not seated or together or set(wrists) != {-1, 1} or not waist or not neck):
        raise ValueError(f"{name}: taking the glass needs a seated body with two articulated forearms")
    if waist and anchor:
        raise ValueError(f"{name}: the waist hinge needs independent standing feet")
    if hem and (not waist or set(feet) != {-1, 1}):
        raise ValueError(f"{name}: gathering cloth needs an independent waist and both feet")
    base = Model(name + " | hem and shoes") if waist else body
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
        forearms=sleeves,
        footwear=boots,
        boot_cut=boot_cut,
        mobile_sides=mobile_sides,
        brocade=brocade,
        plain=plain,
        adornments=adornments,
        base=base,
        gesture=gesture,
        seated=seated,
        kneeling=kneeling,
        train=train,
    )
    if adornments is not None:
        # Attach the clasp to the belt before either half becomes a
        # Blender mesh. The belt shares the skirt's two shape targets.
        adornments(body, base, coat, trim)
    objects = []
    rigged = {sleeves[side]: joint for side, joint in wrists.items()}
    rigged.update({boots[s]: leg for s, leg in feet.items()})
    if neck is not None and portrait is None:
        rigged.update({head: neck, scalp: neck})
    if hem:
        rigged[base] = hem
    if waist:
        rigged[body] = waist
        if neck is None:
            rigged[head] = waist
    for piece in dict.fromkeys((body, base, *rigged) if portrait is not None else (body, head, base, *rigged)):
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
        if piece in rigged:
            from movement import bind

            bind(obj, rigged[piece])
        objects.append(obj)
    return objects


def gaze_at(x, y, target):
    return atan2(target[0] - x, y - target[1])
