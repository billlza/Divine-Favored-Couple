"""Street frontage with open bays, timber joinery, and overlapping roof tiles."""

import math
import random

import bpy
import numpy as np

from architecture import beam, box, dressed_stone, profile_prism, rail, ridge_finials, roof
from joinery import bracket_stack
from landscape import area, grid, group
from youdu_layout import EAST_LOTS, QUAY_LEVEL, WEST_BACK_LOTS, WEST_LOTS, east_bank, place, street_width, west_bank
from youdu_props import jar, market_stall, pendant, screen


HERO = EAST_LOTS[0]
HERO_DOOR = 1.13


def shop_floor(lot):
    return QUAY_LEVEL + (.49 if lot == HERO else .21)


def awning(name, width, level, collection, m):
    a, b = np.meshgrid(np.linspace(-width * .5, width * .5, math.ceil(width / .049) + 1), np.linspace(0, 1, 28))
    sweep = .14 * (abs(a) / (width * .5)) ** 5
    ridged = .107 * (.5 + .5 * np.cos(a * math.tau / .26)) ** 2.9
    z = level + .66 * b ** 1.41 + sweep + ridged + .021 * ((b * 4.7) % 1) ** 3
    shell = grid(name, a, -1.57 + 1.76 * b, z, collection, m["tile"], "tiled_eave")
    shell.modifiers.new("Covered tile ends", "SOLIDIFY").thickness = .118
    for x in np.arange(-width * .482, width * .483, .26):
        top = level + .14 * (abs(x) / (width * .5)) ** 5 + .05
        beam("Ceramic eaves cap", (x, -1.46, top + .014), (x, -1.66, top),
             .102, collection, m["tile"])
    box("Rain-dark awning fascia", (0, -1.47, level - .135),
        (width, .25, .25), collection, m["wood"], .017)
    for x in np.arange(-width * .46, width * .47, .39):
        beam("Exposed shopfront rafter", (x, -.15, level + .23), (x, -1.59, level - .163),
             .067, collection, m["oldwood"], vertices=8)


def roof_and_gables(lot, top, collection, m):
    span, depth = lot.span, lot.depth
    rise = 1.49 if lot.floors == 2 else (1.47 if lot.gable else 1.16)
    if lot.gable:
        gables = group(f"{lot.name} pitched roof", collection)
        roof("Cold fired tiles on the cross gable", (0, 0, top), (depth + 1.38, span + .88),
             rise, .31, gables, m["tile"], m["oldwood"])
        place(gables, (0, depth * .5, 0), math.pi / 2)
        edge = np.linspace(-span / 2, span / 2, 19)
        outline = [(edge[0], -.15), (edge[-1], -.15)]
        outline.extend((v, rise * (1 - abs(v) * 2 / (span + .71)) ** 1.52) for v in reversed(edge))
        for y in (.21, depth - .18):
            profile_prism("Limewashed gable infill", (0, y, top - .16), outline, .39,
                          collection, m["plaster"], bevel=.027)
    else:
        roof("Overlapping barrel tiles", (0, depth * .5, top), (span + .85, depth + 1.31),
             rise, .35 if lot == HERO else .21, collection, m["tile"], m["oldwood"])
        for x in (-span * .483, span * .483):
            edge = np.linspace(-depth / 2, depth / 2, 17)
            outline = [(edge[0], -.19), (edge[-1], -.19)]
            outline.extend((v, rise * (1 - abs(v) * 2 / (depth + 1.11)) ** 1.52) for v in reversed(edge))
            profile_prism("Pitched plaster side gable", (x, depth * .5, top - .15), outline, .32, collection,
                          m["plaster"], turn=math.pi / 2, bevel=.022)
        if lot == HERO:
            ridge_finials("Teahouse ceramic ridge ends", (0, depth * .5, top + rise + .27),
                          span * .51, collection, m["tile"])


def threshold(lot, door_x, door_width, floor, collection, m):
    box("Shop raised floor and granite plinth", (0, lot.depth * .50, (floor + .49) / 2),
        (lot.span, lot.depth + .11, floor - .49), collection, m["masonry"], .025)
    if lot == HERO:
        rng = random.Random(7627)
        n, depth, reach = 3, .34, lot.span - .24
        for step in range(n):
            z = QUAY_LEVEL + (step + 1) * (floor - QUAY_LEVEL) / n
            for x in np.linspace(-reach * .375, reach * .375, 4):
                dressed_stone("Worn teahouse entrance tread", (x, -.93 + depth * step, z - .153),
                              (reach / 4 - .010, depth + .094, .306), collection, m["stone"], rng)
    else:
        box("Shop stone sill", (door_x, -.27, QUAY_LEVEL + .102), (door_width + .38, .59, .214),
            collection, m["stone"], .033)


def street_front(lot, y0, door_x, door_width, floor, upper, collection, m):
    posts = (-lot.span / 2 + .13, door_x - door_width / 2, door_x + door_width / 2, lot.span / 2 - .13)
    for p in posts:
        box("Socket of a shopfront post", (p, y0, floor + .108), (.49, .49, .217), collection, m["stone"], .031)
        box("Hewn rectangular shopfront post", (p, y0, (upper + floor) / 2),
            (.257, .249, upper - floor), collection, m["wood"], .018)
        if lot == HERO:
            bracket_stack("Teahouse eave bearing", (p, y0 - .09, upper - .49), .61, collection, m)
    box("Door header and continuous lintel", (0, y0, upper - .21),
        (lot.span, .47, .49), collection, m["oldwood"], .027)
    for a, b in ((posts[0], posts[1]), (posts[2], posts[3])):
        mid, span = (a + b) * .5, b - a
        box("Recessed wooden kick panel", (mid, y0 + .042, floor + .492),
            (span - .102, .20, 1), collection, m["oldwood"], .018)
        for x in np.linspace(a + span * .16, b - span * .16, max(1, round(span / 1.12))):
            box("Inset lower joinery panel", (x, y0 - .083, floor + .49),
                (min(.77, span * .59), .096, .69), collection, m["wood"], .032)
        if lot == HERO or not lot.gable:
            screen("Street window", (mid, y0 -.041, floor + 1.80), (span - .18, 1.66),
                   collection, m, columns=max(5, round(span * 6)))
        else:
            box("Close plaster infill around a recess", (mid, y0 + .09, floor + 1.81),
                (span - .13, .37, 1.68), collection, m["plaster"], .025)
            screen("Narrow paper window", (mid, y0 - .122, floor + 1.84), (span * .56, 1.39), collection, m)
    pendant("Red lantern at a shop's front", (door_x - door_width * .76, y0 - .64, upper - .78),
            .59 if lot == HERO else .42, collection, m)


def upper_front(lot, y0, elevation, collection, m):
    width = lot.span
    for x in np.linspace(-width * .45, width * .45, 4):
        box("Second-floor facade post", (x, y0, elevation + 1.24), (.238, .247, 2.51), collection, m["wood"], .019)
    for x in np.linspace(-width * .295, width * .295, 3):
        screen("Second-floor mullioned window", (x, y0 + .052, elevation + 1.46),
               (width * .231, 1.81), collection, m, columns=9)
    box("Second-floor timber fascia", (0, y0, elevation + .23), (width, .273, .48), collection, m["oldwood"], .022)
    if lot == HERO:
        box("Overhanging balcony deck", (0, y0 - .43, elevation + .09), (width, 1.28, .20),
            collection, m["wood"], .025)
        rail("Wooden balcony railing", [(x, y0 - .99, elevation + .18) for x in np.linspace(-width / 2, width / 2, 10)],
             collection, m["wood"], height=.88, thickness=.049)
        for x in (-width * .40, width * .40):
            pendant("Upper eave silk lantern", (x, y0 - .94, elevation + 1.83), .63, collection, m, energy=50)


def tea_room(collection, floor, m):
    for z in (.65, 1.10, 1.56, 2.03):
        box("Ceramic shelf in the teahouse", (-2.51, 2.89, floor + z), (3.32, .58, .084),
            collection, m["wood"], .016)
        for i, x in enumerate(np.linspace(-3.92, -1.11, 6)):
            jar((x, 2.89 + .073 * (-1) ** i, floor + z + .043), .126 + .035 * (i % 3), collection, m["clay"])
    for x in (-4.14, -.88):
        box("Upright shelf standard", (x, 2.89, floor + 1.09), (.11, .57, 2.19), collection, m["wood"], .013)
    for x, y in ((.63, 2.13), (-1.36, 2.72)):
        box("Tea table top", (x, y, floor + .779), (1.17, .64, .097), collection, m["wood"], .025)
        for dx in (-.48, .48):
            for dy in (-.22, .22):
                box("Tea table leg", (x + dx, y + dy, floor + .37), (.08, .08, .74), collection, m["wood"], .010)
        jar((x + .09, y, floor + .82), .13, collection, m["clay"], "Tea pot silhouette")
    pendant("Inner hall silk lamp", (-1.01, 1.48, floor + 2.38), .37, collection, m, energy=90)
    area("Amber pool inside the open teahouse", (-.26, 1.41, floor + 2.56), (-2.64, 2.91, floor + 1.10),
         241, (1, .55, .24), 1.31, collection)
    area("Warm light spilling onto wet stone", (HERO_DOOR, -.04, floor + 1.96), (HERO_DOOR, -2.55, QUAY_LEVEL),
         163, (1, .56, .26), 1.61, collection)


def build_lot(lot, collection, m, front_lighting=True):
    floor = shop_floor(lot)
    upper = floor + (3.02 if lot == HERO else 2.87)
    top = upper + (2.67 if lot.floors == 2 else .20)
    door_x = HERO_DOOR if lot == HERO else 0
    door_width = 2.54 if lot == HERO else lot.span * .235
    threshold(lot, door_x, door_width, floor, collection, m)
    for side in (-1, 1):
        box("Limewash side wall above the granite base", (side * (lot.span * .5 - .15), lot.depth * .5, (floor + top) / 2),
            (.32, lot.depth, top - floor), collection, m["plaster"], .038)
    box("Plaster wall behind the open bays", (0, lot.depth - .22, (floor + top) / 2),
        (lot.span - .32, .38, top - floor), collection, m["plaster"], .041)
    street_front(lot, .15, door_x, door_width, floor, upper, collection, m)
    if lot.floors == 2:
        upper_front(lot, .21, upper, collection, m)
        awning("Low roof row over the ground floor", lot.span + .53, upper - .07, collection, m)
    roof_and_gables(lot, top, collection, m)
    if lot == HERO:
        tea_room(collection, floor, m)
        pendant("Large lantern above the entrance", (2.72, -1.28, upper - .78), .80, collection, m, energy=66)
    elif front_lighting:
        data = bpy.data.lights.new("Soft interior glow", "POINT")
        data.energy = 53
        data.color = (1, .53, .24)
        data.shadow_soft_size = .29
        light = bpy.data.objects.new(data.name, data)
        collection.objects.link(light)
        light.location = (door_x, .77, floor + 1.68)


def build_street(collection, props, m):
    for side, lots in ((1, EAST_LOTS), (-1, (*WEST_LOTS, *WEST_BACK_LOTS))):
        for lot in lots:
            part = group(lot.name, collection)
            bank = east_bank(lot.y) if side == 1 else west_bank(lot.y)
            inset = street_width(lot.y) if side == 1 else 1.70
            build_lot(lot, part, m, front_lighting=lot.y < 66)
            place(part, (bank + side * (inset + lot.inset), lot.y, 0), -side * math.pi / 2)
    stall = group("Reed-canopy quay stall", props)
    market_stall(stall, m)
    y = 10.41
    place(stall, (east_bank(y) + street_width(y) - .77, y, QUAY_LEVEL + .005), -math.pi / 2)
    for y in (13.6, 19.4, 31.5, 38.7, 53.8):
        jar((east_bank(y) + street_width(y) - .25, y, QUAY_LEVEL), .59 + .15 * math.sin(y), props, m["clay"])
