"""Fixtures, linings and furniture in the rented room, in metres, Blender Z up."""

import math
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from surface_image import chart, glaze
from wanqing_lacquer import enamel, timber, willow_print
from workshop import box, ellipsoid, empty, lathe, material, mesh, rod, tube

LEVEL = .785
FRONT = -.024
DEPTH = 1.042
WIDTH = 2.748
SILL = .906
PANE = 1.437
DIVIDER = .062
PANES = ((-1.372, DIVIDER - .046), (DIVIDER + .046, 1.137))
LIGHT = (.793, .627)


def palette():
    for label, fields in (("Oiled cedar", timber()), ("Old ivory", enamel()),
                          ("Blue leaves", willow_print(cup=True)), ("Bamboo jacquard", willow_print())):
        rgb, roughness, bump = fields
        glaze(label, rgb, roughness, height=bump, metal=.074 if label == "Old ivory" else 0)
    material("Aged copper", (.176, .108, .058), .431, .74)
    material("Resin gasket", (.012, .013, .011), .742)
    material("Leather brown", (.046, .032, .024), .519)
    material("Tarnished edge", (.273, .197, .116), .398, .48)
    material("Blue enamel", (.029, .065, .088), .208, .22)
    material("Flax seam", (.197, .155, .096), .834)


def board(name, loc, size, radius, parent, *, seed=0, vertical=False, wood="Oiled cedar", top=False):
    """Map joinery in metre coordinates. Keep the five desk planks registered in one unwound veneer."""
    obj = box(name, loc, size, wood, radius, parent)
    data = obj.data
    uv = data.uv_layers.new(name="Fibres")
    for face in data.polygons:
        side = max(range(3), key=lambda axis: abs(face.normal[axis]))
        for loop in face.loop_indices:
            x, y, z = data.vertices[data.loops[loop].vertex_index].co
            if top and side == 2:
                strand, cross = x / WIDTH + .5, (loc[1] + y - FRONT) / DEPTH
            else:
                a, b = [(y, z), (x, z), (x, y)][side]
                if vertical:
                    a, b = b, a
                strand = .5 + a / 1.7 + .317 * seed
                cross = .5 + b / .85 + .213 * seed
            uv.data[loop].uv = (strand, cross)
    return obj


def handle(parent, centre, span=.142):
    x, y, z = centre
    for sign in (-1, 1):
        a = x + sign * span / 2
        mounting = lathe("Escutcheon", (a, y, z), [(.016, 0), (.017, .003), (.015, .004),
                                                   (.012, .005), (.007, .005), (.0065, .012)], "Aged copper", parent, 32)
        mounting.rotation_euler.x = math.pi / 2
        ellipsoid("Pivot", (a, y - .013, z), (.007, .007, .007), "Tarnished edge", parent, 16, 10)
    bail = []
    for i in range(37):
        t = math.pi * i / 36
        bail.append((x - span / 2 * math.cos(t), y - .014 - .01 * math.sin(t), z - .025 * math.sin(t)))
    tube("Hanging brass bail", bail, .0033, "Tarnished edge", parent, 10, guide=(0, 1, 0))


def desk():
    root = empty("WritingDesk")
    box("Joint shadow", (0, FRONT + DEPTH / 2, LEVEL - .031), (WIDTH - .013, DEPTH - .019, .024), "Resin gasket", .004, root)
    for i in range(5):
        y = FRONT + (i + .5) * DEPTH / 5
        board(f"Bookmatched plank {i}", (0, y, LEVEL - .022), (WIDTH, DEPTH / 5 - .00048, .044),
              .0022, root, seed=i + 2, top=True)
    for s in (-1, 1):
        x = s * (WIDTH / 2 - .098)
        for y in (FRONT + .081, FRONT + DEPTH - .095):
            board("Desk stile", (x, y, .371), (.092, .096, .742), .005, root, seed=x + y, vertical=True)
        board("Side apron", (x, FRONT + DEPTH / 2, .658), (.045, DEPTH - .19, .151), .003, root, seed=x)
    board("Front rail", (0, FRONT + .076, .647), (WIDTH - .16, .071, .181), .003, root)
    for i, x in enumerate((-.818, 0, .818)):
        board("Drawer face", (x, FRONT + .032, .655), (.799, .028, .142), .0034, root, seed=i + .27)
        for z in (.591, .718):
            board("Ogee moulding", (x, FRONT + .018, z), (.766, .004, .005), .0018, root, seed=10 - i)
        handle(root, (x, FRONT + .018, .664))
    return root


def hanging(side, root):
    """Folds diverge below the sewn band. Arc length keeps the print consistent around each bend."""
    rows, cols = 44, 120
    verts, coords, faces = [], [], []
    for j in range(rows + 1):
        v = j / rows
        z = .927 + 1.918 * v
        pinch = math.exp(-((v - .438) / .298) ** 2)
        width = .568 - .211 * pinch - .125 * v
        distance = 0.
        for i in range(cols + 1):
            u = i / cols
            phase = math.tau * (6.12 * u + .208 * v + .053 * math.cos(24 * u - 5 * v))
            off = math.sin(phase) + .24 * math.sin(2 * phase + .5)
            x = (-1.651 if side < 0 else 1.421) - side * u * width
            y = 1.168 - (.048 - .016 * pinch) * off + .031 * v + .048 * math.sin(math.pi * v)
            h = z + .012 * (1 - v) * math.cos(phase) - .018 * u
            if i:
                distance += math.dist(verts[-1], (x, y, h))
            verts.append((x, y, h))
            coords.append((distance / .948, z / .968))
            if i and j:
                k = j * (cols + 1) + i
                face = (k - cols - 2, k - cols - 1, k, k - 1)
                faces.append(face if side < 0 else face[::-1])
    curtain = mesh("Lined cotton curtain", verts, faces, "Bamboo jacquard", root, smooth=True)
    chart(curtain, coords, "Woven")
    solid = curtain.modifiers.new("Lining", "SOLIDIFY")
    solid.thickness = .0019
    tube("Bound curtain hem", verts[:cols + 1], .0029, "Flax seam", root, 8)
    tube("Facing seam", verts[cols::cols + 1], .0022, "Flax seam", root, 8)


def flat():
    root = empty("RentalArchitecture")
    board("Floor", (0, 0, -.08), (5.6, 5, .16), .009, root)
    box("Left wall", (-2.15, .25, 1.53), (.14, 4.7, 3.06), "Plaster", .012, root)
    box("Right wall", (2.14, .25, 1.53), (.14, 4.7, 3.06), "Plaster", .012, root)
    for x, w in ((-1.80, .76), (1.67, 1.02)):
        box("Window reveal", (x, 1.47, 1.52), (w, .19, 3.04), "Plaster", .012, root)
    box("Knee wall", (-.12, 1.47, .433), (2.678, .19, .866), "Plaster", .009, root)
    box("Lintel", (-.12, 1.47, 2.92), (2.7, .2, .24), "Plaster", .014, root)
    board("Painted sill", (-.1, 1.371, SILL - .024), (2.79, .301, .048), .005, root, wood="Old ivory")
    for i, x in enumerate((-1.414, DIVIDER, 1.179)):
        board("Window jamb", (x, 1.411, 1.857), (.073, .142, 1.902), .0036, root,
              seed=i + 1, wood="Old ivory", vertical=True)
        board("Tapered fillet", (x, 1.334, 1.862), (.054, .017, 1.903), .0025, root, seed=i + 2, vertical=True)
        for sign in (-1, 1):
            board("Stop bead", (x + sign * .039, 1.422, 1.874), (.012, .034, 1.923), .0027, root,
                  wood="Old ivory", seed=2 - i, vertical=True)
    for z in (SILL + .027, 2.313, 2.78):
        board("Cross rail", (-.11, 1.416, z), (2.637, .146, .049), .0028, root, seed=z)
        board("Sash lip", (-.11, 1.33, z), (2.635, .025, .012), .0022, root, wood="Old ivory", seed=z)
    for z in (1.112, 1.641):
        box("Latch keeper", (DIVIDER + .022, 1.32, z), (.031, .015, .064), "Aged copper", .003, root)
        rod("Swivel", (DIVIDER + .022, 1.321, z), (DIVIDER + .022, 1.308, z), .009, "Bronze", root)
        tongue = box("Latch", (DIVIDER + .036, 1.307, z - .023), (.009, .006, .058), "Bronze", .002, root)
        tongue.rotation_euler.y = -.51
    for sign in (-1, 1):
        hanging(sign, root)
    desk()
    return root


def contact_shadows():
    """Short-range occlusion for the game. Align each receiver to the actual object after placement."""
    from wanqing_contacts import footprint, receiver, vignette

    with TemporaryDirectory(prefix="desk-") as folder:
        vignette(Path(folder))
    root = empty("DeskContacts")
    bpy.context.view_layer.update()
    stage = bpy.context.scene
    plane = LEVEL + .00032

    def aligned(name, width, depth, feather, *, height=plane):
        pose = stage.objects[name].matrix_world
        x, y, _ = pose.translation
        shade = footprint(root, (x, y, height), (width, depth), feather)
        shade.rotation_euler.z = pose.to_euler().z
        return shade

    aligned("Remote", .052, .158, .015)
    aligned("Tablets beside the clinic slip", .084, .050, .007)
    # These sheets are only 0.22 mm thick. Keep contact ink beneath the lower leaf.
    aligned("ClinicSlip", .215, .151, .012, height=LEVEL + .00009)
    aligned("Medical record", .215, .151, .007, height=LEVEL + .00009)
    aligned("Small cabinet", .698, .485, .076)
    phone = aligned("PhoneRest", .163, .077, .019)
    phone.name = "PhoneContact"
    for name, width, length in (("EnamelMug", .095, .086), ("Iron base", .186, .188), ("PothosPot", .107, .107)):
        x, y, _ = stage.objects[name].matrix_world.translation
        receiver(root, (x, y, plane), (width, length))
    return root
