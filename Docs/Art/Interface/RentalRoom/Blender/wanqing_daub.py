"""The two breaches in the rain shelter. Room coordinates are metres, with front facing -Y."""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from wanqing_lacquer import centre_grid, field, scratches, smooth

NAME = "Eroded daub"
CORE = "Exposed daub"
DEPTH = .119
NX, NZ = 88, 46


@dataclass(frozen=True)
class Opening:
    centre: tuple[float, float]
    radius: tuple[float, float]
    # Bounds on the wall grid. Each hole borrows a complete, simple perimeter.
    frame: tuple[int, int, int, int]


BREACHES = (
    Opening((-.402, 1.261), (.538, .508), (20, 50, 10, 35)),
    Opening((1.465, .252), (.325, .216), (63, 83, 0, 12)),
)
# Depth through the wall, fraction of the crumbling shoulder, cross-section UV.
PROFILE = ((0., 1., .015), (.025, .62, .094), (.093, .36, .168), (.205, .04, .265),
           (.438, -.13, .426), (.612, .02, .558), (.788, -.041, .71), (.91, .27, .816),
           (.979, .65, .907), (1., 1., .985))


def interior():
    """Wet veins in the clay, dry chalk on each shoulder and straw in the broken edges."""
    rng = np.random.default_rng(2804)
    u, v = centre_grid(512, 256)
    lump = field(rng, u, v, 28, 14)
    grit = field(rng, u, v, 134, 67)
    sand = field(rng, u, v, 397, 205)
    grains = .26 * lump + .42 * grit + .32 * sand
    straw = scratches(rng, u, v)
    depth = smooth((.5 - np.abs(v - .5) + .087 * grains) / .243)
    damp = depth * (.557 + .246 * field(rng, u, v, 9, 5) + .16 * grains)
    fissure = np.exp(-np.square((lump + .13 * grit - .308 * sand) * 12)) * depth
    chalk = np.array((.611, .542, .455))
    centre = np.array((.482, .371, .245))
    albedo = chalk + (centre - chalk) * depth[:, :, None]
    albedo *= (1. + .439 * grains - .396 * damp - .27 * fissure)[:, :, None]
    albedo += (.378, .329, .194) * (straw * (.48 + .52 * depth))[:, :, None]
    height = 1.26 * grains + .41 * straw - .57 * fissure + .28 * lump
    roughness = .872 - .331 * damp + .043 * grit + .042 * straw
    return albedo, roughness, height


def perimeter(left, right, bottom, top):
    """Walk once round the given rectangle, anticlockwise as seen from the room."""
    i = np.arange(left, right)
    j = np.arange(bottom, top)
    return np.r_[bottom * (NX + 1) + i, j * (NX + 1) + right,
                 top * (NX + 1) + i[::-1] + 1, (j[::-1] + 1) * (NX + 1) + left]


def surface(xz, depth):
    x, z = xz.T
    y = 1.552 + .0087 * np.sin(4.75 * x + 2.49 * z) + .0031 * np.cos(25.7 * x - 27.3 * z)
    return np.column_stack((x, y + DEPTH * depth, z))


def courses(opening, outer, rng):
    """Each spoke stays within one angular sector. Project the same break through both sides."""
    radial = outer - opening.centre
    distance = np.linalg.norm(radial, axis=1)
    axis = radial / distance[:, None]
    theta = np.arctan2(axis[:, 1], axis[:, 0])
    radius = 1. / np.linalg.norm(axis / opening.radius, axis=1)
    profile = .083 * np.sin(3 * theta + .63) + .063 * np.cos(7 * theta) + .045 * np.sin(15 * theta + .79)
    fracture = profile + rng.uniform(-.046, .046, len(radius))
    # A worn lip softens a single chip without rounding off the large missing chunks.
    radius *= 1. + .62 * fracture + .19 * (np.roll(fracture, -1) + np.roll(fracture, 1))
    gap = distance - radius
    if min(gap) < .018:
        raise ValueError(f"Break at {opening.centre} reaches outside its frame")
    width = np.minimum(.54 * gap, rng.uniform(.019, .048, len(radius)))
    edge = opening.centre + axis * (radius + width)[:, None]
    for t in np.linspace(0., 1., 7)[1:-1]:
        yield surface(outer + t * (edge - outer), 0.)
    for depth, step, _ in PROFILE:
        wobble = np.sin(np.pi * depth) * rng.uniform(-.196, .196, len(radius))
        yield surface(opening.centre + axis * (radius + width * (step + wobble))[:, None], depth)
    for t in np.linspace(0., 1., 7)[1:-1]:
        yield surface(edge + t * (outer - edge), 1.)


def join(a, b):
    return np.column_stack((a, np.roll(a, -1), np.roll(b, -1), b))


def unroll(xyz, stops, tile):
    """Share the texture seam across the entire cut. Use whole repeats around the perimeter."""
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.roll(xyz, -1, axis=0) - xyz, axis=1))]
    u = arc / arc[-1] * max(1, round(arc[-1] / tile))
    for v, w in pairwise(stops):
        yield np.column_stack((u[:-1], np.full(len(xyz), v), u[1:], np.full(len(xyz), v),
                               u[1:], np.full(len(xyz), w), u[:-1], np.full(len(xyz), w))).reshape(-1, 4, 2)


def shell(tile):
    """Bridge the plaster to two continuous rolled lips, then close the outside border."""
    x, z = np.meshgrid(-2.103 + .049 * np.arange(NX + 1), -.052 + .059 * np.arange(NZ + 1))
    panel = np.column_stack((x.ravel(), z.ravel()))
    vertices = [surface(panel, 0.), surface(panel, 1.)]
    offset = len(panel)
    i, j = np.meshgrid(np.arange(NX), np.arange(NZ))
    keep = np.ones_like(i, dtype=bool)
    for opening in BREACHES:
        left, right, bottom, top = opening.frame
        keep &= ~((i >= left) & (i < right) & (j >= bottom) & (j < top))
    cells = (i + (NX + 1) * j)[keep, None] + (0, 1, NX + 2, NX + 1)
    faces = [cells, cells[:, ::-1] + offset]
    border = perimeter(0, NX, 0, NZ)
    faces.append(join(border + offset, border))
    side, = unroll(vertices[1][border], (0., DEPTH / tile), tile)
    breaks = []
    masks = []
    rng = np.random.default_rng(61)
    start = 2 * offset
    for opening in BREACHES:
        frame = perimeter(*opening.frame)
        rings = list(courses(opening, panel[frame], rng))
        vertices.extend(rings)
        layers = np.arange(start, start + len(frame) * len(rings)).reshape(len(rings), -1)
        start += layers.size
        front = (len(rings) - len(PROFILE)) // 2
        lip = layers[front:front + len(PROFILE)]
        for a, b in pairwise([frame, *layers[:front + 1]]):
            faces.append(join(a, b))
        for a, b in pairwise([*layers[front + len(PROFILE) - 1:], frame + offset]):
            faces.append(join(a, b))
        breaks.extend(join(a, b) for a, b in pairwise(lip))
        masks.extend(unroll(rings[len(rings) // 2], [v for _, _, v in PROFILE], .368))
    flat = np.vstack(faces)
    rim = np.vstack(breaks)
    coords = np.vstack(vertices)
    uv = coords[flat][:, :, (0, 2)] / tile + (.11, .23)
    uv[2 * len(cells):2 * len(cells) + len(border)] = side
    used, compact = np.unique(np.vstack((flat, rim)).ravel(), return_inverse=True)
    return coords[used], compact.reshape(-1, 4), np.vstack([uv, *masks]), len(flat)


def wall(root):
    from surface_image import glaze
    from workshop import MAT, mesh

    colour, roughness, height = interior()
    glaze(CORE, colour, roughness, height=height)
    vertices, faces, coordinates, first = shell(MAT["Plaster"]["uv_meters"])
    obj = mesh(NAME, vertices, faces, "Plaster", root, smooth=True)
    data = obj.data
    data.materials.append(MAT[CORE])
    data.polygons.foreach_set("material_index", (np.arange(len(faces)) >= first).astype(np.int32))
    layer = data.uv_layers.new(name="Broken clay")
    layer.uv.foreach_set("vector", coordinates.astype(np.float32).ravel())
    data.update()
    if data.validate():
        raise ValueError("Invalid shelter wall")
