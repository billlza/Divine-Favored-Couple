"""Place the used crockery in the stave tub after supper. Distances in metres."""

import math

import bpy
import numpy as np
import wanqing_chopsticks
from mathutils import Vector
from surface_image import chart, glaze
from wanqing_table import dish, ring
from workshop import box, ellipsoid, empty, lathe, mesh, rod, tube

STAVES = 28
BASE = .017
HEIGHT = .160
WATER = .061
INNER_FOOT = .162
INNER_RIM = .187
CLEARANCE = .00025


def trail(terrain, x, y):
    hit = terrain.ray_cast((x, y, 1.), (0, 0, -1), 2.)[0]
    if hit is None:
        raise ValueError("Missing ground at the washing bench")
    return hit.z


def bucket(root, terrain):
    x, y = 2.346, .106
    rim = np.arange(26) * (math.tau / 26)
    ground = max(trail(terrain, x + .104 * math.cos(a), y + .104 * math.sin(a)) for a in rim)
    pail = empty("Rain pail", (x, y, ground - .0007), root)
    lathe("Staved sides", (0, 0, 0), [(.104, 0), (.135, .26), (.125, .26), (.094, .015)], "Walnut", pail, 26)
    for h, r in ((.046, .112), (.222, .133)):
        lathe("Copper hoop", (0, 0, h), [(r, -.01), (r + .0024, .01)], "Bronze", pail, 26)
    ellipsoid("Water surface", (0, 0, .242), (.122, .122, .005), "Rainwater", pail)
    rod("Handle", (-.134, 0, .303), (.134, 0, .303), .012, "Oak", pail)
    for sign in (-1, 1):
        rod("Upright", (sign * .124, 0, .215), (sign * .129, 0, .302), .014, "Walnut", pail)


def fitted(item, toward=None):
    """Lower the piece to the floor, then slide it to the first supporting stave.

    Between the bottom and lip the inner wall consists of 28 inclined planes.
    Include edge intersections at the lip, where a long chopstick crosses the rim.
    """
    bpy.context.view_layer.update()
    parent = item.parent.matrix_world.inverted()
    points, edges = [], []
    for part in [item, *item.children_recursive]:
        if part.type == "MESH":
            offset = len(points)
            transform = parent @ part.matrix_world
            points.extend(transform @ v.co for v in part.data.vertices)
            edges.extend((offset + edge.vertices[0], offset + edge.vertices[1]) for edge in part.data.edges)
    verts = np.array(points)
    lift = BASE + CLEARANCE - np.min(verts[:, 2])
    item.location.z += lift
    if toward is None:
        return
    verts[:, 2] += lift
    a, b = verts[np.asarray(edges)].transpose(1, 0, 2)
    crossing = (a[:, 2] < HEIGHT) != (b[:, 2] < HEIGHT)
    a, b = a[crossing], b[crossing]
    lip = a + (b - a) * ((HEIGHT - a[:, 2:]) / (b[:, 2:] - a[:, 2:]))
    samples = np.concatenate((verts[verts[:, 2] <= HEIGHT], lip))
    slope = (INNER_RIM - INNER_FOOT) / (HEIGHT - BASE)
    inside = (INNER_FOOT + (samples[:, 2] - BASE) * slope) * math.cos(math.pi / STAVES)
    angles = (np.arange(STAVES) + .5) * math.tau / STAVES
    normal = np.array((np.cos(angles), np.sin(angles)))
    gap = np.min(inside[:, None] - samples[:, :2] @ normal, axis=0)
    axis = np.array(toward) / np.linalg.norm(toward)
    projection = axis @ normal
    active = projection > 1.e-6
    distance = min((gap[active] - CLEARANCE) / projection[active])
    if not 0 < distance < .22 or min(gap - projection * distance) < CLEARANCE - 1.e-7:
        raise ValueError(f"Cannot prop {item.name} against the rim")
    item.location += Vector((*axis * distance, 0))


def crockery(basin):
    platter = dish(basin, "Washed platter", -.045, .019, 1.29)
    platter.rotation_euler = (1.176, -.14, -.338)
    fitted(platter, (-.177, 1.))
    bowl = dish(basin, "Rinsed bowl", .039, .03, .96, True)
    bowl.rotation_euler = (.754, -.23, -.41)
    fitted(bowl, (.896, .471))
    for i in range(2):
        line = Vector((.477 - .121 * i, .108 + .062 * i, 1.)).normalized()
        start = Vector((.03, -.13 + .029 * i, 0))
        handle = start + wanqing_chopsticks.LENGTH * line
        stick = wanqing_chopsticks.make("Rinsed chopstick", f"Rinsed ferrule {i}", handle, start, basin)
        fitted(stick, (1., 0.))


def cotton():
    """Faded indigo warp stripes, a coarse weft and the two wet ends that pick up the rinse water."""
    u = ((np.arange(256) + .5) / 256)[None, :]
    v = ((np.arange(512) + .5) / 512)[:, None]
    loom = np.sin(80 * math.tau * u + .22 * np.sin(v * 91))
    cross = np.sin(139 * math.tau * v + .29 * np.sin(u * 40))
    fibre = np.random.default_rng(973).uniform(-1., 1., (512, 256))
    warp = (.132 * fibre + .58 * loom * cross + .24 * loom + .32 * cross)
    blue = np.zeros_like(warp)
    for shift, width in ((.085, .016), (.137, .0057), (.157, .006)):
        edge = np.minimum(u, 1 - u) - shift - .0013 * np.sin(v * 128)
        blue += np.clip(.5 + (width - abs(edge)) * 289., 0, 1)
    wet = np.clip((abs(v - .49) - .283 + .024 * np.sin(11.4 * u + np.sin(41 * u))) * 14, 0, 1)
    base = np.array((.728, .661, .53)) + blue[:, :, None] * (-.457, -.287, -.074)
    albedo = base * (1 + .103 * warp - .21 * wet + .038 * fibre)[:, :, None]
    return glaze("Indigo edging", albedo, .735 - .41 * wet + .041 * warp, height=.41 * warp, repeat=False)


def towel(basin):
    # Follow the inner slope and round the lip. Let the free hem hang vertically under its own weight.
    profile = [(.148, .062), (.155, .095), (.17, .131), (.179, .153), (.183, .159),
               (.187, .16036), (.195, .16036), (.202, .16036), (.206, .159), (.209, .154),
               (.211, .143), (.212, .127), (.21, .109), (.207, .085), (.205, .064), (.204, .045)]
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(profile, axis=0), axis=1))]
    steps = 48
    vertices, faces, uv = [], [], []
    for j, (radius, height) in enumerate(profile):
        v = length[j] / length[-1]
        edge = (1 - min(1, height / HEIGHT)) ** 1.4
        for i in range(steps + 1):
            u = i / steps
            a = -2.19 + (u - .5) * .628 + .039 * v
            waves = .5 + .32 * math.cos(24 * u + 4 * v) + .18 * math.cos(53 * u - 2 * v)
            hem = .0027 * math.sin(11 * u) - .009 * u
            r = radius + math.copysign(edge * (.003 + .019 * waves), j - 6)
            z = height + .0031 * waves + edge * hem
            vertices.append((r * math.cos(a), r * math.sin(a), z))
            uv.append((u, v))
            if i and j:
                k = len(vertices) - 1
                faces.append((k - steps - 2, k - 1, k, k - steps - 1))
    chart(mesh("Washing cloth", vertices, faces, cotton(), basin, smooth=True), uv)
    for i in (0, steps):
        tube("Turned edge", vertices[i::steps + 1], .00071, "Unbleached silk", basin, 6)
    for row in (0, -1):
        offset = row % len(profile) * (steps + 1)
        tube("Woven hem", vertices[offset:offset + steps + 1], .00096, "Unbleached silk", basin, 6)


def washing(root, terrain):
    """After supper the plates and bowl have moved to the water under the eaves."""
    bucket(root, terrain)
    basin = empty("WashBasin", (2.746, .038, .319), root)
    box("Washing bench", (0, 0, -.022), (.546, .431, .044), "Timber", .007, basin)
    for x in (-.195, .195):
        for y in (-.14, .14):
            px, py = x * 1.08, y * 1.09
            level = trail(terrain, basin.location.x + px, basin.location.y + py) - basin.location.z
            rod("Stool foot", (x, y, -.03), (px, py, level - .0006), .025, "Timber", basin)
    # Individual boards, with an inward bevel above the two hoops.
    count = STAVES
    base = [(INNER_FOOT * math.cos(math.tau * i / count), INNER_FOOT * math.sin(math.tau * i / count), BASE)
            for i in range(count)]
    mesh("Basin floor", base, [tuple(range(count))], "Timber", basin)
    for i in range(count):
        a, b = (math.tau * (i + edge) / count for edge in (.005, .995))
        points = [(r * math.cos(t), r * math.sin(t), h)
                  for r, h in ((.176, 0), (.203, .157), (.202, HEIGHT), (INNER_RIM, HEIGHT), (INNER_FOOT, BASE)) for t in (a, b)]
        faces = [(j, j + 1, j + 3, j + 2) for j in (0, 2, 4, 6)]
        faces.extend(((8, 9, 1, 0), (0, 2, 4, 6, 8), (9, 7, 5, 3, 1)))
        mesh("Basin stave", points, faces, "Timber", basin)
    for h, r in ((.031, .183), (.125, .199)):
        lathe("Dark metal hoop", (0, 0, h), [(r, -.007), (r + .0017, .007)], "Bronze", basin, count)
    wet_radius = INNER_FOOT + (INNER_RIM - INNER_FOOT) * (WATER - BASE) / (HEIGHT - BASE)
    lathe("Waterline", (0, 0, 0), [(wet_radius, WATER + .001), (wet_radius - .003, WATER), (.0001, WATER)], "Rainwater", basin, count)
    for x, y, r in ((-.094, -.064, .031), (-.094, -.064, .025), (.089, .046, .019)):
        ring("Eaves ripple", basin, x, y, WATER, r, .00055, "Quilt trim")
    crockery(basin)
    towel(basin)
    return basin
