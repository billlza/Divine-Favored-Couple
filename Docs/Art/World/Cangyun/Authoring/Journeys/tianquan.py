"""Tianquan. The exam crowd fills the low street below the raised stage.
A single ramp reaches both the round gate and the sword confrontation.
"""

from math import pi, sin, cos
import bpy
from mathutils import Vector

from assistance import support_pair, YAW, TURN
from company import attendant, gaze_at
from craft import column, hall, lantern, moon_gate, roof, screen, standard
from crowd import standing
from felines import rigid
from garden import tree
from geometry import Model, light, track, weather
from giant import visitor, withdraw, END
from inspections import examine
from mountains import watershed
from movement import clip
from recovery import ORIGIN
from stonework import ring_seal

LOW = 1.326
TOP = 2.731


def stair_post(m, x, y, z):
    """A short stone baluster with two collars and a cap around the sloping rail."""
    m.lathe(
        "limestone", (x, y, z),
        [(0.247, -0.31), (0.247, 0.074), (0.213, 0.121),
         (0.153, 0.156), (0.137, 0.836), (0.181, 0.912), (0.181, 1.051),
         (0.154, 1.108), (0.092, 1.137), (0.028, 1.154)], sides=16,
    )
    for base, radius in ((0.15, 0.153), (0.878, 0.184), (1.044, 0.182)):
        m.lathe(
            "bronze", (x, y, z + base),
            [(radius, 0), (radius + 0.012, 0.012), (radius + 0.012, 0.032), (radius, 0.041)],
            sides=16,
        )


def approach(m, p, rng):
    # Sloping centre under the traveller. Shorter courses at the foot
    # of the steps leave the narrow slate joints visible in perspective.
    track(
        m,
        p,
        -52,
        -12,
        keys=("grey", "old", "grey", "shale"),
        columns=7,
        span=0.971,
        apron=0.59,
        base=0.336,
        bed="brick",
        rng=rng,
    )
    track(
        m,
        p,
        -12,
        -6,
        keys=("grey", "old", "grey"),
        columns=4,
        span=0.487,
        apron=0.391,
        base=0.429,
        bed="brick",
        rng=rng,
    )
    for a, b in p.bands(-58, -12, 1.491):
        corners = [(x, y, p.elevation(y) - 0.024) for x, y in ((-35, a), (35, a), (35, b), (-35, b))]
        m.slab("brick", corners, -0.187, bevel=0.009)
    for sign in (-1, 1):
        for i in range(12):
            y = -12 + (i + 0.5) / 2
            high = LOW + (i + 1) * (TOP - LOW) / 12
            m.box("old", (sign * 9.21, y, high - 0.91), (14.31, 0.49, 1.82))
            m.box("bronze", (sign * 9.21, y - 0.233, high - 0.039), (14.31, 0.041, 0.016))
        for y in (-11.41, -8.963, -6.37):
            x = sign * 2.313
            stair_post(m, x, y, p.elevation(y))
        a = (sign * 2.313, -11.41, p.elevation(-11.41) + 1.03)
        b = (sign * 2.313, -6.37, p.elevation(-6.37) + 1.03)
        m.pole("bronze", a, b, 0.069, sides=12)
        standard(m, sign * 3.71, -6.41, TOP - 0.113, sign, cloth="banner", height=5.511, span=1.371)
        # Staggered spectator awnings open on the inside of the square.
        for i in range(4):
            x = sign * (15.54 + rng.uniform(-0.836, 0.537))
            d = -40 + 7.43 * i
            for edge in (-1, 1):
                for j in (-1, 1):
                    m.pole(
                        "cedar",
                        (x + j * 2.503, d + edge * 3.241, LOW - 0.071),
                        (x + j * 2.503, d + edge * 3.241, LOW + 3.881),
                        0.113,
                        sides=8,
                    )
            roof(m, (x, d, LOW + 3.827), 6.628, 7.181, 1.061, colour="tile")
            lantern(m, (x - sign * 2.784, d, LOW + 2.707), 0.871, "redlamp")
            screen(m, x + sign * 2.331, d, LOW, 6.436, 0.16, 2.717, pi * 0.5, "elm")
        for j in range(6):
            x = sign * (4.23 + 0.791 * cos(j * 3.7))
            y = -46.31 + j * 5.171
            if y > -26:
                x = sign * 4.721
            m.pole("bronze", (x, y, LOW - 0.06), (x, y, LOW + 4.23), 0.071, 0.044, sides=7)
            m.pole("gold", (x - 0.38, y, LOW + 4.041), (x + 0.38, y, LOW + 4.041), 0.033, sides=7)
            lantern(m, (x + sign * 0.31, y, LOW + 3.448), 0.59, "lamp", fringe="teal")
    for i in range(4):
        points = [(a * 0.877, -46 + i * 6.23, 7.431 + 0.014 * a * a) for a in range(-17, 18)]
        m.cable("ebony", points, 0.021, sides=5)
        for j in range(1, len(points) - 1, 3):
            x, y, z = points[j]
            lantern(m, (x, y, z - 0.531), 0.57, "redlamp" if i % 2 else "lamp", fringe="teal")


def assembly(m, p, rng):
    target = (0, -9, TOP + 1.33)
    for side in (-1, 1):
        for row in range(10):
            for j in range(24):
                if rng.random() < 0.189:
                    continue
                d = -39.837 + j * 1.048 + rng.uniform(-0.193, 0.193)
                x = side * (5.71 + row * 0.836 + 0.213 * sin(d * 0.49) + rng.uniform(-0.103, 0.103))
                yaw = gaze_at(x, d, target) + rng.uniform(-0.721, 0.812)
                standing(m, (x, d, p.elevation(d) - 0.019), yaw, rng, pilgrim=True)
        for j, d in enumerate((-35.79, -30.41, -25.631, -20.13, -16.338)):
            x = side * (3.53 + 0.371 * sin(j * 2.47))
            face = gaze_at(x, d, target)
            attendant(
                f"Arrivals {side} {j}",
                (x, d, p.elevation(d) - 0.028),
                face,
                rng,
                role=("mender", "dyer", "porter")[j % 3],
                coat=("moonFlax", "hemp", "deepBand", "linen", "sandFlax")[j],
                trim="teal" if j % 2 else "ink",
                weapon=j in (1, 4),
                together=j % 3 == 0,
            )
        for j in range(30):
            d = -46.37 + rng.uniform(-3.19, 5.073)
            x = side * rng.uniform(5.16, 12.731)
            standing(m, (x, d, p.elevation(d) - 0.017), gaze_at(x, d, target), rng, pilgrim=True)
    m.build()


def platform(m, rng):
    m.box("brick", (0, 18, TOP - 1.037), (54, 48, 1.763))
    # A joint under the podium should not become a repeating checkerboard.
    for i in range(-13, 14):
        for j in range(23):
            x = i * 1.754 + (j % 2) * 0.877
            y = -4.998 + 2.003 * j
            m.panel(
                rng.choice(("flagstone1", "flagstone2", "flagstone3", "flagstone4")),
                (x, y, TOP - 0.135),
                (1.748, 2.0, 0.27),
                spacing=0.497 if abs(x) < 9.43 else 1.476,
            )
    for i in range(3):
        for side in (-1, 1):
            x = side * 16.417
            y = 2.738 + 11.317 * i
            hall(
                m, (x, y, TOP), 9.841, 6.71, 5.713 + 1.13 * (i % 2), timber="ebony" if i == 2 else "cedar", lit=True
            )
            screen(m, side * 10.547, y, TOP, 6.75, 0.147, 1.34, angle=pi / 2)
    # On the far side of the sword, the high window follows both the
    # landing and the still airborne silhouette. Leave a pale band of
    # warm paper between the two ebony wings.
    x = 16.417 - 9.841 * 0.45 - 0.19
    for j in range(2):
        y = 2.738 + 11.317 * (j + 1)
        for k in (-1, 0, 1):
            d = y + k * 1.706
            m.box("amberglass", (x, d, TOP + 3.084), (0.06, 1.613, 2.574))
            for offset in (-0.842, 0.842):
                m.box("ebony", (x - 0.058, d + offset, TOP + 3.084), (0.129, 0.114, 2.78))
            for dh in (-1.329, -1.05, 1.05, 1.329):
                m.box("teal", (x - 0.091, d, TOP + 3.084 + dh), (0.061, 1.661, 0.071))
            for r in range(-3, 4):
                m.box("ebony", (x - 0.065, d + r * 0.211, TOP + 3.084), (0.049, 0.037, 2.62))
            m.rim("bronze", (x - 0.122, d, TOP + 3.084), 0.592, 0.043, angle=pi / 2, sides=39)
    light(
        "East window | reflected paper",
        (8.644, 21.261, TOP + 3.37),
        10.431,
        color=(1.0, 0.723, 0.394),
        landmark=True,
    )
    light("Courtyard | skylight", (3.846, 17.611, TOP + 3.651), 8.564, color=(0.697, 0.874, 1.092), landmark=True)
    hall(m, (0, 35.631, TOP), 23.41, 10.71, 9.41, timber="lacquer", lit=True)
    for side in (-1, 1):
        for x in (3.93, 9.34):
            standard(m, side * x, 28.66, TOP, side, span=1.831, height=8.17)
        for y in (-2.4, 11.619, 26.941):
            tree(m, (side * 11.049, y, TOP - 0.071), rng.uniform(6.1, 9.58), rng, species="peach", full=False)
    ring_seal(m, (0.12, 18.33, TOP + 0.003), 6.671, key="bronze", count=28, broken=0.047)
    # A worked gate at the side of the court. The guards and the door
    # have a common local frame even when the background slopes away.
    arch = Model("Lingxi | threshold")
    moon_gate(arch, (0, 1.327, 0), 1.986, width=6.561, frame="teal", band="gold")
    for side in (-1, 1):
        lantern(arch, (side * 2.714, 0.614, 2.581), 1.017, "lamp", fringe="teal")
        column(arch, side * 3.111, 1.061, -0.03, 3.782, 0.136, "ebony")
        # Garden behind the testing room. The visitor sees two sets of
        # eaves and foliage through the aperture instead of a flat screen.
        for d in (2.291, 4.87, 7.431):
            column(arch, side * 1.969, d, -0.022, 3.81, 0.117, "teal")
            arch.box("teal", (side * 1.969, d + 1.262, 3.747), (0.189, 2.614, 0.217))
            arch.box("cedar", (side * 1.969, d + 1.262, 0.931), (0.103, 2.614, 0.087))
            lantern(arch, (side * 1.701, d, 3.134), 0.583, "lamp", fringe="teal")
        for i in range(6):
            j = side * (0.044 + 0.28 * i)
            arch.box("grey", (j, 1.331, 0.012), (0.279, 0.696, 0.024))
        arch.box("putty", (side * 2.77, 5.837, 1.71), (0.19, 7.416, 3.578))
        for dz in (0.177, 1.213, 2.693, 3.418):
            arch.box("cedar", (side * 2.629, 5.61, dz), (0.171, 7.791, 0.136))
        for i in range(13):
            arch.box("teal", (side * 2.592, 2.19 + i * 0.536, 1.466), (0.061, 0.057, 2.691))
        tree(arch, (side * 1.447, 8.674, -0.33), 4.46, rng, species="peach", full=False)
        light(
            "Lingxi | silk",
            ORIGIN + TURN @ Vector((side * 2.417, 0.287, 2.381)),
            2.13,
            color=(1.041, 0.773, 0.531),
            landmark=True,
        )
    for i in range(10):
        arch.panel("shale", (0, 1.981 + i * 0.571, -0.083), (2.861, 0.564, 0.192), spacing=0.47)
    for d in (3.781, 6.344):
        arch.box("cedar", (0, d, 3.597), (4.274, 0.211, 0.171))
        roof(arch, (0, d, 3.741), 5.381, 2.73, 0.711, frame="teal")
    arch.box("putty", (0, 9.471, 1.87), (5.63, 0.38, 4.316))
    arch.rim("gold", (0, 9.219, 1.62), 0.934, 0.051, sides=54)
    arch.rim("teal", (0, 9.193, 1.62), 0.87, 0.028, sides=54)
    for j in range(-4, 5):
        arch.lathe(
            "jade",
            (j * 0.131, 9.239, 0.911),
            [(0.096, 0), (0.076, 0.344), (0.021, 1.047 + 0.44 * cos(j * 1.37))],
            sides=7,
        )
    rigid(arch, ORIGIN, YAW, 1)
    for i in range(7):
        x = 6.781 + i % 2 * 1.144
        d = 1.143 + 1.437 * i
        standing(m, (x, d, TOP), gaze_at(x, d, ORIGIN), rng, hats=False)
    for i in range(28):
        x = -9.813 + (i % 4) * 1.017
        d = 15.88 + i // 4 * 1.471
        standing(m, (x, d, TOP), gaze_at(x, d, (5.46, 19.671, 3.581)), rng, hats=False)
    m.build()


def tianquan(p, rng):
    watershed(rng, base=-20, radii=(84, 176, 265), heights=(61, 134, 193), terrain="gorge", columns=239, rows=23)
    street = Model("Tianquan | street below the test")
    approach(street, p, rng)
    street.build()
    assembly(Model("Tianquan | pilgrims waiting on both sides"), p, rng)
    platform(Model("Tianquan | raised court"), rng)
    m = Model("Tianquan | breeze over the platform")
    weather(m, "petals", ((-16, 16), (-39, 31), (3.7, 17.8)), 580, 0.031, rng)
    m.build()
    clip(END, (0, 4.231, 11.51), 19.61, still=16.125)
    support_pair(bpy.context.scene, rng)
    visitor(rng)
    withdraw(rng)
    examine("gate", (-2.871, 0.667, 4.344), (-5.741, 4.114, 3.774), 32.41)
    examine("iron", (1.53, 14.874, 4.723), (6.41, 19.66, 4.119), 37.471)
