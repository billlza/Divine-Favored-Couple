"""Masonry bridge, twin-eaved gate, and the lantern galleries of Yueying."""

import math
import random

import bpy
import numpy as np

from architecture import beam, box, flagstone, lantern, profile_prism, rail, ridge_finials, roof
from joinery import bearing_column, bracket_stack, gate_frieze, stair_balustrade

BRIDGE_START, BRIDGE_END = -18.0, 3.8
STAIR_START, STAIR_TREAD, STAIR_RISE, STAIRS = 4.95, .64, .165, 10
STAIR_BASE = 1.03
COURT = STAIR_BASE + STAIRS * STAIR_RISE
GATE_Y = 15.2


def bridge_grade(y):
    t = (2 * y - BRIDGE_START - BRIDGE_END) / (BRIDGE_END - BRIDGE_START)
    return .96 + .73 * (1 - t * t)


def bridge(x, y, collection, materials):
    rng = random.Random(1973)
    stations = np.linspace(BRIDGE_START, BRIDGE_END, 34)
    for a, b in zip(stations, stations[1:]):
        outline = []
        for t in (a, b):
            u = (2 * t - BRIDGE_START - BRIDGE_END) / (BRIDGE_END - BRIDGE_START)
            soffit = -.42 + 1.50 * math.sqrt(max(0, 1 - u * u))
            outline.append((t, soffit))
        outline.extend(((b, bridge_grade(b) - .08), (a, bridge_grade(a) - .08)))
        # One row of voussoirs spans the bridge width, leaving the channel below.
        profile_prism("Bridge arch stone", (x, y, 0), outline, 4.85, collection,
                      rng.choice(materials["flagstones"]), turn=math.pi / 2, bevel=.024)
        center = (a + b) * .5
        for i in range(3):
            flagstone("Bridge deck flagstone", (x + (i - 1) * 1.55, y + center, bridge_grade(center) - .067),
                      (1.54, b - a - .011, .15), collection, rng.choice(materials["flagstones"]), rng)
    for side in (-1, 1):
        stair_balustrade(x + side * 2.26, (y + stations[::4]).tolist() + [y + BRIDGE_END],
                         lambda t: bridge_grade(t - y), collection, materials)


def pendant(name, x, y, z, collection, lights, materials, scale=1):
    def at(level):
        return (x, y, z + level * scale)

    beam(f"{name} hanger", at(.36), at(1.02), .018 * scale, collection, materials["oldwood"])
    box(f"{name} paper", at(.0), (.38 * scale, .38 * scale, .51 * scale), collection, materials["paper"], .026)
    for sign in (-1, 1):
        box(f"{name} cap", at(sign * .276), (.48 * scale, .48 * scale, .087 * scale),
            collection, materials["oldwood"], .018)
        for dx in (-.20, .20):
            box(f"{name} rib", (x + dx * scale, y + sign * .20 * scale, z),
                (.040 * scale, .042 * scale, .59 * scale), collection, materials["oldwood"], .013)
    lamp = bpy.data.lights.new(name, "POINT")
    lamp.energy = 56 * scale * scale
    lamp.color = (1, .53, .22)
    lamp.shadow_soft_size = .24 * scale
    light = bpy.data.objects.new(name, lamp)
    lights.objects.link(light)
    light.location = at(-.41)


def mountain_gate(collection, lights, materials):
    stone, timber = materials["stone"], materials["oldwood"]
    rng = random.Random(7122)
    box("Bridge landing paving", (0, (BRIDGE_END + STAIR_START) / 2, STAIR_BASE - .168),
        (4.92, STAIR_START - BRIDGE_END + .135, .336), collection, stone, .029)
    box("Gate platform", (0, 15.85, COURT - .57), (19.55, 9.08, 1.12), collection, materials["masonry"], .06)
    for y in np.arange(11.48, 20.32, .87):
        for x in np.arange(-9.18, 9.20, 1.28):
            flagstone("Gate court paving", (x, y, COURT - .033), (1.26, .86, .081),
                      collection, rng.choice(materials["flagstones"]), rng)
    for i in range(STAIRS):
        y = STAIR_START + (i + .5) * STAIR_TREAD
        h = STAIR_BASE + (i + 1) * STAIR_RISE
        box(f"Gate step foundation {i + 1}", (0, y, (h + STAIR_BASE - .14) / 2), (8.4, STAIR_TREAD + .022, h - STAIR_BASE + .14),
            collection, stone, .019)
        for x in np.linspace(-3.62, 3.62, 7):
            flagstone(f"Gate step {i + 1}", (x, y, h - .054), (1.195, STAIR_TREAD - .013, .122),
                      collection, rng.choice(materials["flagstones"]), rng)
    for x in (-4.3, 4.3):
        stair_balustrade(x, [5.10, 7.1, 9.28, 11.27],
                         lambda y: STAIR_BASE + (y - STAIR_START) * STAIR_RISE / STAIR_TREAD,
                         collection, materials)
        lantern("Gate approach stone light", x * 1.18, 5.42, STAIR_BASE, .85, collection, materials)
    for y in (GATE_Y - 2.23, GATE_Y + 2.23):
        for x in (-7.54, -3.00, 3.00, 7.54):
            bearing_column("Yueying gate column", x, y, COURT, 5.82, .34 if abs(x) < 4 else .30,
                           collection, materials)
        for x in (-5.27, 0, 5.27):
            bracket_stack("Yueying infill bearing", (x, y, COURT + 5.97), .82, collection, materials)
        box("Yueying gate lintel", (0, y, COURT + 5.36), (16.50, .68, .38), collection, timber, .036)
        gate_frieze(0, y - .34, COURT + 5.94, 16.54, 13, collection, materials)
        for x in (-5.14, 5.14):
            pendant("Gate bay pendant", x, y - .21, COURT + 4.69, collection, lights, materials, 1.21)
    roof("Yueying lower tiled eave", (0, GATE_Y, COURT + 6.52), (21.2, 7.3), 1.68, 1.18,
         collection, materials["eave"], timber)
    box("Upper eave framed wall", (0, GATE_Y, COURT + 8.28), (14.8, 4.2, 1.6), collection, timber, .05)
    for y in (GATE_Y - 2.12, GATE_Y + 2.12):
        gate_frieze(0, y, COURT + 8.57, 14.7, 11, collection, materials)
        for x in np.linspace(-6.4, 6.4, 7):
            bracket_stack("Upper eave bearing", (x, y, COURT + 8.74), .75, collection, materials)
    roof("Yueying upper tiled eave", (0, GATE_Y, COURT + 9.36), (17.6, 6.05), 1.63, .98,
         collection, materials["eave"], timber)
    ridge_finials("Yueying ridge ornaments", (0, GATE_Y, COURT + 11.76), 8.50, collection, materials["eave"])


def gallery(x, y, length, collection, lights, materials):
    z = COURT + .13
    box("Gallery stone footing", (x, y, z - .46), (length, 3.96, .91), collection, materials["masonry"], .047)
    posts = np.linspace(x - length * .47, x + length * .47, 7)
    for side in (-1, 1):
        yy = y + side * 1.61
        for pos in posts:
            bearing_column("Gallery bearing", pos, yy, z, 2.90, .136, collection, materials)
        rail("Gallery balustrade", [(p, yy, z) for p in posts], collection, materials["oldwood"], height=.73)
    for pos in (posts[:-1] + posts[1:])[::2] * .5:
        pendant("Gallery pendant", pos, y - 1.44, z + 2.40, collection, lights, materials, .72)
    roof("Covered gallery tiles", (x, y, z + 3.40), (length + .56, 4.42), .92, .36,
         collection, materials["eave"], materials["oldwood"])


def bank_pavilion(x, y, z, base, collection, lights, materials):
    box("Water pavilion stone plinth", (x, y, (z + base) / 2), (6.25, 5.76, z - base), collection,
        materials["masonry"], .074)
    for dx in (-2.40, 2.40):
        for dy in (-2.03, 2.03):
            bearing_column("Water pavilion bearing", x + dx, y + dy, z, 3.20, .166, collection, materials)
        rail("Water pavilion side rail", [(x + dx, y + dy, z) for dy in (-2.03, 0, 2.03)],
             collection, materials["oldwood"], height=.85)
        pendant("Pavilion pendant", x + dx * .72, y - 1.4, z + 2.64, collection, lights, materials, .91)
    roof("Water pavilion curved tiles", (x, y, z + 3.68), (7.28, 6.14), 1.15, .66,
         collection, materials["eave"], materials["oldwood"])
