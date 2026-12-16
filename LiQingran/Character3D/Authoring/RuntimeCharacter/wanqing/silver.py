"""Dress the silver strips at the temple and chase the waist pendant.

The openwork and pin use metres in the rig's rest frame. The pendant die
is measured in millimetres in the plane shared by the disc and rolled edge.
"""

from itertools import pairwise

import numpy as np

from .loom import smooth

SIZE = 512
SPAN = 37.
ATLAS = "ChasedSilver"
MATERIAL = "Chased silver"


def _strip(points):
    """Recover a six-sided open strip with its two closing vertices from the H fitting."""
    if (points.ndim != 2 or points.shape[1] != 3 or len(points) < 20 or (len(points) - 2) % 6
            or not np.isfinite(points).all()):
        raise ValueError("Missing sections in the silverwork")
    rings = points[:-2].reshape(-1, 6, 3)
    centre = rings.mean(axis=1)
    steps = np.linalg.norm(np.diff(centre, axis=0), axis=1)
    axis = rings[:, 0] - rings[:, 3]
    width = np.linalg.norm(axis, axis=1)
    if np.any(steps < 1.e-8) or np.any(width < 1.e-8):
        raise ValueError("Collapsed silver strip")
    travel = np.r_[0., np.cumsum(steps)]
    return rings, centre, axis / width[:, None], travel / travel[-1]


def _widen(rings, centre, across, gauge):
    """Move the shoulders of the strip, preserving its depth and centre line."""
    width = np.einsum("ijk,ik->ij", rings - centre[:, None], across)
    rings += width[:, :, None] * (gauge[:, None] * across)[:, None]


def openwork(panel, index, tilt):
    """Raise the peak and broaden each return towards its root. Eyelets are left untouched."""
    # The two caps must rise with the first and last ring.
    yoke = smooth(.030, .009, np.abs(panel[:, 0]))
    relief = panel[:, 2] - tilt * panel[:, 0] - 1.688
    panel[:, 2] += yoke * (.116 * relief + (.00072 if index == 0 else 0.))
    rings, centre, across, travel = _strip(panel)
    x = np.abs(centre[:, 0])
    away = smooth(.031, .017, x)
    if index < 2:
        # The upper and lower rails run from eye to eye.
        gauge = (.351 if index == 0 else .256) * away
    else:
        # Leave room inside the tight end of each scroll. The source has
        # more samples there, so taper by arc length instead of ring count.
        fade = smooth(.884, .459, travel)
        gauge = (.811 - .681 * smooth(.005, .018, x)) * fade * away
    _widen(rings, centre, across, gauge)


def finial(panel, tilt):
    """Flare the silver as the straight band curls up into a water drop.

    Both scrolls can carry the blue pendant. Keep the underside and the
    lower return of the spiral fixed for the two moving rings.
    """
    rings, centre, across, travel = _strip(panel)
    shoulder = smooth(0., .121, travel) * smooth(.41, .203, travel)
    bud = smooth(.718, 1., travel)
    gauge = .431 * shoulder + .715 * bud
    _widen(rings, centre, across, gauge)
    neck = smooth(0., .057, travel) * smooth(.221, .048, travel)
    dx = np.sign(centre[:, 0]) * (.00126 * neck + .00059 * shoulder)
    dz = tilt * dx + .00178 * shoulder - .00067 * neck
    rings[:, :, 0] += dx[:, None]
    rings[:, :, 2] += dz[:, None]


def impression(points, starts):
    """Position the pattern using the axis of the disc and its two suspension rings."""
    if (starts.shape != (21,) or starts.dtype.kind not in "iu" or starts[0] != 0 or points.shape != (starts[-1], 3)
            or not np.all(np.diff(starts) > 0) or not np.isfinite(points).all()):
        raise ValueError("Incomplete components of the pendant")

    def part(n):
        return points[starts[n]:starts[n + 1]] * 1000.

    # Hook, five links, two bails, disc, rim, boss and four scrolls.
    disc = part(8)
    if len(disc) != 226 or len(part(9)) != 192:
        raise ValueError("Unexpected pendant turning")
    back, face = disc[-2:]
    centre = (face + back) * .5
    axis = face - back
    if abs(np.linalg.norm(axis) - 4.5) > .005:
        raise ValueError("Missing the two poles of the silver disc")
    axis = axis / np.linalg.norm(axis)
    across = np.cross(part(6).mean(axis=0) - part(7).mean(axis=0), axis)
    if np.linalg.norm(across) < 36. or (part(10).mean(axis=0) - centre) @ axis < 2.4:
        raise ValueError("Inverted or detached pendant")
    across /= np.linalg.norm(across)
    basis = np.column_stack((across, np.cross(axis, across), axis))
    local = (points * 1000. - centre) @ basis
    active = np.zeros(len(points), bool)
    for component, height, expected in ((8, 2.25, 33), (9, 2.95, 64)):
        region = slice(starts[component], starts[component + 1])
        active[region] = np.abs(local[region, 2] - height) < .004
        if np.count_nonzero(active[region]) != expected:
            raise ValueError("Unrecognised chased face or rim")
    uv = .5 + local[:, :2] / SPAN
    if np.any((uv[active] <= .03) | (uv[active] >= .97)):
        raise ValueError("Silver relief outside its die")
    # Each scroll is a sweep of six-sided sections with an end cap at either end.
    curves = []
    for i in range(11, 15):
        sweep = local[starts[i]:starts[i + 1]]
        if len(sweep) < 20 or (len(sweep) - 2) % 6:
            raise ValueError("Incomplete silver scroll")
        path = sweep[:-2].reshape(-1, 6, 3).mean(axis=1)
        if not np.allclose(path[[0, -1]], sweep[-2:], atol=.004, rtol=0.):
            raise ValueError("Mismatched scroll ends")
        curves.append(path[:, :2])
    if len({len(curve) for curve in curves}) != 1:
        raise ValueError("Unequal silver scrolls")
    return uv, active, np.stack(curves)


def _distance(x, y, curves):
    """Minimum distance to the centre of the raised work, including the curled ends."""
    best = np.full(np.broadcast(x, y).shape, np.inf)
    for path in curves:
        for a, b in pairwise(path):
            u, v = x - a[0], y - a[1]
            dx, dy = b - a
            span = dx * dx + dy * dy
            if span < .0001:
                raise ValueError("Collapsed relief segment")
            t = np.clip((u * dx + v * dy) / span, 0., 1.)
            best = np.minimum(best, (u - t * dx)**2 + (v - t * dy)**2)
    return np.sqrt(best)


def _curls(curves):
    """Extend each raised scroll in the direction of its last straight segment."""
    end = curves[:, -1]
    tangent = end - curves[:, -2]
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    length = np.linalg.norm(normal, axis=1, keepdims=True)
    if np.any(length < .01):
        raise ValueError("Collapsed scroll tip")
    normal /= length
    t = np.linspace(0., 1., 34)
    turn = np.arctan2(-normal[:, 1], -normal[:, 0])[:, None] + 1.81 * np.pi * t
    centre = end[:, None] + 2.45 * normal[:, None]
    return centre + (2.45 - 1.991 * t)[None, :, None] * np.stack((np.cos(turn), np.sin(turn)), axis=-1)


def finish(curves):
    """Return the reflectance, height in half-texels and roughness of the struck silver."""
    if curves.ndim != 3 or curves.shape[0] != 4 or curves.shape[1] < 2 or curves.shape[2] != 2 or not np.isfinite(curves).all():
        raise ValueError("Expected four silver scrolls")
    a = ((np.arange(SIZE) + .5) / SIZE - .5) * SPAN
    x, y = a[None, :], -a[:, None]
    radius = np.hypot(x, y)
    angle = np.arctan2(y, x)

    # Polishing reaches the high surfaces. Dark silver remains just under
    # the wire, in the pair of fine returns and inside the struck rim.
    distance = _distance(x, y, curves)
    wire = np.exp(-((distance - .54) / .50)**2)
    under = np.maximum(wire, np.exp(-((radius - 3.03) / .46)**2))
    channel = np.exp(-((distance - 1.08) / .124)**2)
    border = np.exp(-((radius - 13.67) / .136)**2)
    line = np.exp(-((radius - 12.58) / .094)**2)
    rope = np.exp(-((radius - 15.30 - .21 * np.sin(36 * angle)) / .127)**2)
    rim = np.maximum.reduce((line, border, rope))
    # Two courses of punch marks encircle the scrolls. Keep individual
    # pits broad enough to survive the first two mip levels.
    mark = np.zeros_like(radius)
    for r, count, width in ((13.10, 84, .194), (4.08, 27, .144)):
        turn = (angle * count + np.pi) % (2. * np.pi) - np.pi
        d2 = (radius - r)**2 + (r * turn / count)**2
        mark = np.maximum(mark, np.exp(-d2 / width**2))
    mark *= smooth(.79, 1.67, distance)
    scroll = channel * smooth(3., 3.8, radius)
    # A finer chased turn meets the end of each raised scroll.
    strokes = _distance(x, y, _curls(curves))
    chase = np.exp(-(strokes / .187)**2) * smooth(.52, .83, distance)
    # The four narrow shoulders carry a return along the outer border.
    bud = np.exp(-((radius - 9.3 - 2.1 * np.cos(4. * angle + .31)) / .196)**2)
    bud *= smooth(1.15, 2., distance)
    cut = np.maximum.reduce((rim, scroll, mark, chase, bud))
    satin = .5 - .5 * np.cos(38. * radius + .47 * np.sin(5 * angle))
    grain = np.sin(26 * x + .83 * np.sin(12 * y)) * np.cos(31 * y + np.sin(8 * x))
    body = smooth(14.6, 13.97, radius)
    burnish = (.495 + .21 * (1. - body)) * (1. - .724 * cut) * (1. - .631 * under)
    reflection = burnish * (1. + .035 * grain - .037 * satin)
    height = -.154 * cut - .068 * under + .0041 * grain + .0047 * satin
    rough = .293 + .159 * body + .149 * under + .12 * cut + .054 * grain + .021 * satin
    return reflection[:, :, None] * (.945, .968, 1.), height * (SIZE / (2. * SPAN)), rough


def chase(obj, palette):
    """Leave the existing scrolls, links and reverse face in burnished silver."""
    from lib import texture
    from wanqing_mesh import components

    from .binding import positions
    from .loom import slope
    from .surfaces import surface_maps, write_data

    mesh = obj.data
    if len(mesh.materials) != 1 or mesh.materials[0].name != "Burnished silver" or len(mesh.uv_layers):
        raise ValueError("Unexpected pendant material or existing chart")
    uv, active, curves = impression(positions(obj), components(mesh))
    indices = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", indices)
    starts = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("loop_start", starts)
    faces = np.logical_and.reduceat(active[indices], starts)
    if np.count_nonzero(faces) != 64:
        raise ValueError("Missing front panels on the pendant")
    chart = mesh.uv_layers.new(name="UVMap", do_init=False)
    chart.data.foreach_set("uv", np.ascontiguousarray(uv[indices], dtype=np.float32).ravel())
    colour, height, roughness = finish(curves)
    write_data(palette.folder / (ATLAS + ".png"), texture.srgb(colour))
    surface_maps(palette.folder, ATLAS, slope(height), roughness)
    metal = palette.mapped(MATERIAL, ATLAS, "metal", .39, metal=.89)
    mesh.materials.append(metal)
    mesh.polygons.foreach_set("material_index", faces.astype(np.int32))
    mesh.update()
