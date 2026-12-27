"""Tushan Yue searches the clean negative space left by the vanished mineral vein."""

from math import cos, sin, tau, pi
from mathutils import Vector
from geometry import Model, light, weather
from company import attendant, gaze_at
from movement import clip, joint, bind
from stonework import boulder
from mountains import mesa, watershed
from garden import blades
from felines import groom, rigid

ZERO = (0, 0, 0)


def tail_span(m, c, angle, number, lo, hi, rng):
    """Oval cross sections follow the central curve. Reeds of longer
    guard hairs hide the small overlap between neighbouring sections."""

    def path(t):
        r = t * (2.971 + 0.37 * sin(1.916 * number))
        fan = angle + 0.091 * sin(5.77 * t + number * 0.846)
        curl = 0.319 * sin(8.54 * t + 1.813 * number) * t * t + 0.211 * sin(7.41 * t) * t
        return c + Vector(
            (
                r * sin(fan) + curl,
                0.117 + t * 1.217 + 0.331 * t * sin(5.0 * t + number),
                r * cos(fan) + 0.217 * sin(7.46 * t) * t,
            )
        )

    base = path(lo)
    prior = None
    for i in range(15):
        t = lo + (hi - lo) * i / 14
        center = path(t)
        tangent = (path(t + 0.003) - path(t - 0.003)).normalized()
        across = tangent.cross(Vector((0, 1, 0))).normalized()
        outward = tangent.cross(across)
        radius = 0.091 * (1 - t) + 0.317 * (max(0.0, sin(pi * t))) ** 0.651 + 0.009
        if i in (0, 14):
            radius *= 0.879
        ring = []
        for j in range(17):
            a = tau * j / 17
            f = radius * (1 + 0.067 * sin(7 * a + number) + rng.uniform(-0.023, 0.027))
            point = center + f * (across * cos(a) + outward * 0.871 * sin(a))
            ring.append(m.mapped(point, j / 17, t))
        if prior:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(ring)))
            key = "ivoryFur" if t > 0.331 or number % 3 else "ochreFur"
            m.join(key, prior, ring)
        else:
            m.face("ivoryFur", *reversed(ring))
        prior = ring
    m.face("ivoryFur", *prior)
    groom(m, 486, 0.116)
    return base


def nine_tails(c, rng):
    for i in range(9):
        previous = None
        angle = (i - 4) * 0.342
        for segment, (a, b) in enumerate(((0, 0.389), (0.341, 0.731), (0.676, 1.0))):
            lock = Model(f"Fox | tail {i + 1} lock {segment}")
            base = tail_span(lock, c, angle, i, a, b, rng)
            keys = []
            # A small travelling wave reaches each distal tip later. Its
            # amplitude is limited so neighbouring fans stay in order.
            for frame in range(0, 169, 4):
                t = frame / 24
                phase = 1.87 * t - 0.91 * segment + 0.747 * i
                mass = 0.027 + 0.021 * segment
                open_fan = (angle * 0.087 + 0.014) * sin(pi * t / 7) ** 2
                keys.append(
                    (
                        t,
                        ZERO,
                        (
                            mass * sin(phase),
                            mass * cos(phase * 0.842) + open_fan * 0.34,
                            mass * 0.77 * sin(phase * 0.681 + 0.417 * i),
                        ),
                    )
                )
            controller = joint(f"Tail {i + 1} | {segment}", base, keys, parent=previous)
            bind(lock.build(), controller)
            previous = controller


def oracle(x, y, z, rng):
    clip(7, (x, y, z + 1.81), 6.34, still=2.125)
    nine_tails(Vector((x, y + 0.061, z + 0.746)), rng)
    neck = joint(
        "Yue | read the sky",
        (x, y, z + 1.43),
        [
            (0, ZERO, (0.117, 0.037, -0.271)),
            (0.496, ZERO, (0.163, 0.014, -0.371)),
            (0.963, ZERO, (0.047, 0.016, 0.076)),
            (1.881, ZERO, (-0.151, -0.034, 0.167)),
            (2.933, ZERO, (-0.183, -0.051, 0.29)),
            (3.647, ZERO, (-0.107, -0.047, 0.366)),
            (4.913, ZERO, (0.16, 0.018, 0.491)),
            (5.977, ZERO, (0.179, 0.031, -0.019)),
            (7, ZERO, (0.081, 0.013, -0.274)),
        ],
    )
    hand = joint(
        "Yue | trace the ridge",
        (x + 0.231, y - 0.123, z + 1.253),
        [
            (0, ZERO, (0.38, 0.029, -0.517)),
            (0.637, ZERO, (0.28, 0.079, -0.317)),
            (1.581, ZERO, (-0.667, 0.114, 0.213)),
            (2.71, ZERO, (-0.519, -0.187, 0.453)),
            (3.32, ZERO, (-0.406, -0.149, 0.317)),
            (4.267, ZERO, (-0.129, 0.046, 0.16)),
            (5.154, ZERO, (0.12, 0.01, 0.013)),
            (7, ZERO, (0.38, 0.029, -0.517)),
        ],
    )
    attendant(
        "Tushan Yue",
        (x, y, z),
        0,
        rng,
        coat="mulberry",
        trim="linen",
        belt="gold",
        height=1.69,
        role="dyer",
        neck=neck,
        wrists={1: hand},
        writing=True,
        together=False,
        gesture="play",
    )
    mane = Model("Yue | pearl collar")
    for j in range(33):
        a = -2.257 + j * 4.514 / 32
        h = 1.366 - 0.136 * max(0.0, abs(a) - 1.11)
        mane.cushion(
            "ivoryFur",
            (x + 0.196 * sin(a), y + 0.107 * cos(a), z + h),
            (0.061, 0.047, 0.086),
            loops=4,
            sides=8,
            yaw=a,
        )
    groom(mane, 1827, 0.063)
    mane.build()
    pins = Model("Yue | hair combs")
    for s in (-1, 1):
        pins.pole(
            "gold", (x + 0.061 * s, y + 0.043, z + 1.636), (x + 0.187 * s, y + 0.11, z + 1.719), 0.009, sides=7
        )
        pins.cushion("jade", (x + s * 0.151, y + 0.097, z + 1.704), (0.024, 0.021, 0.047), yaw=0.312 * s)
    bind(pins.build(), neck)
    trace = Model("Sky reading | faint paths")
    for s in range(4):
        ring = []
        for j in range(89):
            a = j * tau / 88
            r = 1.34 + 0.381 * s
            ring.append(
                (
                    x + r * cos(a),
                    y - 0.728 + 0.091 * s + 0.319 * sin(a),
                    z + 1.986 + r * sin(a) * 0.197 + 0.141 * s + 0.119 * cos(a * 3 + s),
                )
            )
        trace.cable("divination", ring, 0.0071, end_radius=0.0031, sides=5)
        for k in range(7):
            if k != 1:
                trace.cushion("divination", ring[(k * 11 + s * 7) % 88], (0.034, 0.023, 0.034), loops=4, sides=7)
    bind(
        trace.build(),
        joint(
            "Sky | drift",
            (x, y - 0.796, z + 1.4),
            [
                (0, ZERO, (0, -0.376, 0)),
                (2.621, (0, 0, 0.071), (0, 0.271, 0)),
                (4.21, (0, 0, 0.129), (0, 0.611, 0)),
                (7, ZERO, (0, 0.716, 0)),
            ],
        ),
    )


def lesser(m, x, y, z, rng, i):
    yaw = gaze_at(x, y, (0, 28.67))
    size = rng.uniform(0.577, 0.806)
    coat = ("slateFur", "sable", "ochreFur")[i % 3]
    attendant(
        f"Guide {i}",
        (x, y, z),
        yaw,
        rng,
        role="porter",
        height=size * 1.69,
        coat=("linen", "indigo", "hemp")[i % 3],
        trim="elm",
        together=True,
    )
    ears = Model(f"Guide {i} | markings")
    for s in (-1, 1):
        ears.cable(
            coat,
            [(0.067 * s, 0.036, 1.551), (0.133 * s, 0.027, 1.651), (0.196 * s, 0.021, 1.731)],
            0.047,
            end_radius=0.0024,
            sides=7,
        )
    ears.cable(
        coat,
        [
            (0, 0.061, 0.906),
            (-0.049, 0.284, 0.793),
            (-0.091, 0.471, 0.63),
            (0.06, 0.606, 0.719),
            (0.13, 0.776, 0.933),
        ],
        0.058,
        end_radius=0.021,
    )
    groom(ears, 697, 0.049)
    rigid(ears, (x, y, z), yaw, size)
    m.cushion("shale", (x, y, z - 0.21), (0.579, 0.629, 0.219), loops=6, sides=9)


def fault(m, rng):
    """Exposed bedding planes on the uphill side. The inner wall is an
    uninterrupted cut: no fragments, floating ore, scaffolds or tools."""
    colors = ("shale", "wet", "stone", "basalt", "rock")
    rings = []
    for j in range(57):
        t = j / 56
        row = []
        for i in range(257):
            a = tau * i / 256
            x = 34.76 * sin(a)
            y = 62.97 - 32.53 * cos(a)
            h = 26 + 4.116 * sin(a * 5) + 1.841 * sin(a * 9 + 0.897) + 0.947 * cos(a * 17)
            # The rim on the near side is level with the player's feet.
            h = 2.916 + (h - 2.916) * min(1.0, max(0.0, (1 - cos(a) - 0.023) / 0.994))
            z = -46 + (46 + h) * t
            row.append(m.point((x, y, z)))
        if rings:
            m.band(colors[(j // 3 + int(0.746 * sin(j * 0.746) + 1)) % len(colors)], rings[-1], row, smooth=True)
        rings.append(row)
    m.face("charcoal", *rings[0][:-1])
    for i in range(72):
        a = tau * i / 72
        if cos(a) > 0.916:
            continue
        x = 42.59 * sin(a)
        y = 62.97 - 40.63 * cos(a)
        h = rng.uniform(21, 48)
        mesa(m, (x, y, h), (7.1, 6.44, h + 23), rng, key="rock" if i % 2 else "ridge", resolution=22)
    for side in (-1, 1):
        for i in range(13):
            x = side * (15.536 + rng.uniform(-3.61, 4.26))
            y = -49.3 + i * 5.713
            z = rng.uniform(14.6, 28.7)
            mesa(m, (x, y, z), (5.67, 8.21, 37.81), rng, key="shale" if i % 4 else "rock", resolution=19)


def spirit_mine(p, rng):
    from herbalists import valley_floor
    from inspections import examine

    watershed(
        rng,
        base=-39.13,
        radii=(98.82, 148.34, 256.21),
        heights=(89, 137, 186),
        centre=(0, 17.61),
        surface="ridge",
        terrain="shale",
        window=0.14,
        fill=False,
    )
    valley = Model("Spirit mine | empty strata")
    fault(valley, rng)
    valley_floor(valley, p, -53, 30.734, rng, apron=1.397)
    for side in (-1, 1):
        prev = None
        for a, b in p.bands(-51.4, 31.21, 0.73):
            for y in [a, b] if prev is None else [b]:
                row = []
                for j in range(19):
                    r = j / 18
                    h = p.elevation(y) - 0.063
                    u = p.edge(y, side) + side * (0.186 + r * 11.037)
                    ripple = max(0, r - 0.316)
                    row.append(valley.point((u, y, h + ripple * (1.753 * sin(y * 0.667) + 0.937 * cos(0.81 * u)))))
                if prev:
                    valley.band("shale", *((row, prev) if side < 0 else (prev, row)), smooth=True)
                prev = row
        for j in range(16):
            y = -48.16 + j * 3.54
            x = p.edge(y, side) + side * rng.uniform(3.83, 6.61)
            h = p.elevation(y)
            boulder(
                valley,
                "basalt",
                (x, y, h + 1.406),
                (2.37, 3.761, rng.uniform(3.391, 7.136)),
                rng,
                sides=9,
                fracture=0.171,
            )
            blades(valley, (x - side * 1.533, y, h - 0.31), 0.937, rng, stems=11)
    # An eroded overhang occurs well before the stripped face.
    valley.box("shale", (0, -24.117, 18.314), (23.807, 14.317, 3.166))
    for j in range(23):
        x = -9.713 + 0.84 * j
        boulder(valley, "rock", (x, -17.711, 19.046), (2.267, 1.713, 2.147), rng, sides=8)
    valley.panel("shale", (0, 27.224, 2.873), (18.733, 6.624, 0.503), spacing=0.226)
    for i, (s, d) in enumerate(
        (
            (-1, -24.638),
            (1, -18.045),
            (1, -7.451),
            (-1, 6.53),
            (1, 16.97),
            (1, 23.73),
            (-1, 24.28),
            (-1, 28.27),
            (1, 28.81),
        )
    ):
        x = p.edge(d, s) + s * 1.143
        lesser(valley, x, d, p.elevation(d) - 0.023, rng, i)
    weather(valley, "stars", ((-14.0, 14.0), (-41.0, 25.0), (3.62, 22.0)), 321, 0.041, rng)
    valley.build()
    x, y, z = 0.031, 28.172, 3.141
    oracle(x, y, z, rng)
    light("Last light | reflected", (1.741, 26.213, 6.317), 2.436, color=(1, 0.724, 0.431))
    light("Reading | air", (-1.316, 27.114, 5.83), 1.39, color=(0.319, 0.641, 1))
    examine("sky", (-0.341, 22.612, 5.271), (0.02, 27.44, 5.209), 57.4)
