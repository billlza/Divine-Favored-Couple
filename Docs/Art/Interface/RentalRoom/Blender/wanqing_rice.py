"""Rice laid on a curved surface. A single indexed mesh holds all of the small closed grains."""

import math
from itertools import pairwise

import numpy as np
import wanqing_kernels as kernels
import wanqing_starch as starch
from hand_topology import unit
from surface_image import chart, glaze
from wanqing_platter import skin
from workshop import empty, material, mesh

WHITE = "Steamed rice"
BITE_SIDES = 6
SIDES = 8
SECTIONS = ((-.829, .59), (-.32, .97), (.33, 1.), (.84, .58))


def finish():
    material(WHITE, (.923, .903, .819), .39)


def grain(vertices, faces, centre, along, across, half, radius, arc, *, sides=BITE_SIDES):
    """The base contours the rice and each grain has a gently rounded belly and a slight bend."""
    start = len(vertices)
    up = np.cross(along, across)
    for j, (u, reach) in enumerate(SECTIONS):
        mid = centre + half * u * along + up * (arc * u * u)
        for i in range(sides):
            theta = math.tau * i / sides
            vertices.append(mid + radius * reach * (math.cos(theta) * across + .86 * math.sin(theta) * up))
            if j > 0:
                a = start + (j - 1) * sides + i
                b = start + (j - 1) * sides + (i + 1) % sides
                faces.append((a, b, b + sides, a + sides))
    end = len(vertices)
    vertices.extend((centre - half * along + arc * up, centre + half * along + arc * up))
    for i in range(sides):
        following = (i + 1) % sides
        faces.append((start + i, end, start + following))
        faces.append((end + 1, end - sides + i, end - sides + following))


def shape_kernels(top, vertices, rng):
    """Disturb only the exposed grain surfaces while preserving clearance at the chopstick tips."""
    xyz = np.asarray(vertices).reshape(len(top.centre), -1, 3)
    # Give adjacent spoonfuls different crown heights and inclinations.
    # Only lift the exposed half. Its footprint and the buried half stay put.
    x, y = top.centre.T
    crest = .56 + .29 * np.sin(.34 * x + .18 * y) + rng.uniform(-.27, .26, len(x))
    fall = np.clip((np.hypot(x - kernels.PICKUP[0], y - kernels.PICKUP[1]) - 6.) / 8., 0., 1.)
    along = np.sum((xyz[:, :, :2] - top.centre[:, None]) * top.axis[:, None], axis=2) / top.half[:, None]
    pitch = rng.uniform(-.53, .61, (len(x), 1))
    lift = fall[:, None] * (crest[:, None] + along * pitch)
    xyz[:, :, 2] += lift * np.clip(xyz[:, :, 2], 0., 1.)
    # Round the swollen end, leave the opposite end pinched, and bow the
    # belly of each grain inside its own collision envelope.
    side = top.axis[:, ::-1] * (-1., 1.)
    dot = np.sum((xyz[:, :, :2] - top.centre[:, None]) * side[:, None], axis=2)
    curve = rng.uniform(-.21, .21, (len(x), 1)) * (1. - along ** 2)
    across = dot * (.976 - rng.uniform(-.11, .11, (len(x), 1)) * along) + curve * (1. - abs(dot) / top.radius[:, None])
    end = np.maximum(0., top.radius[:, None] - (1 - abs(along)) * top.half[:, None])
    limit = np.sqrt(np.maximum(0., top.radius[:, None] ** 2 - end ** 2))
    xyz[:, :, :2] += (np.clip(across, -limit, limit) - dot)[:, :, None] * side[:, None]
    xyz = xyz.reshape(-1, 3)
    xyz[:, 2] += starch.bed(xyz[:, 0], xyz[:, 1])
    return xyz


def wrap_kernels(grains, wraps):
    # Keep the cross-section closed in geometry. Only the texture loops have a seam.
    tile = []
    for a, b in pairwise(SECTIONS):
        for k in range(SIDES):
            tile.extend(((a[0], k), (a[0], k + 1), (b[0], k + 1), (b[0], k)))
    for k in range(SIDES):
        tile.extend(((SECTIONS[0][0], k), (-1., k + .5), (SECTIONS[0][0], k + 1)))
        tile.extend(((1., k + .5), (SECTIONS[-1][0], k), (SECTIONS[-1][0], k + 1)))
    u, v = np.asarray(tile).T
    uv = np.empty((len(wraps), len(u), 2), np.float32)
    uv[:, :, 0] = (wraps[:, None] + .5 + starch.HALF_WRAP * u) / starch.VARIANTS
    uv[:, :, 1] = starch.WRAP_BASE + starch.WRAP_HEIGHT * v / SIDES
    grains.data.uv_layers.new(name="Husk").uv.foreach_set("vector", uv.ravel())


def kernels_mesh(top, finish, bowl):
    """Use the same analytic footprint for grain placement, grain UVs and the contact bake."""
    rng = np.random.default_rng(5163)
    vertices, faces = [], []
    for i, ((x, y), (c, s), half, radius) in enumerate(zip(*top, strict=True)):
        lift = .658 if i == 0 else rng.uniform(.12, .43)
        grain(vertices, faces, (x, y, lift), np.array((c, s, 0.)), np.array((-s, c, 0.)),
              half, radius, rng.uniform(-.20, .14), sides=SIDES)
    xyz = shape_kernels(top, vertices, rng)
    grains = mesh("Steamed grains", xyz * .001, faces, finish, bowl, smooth=True)
    wrap_kernels(grains, rng.integers(0, starch.VARIANTS, len(top.centre)))


def serve(bowl):
    """Bowl-local geometry uses metres after the millimetre packing and relief calculation."""
    empty("RiceSteam", (0, 0, .001 * (starch.PEAK + 3.5)), bowl)
    top = kernels.layout()
    colour, roughness, relief = starch.maps(top)
    finish = glaze("Pearl rice", colour, roughness, height=relief, repeat=False)
    kernels_mesh(top, finish, bowl)
    r = np.linspace(kernels.RADIUS + .81, 1.11, 38)
    theta = np.arange(124) * math.tau / 124
    radial = np.r_[22., 57., 68., 72., r]
    x = radial[:, None] * np.cos(theta)
    y = radial[:, None] * np.sin(theta)
    z = starch.bed(x, y)
    z[:4, :] = np.array([26., 39., 51., 57.])[:, None]
    grid = np.stack((x, y, z), axis=2)
    mound = skin("Rice mound", grid * .001, finish, bowl)
    chart(mound, grid.reshape(-1, 3)[:, :2] / starch.CHART + starch.ORIGIN, "Lower layer")


def mouthful(sticks):
    """A pinch caught between the rounded tips, hanging towards the rice."""
    finish()
    (_, first), (_, second) = sticks
    centre = .5 * (first + second)
    forward = unit(centre - .5 * (sticks[0][0] + sticks[1][0]))
    across = unit(second - first)
    normal = unit(np.cross(forward, across))
    forward = unit(np.cross(across, normal))
    vertices, faces = [], []
    for offset in (-1., 1.):
        point = centre + .001 * offset * normal
        grain(vertices, faces, point, forward, across, .0039, .00164, .000125)
    for along, count in ((.0035, 4), (.00536, 3)):
        for i in range(count):
            angle = math.tau * i / count
            path = across * math.cos(angle) + normal * math.sin(angle)
            arc = normal * math.cos(angle) - across * math.sin(angle)
            point = centre + forward * along + arc * .00184
            grain(vertices, faces, point, path, arc, .00297, .00115, -.00016)
    return mesh("Taking bite", vertices, faces, WHITE, smooth=True)
