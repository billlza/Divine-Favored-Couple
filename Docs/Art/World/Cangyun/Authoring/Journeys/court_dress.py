"""Ceremonial hair and ear ornaments on the measured Yaochi scalp.

The small filigree rests on pins in the coiled knot. The ornaments hang
from ear vertices in the neutral head and inherit the fitted neck hinge.
"""

from dataclasses import replace
from math import pi, sin, cos, tau, exp
from random import Random
from mathutils import Vector

from fine_hair import strand
from felines import rigid
from geometry import Model
from garment import smooth
from jasmine import flower_clip
from movement import FPS, joint
from seated_portrait import Portrait, heads
from unbound_hair import crown

UP = Vector((0, 0, 1))
ZERO = (0.0, 0.0, 0.0)


def lip_colour(head):
    face = next(m for m in head.pieces if m.name == head.name + " | visage")
    channel = face.data.color_attributes.active_color
    if not channel or channel.domain != "POINT":
        raise ValueError("Missing facial tint on " + head.name)
    # The edge between the lips curves up at the corners. The crease is
    # confined to the actual vermilion and does not continue onto the skin.
    for v, colour, lip in zip(face.data.vertices, channel.data, head.parts["lips"], strict=True):
        x, y, z = v.co
        h = z - head.h
        # Keep the philtrum and chin continuous with the closed mouth.
        # The imported neutral expression leaves the lower lip prominent.
        if abs(h + 0.064) < 0.027 and y < -0.092:
            weight = exp(-(((h + 0.064) / 0.014) ** 4) - (x / 0.028) ** 4) * smooth(-0.093, -0.117, y)
            v.co.z += weight * (0.213 * (-0.064 - h) + 0.0011 * (x / 0.02) ** 2)
            v.co.y += weight * 0.0017
        if lip:
            edge = 0.0637 - 0.00333 * (abs(x) / 0.022) ** 2
            rim = exp(-(((h + edge) / 0.00139) ** 2))
            weight = smooth(0.024, 0.019, abs(x))
            r, g, b, a = colour.color
            colour.color = (
                r * (1.0 - 0.39 * rim) * 1.13,
                g * (1.0 - 0.67 * rim) * 0.61,
                b * (1.0 - 0.63 * rim) * 0.706,
                max(a, 0.866 * weight),
            )
        # Preserve the width of the jaw and the throat. Allow clearance
        # at the back of the collar even when looking down into the bowl.
        v.co.z -= 0.019 * smooth(-0.087, -0.142, h) * smooth(-0.087, -0.03, y)
    face.data.update()


def knot(m, trim, at, rng):
    m.cushion("hair", at, (0.069, 0.061, 0.074), sides=31, loops=21)
    for j in range(51):
        theta = j * tau / 51
        path = []
        for k in range(25):
            u = k / 24
            t = 0.094 + u * (pi - 0.186)
            a = theta + 2.743 * u
            radial = 0.00167 * sin(a * 7 + u * 6)
            path.append(
                at
                + Vector(((0.069 + radial) * sin(t) * cos(a), (0.061 + radial) * sin(t) * sin(a), -0.074 * cos(t)))
            )
        m.cable("hair", path, 0.0041, sides=5, end_radius=0.00197)
        strand(
            m,
            [p + (p - at).normalized() * 0.0034 for p in path],
            0.0013,
            0.00017,
            density=rng.uniform(0.473, 0.963),
        )
    pin = at + Vector((0, -0.035, -0.007))
    trim.pole("gold", pin - Vector((0.146, 0, 0.018)), pin + Vector((0.143, 0, 0.018)), 0.0031, 0.0021, sides=12)
    for side in (-1, 1):
        p = pin + Vector((side * 0.142, 0, 0.018 * side))
        flower_clip(trim, p, 0.013, side)
        trim.cushion("jade", p, (0.006, 0.007, 0.006), sides=13, loops=8)
    for i in range(2):
        row = []
        for k in range(45):
            a = -1.37 + 2.74 * k / 44
            row.append(at + Vector((0.081 * sin(a), -0.072 * cos(a), -0.024 + 0.017 * i + 0.006 * cos(2 * a))))
        trim.cable("gold", row, 0.00157, sides=7)
    for k in range(-4, 5):
        a = k * 0.299
        normal = Vector((sin(a), -cos(a), 0))
        v = UP.cross(normal)
        centre = at + Vector((0.081 * sin(a), -0.072 * cos(a), -0.017 + 0.006 * cos(2 * a)))
        trim.cushion("jade" if k % 2 == 0 else "pearlGlaze", centre, (0.0047, 0.0047, 0.0061), sides=13, loops=8)
        sweep = []
        for j in range(26):
            f = tau * j / 25
            sweep.append(
                centre + 0.0114 * sin(f) * v + 0.0227 * (1 + cos(f)) * UP + (0.001 + 0.002 * sin(2 * f)) * normal
            )
        trim.cable("gold", sweep, 0.00113, sides=6)
        trim.cushion("pearlGlaze", sweep[0], (0.0027,) * 3, sides=11, loops=7)


def parting(m, root, rng):
    for side in (-1, 1):
        for j in range(126):
            # Fan out along the curved brow, then turn back over the ear.
            fraction = j / 125
            start = root(side * (0.0021 + 0.035 * fraction), -0.103 + 0.012 * fraction)
            tip = rng.uniform(0.139, 0.233) if j % 4 else rng.uniform(0.062, 0.117)
            width = rng.uniform(-0.0051, 0.0049)
            contour = []
            for k in range(23):
                t = k / 22
                roll = sin(3.9 * t + 0.39 * side)
                x = start.x + side * (0.072 + width - abs(start.x)) * (1 - (1 - t) ** 2.613) + 0.0037 * roll
                y = start.y - 0.027 * sin(5.81 * t) - 0.021 * t + 0.081 * t**2 + width
                z = start.z + 0.022 * sin(5.43 * t) - 0.049 * t - 0.11 * fraction * t * (1 - t) - tip * t**2
                contour.append(Vector((x, y, z)))
            # Each root is placed on the scanned head, rather than a
            # shared forehead line. Vary the core-to-flyaway ratio.
            contour[0] = start
            if j % 9 == 0:
                m.cable("hair", contour, 0.00173, sides=5, end_radius=0.00017)
            strand(m, contour, rng.uniform(0.00049, 0.00147), 0.000071, density=rng.uniform(0.569, 0.974))


def pendants(head, neck, seconds, gaze, trim):
    face = next(m for m in head.pieces if m.name == head.name + " | visage")
    ears = [v.co.copy() for i, v in enumerate(face.data.vertices) if head.parts["ears"][i]]
    for side in (-1, 1):
        lobe = min((v for v in ears if side * v.x > 0), key=lambda v: v.z)
        anchor = lobe + Vector((0.005 * side, -0.0041, 0.0031))
        trim.pole("gold", lobe, anchor, 0.0023, sides=8)
        trim.cushion("pearlGlaze", anchor, (0.0031, 0.0043, 0.0047), sides=10)
        label = head.name + f" | jade drop {side:+}"
        m = Model(label)
        tip = anchor + Vector((0.0037 * side, 0.0014, -0.043))
        m.pole("gold", anchor, tip, 0.00089, 0.00073, sides=6)
        for j in range(1, 6):
            p = anchor.lerp(tip, j / 6)
            m.cushion("gold" if j != 3 else "pearlGlaze", p, (0.00197, 0.0021, 0.00251), sides=10)
        m.cushion("jade", tip, (0.0047, 0.0047, 0.011), sides=17, loops=10)
        m.hoop("gold", tip, 0.00497, 0.00071, sides=13)
        # Damped lag on the neck's roll and pitch. Each earring pivots
        # at its own lobe, not the centre of the head.
        angles = Vector()
        velocity = Vector()
        keys = []
        for k in range(1 + round(seconds * FPS)):
            t = k / FPS
            x, y, _ = gaze(t)
            target = Vector((-x, -y + 0.016 * side, 0))
            if k == 0:
                angles = target.copy()
            for _ in range(4):
                velocity += ((target - angles) * 179.0 - velocity * 9.5) / (4 * FPS)
                angles += velocity / (4 * FPS)
            keys.append((t, ZERO, tuple(angles)))
        motion = joint(label + " swing", head.origin + anchor, keys, parent=neck)
        rigid(m, head.origin, 0, 1, motion)


def mistress(timing, seconds, gaze, *, words=(), brows=(), hair_fit=parting, lash_fit=None):
    def fit(name, role, base, neck, h):
        head = Portrait(name, role, base, h, iris="irisGlaze")
        head.pattern = replace(head.pattern, skin=(0.696, 0.419, 0.331), hair=(0.019, 0.016, 0.017))
        heads.build(head, beard=False, headwear=False)
        lip_colour(head)
        locks = Model(name + " | comb and temples")
        trim = Model(name + " | lotus coronet")
        root = crown(head)
        rng = Random("Yaochi | hairpin")
        knot(locks, trim, root(0.0, 0.013) + UP * 0.03, rng)
        hair_fit(locks, root, rng)
        pendants(head, neck, seconds, gaze, trim)
        rigid(locks, base, 0, 1, neck)
        rigid(trim, base, 0, 1, neck)
        if words:
            from speaking import act

            act(head, neck, seconds, name, words, brows, astonished=True)
        head.attach(neck, timing)
        (lashes if lash_fit is None else lash_fit)(head)

    return fit


def lashes(head):
    """Root a fine, tapered fan on each moving upper lid. It uses the
    eyelid hinge through blinks; no strokes are baked onto the eyeball."""
    upper = [part for part in head.pieces if "Upper eyelid" in part.name]
    if len(upper) != 2:
        raise ValueError("Missing eyelid on " + head.name)
    for lid in upper:
        if not lid.parent or len(lid.data.vertices) < 45:
            raise ValueError("No upper eyelid joint")
        edge = [v.co.copy() for v in lid.data.vertices[:45]]
        side = 1 if edge[22].x > 0 else -1
        rng = Random(lid.name + " | bloom")
        m = Model(head.name + f" | lashes {side:+}")
        for j in range(2, 42):
            p = edge[j]
            t = j / 44 if side > 0 else 1 - j / 44
            reach = 0.0017 + 0.0021 * t + 0.00081 * sin(t * pi)
            offset = 0.00017 * rng.uniform(-1, 1)
            row = []
            for k in range(6):
                u = k / 5
                q = p + Vector(
                    (
                        side * reach * u * (0.291 + 0.317 * t) + u * offset,
                        -reach * (0.731 * u - 0.137 * u * u),
                        reach * (0.661 * u * u - 0.171 * u),
                    )
                )
                row.append(q)
            strand(m, row, rng.uniform(0.00016, 0.00028), 0.000043, density=0.91)
        rigid(m, head.origin, 0, 1, lid.parent)


def neckline(m, coat, trim):
    """A turned facing around the standing collar. Close the back first,
    before splitting into the crossed borders at the front."""
    prior = None
    for step in range(15):
        t = step / 14
        row = []
        for i in range(73):
            a = tau * i / 72
            y = -cos(a)
            front = max(0, -y) ** 2.7
            back = max(0, y)
            h = 1.394 + 0.063 * t - 0.049 * front**1.91 + 0.021 * back
            x = (0.092 - 0.021 * t + 0.013 * front) * sin(a)
            depth = (0.079 - 0.017 * t + 0.056 * front - 0.023 * back) * y - 0.003
            row.append(m.mapped((x, depth, h), i / 72, t))
        if prior:
            key = trim if step in (2, 12) else "silkHem" if step > 12 else coat
            m.band(key, prior, row, smooth=True)
        prior = row
    for side in (-1, 1):
        paths = []
        for i in range(6):
            a = 0.41 + i * 0.127
            paths.append(
                (
                    0.077 * sin(a) * side,
                    -0.008 - (0.065 + 0.056 * max(0, cos(a)) ** 2.7) * cos(a),
                    1.442 - 0.049 * cos(a) ** 5.1,
                )
            )
        m.cable("gold", paths, 0.0011, sides=6, end_radius=0.0007)


def waist_clasp(m, trim):
    """Secure a short jade plaque and twin clasps to the broad belt.
    Keep the lower edge above the first free fold of the moving skirt."""
    for s in (-1, 1):
        for j in range(7):
            angle = s * (0.377 + j * 0.169)
            x = 0.178 * sin(angle)
            y = 0.009 - 0.126 * cos(angle)
            m.cushion(trim, (x, y, 0.976), (0.013, 0.013, 0.023), sides=10, loops=6)
            m.cushion("gold", (x * 1.041, y * 1.047, 0.979), (0.0083, 0.0083, 0.0083), sides=11, loops=6)
        centre = Vector((0.086 * s, -0.108, 0.976))
        m.cushion("gold", centre, (0.025, 0.014, 0.031), sides=16, loops=9)
        m.cushion("jade", centre + Vector((0.002 * s, -0.009, 0)), (0.017, 0.009, 0.023), sides=16, loops=11)
