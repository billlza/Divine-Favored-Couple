"""The flying barge and the Endlessness crossing in a deck-fixed frame."""

from math import sin, cos, tau, pi
from random import Random
from mathutils import Vector
import bpy
import numpy as np
from company import attendant, gaze_at
from craft import lantern, column, roof, screen
from geometry import Model, light
from movement import bind, joint, clip
from mountains import watershed
from windward_pines import crag, distant_islands
from stonework import ring_seal


class Hull:
    """One sectional table for planking, railings, keel, shrouds and lights."""

    def __init__(self, profile):
        self.p = profile
        self.sea = profile.name == "gale"
        self.stern = profile.d[0] - 3.4
        self.stem = profile.d[-1] + 5.7

    def beam(self, d):
        u = (d - self.stern) / (self.stem - self.stern)
        # A round, full counter at the stern, with a narrower, raked bow.
        return (7.31 if self.sea else 6.19) * (0.959 - 0.743 * u**6 - 0.453 * (1.0 - u) ** 9)

    def sheer(self, d):
        z = self.p.elevation(d)
        edge = max(self.p.d[0] - d, 0, d - self.p.d[-1])
        return z + 0.021 * edge**2

    def posts(self):
        return np.linspace(self.stern, self.stem, 43)

    def rail(self, d, side):
        return side * (self.beam(d) - 0.151)

    def build(self):
        m = Model("Keel | clinker planks, wale and stem")
        height = 7.59 if self.sea else 6.741
        for s in (-1, 1):
            for j in range(12):
                prev = None
                for d in np.linspace(self.stern, self.stem, 107):
                    w = self.beam(d)
                    row = []
                    for offset in (0, 1):
                        f = (j + offset) / 12
                        x = w * (0.014 + 0.984 * sin(pi * 0.55 * f)) + 0.027 * offset
                        y = d - 0.048 * max(d - 18, 0.0) * (1 - f)
                        z = self.sheer(d) - height * (1 - f)
                        row.append(m.point((x * s, y, z)))
                    if prev:
                        material = ("vinyl" if j < 6 else "wet") if self.sea else ("ebony" if j % 3 else "elm")
                        m.band(material, prev, row, smooth=True)
                    prev = row
            for j in range(3):
                sample = [
                    (s * self.beam(d), d, self.sheer(d) - 0.141 - 0.513 * j)
                    for d in np.linspace(self.stern, self.stem, 91)
                ]
                m.cable(
                    ("ink", "bronze", "silver")[j] if self.sea else ("gold", "lacquer", "bronze")[j],
                    sample,
                    0.067,
                    sides=7,
                )
        for d in (self.stern, self.stem):
            z = self.sheer(d)
            w = self.beam(d)
            m.box("vinyl" if self.sea else "ebony", (0, d, z - height * 0.5), (0.28, 0.36, height + 0.136))
            for j in range(11):
                f = (j + 0.5) / 11
                m.box(
                    "vinyl" if self.sea else "elm",
                    (0, d - 0.047 * max(0.0, d - 18) * (1 - f), z - height * (1 - f)),
                    (w * 2 * (0.12 + 0.891 * sin(pi * 0.533 * f)), 0.191, height * 0.093),
                )
        m.build()

        m = Model("Deck | plank joints, tar caulking and tie bolts")
        for a, b in self.p.bands(self.stern, self.stem, 1.873):
            base = [
                (s * (self.beam(d) - 0.021), d, self.sheer(d) - 0.052)
                for d, s in ((a, -1), (a, 1), (b, 1), (b, -1))
            ]
            m.slab("ink", base, min(c[2] for c in base) - 0.386)
            for i in range(34):
                corners = []
                for k, d, expansion in (
                    (i, a + 0.004, 1),
                    (i + 1, a + 0.004, -1),
                    (i + 1, b - 0.004, -1),
                    (i, b - 0.004, 1),
                ):
                    w = self.beam(d)
                    corners.append((w * (k / 17 - 1) + expansion * 0.0036, d, self.sheer(d) - 0.001))
                plank = "waxed" if self.sea else ("elm" if i % 4 in (1, 2) else "cedar")
                m.slab(plank, corners, min(pt[2] for pt in corners) - 0.147, bevel=0.008)
                if i % 2 == 0:
                    m.pole(
                        "iron",
                        (corners[0][0] + 0.041, a + 0.05, self.sheer(a) - 0.017),
                        (corners[0][0] + 0.041, a + 0.05, self.sheer(a) + 0.004),
                        0.011,
                        sides=6,
                    )
        m.build()

        m = Model("Gunwales | return rails and cleats")
        for s in (-1, 1):
            last = None
            for i, d in enumerate(self.posts()):
                x = self.rail(d, s)
                z = self.sheer(d)
                key = "iron" if self.sea else "emberwood"
                m.pole(key, (x, d, z - 0.148), (x, d, z + 1.097), 0.066, 0.043)
                m.hoop("silver" if self.sea else "bronze", (x, d, z + 0.891), 0.059, 0.013)
                if last:
                    u, v, h = last
                    for level, thickness in ((0.25, 0.031), (0.564, 0.027), (0.971, 0.047)):
                        m.pole(key, (u, v, h + level), (x, d, z + level), thickness)
                    if not self.sea:
                        m.pole("gold", (u, v, h + 0.369), (x, d, z + 0.786), 0.021)
                        m.pole("gold", (u, v, h + 0.786), (x, d, z + 0.369), 0.021)
                if self.sea:
                    if i % 5 == 1:
                        m.cushion("amberglass", (x, d, z + 1.118), (0.093, 0.093, 0.108))
                        light("Running light", (x - s * 0.171, d, z + 1.243), 1.417, color=(1.36, 0.571, 0.147))
                    if i % 7 == 2:
                        m.rim("cerise", (x - 0.093 * s, d, z + 0.609), 0.336, 0.073, angle=pi / 2)
                        for t in range(4):
                            a = t * pi / 2
                            m.pole(
                                "linen",
                                (x - 0.093 * s, d + 0.337 * sin(a), z + 0.609 + 0.337 * cos(a)),
                                (x - 0.093 * s, d + 0.337 * sin(a + 0.24), z + 0.609 + 0.337 * cos(a + 0.24)),
                                0.078,
                            )
                elif i % 6 == 3:
                    deck_lantern(m, x, d, z)
                last = x, d, z
            for d in (-16.4, 7.47, 17.961):
                x = s * (self.beam(d) - 0.776)
                m.pole("vinyl", (x, d, self.sheer(d)), (x, d, self.sheer(d) + 0.52), 0.124, 0.139)
                m.pole(
                    "bronze", (x, d - 0.216, self.sheer(d) + 0.418), (x, d + 0.221, self.sheer(d) + 0.418), 0.081
                )
                for j in range(7):
                    m.hoop("hemp", (x, d, self.sheer(d) + 0.041 + 0.037 * j), 0.163, 0.021)
        m.build()


def cabin(hull):
    m = Model("Cabin | twin passages and transoms")
    sea = hull.sea
    z = hull.sheer(-22)
    front = -18.21 if sea else -9.937
    width = 3.826
    back = hull.stern + 2.617
    count = 6 if sea else 9
    pitch = (front - back) / count
    material = "vinyl" if sea else "ebony"
    for s in (-1, 1):
        x = width * s
        for i in range(count):
            d = back + pitch * (i + 0.5)
            if sea:
                m.box("ceramic", (x, d, z + 1.873), (0.231, pitch - 0.021, 3.741))
                m.rim("iron", (x - 0.14 * s, d, z + 2.111), 0.557, 0.067, angle=pi / 2, sides=25)
                m.cushion("blueglass", (x - 0.153 * s, d, z + 2.111), (0.029, 0.528, 0.528), sides=23, loops=11)
                for k in range(10):
                    a = tau * k / 10
                    m.cushion(
                        "silver",
                        (x - 0.211 * s, d + 0.551 * cos(a), z + 2.111 + 0.551 * sin(a)),
                        (0.019, 0.038, 0.033),
                        sides=7,
                        loops=4,
                    )
                m.box("vinyl", (s * 3.316, d, z + 0.273), (0.632, pitch - 0.136, 0.294))
                m.box("fibre", (s * 3.316, d, z + 0.467), (0.619, pitch - 0.181, 0.143))
                m.box("studio", (s * 1.907, d, z + 3.661), (0.123, pitch * 0.731, 0.073))
                light("Cabin ceiling", (s * 1.907, d, z + 3.113), 1.197, color=(1.239, 0.67, 0.299))
            else:
                screen(m, x, d, z, pitch, 0.133, 3.371, angle=pi / 2, key="cedar")
                column(m, x, d - pitch * 0.47, z, 3.7, 0.133, "lacquer")
                lantern(m, (x - 0.69 * s, d, z + 2.814), 1.037, "lamp", fringe="teal", illuminated=i % 2 == 1)
                m.box("emberwood", (s * 3.173, d, z + 0.399), (0.793, pitch * 0.964, 0.209))
                m.cushion("teal", (s * 3.071, d, z + 0.571), (0.374, pitch * 0.387, 0.131))
            m.box(material, (x, d, z + 3.716), (0.493, pitch, 0.316))
            m.box(material, (x, d, z + 0.347), (0.297, pitch, 0.694))
            m.box(material, (x, d + 0.5 * pitch, z + 1.831), (0.273, 0.143, 3.69))
            m.box(material, (x * 0.5, d, z + 3.556), (3.891, 0.271, 0.341))
        m.box("iron" if sea else "elm", (s * 3.019, front, z + 1.792), (1.534, 0.37, 3.563))
        m.box("bronze", (s * 2.136, front, z + 1.868), (0.304, 0.471, 3.727))
    m.box("vinyl" if sea else "ebony", (0, back, z + 1.871), (7.614, 0.226, 3.72))
    m.box("ebony" if not sea else "vinyl", (0, front, z + 3.216), (4.712, 0.267, 1.019))
    m.box("vinyl" if sea else "cedar", (0, (front + back) * 0.5, z + 3.816), (8.473, front - back + 0.613, 0.251))
    if sea:
        for i in range(2):
            y = back + 2.396 + i * 5.251
            m.box("ceramic", (0, y, z + 5.127), (6.647, 3.94, 2.377))
            for j in range(8):
                m.box(
                    "slateGlass" if j % 3 else "office",
                    ((j - 3.5) * 0.776, y + 1.986, z + 5.761),
                    (0.684, 0.142, 0.531),
                )
            m.box("vinyl", (0, y, z + 6.363), (7.0, 4.193, 0.193))
        m.pole("vinyl", (0, back + 3.24, z + 6.31), (0, back + 3.416, z + 11.78), 0.93, 1.171, sides=26)
        m.hoop("studio", (0, back + 3.416, z + 11.34), 1.174, 0.078, sides=26)
    else:
        roof(
            m,
            (0, (front + back) * 0.5, z + 3.978),
            9.614,
            front - back + 2.31,
            2.556,
            colour="celadon",
            frame="elm",
        )
    m.build()


def stay(m, hull, top, side, direction):
    """Lead a stay to a framed post, with a spliced eye and a metal cap.

    Use real station coordinates rather than estimating the beam at the
    mast. Keep the working bay by the port passengers clear of rigging.
    """
    y = top[1]
    target = y + direction * 6.374
    positions = ((i, d) for i, d in enumerate(hull.posts())
                 if i % 6 != 3 and direction * (d - y) > 0
                 and (d < -1.31 if y < 0 else d > 1.31))
    _, d = min(positions, key=lambda pair: abs(pair[1] - target))
    foot = Vector((hull.rail(d, side), d, hull.sheer(d) + 1.081))
    anchor = foot + Vector((0, 0, 0.105))
    m.lathe("bronze", foot, [(0.053, -0.071), (0.057, 0.021), (0.047, 0.053)], sides=14)
    m.rim("bronze", anchor, 0.062, 0.014, angle=pi * 0.5, sides=18)
    for h in (-0.193, -0.166, -0.139):
        m.hoop("hemp", foot + Vector((0, 0, h)), 0.061, 0.014, sides=12)
    # The loop passes through the bronze eye. The two tails are bound
    # together with closely spaced turns of thinner marline.
    at = anchor + Vector((0, 0, 0.044))
    upper = Vector(top)
    axis = (upper - at).normalized()
    line = [at + axis * 0.127, at + axis * 0.21]
    for j in range(1, 20):
        u = j / 19
        line.append(line[1].lerp(upper, u) - Vector((0, 0, 0.163 * sin(pi * u))))
    m.cable("hemp", line, 0.023, sides=8)
    m.cable("hemp", [at + axis * 0.147, at + Vector((-0.039, 0, 0.025)),
                     at - Vector((0, 0, 0.029)), at + Vector((0.039, 0, 0.025)),
                     at + axis * 0.143], 0.0167, sides=7)
    radial = axis.orthogonal().normalized()
    tangent = axis.cross(radial)
    lashing = [at + axis * (0.129 + j * 0.00117)
               + 0.023 * (radial * cos(tau * j / 12) + tangent * sin(tau * j / 12))
               for j in range(68)]
    m.cable("hemp", lashing, 0.0073, sides=5)


def deck_lantern(m, x, d, z):
    """Fasten the top hook to the same post and let the tassel hang clear."""
    centre = (x, d, z + 1.454)
    lantern(m, centre, 0.731, "lamp", frame="ebony", fringe="teal", fitted=True)
    offset = 0.263 if x > 0 else -0.263
    m.cable("ebony", [(x, d, z + 1.047), (x + offset, d, z + 1.156),
                       (x + offset, d, z + 1.823), (x + offset * 0.83, d, z + 1.87),
                       (x, d, z + 1.87)], 0.022, sides=9, end_radius=0.013)
    for h in (1.209, 1.263, 1.763, 1.79):
        m.hoop("bronze", (x + offset, d, z + h), 0.021, 0.0071, sides=12)
    m.rim("bronze", (x, d, z + 1.731), 0.071, 0.0077, sides=20)
    m.cushion("gold", (x, d, z + 1.941), (0.023, 0.023, 0.031), loops=6)


def sail(m, hull, x, y, z, side, height, span):
    """A cambered, cross-cut sail with tapering battens, cloth seams and stays."""
    m.pole("elm", (x, y, z), (x, y, z + height + 1.738), 0.189, 0.081, 14)
    m.pole("gold", (x, y, z + height + 1.719), (x, y, z + height + 2.47), 0.117, 0.006)

    def panel(u, v):
        w = span * (1.0 - 0.359 * v)
        return (
            x + side * (0.169 + w * u),
            y - (0.551 + 0.123 * cos(31.0 * v)) * sin(u * pi),
            z + 4.761 + v * (height - 4.761) + 0.911 * u - 0.286 * sin(pi * u),
        )

    prev = None
    for j in range(51):
        v = j / 50
        row = [m.mapped(panel(i / 18, v), i / 18, v) for i in range(19)]
        if prev:
            for i in range(18):
                key = "reefSail" if i in (0, 1, 16, 17) or j in (2, 49) else "rigSail"
                m.smooth.append(len(m.faces))
                m.face(key, prev[i], prev[i + 1], row[i + 1], row[i])
        prev = row
        if j in (0, 50):
            m.cable("cedar", [panel(i / 18, v) for i in range(19)], 0.047, sides=7)
    tip = panel(1.0, 1.0)
    m.cable(
        "hemp",
        [(x, y, z + height + 1.53), ((tip[0] + x) * 0.5, y, z + height + 1.121), tip, panel(1.0, 0.0)],
        0.026,
        sides=7,
    )
    for i in range(8):
        m.hoop("gold", (x, y, z + 0.364 + i * 1.743), 0.189 - 0.009 * i, 0.021, sides=14)
    for sign in (-1, 1):
        stay(m, hull, (x, y, z + height + 0.53), side, sign)


def field(m, key, length, width, columns, rows, height):
    """A dense strip at the ship with wider facets near the horizon."""
    prev = None
    for i in range(rows + 1):
        v = i * 2 / rows - 1
        y = length * v * (0.27 + 0.73 * v * v)
        row = []
        for j in range(columns + 1):
            u = j * 2 / columns - 1
            x = width * u * (0.196 + 0.804 * u * u)
            # The Metal vertex pass computes moving slopes from world metres.
            row.append(m.point((x, y, height)))
        if prev:
            m.band(key, prev, row, smooth=True)
        prev = row


def flying_deck(p, rng):
    """The same planks, mountains, spars and weather in both deck performances."""
    ship = Hull(p)
    ship.build()
    cabin(ship)
    watershed(rng, base=-144, radii=(79, 198, 319), heights=(131, 194, 298), rows=33, columns=324)
    m = Model("Above the cloud deck | mountain islands")
    field(m, "cloudSea", 351, 337, 164, 152, -23.17)
    # Space between the cloud tops and rail. Only rays below the hull
    # acquire this extra optical depth, including the gaps between peaks.
    bpy.context.scene["mist_bank"] = [-187., 187., 38., 0.052]
    bpy.context.scene["mist_ceiling"] = [-12.71, 3.27]
    distant_islands(m, rng, Random("Lee of the spurs"))
    # The approach to the cloud bank has a few nearer crags. Keep a
    # distinct random stream so that the passengers and skyline agree
    # on either side of the chapter change.
    pines = Random("Pass between cloud islands")
    for x, y, z, w, h in ((-27, -9, 7, 7.31, 6.13), (-35, 13, 19, 8.113, 4.731),
                          (-47, 1, 11.73, 8.91, 5.43), (31, 23, 17, 7.17, 7.113),
                          (23, -17, 3, 6.91, 4.713), (13, 59, 9.3, 7.311, 6.713)):
        crag(m, (x, y, z), w, h, pines)
    m.build()
    m = Model("Silk and bamboo | paired outboard spars")
    for side in (-1, 1):
        for i, (y, height, span) in enumerate(((-6.21, 19.7, 9.36), (10.84, 15.71, 7.78), (18.073, 12.11, 4.16))):
            x = side * (ship.beam(y) - 1.27)
            sail(m, ship, x, y, ship.sheer(y), side, height, span)
            for j in range(4):
                h = ship.sheer(y) + 0.326 + 0.103 * j
                m.hoop("hemp", (x, y, h), 0.192, 0.029)
        for j in range(3):
            x = side * 3.711
            y = -4.827 + j * 6.173
            m.pole("ebony", (x, y, 3.41), (x, y, 4.473), 0.164, 0.141)
            m.hoop("bronze", (x, y, 4.431), 0.148, 0.021)
        m.box("ebony", (side * 1.246, 29.871, 5.259), (1.81, 0.202, 0.91))
        m.cable(
            "gold",
            [
                (side * x, y, z)
                for x, y, z in (
                    (2.61, 29.11, 5.91),
                    (1.77, 31.614, 6.423),
                    (0.663, 32.47, 7.184),
                    (0.084, 33.313, 8.191),
                )
            ],
            0.081,
            sides=8,
        )
    ring_seal(m, (0, 30.719, 6.29), 1.316, key="bronze", vertical=True)
    m.build()


def sky_barge(p, rng):
    flying_deck(p, rng)
    clip(5.25, (0, 1.246, 4.57), 7.887, still=3.59)
    for i, (x, y, label) in enumerate(
        (
            (3.661, -1.441, "Passenger A"),
            (4.416, 0.314, "Passenger B"),
            (4.417, 4.31, "Passenger C"),
            (-4.18, 5.511, "Passenger D"),
        ),
        start=2,
    ):
        s = -1 if x < 0 else 1
        height = rng.uniform(1.619, 1.811)
        t = 0.126 + 0.201 * i
        neck = joint(
            "Glance | " + label,
            (x, y, 3.41 + 1.422 * height / 1.69),
            [
                (0, (0, 0, 0), (0, 0, -s * 0.917)),
                (t, (0, 0, 0), (0, 0, -s * 0.894)),
                (t + 0.667, (0, 0, 0), (0, -s * 0.134, s * 0.057)),
                (2.1 + t, (0, 0, 0), (0, -s * 0.118, -s * 0.126)),
                (5.25, (0, 0, 0), (0, -s * 0.077, s * 0.493)),
            ],
        )
        attendant(
            label,
            (x, y, 3.41),
            gaze_at(x, y, (0, -1.31)),
            rng,
            role="dyer" if i in (3, 5) else "porter",
            height=height,
            coat=("mulberry", "linen", "indigo", "pearl")[i - 2],
            trim="ink",
            neck=neck,
        )
    from deck_party import settle_deck

    settle_deck(5.25)


def curtain(m, p, rng):
    # UV carries the initial phase and speed of a whole streak. No part
    # reaches the enclosed space at the stern, even at maximum crosswind.
    for _ in range(6571):
        x = rng.uniform(-19, 20)
        d = rng.uniform(-14.74, 46)
        h = p.elevation(d) if abs(x) < 7.66 else 0.94
        u, v = rng.random(), rng.random()
        r = rng.uniform(0.0037, 0.012)
        delta = Vector((0.199, 0.997, 0.144)) * rng.uniform(0.137, 0.394)
        width = Vector((r, 0, r * 0.47))
        start = Vector((x, d, h))
        m.face(
            "downpour",
            *(m.mapped(start + delta * t + width * s, u, v) for t, s in ((0, -1), (0, 1), (1, 1), (1, -1))),
        )
    for i in range(1813):
        side = 1 if i % 2 else -1
        x = side * rng.uniform(6.747, 10.51)
        y = rng.uniform(-26, 33)
        h = rng.uniform(0.317, 2.81)
        u, v = rng.random(), rng.random()
        r = rng.uniform(0.017, 0.073)
        m.face(
            "whitecap",
            *(
                m.mapped((x + sx * r, y + sy * r, h + sz * r), u, v)
                for sx, sy, sz in ((-0.63, 0.16, 0.1), (0.26, -0.9, 0.637), (0.847, 0.436, -0.673))
            ),
        )


def shields(m):
    # Wrist-sized emitters. The larger shell is integrated along the view
    # segment in the walking shader, so people in front remain unobscured.
    for s in (-1, 1):
        for i in range(2):
            ring_seal(
                m,
                (5.339 * s, 4.617, 6.251),
                0.393 + i * 0.273,
                key="aegis",
                vertical=True,
                angle=pi * 0.5,
                offset=i * 0.224,
                count=9,
            )


def gale(p, rng):
    from sea_life import leviathan, kraken

    ship = Hull(p)
    ship.build()
    cabin(ship)
    bpy.context.scene["swell"] = 0.926
    m = Model("Storm | deep-water wave field")
    field(m, "wave", 254, 233, 245, 272, 0.095)
    m.build()
    m = Model("Storm | rain beyond the cabin and white water")
    curtain(m, p, rng)
    shields(m)
    m.build()
    m = Model("Storm | mooring winches, companionways and steel hatches")
    for s in (-1, 1):
        for j, y in enumerate((-13.67, -4.33, 9.14, 17.89, 25.737)):
            x = s * (ship.beam(y) - 1.386)
            z = p.elevation(y)
            if j % 2:
                m.box("iron", (x, y, z + 0.21), (1.04, 2.31, 0.27))
                m.box("wet", (x, y, z + 0.376), (0.91, 2.047, 0.16))
                for k in (-1, 1):
                    m.cable(
                        "silver",
                        [
                            (x + 0.317 * k, y - 0.14, z + 0.441),
                            (x + 0.317 * k, y - 0.14, z + 0.511),
                            (x + 0.317 * k, y + 0.139, z + 0.511),
                            (x + 0.317 * k, y + 0.139, z + 0.441),
                        ],
                        0.017,
                    )
            else:
                m.lathe(
                    "vinyl",
                    (x, y, z),
                    [
                        (0.391, -0.123),
                        (0.471, 0.189),
                        (0.46, 0.267),
                        (0.261, 0.372),
                        (0.24, 0.623),
                        (0.416, 0.711),
                        (0.35, 0.89),
                    ],
                    sides=19,
                )
                for k in range(5):
                    m.hoop("hemp", (x, y, z + 0.334 + 0.069 * k), 0.291, 0.039, sides=21)
        x = 4.931 * s
        m.pole("iron", (x, -12.671, 4.893), (x, -12.671, 17.211), 0.177, 0.093)
        for k in range(20):
            h = 6.271 + 0.477 * k
            m.pole("iron", (x - 0.301, -12.7, h), (x + 0.319, -12.7, h), 0.024)
        for j in range(3):
            m.cable(
                "vinyl",
                [(x, -12.67, 14.617 + j), (x + 0.917 * s, -7.911, 8.31 + j * 0.29), (x + 1.174 * s, -2.647, 5.83)],
                0.026,
                sides=6,
            )
        light("Storm watch", (s * 4.711, -12.673, 8.41), 4.931, color=(1.167, 0.361, 0.151))
    m.build()
    clip(9.5, (0, 6, 6.864), 29.31, still=3.41)
    leviathan()
    kraken(rng)
    zero = (0, 0, 0)
    for s in (-1, 1):
        x = s * 4.731
        y = 4.617
        pose = joint(
            f"Ward | protector {s}",
            (x, y, p.elevation(y)),
            [
                (0, zero, (0, 0, 0)),
                (1.133, zero, (-0.081, -s * 0.117, 0)),
                (2.841, zero, (0.11, s * 0.147, 0.019)),
                (4.97, zero, (-0.06, -s * 0.054, 0)),
                (5.813, zero, (0.091, -s * 0.139, 0)),
                (6.711, (-0.036 * s, 0.034, 0.083), (0.371, s * 1.426, 0.1)),
                (7.147, (-0.087 * s, 0.074, 0.097), (0.21, s * 1.433, 0.11)),
                (9.5, (0, 0.175, 0.077), (0.21, s * 1.396, 0.12)),
            ],
        )
        # Collapse out towards the rail while keeping the feet away from the visitor.
        for obj in attendant(
            f"Legendary fighter | {s}",
            (x, y, p.elevation(y)),
            s * 1.512,
            rng,
            role="porter",
            coat="indigo",
            trim="silver",
            height=1.821,
            writing=True,
            together=False,
        ):
            bind(obj, pose)
        for i, d in enumerate((-11.611, -6.37, -1.369, 14.711, 21.173)):
            x = s * (4.661 if i < 4 else 4.077)
            height = rng.uniform(1.597, 1.851)
            h = p.elevation(d)
            turn = joint(
                f"On deck | {s} | {i}",
                (x, d, h + height * 0.849),
                [
                    (0, zero, (0, 0.057 * s, 0.111)),
                    (3.224, zero, (0.157, 0.089 * s, -0.146)),
                    (5.637, zero, (0.031, 0.103 * s, 0.129)),
                    (6.784 + 0.087 * i, zero, (-0.227, 0.474 * s, -0.914 * s)),
                    (9.5, zero, (-0.28, 0.363 * s, -0.881 * s)),
                ],
            )
            attendant(
                f"Passenger | {s} | {i}",
                (x, d, h),
                s * 1.364,
                rng,
                neck=turn,
                role="dyer" if i in (0, 3) else "porter",
                height=height,
                weapon=i in (2, 4),
                coat=("fibre", "teal", "linen", "mulberry", "indigo")[i],
                trim="bronze",
            )
