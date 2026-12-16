"""Wanqing, chapters 1–3. Each state is a complete room, attached to its own USD transform."""

import math
import random

import bpy
import wanqing_daub
import wanqing_mat
import wanqing_rubble
import wanqing_seepage
import wanqing_wattle
from mathutils import Vector
from stage_props import earthen_hearth
from wanqing_layout import BED_CLEARANCE
from wanqing_textiles import bolster
from workshop import (
    Blocks,
    box,
    ellipsoid,
    empty,
    lathe,
    material,
    mesh,
    rod,
    tube,
)

ROOM = (-2.04, 2.13, 1.62)
BED = (.624, .97)
MAT_LEVEL = .042
# From the underside of the wooden frame to the top of the tick.
BED_LEVEL = BED_CLEARANCE + .124 + .054


def finishes():
    material("Rain soil", (.05, .04, .03), .91, texture="brown_mud_leaves_01_diff_2k.jpg")
    material("Granite", (.31, .32, .29), .83, texture="granite_wall_diff_2k.jpg")
    material("Linen weave", (.56, .48, .36), .95, texture="hessian_380_diff_1k.jpg")
    material("Cedar joinery", (.274, .115, .052), .58)
    material("Lattice wash", (.485, .531, .457), .92, emission=.29)
    material("Rush fibre", (.211, .138, .055), .91)
    material("Waterlogged reed", (.13, .079, .036), .54)
    material("Torn earthen edge", (.21, .144, .096), .99)
    material("Wet clay", (.059, .048, .034), .74)
    material("Unbleached silk", (.836, .827, .724), .58)
    material("Willow silk", (.375, .596, .601), .52)
    material("Quilt trim", (.096, .208, .211), .83)
    material("Blanket indigo", (.037, .088, .102), .81)
    material("Lantern paper", (.93, .443, .128), .58, emission=1.42)
    material("Paper seal", (.874, .591, .217), .82)
    material("Cinnabar", (.43, .051, .018), .74)
    material("Rainwater", (.063, .093, .097), .14, .16)


def timbers(root, damaged):
    left, right, rear = ROOM
    for x in (left + .113, -.48, right - .12):
        label = "Split post" if damaged else "Pillar"
        if damaged:
            rod(label, (x, rear - .12, -.023), (x + .042, rear - .17, 2.64), .089, "Bark", root)
        else:
            box(label, (x, rear - .141, 1.32), (.142, .177, 2.64), "Timber", .009, root)
            box("Plinth", (x, rear - .141, .082), (.225, .253, .165), "Stone", .013, root)
            for z in (.17, 2.24):
                box("Post collar", (x, rear - .141, z), (.184, .22, .057), "Walnut", .006, root)
    for x in (-1.98, -1.18, -.39, .41, 1.19, 2.04):
        for side in (-1, 1):
            rod("Rafter", (x, side * 1.81, 2.48), (x, .025, 3.13), .064, "Bark", root)
    for j in range(13):
        y = -1.63 + j * .27
        if damaged and j == 9:
            continue
        board = box("Roof board", (0, y, 3.10 - abs(y) * .33), (4.78, .289, .055), "Timber", .007, root)
        board.rotation_euler.x = .31 if y < 0 else -.31


def damaged_wall(root, rng):
    """Two irregular openings run right through the wattle and daub, with exposed reed laths behind."""
    wanqing_daub.wall(root)
    wanqing_wattle.weave(root)
    box("West daub", (-2.08, .09, 1.3), (.168, 4.1, 2.62), "Plaster", .026, root)
    # Start the loose fibres inside the two boards beside the opening in the roof.
    for i in range(85):
        x = -1.45 + i * .026 + rng.uniform(-.004, .004)
        y = rng.uniform(.964, 1.164) if i % 2 else rng.uniform(1.236, 1.323)
        start = (x, y, 3.10 - y * .33)
        tip = (x + rng.uniform(-.004, .004), y - rng.uniform(.043, .16), rng.uniform(2.029, 2.564))
        tube("Stray thatch", [start, tip], [.004, .00141], "Rush fibre", root, 7)


def roof_leak(root):
    """The drop falls through the missing board into a clear patch between the clods of daub."""
    x, y = wanqing_seepage.DROP
    empty("Drip", (x, y, 2.64), root)
    tube("Leaking thatch", [(x - .047, y + .219, 2.72), (x - .029, y + .12, 2.774), (x, y, 2.64)],
         [.007, .006, .002], "Waterlogged reed", root, 7)


def damaged():
    root = empty("Leaking")
    rng = random.Random(61)
    timbers(root, True)
    wanqing_seepage.ground(root)
    damaged_wall(root, rng)
    eastern_return(root, damaged=True)
    wanqing_mat.weave(root, BED, MAT_LEVEL)
    wanqing_rubble.shatter(root)
    roof_leak(root)
    return root


def stonework(root):
    rng = random.Random(811)
    # Stop both floors at the outside of the return, before the rain pail.
    width = 2 * wanqing_seepage.HALF_WIDTH
    for j in range(18):
        box("Floor plank", (0, -2.17 + j * .253, -.004 + rng.uniform(-.001, .001)), (width, .248, .044), "Timber", .003, root)
    box("West stone wall", (-2.08, .17, 1.304), (.175, 4.46, 2.60), "Granite", .018, root)
    # Staggered stone reveals and deep timber jambs, leaving a full opening for the bamboo window.
    for row in range(15):
        z = .09 + row * .18
        spans = [(-2.05, -1.758), (.52, 2.132)] if 6 <= row < 12 else [(-2.05, 2.132)]
        for left, right in spans:
            x = left
            while x < right - .001:
                width = min(right - x, rng.uniform(.32, .67))
                if right - x - width < .16:
                    width = right - x
                o = box("Split granite", (x + .5 * width, 1.655 + rng.uniform(-.007, .007), z),
                        (width - .002, .196, .178), "Granite", .006, root)
                for uv in o.data.uv_layers.active.uv:
                    uv.vector += Vector((x / 1.45, z / 1.45))
                x += width
    for z in (1.088, 2.149):
        box("Window beam", (-.614, 1.50, z), (2.46, .25, .079), "Timber", .008, root)
    for x in (-1.753, -.611, .523):
        box("Window pillar", (x, 1.503, 1.615), (.088, .19, 1.12), "Timber", .008, root)
    for x in (-1.185, -.048):
        box("Oiled window paper", (x, 1.61, 1.617), (1.08, .014, .982), "Lattice wash", .003, root)
        for j in range(8):
            off = -.497 + j * .142
            box("Bamboo batten", (x + off, 1.525, 1.617), (.017, .032, .975), "Cedar joinery", .003, root)
        for z in (1.17, 1.301, 1.933, 2.058):
            box("Sash rail", (x, 1.503, z), (1.041, .042, .02), "Walnut", .003, root)
        for j in range(7):
            cx = x - .426 + j * .142
            for z, d in ((1.17, 1.0), (2.058, -1.0)):
                for sign in (-1, 1):
                    rod("Bamboo key", (cx, 1.513, z), (cx + sign * .071, 1.513, z + d * .09), .006, "Cedar joinery", root)
    eastern_return(root, damaged=False)


def eastern_return(root, *, damaged):
    """Close the two views past the door, leaving the exterior wash basin and forest path clear."""
    jambs = (-.981, .219)
    spans = ((-2.052, jambs[0]), (jambs[1], 1.556))
    timber = "Bark" if damaged else "Timber"
    for y in jambs:
        box("East jamb", (2.029, y, 1.123), (.168, .103, 2.246), timber, .009, root)
    box("East header", (2.048, -.381, 2.246), (.192, 1.495, .121), timber, .008, root)
    box("East threshold", (2.061, -.381, .035), (.229, 1.132, .064), timber, .008, root)
    if damaged:
        for start, end in spans:
            box("Old daub return", (2.078, (start + end) / 2, 1.305),
                (.166, end - start, 2.63), "Plaster", .016, root)
        for i in range(8):
            slat = box("Swollen door plank", (2.06, -.861 + i * .137, 1.118),
                       (.051, .131, 2.119 - .058 * math.sin(i * 3)), "Timber", .004, root)
            slat.rotation_euler.y = .011 * math.cos(i * 5)
        for z in (.512, 1.753):
            box("Old batten", (2.011, -.381, z), (.067, 1.086, .071), "Bark", .008, root)
        return

    # The courses share a continuous metre UV projection and a single draw.
    rng = random.Random(884)
    stone = Blocks()
    for i in range(15):
        course = spans if i < 13 else ((-2.052, 1.556),)
        for start, end in course:
            along = start
            while along < end:
                stop = min(end, along + rng.uniform(.34, .61))
                if end - stop < .18:
                    stop = end
                stone.brick((2.085 + rng.uniform(-.006, .006), (along + stop) * .5, .09 + i * .18),
                            (.181, stop - along - .002, .178), "Granite")
                along = stop
    stone.build(root, prefix="East return ", bevel=.006)
    # A recessed mortar bed also closes the joints above the lintel.
    for start, end in spans:
        box("Bedding mortar", (2.096, (start + end) * .5, 1.349), (.129, end - start, 2.698), "Stone", .002, root)
    box("Wedge course", (2.097, -.381, 2.497), (.13, 1.204, .402), "Stone", .002, root)
    box("Door", (2.068, -.381, 1.095), (.068, 1.097, 2.19), "Timber", .007, root)
    for i in range(7):
        board = box("Door facing", (2.028, -.849 + .156 * i, 1.125), (.017, .153, 2.118), "Timber", .003, root)
        for uv in board.data.uv_layers.active.uv:
            uv.vector += Vector((i * .193, i * .271))
    for z in (.153, 1.055, 2.027):
        box("Door bar", (2.021, -.383, z), (.082, 1.08, .057), "Walnut", .008, root)
        for y in (-.842, -.381, .081):
            ellipsoid("Peg end", (1.981, y, z), (.005, .011, .011), "Cedar joinery", root, 10, 6)
    box("Seal backing", (1.999, -.382, 1.622), (.049, .116, .251), "Walnut", .004, root)
    box("Pull plate", (2.013, -.734, 1.268), (.022, .077, .145), "Ink", .006, root)
    rod("Pull keeper", (1.974, -.734, 1.291), (2.018, -.734, 1.291), .013, "Bronze", root)
    arc = [(1.986, -.734 + .041 * math.cos(a), 1.237 + .041 * math.sin(a)) for a in (i * math.tau / 40 for i in range(41))]
    tube("Bronze pull", arc, .006, "Bronze", root, 10)


def bed(root):
    x, y = BED
    base = empty("WoodenBed", (x, y, BED_CLEARANCE - .334), root)
    height = BED_CLEARANCE + .072
    box("Bedstead", (0, 0, .396), (1.944, .94, .124), "Timber", .012, base)
    for side in (-1, 1):
        for sign in (-1, 1):
            box("Mortised foot", (x + .896 * sign, y + .407 * side, height / 2), (.09, .089, height), "Walnut", .008, root)
            box("Foot base", (x + .896 * sign, y + .407 * side, .055), (.122, .114, .079), "Timber", .006, root)
        box("Endboard", (.948 * side, .017, .579), (.055, .89, .334), "Timber", .008, base)
    box("Bed tick", (0, 0, .473), (1.84, .901, .078), "Linen weave", .032, base)
    bolster(base)
    rows, columns = 42, 61
    verts, faces = [], []
    for j in range(rows):
        for i in range(columns):
            u, v = i / (columns - 1), j / (rows - 1)
            h = .561 + .037 * math.sin(u * 4 + .4) ** 2 + .014 * math.sin(u * 18 + 6 * v) + .007 * math.cos(39 * u - 9 * v)
            h -= .236 * (1 - v) ** 6
            verts.append((-.923 + u * .528, -.542 + v * .947 + .013 * math.sin(u * 13), h))
            if i and j:
                k = j * columns + i
                faces.append((k - columns - 1, k - columns, k, k - 1))
    quilt = mesh("Quilt folds", verts, faces, "Quilt trim", base, smooth=True)
    quilt.modifiers.new("Loft", "SOLIDIFY").thickness = .041
    for i in (2, 4, 55, 57):
        tube("Quilt piping", [verts[j * columns + i] for j in range(rows)], .0023, "Paper", base, 6)


def spent_branch(origin, roll, length):
    x, y, z = origin

    def point(u, height):
        return x + u * length * math.cos(roll), y + u * length * math.sin(roll), z + height + u * .008

    tube("Spent branch", [point(-1, 0), point(.42, .004), point(1, 0)], [.014, .021, .017], "Charred wood", n=8)
    tube("Burning crack", [point(-.85, .016), point(-.18, .02), point(.12, .023), point(.61, .022)],
         [.0005, .003, .0017, .0002], "Coal seam", n=6)


def stove(root):
    before = set(bpy.context.scene.objects)
    earthen_hearth()
    material("Blackened iron", (.049, .039, .031), .53, .52)
    material("Charred wood", (.028, .017, .014), .93)
    material("Cinder", (.285, .043, .008), .62, emission=.76)
    material("Coal seam", (.93, .174, .021), .57, emission=1.57)
    base = (-1.06, 1.04, .47)
    lathe("Brazier", base, [(.111, 0), (.118, .012), (.116, .024), (.139, .029), (.157, .067),
                            (.171, .128), (.179, .134), (.176, .144), (.162, .149), (.155, .133), (.130, .059), (.001, .053)],
          "Blackened iron", n=72)
    for radius, z in ((.175, .135), (.159, .071), (.167, .105)):
        lathe("Brazier rim", base, [(radius, z), (radius + .003, z + .004), (radius, z + .007)], "Bronze", n=72)
    for side in (-1, 1):
        handle = [(-1.06 + side * (.155 + .063 * math.sin(math.pi * i / 14)), .994 + .092 * i / 14, .573) for i in range(15)]
        tube("Cast loop", handle, .009, "Blackened iron", n=9)
    lathe("Soot kettle", (-1.48, 1.04, .47),
          [(.06, 0), (.112, .043), (.121, .116), (.087, .164), (.05, .175)], "Blackened iron")
    rng = random.Random(24)
    for i in range(57):
        t = i * 2.39996
        r = .128 * math.sqrt((i + .5) / 57)
        z = .572 + .036 * (1 - (r / .128) ** 2) + rng.uniform(-.009, .009)
        ember = ellipsoid("Clinker", (-1.06 + r * math.cos(t), 1.04 + r * math.sin(t), z),
                          (.026, .019, .022), rng.choice(("Cinder", "Coal seam", "Charred wood")), segments=9, rings=5)
        for v in ember.data.vertices:
            v.co *= rng.uniform(.81, 1.1)
        ember.rotation_euler.z = t + rng.random()
    for i in range(5):
        roll = rng.uniform(-.65, .65)
        x, y, z = -1.06 + .053 * math.cos(2.45 + 1.3 * i), 1.04 + .054 * math.sin(1.3 * i), .606 + .006 * i
        length = .076 + .009 * math.sin(2 * i)
        spent_branch((x, y, z), roll, length)
    for obj in set(bpy.context.scene.objects) - before:
        if not obj.parent:
            obj.parent = root
