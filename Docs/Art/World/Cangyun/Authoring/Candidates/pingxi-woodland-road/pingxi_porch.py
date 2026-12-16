"""Hand repairs and work left under the eaves of Pingxi, in each cottage's local metre frame."""
import math
from itertools import pairwise

import numpy as np
import pingxi_kiln
from architecture import beam, box
from landscape import mesh_object, noise, smooth, surface, vertex_tint
from pingxi_materials import HESSIAN, scanned
from pingxi_stems import wrap_cords
from townsfolk.forms import Cords
from youdu_props import turned


def washhouse(m):
    """Wash-faded cloth cut from the same stock as the local grain sacks."""
    for name, tint in (("Indigo", (.21, .35, .39)), ("Ochre", (.65, .42, .26)), ("Hemp", (.71, .63, .47))):
        m[name] = scanned("Faded " + name.lower(), HESSIAN, tint, tint, (.274, .274, .274), .0016, warm=.36)
    m["thread"] = surface("Spun nettle cord", (.255, .171, .086), .76)
    m["rim"] = surface("Split willow sapwood", (.44, .284, .112), .64)


def hanging_cloth(target, m, x, top, width, drop, cloth, mend, seed):
    """Fabric hangs from a bamboo pole. Sew the patches over exactly the same deformed surface."""
    def fabric(u, v):
        wave = math.sin(14 * u + 2.1 * v + seed)
        crease = (.009 + .009 * v) * wave + .007 * math.cos(32 * u + 3 * v + seed)
        edge = .011 * math.cos(19 * u + seed) + .005 * math.sin(46 * u)
        return (x + (u - .5) * width + .023 * math.sin(seed + 4 * v) * v,
                -.361 - .024 * math.cos(5 * v) + crease * (.15 + .85 * v),
                top - drop * v - .022 * math.sin(math.pi * u) * v + edge * v ** 3)

    def panel(name, bounds, cols, rows, offset, material):
        left, right, start, end = bounds
        points = []
        faces = []
        for j, v in enumerate(np.linspace(start, end, rows + 1)):
            for i, u in enumerate(np.linspace(left, right, cols + 1)):
                a, b, c = fabric(u, v)
                points.append((a, b - offset, c))
                if i and j:
                    k = len(points) - 1
                    faces.append((k - cols - 2, k - cols - 1, k, k - 1))
        obj = mesh_object(name, points, faces, target, material, "mended_clothing")
        obj.data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
        hem = obj.modifiers.new("Double folded edge", "SOLIDIFY")
        hem.thickness = .0018
        hem.offset = 0

    panel("Hand washed panel", (0, 1, 0, 1), 27, 23, 0, m[cloth])
    left = .13 + .27 * (seed % 2)
    patch = (left, left + .325, .53, .756)
    panel("Mended tear", patch, 11, 9, .0038, m[mend])
    for v in (patch[2] + .014, patch[3] - .014):
        for u in np.linspace(left + .028, left + .261, 6):
            points = [np.asarray(fabric(f, v)) - (0, .0053, 0) for f in (u, u + .023)]
            beam("Backstitch", *points, .0014, target, m["thread"], vertices=5)
    for u in (.08, .91):
        a, b, c = fabric(u, 0)
        box("Worn bamboo peg", (a, b, c + .011), (.014, .023, .082), target, m["rim"], .002)


def basket(target, m, x, y, z, radius, depth):
    """Thin over-under willow bands around fourteen bowed spokes, including two rolled rims."""
    def position(turn, row, offset=0):
        r = radius * (.716 + .284 * row + .066 * math.sin(math.pi * row)) + offset
        return (x + r * math.cos(turn), y + r * math.sin(turn), z + depth * row)

    count = 14
    step = math.tau / count
    for n in range(count):
        points = [position(n * step, v) for v in (0, .33, .68, 1)]
        for a, b in pairwise(points):
            beam("Willow upright", a, b, .0034, target, m["cane"], vertices=6)
    vertices, faces = [], []
    for row in range(11):
        for i in range(4 * count + 1):
            turn = step * i / 4
            ripple = .0054 * math.cos(i * math.pi / 4 + row * math.pi)
            k = len(vertices)
            for side in (.12, .83):
                vertices.append(position(turn, (row + side) / 11, ripple))
            if i:
                faces.append((k - 2, k, k + 1, k - 1))
    mesh_object("Plaited willow", vertices, faces, target, m["rim"], "basket_weave")
    for row in (0, 1):
        for i in range(count * 2):
            beam("Bound rim", position(i * step / 2, row), position((i + 1) * step / 2, row),
                 .0071, target, m["thread"], vertices=7)
    turned("Willow base", (x, y, z), [(0, .71 * radius), (.009, .72 * radius)], target, m["cane"])
    for side in (-1, 1):
        beam("Suspension cord", position(0 if side > 0 else math.pi, 1), (x, y, z + depth + .243),
             .0039, target, m["thread"], vertices=6)


def frontage(lot, target, m, door, number):
    """Keep furniture against the wall. The road at the bend comes close to the last cottage."""
    x = door - .837
    pole = lot.wall - .170
    y = -.413
    box("Carved support", (x, -.248, pole), (.059, .598, .064), target, m["wood"], .006)
    beam("Bracket tenon", (x, -.091, pole - .294), (x, y, pole), .029, target, m["oldwood"], vertices=8)
    if number in (0, 2, 3, 5):
        beam("Hook", (x, y, pole), (x, y, pole - .116), .0097, target, m["oldwood"])
        basket(target, m, x, y, pole - .56, .134, .201)
    if number in (0, 1, 2, 4):
        middle = door + 1.221
        high = min(2.121, pole - .146)
        for sign in (-1, 1):
            end = middle + sign * .566
            beam("Drying rack", (end, -.086, high), (end, -.435, high), .025, target, m["oldwood"])
        beam("Drying rail", (middle - .603, -.365, high), (middle + .603, -.365, high),
             .018, target, m["cane"])
        dyed = ("Indigo", "Ochre", "Hemp", "Indigo", "Ochre")[number]
        patch = "Ochre" if dyed == "Hemp" else "Hemp"
        hanging_cloth(target, m, middle - .199, high, .504, .692 + number * .029, dyed, patch, number)
        hanging_cloth(target, m, middle + .269, high, .307, .405 + number * .023, patch, dyed, number + 1)
    for j in range(3):
        block = box("Threshold board", (door, .161 + j * .117, .281), (.908, .113, .039), target, m["wood"], .005)
        block.rotation_euler.x = .017 * math.cos(number + j)
    # Faded door battens, pegged to either side of the dark passage.
    for side in (-1, 1):
        for h in (.47, 1.796):
            beam("Mortise peg", (door + side * .527, -.178, h), (door + side * .527, -.243, h),
                 .017, target, m["oldwood"], vertices=9)


def kiln_colour(obj, origin, seed):
    """An iron glaze with vertical runs, an exposed foot and a worn turning on the lip."""
    points = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get("co", points.ravel())
    x, y, h = (points - origin).T
    firing = .76 + .26 * noise(x + h * .29, y, .161, seed) + .11 * noise(y, h, .077, seed + 1)
    runs = noise(x + .06 * h, y - .14 * h, .051, seed + 2)
    iron = smooth(-.24, .85, runs) * smooth(.127, .61, h)
    salt = smooth(.56, .98, noise(h, y - x, .017, seed + 3))
    pottery = firing[:, None] * (.082, .046, .033) + iron[:, None] * (.064, .041, .011)
    foot = smooth(.089 + .027 * runs, .047, h)
    rim = smooth(.752, .779, h)
    pottery += (foot + .79 * rim + .32 * salt)[:, None] * (.148, .087, .041)
    vertex_tint(obj, pottery, "Kiln colour")


def water_jar(target, m, x, y, z, section):
    """Lay two three-ply cords on the sloped, ribbed shoulder of this particular vessel."""
    theta = np.arange(216) * (math.tau / 216)
    outward = np.column_stack((np.cos(theta), np.sin(theta), np.zeros_like(theta)))
    up = np.array([0., 0., 1.])
    levels, radii = section[:pingxi_kiln.BODY].T
    winding = Cords(5)
    for j, band in enumerate((.636, .649)):
        h = band + .00163 * np.cos(5 * theta)
        radius = np.interp(h, levels, radii)
        slope = np.interp(h, levels, np.gradient(radii, levels))[:, None]
        scale = np.sqrt(1 + slope**2)
        normal = (outward - slope * up) / scale
        tangent = (up + slope * outward) / scale
        contact = (x, y, z) + radius[:, None] * outward + h[:, None] * up
        core = contact + .00694 * normal
        for phase in (0., math.tau / 3, -math.tau / 3):
            twist = (23 * theta + phase + j * .63)[:, None]
            line = core + .0038 * (np.sin(twist) * tangent + np.cos(twist) * normal)
            winding.length(line, .00293, closed=True)
    wrap_cords(target, m["wicker"], winding, "Rope on rain jar", "crockery")
    level = pingxi_kiln.LEVEL
    wall = section[pingxi_kiln.BODY:][::-1]
    rim = np.interp(level, wall[:3, 0], wall[:3, 1])
    water = turned("Collected water", (x, y, z), [(level - .011, rim + .0039), (level, rim + .0006)],
                   target, m["water"], sides=pingxi_kiln.SIDES)
    water["water_centre"] = (x, y, z + level)
