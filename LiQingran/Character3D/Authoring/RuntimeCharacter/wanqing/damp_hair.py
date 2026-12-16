"""Clumps of wet hair for the mat, the table and the arm beneath the cheek.

The two postures share roots, parting and cut lengths. Only the fall from the
temples differs. Dimensions in the guide drawings are millimetres.
"""

import numpy as np
from lib import hairstyle, scene
from lib.paths import require
from mathutils.bvhtree import BVHTree

from . import geometry, gestures, hair_frames, rain_locks
from .binding import positions
from .loom import smooth

ROWS = 49
LENGTHS = (202, 297, 248, 376, 328, 391)
BUNDLES = 4
THREADS = 4
STRANDS = 2 * len(LENGTHS) * BUNDLES * THREADS


def guide(anchor, side, u, tucked):
    """Turn from the scalp onto the brow, then follow the cheek or drape across the curled fingers."""
    comb = [(anchor[0], anchor[1], anchor[2]), (anchor[0] + 3, anchor[1] + 10, anchor[2] - 2),
            (32 + 10 * u, 94 - 9 * u, 1632), (42 + 12 * u, 109 - 11 * u, 1609),
            (48 + 13 * u, 114 - 13 * u, 1586), (52 + 13 * u, 108 - 9 * u, 1561)]
    if not tucked:
        tail = [(50 + 14 * u, 104 - 10 * u, 1534), (47 + 18 * u, 103 - 8 * u, 1511),
                (51 + 14 * u, 96 - 6 * u, 1484), (54 + 12 * u, 94 - 7 * u, 1453),
                (52 + 20 * u, 99 - 9 * u, 1408), (55 + 27 * u, 115 - 9 * u, 1357),
                # The longest outer bundle clears the bias folds when she
                # leans forward. The final cut still follows the measured arc.
                (48 + 48 * u, 145 - 5 * u, 1302), (39 + 80 * u, 181 - 10 * u, 1222)]
    elif side < 0:
        tail = [(48 + 11 * u, 110 - 6 * u, 1534), (51 + 11 * u, 104 - 5 * u, 1507),
                (57 + 15 * u, 107 + 6 * u, 1484), (68 + 12 * u, 111 + 18 * u, 1468),
                (81 + 8 * u, 122 + 26 * u, 1451), (89 + 9 * u, 163 + 13 * u, 1438),
                (106, 203 + 6 * u, 1411 + 21 * u), (134, 228, 1380 + 55 * u),
                (177, 255, 1351 + 75 * u), (211, 289, 1320 + 89 * u)]
    else:
        tail = [(51 + 13 * u, 104 - 8 * u, 1534), (45 + 19 * u, 105 - 10 * u, 1505),
                (34 + 24 * u, 106 - 10 * u, 1472), (11 + 29 * u, 112 - 6 * u, 1442),
                (-21 + 28 * u, 116 + 17 * u, 1415), (-55 + 26 * u, 135 + 21 * u, 1391),
                (-76 + 13 * u, 180 + 9 * u, 1365), (-103 + 9 * u, 237, 1343),
                (-145, 276, 1318), (-180, 294, 1290)]
    drawing = np.asarray(comb + tail)
    # Rain has drawn the two shortest groups out of the sweep. One crosses
    # the inner arch, the other falls past the outer corner. Keep each lock
    # clear of the moving lashes and let its tip follow gravity on the bed.
    wet = smooth(.238, .055, u)
    if wet > 0:
        height = drawing[:, 2]
        arc = smooth(1644., 1594., height)
        fall = smooth(1588., 1482., height)
        depth = smooth(1637., 1588., height) * smooth(1419., 1525., height)
        lane = 28 * u
        curve = np.sin((height - 1537.) * .037 + u * 21. + side)
        if side < 0:
            x = 32 + lane + 4.9 * arc - 8.7 * fall + 5.7 * curve
        else:
            x = 15 + lane - 3.2 * arc + 24 * fall + 4.8 * curve
        drift = (26 * fall if tucked else 0.) * side
        drawing[:, 0] += (x - drift - drawing[:, 0]) * wet * arc
        drawing[:, 1] += (125.8 - 1.9 * side - drawing[:, 1]) * wet * depth
    return drawing * (side, -1, 1)


def part_over_eye(points, side, lane, lock, bundle, fibre):
    """Separate two soaked locks around the eye without sliding their roots."""
    x = points[1:, 0]
    z = points[1:, 2]
    crest = smooth(1635., 1585., z) * smooth(1430., 1513., z)
    phase = 2.39 * bundle + 1.44 * side + .63 * lock
    arc = (z - 1556.) * .047
    drift = 5.88 * np.sin(arc + phase) - 1.71 * np.cos(2 * arc + .76 * phase)
    drift += .39 * (fibre - 1.5) * np.cos(1.91 * arc + .54 * bundle)
    x += crest * drift * smooth(.305, .052, lane)
    if lock == 0:
        # The inner bundles divide around the open eye before curling
        # back towards the cheek. The two sides part at different angles.
        orbit = np.exp(-np.square((z - 1552.) / 31.))
        target = ((14., 19., 39., 45.) if side > 0 else (-39., -44., -46., -49.))[bundle]
        target += (fibre - 1.5) * .83 + side * 2.4 * np.cos(phase + arc)
        x += .95 * orbit * (target - x)


def cut(scalp, tucked):
    rng = np.random.default_rng(337)
    paths, lengths, radii = [], [], []
    for side in (-1, 1):
        for lock, length in enumerate(LENGTHS):
            for bundle in range(BUNDLES):
                lane = (lock + (bundle + .5) / BUNDLES) / len(LENGTHS)
                lane += rng.uniform(-.013, .013)
                end = length + rng.uniform(-32, 24) + 11 * side
                twist = rng.uniform(-1., 1.)
                bundle_width = .82 + .28 * np.sin(.77 + side + 2.67 * bundle) if lock < 2 else .83
                for fibre in range(THREADS):
                    x = 14 + 17 * lane + .53 * fibre
                    z = 1652 - 6 * lane + .81 * bundle - .37 * fibre
                    point, normal, _, _ = scalp.ray_cast((side * x / 1000, -.2, z / 1000), (0, 1, 0))
                    require(point is not None and normal.y < 0, "No frontal scalp under a wet strand")
                    anchor = np.array(point - .00024 * normal) * (1000 * side, -1000, 1000)
                    points = guide(anchor, side, lane, tucked)
                    t = np.arange(len(points))
                    loose = smooth(1., 5., t)
                    points[:, 0] += loose * (twist * 1.9 + 1.55 * np.sin(.85 * t + lock + side) +
                                             (fibre - 1.5) * (.67 + .42 * np.sin(t + lock)))
                    points[:, 1] += loose * (1.41 * np.sin(t * .86 + bundle) + .34 * fibre)
                    if lock < 2:
                        part_over_eye(points, side, lane, lock, bundle, fibre)
                    paths.append(points)
                    lengths.append(end + rng.uniform(-7, 7))
                    radius = rng.uniform(.21, .29) if fibre in (1, 2) else rng.uniform(.065, .147)
                    radii.append(radius * bundle_width)
    # Round the drawing without moving its ends. Sample along the same
    # measured length in both poses, including the broken, uneven tips.
    paths = np.asarray(paths)
    for _ in range(3):
        left, right = paths[:, :-1], paths[:, 1:]
        spans = np.stack((.75 * left + .25 * right, .25 * left + .75 * right), axis=2)
        paths = np.concatenate((paths[:, :1], spans.reshape(len(paths), -1, 3), paths[:, -1:]), axis=1)
    t = np.linspace(0., 1., ROWS)
    arc = hairstyle.arc_lengths(paths)
    require((arc[:, -1] > lengths).all(), "Damp guide shorter than the cut")
    sampled = hairstyle.resample(paths, arc, np.asarray(lengths)[:, None] * t) * .001
    width = .001 * hair_frames.wet_radii(np.asarray(radii), np.asarray(lengths), ROWS, THREADS)
    return sampled, width


def shelter_locks(collection, rig, strands):
    """The inner wet bundles hang together until she moves off the mat."""
    guides = strands.reshape(2, len(LENGTHS), BUNDLES, THREADS, ROWS, 3)
    points, uv = rain_locks.fallen(guides)
    count, rows, cols = points.shape[:3]
    start = np.arange(count * rows * cols).reshape(count, rows, cols)[:, :-1, :-1].ravel()
    corners = (start[:, None] + (0, cols, cols + 1, 1)).ravel()
    obj = scene.mesh_object(rain_locks.NAME, points.reshape(-1, 3), corners, np.arange(0, len(corners), 4),
                            collection, uv=uv.reshape(-1, 2)[corners])
    scene.assign(obj, collection.objects["Swept forelocks"].data.materials[0])
    gestures.attach(obj, rig, "head")


def attach(collection, rig, material):
    face = collection.objects["Qingran complexion"]
    scalp = BVHTree.FromPolygons(positions(face, shape="Basis").tolist(), [tuple(f.vertices) for f in face.data.polygons])
    for label in ("Upright", "Bed"):
        strands, radius = cut(scalp, label == "Bed")
        across = geometry.unit(np.cross(np.gradient(strands, axis=1), (0., 1., 0.)))
        hair = geometry.fibres(label + " Damp wisps", collection, strands, radius, material, across, padding=.00068)
        gestures.attach(hair, rig, "head")
        if label == "Upright":
            shelter_locks(collection, rig, strands)
