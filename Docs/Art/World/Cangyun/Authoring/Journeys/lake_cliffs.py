"""A continuous, two-ended path outside the ring of cliffs (283–287)."""

from math import cos, pi, sin, tau

from cliff_pines import cliff_pine
from geometry import Model, light
from mathutils import Vector
from mountains import mesa, watershed, wooded_peak
from stonework import boulder

LEVEL = 1.10
CENTRE = Vector((39, 2, LEVEL))
UP = Vector((0, 0, 1))


def station(i):
    # Clockwise from the northern summit. Keep the west bank open
    # between the two nearest crags for the approach to the cave.
    a = i * tau / 12
    out = Vector((sin(a), cos(a), 0))
    height = (17.76, 24.87, 19.1, 14.89, 18.19, 21.84, 15.93, 19.35, 11.87, 18.81, 13.47, 20.91)[i]
    return CENTRE + out * 44 + UP * (height - LEVEL), out


def lake():
    # A polar grid, with a single central vertex. Up to 13 samples per
    # period of the initial shock. The runtime bends this plane towards
    # the whirlpool and derives the reflected slope from that same field.
    m = Model("Cold spring | reflection plane")
    middle = m.point(CENTRE)
    segments = 232
    rays = [Vector((cos(i * tau / segments), sin(i * tau / segments), 0)) for i in range(segments)]
    last = None
    for step in range(1, 185):
        r = step * 0.242 + max(0, step - 122) ** 2 * 0.0059
        row = [m.point(CENTRE + d * r) for d in rays]
        if last is None:
            for j in range(segments):
                m.face("drownedSilver", middle, row[j - 1], row[j])
        else:
            m.band("drownedSilver", row + [row[0]], last + [last[0]], smooth=True)
        last = row
    m.build()


def terraces(rng):
    """Fluted shoulders descend through the water, with a flat bearing
    face under each pair of shoes. Some of the isolated summits share
    a saddle further down the cliff.
    """
    for i in range(12):
        top, out = station(i)
        across = out.cross(UP)
        m = Model(f"Terrestrial branch {i:02} | ledge")
        w = 3.63 if i in (8, 9, 10) else rng.uniform(6.1, 9.7)
        centre = top + out * 1.18
        mesa(m, centre - UP * 0.967, (w, w * 1.14, top.z + 5.7), rng, resolution=33)
        sides = 17
        cap = []
        for j in range(sides):
            a = j * tau / sides
            gain = rng.uniform(0.987, 1.017)
            pos = centre + gain * (1.81 * out * cos(a) - 1.697 * across * sin(a))
            cap.append((pos.x, pos.y, top.z))
        m.slab("shale", cap, top.z - 2.11, bevel=0.081)
        for j in range(9):
            a = tau * j / 9
            radius = w * rng.uniform(0.287, 0.721)
            h = rng.uniform(0.33, 0.84) * top.z
            foot = centre + radius * (out * cos(a) + across * sin(a))
            x = rng.uniform(0.86, 1.76)
            boulder(m, "ridge", (foot.x, foot.y, h * 0.34), (x, 1.41 * x, h * 0.61), rng)
        m.build()

    m = Model("Recesses of the lake | wooded coves")
    for j in range(58):
        a = tau * (j + rng.uniform(-0.32, 0.32)) / 58
        r = 59.31 + 3.93 * sin(5 * a + 0.813) + 2.131 * sin(11 * a)
        x, y = CENTRE.x + r * sin(a), CENTRE.y + r * cos(a)
        if (x < 11 and y < 53) or (x < 35 and y > 30):
            continue
        h = 17.62 + 8.91 * sin(6 * a) + 4.87 * cos(13 * a) + rng.uniform(-3.4, 5.147)
        wooded_peak(m, (x, y, h), (10.61, 9.547, h + 17), 3.66, rng, 9, resolution=22)
    m.build()
    watershed(rng, centre=(18, 1), radii=(107, 161, 293), heights=(57, 95, 156), terrain="gorge")


def trail(p, rng):
    """Longitudinal ledge cut into the cliff wall. The inner path is
    fitted to the collision profile, with two flat shelves to its east.
    """
    m = Model("West path | mica on the tread")
    rows = [a for a, _ in p.bands(p.d[0], p.d[-1], 0.31)] + [p.d[-1]]
    last = None
    for y in rows:
        z = p.elevation(y)
        west, east = p.edge(y, -1), p.edge(y, 1)
        # Broad shelf carrying the two companions, then one at the exit.
        extra = max(0, min(1, (y + 28) / 5, (-8 - y) / 3), min(1, (y - 9) / 5, (23 - y) / 3))
        lip = east + 0.931 + 4.719 * extra + 0.21 * cos(1.17 * y)
        row = []
        for j in range(40):
            if j <= 22:
                x = west - 0.639 + j / 22 * (east - west + 0.933)
            else:
                x = east + 0.294 + (j - 22) / 17 * (lip - east - 0.294)
            ripple = 0.008 * sin(3.71 * y + 1.87 * x) + 0.0064 * cos(6.97 * x - 1.16 * y)
            flat = (-22 < y < -13 or 15 < y < 20) and x > east
            height = z + (0 if flat else ripple + rng.uniform(-0.007, 0.007))
            row.append(m.point((x, y, height)))
        for i in range(1, 9):
            u = i / 8
            offset = u * (0.937 + 1.63 * sin(0.89 * y) + 0.447 * cos(3.1 * y))
            row.append(m.point((lip + offset + rng.uniform(-0.087, 0.273), y, z - u * (z + 4))))
        if last:
            m.band("shale", last[:40], row[:40], smooth=True)
            m.band("ridge", last[39:], row[39:], smooth=True)
        last = row
    m.build()

    wall = Model("West path | exfoliated columns")
    canopy = Model("West path | wind combed pines")
    for a, b in p.bands(p.d[0], p.d[-1], 1.987):
        y = (a + b) * 0.5
        x, z = p.edge(y, -1), p.elevation(y)
        crown = z + 3.34 + 8.371 * (1 - cos(0.083 * y + 0.321)) + rng.uniform(-1.1, 3.7)
        boulder(wall, "ridge", (x - 4.81, y, 0.23 * crown), (3.64, 2.841, 0.873 * crown), rng, lean=0.083)
        # The aprons share y stations with the path, including its turns.
        for i in range(3):
            yy = a + (i + 0.5) / 3 * (b - a)
            h = p.elevation(yy)
            rise = rng.uniform(0.371, 3.11)
            bx = p.edge(yy, -1) - 1.93
            boulder(
                wall,
                rng.choice(("shale", "moss", "rock")),
                (bx, yy, h - 2.51),
                (1.483, 1.14, rise + 2.81),
                rng,
                lean=0.08,
            )
        if abs(y) > 9 and rng.random() < 0.29:
            # Root into the last exposed flake. Even the longest backward
            # branches must clear a traveller leaning into the next bend.
            cliff_pine(canopy, Vector((bx - 0.45, yy, h + rise * 0.61)), -1, rng.uniform(1.97, 3.05), rng)
    wall.build()
    canopy.build()


def cave(p, rng):
    """An uneven basalt tube. The east ribs open to a narrow daylight
    crack by the far mouth, with light filtering back off the water.
    """
    m = Model("Nearest cave | arch and seams")
    start, stop = -6.5, 5.7
    center = -14.23
    last = None
    for k in range(58):
        y = start + (stop - start) * k / 57
        row = []
        for j in range(29):
            a = pi * j / 28
            s = sin(a)
            x = center + 3.46 * cos(a) + 0.16 * cos(2.13 * y + 3 * a)
            z = 12.151 + (5.81 + 0.191 * cos(3 * y - a) + 0.17 * sin(7 * a)) * s
            x += rng.uniform(-0.159, 0.163)
            z += rng.uniform(-0.173, 0.239)
            row.append(m.point((x, y, z)))
        if last:
            m.band("basalt", last, row)
        last = row
    for side in (1, -1):
        for j in range(14):
            y = start + (stop - start) * j / 13
            top = 17.2 + 0.571 * sin(1.169 * y + side)
            foot = p.elevation(y) - 5
            boulder(
                m,
                rng.choice(("basalt", "shale", "coal")),
                (p.edge(y, side) + 2.041 * side, y, 0.5 * (top + foot)),
                (1.41, 1.051, (top - foot) * 0.593),
                rng,
                lean=0.057,
            )
    for a in range(21):
        y = rng.uniform(start, stop)
        x = center + rng.uniform(-2.67, 2.67)
        z = rng.uniform(18.97, 19.61)
        boulder(m, "ridge", (x, y, z), (2.97, 1.983, rng.uniform(1.687, 2.196)), rng)
    for j in range(27):
        y = rng.uniform(start, stop)
        x = center + rng.uniform(-2.41, 2.41)
        h = rng.uniform(0.387, 1.739)
        m.put(
            "coal",
            (x, y, 18.15),
            (0.11 * sin(y), -0.091, -1),
            ((0.37 * h, -0.45), (0.187 * h, 0.31 * h), (0.19 * h, 0.6 * h), (0.029, h)),
            sides=7,
        )
    m.build()
    light("Near mouth | cold bounce", (-13.751, -5.317, 13.937), 4.137, color=(0.491, 0.749, 1.051))
    light("Far mouth | reflected gold", (-12.647, 4.67, 13.212), 7.41, color=(1.123, 0.639, 0.271))


def basin(p, rng):
    lake()
    terraces(rng)
    trail(p, rng)
    cave(p, rng)
