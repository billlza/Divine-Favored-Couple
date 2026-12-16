"""Folded clothing and bedding for the room after repairs. Local Z is height above the mattress."""

import math

import numpy as np
from workshop import empty, mesh, tube


def rounded(value, exponent):
    return math.copysign(abs(value) ** exponent, value)


def section(width, depth, phase, power, index, count):
    """A turned hem. Let one corner fall away from the edge of the stack."""
    theta = math.tau * index / count
    u = rounded(math.cos(theta), power)
    v = rounded(math.sin(theta), power)
    waver = .0019 * math.sin(7 * u + 1.1 * v + phase) + .00087 * math.cos(13 * v + 6 * u + phase)
    return (u * width / 2 + waver, v * depth / 2 + .78 * waver, waver)


def fold(parent, name, centre, size, fabric, piping, phase, rotation=0.):
    """A sewn cushion with separate upper and lower piping. The base sits flat on the next layer."""
    width, depth, height = size
    holder = empty(name, centre, parent)
    holder.rotation_euler.z = rotation
    segments = 72
    rows = 18
    vertices, faces = [], []
    contour = [section(width, depth, phase, .26, i, segments) for i in range(segments)]
    for j in range(1, rows):
        t = math.pi * (j / rows - .5)
        fraction = .5 + .5 * rounded(math.sin(t), .46)
        swell = 1 - .024 * math.exp(-(t / .23) ** 2)
        reach = rounded(math.cos(t), .24) * swell
        for i, (x, y, offset) in enumerate(contour):
            # Slight compression between the halves of the fold, small tension ripples at the short ends.
            pull = math.cos(x * 82 + t + phase) * math.sin(y * 53 - .41 * phase)
            lift = (offset + .00162 * pull) * math.sin(fraction * math.pi)
            vertices.append((reach * x, reach * y, height * fraction + lift))
            if j > 1:
                a = (j - 2) * segments + i
                b = (j - 2) * segments + (i + 1) % segments
                faces.append((a, b, b + segments, a + segments))
    low = len(vertices)
    vertices.extend(((0., 0., 0.), (0., 0., height)))
    top = low - segments
    for i in range(segments):
        b = (i + 1) % segments
        faces.extend(((i, low, b), (low + 1, top + i, top + b)))
    mesh(name + " cloth", vertices, faces, fabric, holder, smooth=True)
    for row in (rows // 2 - 2, rows // 2):
        seam = vertices[row * segments:(row + 1) * segments]
        tube(name + " edge", seam + seam[:1], .0012, piping, holder, 6)
    return holder


def lapel(parent, start, finish, offset, height, fabric, trim):
    """Two overlapping diagonal pieces cut on the bias, each with an edge cord."""
    start = np.asarray(start)
    finish = np.asarray(finish)
    delta = finish - start
    across = np.array((-delta[1], delta[0]))
    across /= np.linalg.norm(across)
    steps = 25
    verts, faces, edge = [], [], []
    for j in range(steps):
        t = j / (steps - 1)
        centre = start + delta * t + .004 * math.sin(4 * t) * across
        for k in range(6):
            u = k / 5
            point = centre + (u - .5) * across * offset
            z = height + .0011 * math.cos(t * 7 + .3) + .00137 * math.sin(u * math.pi)
            verts.append((*point, z))
            if j and k:
                i = j * 6 + k
                faces.append((i - 7, i - 1, i, i - 6))
        edge.append(verts[-1])
    panel = mesh("Folded collar", verts, faces, fabric, parent, smooth=True)
    panel.modifiers.new("Turned seam", "SOLIDIFY").thickness = .0026
    tube("Silk edging", edge, .0011, trim, parent, 7)


def folded_clothes(parent, location):
    """A folded skirt, shift and jacket remain separate from the worn costume of the supper scene."""
    linen = empty("FoldedClothes", location, parent)
    fold(linen, "Ink skirt", (0, 0, 0), (.339, .218, .061), "Blanket indigo", "Quilt trim", .32, -.05)
    fold(linen, "Folded shift", (-.013, -.008, .059), (.307, .204, .034), "Quilt trim", "Unbleached silk", .71, .027)
    coat = fold(linen, "New jacket", (-.006, -.014, .091), (.305, .208, .047), "Unbleached silk", "Willow silk", 1.38, .084)
    lapel(coat, (-.083, .078), (.029, -.061), .036, .047, "Willow silk", "Unbleached silk")
    lapel(coat, (.069, .082), (-.061, -.088), .042, .050, "Willow silk", "Quilt trim")
    for side in (-1, 1):
        fold(coat, "Folded cuff", (.116 * side, -.013, .043), (.059, .164, .023),
             "Unbleached silk", "Willow silk", 1.73 * side, -.18 * side)
    return linen


def bolster(parent):
    fold(parent, "Quilt beneath bolster", (.68, .144, .512), (.357, .561, .095), "Blanket indigo", "Quilt trim", .16)
    support = fold(parent, "Cloth bolster", (.673, .154, .604), (.337, .520, .142), "Blanket indigo", "Willow silk", 1.32, -.080)
    for side in (-1, 1):
        for span in (.21, .228):
            curve = []
            for t in np.linspace(0, math.tau, 54):
                x, z = rounded(math.cos(t), .38), rounded(math.sin(t), .41)
                curve.append((.166 * x, side * span, .071 + .073 * z))
            tube("Bolster binding", curve, .0023, "Quilt trim", support, 7)
