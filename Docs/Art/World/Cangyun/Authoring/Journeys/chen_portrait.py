"""Detail for the two close studies of Chen. The lid margin travels on
its own hinge, including the long closure during the second scene.
"""

from math import cos, exp, pi, sin
from random import Random

from fine_hair import strand
from garment import smooth
from geometry import Model
from mathutils import Vector
from speaking import MouthFit
from street_portrait import contemporary

# The lip finish in complexion() lifts the centre seam by 1.93 mm and
# recesses it by 0.86 mm. Refit all four rolls and the jaw to that seam.
MOUTH = MouthFit(0.00193, 0.000857, 0.00177)


def edge(head, piece, upper):
    paint = piece.data.color_attributes.active_color
    if not paint or paint.domain != "POINT" or len(paint.data) != 45 * 11:
        raise ValueError("Unknown eyelid grid on " + head.name)
    for i, tone in enumerate(paint.data):
        row, j = divmod(i, 45)
        v = row if upper else 10 - row
        # Reduce glare from the very thin rolling margin. Fade it out
        # on the buried corners where the face takes over from the lid.
        span = sin(pi * j / 44)
        band = exp(-((v / (2.11 if upper else 1.29)) ** 2)) * span
        gain = 0.913 - (0.611 if upper else 0.329) * band
        r, g, b, _ = tone.color
        tone.color = (r * gain, g * gain, b * gain * 1.021, 1.0)


def complexion(head):
    face = next(p for p in head.pieces if p.name == head.name + " | visage")
    paint = face.data.color_attributes.active_color
    if not paint or paint.domain != "POINT":
        raise ValueError("No vertex colours on " + head.name)
    for v, colour, lip in zip(face.data.vertices, paint.data, head.parts["lips"], strict=True):
        x, y, h = v.co
        z = h - head.h
        front = smooth(-0.067, -0.099, y)
        lip_mask = front * exp(-(((z + 0.064) / 0.013) ** 4) - (x / 0.031) ** 4)
        v.co.z -= 0.27 * (z + 0.064) * lip_mask
        v.co.y += 0.00113 * lip_mask
        r, g, b, a = colour.color
        rim = front * exp(-(((abs(x) - 0.031) / 0.019) ** 2) - ((z - 0.002) / 0.012) ** 2)
        nostril = front * exp(-(((abs(x) - 0.009) / 0.0061) ** 2) - ((z + 0.043) / 0.0031) ** 2)
        shade = 1 - 0.37 * nostril - 0.121 * rim
        if lip:
            line = exp(-(((z + 0.0637 - 0.0021 * (x / 0.022) ** 2) / 0.00141) ** 2))
            shade *= 0.917 - 0.519 * line
            g *= 0.76
            b *= 0.823
        colour.color = (r * shade, g * shade, b * shade, max(a, 0.91 * lip_mask, 0.81 * nostril))


def hairline(head):
    rng = Random("Chen | morning fringe")
    h = head.h
    m = Model(head.name + " | soft fringe")
    for i in range(27):
        t = (i - 13) / 13
        w = abs(t)
        split = rng.uniform(-0.0073, 0.0073)
        root = Vector((0.047 * t - 0.013, -0.026 + 0.013 * w, h + 0.103))
        end = Vector(
            (0.075 * t + 0.011 + split, -0.119 + 0.052 * w**2, h + 0.021 + 0.036 * w + rng.uniform(-0.023, 0.011))
        )
        guide = Vector((0.079 * t + 0.016, -0.171 + 0.067 * w**2, h + 0.131 - 0.067 * w))
        for j in range(11):
            along = rng.uniform(0.921, 1.034)
            shift = Vector((rng.uniform(-0.0043, 0.0043), rng.uniform(-0.004, 0.004), rng.uniform(-0.007, 0.006)))
            points = []
            for k in range(12):
                u = k * along / 11
                p = root.lerp(guide, u).lerp(guide.lerp(end, u), u)
                p.x += 0.0041 * sin(5 * u + t * 3.11)
                points.append(p + shift * (0.17 + 0.83 * u))
            strand(m, points, rng.uniform(0.00019, 0.00046), 0.000041, density=0.89)
    for s in (-1, 1):
        # Stratify the roots across the temple. Independent placement
        # could quantize adjacent roots into the same world-space vertex
        # even though their guide tangents were different.
        for j in range(47):
            root_y = .018 * ((j + .5) / 47 - .5)
            sway = rng.uniform(-0.009, 0.009)
            length = rng.uniform(0.057, 0.094)
            points = [
                (
                    0.081 * s + 0.003 * cos(4 * u) + s * sway * u,
                    -0.036 - 0.009 * sin(u * pi) + root_y * (1-u) + sway * u,
                    h + 0.066 - length * u,
                )
                for u in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
            ]
            strand(m, points, 0.00023, 0.000037)
    fringe = m.build()
    fringe.location = head.origin
    head.pieces.append(fringe)


def portrait(name, base, height, *, parted=False):
    if parted:
        from parted_hair import side_part

        head = side_part(name, base, height)
    else:
        head = contemporary(name, base, height, iris="irisGlaze")
    complexion(head)
    for piece in head.pieces:
        if "blink_pivot" in piece:
            edge(head, piece, "Upper eyelid" in piece.name)
    if not parted:
        hairline(head)
    return head
