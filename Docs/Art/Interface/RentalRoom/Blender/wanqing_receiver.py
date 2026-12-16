"""Old colour receiver. The curved face is the same physical hit target with or without a programme."""

import math

from handset import slab
from surface_image import chart
from wanqing_room import LEVEL, board, handle
from wanqing_sill import runner
from workshop import box, ellipsoid, empty, lathe, material, mesh, tube

TUBE_CENTRE = (-.046, .248)
STAND = .087
PAD = STAND + .00145
BODY = PAD + .018
WIDTH = .636
HEIGHT = .449


def bezel(tv):
    """Superellipse rings, evenly sampled in angle. Keep the curvature in the broadcast UVs."""
    count = 136
    rim = []
    for j in range(count):
        a = math.tau * j / count
        x, z = math.cos(a), math.sin(a)
        scale = (x ** 6 + z ** 6) ** (-1 / 6)
        rim.append((scale * x, scale * z))
    cx, cz = TUBE_CENTRE
    empty("BroadcastLight", (cx, -.302, cz), tv)
    verts = [(cx, -.251, cz)]
    faces, uv = [], [(.5, .5)]
    for ring in range(1, 25):
        for j, (dx, dz) in enumerate(rim):
            u, v = ring * dx / 24, ring * dz / 24
            verts.append((cx + .222 * u, -.251 + .021 * u * u + .013 * v * v, cz + .1665 * v))
            uv.append((.5 + .5 * u, .5 + .5 * v))
            a = 1 + (ring - 1) * count + j
            b = 1 + (ring - 1) * count + (j + 1) % count
            faces.append((0, a, b) if ring == 1 else (a - count, a, b, b - count))
    chart(mesh("SignalGlass", verts, faces, "TVGlass", tv, smooth=True), uv, "Broadcast")
    for name, finish, cross in (
        ("Face seal", "Resin gasket", ((0, 0), (.004, -.003), (.008, -.009), (.009, -.011))),
        ("Inner bezel", "Tuner black", ((.009, -.011), (.012, -.015), (.018, -.017), (.022, -.016))),
        ("Satin reveal", "Tarnished edge", ((.022, -.016), (.024, -.015), (.025, -.012))),
        ("Rear bezel", "Tuner black", ((.025, -.012), (.027, -.004), (.027, .034))),
    ):
        verts, faces = [], []
        for row, (rise, depth) in enumerate(cross):
            for j, (dx, dz) in enumerate(rim):
                y = -.251 + .021 * dx * dx + .013 * dz * dz + depth
                verts.append((cx + (.222 + rise) * dx, y, cz + (.1665 + rise) * dz))
                if row:
                    a = row * count + j
                    b = row * count + (j + 1) % count
                    faces.append((a - count, a, b, b - count))
        mesh(name, verts, faces, finish, tv, smooth=True)


def dial(tv, x, z, radius, angle):
    base = (x, -.213, z)
    plate = lathe("Tuning ring", base, [(radius * r, d) for r, d in
                                        ((1.21, 0), (1.23, .0024), (1.16, .0041), (.91, .0041), (.84, .002))],
                  "Tarnished edge", tv, 48)
    plate.rotation_euler.x = math.pi / 2
    spindle = lathe("Fluted tuner", base, [(radius * r, d) for r, d in
                                           ((.91, 0), (.935, .006), (.942, .021), (.865, .023), (.81, .023), (.8, .018))],
                    "Tuner black", tv, 120)
    for i, vertex in enumerate(spindle.data.vertices):
        if 120 <= i < 360 and i % 3 == 1:
            vertex.co.xy *= .912
    spindle.rotation_euler.x = math.pi / 2
    insert = lathe("Brushed dial cap", base, [(radius * r, d) for r, d in
                                              ((.809, .016), (.812, .0223), (.741, .0231), (.002, .0241))],
                   "Aged copper", tv, 56)
    insert.rotation_euler.x = math.pi / 2
    for j in range(14):
        a = (-.83 + 1.66 * j / 13) * math.pi
        point = (x + math.sin(a) * radius * 1.35, -.214, z + math.cos(a) * radius * 1.35)
        rule = box("Graduation", point, (.0011, .001, .0038 if j % 3 == 0 else .0018), "Ivory legend", parent=tv)
        rule.rotation_euler.y = a
    dot = (x + math.sin(angle) * radius * .56, -.237, z + math.cos(angle) * radius * .56)
    key = box("Dial index", dot, (.0018, .001, radius * .6), "Ivory legend", .00026, tv)
    key.rotation_euler.y = angle


def channel_strip(tv):
    box("Control panel", (.251, -.207, .239), (.089, .012, .39), "Radio housing", .004, tv)
    dial(tv, .251, .385, .028, -.883)
    dial(tv, .251, .301, .021, .75)
    box("Speaker cloth", (.251, -.214, .153), (.075, .005, .197), "Resin gasket", .002, tv)
    for i in range(33):
        box("Inclined grille", (.251, -.217, .061 + i * .00581), (.073, .008, .00284),
            "Tuner black", .00077, tv).rotation_euler.x = -.35
    box("Memory keys", (.124, -.207, .039), (.152, .014, .036), "Tuner black", .0025, tv)
    for i in range(6):
        box("Preset", (.071 + i * .0214, -.216, .039), (.015, .014, .009),
            "Aged copper" if i == 0 else "Tarnished edge", .0021, tv)
    ellipsoid("Mains telltale", (.018, -.211, .039), (.0048, .005, .0048), "Pilot lamp", tv, 20, 10)
    for i in range(5):
        height = .005 + .018 * (1 - abs(i - 2) / 3)
        box("Metal inlay", (-.158 + i * .005, -.211, .038), (.0034, .001, height), "Tarnished edge", .00039, tv)


def books(tv):
    """A few unmarked second-hand books with thin, overhanging boards."""
    for x, y, z, w, h, angle, finish in (
        (-.084, -.071, HEIGHT, .231, .029, -.106, "Leather brown"),
        (-.092, -.077, HEIGHT + .029, .195, .024, -.029, "Blue enamel"),
    ):
        book = empty("Second hand book", (x, y, z), tv)
        book.rotation_euler.z = angle
        for top in (.0015, h - .0015):
            box("Cloth cover", (0, 0, top), (w, .147, .003), finish, .0009, book)
        box("Fore edge", (0, -.001, h / 2), (w - .005, .141, h - .006), "Ivory legend", .0016, book)
        box("Spine", (-w / 2 + .001, 0, h / 2), (.007, .146, h), finish, .002, book)
        for j in range(6):
            box("Signature", (.001, -.0716, .005 + j * .0027), (w - .009, .00031, .00021), "Flax seam", parent=book)
        for sign in (-1, 1):
            box("Head band", (-w / 2 - .0024, .058 * sign, h / 2), (.0007, .003, h - .003), "Tarnished edge", parent=book)


def receiver():
    material("Tuner black", (.038, .034, .031), .316, .12)
    material("Radio housing", (.047, .029, .021), .483, .05)
    material("Ivory legend", (.449, .362, .237), .796)
    material("Pilot lamp", (.375, .032, .012), .27, emission=.92)
    mark = empty("Receiver", (-.91, .59, .79))
    mark.rotation_euler.z = .297
    stand = empty("TV stand", (0, 0, LEVEL - .79), mark)
    board("Small cabinet", (0, -.019, STAND / 2), (.698, .485, STAND), .0042, stand, seed=9)
    runner(stand, STAND)
    for side in (-1, 1):
        x = side * .168
        board("Accessory drawer", (x, -.264, STAND / 2), (.328, .015, .066), .0025, stand, seed=1.56 + side)
        handle(stand, (x, -.2715, .049), .098)
    for x in (-.235, .235):
        for y in (-.142, .135):
            lathe("Compliant foot", (x, y, PAD), [(.015, 0), (.017, .003), (.019, .017),
                                                  (.021, .019), (.019, .021)], "Resin gasket", stand, 24)

    tv = empty("Cathode ray tube", (0, 0, BODY), stand)
    board("Case veneer", (0, .002, HEIGHT / 2), (WIDTH, .399, HEIGHT), .022, tv, seed=.673)
    board("Lip veneer", (0, -.181, HEIGHT / 2), (WIDTH + .003, .052, HEIGHT - .001), .012, tv, seed=.667)
    box("Fascia", (0, -.206, HEIGHT / 2), (WIDTH - .029, .009, HEIGHT - .024), "Radio housing", .004, tv)
    bezel(tv)
    channel_strip(tv)
    for x in (-.294, .295):
        for z in (.029, .419):
            ellipsoid("Recessed screw", (x, -.2105, z), (.00355, .00175, .00355), "Nickel", tv, 14, 6)
            cross = box("Screw cut", (x, -.2123, z), (.0047, .00031, .00083), "Resin gasket", .0001, tv)
            cross.rotation_euler.y = x * 1.24 + z
    box("Rear cover", (0, .218, .226), (.51, .161, .365), "Tuner black", .046, tv)
    for sign in (-1, 1):
        for j in range(13):
            box("Side vent", (sign * .318, .055 + j * .009, .291), (.0018, .0045, .167), "Resin gasket", .00071, tv)
    books(tv)
    tube("TV mains", [(.103, .297, .175), (.147, .339, .076), (.226, .355, -.099),
                      (.271, .353, -.101), (.326, .348, -.101), (.344, .355, -.116), (.383, .384, -.557)],
         .0033, "Resin gasket", tv, guide=(0, 1, 0))


def remote():
    handset = empty("Remote", (.58, .283, LEVEL + .008))
    handset.rotation_euler.z = .396
    slab("Remote base", (0, 0, -.0028), (.052, .158), .0082, .0104, .0018, "Resin gasket", handset)
    slab("Remote case", (0, 0, .0041), (.053, .159), .0082, .0066, .0013, "Tuner black", handset)
    slab("Soft touch panel", (0, -.003, .0074), (.045, .134), .0062, .0007, .00022, "Rubber", handset)
    for i in range(3):
        for j in range(8):
            if 3 <= j <= 5:
                continue
            position = ((i - 1) * .013, -.059 + j * .0146, .0088)
            box("Remote channel", position, (.0094, .0067, .0037), "Ivory legend", .0017, handset)
    for r, z, finish in ((.016, .0081, "Tarnished edge"), (.0094, .0087, "Resin gasket"), (.0072, .0094, "Tuner black")):
        lathe("Navigation pad", (0, -.00098, z), [(r, -.00047), (r, .0021), (r * .866, .0026),
                                                  (.0004, .0026)], finish, handset, 28)
    box("Infrared lens", (0, .079, -.0001), (.028, .003, .006), "Ink", .0011, handset)
    for x, finish in ((-.014, "Pilot lamp"), (.014, "Ivory legend")):
        ellipsoid("Power key", (x, .062, .0084), (.00465, .00465, .0031), finish, handset, 24, 12)
