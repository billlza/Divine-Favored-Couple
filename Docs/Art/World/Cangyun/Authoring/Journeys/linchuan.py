"""Night over Linchuan. The rising approach, the meeting at the
foot of the hill and the two encounters on the ridge form one walk.
"""

from math import sin, cos, pi, tau
from mathutils import Vector
from random import Random

from arm_ik import free_hand
from palm_fit import frame, glove, sample
from burial import coffin
from civilian import person
from company import attendant
from craft import column, roof
from earth import block
from felines import rigid
from garden import tree, blades, tuft
from geometry import Model, light, track
from inspections import examine
from lettering import lettering
from mountains import watershed, distant_grove
from movement import clip, joint, FPS
from night_blade import BASE, END, HIT, counter
from night_crow import descent
from stonework import ring_seal, boulder

ZERO = (0, 0, 0)
ALTAR = Vector((0.161, 22.677, BASE))
SCALE = 1.627
SEATED = -31.267


def lamp(m, x, y, z, h, *, dim=False):
    m.lathe(
        "midnight",
        (x, y, z),
        [(0.233, -0.074), (0.212, 0.063), (0.084, h * 0.463), (0.237, h * 0.566), (0.217, h * 0.618)],
        sides=8,
    )
    m.lathe("redlamp" if dim else "lamp", (x, y, z + h * 0.613), [(0.126, 0.011), (0.148, h * 0.221)], sides=8)
    for j in range(4):
        u = x + 0.117 * (1 if j % 2 else -1)
        d = y + 0.117 * (1 if j < 2 else -1)
        m.pole("iron", (u, d, z + h * 0.599), (u, d, z + h * 0.851), 0.021, sides=6)
    m.lathe(
        "midnight",
        (x, y, z + h * 0.844),
        [(0.293, 0), (0.297, 0.041), (0.094, 0.107), (0.049, 0.187), (0.009, 0.219)],
        sides=8,
    )
    if not dim:
        light("Cemetery | path", (x, y, z + h * 0.704), 1.918, color=(1.218, 0.517, 0.173))


def monument(m, x, y, z, rng, fine):
    """Bevelled wet plinth, shoulder stones, offering table and flower urns."""
    tone = rng.choice(("obsidian", "midnight", "coal", "obsidian"))
    h = rng.uniform(0.84, 1.412)
    w = rng.uniform(0.617, 0.77)
    m.box("grey", (x, y, z - 0.091), (1.563, 1.612, 0.334))
    m.box(tone, (x, y, z + 0.103), (1.389, 1.459, 0.159))
    m.box("wet", (x, y + 0.553, z + 0.237), (1.166, 0.307, 0.187))
    m.box(tone, (x, y + 0.554, z + h * 0.5 + 0.271), (w, 0.16, h))
    m.box("ink", (x, y + 0.467, z + h * 0.5 + 0.273), (w - 0.073, 0.026, h - 0.077))
    m.box("grey", (x, y + 0.541, z + h + 0.257), (w + 0.061, 0.247, 0.072))
    for side in (-1, 1):
        a = x + side * (w / 2 + 0.071)
        m.box("midnight", (a, y + 0.546, z + 0.391), (0.14, 0.196, 0.324))
        m.cushion(tone, (a, y + 0.534, z + 0.56), (0.079, 0.081, 0.061), loops=4, sides=7)
    if not fine:
        return
    m.box("obsidian", (x, y - 0.277, z + 0.233), (0.711, 0.36, 0.116))
    m.box("silver", (x, y + 0.441, z + 0.794), (0.021, 0.016, 0.351))
    for j in range(5):
        m.box("pale", (x + 0.017, y + 0.424, z + 0.647 + j * 0.069), (0.097, 0.008, rng.uniform(0.01, 0.022)))
    for s in (-1, 1):
        if rng.random() < 0.79:
            u = x + 0.237 * s
            m.lathe(
                "celadon",
                (u, y - 0.311, z + 0.291),
                [(0.044, 0), (0.061, 0.054), (0.021, 0.132), (0.033, 0.167)],
                sides=13,
            )
            for k in range(4):
                a = 0.316 + 1.971 * k
                bloom = (u + 0.099 * cos(a), y - 0.31 + 0.081 * sin(a), z + 0.594 + rng.uniform(-0.074, 0.079))
                m.pole("reed", (u, y - 0.311, z + 0.438), bloom, 0.004, sides=5)
                colour = "hemp" if rng.random() > 0.39 else "saffron"
                for i in range(5):
                    angle = i * tau / 5
                    m.cushion(
                        colour,
                        (bloom[0] + 0.024 * cos(angle), bloom[1] + 0.024 * sin(angle), bloom[2]),
                        (0.026, 0.016, 0.023),
                        loops=3,
                        sides=5,
                    )
    if rng.random() < 0.67:
        m.lathe("bronze", (x, y - 0.241, z + 0.29), [(0.077, 0), (0.098, 0.062), (0.092, 0.079)])
        for i in (-1, 0, 1):
            tip = (x + i * 0.063, y - 0.241, z + 0.719)
            m.pole("cedar", (x + i * 0.031, y - 0.241, z + 0.346), tip, 0.004, sides=5)
            m.cushion("redlamp", tip, (0.006, 0.006, 0.011), loops=3, sides=4)


def approach(p, rng):
    watershed(rng, base=-28, radii=(87, 168, 299), heights=(61, 123, 192), terrain="gorge", columns=249, rows=25)
    m = Model("Linchuan | terraces and slope")
    track(
        m,
        p,
        -49,
        -11,
        keys=("grey", "shale", "wet", "old"),
        span=0.497,
        columns=5,
        apron=1.147,
        split=0.009,
        base=0.489,
        bevel=0.012,
        bed="cement",
        rng=rng,
    )
    # Long courses of stepped earth outside the uninterrupted central grade.
    for j in range(23):
        y = -46.873 + j * 2.973
        d = min(y, -11)
        h = p.elevation(d)
        m.box("earth", (0, y, h - 4.931), (69.147, 3.067, 8.871))
        for s in (-1, 1):
            bank = p.edge(d, s)
            x = bank + s * 17.361
            z = h - 0.131
            m.box("moss", (x, y, z - 0.541), (33.351, 3.067, 1.027))
            if j % 2 == 0 and y < -12:
                lamp(m, bank + s * 0.673, y, h, 1.273)
            for k in range(7):
                a = bank + s * (2.347 + 2.339 * k)
                if -34 < y < -29 and s < 0 and k < 2:
                    continue
                if -14 < y < 11 and s < 0 and k < 3:
                    continue
                if y > -12 and k < 2:
                    continue
                if rng.random() < 0.81:
                    monument(m, a, y, z, rng, k <= 2 and j % 2 == 0)
                if k < 4:
                    for i in range(3):
                        blades(
                            m,
                            (a + rng.uniform(-1, 1), y - 0.876 + rng.uniform(-0.31, 0.03), z - 0.041),
                            rng.uniform(0.21, 0.513),
                            rng,
                            stems=6,
                        )
            if j % 3 == 1:
                tree(m, (bank + s * 17.918, y, h - 0.721), rng.uniform(6.8, 13.71), rng, species="pine", full=False)
                distant_grove(m, (x + s * 3.67, y, h - 0.69), 12.2, rng, 14)
    # Even after turning away from the battle the city is visible far below.
    for i in range(-6, 7):
        block(
            m,
            i * 13.631,
            -68.316 + rng.uniform(-9, 7),
            -39,
            10.37,
            9.21,
            rng.randint(6, 14),
            rng,
            frontage_distance=0,
        )
    y = -38.071
    z = p.elevation(y)
    x = p.centre(y)
    for s in (-1, 1):
        column(m, x + s * 3.131, y, z - 0.38, 5.31, 0.217, "midnight", "bronze", "grey")
        m.box("concrete", (x + 4.791 * s, y, z + 0.829), (3.28, 0.471, 2.357))
        m.box("wet", (x + 4.791 * s, y, z + 2.029), (3.398, 0.673, 0.197))
        light("Threshold | tablet", (x + 2.24 * s, y - 1.41, z + 2.961), 7.291)
    m.box("obsidian", (x, y, z + 4.39), (7.11, 0.479, 1.038))
    lettering(m, "临川公墓", (x, y - 0.262, z + 4.39), 0.681, "lamp")
    roof(m, (x, y, z + 4.891), 8.341, 3.24, 1.267, frame="midnight")
    m.build()


def briefing(m, p, rng):
    z = p.elevation(SEATED)
    x = -3.793
    m.box("grey", (x, SEATED, z - 0.513), (4.215, 3.241, 1.029))
    m.box("wet", (x, SEATED + 0.113, z + 0.391), (2.513, 0.677, 0.12))
    for j in (-1, 1):
        m.box("midnight", (x + j * 0.977, SEATED + 0.147, z + 0.191), (0.27, 0.57, 0.382))
        a = x + j * 0.526
        person(
            "Hunter at rest " + str(j),
            (a, SEATED, z),
            -0.138 * j,
            rng,
            role="porter",
            height=1.69,
            coat="seaThread" if j == 1 else "tailoredWool",
            look=(0.129, 0.046, -0.483) if j == 1 else (0.093, -0.059, 0.291),
            trim="slateGlass",
            seated=True,
            pose="at_rest",
            eased=True,
            hood=j == 1,
        )
    # A folded dossier laid open between them. The placement is a visual
    # bridge to the uphill path, not a claim about the room in chapter 157.
    for i in range(5):
        m.box(
            "hemp", (x + i * 0.007, SEATED - 0.073, z + 0.454 + i * 0.004), (0.237, 0.306, 0.004), 0.127 - i * 0.048
        )
    m.box("ink", (x - 0.061, SEATED - 0.019, z + 0.474), (0.087, 0.109, 0.003))
    for j in range(8):
        m.box("slateGlass", (x + 0.054, SEATED + j * 0.028 - 0.183, z + 0.475), (0.086, 0.003, 0.003))
    light(
        "Hill foot | lamplight",
        (x + 0.43, SEATED - 1.43, z + 1.94),
        5.618,
        color=(0.841, 0.91, 1.17),
        landmark=True,
    )
    examine("task", (x + 0.841, SEATED - 3.147, z + 1.294), (x, SEATED, z + 0.636), 34.4)


def ridge(m, p, rng):
    z = BASE
    m.box("moss", (0, 14.281, z - 1.464), (48.89, 50.467, 2.551))
    for i in range(22):
        d = -10.031 + i * 1.94
        for k in range(-4, 5):
            x = k * 1.89
            m.panel(
                rng.choice(("wet", "shale", "wet", "wornFloor")),
                (x, d, z - 0.17),
                (1.884, 1.934, 0.34),
                spacing=0.449,
            )
    for s in (-1, 1):
        for j in range(14):
            y = -10.217 + j * 3.341
            if j % 2 == 0:
                lamp(m, s * 7.87, y, z, 0.919, dim=j > 6)
            for i in range(6):
                x = s * rng.uniform(8.627, 13.32)
                boulder(
                    m,
                    "coal",
                    (x, y + rng.uniform(-1.61, 1.23), z - 0.161),
                    (rng.uniform(0.416, 1.437), 0.89, rng.uniform(0.387, 1.38)),
                    rng,
                )
                tuft(m, (x, y, z + 0.137), (1.137, 1.39, 0.97), rng, density=15)
            if j % 2 == 0:
                tree(
                    m,
                    (s * (10.638 + rng.uniform(-0.216, 2.943)), y, z - 0.37),
                    rng.uniform(6.23, 12.813),
                    rng,
                    species="pine",
                    full=False,
                )
        for d in (-8.39, -2.71, 3.17, 11.279, 16.91):
            if s > 0:
                monument(m, 5.946, d, z, rng, True)
                lamp(m, 4.468, d, z, 1.187)
                for k in range(5):
                    blades(m, (5.41 + k * 0.21, d - 1.067, z), 0.353, rng, stems=7)
    for j in range(-8, 9):
        x = j * 1.796
        y = 31.136 + 1.473 * sin(j * 7.611)
        h = BASE + 0.867 + rng.uniform(0.17, 1.21)
        boulder(m, "coal", (x, y, BASE - 0.71), (1.8, 2.55, h - BASE + 1.481), rng)
        if j % 2:
            tree(m, (x, y, h - 0.816), rng.uniform(7.111, 11.79), rng, full=False)
    # A broad bank of cold moonlight and two warm low sources reveal
    # the two different black materials without bleaching the sky.
    light("Ridge | moon", (-6.716, 6.119, z + 5.713), 23.673, color=(0.413, 0.656, 1.33), landmark=True)
    light("Ridge | steel", (-2.95, 3.184, z + 2.728), 7.641, color=(1.18, 0.691, 0.27), landmark=True)
    for y in (-6.347, 0.171, 8.491, 16.677):
        light("Ridge | side", (-7.181, y, z + 2.071), 5.1, color=(0.712, 0.413, 0.27))
    examine("claw", (-1.814, 2.843, z + 2.37), (-4.696, 5.71, z + 2.239), 53.7)


def invocation_arms(step, root):
    """Reach from below the sash, turn both palms, draw the seal back.
    Anchor each cuff at its animated elbow, with the shoulder on the spine.
    """
    for side in (-1, 1):

        def pose(x, y, z, tip, roll):
            aim = (side * tip, -1, roll)
            return Vector((side * x, y, z)), frame(aim, (-side, -0.19, -0.53))

        start = pose(0.297, -0.158, 0.823, 0.11, -1.27)
        lift = 9.456 + 0.291 * side
        keys = [
            (0, start),
            (lift, start),
            (lift + 0.917, pose(0.432, -0.289, 1.072, 0.47, -0.23)),
            (lift + 2.08, pose(0.493, -0.398, 1.393, 0.39, 0.26)),
            (lift + 3.119, pose(0.328, -0.456, 1.623, 0.07, 0.55)),
            (13.796, pose(0.164, -0.48, 1.429, 0.039, 0.37)),
            (14.13, pose(0.147, -0.549, 1.374, -0.041, 0.149)),
            (15.177, pose(0.244, -0.473, 1.279, 0.013, -0.284)),
            (END, pose(0.263, -0.322, 1.073, 0.069, -0.58)),
        ]
        name = f"Liang | binding {side:+}"
        poses = [sample(keys, i / FPS) for i in range(1 + round(END * FPS))]
        palm = glove(name, side, role="porter", gesture="play")
        free_hand(
            name,
            step,
            side,
            poses,
            "deepBand",
            "bronze",
            root,
            role="porter",
            palm=palm,
            phase=1.137 * side,
            setback=0.091,
            outward=1.151,
        )


def invocation(m, rng):
    x, y, z = ALTAR
    coffin("Liang | bronze coffin", ALTAR, -0.143, scale=SCALE, bronze=True)
    step = ALTAR + Vector((0, 0.081, SCALE * 0.957 + 0.009))
    # His shoulders and two sleeve bindings move on separate tracks.
    root = joint(
        "Liang | spine",
        step + Vector((0, 0, 0.983)),
        [
            (t, ZERO, (dip, 0.016 * turn, turn))
            for t, dip, turn in (
                (0, 0.171, -0.135),
                (8.631, 0.167, -0.129),
                (11.637, 0.079, -0.087),
                (13.23, -0.049, 0.066),
                (14.67, -0.019, 0.046),
                (16.427, 0.078, -0.103),
                (END, 0.04, -0.156),
            )
        ],
    )
    neck = joint(
        "Liang | neck",
        step + Vector((0, -0.019, 1.433)),
        [
            (t, ZERO, (tilt, 0, yaw))
            for t, tilt, yaw in (
                (0, 0.318, -0.017),
                (9.372, 0.311, -0.031),
                (10.718, 0.039, -0.194),
                (12.112, -0.121, 0.079),
                (14.25, 0.031, 0.137),
                (14.931, 0.111, -0.068),
                (END, 0.113, -0.141),
            )
        ],
        parent=root,
    )
    attendant(
        "Liang",
        step,
        0,
        rng,
        height=1.69,
        role="porter",
        coat="deepBand",
        belt="mulberry",
        trim="bronze",
        brocade=True,
        tint="linen",
        ranked=True,
        neck=neck,
        waist=root,
        separate_arms=True,
        together=False,
    )
    invocation_arms(step, root)
    m1 = Model("Liang | grey whiskers")
    for i in range(79):
        u = (i - 39) / 39
        start = Vector((u * 0.049, -0.097 + 0.043 * u * u, 1.479 + 0.024 * u * u))
        line = [start]
        for j in range(1, 10):
            q = j / 9
            line.append(
                start
                + Vector(
                    (
                        0.011 * q * sin(u * 5.174 + q),
                        -0.067 * q - 0.024 * sin(pi * q),
                        -q * (0.157 + 0.061 * cos(2.12 * u) + rng.uniform(-0.004, 0.004)),
                    )
                )
            )
        m1.cable("linen" if i % 2 == 0 else "hemp", line, 0.00213, end_radius=0.00051, sides=4)
    rigid(m1, step, 0, 1, neck)
    for layer, r in enumerate((1.287, 1.693, 2.416, 3.161)):
        name = f"Invocation | wheel {layer}"
        m1 = Model(name)
        vertical = layer < 2
        origin = ALTAR + Vector((0, 0.611, 2.753)) if vertical else ALTAR + Vector((0, 0, 0.053 + 0.079 * layer))
        ring_seal(
            m1,
            ZERO,
            r,
            key="sealBlue" if layer % 2 == 0 else "gilt",
            count=24 + 3 * layer,
            vertical=vertical,
            broken=0.119,
        )
        keys = []
        for i in range(round(END * FPS) + 1):
            t = i / FPS
            k = max(0, t - 9.171)
            a = (-1) ** layer * (0.613 * k + 0.444 * sin(0.513 * k))
            keys.append((t, (0, 0, 0.089 * sin(k * 2.631 + layer)), (0, a, 0) if vertical else (0.013, 0.021, a)))
        motion = joint(
            name + " | spin", origin, keys, appearance=(9.19 + 0.487 * layer, 10.16 + 0.641 * layer, END, END)
        )
        rigid(m1, origin, 0, 1, motion)
    for i in range(12):
        a = i * tau / 12
        u = x + 3.837 * cos(a)
        v = y + 3.837 * sin(a)
        if v > 19.771:
            m.lathe(
                "obsidian",
                (u, v, z),
                [(0.213, 0.0), (0.227, 0.123), (0.157, 0.161), (0.131, 1.139), (0.233, 1.311)],
                sides=8,
            )
            m.cushion("afterglow", (u, v, z + 1.373), (0.102, 0.101, 0.154), loops=8, sides=13)
            light("Altar | reflection", (u, v, z + 1.631), 1.971, color=(0.234, 0.69, 0.91))
    light("Altar | return", (x + 0.791, y - 1.391, z + 3.644), 5.193, color=(1.117, 0.643, 0.397), landmark=True)
    examine("bronze", (-1.17, 18.332, z + 2.617), (x, y, z + 2.177), 51.116)


def linchuan(p, rng):
    clip(END, (0, 5.017, BASE + 3.471), 28.671, still=HIT)
    approach(p, rng)
    m = Model("Linchuan | watch at the foot of the hill")
    briefing(m, p, rng)
    m.build()
    m = Model("Linchuan | ridge of wet slate")
    ridge(m, p, rng)
    m.build()
    # Portrait details must not reseed the fight, or vice versa.
    descent(counter(Random("linchuan.counter")), Random("linchuan.dive"))
    m = Model("Linchuan | watchfires")
    invocation(m, rng)
    m.build()
