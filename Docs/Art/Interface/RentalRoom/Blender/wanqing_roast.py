"""Mahogany duck and a shorter, golden chicken for the two ends of the feast.

Coordinates below are sections in millimetres along the backbone, folded wings
and drumsticks. Only the lowest part of the skin is pressed flat by the dish.
"""

import math

import numpy as np
from wanqing_lacquer import smooth
from wanqing_platter import carve, upper_surface
from workshop import ellipsoid, empty, material, tube

DUCK = ((-46, 1, 27, .8, .86), (-44, 1, 27, 12, 8), (-36, 0, 29, 27, 18),
        (-25, -.5, 32, 36, 23), (-8, 0, 35, 38, 27), (14, 0, 36, 37, 29),
        (29, .3, 34, 32, 25), (41, 1, 31, 23, 19), (49, 1, 27, 14, 14),
        (54, 2, 24, 8.5, 9), (56, 3, 24, 1.5, 1.))
CHICKEN = ((-41, 0, 25, 1.2, .9), (-40, 0, 27, 18, 12), (-31, 0, 31, 34, 22),
           (-20, .2, 34, 40, 26), (1, -.4, 37, 41, 32), (14, -.5, 36, 38, 33),
           (27, 0, 35, 31, 30), (37, 1, 31, 24, 23), (42, 1, 27, 16, 14),
           (46, 0, 24, 8, 10), (47, 0, 23, .85, 1.))


def keel(x, y, z, theta):
    """Full breasts, a shallow central groove and fine ripples on the turned skin."""
    top = np.maximum(0., -np.cos(theta))
    seam = np.exp(-((y + .002 * np.sin(103 * x)) / .0037) ** 2)
    fullness = np.exp(-((np.abs(y) - .013) / .012) ** 2)
    z += top * (.0016 * fullness - .00112 * seam) * smooth((x + .028) * 31)
    z += .00036 * np.sin(143 * x + 218 * y) * np.cos(210 * x - 131 * y) * top
    y += .00048 * np.sin(332 * x + 93 * y) * np.sin(theta) ** 3


def limb(plate, name, glaze, side, drawing, *, turn=0.):
    path = [(x, side * y, z + turn, width, depth) for x, y, z, width, depth in drawing]
    return carve(plate, name, glaze, path, sides=26, steps=4)


def tuck(plate, dark, side, glaze, edge):
    lift = 1.3 if side < 0 else 0.
    if dark:
        leg = [(-23, 23, 29, 3, 4), (-28, 30, 31, 14, 16), (-36, 33, 31, 15, 13.5),
               (-45, 30, 29, 11.5, 11), (-52, 25, 29, 7, 8), (-61, 18, 31, 4.2, 5),
               (-65, 15, 32, 4.4, 4.4), (-66, 14, 32, 1.4, 1.4)]
        wing = [(31, 20, 39, 3, 5), (29, 25, 40, 10, 11), (18, 33, 36, 10, 11.4),
                (4, 39, 30, 9, 9.6), (-9, 42, 27, 7, 7), (-17, 42, 27, 2, 2)]
    else:
        leg = [(-13, 24, 33, 5, 5), (-19, 33, 35, 13, 18), (-30, 37, 34, 15, 19),
               (-38, 36, 35, 14, 14), (-45, 29, 38, 9, 11), (-54, 17, 42, 5, 6),
               (-58, 12, 43, 5, 5), (-60, 10, 43, 1.7, 1.7)]
        wing = [(33, 12, 37, 4, 3), (29, 22, 40, 9, 13), (21, 33, 37, 12, 12),
                (11, 39, 34, 10, 11), (1, 41, 30, 6, 8), (-10, 43, 28, 2, 1)]
    limb(plate, "Roast leg", glaze, side, leg, turn=lift)
    end = ((-4, .7, .6), (-3, .7, 3.2), (-1, .6, 4.9), (1, .1, 4), (3, 0, 3))
    joint = [(leg[-2][0] + dx, leg[-2][1] + dx * .71, leg[-2][2] + dz, r, r) for dx, dz, r in end]
    limb(plate, "Foot joint", edge, side, joint, turn=lift)
    limb(plate, "Folded wing", glaze, side, wing, turn=-lift)
    joint_x, _, joint_z, _, _ = wing[-1]
    wingtip = [(joint_x - 1, 41, joint_z, 1.6, 2.), (joint_x, 42, joint_z, 5.6, 6.6),
               (joint_x + 6, 44.4, joint_z - 1, 6.8, 5.8), (4, 44.3, 24, 5., 4.5),
               (13, 41, 24, 4.1, 3.6), (19, 37, 24, 1.3, 1.2)]
    limb(plate, "Toasted tip", edge, side, wingtip, turn=-lift)


def lacquer(plate, breast):
    """Narrow runs cling to the curved skin. The two paths on the near flank face the player."""
    surface = upper_surface(breast)
    drops = ((-.010, -.019, .038, .002, .00074), (-.012, -.034, .008, -.002, .0011),
             (.005, .024, -.014, -.001, .002), (.002, -.023, -.019, -.001, .0014))
    for lane, (start, end, x, drift, curl) in enumerate(drops):
        path, widths = [], []
        for t in np.linspace(0., 1., 33).tolist():
            px = x + drift * t + curl * math.sin(8 * t + lane)
            py = start + (end - start) * t
            path.append((px, py, surface(px, py)))
            widths.append(.00041 * (.87 - .27 * math.cos(10 * t)) * (.6 + t))
        tube("Lacquer trail", path, widths, "Amber glaze", plate, 9, guide=(1, 0, 0))
        if lane < 2:
            # Follow the same sampled path on the game mesh, with a stationary
            # bead just below the crown when reduced motion is enabled.
            holder = empty(f"GlazeTrack{lane}", parent=plate)
            for i, point in enumerate(path[::2]):
                empty(f"Amber{lane}_{i}", point, holder).empty_display_size = .0003
            ellipsoid(f"GlazeDrop{lane}", path[22], (.00146, .00182, .00195), "Amber glaze", holder, 20, 12)
        else:
            ellipsoid("Beading oil", path[-1], (.00103, .00116, .00135), "Amber glaze", plate, 16, 9)


def finish():
    material("Amber glaze", (.244, .053, .0041), .146, .092)


def serve(plate, dark):
    glaze, edge = ("Glazed amber", "Roast chestnut") if dark else ("Braised skin", "Glazed amber")
    breast = carve(plate, "Caramelised roast", glaze, DUCK if dark else CHICKEN, sides=64, steps=7, deform=keel, repeats=3)
    for sign in (-1, 1):
        tuck(plate, dark, sign, glaze, edge)
    if dark:
        lacquer(plate, breast)
