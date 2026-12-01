"""The fallen lintels and jambs, moraine boulders, and worn access trail."""

import math
import random

from mathutils import Euler, Vector
import numpy as np

from glacial_surfaces import ice_teeth, snow_patch, tarn_distance
from landscape import ground_at, rock_mass, stone_fragments, surface
from north_basin import route_x
from north_masonry import MEANDER, hewn_stone, incised_stone
from north_ruins import COURT, STAIR_START
from vegetation import grasses


def waymarker(x, y, height, ground, collection, m, rng):
    z = ground_at(ground, x, y)
    width = .50 + .25 * height
    depth = .48 + .088 * height
    center = (x, y, z + height * .39)
    design = [(u * width * .246, height * .14 + v * width * .245) for u, v in MEANDER]
    incised_stone("Weathered carved waymarker", center, (width, depth, height), list(zip(design, design[1:])),
                  width * .052, depth * .157, collection, m["dressed"], rotation=(.036, -.081, .042), taper=.39)
    for dx, dy in ((.36, -.16), (-.31, -.23), (.105, -.47)):
        snow_patch("Frost banked against a waymarker", (x + dx, y + dy, ground_at(ground, x + dx, y + dy) - .041),
                   (width * .65, depth * .98, .151), collection, m["snow"], rng)


def fallen_lintel(x, y, span, pitch, ground, collection, m, rng):
    size = span, 1.52, 1.26
    bottom = ground_at(ground, x, y)
    center = Vector((x, y, bottom + 1.71))
    rotation = Euler((.094, pitch, -.083 if x < 0 else .172))
    matrix = rotation.to_matrix()
    cuts = [((-span * .389, lift), (span * .389, lift)) for lift in (-.345, .345)]
    cuts.extend(((span * .389 * side, -.33), (span * .389 * side, .33)) for side in (-1, 1))
    for fraction in (-.25, 0, .25):
        design = [(fraction * span + u * .275, v * .265) for u, v in MEANDER]
        cuts.extend(zip(design, design[1:]))
    incised_stone("Fallen carved lintel", center, size, cuts, .088, .192, collection, m["dressed"], rotation=rotation)
    for z in (-.414, .433):
        trim = center + matrix @ Vector((0, -.746, z))
        hewn_stone("Lintel moulding exposed by the fall", trim, (span * .92, .29, .159), collection,
                   m["stone"], rng, wear=.36, rotation=rotation)
    high = center + matrix @ Vector((math.copysign(span * .27, -pitch), .07, -.65))
    ground_z = ground_at(ground, high.x, high.y)
    bearing = high.z - ground_z + .37
    hewn_stone("Crushed support beneath the fallen lintel", (high.x, high.y, ground_z + bearing * .5 - .10),
               (1.71, 2.23, bearing), collection, rng.choice(m["faces"]), rng, wear=.43, rotation=(.091, -.068, .19))
    hewn_stone("Smaller dislodged jamb beside a fallen lintel", (x + 2.1, y - 2.72, bottom + .82),
               (2.95, 1.45, 1.27), collection, rng.choice(m["faces"]), rng, wear=.39, rotation=(.18, .20, -.34))


def talus(ground, collection, m, rng):
    patches = (
        (-17.6, 11.7, 5.0, 4.9, 166, .62), (-11.2, 15.3, 3.1, 3.2, 128, .56),
        (13.8, 14.9, 5.8, 4.9, 168, .64), (18.1, 10.2, 5.2, 3.8, 121, .53),
        (-12.8, -9.4, 5.7, 2.0, 97, .50), (-1.75, -26.8, 1.42, 5.1, 122, .31),
        (6.43, -32.5, 3.21, 5.13, 137, .55), (6.6, -16.1, 3.61, 4.2, 146, .48),
        (3.7, -6.9, 1.61, 4.4, 99, .38), (-4.44, 3.09, 1.5, 3.95, 115, .46),
        (-22.3, -.99, 6.09, 4.19, 89, .41),
    )
    fragments = []
    tuft_sites = []
    for cx, cy, rx, ry, count, scale in patches:
        for _ in range(count):
            a = rng.uniform(0, math.tau)
            r = math.sqrt(rng.random())
            x, y = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
            setback = abs(x - route_x(y))
            if tarn_distance(x, y) < .91 or setback < 1.41 or (setback < 7.68 and y > STAIR_START - .41):
                continue
            z = ground_at(ground, x, y)
            size = rng.triangular(.051, scale, .121)
            fragments.append((x, y, z - size * .16, size))
            if rng.random() < .32:
                tuft_sites.append((x, y, z - .026, rng.uniform(.19, .61)))
    for index, (x, y, width, depth, height) in enumerate((
        (5.77,-39.2,2.94,1.54,.84), (6.18,-34.7,2.71,1.82,.69), (7.22,-29.9,2.05,1.52,.53),
        (10.8,-23.06,4.12,2.29,1.18), (-.56,-36.6,1.12,1.34,.31), (-1.43,-32.1,1.32,1.46,.45),
        (-5.62,-10.3,1.64,1.46,.77), (-5.08,-4.2,1.87,1.64,.74), (4.85,-15.3,1.20,1.54,.54),
        (-14.41,5.8,3.63,1.67,1.1), (-15.9,9.7,2.72,1.51,1.42), (-18.2,11.9,3.22,2.26,1.42),
        (-20.9,12.8,3.79,2.41,1.43), (-10.0,10.8,2.62,1.63,.94), (11.3,8.8,2.19,2.25,1.12),
        (15.9,15.9,2.98,2.79,1.55), (17.4,16.8,2.64,1.67,1.23), (19.2,11.21,3.46,1.98,1.31),
    )):
        z = ground_at(ground, x, y)
        if y < 0:
            rock_mass(f"Fractured slabs along the shore {index + 1}", collection, m["dressed"],
                      (x, y, z - .21 * height), (width * .48, depth * .61, height),
                      rng.uniform(-.26, .21), rng, layers=11, sides=16)
        else:
            hewn_stone(f"Broken moraine slab {index + 1}", (x, y, z + .26 * height), (width, depth, height),
                       collection, rng.choice(m["faces"]), rng, wear=.42,
                       rotation=(rng.uniform(-.24, .24), rng.uniform(-.20, .20), rng.uniform(-.65, .65)))
    stone_fragments("Scree collected against the ruins and lake banks", fragments, collection, m["faces"], rng)
    grass = surface("Bleached dry alpine tussocks", (.124, .091, .048), .77)
    grasses("Dry shoots protruding from the snow", tuft_sites, collection, [grass], 971)


def debris(ground, collection, m):
    rng = random.Random(932)
    for x, y, height in ((8.53, -26.65, 3.43), (-4.21, -13.25, 1.86), (6.23, -2.85, 1.18)):
        waymarker(x, y, height, ground, collection, m, rng)
    fallen_lintel(-14.66, 9.8, 10.06, -.55, ground, collection, m, rng)
    fallen_lintel(14.12, 12.05, 8.81, .414, ground, collection, m, rng)
    talus(ground, collection, m, rng)
    tips = [(x, 14.00 + rng.uniform(-.05, .05), COURT - .21, rng.uniform(.034, .092), rng.uniform(.20, .76))
            for x in np.arange(-23.7, -8.85, .27) if rng.random() < .54]
    ice_teeth("Icicles under the western retaining wall", tips, collection, m["ice"], rng)
