"""The pier at Tianquan. A woman wakes to find the moorings, the
hall and finally her own sash stripped of what she expected to see.
"""

from math import pi, sin, cos
from craft import column, hall, lantern, roof, screen, standard
from garden import tree
from geometry import Model, light, track
from inspections import examine
from mountains import watershed
from sleepers import fallen
from thresholds import chair, teatable
import bpy
from mathutils import Vector, Euler
from arm_ik import free_hand
from company import attendant
from garment import smooth
from movement import clip, FPS, joint
from palm_fit import fit, frame, glove, rest_surface, sample, blend
from seated_portrait import portrait_at

END = 9.25
TOP = 6.624
LOW = 5.247
SEAT = Vector((-0.284, 21.61, TOP))
OFFSET = Vector((0, 0, 0.416))
HIPS = Vector((0, 0, 0.982))
NECK = Vector((0, -0.019, 1.464))
ZERO = (0, 0, 0)
STEPS = round(END * FPS) + 1


def turn(t):
    r = 1 - smooth(0.713, 1.953, t)
    wince = smooth(1.937, 2.853, t) * (1 - smooth(3.676, 4.437, t))
    alarm = smooth(4.69, 5.657, t) * (1 - smooth(6.937, 7.49, t))
    search = smooth(5.33, 6.23, t) * (1 - smooth(7.136, 7.937, t))
    look = smooth(7.18, 8.37, t) - 1.713 * smooth(8.31, 9.25, t)
    chest = Euler(
        (
            0.237 * r + 0.071 * wince + 0.099 * alarm + 0.011 * sin(3.264 * t),
            -0.072 * r + 0.043 * search,
            -0.049 * r + 0.061 * look,
        )
    )
    neck = Euler(
        (
            0.39 * r + 0.089 * wince + 0.573 * alarm - 0.074 * look,
            0.183 * r - 0.061 * wince + 0.069 * search,
            0.093 * r + 0.256 * search + 0.591 * look,
        )
    )
    return chest, neck


def aching(palm, face):
    rest = (Vector((-0.234, -0.283, 1.153)), frame((0.68, -0.64, -0.33), (0.02, 0.16, -1)))
    approach = (Vector((-0.191, -0.354, 1.337)), frame((0.614, 0.12, 0.813), (0.03, 1, -0.37)))
    rotation = frame((0.533, 0.341, 0.766), (0.029, 1, -0.057))
    poses = []
    for i in range(STEPS):
        t = i / FPS
        if t < 2.154 or t > 4.521:
            poses.append(sample([(0, rest), (1.339, rest), (2.154, approach), (4.521, approach), (5.481, rest)], t))
            continue
        # The brow turns with the neck. Fit the pads again after each
        # short stroke. Leave a small clearance for half-frame playback.
        stroke = sin(3.41 * pi * (t - 2.381))
        point, q = fit(palm, rotation, -0.0043 + 0.0058 * stroke, 1.594 + 0.0021 * stroke, face)
        neck = turn(t)[1].to_quaternion()
        contact = (NECK + neck @ (point - NECK), neck @ q)
        hold = smooth(2.154, 2.668, t) * (1 - smooth(3.895, 4.521, t))
        poses.append(blend(approach, contact, hold))
    return poses


def empty_belt(palm, sash):
    rest = (Vector((0.244, -0.284, 1.137)), frame((-0.58, -0.68, -0.37), (0.02, 0.16, -1)))
    spread = (Vector((0.33, -0.246, 1.139)), frame((-0.836, -0.17, -0.516), (-0.03, 1, -0.261)))
    lowered = (Vector((0.291, -0.294, 1.081)), frame((-0.514, -0.82, 0.039), (0.031, 0.319, 1)))
    rotation = frame((-0.853, 0.217, -0.554), (0.207, 1, 0))
    poses = []
    for i in range(STEPS):
        t = i / FPS
        if t < 4.72 or t > 7.481:
            poses.append(sample([(0, rest), (3.941, rest), (4.72, spread), (7.481, spread), (8.271, lowered)], t))
            continue
        x = 0.052 + 0.031 * sin(1.497 * pi * (t - 5.331))
        point, q = fit(palm, rotation, x, 0.989, sash)
        # Her sash and lap stay seated while her chest turns.
        undo = turn(t)[0].to_quaternion().inverted()
        contact = (HIPS + undo @ (point - HIPS), undo @ q)
        hold = smooth(4.72, 5.496, t) * (1 - smooth(6.691, 7.481, t))
        poses.append(blend(spread, contact, hold))
    return poses


def wake(rng):
    base = SEAT - OFFSET
    times = [i / FPS for i in range(STEPS)]
    chest = joint("Yun | waist", base + HIPS, [(t, ZERO, turn(t)[0]) for t in times])
    neck = joint("Yun | neck", base + NECK, [(t, ZERO, turn(t)[1]) for t in times], parent=chest)
    eyelids = [
        (0, 1),
        (0.63, 1),
        (0.927, 0.454),
        (1.143, 0.94),
        (1.421, 0.25),
        (1.762, 0.079),
        (2.13, 0.071),
        (2.516, 1),
        (3.922, 0.934),
        (4.174, 0.18),
        (4.591, 0.094),
        (4.774, 0.84),
        (4.973, 0),
        (6.19, 0.021),
        (6.391, 0.937),
        (6.574, 0),
        (7.476, -0.083),
        (7.73, 0.851),
        (7.91, 0),
        (8.93, 0.019),
        (END, 0.073),
    ]
    attendant(
        "Yun",
        SEAT,
        0,
        rng,
        height=1.69,
        role="dyer",
        coat="riverFlax",
        trim="teal",
        belt="deepBand",
        seated=True,
        plain=True,
        portrait=portrait_at(0, eyelids),
        neck=neck,
        waist=chest,
        separate_arms=True,
    )
    for s, label, part, gesture in ((-1, "pressure", "visage", aching), (1, "search", "hem and shoes", empty_belt)):
        name = "Yun | " + label
        palm = glove(name, s)
        surface = rest_surface(bpy.context.scene.objects["Yun | " + part], OFFSET)
        poses = gesture(palm, surface)
        free_hand(
            name, base, s, poses, "riverFlax", "teal", chest, palm=palm, tied=True, outward=1.653, setback=0.086
        )


def mooring(m, x, y, z, sign):
    """Turned mooring post, ring and an unused length of hemp left coiled."""
    m.lathe(
        "ebony",
        (x, y, z),
        [(0.262, 0), (0.241, 0.101), (0.127, 0.161), (0.114, 0.82), (0.187, 0.85), (0.182, 0.943), (0.064, 1.038)],
        sides=26,
    )
    m.hoop("bronze", (x, y, z + 0.743), 0.131, 0.023, sides=27)
    m.rim("bronze", (x - sign * 0.132, y, z + 0.667), 0.136, 0.019, angle=pi / 2, sides=29)
    for j in range(5):
        m.hoop("sandFlax", (x, y, z + 0.276 + j * 0.055), 0.146, 0.028, sides=23)
    cable = [
        (x - sign * 0.141, y, z + 0.274),
        (x - sign * 0.297, y - 0.17, z + 0.11),
        (x - sign * 0.515, y - 0.183, z + 0.032),
    ]
    for j in range(261):
        angle = j * pi / 26
        r = 0.337 - j * 0.000981
        cable.append(
            (
                x - sign * 0.641 + sign * r * cos(angle),
                y - 0.56 + 0.85 * r * sin(angle),
                z + 0.031 + 0.0027 * cos(8 * angle),
            )
        )
    m.cable("sandFlax", cable, 0.023, sides=8)


def pier(m, p, rng):
    # Plank widths follow the grade break at the stairhead. A high
    # gantry and the roofs far below establish the height of this pier.
    track(
        m,
        p,
        -41,
        -15,
        keys=("elm", "cedar", "elm"),
        span=0.456,
        columns=2,
        apron=2.166,
        base=0.461,
        bevel=0.013,
        split=0.009,
        bed="ebony",
        rng=rng,
    )
    for side in (-1, 1):
        for j, y in enumerate((-38, -33, -27, -23, -19, -15)):
            h = p.elevation(y)
            x = side * 3.571
            m.pole("elm", (x, y, -22), (x, y, h - 0.14), 0.361, 0.273, sides=12)
            m.box("ebony", (x - side * 1.786, y, h - 0.57), (4.83, 0.243, 0.364))
            m.pole("cedar", (x, y, h - 4.13), (x - side * 2.434, y, h - 0.75), 0.129, 0.177)
            if j in (0, 2, 3):
                mooring(m, x, y, h, side)
            if j in (1, 3):
                standard(m, x + side * 0.41, y, h, side, cloth="banner", height=4.11, span=1.227)
        for j in range(6):
            x = side * (15.611 + rng.uniform(0, 10))
            y = -53 + 12.3 * j
            z = -8.41 + rng.uniform(-4.711, 2)
            m.box("old", (x, y, z - 8.4), (10.8, 9.96, 16.8))
            hall(m, (x, y, z), 9.316, 8.416, 4.627, timber="cedar")
            if j % 2 == 0:
                hall(m, (x, y, z + 5.264), 6.71, 6.31, 3.83, timber="teal", lit=True)
        # The hanging ropes on the open side do not cross the landing.
        for start, stop in ((-38, -33), (-33, -27), (-27, -23), (-23, -19), (-19, -15)):
            line = []
            for i in range(17):
                u = i / 16
                y = start + (stop - start) * u
                line.append((side * 3.571, y, p.elevation(y) + 0.763 - 0.36 * sin(pi * u)))
            m.cable("sandFlax", line, 0.036, sides=8)
        for y in (-33, -19, -15):
            m.lathe(
                "elm", (side * 3.571, y, p.elevation(y)), [(0.14, 0), (0.091, 0.86), (0.161, 0.923), (0.031, 1.042)]
            )
    # Two crossbeams, no hull, boarding ladder or occupied mooring.
    for y in (-35.651, -24.313):
        m.box("teal", (0, y, LOW + 5.481), (9.377, 0.355, 0.37))
        for s in (-1, 1):
            column(m, 3.441 * s, y, LOW - 0.012, 5.471, 0.167)
            m.pole("bronze", (3.441 * s, y, LOW + 3.878), (2.221 * s, y, LOW + 5.427), 0.089)
            lantern(m, (2.913 * s, y, LOW + 4.051), 0.993, "lamp", illuminated=True, fringe="teal")
            m.pole("ebony", (s * 2.913, y, LOW + 4.421), (s * 2.913, y, LOW + 5.441), 0.022)
        roof(m, (0, y, LOW + 5.636), 10.261, 2.76, 1.014, frame="teal")


def waiting_hall(m, p, rng):
    # The guard gallery broadens into the sky-lit central room.
    for i in range(106):
        d = -15 + (i + 0.5) * 0.378
        seam = 1.347 * (i % 4 - 1.5)
        for x0, x1 in ((-8.701, seam - 2.371), (seam - 2.371, seam + 2.371), (seam + 2.371, 8.701)):
            m.panel(
                rng.choice(("elm", "elm", "cedar")),
                (0.5 * (x0 + x1), d, TOP - 0.108),
                (x1 - x0 - 0.006, 0.373, 0.216),
                spacing=0.59,
            )
    # Paired inlaid strips follow the floor right up to the seat.
    for s in (-1, 1):
        for d in range(-14, 24):
            x = s * 2.673
            m.box("deepBand", (x, d, TOP + 0.003), (0.286, 0.997, 0.006))
            for offset in (-0.119, 0.119):
                m.box("bronze", (x + offset, d, TOP + 0.007), (0.013, 0.999, 0.003))
            for y in (-0.352, 0, 0.352):
                m.hoop("bronze", (x, d + y, TOP + 0.008), 0.071, 0.006, sides=16)
    m.box("ebony", (0, 5.01, TOP - 0.381), (17.51, 40.21, 0.421))
    m.box("brick", (0, 6, -6.242), (17.41, 37.91, 24.917))
    for i in range(10):
        d = -16.434 + i * 4.468
        z = p.elevation(d)
        m.box("teal", (0, d, TOP + 4.952), (17.774, 0.397, 0.216))
        m.box("bronze", (0, d - 0.006, TOP + 4.817), (16.27, 0.314, 0.076))
        for side in (-1, 1):
            u = side * (4.541 if i < 4 else 6.154)
            if i == 0:
                m.pole("elm", (u, d, -14), (u, d, z - 0.053), 0.372, 0.31)
                m.box("ebony", (u - side * 1.31, d, z - 0.261), (3.361, 1.031, 0.419))
                m.pole("cedar", (u, d, z - 3.19), (u - side * 1.391, d + 1.89, z - 0.47), 0.117)
            column(m, u, d, z - 0.071, TOP + 5.132 - z, 0.21, "emberwood")
            x = u - 0.517 * side
            m.pole("bronze", (x, d, TOP + 3.857), (x, d, TOP + 4.901), 0.026)
            lantern(
                m,
                (x, d, TOP + 3.427),
                0.87 if i < 4 else 1.07,
                "lamp" if i % 3 else "redlamp",
                illuminated=True,
                fringe="teal",
            )
            m.box("elm", (u, d, TOP + 4.614), (1.041, 0.721, 0.44))
            m.box("lacquer", (u, d, TOP + 4.343), (0.711, 0.581, 0.117))
            for sign in (-1, 1):
                m.pole("teal", (u, d, TOP + 3.619), (u + sign * 1.391, d, TOP + 4.879), 0.079, 0.132, sides=6)
            if i < 9:
                x = 8.144 * side
                m.box("teal", (x, d + 2.232, TOP + 4.586), (0.311, 4.473, 0.19))
                screen(m, x, d + 2.234, TOP, 4.461, 0.111, 0.967, pi / 2)
                if i not in (2, 4, 6):
                    for j in range(7):
                        m.box("cedar", (x, d + 0.27 + j * 0.661, TOP + 2.743), (0.118, 0.053, 3.584))
                    m.rim("bronze", (x - 0.08 * side, d + 2.234, TOP + 2.807), 1.473, 0.049, angle=pi / 2, sides=48)
    # The tower above the central hall has its own raised eaves. The main
    # framing aligns with the roof heights used by the walk camera.
    for i in range(3):
        d = -10.191 + 13.275 * i
        roof(m, (0, d, TOP + 5.091), 19.39, 14.64, 1.816 if i != 1 else 2.754, frame="teal")
        m.box("ebony", (0, d, TOP + 5.173), (17.411, 13.313, 0.204))
        if i == 1:
            hall(m, (0, d, TOP + 7.031), 9.72, 7.85, 4.67, timber="teal", lit=True)
    # Bay window open to a courtyard rather than a flat rear wall.
    for side in (-1, 1):
        m.box("putty", (side * 5.971, 24.091, TOP + 2.55), (5.538, 0.362, 5.176))
        column(m, side * 3.11, 23.73, TOP, 4.986, 0.151, "teal")
        for j in range(5):
            m.box("teal", (side * (3.711 + j * 0.841), 23.811, TOP + 2.4), (0.064, 0.131, 4.861))
        m.box("bronze", (side * 5.882, 23.669, TOP + 0.951), (5.21, 0.091, 0.089))
        m.box("amberglass", (side * 5.883, 23.824, TOP + 2.451), (3.961, 0.069, 2.473))
        for j in range(19):
            x = side * (3.916 + j * 0.216)
            m.box("ebony", (x, 23.747, TOP + 2.451), (0.039, 0.079, 2.513))
        for dz in (1.217, 1.571, 2.368, 3.317, 3.68):
            m.box("teal", (side * 5.883, 23.699, TOP + dz), (4.017, 0.061, 0.07))
        for u in (-1.02, 1.02):
            m.rim("bronze", (side * 5.883 + u, 23.644, TOP + 2.443), 0.749, 0.043, sides=37)
        tree(m, (side * 2.68, 28.21, TOP - 0.829), 6.747, rng, species="peach")
    screen(m, 0, 24.161, TOP, 6.391, 0.166, 1.012)
    m.box("old", (0, 29.68, TOP - 1.066), (22.17, 10.871, 0.753))
    hall(m, (0, 37.141, TOP - 2.075), 15.741, 6.71, 5.88, timber="cedar", lit=True)
    for side in (-1, 1):
        for i in range(6):
            d = -12.43 + i * 6.023
            tree(
                m,
                (side * rng.uniform(10.41, 13.77), d, -0.713),
                rng.uniform(11, 15.8),
                rng,
                species="pine",
                full=False,
            )
            if i % 2 == 1:
                teatable(m, side * 6.747, d, TOP, pi / 2, size=0.91)
        for d in (-10.76, 1.36, 8.2, 16.41):
            chair(m, side * 6.71, d, TOP, -pi * 0.5 * side)


def after_sleep(m, rng):
    # Distinguish the city guard pair from the sects by their surviving
    # uniform. No swords, jewellery, signet rings or tied-on pouches.
    positions = [
        (-3.689, -8.637, -0.571, "mender", "sandFlax", "teal"),
        (3.471, -4.228, 0.261, "porter", "deepBand", "riverFlax"),
        (3.366, -1.017, -0.358, "porter", "deepBand", "riverFlax"),
        (-3.696, -0.731, 2.361, "dyer", "mulberry", "hemp"),
        (-3.961, 3.367, 0.962, "porter", "teal", "linen"),
        (4.162, 4.311, 1.533, "mender", "hemp", "mulberry"),
        (3.193, 8.462, -0.671, "porter", "sandFlax", "deepBand"),
        (-4.041, 10.804, 2.662, "dyer", "linen", "teal"),
        (3.77, 13.81, 1.139, "dyer", "indigo", "teal"),
        (-3.743, 16.326, -0.36, "porter", "teal", "sandFlax"),
        (3.293, 18.617, 0.71, "porter", "deepBand", "riverFlax"),
        (-2.732, 20.351, -1.728, "dyer", "hemp", "linen"),
        (2.473, 21.291, 2.079, "dyer", "riverFlax", "teal"),
    ]
    for i, (x, y, yaw, role, coat, trim) in enumerate(positions):
        fallen(
            f"Waiting | {i:02}",
            (x, y, TOP),
            yaw,
            rng,
            role=role,
            coat=coat,
            trim=trim,
            turn=rng.uniform(-1.071, 1.217),
            fold=rng.uniform(-0.79, 0.624),
            together=i % 3 == 0,
            plain=True,
        )
    x, y, z = SEAT
    m.lathe(
        "ebony",
        (x, y + 0.033, z),
        [(0.261, 0.002), (0.254, 0.089), (0.167, 0.279), (0.223, 0.39), (0.251, 0.426)],
        sides=36,
    )
    m.cushion("teal", (x, y + 0.033, z + 0.427), (0.224, 0.221, 0.052), sides=36)
    light(
        "Waiting | reflection", (x + 1.19, y - 1.443, z + 2.019), 6.317, color=(1.033, 0.769, 0.561), landmark=True
    )
    light(
        "Waiting | high window", (x - 0.751, y + 0.931, z + 2.571), 7.741, color=(0.681, 0.837, 1.16), landmark=True
    )
    light("Waiting | guard", (2.731, -1.017, z + 2.13), 5.71, color=(0.983, 0.744, 0.713), landmark=True)


def ascendant_lodge(p, rng):
    watershed(rng, base=-36, radii=(68, 154, 246), heights=(56, 124, 179), terrain="gorge")
    m = Model("Ascendant lodge | a bare sky dock")
    pier(m, p, rng)
    m.build()
    m = Model("Ascendant lodge | the silent gallery")
    waiting_hall(m, p, rng)
    after_sleep(m, rng)
    m.build()
    clip(END, (-0.284, 21.61, 7.612), 3.31, still=3.047)
    wake(rng)
    examine("pier", (1.926, -29.677, LOW + 1.529), (3.671, -26.971, LOW + 0.743), 42.47)
    examine("guard", (1.921, -0.493, TOP + 1.264), (3.551, -0.591, TOP + 0.171), 38.461)
    examine("pouch", (-0.047, 19.896, TOP + 1.363), (-0.31, 21.441, TOP + 0.934), 38.673)
