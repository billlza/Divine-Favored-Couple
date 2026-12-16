"""Gathered silk, a double drawstring and hand-sewn edges for Qingran's first gift."""

import math
import random

from mathutils import Vector
from surface_image import glaze
from wanqing_ink import pennant
from wanqing_parcel import PAPER_PLANE
from wanqing_thread import braid
from workshop import MAT, empty, material, mesh, tube

SILK = "Flag silk"
CORD = ("Crimson knot", "Scarlet strand", "Madder twist")
CINCH = .823
LENGTH = .091
CHART = .094
AROUND = 104
ROWS = 109
STITCHES = 27


def finishes():
    colour, roughness, bump = pennant()
    glaze(SILK, colour, roughness, height=bump, repeat=False)
    for name, base in zip(CORD, ((.273, .024, .013), (.456, .056, .031), (.188, .007, .009)), strict=True):
        material(name, base, .526)
    material("Pale gilt thread", (.643, .389, .158), .469, .293)
    material("Flax stitches", (.51, .386, .235), .689)


def gathered(t):
    x = min(1., max(0., (abs(t - CINCH) - .034) / .087))
    return 1 - x * x * (3 - 2 * x)


def section(t):
    s = min(1, t / CINCH)
    gather = max(0, (t - CINCH) / (1 - CINCH))
    dome = math.sqrt(4 * s * (1 - s))
    width = .00042 + .044 * dome * (1 - .417 * s) + .0091 * s ** 5
    width += .0096 * gather ** .827
    depth = .00052 + .0108 * dome + .0039 * s ** 5 + .0041 * gather
    centre = .00126 * math.sin(8.83 * t) + .00109 * t - .00039
    base = PAPER_PLANE + .000113 + .0049 * s ** 6 + .00068 * (s - .33) ** 2
    hold = gathered(t)
    # The two cords share a compressed seat. Preserve the ruffles on either side of it.
    smooth = (width, depth, centre, base)
    seat = (.0112, .00642, .00118, PAPER_PLANE + .0056)
    return tuple(a + (b - a) * hold for a, b in zip(smooth, seat, strict=True))


def cloth(t, angle):
    """Concentrate radial folds in the neck and flare them again in the unbound frill."""
    width, depth, centre, base = section(t)
    lateral, bulge = math.sin(angle), math.cos(angle)
    upper = max(0., t - CINCH) / (1 - CINCH)
    pinch = math.exp(-((t - .756) / .168) ** 2)
    wave = .59 * math.cos(11 * angle + .6 * math.sin(13.6 * t)) + .41 * math.sin(17 * angle - 9.7 * t)
    edge = abs(lateral) ** 4
    release = 1 - gathered(t)
    rumple = math.sin(math.pi * t) * math.sin(76 * t + .7 * math.sin(angle)) * edge
    crease = (.122 * pinch * wave + .215 * upper * wave + .016 * rumple) * release
    x = centre + width * lateral * (1 + crease)
    y = -.048 + LENGTH * t + upper * upper * (.002 * wave + .00098 * math.sin(5 * angle))
    # The face gathers between stitches. The reverse remains flat enough to sit on the wrapping.
    z = base + depth * (1 + bulge * (1 + crease * (.62 + .38 * bulge)))
    z += release * (.00074 * (pinch + upper) * wave * (1 + bulge) + .00029 * rumple)
    return Vector((x, y, z))


def sachet(root):
    verts, faces = [], []
    for j in range(ROWS + 1):
        for i in range(AROUND):
            angle = math.tau * i / AROUND - math.pi / 2
            verts.append(tuple(cloth(j / ROWS, angle)))
            if j:
                a, b = j * AROUND + i, j * AROUND + (i + 1) % AROUND
                faces.append((a - AROUND, b - AROUND, b, a))
    # A fan follows every gather. A nonplanar n-gon across the fluted fabric cuts the edge.
    for row, direction in ((0, -1), (ROWS, 1)):
        _, depth, centre, base = section(row / ROWS)
        middle = len(verts)
        verts.append((centre, -.048 + LENGTH * row / ROWS, base + depth))
        for i in range(AROUND):
            faces.append((middle, row * AROUND + i, row * AROUND + (i + direction) % AROUND))
    silk = mesh("Sewn charm", verts, faces, SILK, root, smooth=True)
    silk.data.materials.append(MAT["Pale gilt thread"])
    layer = silk.data.uv_layers.new(name="Front and back")
    for face in silk.data.polygons:
        column = face.index % AROUND
        side = .25 if column < AROUND // 2 else .75
        if face.index < ROWS * AROUND and column % (AROUND // 2) in (0, AROUND // 2 - 1):
            face.material_index = 1
        for k in face.loop_indices:
            i = silk.data.loops[k].vertex_index
            x, _, _ = verts[i]
            t = (i // AROUND) / ROWS if i < (ROWS + 1) * AROUND else i - (ROWS + 1) * AROUND
            layer.data[k].uv = (side + x / (2 * CHART), t)
    return silk


def stitches(root):
    """Each stitch goes down through the cloth at both ends. The small loops stay mesh geometry."""
    rng = random.Random(8719)
    vertices, faces = [], []
    sides = 7
    for sign in (-1, 1):
        for i in range(STITCHES):
            start = .026 + .753 * i / STITCHES
            span = rng.uniform(.0179, .0212)
            angle = sign * rng.uniform(1.084, 1.146)
            wobble = rng.uniform(-.024, .024)
            arc = []
            for j in range(7):
                f = j / 6
                point = cloth(start + f * span, angle + wobble * f)
                point.z += .000773 * 4 * f * (1 - f) - .00046
                arc.append(point)
            for j, point in enumerate(arc):
                axis = (arc[min(j + 1, len(arc) - 1)] - arc[max(0, j - 1)]).normalized()
                u = axis.cross(Vector((1, 0, 0))).normalized()
                v = axis.cross(u)
                base = len(vertices)
                for k in range(sides):
                    a = k * math.tau / sides
                    vertices.append(tuple(point + .000282 * (math.cos(a) * u + math.sin(a) * v)))
                    if j:
                        p, q = base + k, base + (k + 1) % sides
                        faces.append((p - sides, q - sides, q, p))
    mesh("Hand stitches", vertices, faces, "Flax stitches", root, smooth=True)


def drawstring(root):
    width, depth, cx, base = section(CINCH)
    cy = -.048 + LENGTH * CINCH
    z = base + depth
    for j in range(2):
        points = []
        for i in range(65):
            angle = math.tau * i / 64
            t = CINCH + (.017 if j else -.017)
            p = cloth(t, angle)
            direction = Vector((math.sin(angle) / width, 0, math.cos(angle) / depth)).normalized()
            p += .00127 * direction
            points.append(p)
        braid("Binding cord", points, .00121, CORD, root, pitch=.00511)
    joint = (cx + width + .0097, cy, z)
    for side in (-1, 1):
        start = (cx + width + .00131, cy + .017 * LENGTH * side, z)
        braid("Throat tie", [start, (joint[0], cy + .0015 * side, z)], .00116, CORD, root, pitch=.00542)
    tube("Knot centre", [(joint[0] + .00277 * math.cos(i * math.pi / 14),
                          joint[1] - .0028 + .000116 * i, joint[2] + .0027 * math.sin(i * math.pi / 14))
                         for i in range(56)], .00124, CORD[0], root, 9, guide=(0, 1, 0))
    for sign, length in ((-1, .0142), (1, .0189)):
        path = []
        for i in range(45):
            t = math.tau * i / 44
            path.append((joint[0] + length * .5 * (1 - math.cos(t)),
                         cy + sign * (.00272 + .0044 * (1 - math.cos(t)) + .00375 * math.sin(t)),
                         z + sign * .0019 * math.sin(t) - .00167 * (1 - math.cos(t))))
        braid("Wish loop", path, .00102, CORD, root, pitch=.00542)
    ear = (.043, .016, PAPER_PLANE + .0036)
    braid("Hanging loop", [joint, (.026, .027, .0122), (.033, .026, .0091),
                           (.039, .022, .0061), ear], .00118, CORD, root, pitch=.00573)
    # A continuous trefoil, passing over and under itself instead of intersecting rings.
    toggle = []
    for i in range(121):
        a = i * math.tau / 120
        r = .00287 + .00114 * math.cos(3 * a)
        toggle.append((ear[0] + r * math.cos(2 * a), ear[1] + r * math.sin(2 * a),
                       ear[2] + .00123 * math.sin(3 * a)))
    braid("Button knot", toggle, .000816, CORD, root, pitch=.005)
    bundle = (.0471, .0096, .0035)
    braid("Branch knot", [ear, bundle], .00141, CORD, root, pitch=.0064)
    rng = random.Random(4135)
    for i in range(21):
        column, layer = i // 3 - 3, i % 3 - 1
        length = rng.uniform(.0248, .0284)
        points = []
        for k in range(13):
            distance = k * length / 12
            t = min(1., distance / .0248)
            # Three rows leave the wrap. Spread laterally before they settle onto the paper.
            fan = .000583 * column + (i - 10) * .000781 * t
            x = bundle[0] + .391 * distance + .93 * fan
            y = bundle[1] - .925 * distance + .39 * fan
            z = PAPER_PLANE + .000356 + .002 * (1 - t) ** 2
            z += .000625 * (layer + 1) * min(1, (1 - t) * 2.65)
            points.append((x, y, z))
        tube("Loose tassel", points, [.000224 * (1 - .26 * i / 12) for i in range(13)], CORD[i % 3],
             root, n=6, guide=(0, 0, 1))


def charm(parent):
    finishes()
    root = empty("Keepsake", (-.009, -.002, 0), parent)
    root.rotation_euler.z = -.024
    sachet(root)
    stitches(root)
    drawstring(root)
    return root
