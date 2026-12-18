"""The supplied meal, ceramics and household fittings of Wanqing."""

import math

import numpy as np
import wanqing_bream
import wanqing_chopsticks
import wanqing_greens
import wanqing_napkin
import wanqing_platter
import wanqing_pottery as pottery
import wanqing_rice
import wanqing_roast
from wanqing_answer import response
from wanqing_layout import FLOOR, STOOL_LEVEL
from wanqing_layout import TABLE_LEVEL as TOP
from workshop import box, empty, lathe, material, mesh, rod, tube


def palette():
    wanqing_rice.finish()
    wanqing_chopsticks.finishes()
    wanqing_roast.finish()
    wanqing_bream.finish()
    wanqing_greens.finish()
    material("Tender stem", (.243, .349, .087), .354)
    for name, tint, roughness in (
        ("Celadon", (.315, .531, .466), .242), ("Mineral blue", (.035, .108, .141), .31),
        ("Roast chestnut", (.29, .049, .007), .29),
        ("Glazed amber", (.485, .117, .014), .27), ("Braised skin", (.67, .28, .052), .38),
        ("Fish skin", (.156, .23, .204), .34),
        ("Fin", (.162, .099, .037), .63),
    ):
        material(name, tint, roughness)


def ring(name, root, x, y, z, radius, wire, finish, aspect=1, segments=48):
    path = [(x + radius * math.cos(math.tau * i / segments), y + radius * aspect * math.sin(math.tau * i / segments), z)
            for i in range(segments + 1)]
    return tube(name, path, wire, finish, root, 6)


def cobalt(plate, radius, z, tall):
    """Continuous raised slip set into the pot. Close the joins at both seams."""
    count, sides = pottery.SEGMENTS, 8
    wire = .00051 if tall else .00036
    points, faces = [], []
    for i in range(count):
        theta = math.tau * i / count
        for j in range(sides):
            a = math.tau * j / sides
            r = radius + wire * math.cos(a)
            points.append((r * math.cos(theta), r * math.sin(theta), z + wire * math.sin(a)))
            k, q = i * sides + j, i * sides + (j + 1) % sides
            faces.append((k, (k + sides) % (count * sides), (q + sides) % (count * sides), q))
    mesh("Cobalt slip", points, faces, "Mineral blue", plate, smooth=True)


def dish(parent, name, x, y, size, tall=False, aspect=1):
    """The same glazed shell reaches the wash tub intact, including both faces of the raised foot."""
    plate = empty(name, (x, y, 0), parent)
    plate.scale = (size, size * aspect, size)
    scale = 1 if tall else pottery.FLAT
    count = pottery.SEGMENTS
    angle = np.arange(count) * math.tau / count
    points = [(0, 0, .008 * scale), (0, 0, .0176 * scale)]
    faces, uv = [], []
    for row, (radius, z, v) in enumerate(pottery.PROFILE):
        start = len(points)
        points.extend(zip(radius * np.cos(angle), radius * np.sin(angle), np.full(count, z * scale), strict=True))
        for i in range(count):
            a, b = start + i, start + (i + 1) % count
            u, w = i / count, (i + 1) / count
            if row:
                prior = pottery.PROFILE[row - 1][2]
                faces.append((a - count, b - count, b, a))
                uv.extend(((u, prior), (w, prior), (w, v), (u, v)))
            else:
                faces.append((a, 0, b))
                uv.extend(((u, v), ((u + w) / 2, 0), (w, v)))
            if row == len(pottery.PROFILE) - 1:
                faces.append((a, b, 1))
                uv.extend(((u, v), (w, v), ((u + w) / 2, 1)))
    bowl = mesh("Wheel thrown bowl", points, faces, "Celadon", plate, smooth=True)
    chart = bowl.data.uv_layers.new(name="Thrown")
    chart.uv.foreach_set("vector", np.asarray(uv, np.float32).ravel())
    for r, h in pottery.BANDS:
        cobalt(plate, r, h * scale, tall)
    return plate


def poultry(root, x, y, roast):
    plate = dish(root, "Duck plate" if roast else "Chicken plate", x, y, 1.94, aspect=.78)
    plate.rotation_euler.z = .27 if roast else -.33
    wanqing_roast.serve(plate, roast)
    if roast:
        wanqing_greens.serve(plate, (.19, 1.79, 4.91, 5.66), 817)
    else:
        wanqing_greens.serve(plate, (.69, 1.55, 4.47, 5.69), 473)
    wanqing_platter.sauce(plate, "Duck glaze" if roast else "Roast glaze")


def fish(root, x, y):
    plate = dish(root, "Fish platter", x, y, 2.04, aspect=.625)
    plate.rotation_euler.z = -.26
    wanqing_bream.serve(plate)
    wanqing_platter.sauce(plate, "Fish broth")


def lay(root):
    palette()
    table = empty("ServingTable", parent=root)
    stool = empty("ElmStool", (.04, .247, 0), root)
    box("Worn seat", (0, 0, STOOL_LEVEL - .024), (.515, .427, .048), "Timber", .012, stool)
    for x in (-.186, .186):
        for y in (-.164, .164):
            rod("Splayed foot", (x, y, FLOOR), (x * .863, y * .854, STOOL_LEVEL - .042), .023, "Walnut", stool)
        box("Stool stretcher", (x * .936, 0, .181), (.027, .33, .031), "Cedar joinery", .004, stool)
    leg = TOP - .064 - FLOOR
    for x in (-.849, .735):
        for y in (-.746, -.135):
            box("Chamfered leg", (x, y, FLOOR + leg * .5), (.072, .073, leg), "Walnut", .006, table)
        box("Tenoned stretcher", (x, -.441, .192), (.044, .695, .052), "Cedar joinery", .004, table)
    for j in range(5):
        box("Plank", (-.054, -.783 + j * .169, TOP - .032), (1.836, .167, .064), "Timber", .004, table)
    for y in (-.873, -.016):
        box("Lipped edge", (-.054, y, TOP - .036), (1.849, .023, .082), "Cedar joinery", .004, table)
        box("Recessed apron", (-.054, y, TOP - .099), (1.781, .037, .070), "Walnut", .006, table)
    food = empty("HotMeal", (0, 0, TOP), table)
    response(food)
    wanqing_rice.serve(dish(food, "Rice bowl", .079, -.212, .985, True))
    poultry(food, -.334, -.435, True)
    poultry(food, .52, -.492, False)
    fish(food, .083, -.55)
    dish(food, "Small bowl", -.565, -.175, .713, True)
    wanqing_chopsticks.lay(food)
    wanqing_napkin.lay(food)
    return table


def lamp(root, x, y, z, *, suspension=2.55):
    body = empty("BambooLamp", (x, y, z), root)
    profile = [(.059, -.136), (.079, -.113), (.095, -.072), (.103, 0), (.096, .072), (.079, .113), (.061, .136)]
    lathe("Warm rice paper", (0, 0, 0), profile, "Lantern paper", body, 60)
    for j in range(12):
        angle = math.tau * j / 12
        path = [(r * math.cos(angle), r * math.sin(angle), h) for r, h in profile]
        tube("Split bamboo rib", path, .0021, "Cedar joinery", body, 6)
    for sign in (-1, 1):
        lathe("Joined lamp rim", (0, 0, .134 * sign), [(.061, -.014), (.073, -.009), (.071, .008), (.058, .016)],
              "Walnut", body)
        ring("Lamp binding", body, 0, 0, sign * .103, .084, .0024, "Cord")
    rod("Suspension", (0, 0, .136), (0, 0, suspension - z), .004, "Cord", body)
    for i in range(17):
        a = i * math.tau / 17
        rod("Red silk", (0, 0, -.145), (.019 * math.cos(a), .019 * math.sin(a), -.279 + .013 * math.sin(3 * a)),
            .0018, "Cord", body)
    return body


def seal(root, name, xyz, rotation):
    """Three small red-ink paper charms. The marks are ornamental brush strokes."""
    slip = empty(name, xyz, root)
    slip.rotation_euler = rotation
    box("Paper strip", (0, 0, 0), (.075, .002, .202), "Paper seal", .0007, slip)
    lines = [[(-3, 6), (-1, 8), (0, 6), (1, 8), (3, 6)], [(-2, 5), (2, 5), (-1, 1), (2, 2), (0, -2), (-2, -1)],
             [(0, 7), (0, -6), (-1, -8)], [(-2, -4), (1, -3), (2, -7)], [(-2, -7), (1, -5), (2, -6)]]
    for line in lines:
        tube("Red ink", [(u * .008, -.0016, v * .009) for u, v in line], .0014, "Cinnabar", slip, 5)
