"""Soft, asymmetrical arcs between the ear and the collar in the dressed pose."""

import numpy as np

from . import folds
from .hair_frames import direction
from .loom import smooth

NAME = "Temple falls"
ROWS = 25
BANK = "Sidelocks at the river"

# Guide index, lateral bow in metres, half-width in mm and retained
# fraction. The farther two curls part on the other side of the face.
CURLS = (
    (1, .011, 4.7, .983), (2, .018, 3.6, .860), (4, .011, 1.59, .511),
    (5, .020, 2.05, .706), (7, .048, .83, .553), (8, -.006, 1.99, .799),
    (11, -.012, .87, .600),
)
COLUMNS = 5

# Centre lines in millimetres from the fitted bridge. The long tip
# crosses the collar. The shorter arc turns below the far earring.
LOCKS = (
    (8, ((-61, -88, 72), (-66, -91, 32), (-69, -83, -9), (-77, -85, -52),
         (-86, -85, -93), (-93, -101, -135), (-83, -133, -174), (-49, -155, -193))),
    (5, ((61, -83, 66), (65, -91, 31), (66, -89, -6), (65, -75, -42),
         (60, -70, -69), (47, -77, -91))),
)


def guides():
    """Stagger the curves within a lock and feather the free ends."""
    from illustration_strands import curve

    t = np.linspace(0., 1., ROWS)
    for count, line in LOCKS:
        centre = curve(line, ROWS)
        for i in range(count):
            phase = 2.4 * i
            spread = 2. * i / (count - 1) - 1.
            path = centre.copy()
            path[:, 0] += spread * (1.64 + 9.65 * t**2) + t**1.4 * 8.32 * np.cos(phase + 9.81 * t)
            path[:, 1] += spread * 1.86 + t**1.52 * 6.98 * np.sin(phase + 9.32 * t)
            path[:, 2] += (13.3 * spread + 8.2 * np.sin(phase)) * t ** 2
            radius = (.196 - .104 * spread**2) * (1. - .999 * t**2.42)
            if line[0][0] > 0:
                radius *= .78
            yield path * .001, radius * .001


def along_lock(height):
    """Return the shares of head, neck and chest from root to tip."""
    if (height.ndim != 2 or height.shape[1] != ROWS or not len(height) or not np.isfinite(height).all()
            or not np.all(np.diff(height, axis=1) < 0.)):
        raise ValueError("Expected a descending temple lock")
    # Blend along the centre line. Both sides of a hair have to travel
    # through the same arc when she turns her head towards the listener.
    drop = np.clip((.014 - height.ravel()) / .189, 0., 1.)
    travel = .39 * drop + .61 * smooth(0., 1., drop)
    neck = .818 * travel
    chest = .056 * travel
    return np.column_stack((1. - neck - chest, neck, chest))


def attach(collection, binding, material):
    from lib import skinning

    from . import geometry

    points, radii = (np.stack(items) for items in zip(*guides(), strict=True))
    obj = geometry.fibres(NAME, collection, points, radii, material, geometry.cheek_axis(points))
    weights = np.zeros((points.shape[0] * ROWS, len(binding.names)))
    slots = [binding.names.index(name) for name in ("head", "neck", "chest")]
    weights[:, slots] = along_lock(points[:, :, 2])
    binding.attach(obj, "hair", skinning.Influences.strongest(weights.repeat(2, axis=0)))
    return obj


def _wind_arc(path, ordinal, bend, width):
    """Spread the inner part of the curl by the ear, then twist it across the cheek."""
    t = np.linspace(0., 1., len(path))
    u = np.linspace(-1., 1., COLUMNS)
    phase = 2.39 * ordinal
    along = np.array([*folds.ALONG, 0.])
    forward = np.array([*folds.OUTWARD, 0.])
    arch = smooth(0., .53, t)
    loose = smooth(.29, .796, t)
    wave = np.sin(phase + 9.71 * t)
    offset = -bend * (.27 + .71 * arch) + .0121 * loose * wave
    sway = (.014 + .007 * np.cos(phase + 4.13 * t)) * smooth(.158, .655, t)
    if bend < 0.:
        offset *= .397
        sway *= .217
    centre = path + offset[:, None] * along + sway[:, None] * forward
    for _ in range(7):
        centre[1:-1] += .183 * (centre[:-2] - 2. * centre[1:-1] + centre[2:])
    tangent = direction(np.gradient(centre, axis=0))
    angle = .49 * np.sin(phase + t * 5.2)
    side = np.cos(angle[:, None]) * along + np.sin(angle[:, None]) * forward
    normal = direction(np.cross(tangent, side))
    side = direction(np.cross(normal, tangent))
    breadth = .001 * width * (.32 + .68 * smooth(.0, .285, t)) * (1. - .853 * smooth(.31, .984, t))
    arc = .178 * (1. - u**2)
    return centre[:, None] + breadth[:, None, None] * (side[:, None] * u[None, :, None] + normal[:, None] * arc[None, :, None])


def bank_curls(lines, weights):
    """Interpolate position and skin weights at the same point of each selected guide."""
    from .comb import LANES, lock_uv

    guides = sum(count for count, _ in LOCKS)
    if (lines.shape != (guides, ROWS, 3) or not np.isfinite(lines).all()
            or weights.ndim != 3 or weights.shape[:2] != lines.shape[:2] or not np.all(weights >= 0.)
            or not np.allclose(weights.sum(axis=2), 1.)):
        raise ValueError("Invalid temple guides or weights")
    patches, influence, pattern = [], [], []
    across = np.linspace(-1., 1., COLUMNS)
    along = np.linspace(0., 1., ROWS)
    for i, (guide, bend, width, length) in enumerate(CURLS):
        samples = np.column_stack((lines[guide], weights[guide]))
        path = np.column_stack([np.interp(along * length, along, values) for values in samples.T])
        patch = _wind_arc(path[:, :3], i, bend, width)
        folds.check_panels(patch, BANK, closed=False)
        patches.append(patch)
        influence.append(path[:, 3:])
        pattern.append(lock_uv((3 * i + 1) % LANES, along**.472, across))
    return np.stack(patches), np.stack(pattern), np.vstack(influence).repeat(COLUMNS, axis=0)


def bankside(collection, rig):
    """Use the moving cheek guides to carry the longer tufts over the collar."""
    import bpy
    from flute_costume import rest_bind
    from lib import scene

    from . import feather
    from .binding import mesh_weights, positions

    source = collection.objects[NAME]
    graph = bpy.context.evaluated_depsgraph_get()
    lines = positions(source.evaluated_get(graph)).reshape(-1, ROWS, 2, 3).mean(axis=2)
    source_weights = mesh_weights(source).reshape(len(lines), ROWS, 2, -1)
    if not np.allclose(source_weights[:, :, 0], source_weights[:, :, 1]):
        raise ValueError("Unequal weights across a temple fibre")
    patches, pattern, weights = bank_curls(lines, source_weights[:, :, 0])
    corners = np.arange(len(CURLS) * ROWS * COLUMNS).reshape(len(CURLS), ROWS, COLUMNS)
    start = corners[:, :-1, :-1].ravel()
    faces = start[:, None] + [0, COLUMNS, COLUMNS + 1, 1]
    chart = pattern.reshape(-1, 2)[faces.ravel()]
    obj = scene.mesh_object(BANK, patches.reshape(-1, 3), faces.ravel(), np.arange(len(faces)) * 4,
                            collection, uv=chart)
    scene.assign(obj, bpy.data.materials["Tapered sidelocks"])
    rest_bind(obj, rig, [g.name for g in source.vertex_groups], weights)
    feather.draped(obj, positions(obj))
    feather.verify(obj)
