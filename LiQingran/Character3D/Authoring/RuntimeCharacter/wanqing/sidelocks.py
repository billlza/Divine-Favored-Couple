"""Long hair in front of the ears. A continuous inner layer follows the median of the fitted guides."""

import numpy as np
from lib import scene
from lib.paths import require

from . import hair_frames, temple
from .binding import hair_weights, positions
from .comb import LANES
from .geometry import unit
from .loom import smooth

ROWS = 19
STRANDS = 7
COLUMNS = 7
NAME = "Falling sidelocks"


def gather(guides, sign):
    """Follow neighbouring hairs at cheek height. Unequal lengths break the outline below the jaw."""
    side = guides[guides[:, 0, 0] * sign > 0.]
    require(len(side) >= 2000, "Missing side hair")
    order = np.argsort(side[:, 8, 1], kind="stable")

    def top_and_tail(group, tip, quantile):
        upper = group[:, 0, 2] > np.quantile(group[:, 0, 2], quantile)
        require(len(tip) and upper.any(), "Missing upper or lower section of the sidelock")
        root = hair_frames.by_length(np.median(group[upper], axis=0), ROWS)
        curve = hair_frames.by_length(np.median(tip, axis=0), ROWS)
        t = np.linspace(0., 1., ROWS)
        return curve + smooth(.5, .025, t)[:, None] * (root - curve)

    yield top_and_tail(side, side, .659)
    for i, group in enumerate(np.array_split(order, STRANDS)):
        band = side[group]
        lengths = band[:, -1, 2]
        long = np.quantile(lengths, .31 + .09 * np.sin(i * 2.39))
        upper = .39 + .21 * np.sin(2.73 * i)
        yield top_and_tail(band, band[lengths < long], upper * smooth(7., 4., i))


def sweep(curve, side, index):
    """Turn each outer lock around the fall. Keep the inner sheet under their crossing edges."""
    t = np.linspace(0., 1., ROWS)
    fall = smooth(.35, .91, t)
    taper = smooth(.34, .995, t)
    wave = np.sin(np.pi * t)
    inner = index == 0
    angle = .534 - .23 * smooth(.42, .09, t)
    if not inner:
        angle += .45 * np.sin(index * 2.39 + .97 * t)
    across = np.column_stack((side * np.sin(angle), np.cos(angle), np.zeros(ROWS)))
    tangent = unit(np.gradient(curve, axis=0))
    normal = unit(np.cross(tangent, across)) * side
    across = unit(np.cross(normal, tangent)) * side
    turn = np.sin(2.37 * index + .71 * side)
    bend = .0024 * wave + .00136 * np.sin(4 * t) * wave
    if inner:
        width = .0134 * (.36 + .64 * smooth(.0, .175, t)) * (1 - .975 * taper)
        height = -.0015 * wave
    else:
        width = (.00539 + .00119 * turn) * (.23 + .77 * smooth(0., .28, t)) * (1 - .955 * taper)
        height = .0021 * wave + .0017 * turn * wave + .0026 * np.sin(5.03 * t + index) * fall
        curve += (.0013 * wave * np.cos(index * 2.31 + t * 4.71))[:, None] * across
    # On the outside of the temple, span the part beneath the shorter locks.
    # Keep the sweep clear of the ear and allow the ends to fall towards the neck.
    cover = smooth(0., .14, t) * smooth(.65, .34, t)
    toward_ear = smooth(3., 7., index)
    curve[:, 1] -= bend + (.0073 - .0169 * toward_ear) * cover
    curve[:, 0] += side * .0039 * cover
    curve += height[:, None] * normal
    # Fan off the cheek in a shallow S. The inner layer finishes first, at the
    # jaw. Only the outer guards extend past the earrings towards the collar.
    length = .055 if inner else .040 + .018 * turn
    curve[:, 2] += length * smooth(.272, 1., t)
    curl = -.004 + .0023 * turn
    # The arc over the cheekbone carries the widest part of the inner layer
    # clear of the skin, even in the expression with the lower lid raised.
    cheek = smooth(.035, -.007, curve[:, 2]) * smooth(-.062, -.021, curve[:, 2])
    curve[:, 0] += side * (.00145 * cheek + fall * (curl + .004 * np.sin(7.2 * t + index * 1.19)))
    curve[:, 1] -= fall * (.008 + .006 * turn + .004 * np.sin(6.74 * t + index))
    # Let the tips turn in front of the jaw. The small silver hoop remains
    # legible between the shorter locks and the hair behind each ear.
    jaw = smooth(.006, -.048, curve[:, 2])
    curve[:, 0] -= side * jaw * (.0154 + .0017 * np.sin(7.1 * t + 1.9 * index))
    # Follow the bulge of the cheek. Below it, release the ends towards the
    # neck rather than continuing their forward travel beyond the face.
    curve[:, 1] -= .0098 * smooth(.030, -.028, curve[:, 2]) * smooth(-.097, -.032, curve[:, 2])
    curve[:, 1] += smooth(.012, -.046, curve[:, 2]) * np.maximum(-.075 - curve[:, 1], 0.)
    width *= 1 - (.90 if inner else .75) * jaw
    # Below the ear, hand the taper to the transparent end of the atlas.
    # Squeezing the mesh itself to a thread makes an oblique edge flicker.
    width = np.hypot(width, .00175 * smooth(.42, .73, t))
    # The two outer locks follow the rim, separating again above the earring.
    offset = smooth(.065, .027, curve[:, 2]) * smooth(-.013, .015, curve[:, 2])
    spread = smooth(4.3, 7., index)
    curve[:, 0] += side * (.0058 - .00034 * side) * spread * offset
    curve[:, 1] += .0053 * spread * offset
    # Seat the outer wisp under the inner sheet until the part at the ear.
    # Let the neighbouring lock share the turn but keep it closer to the face.
    rim = smooth(STRANDS - 1.3, STRANDS, index)
    arc = rim * smooth(.153, .402, t) * smooth(.811, .55, t)
    curve[:, 1] -= .00163 * arc
    width *= 1. - .253 * arc
    if index == STRANDS:
        tuck = smooth(.026, .21, t) * smooth(.368, .198, t)
        curve[:, 0] -= .0048 * side * tuck
        curve[:, 1] -= .0032 * tuck
    # Ease the change in direction over several sections and taper before
    # the earrings. Preserve the length variation of the original hand cut.
    curve[:, 2] += (.18 + .089 * turn) * np.maximum(-curve[:, 2], 0.)
    free = smooth(.046, .007, curve[1:-1, 2])[:, None]
    for _ in range(3):
        curve[1:-1] += .212 * free * (curve[:-2] + curve[2:] - 2 * curve[1:-1])
    # Reframe the cross sections after curving the centre. The inner edge can
    # otherwise stand nearly end-on, even when the lock itself is in profile.
    tangent = unit(np.gradient(curve, axis=0))
    normal = unit(np.cross(tangent, across)) * side
    across = unit(np.cross(normal, tangent)) * side
    axis = np.linspace(-1., 1., COLUMNS if inner else 3)
    lift = .24 if inner else .17
    profile = (axis[None, :, None] * across[:, None] + lift * (1 - axis ** 2)[None, :, None] * normal[:, None])
    points = curve[:, None] + width[:, None, None] * profile
    if inner:
        # Continue under the brow-side sweep and cover the part in front of the ear.
        edge = np.where(axis < 0, -.0058, .0162) * axis ** 2
        points[:, :, 1] += (cover * (1. - fall))[:, None] * edge
        # Carry the back edge over the sideburn. Release it above the
        # earring so that the opening still follows the turn of the jaw.
        level = curve[:, 2]
        arch = smooth(.012, .034, level) * smooth(.071, .052, level)
        wrap = ((cover + .714 * fall) * arch)[:, None] * smooth(.2, 1., axis)
        points[:, :, 1] += .012 * wrap
        points[:, :, 0] += side * .0027 * wrap
        tuck = smooth(0., -.92, axis)
        points[:, :, 0] -= side * .0022 * cover[:, None] * tuck
    points = _part_at_ear(points, curve[:, 2], side, index)
    if inner:
        # Fair the inner sideburn through the turn over the ear. Preserve
        # the planted root and the wrap around the pendant.
        bend = smooth(.115, .077, curve[1:-1, 2]) * smooth(.021, .048, curve[1:-1, 2])
        for _ in range(2):
            points[1:-1] += .14 * bend[:, None, None] * (points[:-2] + points[2:] - 2. * points[1:-1])
    return points


def _part_at_ear(points, level, side, index):
    """Fit the wave over each ear, letting the tips fall free at the earring."""
    if side > 0:
        turn = smooth(.060, .026, level)
        inward = turn * smooth(-.034, .006, level)
        forward = turn * smooth(-.057, -.016, level)
        points[:, :, 0] -= .0063 * inward[:, None]
        points[:, :, 1] -= .0057 * forward[:, None]
    else:
        arc = smooth(.064, .024, level) * smooth(-.035, .006, level)
        points[:, :, 0] += .0039 * arc[:, None]
        points[:, :, 1] -= .0059 * arc[:, None]
    # Follow the cheek around towards the ear, fanning the free ends.
    # Work in the cheek plane so the locks lift off the skin together.
    arc = smooth(.076, .015, level)
    near = smooth(-.048, -.012, level)
    lock = np.cos(2.39 * index + .63 * side) if index else 0.
    amount = (.107 + .046 * lock) * arc * (.34 + .66 * near)
    amount *= 1. - .55 * smooth(4., 7., index)
    x = points[:, :, 0].copy()
    y = points[:, :, 1] + .025
    c, s = np.cos(amount)[:, None], side * np.sin(amount)[:, None]
    points[:, :, 0] = c * x - s * y
    points[:, :, 1] = s * x + c * y - .025
    points[:, :, 2] += (.0023 + .0031 * lock) * smooth(.038, -.034, level)[:, None]
    free = smooth(.057, .008, level) * smooth(-.054, -.019, level)
    narrow = .49 if index == 0 else .311 + .176 * lock
    centre = points.mean(axis=1, keepdims=True)
    points += (centre - points) * (narrow * free[:, None, None])
    if index == STRANDS:
        # Relax the thin outer arc after fitting the two sides. Its
        # endpoints remain on the scalp and at the original tip.
        support = np.sin(np.linspace(0., np.pi, len(points)))[:, None, None]
        for _ in range(6):
            points[1:-1] += .255 * support[1:-1] * (points[2:] + points[:-2] - 2. * points[1:-1])
    return points


def taper(progress, index):
    """Sample the divided end of the atlas along the entire isolated wisp at the ear."""
    if index == STRANDS:
        return .0017 + .177 * (1. - progress ** 1.01) ** 1.69
    # Break up the tips in depth. A longer central stroke is surrounded
    # by softer, shorter curls instead of a dark edge shared by all rows.
    cut = 2.671 + .493 * np.cos(2.41 * index) if index else 3.27
    v = .0014 + .996 * (1. - progress ** 1.16) ** cut
    # The inner sweep has to become dense underneath the part, before
    # the outer strands leave the head. Keep the very first root transparent.
    upper = 1. - (smooth(.03, .16, progress) if index == 0 else smooth(.158, .321, progress))
    return v + upper * (.997 - v) * (.976 if index == 0 else .92)


def locks(collection, binding, material, outer, guides, scalp):
    """Keep one mesh and the original head-to-nape weights in all three performances."""
    require(guides.ndim == 3 and guides.shape[1:] == (27, 3) and np.isfinite(guides).all(), "Unexpected lock guides")
    offset = 0
    layers, faces, uv = [], [], []
    for side in (-1, 1):
        for index, curve in enumerate(gather(guides, side)):
            grid = sweep(curve, side, index)
            temple.attach_roots(grid.swapaxes(0, 1), scalp, depth=.00027, limit=.008)
            cols = grid.shape[1]
            lane = (index * 3 + side) % LANES
            across = np.linspace(-1., 1., cols)
            # The inner sheet fades at the cheek but stays dense under the ear-side locks.
            span = np.full(cols, .49)
            if not index:
                span[across > 0] = .349
            u = (lane + .5 + span * across) / LANES
            progress = np.linspace(0., 1., ROWS)
            v = taper(progress, index)
            first = np.arange(ROWS * cols).reshape(ROWS, cols)[:-1, :-1].ravel()
            loops = first[:, None] + [0, cols, cols + 1, 1] + offset
            offset += ROWS * cols
            faces.append(loops if side > 0 else loops[:, ::-1])
            layers.append(grid.reshape(-1, 3))
            chart = np.stack(np.meshgrid(u, v), axis=-1)
            if not index:
                # Let the last column under the returning sweep reach the
                # feathered edge of its tile. Keep the dense lining below.
                chart[:, -1, 0] += (.49 - span[-1]) * smooth(.362, .22, progress) / LANES
            uv.append(chart.reshape(-1, 2))
    points = np.concatenate(layers)
    chart = np.concatenate(uv)
    panels, free = hair_frames.falling_quads(points, faces, chart)
    require(free.any() and not free.all(), "Missing inner or outer sidelocks")
    corners = panels.ravel()
    shaped = scene.mesh_object(NAME, points, corners, np.arange(0, len(corners), 4),
                               collection, uv=chart[corners])
    scene.assign(shaped, material)
    shaped.data.materials.append(outer)
    shaped.data.polygons.foreach_set("material_index", free.astype(np.int32))
    binding.attach(shaped, "hair", hair_weights(positions(shaped), binding.names, -.062))
