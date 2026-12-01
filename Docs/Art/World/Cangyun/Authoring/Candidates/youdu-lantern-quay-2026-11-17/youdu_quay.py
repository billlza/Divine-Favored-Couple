"""Coursed quay walls, landing stairs, and a bridge with a clear arch."""

import math
import random

import numpy as np

from architecture import beam, box, dressed_stone, flagstone, profile_prism
from landscape import grid, mesh_object, noise, smooth, surface
from youdu_layout import BRIDGE_Y, QUAY_LEVEL, RIVER_END, RIVER_START, WATER_LEVEL, east_bank, street_width, west_bank
from youdu_materials import river_material
from youdu_props import cord, pendant


LANDING_Y = 1.2
MOORINGS = (1.82, 10.44, 22.6, 31.2, 42.7, 52.3, 71.66, 85.9)
PUDDLES = ((3.62, 1.93, .79, 1.03), (4.88, -.70, 1.22, .54), (2.35, 9.28, .68, .91))


def bank_fill(name, edge, other, collection, material):
    rows = np.linspace(RIVER_START, RIVER_END, 201)
    vertices = [(x, y, z) for y in rows for x, z in
                ((min(edge(y), other(y)), -.92), (max(edge(y), other(y)), -.92),
                 (max(edge(y), other(y)), QUAY_LEVEL - .041), (min(edge(y), other(y)), QUAY_LEVEL - .041))]
    faces = [(j + i, j + 4 + i, j + 4 + (i + 1) % 4, j + (i + 1) % 4)
             for j in range(0, len(vertices) - 4, 4) for i in range(4)]
    faces.extend(((0, 1, 2, 3), tuple(range(len(vertices) - 1, len(vertices) - 5, -1))))
    mesh_object(name, vertices, faces, collection, material, "quay_base")


def pavement(collection, m):
    rng = random.Random(9109)
    y = -12.0
    while y < 55.6:
        step = rng.uniform(.60, 1.05)
        extent = float(street_width(y)) + 1.40
        cuts = np.linspace(.012, extent, 9)
        cuts[1:-1] += [rng.uniform(-.27, .27) for _ in cuts[1:-1]]
        for a, b in zip(cuts, cuts[1:]):
            tile = flagstone("Rain-worn street flagstone", (east_bank(y) + (a + b) / 2, y, QUAY_LEVEL - .048),
                             (b - a - .012, step * rng.uniform(.964, 1.023), .097), collection, m["paving"], rng)
            tile.rotation_euler.z = rng.uniform(-.024, .024)
            tile.modifiers[0].width = .019
            x = tile.location.x
            for px, py, rx, ry in PUDDLES:
                if abs(x - px) < rx + .80 and abs(y - py) < ry + .59:
                    for v in tile.data.vertices:
                        radius = math.hypot((x + v.co.x - px) / rx, (y + v.co.y - py) / ry)
                        v.co.z -= .028 * (1 - float(smooth(.39, 1.12, radius)))
                    tile.data.update()
        y += step


def puddles(collection):
    material = surface("Still rainwater in shallow dips", (.083, .089, .096), .103)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["IOR"].default_value = 1.333
    shader.inputs["Transmission Weight"].default_value = .67
    for x, y, rx, ry in PUDDLES:
        angles = np.linspace(0, math.tau, 42, endpoint=False)
        ring = [(.89 + .10 * math.sin(t * 5 + .618 * y) + .073 * math.sin(t * 7)) for t in angles]
        vertices = [(x + rx * r * math.cos(t), y + ry * r * math.sin(t), QUAY_LEVEL - .011)
                    for r, t in zip(ring, angles, strict=True)]
        mesh_object("A shallow puddle between worn flagstones", vertices, [tuple(range(len(vertices)))],
                    collection, material, "rain_puddle")


def quay_blocks(collection, m):
    rng = random.Random(4418)
    for bank, side in ((east_bank, 1), (west_bank, -1)):
        for row, z in enumerate((-.53, -.045, .40)):
            y = RIVER_START + row * .35
            while y < (102 if side > 0 else 137):
                span = rng.uniform(.68, 1.56)
                face = bank(y) + side * (.132 + rng.uniform(-.076, .053))
                dressed_stone("Watermarked retaining block", (face, y, z + rng.uniform(-.029, .029)),
                              (span - .023, .74, .51), collection, m["masonry"], rng, turn=math.pi / 2)
                y += span
        for y in np.arange(RIVER_START + .55, 111, 1.07):
            size = (.69, 1.032, .28)
            box("Quay edge coping", (bank(y) + side * .172, y, QUAY_LEVEL - .137), size,
                collection, m["stone"], .041)


def moorings_and_steps(collection, m):
    for y in MOORINGS:
        x = float(east_bank(y) + .33)
        for h, side, height in ((.07, .51, .14), (.29, .31, .39), (.54, .42, .18)):
            box("Tapered stone bollard", (x, y, QUAY_LEVEL + h), (side, side, height), collection, m["stone"], .041)
        if y in MOORINGS[:2]:
            coil = [(x + .176 * math.cos(t), y + .178 * math.sin(t), QUAY_LEVEL + .20 + .071 * t / math.tau)
                    for t in np.linspace(0, 3 * math.tau, 117)]
            cord("Hemp coil around the mooring pier", coil, .029, collection, m["rope"])
    edge = float(east_bank(LANDING_Y))
    for i in range(5):
        top = .14 + .151 * i
        x = edge - 1.95 + .43 * i
        box("River landing dressed stair", (x, LANDING_Y, top - .37), (.491, 1.55, .74),
            collection, m["stone"], .024)
    for s in (-1, 1):
        box("Landing cheek stone", (edge - .62, LANDING_Y + s * .86, .34), (1.34, .21, .73),
            collection, m["masonry"], .031)


def bridge_span():
    return float(west_bank(BRIDGE_Y) - .34), float(east_bank(BRIDGE_Y) + .53)


def bridge_grade(x):
    a, b = bridge_span()
    u = (2 * x - a - b) / (b - a)
    return QUAY_LEVEL + 2.55 * max(0, 1 - u * u) ** 1.58


def bridge(collection, m):
    rng = random.Random(3361)
    a, b = bridge_span()
    mid, radius = (a + b) * .5, (b - a) * .393
    stations = np.linspace(a, b, 53)
    for left, right in zip(stations, stations[1:]):
        outline = [(x, -.46 + 2.83 * math.sqrt(max(0, 1 - ((x - mid) / radius) ** 2))) for x in (left, right)]
        outline.extend(((right, bridge_grade(right) - .09), (left, bridge_grade(left) - .09)))
        profile_prism("Segment of the stone bridge vault", (0, BRIDGE_Y, 0), outline, 4.02,
                      collection, m["masonry"], bevel=.008)
        for y in (BRIDGE_Y - 1.28, BRIDGE_Y, BRIDGE_Y + 1.28):
            x = (left + right) / 2
            flagstone("Worn bridge approach tread", (x, y, bridge_grade(x) - .062),
                      (right - left + .008, 1.28, .123), collection, m["stone"], rng)
    angles = np.linspace(0, math.pi, 28)
    for s in (-1, 1):
        y = BRIDGE_Y + s * 2.02
        for t, u in zip(angles, angles[1:]):
            outline = [(mid + (radius + edge) * math.cos(theta), -.456 + (2.82 + edge) * math.sin(theta))
                       for theta, edge in ((u, 0), (t, 0), (t, .30), (u, .30))]
            profile_prism("Dressed voussoir bordering the open arch", (0, y, 0), outline, .264, collection,
                          m["stone"], bevel=.015)
        for x in np.linspace(a + .25, b - .25, 12):
            z = bridge_grade(x)
            for h, width, depth in ((.13, .29, .27), (.45, .28, .75), (.87, .39, .16)):
                box("Bridge baluster and cap", (x, y - s * .14, z + h), (width, width, depth),
                    collection, m["stone"], .029)
        promenade = np.linspace(a + .25, b - .25, 25)
        for left, right in zip(promenade, promenade[1:]):
            for height in (.27, .81):
                beam("Sloped moulded stone railing", (left, y - s * .14, bridge_grade(left) + height),
                     (right, y - s * .14, bridge_grade(right) + height), .105, collection, m["stone"], vertices=8)
    for x in (a + 1.1, b - 1.0):
        z = bridge_grade(x)
        y = BRIDGE_Y - 1.84
        beam("Bridge lantern bracket", (x, y, z + .65), (x, y, z + 2.10), .065, collection, m["oldwood"])
        beam("Bridge lantern bracket", (x, y, z + 2.07), (x, y + .36, z + 2.07), .044, collection, m["wood"])
        pendant("Lantern at a bridge landing", (x, y + .36, z + 1.68), .30, collection, m, energy=29)


def water(collection):
    v, y = np.meshgrid(np.linspace(0, 1, 93), np.linspace(RIVER_START, RIVER_END + 70.0, 510))
    x = west_bank(y) * (1 - v) + east_bank(y) * v
    z = WATER_LEVEL + .007 * noise(x, y * 3.4, .89, 552) + .004 * noise(x * .62, y * 1.87, 1.98, 211)
    grid("River surface and broken lantern reflections", x, y, z, collection, river_material(), "river_surface")


def build_quay(collection, m):
    bank_fill("East quay load-bearing foundation", east_bank, lambda y: east_bank(y) + 22.0, collection, m["masonry"])
    bank_fill("West quay load-bearing foundation", west_bank, lambda y: west_bank(y) - 24.0, collection, m["masonry"])
    quay_blocks(collection, m)
    pavement(collection, m)
    puddles(collection)
    moorings_and_steps(collection, m)
