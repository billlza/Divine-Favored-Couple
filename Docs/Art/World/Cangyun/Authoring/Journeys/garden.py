"""Bank vegetation, branching crowns and the two private herb gardens."""

from math import cos, sin, tau

from mathutils import Vector
from blossom import bough


def blades(m, xyz, height, rng, *, stems=13, keys=("willow", "reed", "spruce"), flower=None):
    origin = Vector(xyz)
    for j in range(stems):
        a = j * 2.399 + rng.random() * 0.63
        h = height * rng.uniform(0.45, 1.15)
        width = rng.uniform(0.016, 0.065) * height
        out = Vector((cos(a), sin(a), 0))
        tangent = Vector((-sin(a), cos(a), 0))
        root = origin + out * rng.uniform(0, 0.18) * height
        bow = rng.uniform(0.19, 0.92)
        key = rng.choice(keys)
        last = None
        for t in (0.0, 0.42, 0.73, 0.91, 1.0):
            p = (
                root
                + out * bow * h * (0.41 * t + 0.48 * t * t)
                + Vector((0, 0, h * (1.117 * t - 0.52 * bow * t * t * t)))
            )
            r = width * (1.0 - 0.93 * t**2)
            line = [m.point(p + tangent * (sign * r)) for sign in (-1, 1)]
            if last:
                m.band(key, last, line, smooth=True)
            last = line
        if flower and j % 5 == 0:
            m.put(
                flower,
                p,
                out * 0.26 + Vector((0, 0, 1)),
                [(0.017 * h, -0.05 * h), (0.028 * h, 0), (0.011 * h, 0.16 * h)],
                sides=5,
            )


def tuft(m, xyz, axes, rng, *, palette=("pine", "spruce", "willow"), density=53, fine=False):
    """Underside in shadow, with feathered sprigs breaking up the sunny edge."""
    x, y, z = xyz
    rx, ry, rz = axes
    import bpy

    district = bpy.context.scene["district"]
    wet = district in ("rain_stag", "sword_praise")
    elms = district in ("wanqing", "qingyun", "jiange", "yueying")
    if elms or wet:
        # The branch in the existing albedo meets the bottom edge near u=.46.
        stems = 17 if density > 40 else 10
        for _ in range(stems * (2 if wet else 1)):
            a = rng.random() * tau
            forward = Vector((cos(a), sin(a), rng.uniform(-0.31, 0.53)))
            side = Vector((-sin(a), cos(a), rng.uniform(-0.46, 0.41)))
            base = Vector(xyz) + Vector((0, 0, rng.uniform(-0.39, 0.43) * rz))
            key = "mapleSprig" if palette[0] == "autumn" else "willowSprig"
            scale = rx * rng.uniform(0.76, 1.2)
            if wet:
                # Smaller clusters, separated across the branch end. Only
                # the scanned leaves interrupt the silhouette in the squall.
                base += forward * rx * rng.uniform(0.09, 0.39)
                scale *= 0.71
                forward.z -= 0.17
            last = None
            for t in (0.0, 0.49, 1.0):
                row = [
                    m.mapped(
                        base + scale * (forward * t + side * (u - 0.46) + Vector((0, 0, 0.31 * t * (1.0 - t)))),
                        u,
                        t,
                    )
                    for u in (0.0, 1.0)
                ]
                if last:
                    m.band(key, last, row, smooth=True)
                last = row
        if wet:
            return
        density = density // 3
    elif fine:
        # Each secondary twig bears folded pairs. Its silhouette is carried
        # by the vein, a lighter face and a shaded face, rather than a plane.
        for branch in range(9):
            theta = 2.399 * branch + rng.uniform(-0.26, 0.26)
            out = Vector((cos(theta), sin(theta), rng.uniform(-0.41, 0.63)))
            tangent = Vector((-sin(theta), cos(theta), rng.uniform(-0.37, 0.23)))
            root = Vector(xyz)
            tip = root + out * rx * rng.uniform(0.72, 1.15)
            m.pole("bark", root, tip, rx * 0.014, rx * 0.004, 4)
            for j in range(6):
                base = root.lerp(tip, 0.083 + 0.16 * j)
                spread = (1 if j % 2 else -1) * rng.uniform(0.19, 0.349)
                axis = tangent * (spread * rx) + out * (0.156 * rx)
                side = Vector((-axis.y, axis.x, axis.z * 0.29)) * 0.361
                crest = base + axis * 0.536
                apex = base + axis + Vector((0.0, 0.0, rz * 0.093))
                fold = crest + Vector((0.0, 0.0, 0.066 * rz))
                middle = (m.point(base), m.point(fold), m.point(apex))
                key = rng.choice(palette)
                for sign in (-1, 1):
                    outer = m.point(crest + side * sign)
                    m.face(key, middle[0], outer, middle[1])
                    m.face(key, middle[1], outer, middle[2])
        density = max(6, density // 3)
    else:
        # Young side branches carry split leaflets at slightly different angles.
        # Keep genuine holes between them instead of filling the crown with a solid.
        for branch in range(7):
            theta = 2.399 * branch + rng.uniform(-0.29, 0.29)
            out = Vector((cos(theta), sin(theta), rng.uniform(-0.28, 0.61)))
            tangent = Vector((-sin(theta), cos(theta), rng.uniform(-0.21, 0.21)))
            tip = Vector(xyz) + out * rx * 0.84
            m.pole("bark", xyz, tip, rx * 0.019, rx * 0.006, 4)
            for j in range(4):
                base = Vector(xyz).lerp(tip, 0.127 + 0.25 * j)
                lateral = (1 if j % 2 else -1) * rx * rng.uniform(0.237, 0.391)
                crown = base + tangent * lateral + out * 0.27 * rx
                m.face(
                    rng.choice(palette),
                    m.point(base - out * 0.041 * rx),
                    m.point(base + tangent * lateral),
                    m.point(crown),
                    m.point(base + out * 0.312 * rx),
                )
                m.face(
                    rng.choice(palette),
                    m.point(base),
                    m.point(crown - out * 0.041 * rx),
                    m.point(crown + out * 0.312 * rx + Vector((0, 0, 0.11 * rx))),
                )
    for i in range(density):
        a = i * 2.399
        side = Vector((-sin(a), cos(a), 0))
        d = rng.uniform(0.19, 1.0)
        origin = Vector((x + rx * d * cos(a), y + ry * d * sin(a), z + rz * (1.0 - d * d) * rng.uniform(-0.5, 0.9)))
        r = rx * rng.uniform(0.041, 0.16) if fine else rx * rng.uniform(0.091, 0.284)
        front = Vector((cos(a) * r, sin(a) * r, rng.uniform(-0.32, 0.79) * r))
        sideways = side * r * rng.uniform(0.48, 0.89)
        key = rng.choice(palette)
        for j in (-1, 1):
            base = origin + sideways * 0.74 * j
            tip = origin + front * (1.48 + j * 0.17) + sideways * 0.35 * j
            m.face(
                key,
                m.point(origin - 0.37 * front),
                m.point(base),
                m.point(tip),
                m.point(origin + front * 0.5 + Vector((0, 0, r * 0.41))),
            )
        if i % 4 == 0:
            tip = origin + front * 1.69
            m.face(
                palette[-1],
                m.point(tip - sideways * 0.56),
                m.point(tip + sideways * 0.48),
                m.point(tip + front * 0.5 + Vector((0, 0, 0.51 * r))),
            )


def tree(m, xyz, height, rng, *, species="pine", full=True, fine=False):
    """A broad fan, a leaning bank willow or a spring tree. Units are metres."""
    r = height * rng.uniform(0.022, 0.034)
    at = Vector(xyz)

    def up(h):
        return Vector((0.0, 0.0, height * h))

    lean = Vector((rng.uniform(-0.19, 0.19), rng.uniform(-0.095, 0.095), 0.0)) * height
    spine = [
        at + up(t) + lean * (t * (1.37 - 0.43 * t)) + Vector((r * 0.86 * sin(11 * t), r * 0.61 * sin(8 * t), 0))
        for t in (-0.06, 0.0, 0.23, 0.42, 0.66, 0.89, 0.984)
    ]
    m.cable("bark", spine, r * 1.18, sides=10 if full else 6, end_radius=r * 0.17)
    if full:
        for i in range(7):
            a = i * tau / 7
            radial = Vector((cos(a), sin(a), 0.0))
            m.cable(
                "bark",
                [
                    at + up(0.106),
                    at + radial * 1.12 * r + up(0.035),
                    at + radial * r * 2.57,
                    at + radial * r * 4.0 - up(0.047),
                ],
                r * 0.68,
                sides=5,
                end_radius=r * 0.14,
            )
    palettes = {
        "pine": ("pine", "spruce", "pine", "willow"),
        "willow": ("spruce", "willow", "reed"),
        "plum": ("bud", "blush", "blush", "lotus"),
        "maple": ("autumn", "wheat", "bud"),
        "snow": ("pine", "spruce", "snow"),
    }
    palette = palettes[species] if species != "peach" else None
    for i in range(11 if full else 7):
        a = i * 2.3999 + rng.uniform(-0.27, 0.27)
        lateral = Vector((-sin(a), cos(a), 0))
        radial = Vector((cos(a), sin(a), 0))
        index = 2 + i * 4 // (11 if full else 7)
        base = spine[index].lerp(spine[index + 1], rng.uniform(0.04, 0.87))
        span = height * rng.uniform(0.19, 0.339) * (1.23 - 0.119 * index)
        hook = span * rng.uniform(-0.21, 0.28)
        hinge = base + span * 0.66 * radial + up(0.121) + lateral * hook
        tip = base + span * radial + up(rng.uniform(0.13, 0.22)) + lateral * hook * 0.71
        m.cable(
            "bark",
            [base, base + span * 0.28 * radial + up(0.052), hinge, tip],
            r * rng.uniform(0.23, 0.49),
            sides=6,
            end_radius=r * 0.045,
        )
        for j in [-1, 0, 1] if full else [0]:
            point = (
                tip
                if j == 0
                else hinge + lateral * span * 0.52 * j + radial * span * 0.37 + up(rng.uniform(0.051, 0.105))
            )
            if j:
                m.pole("bark", hinge, point, r * 0.184, r * 0.041, 5)
            size = height * rng.uniform(0.094, 0.186) * (1.0 if full else 1.36)
            if species == "peach":
                bough(m, point, (size, size * 0.93, size * 0.65), rng, fine=fine)
                continue
            tuft(
                m,
                point,
                (size, size * 0.93, size * (0.381 if species == "pine" else 0.65)),
                rng,
                palette=palette,
                density=56 if full else 28,
                fine=fine,
            )
            if species == "willow":
                for k in range(6 if full else 3):
                    start = point + lateral * size * rng.uniform(-0.72, 0.72)
                    span_d = height * rng.uniform(0.23, 0.58)
                    previous = None
                    for step in range(13):
                        t = step / 12
                        centre = (
                            start
                            + radial * size * (0.25 + 0.62 * t)
                            + lateral * 0.109 * sin(8 * t + k)
                            - Vector((0, 0, t * span_d))
                        )
                        if previous is not None:
                            width = height * 0.0048 * (1.0 - 0.7 * t)
                            m.face(
                                "willow",
                                m.point(previous - lateral * width),
                                m.point(centre),
                                m.point(previous + lateral * width),
                            )
                            for side in (-1, 1):
                                m.face(
                                    rng.choice(palette),
                                    m.point(previous),
                                    m.point(centre),
                                    m.point(centre + lateral * side * width * 4.0 - Vector((0, 0, 0.058))),
                                )
                        previous = centre
    if species == "peach":
        bough(m, spine[-1], (height * 0.164, height * 0.171, height * 0.091), rng, fine=fine)
    else:
        tuft(m, spine[-1], (height * 0.176, height * 0.18, height * 0.099), rng, palette=palette, density=77)


def flowers(m, xyz, rng, *, heads=7):
    """Curved rays around the disc of each chrysanthemum."""
    root = Vector(xyz)
    for j in range(heads):
        a = j * 2.399
        h = rng.uniform(0.37, 0.77)
        direction = Vector((cos(a), sin(a), 0.0))
        tip = root + direction * 0.213 + Vector((0, 0, h))
        m.cable(
            "willow",
            [root, root + direction * 0.142 + Vector((0, 0, h * 0.46)), tip],
            0.0059,
            sides=4,
            end_radius=0.0034,
        )
        key = rng.choice(("wheat", "linen", "pearl", "wheat"))
        for k in range(22):
            angle = k * 2.399
            radial = Vector((cos(angle), sin(angle), 0))
            side = Vector((-sin(angle), cos(angle), 0))
            length = 0.071 - 0.024 * (k % 3) / 3
            middle = tip + radial * 0.59 * length + Vector((0, 0, 0.01))
            petal = tip + radial * length + Vector((0, 0, 0.013 + 0.016 * (k % 3)))
            m.face(
                key, m.point(tip), m.point(middle + side * 0.012), m.point(petal), m.point(middle - side * 0.012)
            )
        m.cushion("ochre", tip, (0.017, 0.017, 0.021), loops=4, sides=8)
    blades(m, root, 0.44, rng, stems=15)


def cactus(m, xyz, height, rng):
    x, y, z = xyz
    r = height * 0.097
    m.lathe(
        "willow",
        xyz,
        [(r * 0.58, 0), (r, 0.25 * height), (r, 0.89 * height), (r * 0.91, 0.965 * height), (r * 0.43, height)],
        sides=18,
        irregular=0.087,
    )
    for j in range(11):
        a = j * tau / 11
        m.cable(
            "spruce",
            [
                (x + r * f * cos(a), y + r * f * sin(a), z + t * height)
                for f, t in [(0.61, 0.019), (0.97, 0.241), (1.0, 0.89), (0.91, 0.956), (0.43, 0.998)]
            ],
            r * 0.047,
            sides=4,
        )
        for k in range(7):
            zz = z + height * (0.23 + k * 0.1)
            m.pole(
                "wheat",
                (x + r * 0.912 * cos(a), y + r * 0.912 * sin(a), zz),
                (x + r * 1.24 * cos(a), y + r * 1.24 * sin(a), zz + 0.029),
                0.0047,
                0.001,
                3,
            )
    for side in (-1, 1):
        h = height * rng.uniform(0.29, 0.54)
        base = (x + side * r * 2.34, y + 0.023, z + h)
        m.cable(
            "willow",
            [
                (x, y, z + h - 0.069),
                base,
                (base[0] + side * r * 0.44, y, z + h + 0.13),
                (base[0] + side * r * 0.44, y, z + h * 1.7),
            ],
            r * 0.61,
            sides=9,
            end_radius=r * 0.55,
        )
    for i in range(6):
        a = tau * i / 6
        m.cushion(
            "lotus",
            (x + 0.027 * cos(a), y + 0.027 * sin(a), z + height + 0.027),
            (0.023, 0.04, 0.034),
            loops=4,
            sides=6,
            yaw=a,
        )


def valley(m, p, lo, hi, rng, *, floor="fern", rise=4.3, width=64.0, gully=False, apron=0.0):
    """Grade the valley floor smoothly away from the walk, leaving space for the foundations."""
    for side in (-1, 1):
        last = None
        for i in range(int(hi - lo) + 1):
            y = lo + i
            row = []
            for j in range(29):
                distance = 0.113 * j + 0.001184 * j**3
                distance *= width / 29.18
                edge = p.edge(y, side)
                x = edge + side * (distance - 0.13)
                a = 0.55 * sin(0.387 * x + 0.122 * y) + 0.391 * cos(0.326 * y - 0.196 * x)
                h = p.elevation(y) - 0.17 + (distance / width) ** 1.34 * rise
                h += min(1.0, max(0.0, distance - 0.4) * 0.486) * (0.817 * a + rng.uniform(-0.176, 0.176))
                if apron:
                    # The surface cannot grow through a paved shoulder.
                    weight = min(1.0, max(0.0, (distance - apron) / 1.93))
                    h = min(h, p.elevation(y) - 0.37 + weight * 2.36)
                if gully:
                    # A level trench under the cell bank reaches all the way
                    # to the rear wall. The valley turns upward outside it.
                    if y > 23.0 and abs(x) < 7.4:
                        h = -4.37
                    elif y <= 23.0:
                        h = max(h, min(2.89, p.elevation(y) - 0.231 + 0.738 * max(0.0, distance - 1.3)))
                row.append(m.point((x, y, h)))
            if last:
                m.band(floor, *((last, row) if side > 0 else (row, last)), smooth=True)
            last = row


def fringe(
    m, p, y0, y1, rng, *, left=1.0, right=3.52, density=2.0, scale=0.491, palette=("reed", "willow", "spruce")
):
    for side in (-1, 1):
        for j in range(round((y1 - y0) * density)):
            y = rng.uniform(y0, y1)
            x = p.edge(y, side) + side * rng.uniform(left, right)
            z = p.elevation(y) - 0.26
            blades(m, (x, y, z), rng.uniform(0.47, 1.54) * scale, rng, stems=9, keys=palette)
