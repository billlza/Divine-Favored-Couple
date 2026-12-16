"""The hand-sized parcel at five in the morning, and the same sheet opened on the landing."""

import math
from pathlib import Path

import bpy
from surface_image import chart, glaze
from wanqing_landing_maps import paper
from wanqing_thread import braid
from workshop import MAT, box, empty, material, mesh, metric_uv, textmesh, tube

ORIGIN = (.051, .207, 0)
HEMP = ("Straw twine", "Honey twine", "Pale twine")
HALF_WIDTH, HALF_DEPTH, HEIGHT = .072, .056, .053
PAPER_PLANE = .00053


def stationery():
    colour, roughness, bump = paper()
    glaze("Crinkled kraft", colour, roughness, height=bump)
    MAT["Crinkled kraft"]["uv_meters"] = .172
    for name, tone in zip(HEMP, ((.267, .155, .076), (.342, .225, .119), (.436, .336, .195)), strict=True):
        material(name, tone, .873)
    material("Parcel label", (.644, .529, .388), .889)
    material("Kai brush", (.046, .033, .024), .831)


def kai():
    """macOS provides Kaiti as a supplemental font. Only the triangulated inscription is distributed."""
    usual = Path("/System/Library/Fonts/Supplemental/Kaiti.ttc")
    if usual.is_file():
        return usual
    candidates = sorted(Path("/System/Library/AssetsV2").glob("com_apple_MobileAsset_Font*/*/AssetData/Kaiti.ttc"))
    if len(candidates) != 1:
        raise FileNotFoundError("Expected one copy of Kaiti SC in Font Book for the parcel label")
    return candidates[0]


def crimp(parent):
    """Press folds into the actual paper shell. Keep the label, underside and two load paths level."""
    parcel = box("Parcel on sill", (0, 0, .02781), (2 * HALF_WIDTH, 2 * HALF_DEPTH, .05038),
                 "Crinkled kraft", .0046, parent)
    surface = parcel.modifiers.new("Edge folds", "SUBSURF")
    surface.subdivision_type = "SIMPLE"
    surface.levels = surface.render_levels = 4
    graph = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(parcel.evaluated_get(graph))
    parcel.modifiers.clear()
    parcel.data = baked
    # The cord can lie entirely between two rows of vertices. Pin the *faces* under each
    # binding as well, otherwise the corner of the neighbouring fold cuts through a ply.
    support = set()
    for face in baked.polygons:
        x, y, _ = zip(*(baked.vertices[i].co for i in face.vertices), strict=True)
        if (min(x) < .05741 and max(x) > .05459) or (min(y) < .02541 and max(y) > .02259):
            support.update(face.vertices)
    for vertex in baked.vertices:
        x, y, h = vertex.co
        if h < -.021 or vertex.index in support:
            continue
        if h > .02 and -.068 < x < .053 and -.03 < y < .007:
            continue
        corner = abs(x / HALF_WIDTH) ** 5 + abs(y / HALF_DEPTH) ** 6
        crease = math.sin(316 * x + 333 * y - 104 * h) * math.cos(112 * x - 172 * y + 56 * h)
        wrinkle = math.sin(153 * x + 117 * y + 118 * h + 1.38 * crease)
        strength = .000238 * (1 + .41 * corner) * (wrinkle + .79 * crease)
        vertex.co.y += strength * (y / HALF_DEPTH) ** 7
        vertex.co.x += strength * .42 * (x / HALF_WIDTH) ** 9
        vertex.co.z += strength * 1.17 * (h / .02519) ** 5
    baked.update()
    for face in baked.polygons:
        face.use_smooth = True
    return parcel


def folded_parcel(parent):
    """Creased kraft over cardboard, with a folded flap and a gusset at each end."""
    material("Kraft edge", (.223, .142, .087), .79)
    crimp(parent)
    for sign in (-1, 1):
        for end in (-1, 1):
            x = sign * (HALF_WIDTH + .00027)
            y = end * (HALF_DEPTH - .0038)
            vertices = [(x, y, .0051), (x, y, .0507), (x, end * .004, .026),
                        (x + sign * .00123, end * .032, .0265)]
            gusset = mesh("Tucked end gusset", vertices, [(0, 2, 3), (0, 3, 1), (1, 3, 2)], "Crinkled kraft", parent)
            metric_uv(gusset)
            for level in (.006, .05):
                tube("Crushed fold", [(x, y, level), (x + sign * .00044, y * .703, level * .764 + .006),
                                      (x + sign * .00051, .004 * end, .026)], .00047, "Kraft edge", parent, 7, guide=(1, 0, 0))
        edge = sign * .069
        panel = mesh("Turned paper lip", [(edge, .0541, .051), (sign * .061, .046, .0537),
                                          (sign * .045, .0511, .0536), (sign * .049, .055, .0498)],
                     [(0, 1, 2), (0, 2, 3)], "Crinkled kraft", parent)
        metric_uv(panel)
        panel.modifiers.new("Fold thickness", "SOLIDIFY").thickness = .00039
    box("Pasted paper seal", (-.006, -.011, HEIGHT + .00027), (.114, .023, .00054), "Parcel label", .00019, parent)
    label = textmesh("Parcel recipient", "〈李清然的小礼物〉- 陈前辈收", (-.006, -.011, HEIGHT + .00068),
                     .00795, "Kai brush", parent, printed=True, font=kai())
    if not label.data.vertices or max(abs(v.co.x) for v in label.data.vertices) > .056:
        raise ValueError("The small Kai inscription does not fit on its label")


def string(parent):
    for across in (True, False):
        extent = HALF_WIDTH if across else HALF_DEPTH
        top, low = .05427, .00133
        wrap = []
        for a, z, start in ((extent - .004, top - .005, 0), (-extent + .004, top - .005, .5),
                            (-extent + .004, low + .005, 1.), (extent - .004, low + .005, 1.5)):
            for i in range(10):
                angle = math.pi * (start + .5 * i / 9)
                t = a + .00598 * math.cos(angle)
                h = z + .005 * math.sin(angle)
                wrap.append((t, .024, h) if across else (.056, t, h))
        plies = braid("Binding", [*wrap, wrap[0]], .00127, HEMP, parent)
        # The weight compresses the two plies at the bottom crossing. Above the carton
        # the longitudinal string rises over the crosswise one instead.
        for strand in plies:
            for vertex in strand.data.vertices:
                p = vertex.co
                d = math.hypot(p.x - .056, p.y - .024)
                fraction = max(0., min(1., (.011 - d) / .0081))
                weight = fraction * fraction * (3 - 2 * fraction)
                if p.z < .004:
                    goal = .000676 if across else .001954
                    p.z += (goal + (p.z - low) * .455 - p.z) * weight
                if p.z > HEIGHT and not across:
                    p.z += .00262 * weight
            strand.data.update()
    knot = (.056, .024, .0578)
    for sign in (-1, 1):
        loop = []
        for j in range(49):
            t = math.tau * j / 48
            u = (1 - math.cos(t)) * .0091
            v = math.sin(t) * .00562
            loop.append((knot[0] + sign * (.701 * u - .712 * v + .00116), knot[1] + sign * (.712 * u + .701 * v + .00114),
                         knot[2] + .0021 * math.sin(t) + .22 * u))
        braid("Package bow", loop, .00125, HEMP, parent)
        braid("Snipped twine", [(.056 + .00131 * sign, .024, .0579), (.056 + .004 * sign, .018, .0563), (.056 + .012 * sign, .009, .0548),
                                (.056 + .016 * sign, -.001, .0552)], .00107, HEMP, parent)
    tube("Knot wrap", [(.056 + .0025 * math.cos(i * math.pi / 14), .022 + .000076 * i,
                        .0574 + .0027 * math.sin(i * math.pi / 14)) for i in range(56)],
         .0011, HEMP[1], parent, 10, guide=(0, 1, 0))


def wrapped():
    root = empty("Wrapped", ORIGIN)
    root.rotation_euler.z = .036
    folded_parcel(root)
    string(root)
    return root


def opened_wrapper(parent):
    """The thin central rectangle is flat under the gift. Turn up the four irregular outer margins."""
    nx, ny = 98, 80
    vertices, coords, faces = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x, y = u * 2 - 1, v * 2 - 1
            wave = math.sin(13 * x + 17 * y) + .38 * math.cos(39 * y - 16 * x) + .174 * math.sin(37 * x + 41 * y)
            rise = max(0, (abs(x) - .55) / .45, (abs(y) - .59) / .41)
            joint = abs(x + .034 * math.sin(11 * y)) - .643
            ridge = math.exp(-(joint / .042) ** 2) * y ** 2
            z = PAPER_PLANE + .007 * ridge
            z += rise ** 2 * (.0134 + .0066 * math.sin(8 * x - 5 * y) + .014 * (x * y) ** 2 + .0014 * wave)
            dx = .135 * x + (.00113 * wave - .009 * x) * rise * rise
            dy = .112 * y + (.00095 * wave - .009 * y) * rise * rise
            coords.append((u * 1.35, v * 1.12))
            k = len(vertices)
            vertices.append((dx, dy, z))
            if i and j:
                faces.append((k - nx - 2, k - nx - 1, k, k - 1))
    sheet = chart(mesh("Creased unwrapped paper", vertices, faces, "Crinkled kraft", parent, smooth=True), coords)
    sheet.modifiers.new("Paper edge", "SOLIDIFY").thickness = .000474
    return sheet
