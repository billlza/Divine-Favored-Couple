"""Lift the short hair over each ear toward the knot, following the lowest crown guides."""

import numpy as np
from lib import scene
from lib.paths import require
from mathutils.bvhtree import BVHTree

from . import feather, hairline
from .binding import positions
from .comb import CRANIUM, settle_temples, temple_uv
from .geometry import fibres, unit
from .hairline import STATIONS, SWEEP_ROWS
from .loom import smooth

WISP_ROWS = 10
WISPS = 3


def temple_guides(guides):
    """Trace the lower edge of the crown instead of repeating a strip on either side."""
    require(guides.ndim == 3 and guides.shape[1:] == (SWEEP_ROWS, 3) and np.isfinite(guides).all(),
            "Expected the fitted crown guides")
    rng = np.random.default_rng(1863)
    x, y, z = guides[:, 0].T
    for sign in (-1, 1):
        for station in STATIONS:
            band = np.flatnonzero((sign * x > .047) & (np.abs(y - station / 1000) <= .004))
            require(len(band) >= 14, "Missing hairline guides")
            order = band[np.argsort(z[band], kind="stable")]
            roots = order[:max(WISPS, int(len(order) * .025))]
            centre = np.median(guides[roots], axis=0)
            fine = guides[rng.choice(roots, WISPS, replace=False)]
            yield centre, fine


def _head_points(obj, binding):
    """Bring a bound surface into the frame shared by all the scalp guides."""
    head = binding.palette[binding.names.index("head")]
    return positions(obj) @ head[:3, :3].T + head[:3, 3] - binding.origin


def scalp(collection, binding):
    face = collection.objects["Qingran complexion"]
    points = _head_points(face, binding)
    tris = [tuple(f.vertices) for f in face.data.polygons]
    require(all(len(f) == 3 for f in tris), "Expected triangular skin surface")
    return BVHTree.FromPolygons(points.tolist(), tris, all_triangles=True)


def attach_roots(paths, surface, *, depth=.00024, limit=.0025):
    # The original guides stand slightly proud of the skin. Root each lock just inside it.
    for path in paths:
        point, normal, _, distance = surface.find_nearest(path[0])
        require(point is not None and distance < limit, "Distant temple root")
        path[0] = point - normal * depth


def seat(paths, surface):
    """Lower the back of the sweep along the hairline, retaining the turn into the bun."""
    targets, drop = hairline.root_targets(paths[:, 0])
    t = np.linspace(0., 1., paths.shape[1])
    travel = smooth(.649, 0., t)
    turn = smooth(0., .083, t) * smooth(.372, .165, t)
    for i in np.flatnonzero(drop > 0.):
        point, normal, _, distance = surface.find_nearest(targets[i])
        require(point is not None and distance < .006, f"Missed the scalp at temple guide {i}")
        delta = np.asarray(point) - paths[i, 0]
        paths[i] += delta * travel[:, None]
        # Turn clear of the ear on the very first segment. The anchor
        # itself stays on the skin until it is seated just below it.
        lift = .00225 * smooth(0., .012, drop[i]) * turn
        paths[i] += lift[:, None] * np.asarray(normal)
    attach_roots(paths, surface)


def follow_crown(grid, crown, binding):
    """Lay the sweep over the comb in guide space, preserving the embedded roots.

    A narrow lock crossing a broad one partway up the temple reads as a
    rectangular cut in profile. Lift the centre along the underlying cap
    normal, then share the displacement across each transverse section.
    """
    tree = BVHTree.FromPolygons(_head_points(crown, binding).tolist(), [tuple(face.vertices) for face in crown.data.polygons])
    t = np.linspace(0., 1., SWEEP_ROWS)
    centre = grid[:, :, 1]
    offset = np.zeros_like(centre)
    for i, lock in enumerate(centre):
        for j, point in enumerate(lock):
            hit, normal, _, distance = tree.find_nearest(point)
            require(hit is not None, "Missing comb above the temple")
            gap = np.dot(point - hit, normal)
            clearance = .00367 + .00033 * np.cos(5 * t[j] + 1.83 * i)
            offset[i, j] = (clearance - gap) * np.asarray(normal) * smooth(.020, .009, distance)
    for _ in range(2):
        offset[:, 1:-1] += .23 * (offset[:, :-2] + offset[:, 2:] - 2 * offset[:, 1:-1])
    lift = smooth(.054, .301, t) * smooth(.954, .69, t)
    grid += offset[:, :, None, :] * lift[None, :, None, None]
    width = 1. - .5 * smooth(0., .165, t) * smooth(.48, .24, t)
    grid = centre[:, :, None] + (grid - centre[:, :, None]) * width[None, :, None, None]
    # Carry the front sweeps up over the inner sideburn in a small fan.
    # The tips enter on their narrow edges. Delay the opening across the
    # swept surface until each lock is well clear of the layer beneath it.
    station = np.arange(len(grid)) % len(STATIONS)
    front = smooth(4.8, .74, station)
    rise = front[:, None] * smooth(.02, .20, t) * smooth(.76, .41, t)
    grid[..., 0] += np.sign(grid[..., 0]) * (.0094 * rise[:, :, None])
    grid[..., 1] -= .0068 * rise[:, :, None]
    grid[..., 2] -= .0074 * rise[:, :, None]
    arc = front[:, None] * smooth(.0, .127, t) * smooth(.73, .45, t)
    for _ in range(4):
        grid[:, 1:-1] += .218 * arc[:, 1:-1, None, None] * (grid[:, :-2] + grid[:, 2:] - 2. * grid[:, 1:-1])
    return settle_temples(hairline.comb_sweep(grid))


def _comb_wisps(paths, dressed, normal, curl, phase, u):
    """Lift a few fibres over the long hair without moving the roots or ends."""
    course = np.repeat(dressed[:, :WISP_ROWS, 1], WISPS, axis=0)
    station = np.repeat(np.arange(len(dressed)) % len(STATIONS), WISPS)[:, None]
    lifted = smooth(.0, .318, u) * smooth(1., .656, u)
    edge = smooth(6., 10., station) * lifted
    brush = np.tile(np.linspace(-1., 1., WISPS), len(dressed))[:, None]
    lateral = unit(np.cross(normal, np.gradient(course, axis=1)))
    raised = course + (.00232 + .00073 * np.cos(phase + 3.9 * u))[:, :, None] * normal
    raised += (.0023 * brush + .54 * curl)[:, :, None] * lateral
    paths += edge[:, :, None] * (raised - paths)


def swept(collection, binding, material, hairs, guides, surface):
    """Build arched groups of hair and let individual fine fibres lift off their surface."""
    rng = np.random.default_rng(241)
    base, fine = zip(*temple_guides(guides), strict=True)
    line = np.asarray(base)
    n, rows = line.shape[:2]
    t = np.linspace(0., 1., rows)
    seat(line, surface)
    low = smooth(.063, .035, line[:, 0, 2])[:, None]
    rise = smooth(0., .251, t) * smooth(.702, .33, t)
    line[:, :, 2] -= low * rise * .0058
    line[:, :, 0] += np.sign(line[:, :, 0]) * low * rise * .003
    direction = unit(np.gradient(line, axis=1))
    across = unit(np.cross(unit(line - CRANIUM), direction))
    normal = unit(np.cross(direction, across))
    wave = np.sin(np.pi * t)
    roll = .0015 * np.sin(7.1 * t + np.arange(n)[:, None] * 2.37)
    lift = (-.0013 + .81 * roll) * wave
    line += lift[:, :, None] * normal
    # Spread the sweep across the edge of the back locks.
    offset = np.linspace(0, 1, len(STATIONS))
    flare = (.006 + .011 * np.sin(5.7 * offset)) * smooth(.2, .75, offset)
    line[:, :, 1] += np.tile(flare, 2)[:, None] * wave
    line[:, :, 0] += .00164 * np.sign(line[:, :, 0]) * wave
    width = rng.uniform(.0034, .0056, (n, 1)) * (.088 + .912 * smooth(0, .38, t)) * (1 - .65 * smooth(.68, 1., t))
    width += .00425 * low * smooth(.006, .105, t) * smooth(.46, .234, t)
    x = np.array([-1., 0., 1.])
    cross = x[None, None, :, None] * across[:, :, None, :] + .14 * (1 - x**2)[None, None, :, None] * normal[:, :, None, :]
    points = line[:, :, None] + width[:, :, None, None] * cross
    dressed = follow_crown(points, collection.objects["Combed crown"], binding)
    uv = temple_uv(n, rows)
    first = np.arange(n * rows * 3).reshape(n, rows, 3)[:, :-1, :-1].ravel()
    corners = (first[:, None] + [0, 3, 4, 1]).ravel()
    panels = scene.mesh_object("Temple sweep", dressed.reshape(-1, 3), corners, np.arange(0, len(corners), 4),
                               collection, uv=uv.reshape(-1, 2)[corners])
    scene.assign(panels, material)
    binding.attach(panels, "hair", "head")
    feather.draped(panels, positions(panels))

    paths = np.asarray(fine).reshape(-1, rows, 3)[:, :WISP_ROWS].copy()
    u = np.linspace(0., 1., paths.shape[1])
    seat(paths, surface)
    normal = unit(paths - CRANIUM)
    phase = np.arange(len(paths))[:, None] * 2.397
    # Fine hairs at the sideburn leave the scalp in small arcs. Each
    # group fans out over the broader comb, fading at both ends.
    arc = np.sin(np.pi * u)
    rise = rng.uniform(.0035, .0098, (len(paths), 1)) * arc
    axis = unit(np.cross(normal, np.gradient(paths, axis=1)))
    curl = (.0019 * np.sin(5.44 * u + phase) + .0023 * np.cos(.37 * phase)) * arc
    paths += rise[..., None] * normal + curl[..., None] * axis
    _comb_wisps(paths, dressed, normal, curl, phase, u)
    radius = rng.uniform(.000062, .000128, (len(paths), 1))
    radius = radius * smooth(.0, .31, u) * (.96 - .83 * u**2) + .000009
    axis = unit(np.cross(normal, np.gradient(paths, axis=1)))
    guard = fibres("Temple wisps", collection, paths, radius, hairs, across=axis)
    binding.attach(guard, "hair", "head")
