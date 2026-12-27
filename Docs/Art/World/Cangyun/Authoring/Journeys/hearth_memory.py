"""Chapter 300. Su has already tasted the strip when the walk arrives.
From the roofed terrace the path narrows into two remembered interiors.
"""

from math import pi, sin

from craft import column, hall, lantern, moon_gate, roof, screen
from forest_landing import pine_stand
from garden import fringe, tree, valley
from garment import smooth
from geometry import Model, light, track
from inspections import examine
from jiange_house import Bearing, hand_pose, master
from mountains import watershed, wooded_peak
from movement import clip
from palm_fit import sample
from provisions import offered, pouch
from reed_grove import bamboo
from remembered_meal import family_kitchen, table
from replay_camera import dolly, moves
from yaochi_brazier import bench

FLOOR = 6.216
END = 11.5
MARK = (3.551, -8.437, FLOOR - 0.006)
# Two small bites followed by surprise and a final exhale.
MOUTH = (
    (0.38, 0.211, 0.19),
    (0.728, 0.237, 0.44),
    (1.072, 0.23, 0.181),
    (1.392, 0.251, 0.547),
    (1.832, 0.276, 0.09),
    (2.774, 0.371, 1),
    (3.237, 0.212, 0.34),
    (3.857, 0.273, 0.773),
    (4.192, 0.271, 0.37),
    (4.447, 0.219, 0.571),
    (5.193, 0.276, 0),
    (6.179, 0.571, 0.367),
    (8.941, 0.423, 0.21),
    (9.514, 0.417, 0.66),
    (10.461, 0.396, 0.341),
)
BROWS = (
    (0, 0.09),
    (0.731, 0.417),
    (1.772, 0.116),
    (2.716, 1.347),
    (3.317, 1.041),
    (4.887, 0.441),
    (6.131, 0.71),
    (7.41, 0.314),
    (8.417, -0.097),
    (10.031, 0.467),
    (END, 0.13),
)


def savouring(t):
    realise = smooth(1.737, 3.141, t)
    check = smooth(3.417, 4.516, t)
    depart = smooth(5.346, 7.186, t)
    remember = smooth(7.943, 10.839, t)
    nod = sin(t * 12.637) * (1 - smooth(1.791, 2.177, t))
    return Bearing(
        yaw=-1.181,
        chest=(
            0.113
            - 0.143 * realise
            + 0.061 * check
            - 0.049 * depart
            + 0.011 * sin(2.381 * t),
            0.033 * depart,
            -0.164 * check + 0.377 * remember,
        ),
        head=(
            0.096
            + 0.017 * nod
            - 0.217 * realise
            + 0.347 * check
            - 0.236 * depart
            + 0.061 * remember,
            0.014 * sin(t * 1.369) - 0.081 * depart,
            -0.091 - 0.147 * check + 0.463 * depart - 0.993 * remember,
        ),
    )


def taste(s, t, palm):
    if s > 0:
        share = hand_pose(
            s, 0.061, -0.389, 1.341, (-0.334, -0.951, 0.061), (0.107, 0.011, 1)
        )
        down = hand_pose(
            s, 0.198, -0.349, 1.031, (-0.156, -0.987, 0.037), (-0.054, 0.021, 1)
        )
        inspect = hand_pose(
            s, 0.172, -0.423, 1.217, (-0.337, -0.841, 0.211), (0.18, 0.271, 1)
        )
        return sample(
            [
                (0, share),
                (1.037, share),
                (2.827, down),
                (3.216, down),
                (4.417, inspect),
                (5.119, inspect),
                (7.447, down),
                (END, down),
            ],
            t,
        )
    fold = hand_pose(
        s, 0.151, -0.187, 1.11, (0.918, -0.617, 0.077), (0.233, 0.943, -0.361)
    )
    chin = hand_pose(
        s, 0.121, -0.308, 1.426, (0.364, 0.524, 0.689), (0.717, 0.621, 0.311)
    )
    open_hand = hand_pose(s, 0.354, -0.37, 1.063, (0.183, -1, 0.241), (0.067, 0.17, 1))
    return sample(
        [
            (0, chin),
            (1.516, chin),
            (2.927, open_hand),
            (4.277, open_hand),
            (5.93, fold),
            (7.541, fold),
            (9.486, open_hand),
            (END, fold),
        ],
        t,
    )


def tower(m, x, y, z, rng):
    roof(m, (x, y, z + 4.312), 15.13, 24.431, 2.913, frame="walnut")
    m.box("elm", (x, y, z + 4.353), (13.631, 22.009, 0.241))
    for i in range(8):
        d = y - 10.414 + 2.961 * i
        m.box("walnut", (x, d, z + 4.167), (13.714, 0.283, 0.364))
        for s in (-1, 1):
            column(m, x + 6.12 * s, d, z, 4.171, 0.149, "walnut")
            if i < 7:
                screen(
                    m,
                    x + 6.13 * s,
                    d + 1.481,
                    z + 0.52,
                    2.761,
                    0.062,
                    3.419,
                    pi / 2,
                    key="cedar",
                )
                m.box(
                    "lacquer",
                    (x + 6.131 * s, d + 1.481, z + 0.261),
                    (0.237, 2.783, 0.614),
                )
                if i % 2 == 0:
                    lantern(
                        m,
                        (x + 5.559 * s, d + 1.32, z + 3.011),
                        0.821,
                        illuminated=True,
                        oval=0.941,
                    )
    for i in range(17):
        m.panel(
            rng.choice(("elm", "cedar", "walnut")),
            (x + (i - 8) * 0.769, y, z - 0.081),
            (0.765, 22.161, 0.151),
            spacing=0.263,
        )
    m.panel("elm", (3.551, -8.417, z - 0.061), (1.21, 1.317, 0.122), spacing=0.071)
    for i in range(3):
        screen(
            m,
            5.681,
            -7.713 + 1.243 * i,
            z,
            1.221,
            0.077,
            2.231,
            1.511 + 0.217 * (-1) ** i,
            "walnut",
        )
    bench(m, 3.147, -10.016, z, 1.517, 0.917, 0.798, rng)
    for i in range(3):
        pouch(
            m,
            (2.671 + i * 0.399, -10.12, z + 0.798),
            flavour=i + 1,
            yaw=rng.uniform(-0.31, 0.31),
        )
    light(
        "Terrace | reflected silk",
        (2.033, -9.241, z + 2.017),
        2.431,
        color=(1, 0.753, 0.521),
        landmark=True,
    )


def alleys(m, rng):
    for i in range(13):
        y = 1.131 + 2.44 * i
        for s in (-1, 1):
            x = s * (5.817 if s < 0 else 6.184)
            m.box("brick", (x, y, FLOOR + 0.093), (0.713, 2.447, 0.673))
            m.box(
                "kilnLoess" if i < 9 else "plasterwork",
                (x, y, FLOOR + 1.542),
                (0.46, 2.447, 3.063),
            )
            roof(
                m,
                (x, y, FLOOR + 3.144),
                1.13,
                2.417,
                0.391,
                colour="tile",
                frame="cedar",
            )
            if i % 3 == 0:
                lantern(
                    m,
                    (x - 0.686 * s, y, FLOOR + 2.143),
                    0.941,
                    illuminated=True,
                    oval=1.41,
                )
    for i in range(7):
        x = 1.308 * i - 3.914
        m.box("stone", (x, 17.017, FLOOR - 0.116), (1.303, 31.673, 0.216))
    for j in range(17):
        y = rng.uniform(2.41, 21.113)
        bamboo(
            m,
            (-4.721 + rng.uniform(-0.46, 0.318), y, FLOOR - 0.163),
            rng.uniform(3.461, 7.41),
            rng,
            fine=False,
        )
    for x, y in ((3.841, 5.29), (-3.427, 18.479), (4.4, 19.791)):
        tree(
            m,
            (x, y, FLOOR - 0.284),
            rng.uniform(4.712, 6.371),
            rng,
            species="willow",
            full=False,
        )
    # A cutaway kitchen on the east side. Let the heat show between the clay cheeks.
    roof(m, (4.141, 14.339, FLOOR + 3.179), 5.113, 6.621, 1.131, frame="cedar")
    for j in (-1, 1):
        column(m, 2.141, 14.337 + j * 2.873, FLOOR, 3.237, 0.11, "elm")
        screen(
            m,
            5.217,
            14.331 + j * 1.113,
            FLOOR + 0.631,
            2.187,
            0.087,
            1.921,
            pi / 2,
            "walnut",
        )
    family_kitchen(m, 3.527, 15.437, FLOOR, rng)
    moon_gate(m, (0, 21.67, FLOOR), 2.317, width=11.18, lit=True)
    roof(m, (0, 28.631, FLOOR + 3.971), 13.731, 12.74, 1.97, frame="walnut")
    for s in (-1, 1):
        for j in range(4):
            d = 23.391 + 3.41 * j
            column(m, s * 5.391, d, FLOOR, 3.911, 0.171, "elm")
            if j < 3:
                screen(m, s * 5.446, d + 1.69, FLOOR + 0.317, 3.2, 0.114, 3.347, pi / 2)
                lantern(
                    m, (s * 4.193, d + 1.51, FLOOR + 2.131), 0.873, illuminated=True
                )
    table(m, -2.738, 28.367, FLOOR, rng)
    table(m, 4.131, 25.471, FLOOR, rng)
    hall(m, (0.271, 39.241, FLOOR - 0.271), 17, 7, 6.671, gate=True)


def landscape(p, rng):
    watershed(rng, radii=(66, 146, 231), heights=(47, 87, 167))
    m = Model("Jiange | before the first bite")
    valley(m, p, -61, 61, rng, apron=9.871, width=63.1, rise=13.37)
    for side in (-1, 1):
        for j in range(6):
            y = -36.281 + j * 14.439
            pine_stand(m, (side * 10.137, y, FLOOR - 0.83), 9.241, rng, 4)
            wooded_peak(
                m,
                (side * rng.uniform(29, 49), y, 19.47),
                (9.311, 12.416, 17.841),
                8.337,
                rng,
                5,
                resolution=18,
            )
    track(m, p, -43, -21.071, columns=6, span=0.831, apron=1.467, bed="shale", rng=rng)
    fringe(m, p, -42, -23, rng, left=1.517, right=2.757, density=4.681)
    tower(m, 0, -10, FLOOR, rng)
    track(
        m,
        p,
        1,
        34,
        columns=5,
        span=0.651,
        apron=0.371,
        keys=("grey", "old", "shingle"),
        rng=rng,
    )
    alleys(m, rng)
    m.build()


def lenses():
    examine("taste", (2.241, -8.633, 7.661), (3.438, -8.479, 7.696), 28.718)
    examine("hearth", (1.617, 13.411, 8.191), (3.53, 14.014, 7.207), 38.197)
    examine("table", (-1.036, 27.877, 7.796), (-2.731, 28.41, 6.956), 47.611)
    dolly(
        "taste",
        moves(
            (0, (1.417, -9.783, 7.793), (3.337, -8.511, 7.579), 24.661),
            (1.971, (2.311, -9.171, 7.831), (3.412, -8.534, 7.721), 21.791),
            (3.419, (2.527, -8.877, 7.881), (3.433, -8.483, 7.711), 23.417),
            (4.941, (2.648, -8.976, 8.026), (3.123, -8.681, 7.491), 26.841),
            (6.741, (1.969, -7.419, 7.657), (3.394, -8.546, 7.731), 23.413),
            (8.341, (1.816, -7.913, 7.697), (3.394, -8.413, 7.634), 31.71),
            (10.172, (2.417, -8.51, 7.773), (3.427, -8.489, 7.687), 25.26),
            (END, (1.041, -10.617, 7.861), (3.381, -8.479, 7.603), 33.681),
            turn=True,
        ),
    )


def pepper_memory(p, rng):
    landscape(p, rng)
    clip(END, (3.551, -8.437, 7.57), 9.74, still=4.8333333)

    def flavour(side, palm):
        if side > 0:
            return offered("Su | keepsake", palm, flavour=0)

    master(
        MARK,
        END,
        savouring,
        taste,
        blinks=(1.726, 3.371, 6.714, 8.551, 10.32),
        words=MOUTH,
        brows=BROWS,
        prop=flavour,
        close=True,
    )
    lenses()
