"""Hewn stone with real fractures, stepped mouldings, and cut ornament."""

import numpy as np

from landscape import mesh_object, require, smooth


def hewn_stone(name, center, size, collection, material, rng, *, wear=.24, rotation=(0, 0, 0)):
    half_x, half_y, half_z = (value * .5 for value in size)
    require(min(size) > 0, f"Invalid dimensions for {name}")
    chips = [min(half_x, half_y) * rng.uniform(.12, .47) for _ in range(4)]
    lx, ly = half_x, half_y
    outline = (
        (-lx + chips[0], -ly), (-lx * .37, -ly), (lx * .46, -ly), (lx - chips[1], -ly),
        (lx, -ly + chips[1]), (lx, ly * .19), (lx, ly - chips[2]),
        (lx - chips[2], ly), (lx * .33, ly), (-lx * .37, ly), (-lx + chips[3], ly),
        (-lx, ly - chips[3]), (-lx, -ly * .18), (-lx, -ly + chips[0]),
    )
    width = len(outline)
    vertices = []
    notch = min(half_x, half_y, half_z)
    faults = [rng.uniform(-1, 1) for _ in outline]
    for level, inset in ((-1, .88), (-.74, 1), (.73, 1), (1, .91)):
        for (x, y), fault in zip(outline, faults, strict=True):
            vertices.append((x * inset + notch * wear * rng.uniform(-.72, .72),
                             y * inset + notch * wear * (.65 * fault + rng.uniform(-.42, .42)),
                             half_z * level + notch * wear * (.63 * fault + rng.uniform(-.52, .52))))
    faces = [(ring + j, ring + (j + 1) % width, ring + (j + 1) % width + width, ring + j + width)
             for ring in (0, width, 2 * width) for j in range(width)]
    faces.extend((tuple(reversed(range(width))), tuple(range(3 * width, 4 * width))))
    stone = mesh_object(name, vertices, faces, collection, material, "hewn_masonry")
    stone.location = center
    stone.rotation_euler = rotation
    return stone


MEANDER = ((-.79, -.76), (.75, -.76), (.75, .75), (-.67, .75), (-.67, -.38),
           (.36, -.38), (.36, .35), (-.25, .35), (-.25, -.036))


def incised_stone(name, center, size, lines, width, depth, collection, material, *, rotation=(0, 0, 0), taper=0):
    """Carve a connected front surface, then join it to a solid back."""
    w, d, h = size
    radius = width * .5
    axes = [list(np.linspace(-w * .5, w * .5, 13)), list(np.linspace(-h * .5, h * .5, 14))]
    for start, end in lines:
        for axis, extent, a, b in zip(axes, (w, h), start, end, strict=True):
            for value in (a, b):
                axis.extend(max(-extent * .5, min(extent * .5, value + radius * edge))
                            for edge in (-1.57, -1.06, -.68, 0, .68, 1.06, 1.57))
    xs, zs = (np.array(sorted({round(float(value), 5) for value in axis})) for axis in axes)
    x, z = np.meshgrid(xs, zs)
    cut = np.zeros_like(x)
    for (ax, az), (bx, bz) in lines:
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        distance = np.hypot(x - ax - t * dx, z - az - t * dz)
        cut = np.maximum(cut, 1 - smooth(radius * .66, radius * 1.08, distance))
    t = z / h + .5
    edge = smooth(.82, 1, np.maximum(abs(x) * 2 / w, abs(z) * 2 / h))
    carved = -d * .5 + depth * cut + .046 * edge + .013 * np.sin(8.7 * x + 2.5 * z) * np.sin(4.96 * z)
    x *= (1 - .061 * edge - taper * t ** 2)
    z += min(.047, h * .025) * np.sin(11 * x + 1.4 * t)
    if taper:
        x += w * taper * (.19 * np.sin(7.2 * t) + .10 * np.sin(18.3 * t)) * edge
        cap = smooth(.56, 1, t) * (.26 + .37 * smooth(.31, .94, abs(x) * 2 / w))
        z -= taper * h * cap
        carved += d * taper * .29 * np.sin(9.4 * z + 4.4 * x) * edge
    front = np.stack((x, carved, z), axis=-1).reshape(-1, 3)
    nx, nz = len(xs), len(zs)
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
             for j in range(nz - 1) for i in range(nx - 1)]
    rim = [*range(nx), *(j * nx + nx - 1 for j in range(1, nz)),
           *((nz - 1) * nx + i for i in range(nx - 2, -1, -1)), *(j * nx for j in range(nz - 2, 0, -1))]
    base = len(front)
    back = [(front[i, 0] * .975, d * .5, front[i, 2] * .974) for i in rim]
    for j, a in enumerate(rim):
        k = (j + 1) % len(rim)
        faces.append((a, base + j, base + k, rim[k]))
    faces.append(tuple(range(base + len(rim) - 1, base - 1, -1)))
    obj = mesh_object(name, [*front.tolist(), *back], faces, collection, material, "carved_stone")
    obj.location = center
    obj.rotation_euler = rotation
    return obj


def carved_panel(name, x, y, z, span, depth, height, collection, material):
    scale = span * .47
    design = [(a * scale, height * .23 + b * scale) for a, b in MEANDER]
    return incised_stone(name, (x, y, z), (span, depth, height), list(zip(design, design[1:])),
                         span * .061, depth * .37, collection, material)


def masonry_course(name, x0, x1, y, z, depth, height, columns, collection, materials, rng):
    """Stagger the seams and broken faces of one course."""
    span = (x1 - x0) / columns
    cuts = [x0, *(x0 + span * (i + rng.uniform(-.27, .27)) for i in range(1, columns)), x1]
    for a, b in zip(cuts, cuts[1:]):
        width = b - a
        hewn_stone(name, ((a + b) * .5, y + rng.uniform(-.115, .115), z + rng.uniform(-.041, .041)),
                   (width + .065, depth * rng.uniform(.94, 1.05), height * rng.uniform(.97, 1.076)),
                   collection, rng.choice(materials), rng, wear=rng.uniform(.18, .32),
                   rotation=(rng.uniform(-.025, .025), rng.uniform(-.021, .021), rng.uniform(-.028, .028)))
