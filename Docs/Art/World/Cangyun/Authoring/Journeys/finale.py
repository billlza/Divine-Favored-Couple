"""The two opposite doors and the last bout in the same black-stone arena."""

from math import cos, sin, pi, tau
from mathutils import Vector

from arena import DUST, REST, stands
from company import attendant, gaze_at
from craft import lantern, column
from geometry import Model, light, track, weather
from inspections import examine
from movement import bind, clip, joint, FPS
from orders import rails
from silver_mask import make as fit_mask
from stonework import ring_seal
from travellers import approach

CENTRE = 25.13
END = 19.75
BLOW = 15.417


def doors(m, grate, x, d, s):
    """Two vertical tracks, no moving deck. The chambers continue several
    metres into the dark so a figure can actually stand behind the bars."""
    m.box("ink", (x + s * 5.34, d, 5.35), (0.49, 7.75, 10.86))
    m.box("jet", (x + s * 2.671, d, 10.273), (5.56, 7.227, 0.611))
    for side in (-1, 1):
        m.box("coal", (x + s * 2.67, d + side * 2.913, 5.172), (5.33, 0.71, 10.17))
        m.box("iron", (x + s * 0.484, d + side * 2.673, 9.611), (0.38, 0.18, 17.72))
        for i in range(17):
            m.box("bronze", (x + s * 0.341, d + side * 2.663, 1.471 + i * 1.013), (0.347, 0.194, 0.131))
        lantern(m, (x + s * 1.621, d + side * 2.214, 3.631), 0.693, shade="redlamp")
    for i in range(13):
        y = d + (i - 6) * 0.412
        grate.pole("bronze", (x, y, DUST + 0.032), (x, y, DUST + 0.39), 0.015, 0.126, sides=7)
        for j in range(4):
            grate.pole(
                "bronze",
                (x - s * 0.127, y, 1.441 + j * 2.171),
                (x - s * 0.251, y, 1.441 + j * 2.171),
                0.066,
                sides=8,
            )
    light("Final | entering the light", (x * 0.886, d, 4.226), 9.117, color=(1.0, 0.653, 0.331))
    return joint(
        f"Raise | {s:+}",
        (x, d, DUST),
        [
            (0, REST, REST),
            (0.217, REST, REST),
            (0.541, (0, 0, 0.413), REST),
            (1.241, (0, 0, 2.513), REST),
            (2.875, (0, 0, 5.261), REST),
            (3.114, (0, 0, 5.74), REST),
            (3.21, (0, 0, 5.706), REST),
            (3.5, (0, 0, 5.718), REST),
            (END, (0, 0, 5.718), REST),
        ],
    )


def public_walk(m, p, rng):
    track(
        m,
        p,
        -43.1,
        20.727,
        keys=("midnight", "coal", "coal", "jet"),
        columns=6,
        span=1.23,
        apron=1.094,
        base=0.571,
        bed="jet",
        rng=rng,
    )
    for s in (-1, 1):
        rails(m, p, -42, 18.91, s, apron=0.637, key="coal")
        for i in range(14):
            d = -40.84 + i * 3.414
            z = p.elevation(d)
            x = s * 4.613
            column(m, x, d, z - 6.54, 12.6, 0.451, timber="jet", metal="bronze", stone="obsidian")
            if i < 9:
                m.box("coal", (s * 5.147, d, z + 1.123), (1.25, 3.671, 8.47))
                m.box("midnight", (0, d, z + 5.869), (11.36, 1.737, 0.871))
                for j in range(9):
                    u = (j - 4) * 1.035
                    m.box("bronze", (u, d, z + 5.376), (0.431, 0.396, 0.111))
            if i % 2:
                lantern(m, (s * 3.783, d, z + 2.579), 1.23, shade="redlamp", illuminated=True)
        for i in range(23):
            d = -4.627 + 0.927 * i
            m.box("jet", (s * 3.397, d, p.elevation(d) - 1.547), (0.631, 1.01, 2.57))
            m.box("bronze", (s * 3.44, d, p.elevation(d) - 0.891), (0.79, 0.093, 0.794), 0.171 * i)
    m.panel("midnight", (0, 20.061, 0.676), (6.616, 1.316, 0.774), spacing=0.391)
    m.box("coal", (0, 20.677, -0.337), (6.87, 0.23, 2.71))
    m.box("bronze", (0, 20.713, 1.107), (6.847, 0.317, 0.127))
    for j in range(6):
        d = -32.27 + j * 3.971
        z = p.elevation(d)
        for s in (-1, 1):
            ring_seal(m, (s * 4.357, d, z + 2.741), 1.001, key="bronze", count=7, vertical=True, angle=0.5 * pi)


def floor(m, rng):
    m.lathe("coal", (0, CENTRE, 0), [(29.18, -2.49), (28.7, 0.274), (25.41, 0.984)], sides=111)
    for i in range(-12, 13):
        for j in range(-11, 12):
            x, d = i * 1.947, CENTRE + j * 1.943
            if x * x + (d - CENTRE) ** 2 < 24.274**2:
                key = "sand" if abs(x) < 16.19 else "coal"
                m.panel(
                    key,
                    (x, d, DUST - (0.154 if d < 21 and abs(x) < 3.12 else 0.111)),
                    (1.945, 1.942, 0.221),
                    spacing=0.451,
                )
    for r in (8.941, 9.218, 12.84, 13.17):
        m.hoop("bronze", (0, CENTRE, DUST - 0.043), r, 0.051, sides=86)
    for i in range(47):
        a = tau * i / 47
        r = rng.uniform(5.837, 14.98)
        w = rng.uniform(-1.94, 1.47)
        path = [
            (r * cos(a) + w * t, r * sin(a) + CENTRE + 1.47 * t + 0.1 * sin(3.11 * t), DUST - 0.014)
            for t in (0, 0.17, 0.31, 0.643, 0.78, 1)
        ]
        m.cable("cinder", path, 0.0311, end_radius=0.01, sides=4)
    for i in range(117):
        a = tau * i / 117
        if abs(sin(a)) < 0.21 or abs(cos(a)) < 0.237:
            continue
        x = 17.853 * cos(a)
        d = CENTRE + 17.853 * sin(a)
        m.box("obsidian", (x, d, DUST + 0.519), (0.986, 0.31, 1.073), a + pi / 2)
        m.pole("bronze", (x, d, DUST + 1.011), (x, d, DUST + 1.346), 0.081, 0.037, sides=7)


def figure_fall(scene, root, feet, meshes, landing):
    """Solve floor contact for each tick of Tang's fall using his actual
    head, shoulders, hair, feet and robe. Allow a single low rebound."""
    from action_contact import local, at
    from garment import sculpt, seated_fold, collapse_weight, draped_local

    (hem,) = [m for m in meshes if m.name == "Tang Er | hem and shoes"]
    sculpt(hem, seated_fold, lambda tick: collapse_weight(tick / FPS), scene.frame_end)

    collapse = joint(
        "Tang | lost footing",
        landing,
        [
            (0, REST, REST),
            (BLOW, REST, REST),
            (15.583, (0.128, 0.01, 0), (0.027, 0.281, -0.067)),
            (15.875, (0.361, 0.091, 0), (0.191, 0.756, -0.139)),
            (16.166, (0.711, 0.031, 0), (0.103, 1.441, -0.133)),
            (16.291, (0.731, 0.039, 0), (0.061, 1.512, -0.106)),
            (16.417, (0.753, 0.037, 0), (0.017, 1.429, -0.092)),
            (16.631, (0.786, 0.037, 0), (0.027, 1.554, -0.103)),
            (END, (0.786, 0.037, 0), (0.027, 1.554, -0.103)),
        ],
    )
    # The hips drop between two feet that are still planted. Dynamic
    # floor correction includes the deformed hem, not its standing cone.
    hips = joint(
        "Tang | knees give way",
        landing,
        [
            (i / FPS, (0, 0, -0.126 * (1.784 / 1.69) * collapse_weight(i / FPS)[0]), REST)
            for i in range(scene.frame_end)
        ],
        parent=collapse,
    )
    bind(root, hips)
    for side, pivot in feet.items():
        ankle = joint(
            f"Tang | heel {side}",
            (landing[0], landing[1] - 0.11 * side, landing[2] + 0.094),
            [
                (0, REST, REST),
                (BLOW, REST, REST),
                (15.756, (0, -0.013 * side, 0), (0.017 * side, -0.161, 0.177 * side)),
                (16.122, (0.036, -0.033 * side, -0.029), (0.107 * side, -0.347, -0.083 * side)),
                (16.34, (0.037 - 0.012 * side, -0.042 * side, -0.048), (0.073 * side, 0.014, -0.233 * side)),
                (16.71, (0.106 - 0.035 * side, -0.046 * side, -0.046), (0.13 * side, -0.037, -0.181 * side)),
                (END, (0.106 - 0.035 * side, -0.046 * side, -0.046), (0.13 * side, -0.037, -0.181 * side)),
            ],
            parent=collapse,
        )
        bind(pivot, ankle)
    patches = [(o, local(o)) for o in meshes if o != hem]
    scene.frame_set(1 + round(BLOW * FPS))
    floor_z = min(at(o, coords)[:, 2].min() for o, coords in patches)
    correction = []
    for frame in range(1 + round(BLOW * FPS), 1 + round(16.85 * FPS)):
        scene.frame_set(frame)
        h = min(at(o, coords)[:, 2].min() for o, coords in patches)
        h = min(h, at(hem, draped_local(hem))[:, 2].min())
        correction.append((frame, landing[2] + floor_z - h))
    for frame, height in correction + [(scene.frame_end, correction[-1][1])]:
        collapse.location.z = height
        collapse.keyframe_insert(data_path="location", index=2, frame=frame)
    scene.frame_set(scene["chapter_still"])


def tang(rng):
    import bpy

    xyz = (20.631, 25.257, DUST)
    mark = (1.831, 25.257, DUST)
    body, feet, yaw = approach("Tang", xyz, mark, 1.33, 14.231, 31, lift=0.117)
    x, d, z = xyz
    bend = joint(
        "Tang | loss of balance",
        (x, d, z + 1.024),
        [
            (0, REST, REST),
            (BLOW, REST, REST),
            (15.584, REST, (0.121, -0.29, 0.141)),
            (15.863, REST, (0.086, -0.391, 0.23)),
            (16.084, REST, (0.094, -0.281, 0.234)),
            (16.221, REST, (0.151, 0.139, 0.114)),
            (16.389, REST, (0.163, -0.071, 0.196)),
            (16.624, REST, (0.087, 0.218, 0.204)),
            (END, REST, (0.087, 0.218, 0.204)),
        ],
        parent=body,
    )
    neck = joint(
        "Tang | survey the stands",
        (x, d, z + 1.497),
        [
            (0, REST, REST),
            (3.491, REST, (0, -0.11, 0.081)),
            (6.73, REST, (0.013, -0.13, 0.61)),
            (9.37, REST, (-0.027, -0.19, -0.47)),
            (13.911, REST, (0.057, 0.016, 0.081)),
            (15.38, REST, REST),
            (15.721, REST, (0.079, 0.221, 0.127)),
            (16.25, REST, (0.17, -0.461, 0.341)),
            (16.813, (0.004, 0, 0), (0.171, -0.205, 0.241)),
            (END, (0.004, 0, 0), (0.171, -0.205, 0.241)),
        ],
        parent=bend,
    )
    cuff = joint(
        "Tang | left palm",
        (x - 0.081, d - 0.281, z + 1.176),
        [
            (0, REST, REST),
            (11.631, REST, REST),
            (14.1, REST, (0.037, 0.347, 0.151)),
            (15.317, REST, (0.049, 1.246, 0.251)),
            (15.612, REST, (0.18, 1.739, 0.079)),
            (16.071, REST, (0.197, 0.713, -0.413)),
            (16.332, REST, (-0.031, 0.47, -0.639)),
            (16.76, REST, (-0.251, -0.591, -0.378)),
            (END, REST, (-0.251, -0.591, -0.378)),
        ],
        parent=bend,
    )
    loose = joint(
        "Tang | trailing sleeve",
        (x - 0.083, d + 0.267, z + 1.214),
        [
            (0, REST, REST),
            (BLOW, REST, REST),
            (15.601, REST, (0.364, 0.341, 0.069)),
            (15.841, REST, (0.781, 0.471, -0.36)),
            (16.169, REST, (0.344, 0.133, -0.361)),
            (16.423, REST, (0.633, 0.056, -0.197)),
            (16.827, REST, (1.19, -0.77, -1.03)),
            (END, REST, (1.19, -0.77, -1.03)),
        ],
        parent=bend,
    )
    pieces = attendant(
        "Tang Er",
        xyz,
        yaw,
        rng,
        role="porter",
        coat="peacockCloth",
        trim="silkHem",
        brocade=True,
        ranked=True,
        height=1.784,
        together=False,
        feet=feet,
        neck=neck,
        wrists={1: cuff, -1: loose},
        waist=bend,
        gesture="rest",
    )
    for piece in pieces:
        if not piece.parent:
            bind(piece, body)
    figure_fall(bpy.context.scene, body, feet, pieces, mark)


def host(rng):
    x, d, z = 5.443, 20.841, 2.417
    m = Model("Announcer | bronze gallery")
    m.lathe(
        "obsidian",
        (x, d, z),
        [(0.727, -1.54), (1.369, -1.127), (1.871, -0.371), (1.891, -0.07), (1.95, -0.013)],
        sides=14,
    )
    m.hoop("bronze", (x, d, z - 0.047), 1.901, 0.071, sides=49)
    m.hoop("gold", (x, d, z - 0.089), 1.921, 0.031, sides=49)
    m.hoop("bronze", (x, d, z - 0.411), 1.847, 0.046, sides=49)
    m.hoop("ebony", (x, d, z + 0.657), 1.733, 0.063, sides=49)
    for i in range(43):
        a = tau * i / 43
        m.cushion(
            "bronze", (x + 1.901 * cos(a), d + 1.901 * sin(a), z - 0.209), (0.041, 0.041, 0.046), loops=4, sides=7
        )
    for j in range(12):
        a = tau * j / 12
        if j not in (4, 5, 6):
            m.pole(
                "bronze",
                (x + 1.683 * cos(a), d + 1.683 * sin(a), z - 0.096),
                (x + 1.731 * cos(a), d + 1.731 * sin(a), z + 0.651),
                0.043,
                sides=8,
            )
    m.build()
    neck = joint(
        "Host | sudden silence",
        (x, d, z + 1.526),
        [
            (0, REST, (0, 0.13, 0)),
            (1.2, REST, (0.17, -0.11, -0.831)),
            (2.91, REST, (0, 0.09, 0.431)),
            (6.417, REST, (0.139, 0.007, -0.071)),
            (11.171, REST, (0.071, 0.13, -0.61)),
            (14.671, REST, (0.154, 0.179, 0.21)),
            (15.834, REST, (-0.057, 0.34, 0.21)),
            (17.391, REST, (-0.057, 0.34, 0.21)),
            (18.516, REST, (0.27, -0.12, -0.231)),
            (END, REST, (0.061, -0.127, -0.35)),
        ],
    )
    wrist = joint(
        "Host | calls the result",
        (x - 0.167, d - 0.211, z + 1.184),
        [
            (0, REST, REST),
            (1.317, REST, (0.52, 1.87, -0.181)),
            (2.771, REST, (0.18, 0.41, -0.47)),
            (13.187, REST, (0.14, 0.21, -0.37)),
            (15.661, REST, (0.313, 1.38, -0.712)),
            (17.673, REST, (0.313, 1.38, -0.712)),
            (18.361, REST, (0.641, 2.223, -0.174)),
            (END, REST, (0.613, 1.94, -0.197)),
        ],
    )
    attendant(
        "Host",
        (x, d, z),
        gaze_at(x, d, (-0.3, 24.73)),
        rng,
        role="porter",
        coat="mulberry",
        trim="gold",
        height=1.81,
        ranked=True,
        together=False,
        neck=neck,
        wrists={1: wrist},
        gesture="rest",
    )


def stroke():
    # A short visual convention for the nearly instant decision. The
    # start is measured from the skinned index pad at full extension.
    m = Model("Final | fingertip light")
    a, b = Vector((-0.838, 24.796, 2.561)), Vector((1.694, 25.248, 2.556))
    for j in range(7):
        path = []
        first = len(m.points)
        for i in range(33):
            t = i / 32
            w = 0 if j == 0 else (0.021 + 0.007 * j) * sin(t * pi)
            path.append(a.lerp(b, t) + w * Vector((0, sin(9 * t + 2 * j), cos(11 * t + 2 * j))))
        m.cable("fingerLight", path, 0.009 if j else 0.023, end_radius=0.003, sides=6)
        for i in range(first, len(m.points)):
            m.chart[i] = (m.points[i][0] - a.x, j / 7)
    m.build()


def arena_final(p, rng):
    clip(END, (0, CENTRE, 5.074), 34.831, still=15.417)
    fit_mask()
    m = Model("Final | two gates and public steps")
    stands(m, rng, cy=CENTRE, portcullis=doors)
    public_walk(m, p, rng)
    floor(m, rng)
    weather(m, "embers", ((-19, 18), (8.7, 39.2), (1.4, 12.36)), 321, 0.016, rng)
    m.build()
    host(rng)
    tang(rng)
    stroke()
    light("Final | one finger", (-2.67, 23.18, 3.917), 4.92, color=(0.589, 0.827, 1.396), landmark=True)
    light("Final | the other side", (3.837, 26.91, 4.114), 5.017, color=(1.216, 0.523, 0.183), landmark=True)
    light("Final | gallery", (4.036, 19.017, 4.053), 4.761, color=(1.433, 0.741, 0.286))
    examine("doors", (0.16, 0.413, 6.817), (-0.13, 9.84, 5.643), 62.54)
    examine("last", (-0.066, 24.476, 2.881), (-1.44, 24.941, 2.546), 37.77)
