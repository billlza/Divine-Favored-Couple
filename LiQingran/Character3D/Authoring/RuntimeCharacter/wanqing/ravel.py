"""A worn opening over the raised knee and the two areas of injured skin in the hut.

Work in the cloth's own grid, so the tear and its loose yarns follow
both the upright and the recumbent versions of the same skirt.
"""

import numpy as np

from .loom import smooth

ROW = 15
LEFT = 135
RIGHT = 147
BORDER = 6
MARGIN = 2
TENSION = (1., .71, .41, .17, .045)
KNEE = "Shelter knee"
WRIST = "Shelter wrist"
WRIST_DYE = "SleeveWrist.png"
KNEE_SIZE = 512


def opening(rows, columns):
    """Indices of the missing quads, before adding the triangular gusset."""
    if columns <= RIGHT + BORDER or rows <= ROW + max(len(TENSION), MARGIN + 1):
        raise ValueError("Incomplete cloth around the knee")
    return ROW * columns + np.arange(LEFT, RIGHT)


def _unit(vectors):
    size = np.linalg.norm(vectors, axis=-1, keepdims=True)
    if not np.isfinite(size).all() or not np.all(size > 1.e-7):
        raise ValueError("Degenerate surface axis")
    return vectors / size


def _check(points):
    if (points.ndim != 3 or points.shape[-1] != 3 or not np.issubdtype(points.dtype, np.floating)
            or not np.isfinite(points).all()):
        raise ValueError("Invalid skirt on the raised knee")
    opening(*points.shape[:2])


def bend(points):
    """Ease the two edges apart at their centre and curl them towards the light.

    Keep both ends of the slit narrow. Dampen the pull over four
    neighbouring rings to avoid concentrating tension in a single fold.
    """
    _check(points)
    result = points.copy()
    down = np.gradient(points, axis=0)
    across = np.gradient(points, axis=1)
    outward = _unit(np.cross(across, down))
    rise = _unit(down)
    j = np.arange(LEFT - BORDER, RIGHT + BORDER + 1)
    t = (j - LEFT) / (RIGHT - LEFT)
    arch = smooth(0., .37, t) * smooth(1., .64, t)
    reach = smooth(-.13, .036, t) * smooth(1.13, .964, t)
    for edge, direction in ((ROW, -1), (ROW + 1, 1)):
        pull = .0105 * arch - .0035
        curl = .00154 * np.sin(1.93 * j + direction) + .00082 * np.cos(3.71 * j)
        bias = .0047 * np.sin(5.62 * t + .4)
        step = reach * (direction * (pull + curl) + bias)
        for i, tension in enumerate(TENSION):
            row = edge + direction * i
            lift = reach * (.0022 + .0015 * np.cos(2.9 * j + direction)) * tension**2
            result[row, j] += rise[row, j] * (step * tension)[:, None] + outward[row, j] * lift[:, None]
    return result


def backing(points):
    """Under the split the skin rolls over a single knee, independent of the sharp fabric folds."""
    _check(points)
    rows = np.arange(ROW - MARGIN, ROW + 2 + MARGIN)
    cols = np.arange(LEFT - BORDER, RIGHT + BORDER + 1)
    knee = points[rows[:, None], cols].copy()
    for _ in range(5):
        knee[:, 1:-1] += .238 * (knee[:, :-2] + knee[:, 2:] - 2 * knee[:, 1:-1])
    normal = _unit(np.cross(np.gradient(knee, axis=1), np.gradient(knee, axis=0)))
    r, c = np.mgrid[0:len(rows), 0:len(cols)]
    u, v = c / (len(cols) - 1.), r / (len(rows) - 1.)
    inset = .0034 + .0014 * ((u - .5)**2 + (v - .5)**2)
    verts = knee - inset[:, :, None] * normal
    return verts, np.stack((u, v), axis=-1)


def lip_indices():
    """One closed turn. The first point will be repeated only at the UV seam."""
    cols = np.arange(LEFT, RIGHT + 1)
    return np.repeat([ROW, ROW + 1], len(cols)), np.r_[cols, cols[::-1]]


def raw_edge(skirt):
    """Follow the exposed cross section from the outer cloth to its underside.

    Interpolate the sweep frames, keeping corners at the original cut mesh's
    vertices. Material coordinates are measured in metres along and across it.
    """
    row, col = lip_indices()
    path = skirt[row, col]
    tangent = _unit(np.roll(path, -1, axis=0) - path)
    normal = _unit(np.cross(np.gradient(skirt, axis=1)[row, col], np.gradient(skirt, axis=0)[row, col]))
    inward = _unit(np.cross(normal, tangent + np.roll(tangent, 1, axis=0)))
    # Each bank turns gently under. Do not share the last UV with the first.
    index = np.linspace(0, len(path), 5 * len(path) + 1)
    i = index.astype(int) % len(path)
    t = (index % 1.)[:, None]

    def lerp(values):
        return (1. - t) * values[i] + t * values[(i + 1) % len(path)]

    weave = .116 * np.sin(1.7 * index) + .092 * np.cos(13.1 * index)
    weave[-1] = weave[0]
    radius = np.array([-.95, -.48, -.12, .23, .29, -.12])
    lift = np.array([-.27, .21, .29, .07, -.42, -.85])
    breadth = .001 * (radius[:, None] + weave)[:, :, None]
    height = .001 * (lift[:, None] * (1. + weave))[:, :, None]
    edge = lerp(path) + breadth * _unit(lerp(inward)) + height * _unit(lerp(normal))
    u = np.r_[0., np.cumsum(np.linalg.norm(np.diff(lerp(path), axis=0), axis=1))]
    v = np.r_[0., np.cumsum(np.hypot(np.diff(radius), np.diff(lift)))] * .001
    return edge, np.stack(np.meshgrid(u, v), axis=-1), lerp(row[:, None]).ravel()


def _sample(field, axis):
    """Bilinear interpolation on an open square chart with samples at both ends."""
    row, column = np.meshgrid(axis * (len(field) - 1), axis * (field.shape[1] - 1), indexing="ij")
    i, j = np.minimum(row.astype(int), len(field) - 2), np.minimum(column.astype(int), field.shape[1] - 2)
    x, y = (column - j)[..., None], (row - i)[..., None]
    a = field[i, j] * (1 - x) + field[i, j + 1] * x
    b = field[i + 1, j] * (1 - x) + field[i + 1, j + 1] * x
    return a * (1 - y) + b * y


def exposure(skirt, knee):
    """Estimate diffuse light reaching the knee through the actual cut.

    Project the directed boundary on the unit sphere about each skin sample.
    Each arc contributes its angle times the arc normal to the vector area.
    Use only the component facing the knee. This is a soft contact term,
    independent of the camera and the game's changing light directions.
    """
    lip = skirt[lip_indices()]
    normal = _unit(np.cross(np.gradient(knee, axis=1), np.gradient(knee, axis=0)))
    axis = np.linspace(0., 1., 81)
    point = _sample(knee, axis)
    rays = _unit(lip - point[:, :, None, :])
    following = np.roll(rays, -1, axis=2)
    cross = np.cross(rays, following)
    sine = np.linalg.norm(cross, axis=-1)
    cosine = np.sum(rays * following, axis=-1)
    scale = np.arctan2(sine, cosine) / np.maximum(sine, 1.e-12)
    area = np.sum(cross * scale[..., None], axis=2) / (2 * np.pi)
    return np.clip(np.sum(area * _unit(_sample(normal, axis)), axis=-1), 0., 1.)


def worn_skin(x, y):
    """Muted bruising and one fine, irregular mark. Distances in millimetres."""
    drift = .54 * np.sin(.7 * x + .42 * y) + .27 * np.sin(1.14 * y - .5 * x)
    speck = np.sin(7.53 * x - y) * np.cos(3.17 * y + 1.28 * x) + .34 * np.sin(2.2 * x + 4.54 * y)
    r = ((x + 1.5 * drift) / 16.1) ** 2 + ((y + .19 * x + drift) / 9.7) ** 2
    blue = np.exp(-r * 1.18) * (.86 + .14 * drift + .068 * speck)
    rim = np.exp(-((r - 1.12) / .72) ** 2)
    path = y - .224 * x + .55 * drift + .24 * np.sin(.87 * x) + .053 * speck
    extent = smooth(16., 8., np.abs(x - 1.4))
    line = extent * np.exp(-(path / (.39 + .076 * np.cos(2.4 * x))) ** 2)
    edge = extent * np.exp(-(path / 1.19) ** 2)
    cross = np.cos(2.4 * x + drift) ** 16 * np.exp(-(path / 1.83)**4) * extent
    colour = blue[..., None] * (.264, .211, .119) + rim[..., None] * (.058, .051, .117)
    colour += (edge + .72 * cross)[..., None] * (.059, .172, .143)
    colour += line[..., None] * (.272, .186, .152)
    return colour, line, edge


def reach_into_cuff(wrist, elbow):
    """Fit the end of the forearm deeper inside the rolled cuff without moving the wrist joint or fingers."""
    axis = _unit(wrist - elbow)

    def fit(points):
        reach = (wrist - points) @ axis
        pull = np.clip((reach - .010) / .030, 0., 1.)
        return points - (.034 * pull[:, None]) * axis
    return fit


def wrist(points, tone):
    """The right wrist is bared when she draws her knees in. Preserve palm and finger colour."""
    x, y, z = points.T
    exposed = smooth(7., -6.3, z) * smooth(-40., -25., y) * smooth(-1., -7., y)
    along = 1.28 * (y + 15.)
    across = x - 2.5
    marks, _, _ = worn_skin(.82 * across + .57 * along, .82 * along - .57 * across)
    return tone - .89 * marks * exposed[:, None]


def knee_skin(light, size=KNEE_SIZE):
    """The knee's UV field runs from the top corner to the lower return."""
    if not isinstance(size, int) or size <= 0:
        raise ValueError("Invalid knee atlas size")
    if (light.ndim != 2 or min(light.shape) < 2 or not np.all((0. <= light) & (light <= 1.))):
        raise ValueError("Invalid knee exposure")
    axis = (np.arange(size) + .5) / size
    x, y = np.meshgrid(axis, axis)
    u, v = x - .5, y - .5
    marks, line, edge = worn_skin(106. * u + 1., 52. * v - 3.)
    smudge = np.exp(-((u + .148 + .033 * np.sin(13. * v)) / .099) ** 2 - ((v + .023) / .171) ** 2)
    marks += smudge[..., None] * (.142, .141, .059)
    fibre = np.sin(1557. * u + 616. * v) * np.cos(329. * u - 421. * v)
    tone = np.array([.871, .724, .669]) - marks + .009 * fibre[..., None]
    shade = .394 + .577 * _sample(light[:, :, None], axis)[:, :, 0]
    relief = size / 60. * (.007 * fibre + .066 * edge - .151 * line)
    return tone * shade[..., None], .643 + .026 * fibre + .07 * edge, relief
