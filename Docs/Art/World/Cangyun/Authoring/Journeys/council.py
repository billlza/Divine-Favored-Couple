"""From the public discussion to the moment of stillness in the garden."""

from math import pi, sin, cos, tau, exp
from mathutils import Vector

from council_cast import END, INTERVAL, BURST, HEIGHT as H, QINGRAN, ZERO, TIMES, council as witnesses
from council_garden import landscape
from garment import smooth
from geometry import Model, light
from inspections import examine
from movement import joint, bind
from peach_storm import petals
from replay_camera import dolly, moves


def bells():
    """Each chime hangs from a real beam. The wave reaches the near
    chime first. The clappers lag by a quarter cycle and ring down."""
    for i in range(4):
        y = 1.856 + 5.774 * i
        anchor = Vector((8.879, y, H + 3.704))
        radial = anchor - QINGRAN
        radial.z = 0
        delay = radial.length / 13.8
        radial.normalize()
        bell = Model(f"Bell | body {i}")
        striker = Model(f"Bell | sounder {i}")

        def direction(z):
            return anchor + Vector((0, 0, z))

        bell.pole("bronze", anchor, direction(-0.231), 0.0071, 0.0059, sides=9)
        bell.lathe(
            "bronze",
            direction(-0.373),
            [
                (0.087, 0),
                (0.102, 0),
                (0.107, 0.014),
                (0.093, 0.023),
                (0.064, 0.093),
                (0.053, 0.131),
                (0.028, 0.151),
                (0.014, 0.148),
                (0.03, 0.123),
                (0.041, 0.093),
            ],
            closed=True,
            sides=29,
        )
        for z, r in ((-0.361, 0.103), (-0.344, 0.09), (-0.271, 0.062)):
            bell.hoop("gold", direction(z), r, 0.0047, sides=31)
        for k in range(8):
            a = tau * k / 8
            bell.cushion(
                "jade", direction(-0.309) + Vector((0.075 * cos(a), 0.075 * sin(a), 0)), (0.009, 0.009, 0.012)
            )
        striker.pole("gold", direction(-0.256), direction(-0.562), 0.004, 0.003, sides=7)
        striker.cushion("jade", direction(-0.376), (0.027, 0.027, 0.039), sides=13)
        striker.box("cedar", direction(-0.633), (0.069, 0.007, 0.151), 0.337)

        def swing(t, omega, amplitude):
            dt = max(0, t - BURST - delay)
            tilt = 0.033 * sin(2.717 * t + i) + amplitude * sin(dt * omega) * exp(-dt * 0.744)
            return (-radial.y * tilt, radial.x * tilt, 0.177 * tilt)

        hanger = joint(
            f"Bell | suspension {i}", anchor, [(t, ZERO, swing(t, 5.669, 0.498 - 0.043 * (3 - i))) for t in TIMES]
        )
        clapper = joint(
            f"Bell | tongue {i}",
            direction(-0.256),
            [(t, ZERO, swing(t - 0.178, 8.663, 0.362)) for t in TIMES],
            parent=hanger,
        )
        bind(bell.build(), hanger)
        bind(striker.build(), clapper)


def breath(rng):
    """Loose gold traces gather under the sleeves. A first, then a
    second, annular draft lifts the pollen as the pressure breaks."""
    for i in range(4):
        core = i < 2
        m = Model(f"Breath | rising dust {i}")
        first = (10.413, 10.917, 11.991, 12.32)[i]
        peak = (11.533, 11.847, 12.313, 12.817)[i]
        last = (12.737, 13.287, 13.813, 14.418)[i]
        radius = (0.644, 0.811, 1.116, 1.413)[i]
        for j in range(6 + i):
            phase = tau * (j + rng.uniform(0.037, 0.361)) / (6 + i)
            bend = rng.uniform(0.321, 0.648)
            height = rng.uniform(0.041, 0.184)
            trail = []
            for k in range(23):
                u = k / 22
                a = phase + u * bend
                r = radius * (0.978 + 0.045 * sin(2 * a)) + (0.081 * u if core else 0.114 * u)
                z = height + 0.401 * u**1.53 if core else height + 0.027 * sin(a * 5 + u)
                trail.append(QINGRAN + Vector((r * cos(a), r * sin(a), z)))
            m.cable("gilt", trail, 0.0022 if core else 0.0031, sides=5, end_radius=0.0007)
        for k in range(117):
            a = rng.random() * tau
            r = radius * rng.uniform(0.793, 1.077)
            z = rng.uniform(0.071, 0.731 if core else 0.347)
            v = rng.uniform(0.0014, 0.0047)
            m.cushion(
                "gilt" if k % 6 else "pearl",
                QINGRAN + Vector((r * cos(a), r * sin(a), z)),
                (v, v, 1.61 * v),
                sides=5,
                loops=3,
            )

        def orbit(t):
            u = smooth(first, last, t)
            return (t, (0, 0, (1.271 if core else 0.47) * u), (0, 0, u * (2.473 - 0.307 * i) + i * pi / 4))

        carrier = joint(
            f"Breath | lift {i}", QINGRAN, [orbit(t) for t in TIMES], appearance=(first, peak, peak + 0.11, last)
        )
        bind(m.build(), carrier)


def lenses():
    # The outward framing of each pan clears the opposite shoulder.
    examine("elders", (1.638, 1.136, 9.797), (4.671, 4.932, 9.831), 24.83)
    bottle = (5.351, 7.488, 10.694), (5.816, 7.681, 9.887), 10.671
    examine("bottle", *bottle)
    opening = (4.316, 9.031, 9.778), (7.171, 10.231, 9.871), 19.41
    dolly(
        "bottle",
        moves(
            (0, *opening),
            (1.741, (5.831, 8.282, 9.916), (7.232, 10.309, 9.869), 22.797),
            (2.463, (5.353, 8.11, 9.984), (5.241, 10.691, 9.826), 41.257),
            (3.233, (5.155, 8.663, 9.91), (3.791, 10.671, 9.974), 23.031),
            (4.342, (4.287, 8.34, 10.001), (6.541, 9.392, 9.751), 47.272),
            (5.089, (4.247, 7.909, 9.824), (6.144, 7.622, 9.842), 24.741),
            (6.383, (4.986, 7.173, 10.211), (5.919, 7.654, 9.801), 23.207),
            (7.51, *bottle),
            (INTERVAL, (5.361, 7.57, 10.698), (5.817, 7.678, 9.887), 10.873),
            turn=True,
        ),
        span=(0, INTERVAL),
    )
    still = (4.781, 13.648, 9.894), (4.205, 15.631, 9.913), 21.31
    examine("awakening", *still)
    dolly(
        "awakening",
        moves(
            (0, (4.946, 10.338, 9.834), (4.251, 15.711, 9.706), 28.31),
            (INTERVAL, (4.946, 10.338, 9.834), (4.251, 15.711, 9.706), 28.31),
            (10.733, (4.834, 14.304, 9.971), (4.211, 15.596, 10.037), 18.171),
            (11.591, (4.78, 14.359, 9.958), (4.218, 15.61, 9.921), 22.4),
            (12.779, (7.058, 14.011, 9.873), (4.238, 15.486, 9.427), 49.31),
            (13.329, (8.063, 13.917, 10.29), (4.531, 12.844, 9.617), 61.141),
            (14.42, (6.904, 12.156, 9.99), (7.246, 10.426, 9.914), 27.324),
            (15.128, (6.703, 12.531, 10.053), (5.03, 9.617, 9.688), 38.5),
            (15.767, (6.271, 11.718, 9.933), (3.841, 10.709, 9.841), 21.12),
            (16.417, (6.061, 11.966, 9.953), (3.813, 10.786, 9.915), 23.64),
            (17.413, (7.353, 13.357, 10.173), (4.127, 13.149, 9.66), 52.431),
            (END, (5.297, 13.704, 10.052), (4.233, 15.637, 9.948), 22.873),
            turn=True,
        ),
        span=(INTERVAL, END),
    )


def council(p, rng):
    landscape(p, rng)
    # Light bounced off the white stone of the open court reaches the
    # speaker's face in the shade, with no additional directional sun.
    light("Council | paving bounce", (5.479, 10.469, H + 1.971), 2.413, color=(0.914, 0.833, 0.724))
    witnesses()
    bells()
    breath(rng)
    blossom = Model("Council | falling petals")
    petals(blossom, ((-8.237, 8.312), (-0.867, 26.851), (H + 0.891, H + 5.113)), 237, rng)
    blossom.build()
    lenses()
