"""Combed coverage for the H groom, including the brow, crown, long locks and their underlayers."""

import numpy as np
from lib import scene, texture
from lib.paths import require

from . import comb, forelocks, hair_frames
from .comb import CRANIUM, LANES
from .geometry import FibreGroup, cheek_axis, fibre_groups, unit
from .loom import slope, smooth
from .surfaces import FILAMENTS, surface_maps, write_data

COLUMNS = 5
ROWS = 21
LINING_STATIONS = 6
LINING_SPAN = 25
# Columns and sample stride from the inner sideburn to the returning wisps.
TEMPLE_GRID = ((3, 1), (COLUMNS, 1), (3, 2), (3, 2))
GUARDS_PER_LOCK = 5
LOCK_ROWS = 24
LOCK_COLUMNS = 3
LINING_COLUMNS = 21
CROWN_ROWS = 18
CROWN_ROOT = .999


def comb_maps(folder):
    """Eight locks of dyed filaments. Use smoothly varying fibre endpoints to split the edges."""
    # One small texture per pigment. V is the actual width divided by the supporting
    # strip width. The area under the transverse alpha profile approaches that ratio.
    axis = (np.arange(64, dtype=np.float32) + .5) / 64
    x, fraction = 2 * axis[None, :] - 1, 1 - axis[:, None]
    for label, dye in FILAMENTS.items():
        stroke = np.empty((64, 64, 4), dtype=np.float32)
        stroke[:, :, :3] = texture.srgb(np.asarray(dye))
        if label in ("Lash", "Brow"):
            stroke[:, :, 3] = comb.ribbon_coverage()
        else:
            stroke[:, :, 3] = np.clip(2.24 * fraction, 0, 1) * smooth(1, .62 * fraction, np.abs(x))
        write_data(folder / (label + ".png"), stroke)
    locks = comb.atlas()
    rgba = np.empty((comb.SIZE, comb.SIZE, 4), dtype=np.float32)
    travel = (np.arange(comb.SIZE) + .5) / comb.SIZE
    tip = smooth(.731, .953, travel)[:, None, None]
    # Cold blue-black under the knot, with warmer exposed lengths.
    ink = np.array((.0049, .00457, .00574)) + tip * np.array((.033, .019, .014))
    rgba[:, :, :3] = texture.srgb(locks.lightness[:, :, None] * ink)
    rgba[:, :, 3] = locks.coverage
    write_data(folder / "Forelock.png", rgba)
    surface_maps(folder, "Forelock", slope(locks.relief), locks.roughness)


def rolled_knot(points):
    """Keep the attachment at the crown. Lift the last 54 mm of the wrap to show above the silver comb."""
    result = points.copy()
    t = np.clip((result[..., 2] - .111) / .054, 0, 1)
    result[..., 2] += .015 * t ** 1.15
    result[..., 1] -= .004 * t
    result[..., 0] *= 1 + .04 * t
    return result


def crown_sweep(line, scalp, part, tier):
    """Let the broad fringe come out of the crown and turn its outer strands towards the temples."""
    t = np.linspace(0., 1., len(line))
    outside = smooth(.60, 1., abs(part))
    turn = np.sign(part) * outside * (.194 - .006 * part) * smooth(.06, .48, t) * smooth(.929, .53, t)
    turn += np.sign(part) * outside * .051 * smooth(.5, .901, t)
    x, y = line[:, 0].copy(), line[:, 1] - CRANIUM[1]
    line[:, 0] = np.cos(turn) * x - np.sin(turn) * y
    line[:, 1] = CRANIUM[1] + np.sin(turn) * x + np.cos(turn) * y

    # Ease out of the part, crossing the combed underlayer well before the
    # brow. Keep the original fall where the fan passes above the moving lids.
    reach = smooth(.82, .48, t)
    target = .0086 + .0049 * smooth(0., .52, t) - .0036 * outside
    target += .00051 * tier * smooth(.075, .5, t) + .00062 * part * smooth(.35, 0., t)
    return drape(line, scalp, target, reach)


def drape(line, scalp, target, reach):
    """Fit the upper arc to the measured skin. Smooth the adjustment, keeping each lock's own curl."""
    adjustment = np.zeros_like(line)
    for i in np.flatnonzero(reach > 0):
        point, normal, _, distance = scalp.find_nearest(line[i])
        require(point is not None and 0 < distance < .04, "No scalp beneath the fringe")
        radial = line[i] - point
        require(radial @ normal > 0, "Fringe starts inside the head")
        adjustment[i] = radial * ((target[i] / distance - 1) * reach[i])
    for _ in range(4):
        adjustment[1:-1] = .25 * (adjustment[:-2] + 2 * adjustment[1:-1] + adjustment[2:])
    return line + adjustment


def paths(guides, scalp):
    """Comb the fitted fringe into overlapping locks, retaining the individual breaks around the brows."""
    for line, width, part, tier in forelocks.cut(guides, ROWS):
        yield crown_sweep(line, scalp, part, tier), width


def brow_part(points):
    """Move the fan's emergence forward from the bun, on the ellipsoid.

    The short fringe shares a part with the swept back hair. Compress
    its upper arc, gathering before it crosses the brow, and preserve the
    bends of the free ends. Use the same warp for the supporting veil.
    """
    axis, radius = comb.CrownEnvelope.decompose(points)
    x, y, z = np.moveaxis(axis, -1, 0)
    pitch = np.arctan2(-y, z)
    side = np.arcsin(x)
    # The fringe arches out at the first bend. Both fans run towards
    # one recessed line, below and slightly to the side of the knot.
    t = 0.796
    shoulder = smooth(.29, t, pitch) * smooth(1.374, t, pitch)
    arc = shoulder * smooth(.713, .20, np.abs(side))
    dx = side + .042
    wound = side - 0.75 * arc * dx + 0.04 * (pitch - t) * arc
    bend = np.tanh(5.14 * (dx-.053))
    turn = pitch + 0.015 * arc * bend
    horizontal = np.cos(wound)
    direction = np.stack((np.sin(wound), -horizontal * np.sin(turn),
                          horizontal * np.cos(turn)), axis=-1)
    r2 = ((wound + .042) / .18) ** 2 + ((turn - t) / .229) ** 2
    change = (.071 * r2 - 0.054) * np.exp(-r2) * shoulder
    return CRANIUM + (radius + change)[..., None] * direction * comb.RADII


def undercomb(combed, field):
    """Connect the inner roots from temple to temple. Stop behind the tips at the brow."""
    stations, span = LINING_STATIONS, LINING_SPAN
    arcs = np.array([path for path, _ in combed])
    # Back the part above the brow. Shortening this support exposes
    # the scalp between the sparse locks when the key is behind them.
    cut = np.linspace(.46, .897, stations)
    points = np.empty((stations, span, 3))
    for k, t in enumerate(cut):
        offset = t * (ROWS - 1)
        i = int(offset)
        ring = arcs[:, i] + (offset - i) * (arcs[:, i + 1] - arcs[:, i])
        ring = ring[np.argsort(ring[:, 0])]
        x, y, z = ring[:, 0], ring[:, 1], ring[:, 2]
        require(np.all(np.diff(x) > 0.), "Ambiguous lock position over the brow")
        columns = np.linspace(x[0] - .0052, x[-1] + .0052, span)
        points[k, :, 0] = columns
        edge = np.maximum(x[0] - columns, columns - x[-1])
        points[k, :, 1] = np.interp(columns, x, y) + .0035 + 1.2 * np.maximum(0., edge)
        points[k, :, 2] = np.interp(columns, x, z)
    # Part the lining above each eyebrow. It supports the upper roots
    # only. The individual full-length locks define the visible contour.
    # Ease the short cuts into the longer lining at the temples.
    x = points[-1, :, 0] * 1000.
    edge = np.interp(x, (-68, -51, -39, -29, -17, -6, 2, 10, 22, 33, 45, 56, 68),
                        (24, 47, 54, 47, 51, 45, 45, 47, 50, 51, 54, 44, 24))
    offset = (.001 * edge - points[-1, :, 2]) * smooth(67., 49., abs(x))
    # The cheek-length locks travel through the largest arc in wind.
    # End the backing before that arc, while the outer fan is still dense.
    offset += .019 * smooth(32., 60., abs(x))
    points[:, :, 2] += smooth(.498, .904, cut[:, None]) * offset
    for _ in range(2):
        points[:, 1:-1] = .5 * points[:, 1:-1] + .25 * (points[:, :-2] + points[:, 2:])
    # The lifted windows change the pitch of the entire backing. Fit
    # it to the same ellipsoid as the exposed locks, behind the lowest
    # of their five depth tiers.
    points = field.dress(points, -.054, 1.)
    require(np.all(np.diff(points[:, :, 2], axis=0) < 0), "The fringe lining doubles back on itself")
    index = np.arange(span * stations).reshape(stations, span)[:-1, :-1].ravel()
    faces = index[:, None] + [0, span, span + 1, 1]
    return brow_part(points).reshape(-1, 3), comb.lining_uv(stations, span - 1), faces


def temple_curls(combed, scalp):
    """Continue the outer part of the fan over the seam with the long sidelocks."""
    t = np.linspace(0., 1., ROWS)
    for side in (-1, 1):
        for index in range(len(TEMPLE_GRID)):
            rank = index / (len(TEMPLE_GRID) - 1)
            guide = combed[index if side < 0 else -1 - index][0]
            start = guide[4] * 1000
            angle = side * .71 + 2.39 * index
            # Follow the crown up to the turn. Pull apart in depth over the
            # dropping locks, curling back in towards the cheek at the ends.
            breadth = 79.8 + 3.9 * rank + 1.2 * np.cos(angle)
            x = breadth - (breadth - abs(start[0])) * (1 - t) ** 2.86
            x -= (5.3 + 1.8 * np.sin(angle)) * t ** 4
            y = start[1] - (start[1] + 88. - 27. * rank) * np.sin(t * 1.75)
            y -= (2.7 + 2.2 * np.sin(angle)) * np.sin(np.pi * t)
            y += (2.2 * np.sin(angle + 7 * t) - 8.5 * rank) * t ** 2
            y += (16.4 * rank**4 + 4.8 * np.sin(np.pi * rank)) * np.sin(np.pi * .87 * t) * smooth(.02, .53, t)
            fall = 121. - 24. * rank + 9.6 * np.cos(angle)
            z = start[2] - fall * (1 - np.cos(t * np.pi * .5))
            radius = (.00315 + .00053 * np.sin(angle)) * (.25 + .75 * np.sin(np.pi * t) ** .71)
            line = np.column_stack((side * x, y, z)) * .001
            target = .0046 + (.0155 - .002 * rank) * smooth(.0, .64, t)
            # The inner curls follow the drop of the longer sidelock. Spread the
            # arch between their fixed roots and tapered ends to keep the lower
            # layer continuous even when it is seen nearly edge-on.
            arc = np.sin(np.pi * t)
            lift = (.90 + .20 * np.cos(angle)) * (1. - rank) * arc ** 1.48
            fitted = drape(line, scalp, target, smooth(.73, .40, t))
            fitted -= .0018 * lift[:, None] * unit(fitted - CRANIUM)
            spread = .84 + .71 * rank + .15 * np.sin(np.pi * rank)
            radius *= 1. + spread * (1.12 - .27 * rank) * arc ** .89 * (.47 + .53 * smooth(.15, .54, t))
            yield fitted, radius


def _ear_return(grid, tile, station):
    """Sweep two neighbouring strokes across the helix below the brow.

    The underlayer turns towards the ear. The longer outer lock curls
    forward over it. Keep their roots and upper silhouette undisturbed.
    """
    spread = abs(station)
    if not 50 <= spread <= 56:
        return
    outer = spread > 52
    weight = smooth(.067, .030, grid[..., 2])
    grid[..., 0] += np.sign(station) * (.0044 if not outer else -.0028) * weight
    grid[..., 1] -= (.0024 if outer else 0.) * weight
    grid[..., 2] -= (.016 if outer else .015) * weight
    # Carry the shafts into the overlap before splitting. The tip
    # stays transparent. The release slope is bounded by 1.5*.134/.245.
    v = tile[..., 1]
    v += .134 * smooth(.49, .245, v) * smooth(.026, .20, v)


def lock_grid(line, width, index, columns, lift, field, *, arch=False):
    lane = index * 3 % LANES
    t = np.linspace(0., 1., len(line))
    across = np.linspace(-1., 1., columns)
    tangent = unit(np.gradient(line, axis=0))
    outward = unit(line - np.array((0, -.009, .053)))
    sideways = unit(np.cross(outward, tangent))
    normal = unit(np.cross(tangent, sideways))
    if not arch:
        # Open the fan across the part without changing its anchored root
        # or its fringe of tips. Keep the centres low as the fan widens.
        width = width * (1. + .868 * smooth(.012, .161, t) * smooth(.411, .209, t))
    bow = width[:, None, None] * (
        across[None, :, None] * sideways[:, None, :] +
        lift[:, None, None] * (1.0 - across[None, :, None] ** 2) * normal[:, None, :])
    grid = line[:, None, :] + bow
    if arch:
        grid, along = comb.temple_fan(field, grid, index % len(TEMPLE_GRID))
    else:
        # Keep the same envelope across all overlapping tiers, including
        # the outer strokes between the brow and the temple.
        free = smooth(.012, .267, t) * smooth(.992, .743, t)
        offset = .043 * smooth(.64, .30, t) + forelocks.tier_offset(index, t, line[:, 0])
        offset -= .031 * smooth(.575, .19, t)
        offset += .014 * smooth(.036, .061, np.abs(line[:, 0])) * smooth(.737, .462, t)
        # Ease the outermost strokes under the temple arcs before they
        # separate at the brow. Blend the same shift across all five tiers.
        temple = smooth(.031, .061, np.abs(line[:, 0]))
        offset -= .016 * temple * smooth(.29, .485, t) * smooth(.72, .57, t)
        grid = field.sweep(grid, offset, free)
        layer = forelocks.depth_tier(index)
        grid = brow_part(comb.lift_roots(grid, lane, layer))
        # Lift one corner of each cut. The sections fan past the brow
        # on a slight diagonal, so groups of hairs end at different heights.
        angle = lane * 2.39 + .94 * layer
        edge = .00236 * np.cos(angle) * across + .00129 * np.sin(angle) * across ** 2
        # The sheared temple tips run down the cheek. The fuller
        # central bundles break in smaller steps against the forehead.
        edge *= .49 + .51 * smooth(.018, .039, abs(line[-1, 0]))
        # A full lock narrows in two directions. Round the corners
        # upwards and let the longest fibres end off centre. This also
        # breaks the hard horizontal edge of an oblique ribbon.
        tip = across - .32 * np.sin(angle)
        temple_cut = smooth(.033, .059, abs(line[-1, 0]))
        scallop = (.93 * width[-1] + .0035 * temple_cut) * tip ** 2
        scallop += .0029 * temple_cut * np.sin(angle) * across
        grid[:, :, 2] += smooth(.76, 1., t)[:, None] * (edge + scallop)
        along = forelocks.progress(t, line[-1, 0])
    tile = comb.lock_uv(lane, along, across)
    if arch and index % len(TEMPLE_GRID) < 2:
        # Stagger the emerging fibres across a curl. Repeating the
        # same first visible row leaves a square edge in three-quarter views.
        rooted = smooth(.48, .90, tile[:, :, 1])
        advance = .42 * rooted * (.997 - tile[:, :, 1])
        tile[:, :, 1] += advance * (.5 + .5 * across[None, :])
    elif not arch:
        _ear_return(grid, tile, forelocks.BROW_COMB[index][0])
    base = np.arange(len(line) * columns).reshape(len(line), columns)[:-1, :-1].ravel()
    faces = base[:, None] + [0, columns, columns + 1, 1]
    return grid.reshape(-1, 3), tile.reshape(-1, 2)[faces], faces


def locks(collection, binding, material, finer, guides, scalp):
    combed = tuple(paths(guides, scalp))
    field = comb.CrownEnvelope(combed)
    layers = [undercomb(combed, field)]

    # Draw the inner veil first, then the five tiers of overlapping locks from
    # skin to lens, finally the small arches over the temple.
    t = np.linspace(0.0, 1.0, ROWS)
    lift = .023 + .061 * smooth(.41, .69, t)
    centres = {}
    for i in sorted(range(len(combed)), key=forelocks.depth_tier):
        layers.append(lock_grid(*combed[i], i, COLUMNS, lift, field))
        centres[i] = layers[-1][0].reshape(ROWS, COLUMNS, 3)[:, COLUMNS // 2]
    for i, (line, radius) in enumerate(temple_curls(combed, scalp)):
        # Spend the extra cross sections on the broad, visible curl.
        # The two nearly transparent return arcs need only every other row.
        columns, stride = TEMPLE_GRID[i % len(TEMPLE_GRID)]
        line, radius = line[::stride], radius[::stride]
        layers.append(lock_grid(line, radius, i, columns, np.full(len(line), .23), field, arch=True))
    vertices, uv, faces = zip(*layers, strict=True)
    starts = np.cumsum([0, *(len(grid) for grid in vertices[:-1])])
    corners = np.concatenate([quads + start for start, quads in zip(starts, faces, strict=True)]).ravel()
    obj = scene.mesh_object("Swept forelocks", np.concatenate(vertices), corners, np.arange(0, len(corners), 4),
                            collection, uv=np.concatenate(uv).reshape(-1, 2))
    scene.assign(obj, material)
    binding.attach(obj, "hair", "head")

    # Loose fine strands follow the front surface of the fan, splitting and curling away from the larger tips.
    rng = np.random.default_rng(220)
    loose, radii = [], []
    trace = hair_frames.fringe_samples(ROWS)
    # The mesh is stored in depth order. Restore guide order here so
    # the two sides receive independent, repeatable groups of filaments.
    for i, (_, width) in enumerate(combed):
        for strand, radius in forelocks.trailing_hairs(centres[i], width, i, GUARDS_PER_LOCK, rng):
            loose.append(strand[trace])
            radii.append(radius[trace])
    # The shorter brow hairs skip covered rows up at the root. The arc past
    # the cheek needs every section to turn smoothly in a profile view.
    centre = FibreGroup(np.asarray(loose), np.asarray(radii))
    curls, widths = [], []
    free = smooth(.425, .827, t)
    for strand, radius, clearance in forelocks.cheek_guards(ROWS, rng):
        curve = drape(strand, scalp, np.full(ROWS, clearance), free)
        for _ in range(4):
            curve[1:-1] += .23 * (curve[2:] + curve[:-2] - 2. * curve[1:-1])
        curls.append(curve)
        widths.append(radius)
    sides = np.asarray(curls)
    outer = FibreGroup(sides, np.asarray(widths), cheek_axis(sides))
    wisps = fibre_groups("Loose bangs", collection, finer, (centre, outer))
    binding.attach(wisps, "hair", "head")


def crown_base(collection, guides, material):
    """Fit a continuous combed underlayer to the upper quantile of the H crown.

    Sample in polar angle from the skull, not curve index. Short roots close to
    the part and longer arcs above the ear can then contribute to the same section.
    """
    columns, rows = 88, CROWN_ROWS
    centre = np.array(CRANIUM)
    direction = guides.reshape(-1, 3) - centre
    azimuth = np.arctan2(direction[:, 0], -direction[:, 1])
    polar = np.arctan2(np.linalg.norm(direction[:, :2], axis=1), direction[:, 2])
    radii = np.linalg.norm(direction, axis=1)
    t = np.linspace(0, 1, rows)
    phase = np.arange(columns) * (2 * np.pi / columns)
    angles, depth = [], []
    for theta in phase:
        offset = (azimuth - theta + np.pi) % (2 * np.pi) - np.pi
        close = np.abs(offset) <= .12
        local, distance = polar[close], radii[close]
        require(len(distance) > 100, "Missing crown guides")
        edge = np.quantile(local, .993)
        arc = edge * (1 - t) + .049 * t
        ring = []
        for angle in arc:
            near = distance[np.abs(local - angle) <= .104]
            require(len(near) > 4, "Incomplete arc above the ear")
            ring.append(np.quantile(near, .939 + .032 * np.sin(theta)**2))
        depth.append(ring)
        angles.append(arc)
    angle, radius = np.array(angles), np.array(depth)
    for field in (angle, radius):
        for _ in range(2):
            field[:] = .5 * field + .25 * (np.roll(field, 1, axis=0) + np.roll(field, -1, axis=0))
    radius -= .0009 + .0026 * smooth(.18, 0, t)
    angle += .0039 * np.sin(19 * phase[:, None] + 4 * t)
    sweep = phase[:, None] + .034 * np.sin(5 * phase[:, None] + 3.1 * t)
    # The lowest crown guides at the back end about 17 mm above the first
    # dense locks. Continue beneath them, following the curve of the skull.
    height = centre[2] + radius * np.cos(angle)
    rear = smooth(-.18, -.78, np.cos(phase))[:, None]
    base = .047 + .004 * np.sin(17 * phase[:, None])
    reach = np.maximum(0., height[:, :1] - base) * rear
    height -= reach * smooth(.51, -.075, t)
    inside = .0826 - .15 * np.maximum(height - .073, 0.)
    fraction = rear * smooth(.134, .089, height)
    lateral = radius * np.sin(angle)
    lateral += fraction * (inside - lateral)
    points = np.stack((lateral * np.sin(sweep), centre[1] - lateral * np.cos(sweep), height), axis=-1)
    # Let the comb enter the knot over several rings. A late, steep
    # displacement here can invert the narrow sections at the pole.
    points[:, :, 1] += .011 * smooth(.73, 1, t)
    points = comb.sweep_rings(points)
    # The middle of each tile stays dense. Fade below the temples and inside the knot.
    index = np.arange(rows * columns).reshape(columns, rows)
    following = np.roll(index, -1, axis=0)
    faces = np.stack((index[:, :-1], following[:, :-1], following[:, 1:], index[:, 1:]), axis=-1)
    lane = np.arange(columns)[:, None, None] // 2
    across = np.arange(columns)[:, None, None] % 2 + np.array((0, 1, 1, 0))
    u = ((lane % LANES) + .235 + .265 * across) / LANES
    uv = np.stack(np.broadcast_arrays(u, .991 - .824 * t[faces % rows]), axis=-1)
    obj = scene.mesh_object("Combed crown", points.reshape(-1, 3), faces.ravel(), np.arange(faces.size // 4) * 4,
                            collection, uv=uv.reshape(-1, 2))
    scene.assign(obj, material)
    return obj


def feather(mesh, points):
    """Feather the outermost cards and tuck the short back locks into the longer ones."""
    card = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.attributes["card"].data.foreach_get("value", card)
    triangles = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", triangles)
    require(len(triangles) == 3 * len(card), "Hair cards must be triangles")
    strips = []
    for identifier in np.unique(card):
        vertices = np.unique(triangles.reshape(-1, 3)[card == identifier])
        require(len(vertices) % 3 == 0 and np.all(np.diff(vertices) == 1), "Unknown hair card ring layout")
        index = vertices.reshape(-1, 3)
        strips.append(index)
        t = np.linspace(0, 1, len(index))
        # A 52 mm wide card can read as one solid flap above the ear.
        # Let the width grow gradually and roll off the broadest cards.
        span = np.linalg.norm(points[index[:, 0]] - points[index[:, 2]], axis=1)
        width = .20 + .94 * smooth(0, .37, t) * smooth(1, .78, t)
        width /= (1 + (width * span / .020) ** 4) ** .25
        centre = points[index[:, 1]]
        rear = smooth(.003, .054, centre[0, 1])
        width *= 1 - .72 * rear * smooth(.58, .10, t)
        points[index] = centre[:, None, :] + width[:, None, None] * (points[index] - centre[:, None, :])
        # Leave the root in place. Only the free portion of the lock may drop.
        dip = .0051 * rear * smooth(.77, .16, t) * smooth(.158, .356, t)
        points[index] -= dip[:, None, None] * unit(centre - CRANIUM)[:, None, :]
    mesh.vertices.foreach_set("co", points.astype(np.float32).ravel())
    mesh.update()
    crown_uv(mesh, strips)


def crown_uv(mesh, strips):
    """Each card runs up from the hairline and turns into the bun. Fade its root and fray its tip."""
    uv = np.empty((len(mesh.vertices), 2), dtype=np.float32)
    marked = np.zeros(len(uv), dtype=bool)
    for i, card in enumerate(strips):
        require(not marked[card].any() and card.shape[1] == 3, "Expected one transverse arc per row")
        marked[card] = True
        t = np.linspace(0, 1, len(card))
        uv[card, 0] = (i * 3 % LANES + np.array([.017, .5, .983])) / LANES
        # Let adjacent sweeps emerge at slightly different rates from the
        # crown. Widen the fine tip zone most on the nearly horizontal arcs.
        power = 1.37 + .16 * np.sin(2.31 * i)
        across = np.array([-.94, 0., .94])
        t = t[:, None]
        bend = .15 * np.sin(3.1 * i) * t * (1. - t) * across
        uv[card, 1] = CROWN_ROOT - .997 * (t + bend) ** power
    require(marked.all(), "Unassigned hairline UVs")
    corners = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    mesh.uv_layers.active.uv.foreach_set("vector", uv[corners].ravel())
    mesh.update()


BACK = ("HairCards_LOD0_back", "HairCards_LOD0_flyaways", "Silhouette Tail", "Layered black silk", "Inner cascade")


def lining(collection, guides, material):
    """A continuous inner veil through the portion of the back hair where the strands overlap.

    At each station along the groom, follow the measured breadth and median depth of the inner
    locks. Stop above the parted ends. Each UV repeat uses the densely combed centre of a lane.
    """
    # The inner veil carries only the low-frequency fall. Use the finer
    # spacing on the silhouette of the temple curls where it stays visible.
    rows, columns = 18, LINING_COLUMNS
    section = np.rint(np.linspace(5, guides.shape[1] - 7, rows)).astype(int)
    width = np.linspace(.045, .955, columns)
    rings = []
    for i in section:
        samples = guides[:, i]
        ordered = samples[np.argsort(samples[:, 0], kind="stable")]
        centre = np.rint(width * len(ordered)).astype(int)
        span = np.arange(-len(ordered) // 62, len(ordered) // 62)
        band = ordered[centre[:, None] + span]
        rings.append(np.median(band, axis=1))
    points = np.array(rings)
    require(np.all(np.diff(points[:, :, 0], axis=1) > 0.), "Crossed hair lining")
    for _ in range(2):
        points[:, 1:-1] = .25 * (points[:, 2:] + 2 * points[:, 1:-1] + points[:, :-2])
    points[:, :, 1] -= .0028
    # Ranking on X follows the changing breadth, but at a split the order can swap
    # between long and short hairs. Span each ring at the median drop so it cannot
    # double back on itself. Use the pigment and the last rows for the irregular ends.
    fall = np.median(points[:, :, 2], axis=1)
    require(np.all(np.diff(fall) < 0), "Back hair must descend from the crown")
    points[:, :, 2] = fall[:, None]
    t = np.linspace(0, 1, rows)
    points[:, :, 2] += (.010 * np.sin(35. * width) + .004 * np.cos(53. * width))[None, :] * t[:, None] ** 5
    base = np.arange(rows * columns).reshape(rows, columns)[:-1, :-1].ravel()
    faces = base[:, None] + (0, 1, 1 + columns, columns)
    j, i = np.divmod(faces, columns)
    lane = i[:, :1] // 2
    u = (lane % LANES + .22 + .28 * (i - lane * 2)) / LANES
    uv = np.stack((u, .854 - .853 * t[j]), axis=-1)
    obj = scene.mesh_object("Inner cascade", points.reshape(-1, 3), faces.ravel(), np.arange(len(faces)) * 4,
                            collection, uv=uv.reshape(-1, 2))
    scene.assign(obj, material)
    return obj


def cascade(collection, guides, material):
    """Darker locks between the fine, widely separated atlas strands at the back of the head.

    Choose parted strands by lateral rank, not by array order. The existing curves already
    follow the back of the robe and the drawn wave. Keep both endpoints in the sampled curve.
    """
    count, rows, cols = 62, LOCK_ROWS, LOCK_COLUMNS
    rank = np.argsort(guides[:, guides.shape[1] // 2, 0], kind="stable")
    chosen = rank[np.rint(np.linspace(.014, .986, count) * (len(rank) - 1)).astype(int)]
    samples = np.rint(np.linspace(0, guides.shape[1] - 1, rows)).astype(int)
    line = guides[chosen][:, samples, :]
    t = np.linspace(0, 1, rows)
    phase = 2.39 * np.arange(count)[:, None]
    angle = .37 * np.sin(phase + 4 * t) + .18 * np.sin(phase * 3.0 - t)
    side = np.stack((np.cos(angle), np.sin(angle), np.zeros_like(angle)), axis=2)
    tangent = unit(np.gradient(line, axis=1))
    outward = unit(np.cross(side, tangent))
    across = np.linspace(-1, 1, cols)
    width = (.0078 + .0027 * np.sin(phase * 4.3)) * smooth(0, .2, t) * smooth(1.045, .74, t) + .0005
    direction = (across[None, None, :, None] * unit(np.cross(tangent, outward))[:, :, None, :]
                 + .17 * (1 - across[None, None, :, None] ** 2) * outward[:, :, None, :])
    points = line[:, :, None, :] + width[:, :, None, None] * direction
    lanes = np.arange(count) % LANES
    u = (lanes[:, None, None] + .5 + .483 * across) / LANES
    tiles = np.stack(np.broadcast_arrays(u, .997 - .994 * t[None, :, None]), axis=-1)
    lower = np.arange(count * rows * cols).reshape(count, rows, cols)[:, :-1, :-1].ravel()
    loops = (lower[:, None] + (0, 1, 1 + cols, cols)).ravel()
    obj = scene.mesh_object("Layered black silk", points.reshape(-1, 3), loops, np.arange(0, len(loops), 4),
                            collection, uv=tiles.reshape(-1, 2)[loops])
    scene.assign(obj, material)
    return obj
