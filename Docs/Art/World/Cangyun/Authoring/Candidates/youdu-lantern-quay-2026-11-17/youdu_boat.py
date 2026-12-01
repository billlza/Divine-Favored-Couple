"""A tapered, planked river hull with an open one-roof cabin and tied lines."""

import math

import numpy as np
from mathutils import Matrix, Vector

from architecture import box, rail, ridge_finials, roof
from landscape import group, mesh_object
from youdu_layout import BOAT_CENTER, BOAT_YAW, QUAY_LEVEL, east_bank, place
from youdu_props import cord, mooring_line, pendant, screen
from youdu_quay import MOORINGS


HALF_LENGTH = 6.32
PROFILE = ((-.74, .55), (-.56, .72), (-.34, .87), (-.10, .96), (.15, 1.04), (.38, 1.13), (.64, 1.17))
CLEATS = ((4.94, .82, .84), (-4.97, .85, .83))


def beam_at(t):
    return 1.42 * (.26 + .74 * (1 - t * t) ** .67)


def hull(collection, m):
    stations = np.linspace(-1, 1, 52)
    section = [(-breadth, z) for z, breadth in PROFILE] + [(breadth, z) for z, breadth in reversed(PROFILE)]
    count = len(section)
    vertices = [(t * HALF_LENGTH, u * beam_at(t), z + .29 * abs(t) ** 4) for t in stations for u, z in section]
    faces = [(j + i, j + i + count, j + (i + 1) % count + count, j + (i + 1) % count)
             for j in range(0, len(vertices) - count, count) for i in range(count)]
    faces.extend((tuple(range(count)), tuple(reversed(range(len(vertices) - count, len(vertices))))))
    mesh_object("Closed planked hull spanning the waterline", vertices, faces, collection, m["plank"], "boat_hull")
    for side in (-1, 1):
        for z, breadth in PROFILE[1:]:
            points = [(t * HALF_LENGTH, side * (beam_at(t) * breadth + .012), z + .29 * abs(t) ** 4) for t in stations]
            cord("Raised boat strake seam", points, .029 if z < .60 else .073, collection, m["plank"])
    for y in np.linspace(-1.33, 1.33, 14):
        span = max(t for t in stations if beam_at(t) * 1.17 > abs(y))
        box("Separate worn deck board", (0, y, .662), (span * HALF_LENGTH * 1.97, .186, .075),
            collection, m["wood"], .012)
    for x, y, z in CLEATS:
        box("Mooring cleat on the deck", (x, y, z - .085), (.32, .18, .23), collection, m["wood"], .020)
        box("Crosspiece of the mooring cleat", (x, y, z + .024), (.42, .18, .064), collection, m["wood"], .018)


def cabin(collection, m):
    for x in np.linspace(-3.64, 3.67, 5):
        for side in (-1, 1):
            y = side * 1.16
            box("Cabin bearing post", (x, y, 1.63), (.178, .175, 1.98), collection, m["wood"], .018)
            box("Cabin hinged-spandrel block", (x, y, 2.57), (.338, .27, .28), collection, m["oldwood"], .019)
    for side in (-1, 1):
        rail("Open wooden deck railing", [(x, side * 1.31, .689) for x in np.linspace(-4.08, 4.08, 8)],
             collection, m["wood"], height=.56, thickness=.043)
        for x in (-3.35, -1.28, 1.20, 3.19):
            pendant("Silk lamp below the boat roof", (x, side * 1.47, 2.30), .38 if abs(x) > 2.9 else .30,
                    collection, m, energy=31)
    bow = group("Boat bow lattice", collection)
    for x in (-.54, .54):
        screen("Boat bow paper window", (x, 0, 1.65), (.98, 1.28), bow, m)
    place(bow, (3.37, 0, 0), math.pi / 2)
    screen("Side cabin window", (.16, .88, 1.62), (2.72, 1.27), collection, m, columns=11, facing=1)
    screen("Side cabin window", (-2.47, .88, 1.62), (1.17, 1.21), collection, m, facing=1)
    roof("Swept ceramic roof over the lantern boat", (0, 0, 2.76), (8.73, 3.96), .81, .28,
         collection, m["tile"], m["oldwood"])
    ridge_finials("Boat ridge ceramic tips", (0, 0, 3.78), 4.18, collection, m["tile"])


def build_boat(collection, moorings, m):
    boat = group("Moored festival tower boat", collection)
    hull(boat, m)
    cabin(boat, m)
    place(boat, BOAT_CENTER, BOAT_YAW)
    transform = Matrix.Translation(BOAT_CENTER) @ Matrix.Rotation(BOAT_YAW, 4, "Z")
    for cleat, y in zip(CLEATS, MOORINGS[1:3], strict=True):
        pier = (east_bank(y) + .17, y, QUAY_LEVEL + .32)
        mooring_line("Tied line between boat and quay bollard", transform @ Vector(cleat), pier,
                     .32 if cleat[0] > 0 else .26, moorings, m["rope"])
