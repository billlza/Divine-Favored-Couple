"""A shared portrait for the messenger's visit and the later rite."""

from math import exp, pi, sin
from random import Random

from court_dress import lashes
from felines import rigid
from fine_hair import strand
from garment import smooth
from geometry import Model
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from movement import FPS, joint
from speaking import act, beats
from street_portrait import untrimmed


def temple(head):
    """Salt-and-pepper stubble at the temples and the folds beside the eye."""
    visage = next(piece for piece in head.pieces if piece.name.endswith(" | visage"))
    colours = visage.data.color_attributes.active_color
    if colours is None or colours.domain != "POINT":
        raise ValueError("Missing complexion")
    rng = Random("Daliang | skin")
    for vertex, tone in zip(visage.data.vertices, colours.data, strict=True):
        x, y, z = vertex.co
        h = z - head.h
        a = abs(x)
        angle = h + 0.011 + 0.23 * (a - 0.051)
        outer = smooth(0.034, 0.06, a) * smooth(0.08, 0.059, a)
        crease = exp(-((angle / 0.00137) ** 2)) + 0.71 * exp(-(((angle + 0.005) / 0.00119) ** 2))
        line = exp(-(((a - 0.019 + 0.431 * (h + 0.044)) / 0.00231) ** 2)) * exp(-(((h + 0.061) / 0.024) ** 2))
        shadow = smooth(-0.032, -0.099, y) * (0.217 * outer * crease + 0.143 * line)
        shade = (1.0 - shadow) * rng.uniform(0.965, 1.017)
        r, g, b, c = tone.color
        tone.color = (r * 0.89 * shade, g * 0.883 * shade, b * 0.94 * shade, c)
        # Preserve the workshop eyelids and the inner lip rolls.
        if outer and y < -0.073:
            vertex.co.y += 0.0027 * outer * crease


def receding(head):
    """Grow short locks from the fitted scalp. Keep the ears clear."""
    rng = Random("Temples")
    cover = next(k for k in head.pieces if k.name.endswith(" | Combed hair"))
    centre = Vector((0, -0.034, head.h - 0.003))
    m = Model("Daliang | comb")
    crown = cover.data.vertices
    # One quad-wide band for each meridian of the workshop scalp.
    count = min(cover.data.polygons[0].vertices[2:])
    rows, residual = divmod(len(crown), count)
    if residual or rows < 17:
        raise ValueError(f"Unexpected scalp weave {count}x{rows}")

    def scalp(u, v):
        i = int(u // 1)
        j = int(v)
        a, b = i % count, (i + 1) % count
        p = crown[j * count + a].co.lerp(crown[j * count + b].co, u - i)
        q = crown[(j + 1) * count + a].co.lerp(crown[(j + 1) * count + b].co, u - i)
        return p.lerp(q, v - j)

    for j in range(843):
        u = rng.uniform(-31.7, 31.7)
        turn = rng.uniform(2.717, 5.71) * (-0.49 if u < -14 else 1.157)
        start = rng.uniform(0.11, 3.1)
        if abs(u) < 15:
            start += rng.uniform(0.17, 1.81)
        end = rng.uniform(13.0, rows - 1.01)
        roll = rng.uniform(0.0009, 0.0059) + 0.0013 * sin(0.79 * u)
        s = 1 if u > 0 else -1
        salt = smooth(13, 27, abs(u))
        grey = rng.random() < 0.019 + salt * 0.233
        length = rng.uniform(0.837, 1.177)
        pts = []
        for k in range(14):
            t = k / 13
            point = scalp(u + turn * sin(t * 1.99), start + t * (end - start))
            normal = (point - centre).normalized()
            bump = roll * sin(t * pi) + 0.00117 * sin(t * 4.17 + u * 0.411)
            point += normal * (
                bump + 0.0014 * sin(0.521 * u + 0.071 * j) * (1.0 - t) ** 3 - 0.00073 * (1.0 - t) ** 4
            )
            point.z -= (0.0093 * salt + 0.0047 * (0.93 + sin(0.719 * u + 0.023 * j))) * (1.0 - t) ** 4 * length
            point.x += 0.0011 * s * salt * (1.0 - t)
            pts.append(point)
        strand(
            m,
            pts,
            rng.uniform(0.000149, 0.000431),
            0.000107,
            pigment="pewterHair" if grey else "inkHair",
            density=0.813,
        )
    comb = m.build()
    comb.location = cover.location
    head.pieces.append(comb)


def beard(base, neck, face, end, label, phrases, height, *, chin_hair=True):
    """Short parted moustache leaves the corners of the mouth in view.
    The lower beard hangs from a separate hinge driven by the jaw opening.
    """
    rng = Random("Daliang | chin")
    tree = BVHTree.FromPolygons([v.co[:] for v in face.data.vertices], [p.vertices[:] for p in face.data.polygons])
    parts = ("beard", "whiskers -1", "whiskers 1") if chin_hair else ("whiskers -1", "whiskers 1")
    for part in parts:
        chin = part == "beard"
        m = Model(label + " | " + part)
        for i in range(860 if chin else 517):
            s = (1 if i % 2 else -1) if chin else (-1 if part.endswith("-1") else 1)
            a = rng.random() ** 0.887
            x = s * (0.0331 * a if chin else 0.00037 + 0.0281 * a)
            z = height - (
                rng.uniform(0.084, 0.109) - 0.012 * a * a
                if chin
                else 0.0531 + 0.0091 * a + rng.uniform(-0.0017, 0.003)
            )
            root = tree.ray_cast((x, -0.241, z), (0, 1, 0), 0.171)[0]
            if root is None:
                raise ValueError(f"Missing {part} root at {x},{z}")
            length = rng.uniform(0.517, 1.093)
            curl = rng.uniform(-0.0033, 0.0031)
            surge = rng.uniform(-0.0041, 0.0031)
            shift = rng.uniform(-0.0013, 0.0013)
            taper = rng.uniform(0.71, 1.11)
            path = []
            for j in range(9):
                t = j / 8
                if chin:
                    dx = 0.0011 * sin(3.71 * t) - a * 0.015 * t + curl * sin(1.93 * t)
                    dy = -0.0099 * sin(t * 2.27) - 0.0031 * t + surge * t
                    dz = -0.031 * t * (1.09 - 0.711 * a * a) * length
                else:
                    dx = (0.011 + 0.007 * a) * length * t + curl * t
                    dy = -0.0063 * sin(t * 2.117) - 0.513 * 0.009 * t + 0.006 * a * t * t + surge * t * t
                    dz = -0.0077 * t - 0.0097 * a * t * t * length + curl * t * t
                path.append(
                    root
                    + Vector(
                        (
                            s * dx + shift * t,
                            dy * taper + 0.0027 + shift * sin(4.17 * t),
                            dz + shift * sin(6.63 * t) * t + 0.00033 * sin(i),
                        )
                    )
                )
            pigment = "tawnyHair" if rng.random() < 0.153 else "inkHair"
            if rng.random() < 0.091:
                pigment = "pewterHair"
            strand(
                m,
                path,
                rng.uniform(0.000164, 0.000347),
                rng.uniform(0.000043, 0.000121),
                pigment=pigment,
                density=rng.uniform(0.71, 0.97),
            )
        hinge = neck
        if phrases:
            poses = []
            for tick in range(1 + round(end * FPS)):
                a, b = beats(phrases, tick)
                if chin:
                    delta = (0, 0.00119 * a - 0.00121 * b, -0.0091 * a)
                    turn = (0.036 * a, 0, 0)
                else:
                    delta = (s * 0.00117 * b, -0.0011 * b, 0.00117 * a + 0.00189 * b)
                    turn = (0, -s * 0.119 * b, 0.0)
                poses.append((tick / FPS, delta, turn))
            pivot = Vector((0, -0.123, height - (0.094 if chin else 0.059)))
            hinge = joint(m.name + " | hinge", base + pivot, poses, parent=neck)
        rigid(m, base, 0.0, 1.0, hinge)


def portrait(base, neck, end, closures, *, height=1.568, phrases=(), brows=()):
    label = "Daliang"
    head = untrimmed(label, base, height, spectacles=False, iris="irisGlaze")
    receding(head)
    temple(head)
    if phrases:
        face = act(head, neck, end, label, phrases, brows, smile=True, astonished=True)
    else:
        face = next(k for k in head.pieces if k.name.endswith(" | visage"))
    beard(base, neck, face, end, label, phrases, height)
    head.attach(neck, closures)
    lashes(head)
