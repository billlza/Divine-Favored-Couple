"""Another day at the Qingyun forecourt, after the chapter 39 impact."""

from math import sin, cos, tau
from company import attendant, gaze_at
from craft import column, hall, lantern, roof, standard, stone_lamp
from duelist import ACTOR, DURATION, HEIGHT, qingxuan
from garden import tree
from geometry import Model, track, weather
from inspections import examine
from mountains import watershed, distant_grove
from movement import joint, clip
from stonework import boulder

STILL = (0, 0, 0)


def remonstrate(rng):
    xyz = (1.732, 15.633, HEIGHT)
    yaw = gaze_at(*xyz[:2], ACTOR)

    # The raised palm faces away from the speaker. A second, smaller
    # motion catches his sleeve as the pressure in the square subsides.
    def local(x, y, z):
        return (xyz[0] + cos(yaw) * x - sin(yaw) * y, xyz[1] + sin(yaw) * x + cos(yaw) * y, xyz[2] + z)

    arm = joint(
        "Wu Duantian | stop",
        local(0.26, -0.077, 1.101),
        [
            (0, STILL, STILL),
            (2.112, STILL, STILL),
            (2.78, STILL, (-0.817, -0.804, -0.083)),
            (3.127, STILL, (-0.743, -0.837, -0.153)),
            (3.896, STILL, (-1.14, -0.891, 0.117)),
            (4.637, STILL, (-0.951, -0.814, 0.037)),
            (6.341, STILL, (-0.774, -0.711, -0.171)),
            (DURATION, STILL, (-0.587, -0.67, -0.111)),
        ],
    )
    neck = joint(
        "Wu Duantian | glance",
        local(0, 0, 1.432),
        [
            (0, STILL, (0, 0, 0.36)),
            (1.74, STILL, (0.097, -0.031, 0.061)),
            (2.451, STILL, (-0.071, 0.123, 0.17)),
            (3.76, STILL, (0.056, 0, -0.083)),
            (4.72, STILL, (0.097, 0.061, 0.59)),
            (5.733, STILL, (0.087, 0.03, 0.17)),
            (DURATION, STILL, STILL),
        ],
    )
    attendant(
        "Wu Duantian",
        xyz,
        yaw,
        rng,
        role="porter",
        height=1.69,
        coat="linen",
        trim="indigo",
        ranked=True,
        neck=neck,
        together=False,
        wrists={1: arm},
        gesture="rest",
    )


def paving(m, p, rng):
    track(
        m,
        p,
        -39,
        -21,
        columns=8,
        apron=2.11,
        span=0.617,
        keys=("flagstone1", "flagstone2", "flagstone3", "flagstone4"),
        bed="jet",
        rng=rng,
    )
    z = HEIGHT
    m.box("jet", (0, 16, z - 2.141), (77, 74, 4.068))
    # A single stone under the cap keeps its contact height stable.
    # Alternate full and half courses to avoid a grid of straight joints.
    for i in range(-18, 19):
        for j in range(-17, 18):
            x, y = (i + (j % 2) * 0.5) * 1.96, 14.00 + 2 * j
            key = rng.choice(("flagstone1", "flagstone2", "flagstone3", "flagstone4"))
            if abs(x) > 18 and y > 28:
                key = "grey"
            m.panel(
                key, (x, y, z - 0.124), (1.953, 1.992, 0.248), spacing=0.467 if abs(x) < 9 and 3 < y < 19 else 1.019
            )
    for j in range(14):
        a = rng.random() * tau
        crack = []
        for i in range(8):
            r = 3.144 + 0.336 * i
            phase = a + 0.037 * sin(3.0 * i)
            crack.append((r * cos(phase), 13.9 + r * sin(phase), z - 0.008))
        m.cable("ink", crack, 0.017, end_radius=0.0084, sides=4)
    for _ in range(98):
        a = rng.uniform(0, tau)
        r = rng.uniform(3.473, 7.12)
        x = r * cos(a)
        y = 13.9 + r * sin(a)
        size = rng.uniform(0.036, 0.161)
        if abs(x) > 4.44 or y > 14.01:
            boulder(m, "old", (x, y, z - 0.016), (size, size * 0.73, size * 0.411), rng, sides=6)


def gallery(m, rng):
    # Keep the first visit's hall, side wings, elevation and yard axis.
    z = HEIGHT
    hall(m, (0, 49.0, 10.88), 30.0, 12.5, 8.52, lit=True)
    for i in range(8):
        m.box("old", (0, 40.481 + 0.316 * i, z + 0.159 * i - 0.031), (24.1, 0.33, 0.282))
    for side in (-1, 1):
        for y in (9.5, 28.6):
            hall(m, (side * 24.1, y, 9.53), 9.4, 14.1, 4.71, timber="elm", lit=True)
        for i in range(8):
            x = side * 13.761
            y = -12.43 + 6.873 * i
            column(m, x, y, z, 5.731, radius=0.307, timber="lacquer")
            column(m, x + side * 3.84, y, z, 5.731, radius=0.307, timber="lacquer")
            m.box("ebony", (x + side * 1.92, y, z + 5.18), (5.64, 0.314, 0.31))
            lantern(m, (x - side * 0.037, y + 1.361, z + 4.431), 1.417, illuminated=(i % 2 == 0))
            if i < 7:
                m.box("lacquer", (x + side * 1.92, y + 3.421, z + 5.369), (4.841, 6.881, 0.316))
        roof(m, (side * 15.68, 11.61, z + 5.524), 5.567, 50.41, 1.21)
        for i in range(5):
            y = -12.78 + i * 9.871
            standard(m, side * 10.78, y, z, -side, height=5.287)
            stone_lamp(m, side * 6.131, y + 1.732, z, size=1.19)
        for i in range(7):
            y = 4.91 + 2.613 * i + rng.uniform(-0.37, 0.37)
            x = side * rng.uniform(7.44, 8.56)
            attendant(
                f"Witnesses | row {side} {i}",
                (x, y, z),
                gaze_at(x, y, (0.0, 13.9)) + 0.111 * side,
                rng,
                coat=rng.choice(("teal", "brocade", "whiteCloth", "linen")),
                trim="indigo",
                ranked=i % 3 == 0,
                weapon=i % 3 != 1,
            )
        for y in (-19.0, -8.0, 1.7, 22.75, 39.67):
            tree(
                m,
                (side * 11.95, y, z - 0.231),
                rng.uniform(7.3, 10.7),
                rng,
                species="peach" if y < 5 else "pine",
                full=True,
                fine=True,
            )
    for j in range(13):
        a = tau * j / 13
        distant_grove(m, (51.0 * sin(a), 59 * cos(a), 2.1), rng.uniform(9.731, 19.411), rng, 23)


def qingyun_duel(p, rng):
    watershed(rng, base=-19, radii=(74, 157, 239), heights=(67, 126, 159), columns=287, rows=28)
    m = Model("Qingyun | return to the audience terrace")
    paving(m, p, rng)
    m.build()
    m = Model("Qingyun | long gallery and lookouts")
    gallery(m, rng)
    weather(m, "petals", ((-16, 17), (-7, 28), (9.76, 19.171)), 714, 0.027, rng)
    m.build()
    clip(DURATION, (*ACTOR[:2], HEIGHT + 1.21), 4.31, still=3.881)
    qingxuan(rng)
    remonstrate(rng)
    examine("blade", (-1.91, 11.611, 10.734), (-0.316, 14.368, 10.849), 34.3)
    examine("hat", (0.471, 12.817, 9.901), (-0.197, 14.234, 9.737), 32.1)
