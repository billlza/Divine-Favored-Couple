"""The dawn landing. Keep the inside warm and dry on the near side of the raised sill."""

import math
import random

from surface_image import glaze
from wanqing_landing_maps import green_paint, terrazzo
from wanqing_room import board
from workshop import MAT, box, ellipsoid, empty, lathe, material, mesh, rod, tube

LIP = .078
STEP = .534
RAISE = .166
TREAD = .275
RAIL = .153


def finishes():
    for key, make in (("Wet terrazzo", terrazzo), ("Hall paint", green_paint)):
        rgb, roughness, relief = make()
        glaze(key, rgb, roughness, height=relief)
    MAT["Wet terrazzo"]["uv_meters"] = .648
    material("Step edge", (.15, .14, .13), .466, .198)
    material("Cast rail", (.061, .083, .079), .388, .626)
    material("Blackened hardware", (.097, .073, .042), .531, .708)
    material("Polished brass", (.308, .18, .084), .38, .656)
    material("Worn door seal", (.019, .015, .014), .804)
    material("Flaked enamel", (.222, .153, .091), .837)
    material("Rain remnant", (.084, .109, .126), .121, .345)


def landing_floor():
    root = empty("Terrazzo landing")
    # The visible landing and the back wall share a full-depth slab, including under the risers.
    box("Terrazzo sill", (0, (LIP + 2.864) / 2, -.085), (3.1, 2.864 - LIP, .17), "Wet terrazzo", .004, root)
    box("Inner floor", (0, -.964, -.087), (3.1, 1.928, .157), "Timber", .003, root)
    box("Door saddle", (0, .036, -.025), (2.81, .088, .065), "Walnut", .003, root)
    for y in (.012, .047, .067):
        box("Sill moulding", (0, y, .0071), (2.81, .008, .0044), "Step edge", .0018, root)
        for x in (-.077, .227, .531):
            ellipsoid("Sill rivet", (x, y, .0092), (.0024, .0024, .00032), "Blackened hardware", root, 12, 6)
    box("Steel weather strip", (0, .078, -.009), (2.81, .006, .028), "Blackened hardware", .0015, root)
    for sign in (-1, 1):
        box("Stairwell return", (sign * 1.42, 1.21, 1.56), (.156, 3.28, 3.13), "Plaster", .013, root)
        box("Skirting", (sign * 1.344, 1.21, .072), (.034, 3.28, .144), "Wet terrazzo", .004, root)
    box("Back wall", (0, 2.739, 1.524), (2.825, .192, 3.062), "Plaster", .006, root)
    box("Back skirting", (0, 2.635, .068), (2.731, .026, .14), "Wet terrazzo", .002, root)
    box("Mailroom door", (-.651, 2.598, 1.051), (.869, .111, 2.10), "Walnut", .005, root)
    return root


def door():
    root = empty("OpenDoor", (-.107, .077, .011))
    root.rotation_euler.z = .613
    board("Weathered door", (-.397, 0, 1.028), (.794, .052, 2.056), .005, root, seed=1.61, vertical=True, wood="Hall paint")
    box("Rubber sweep", (-.398, 0, -.001), (.782, .023, .004), "Worn door seal", .001, root)
    board("Bottom rail", (-.403, -.031, .073), (.753, .022, .139), .003, root, seed=2.79, wood="Hall paint")
    for x in (-.74, -.051):
        board("Framed upright", (x, -.031, 1.092), (.081, .023, 1.891), .003, root,
              seed=x * 4, vertical=True, wood="Hall paint")
    board("Exterior bead", (-.008, -.019, 1.028), (.013, .035, 2.052), .002,
          root, seed=3.11, vertical=True, wood="Hall paint")
    box("Door shoe", (-.398, -.044, .018), (.76, .007, .027), "Blackened hardware", .0019, root)
    for x in (-.049, -.183, -.357, -.567, -.731):
        ellipsoid("Door shoe tack", (x, -.0473, .017), (.0035, .0014, .0035), "Polished brass", root, 16, 9)
    for z in (.112, .321, 1.847):
        box("Edge strap", (-.019, -.044, z), (.037, .005, .056), "Blackened hardware", .0015, root)
        box("Returned edge", (.001, -.01, z), (.005, .052, .055), "Blackened hardware", .0017, root)
        for h in (-.017, .017):
            ellipsoid("Brass boss", (-.026, -.047, z + h), (.0041, .0015, .0041), "Polished brass", root, 14, 8)
            ellipsoid("Returned rivet", (.0039, -.009, z + h), (.0018, .0038, .0038), "Polished brass", root, 14, 8)
    # Small knocks along the exposed arris, kept in one editable mesh.
    rng = random.Random(3734)
    points, faces = [], []
    for i in range(147):
        x = -rng.uniform(.0031, .0104)
        z = .009 + (i + rng.uniform(.124, .872)) * .00418
        w, h = rng.uniform(.00034, .0016), rng.uniform(.00036, .00094)
        k = len(points)
        points.extend(((x, -.0366, z - h), (x + w, -.0366, z), (x, -.0366, z + .436 * h), (x - w, -.0366, z + .18 * h)))
        faces.append((k, k + 1, k + 2, k + 3))
    mesh("Nicks on edge", points, faces, "Flaked enamel", root)
    box("Brass escutcheon", (-.07, -.046, .924), (.085, .012, .251), "Blackened hardware", .005, root)
    rod("Handle hub", (-.07, -.051, .973), (-.07, -.104, .973), .016, "Polished brass", root)
    box("Round-edged lever", (-.118, -.105, .973), (.137, .023, .021), "Polished brass", .008, root)
    return root


def stairs():
    root = empty("Stair to landing")
    for i in range(8):
        z = RAISE * (i + 1)
        front = STEP + i * TREAD
        centre = front + TREAD / 2
        step = box("Stair tread", (.693, centre, z - .024), (1.16, TREAD + .031, .048), "Wet terrazzo", .0042, root)
        for corner in step.data.uv_layers.active.data:
            corner.uv.x += i * .271
            corner.uv.y += i * .584
        box("Stair riser", (.693, centre + .022, z / 2 - .023), (1.122, TREAD + .003, z - .046), "Wet terrazzo", .0026, root)
        for j in range(3):
            box("Tread groove", (.71, front + .012 + .012 * j, z), (1.078, .0031, .0008), "Step edge", .0003, root)
        for off in (.072, .209):
            y = front + off
            high = 1.002 + (y - STEP) / TREAD * RAISE
            box("Iron baluster", (RAIL, y, (high + z) / 2), (.018, .018, high - z), "Cast rail", .002, root)
            lathe("Rail collar", (RAIL, y, z), [(.023, 0), (.022, .009), (.016, .013),
                                                (.013, .019), (.013, .022)], "Cast rail", root, 20)
    first = (RAIL, STEP - .087, 0)
    box("Iron newel", (first[0], first[1], .487), (.03, .03, .974), "Cast rail", .0031, root)
    lathe("Newel shoe", first, [(.039, 0), (.039, .009), (.032, .016), (.023, .02),
                                (.022, .037)], "Blackened hardware", root, 36)
    for angle in (0, math.pi * .5, math.pi, math.pi * 1.5):
        x, y = first[0] + .029 * math.cos(angle), first[1] + .029 * math.sin(angle)
        lathe("Anchor bolt", (x, y, .015), [(.004, 0), (.004, .005), (.0002, .005)], "Polished brass", root, 6)
    tube("Banister", [(RAIL, STEP - .126, .952), (RAIL, STEP - .077, .956), (RAIL, STEP, 1.002),
                      (RAIL, STEP + 8 * TREAD, 1.002 + 8 * RAISE)], .036, "Walnut", root, 18, guide=(1, 0, 0))
    return root


def landing():
    finishes()
    landing_floor()
    stairs()
    door()
