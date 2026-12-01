"""Timber-framed street houses, with recessed openings and individual stone courses."""

import math
import random

import numpy as np

from architecture import beam, box, dressed_stone, profile_prism, roof
from landscape import group
from pingxi_layout import HOUSES, road
from youdu_layout import place
from youdu_props import turned
from pingxi_land import terrain_height


def reeds(name, x, y, z, spread, height, collection, material, rng):
    for i in range(30):
        across = rng.uniform(-spread, spread)
        a = (x + across, y + rng.uniform(-.11, .10), z)
        b = (x + across * .78 + rng.uniform(-.10, .15), y + .32, z + height * rng.uniform(.80, 1.2))
        beam(name, a, b, rng.uniform(.008, .014), collection, material, vertices=6)
    beam("Tie around the bundle", (x - spread * .74, y + .115, z + height * .39),
         (x + spread * .82, y + .127, z + height * .39), .026, collection, material, vertices=8)


def shutters(collection, m, x, z, width, height, *, woven):
    if woven:
        for v in np.linspace(z - height / 2, z + height / 2, 24):
            jitter = .009 * math.sin(v * 140)
            beam("Woven hazel rods", (x - width / 2, -.087, v), (x + width / 2, -.087 + jitter, v + jitter),
                 .011, collection, m["cane"], vertices=6)
        for u in np.linspace(x - width / 2, x + width / 2, 17):
            beam("Wattle upright", (u, -.076, z - height / 2), (u + .011, -.078, z + height / 2),
                 .006, collection, m["cane"], vertices=6)
    else:
        for u in np.linspace(x - width * .43, x + width * .43, 7):
            part = box("Worn vertical shutter board", (u, -.073, z),
                       (width / 7 - .013, .074, height), collection, m["wood"], .008)
            part.rotation_euler.y = .033 * math.sin(u * 13.1)
    for side in (-1, 1):
        box("Window side rail", (x + side * width / 2, -.081, z),
            (.083, .14, height + .083), collection, m["oldwood"], .011)
        box("Window horizontal rail", (x, -.109, z + side * height / 2),
            (width + .10, .13, .092), collection, m["oldwood"], .012)


def rain_jar(lot, collection, material):
    # Place the base on the local terrain outside the wall, including the grade along the lane.
    x, y = lot.width*.206, -.43
    wx = lot.x + x*math.cos(lot.yaw) - y*math.sin(lot.yaw)
    wy = lot.y + x*math.sin(lot.yaw) + y*math.cos(lot.yaw)
    floor = float(terrain_height(wx, wy) - road(lot.y)[2]) - .016
    shape = ((0,.25),(.035,.29),(.115,.34),(.23,.41),(.35,.445),(.49,.422),(.60,.35),(.69,.252),(.73,.223))
    profile = []
    for h in np.linspace(0,.73,130):
        radius = np.interp(h, *np.array(shape).T)
        rings = .0038*math.sin(164*h) + .0014*math.sin(407*h)
        profile.append((h, radius+rings))
    profile.extend(((.739,.234),(.743,.265),(.756,.278),(.771,.274),(.778,.245),(.765,.212),(.72,.201),(.61,.232)))
    obj = turned("Wheel-thrown rain jar at the sill",(x,y,floor),profile,collection,material,sides=64)
    obj["jar_foot"] = (wx,wy,floor + float(road(lot.y)[2]))


def elevation(lot, collection, m, rng, detail):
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
    for left, right in ((-w / 2, a), (b, w / 2)):
        box("Framed clay infill beside doorway", ((left + right) / 2, wall_front, (h + .18) / 2),
            (right - left, .28, h - .18), collection, infill, .026)
    box("Infill above the opening", (door, wall_front, (door_height + h) / 2),
        (door_width, .29, h - door_height), collection, infill, .018)
    for x in (-w / 2 + .12, a, b, w / 2 - .12):
        box("Exposed hewn post", (x, -.092, h * .53), (.192, .234, h * 1.095), collection, m["wood"], .017)
    for span, z in ((-.052, h - .12), (.021, .63)):
        box("Dark pegged horizontal beam", (0, -.112, z), (w + span, .196, .152), collection, m["oldwood"], .016)
    box("Door lintel", (door, -.14, door_height + .039), (door_width + .21, .22, .19),
        collection, m["oldwood"], .016)
    box("Stone doorstep", (door, -.27, .16), (door_width + .26, .66, .233), collection, m["stone"], .040)
    box("Recessed dark passage", (door, .86, 1.11), (.86, .074, 1.85), collection, m["oldwood"], .008)
    for x in (-w * .421, w * .421):
        lead = -.63 if x < 0 else .63
        beam("Diagonal eave brace", (x - lead * .41, -.11, h - .81),
             (x + lead * .48, -.50, h - .15), .070, collection, m["wood"], vertices=6)
    shutters(collection, m, w * .307, 1.61, min(1.27, w * .30), .99, woven=not lot.earth)
    if detail:
        reeds("Stack of reeds propped against the wall", w * .396, -.48, .23, .16, 1.36, collection, m["cane"], rng)
        rain_jar(lot, collection, m["clay"])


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


def houses(collection, m):
    rng = random.Random(961)
    for index, lot in enumerate(HOUSES):
        part = group(lot.name, collection)
        elevation(lot, part, m, rng, detail=index < 4)
        for side in (-1, 1):
            infill = m["earth" if lot.earth else "plaster"]
            face = side * (lot.width / 2 - .085)
            box("Battened end infill", (face, lot.depth / 2, lot.wall / 2),
                (.224, lot.depth, lot.wall), part, infill, .021)
            for y in (.20, lot.depth / 2, lot.depth - .20):
                box("Gable frame upright", (face + side * .127, y, lot.wall / 2),
                    (.14, .20, lot.wall), part, m["wood"], .013)
            box("Gable tie beam", (face + side * .111, lot.depth / 2, lot.wall * .87),
                (.14, lot.depth, .16), part, m["oldwood"], .012)
            if index == 0 and side == -1:
                # Rotate a window insert to face the landing clearing on the near gable.
                pane = group("Woven openings on the near gable", part)
                for y in (-1.51, -.28):
                    shutters(pane, m, y, 1.55, 1.07, .97, woven=True)
                place(pane, (face - .129, lot.depth / 2, 0), -math.pi / 2)
        box("Back wall behind the gables", (0, lot.depth - .065, lot.wall * .52), (lot.width, .27, lot.wall),
            part, m["earth" if lot.earth else "plaster"], .023)
        add_roof(lot, part, m)
        floor = float(road(lot.y)[2])
        place(part, (lot.x, lot.y, floor), lot.yaw)
