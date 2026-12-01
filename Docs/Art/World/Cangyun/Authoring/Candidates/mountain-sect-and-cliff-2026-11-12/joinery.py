"""Timber bearing stacks and carved stone balustrades for the sect gate."""

import math

from architecture import beam, box, profile_prism


ARM = (
    (-1, .58), (-.91, .43), (-.76, .31), (-.59, .27), (-.42, .08),
    (-.27, 0), (.27, 0), (.42, .08), (.59, .27), (.76, .31), (.91, .43),
    (1, .58), (1, 1), (-1, 1),
)
BEARING = ((-.29, 0), (.29, 0), (.35, .34), (.49, .65), (.52, 1),
           (-.52, 1), (-.49, .65), (-.35, .34))


def bracket_stack(name, position, scale, collection, materials):
    """Build three flared arms and their bearing blocks in crossed layers."""
    x, y, z = position
    profile_prism(f"{name} • bearing block", (x, y, z), [(u * .66 * scale, v * .24 * scale)
                  for u, v in BEARING], .60 * scale, collection, materials["oldwood"])
    for tier, (height, reach, breadth) in enumerate(((.19, .49, .46), (.40, .69, .41), (.61, .88, .35))):
        level = z + height * scale
        for turn in (0, math.pi / 2):
            across = turn > 0
            length = reach * scale * (1.20 if across else 1)
            thickness = .206 * scale
            profile_prism(f"{name} • carved arm {tier + 1}", (x, y, level + .050 * scale * across),
                          [(u * length, v * thickness) for u, v in ARM], breadth * scale,
                          collection, materials["wood"], turn=turn)
            for side in (-1, 1):
                shift = side * reach * scale * (.89 if across else .78)
                face_x = x if across else x + shift
                face_y = y + shift if across else y
                profile_prism(f"{name} • bearing pad {tier + 1}",
                              (face_x, face_y, level + .19 * scale),
                              [(u * .29 * scale, v * .13 * scale) for u, v in BEARING],
                              .34 * scale, collection, materials["oldwood"], turn=turn)


def bearing_column(name, x, y, z, height, radius, collection, materials):
    stone, wood = materials["stone"], materials["wood"]
    foot = radius * 3.13
    box(f"{name} · foot", (x, y, z + .13), (foot, foot, .26), collection, stone, .055)
    beam(f"{name} · collar", (x, y, z + .228), (x, y, z + .413), radius * 1.27,
         collection, stone, vertices=24)
    beam(f"{name} · post", (x, y, z + .385), (x, y, z + height), radius,
         collection, wood, vertices=22)
    bracket_stack(name, (x, y, z + height - .13), min(1.23, .55 + 2.1 * radius), collection, materials)


def gate_frieze(x, y, z, width, panel_count, collection, materials):
    """Fill the bay above the lintel with recessed panels and shaped dividers."""
    wood, backing = materials["wood"], materials["oldwood"]
    box("Frieze timber backing", (x, y + .10, z), (width, .26, .75), collection, backing, .027)
    for edge in (-1, 1):
        box("Frieze moulded rail", (x, y - .072, z + edge * .352),
            (width + .075, .13, .13), collection, wood, .021)
    bay = width / panel_count
    for index in range(panel_count):
        cx = x + bay * (index + .5 - panel_count / 2)
        box("Frieze raised panel", (cx, y - .078, z), (bay * .69, .12, .42),
            collection, wood, .024)
    span = min(.11, bay * .14)
    divider = ((-span, -.35), (span, -.35), (span, -.25), (span * .61, -.17),
               (span * .61, .17), (span, .25), (span, .35), (-span, .35),
               (-span, .25), (-span * .61, .17), (-span * .61, -.17), (-span, -.25))
    for index in range(panel_count + 1):
        cx = x + bay * (index - panel_count / 2)
        profile_prism("Frieze carved divider", (cx, y - .105, z), divider, .13,
                      collection, wood)


def stair_balustrade(x, samples, grade, collection, materials):
    stone = materials["stone"]
    for y in samples:
        z = float(grade(y))
        box("Balustrade plinth", (x, y, z + .06), (.57, .62, .20), collection, stone, .032)
        box("Carved stair pier", (x, y, z + .51), (.425, .45, .91), collection, stone, .035)
        box("Pier panel", (x * .999, y - .229, z + .53), (.235, .035, .61),
            collection, materials["flagstones"][2], .018)
        box("Balustrade cap", (x, y, z + .99), (.57, .58, .19), collection, stone, .045)
    for a, b in zip(samples, samples[1:]):
        za, zb = float(grade(a)), float(grade(b))
        slope = (zb - za) / (b - a)
        span = (b - a) * .5 - .19
        center = (x, (a + b) * .5, (za + zb) * .5)
        for bottom, top, depth in ((.19, .34, .35), (.63, .82, .37)):
            z0, z1 = span * slope, -span * slope
            section = ((-span, bottom + z1), (span, bottom + z0),
                       (span, top + z0), (-span, top + z1))
            profile_prism("Sloped stone rail", center, section, depth, collection, stone,
                          turn=math.pi / 2, bevel=.027)
        for offset in (-.36 * span, .36 * span):
            y = center[1] + offset
            z = center[2] + slope * offset
            box("Balustrade carved upright", (x, y, z + .49), (.24, .21, .35), collection, stone, .028)
