"""Timber-framed street houses, with recessed openings and individual stone courses."""

import math
import random

import numpy as np
import pingxi_kiln
from architecture import beam, box, dressed_stone, profile_prism, roof
from landscape import ground_at, group, terrain_tree
from pingxi_land import terrain_height
from pingxi_layout import HOUSES, road
from pingxi_porch import frontage, kiln_colour, washhouse, water_jar
from pingxi_thatch import reed_stack
from pingxi_windows import Windows, build_panel
from youdu_layout import place
from youdu_props import turned


def rain_jar(lot, collection, m):
    # Place the base on the local terrain outside the wall, including the grade along the lane.
    x, y = lot.width*.206, -.43
    wx = lot.x + x*math.cos(lot.yaw) - y*math.sin(lot.yaw)
    wy = lot.y + x*math.sin(lot.yaw) + y*math.cos(lot.yaw)
    floor = float(terrain_height(wx, wy) - road(lot.y)[2]) - .016
    section = pingxi_kiln.profile()
    seed = round(100 * lot.y + 10 * lot.x)
    obj = turned("Wheel-thrown rain jar at the sill", (x, y, floor), section, collection, m["clay"], sides=pingxi_kiln.SIDES)
    pingxi_kiln.map_clay(obj, section, seed)
    kiln_colour(obj, (x, y, floor), seed)
    water_jar(collection, m, x, y, floor, section)
    obj["jar_foot"] = (wx, wy, floor + float(road(lot.y)[2]))


def elevation(lot, collection, m, rng, number, ground):
    detail = number < 4
    w, d, h = lot.width, lot.depth, lot.wall
    infill = m["earth" if lot.earth else "plaster"]
    wall_front = .045
    box("Stone footings below visible blocks", (0, d / 2, -.24), (w, d, .90), collection, m["stone"], .025)
    for courses in range(2 if detail else 1):
        n = math.ceil(w / .47)
        for i in range(n):
            x = ((i + .5) / n - .5) * w
            dressed_stone("Fieldstone in the plinth", (x, -.10 - .024 * (courses == 0), .035 + .20 * courses),
                          (w / n - .018, .36, rng.uniform(.19, .24)),
                          collection, m["stone"], rng, turn=rng.uniform(-.08, .08))
    door = (-.58 if lot.earth else -1.22) * min(1, w / 6)
    door_width, door_height = .96, min(2.12, h - .24)
    a, b = door - door_width / 2, door + door_width / 2
    box("Framed clay infill beside doorway", ((a - w / 2) / 2, wall_front, (h + .18) / 2),
        (a + w / 2, .28, h - .18), collection, infill, .026)
    width = min(1.27, w * .30)
    centre = min(w * .307, w / 2 - .28 - width / 2)
    frame = Windows((centre,), 1.61, width, .99, woven=not lot.earth)
    build_panel(collection, m, infill, (b, w / 2, .18, h), .28, frame, (0, wall_front - .14, 0), 0., number)
    box("Infill above the opening", (door, wall_front, (door_height + h) / 2),
        (door_width, .29, h - door_height), collection, infill, .018)
    for x in (-w / 2 + .12, a, b, w / 2 - .12):
        box("Exposed hewn post", (x, -.092, h * .53), (.192, .234, h * 1.095), collection, m["wood"], .017)
    box("Continuous top plate", (0, -.112, h - .12), (w - .052, .196, .152), collection, m["oldwood"], .016)
    # A low tie must stop at each doorpost, leaving a walkable opening above the threshold.
    for left, right in ((-w / 2, a), (b, w / 2)):
        box("Sill tenoned into the doorpost", ((left + right) / 2, -.112, .63),
            (right - left, .196, .152), collection, m["oldwood"], .016)
    box("Door lintel", (door, -.14, door_height + .039), (door_width + .21, .22, .19),
        collection, m["oldwood"], .016)
    box("Stone doorstep", (door, -.27, .16), (door_width + .26, .66, .233), collection, m["stone"], .040)
    box("Recessed dark passage", (door, .86, 1.11), (.86, .074, 1.85), collection, m["oldwood"], .008)
    # Seat the foot in the corner post and the head in the projecting bargeboard.
    for side in (-1, 1):
        x = side * (w / 2 - .12)
        beam("Diagonal eave brace", (x, -.162, h - .78), (x, -.489, h - .04),
             .067, collection, m["wood"], vertices=8)
    if number < 6:
        frontage(lot, collection, m, door, number)
    if detail:
        def local_height(dx, dy):
            wx = lot.x + dx * math.cos(lot.yaw) - dy * math.sin(lot.yaw)
            wy = lot.y + dx * math.sin(lot.yaw) + dy * math.cos(lot.yaw)
            return ground_at(ground, wx, wy) - float(road(lot.y)[2])

        reed_stack(collection, m, w * .396, local_height, h, 614 + number)
        rain_jar(lot, collection, m)


def add_roof(lot, collection, m):
    w, d, h = lot.width, lot.depth, lot.wall
    roof("Weathered pantiles and exposed eaves", (0, d / 2, h + .065), (w + .70, d + 1.08),
         lot.ridge, .095, collection, m["tile"], m["oldwood"])
    for x in (-w / 2 + .086, w / 2 - .086):
        # The gable follows the same shoulder profile as the roof.
        shoulder = np.linspace(d / 2, -d / 2, 17)
        outline = [(-d / 2, -.14), (d / 2, -.14)]
        outline.extend((u, .19 + lot.ridge * (1 - abs(u) / (d / 2 + .54)) ** 1.52) for u in shoulder)
        profile_prism("Wattle and lime gable", (x, d / 2, h - .16), outline, .20, collection,
                      m["earth" if lot.earth else "plaster"], turn=math.pi / 2, bevel=.015)
    for y in (-.50, d + .50):
        box("Rain-dark bargeboard beneath pantiles", (0, y, h + .006),
            (w + .75, .19, .22), collection, m["wood"], .015)


def houses(collection, m, land):
    ground = terrain_tree([land]).tree
    rng = random.Random(961)
    washhouse(m)
    for index, lot in enumerate(HOUSES):
        part = group(lot.name, collection)
        elevation(lot, part, m, rng, index, ground)
        for side in (-1, 1):
            infill = m["earth" if lot.earth else "plaster"]
            face = side * (lot.width / 2 - .085)
            if index == 0 and side == -1:
                # The return faces the forest. Keep both sashes between the corner and centre posts.
                frame = Windows((-1.93, -.69), 1.55, 1.07, .97, woven=True)
                bounds = (-lot.depth / 2, lot.depth / 2, 0., lot.wall)
                build_panel(part, m, infill, bounds, .224, frame, (face - .112, lot.depth / 2, 0.), -math.pi / 2, len(HOUSES))
            else:
                box("Battened end infill", (face, lot.depth / 2, lot.wall / 2),
                    (.224, lot.depth, lot.wall), part, infill, .021)
            for y in (.20, lot.depth / 2, lot.depth - .20):
                box("Gable frame upright", (face + side * .127, y, lot.wall / 2),
                    (.14, .20, lot.wall), part, m["wood"], .013)
            box("Gable tie beam", (face + side * .111, lot.depth / 2, lot.wall * .87),
                (.14, lot.depth, .16), part, m["oldwood"], .012)
        box("Back wall behind the gables", (0, lot.depth - .065, lot.wall * .52), (lot.width, .27, lot.wall),
            part, m["earth" if lot.earth else "plaster"], .023)
        add_roof(lot, part, m)
        if index < 8:
            # Subdivide the broad plaster panels for the occlusion gradient under the eaves.
            for obj in part.all_objects:
                if obj.type == "MESH" and obj.data.materials[0] in (m["earth"], m["plaster"]):
                    sample = obj.modifiers.new("Light across the clay", "SUBSURF")
                    sample.subdivision_type = "SIMPLE"
                    sample.render_levels = sample.levels = 2
                    # A bevel already contains narrow arcs. Sample the flat panel before
                    # dressing the corners so these arcs are not subdivided a second time.
                    obj.modifiers.move(len(obj.modifiers) - 1, 0)
        floor = float(road(lot.y)[2])
        place(part, (lot.x, lot.y, floor), lot.yaw)
