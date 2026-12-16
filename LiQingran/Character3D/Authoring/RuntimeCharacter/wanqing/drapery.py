"""Cloth cut specifically for the mat, under the bed, and at the table.

All three postures share the same shoulders and head. Coordinates here are in
the live rig's bind space. The straw mat is at SEAT; the camera marks place it in the room.
"""

from typing import NamedTuple

import bpy
import numpy as np
from lib import scene, texture
from lib.paths import require
from wanqing_hemp import CUTS, REPEAT, fabric
from wanqing_layout import (
    ACTOR_MARK,
    BED_HIDE,
    BED_PIVOT,
    BED_ROTATION,
    FLOOR,
    INCLINE,
    SEAT,
    STOOL_LEVEL,
    TABLE_LEVEL,
)

from . import folds, rain_folds, ravel, shelter_sleeve
from .loom import slope, smooth
from .mending import Needlework
from .surfaces import surface_maps, write_data

SLEEVE_ROWS = shelter_sleeve.ROWS
SLEEVE_COLUMNS = shelter_sleeve.COLUMNS


def rain_cloth(folder):
    """One dye, relief and moisture field for each cut of cloth."""
    for name, cut in CUTS.items():
        colour, height, roughness = fabric(cut)
        write_data(folder / f"{name}.png", texture.srgb(colour))
        surface_maps(folder, name, slope(height), roughness)


def tube_grid(name, collection, rings, materials, panels, *, close_top=False, opening=None):
    """Round a seam without sharing its UV. Each row may have its own fabric and a different circumference."""
    rows, count, _ = rings.shape
    require(rows > 1 and np.shape(panels) == (rows - 1,), f"Missing panels in {name}")
    folds.check_panels(rings, name)
    j, i = np.mgrid[0:rows - 1, 0:count]
    if opening is not None:
        # Cut before generating the face corners. The same selection drives
        # polygon winding, UVs and material slots on either bank of the tear.
        keep = np.ones(j.shape, dtype=bool)
        keep.ravel()[opening] = False
        j, i = j[keep], i[keep]
    next_i = (i + 1) % count
    corners = np.stack((j * count + i, j * count + next_i, (j + 1) * count + next_i, (j + 1) * count + i), axis=-1).ravel()
    # A whole number of repeats closes the visible seam. Work in metres
    # down the grain so the short return and the long body use the same yarn.
    run = np.linalg.norm(np.roll(rings, -1, axis=1) - rings, axis=2)
    repeats = max(1, round(np.median(run.sum(axis=1)) / REPEAT))
    advance = np.linalg.norm(np.diff(rings, axis=0), axis=2)
    length = np.r_[0., np.cumsum(np.median(advance, axis=1))] / REPEAT
    require(np.all(np.diff(length) > 0) and np.min(run) > 0, f"Collapsed fabric chart in {name}")
    u = np.stack((i, i + 1, i + 1, i), axis=-1).ravel() * repeats / count
    v = length[np.stack((j, j, j + 1, j + 1), axis=-1).ravel()]
    points = rings.reshape(-1, 3)
    starts = np.arange(0, len(corners), 4)
    uv = np.column_stack((u, v))
    slots = np.asarray(panels)[j].ravel()
    if close_top:
        # A small flat-cut gusset bridges the dip between the two knees.
        # Give it its own planar chart instead of pinching the seam to a pole.
        edge = np.arange(count)
        cap = np.column_stack(((edge + 1) % count, edge, np.full(count, len(points)))).ravel()
        centre = .5 * (rings[0, 0] + rings[0, count // 2])
        spoke = rings[0] - centre
        area = np.cross(np.roll(spoke, -1, axis=0), spoke)[:, 2]
        require(np.min(area) > 1.e-10, f"Folded gusset or overlapping planar UVs in {name}")
        points = np.vstack((points, centre))
        uv = np.vstack((uv, .5 + (points[cap, :2] - centre[:2]) / REPEAT))
        slots = np.r_[slots, np.full(count, panels[0])]
        starts = np.r_[starts, len(corners) + 3 * edge]
        corners = np.r_[corners, cap]
    obj = scene.mesh_object(name, points, corners, starts, collection, uv=uv)
    for material in materials:
        obj.data.materials.append(material)
    obj.data.polygons.foreach_set("material_index", slots.astype(np.int32))
    return obj


def bed_clearance(points):
    """World height above the planks with the actor lying on her side."""
    rotation = BED_ROTATION[1]
    return BED_HIDE[2] - np.sin(rotation) * points[..., 0] + np.cos(rotation) * (points[..., 2] - BED_PIVOT[2]) - FLOOR


def settle(points, fall, margin=.003, loft=None):
    """In the side-lying pose gravity is mainly in -X in actor space."""
    height = bed_clearance(points)
    desired = np.maximum(margin, height - fall)
    if loft is not None:
        corner = height - fall - margin
        compressed = loft ** 2 / (loft + np.maximum(0., loft - corner))
        desired = margin + np.where(corner < loft, compressed, corner)
    points[..., 0] += (desired - height) / -np.sin(BED_ROTATION[1])


def loose_yarn(old):
    """The two lips of the split retain tufts of broken warp and a few threads spanning the opening."""
    edge, coordinates, rows = ravel.raw_edge(old.fabric)
    old.grid(edge, coordinates / REPEAT + (.34, .28), np.broadcast_to(rows, edge.shape[:2]), 0)
    rng = np.random.default_rng(7157)
    upper = ravel.ROW
    for point in np.arange(ravel.LEFT + .12, ravel.RIGHT, .254):
        for lip, direction in ((upper, 1), (upper + 1, -1)):
            j = point + rng.uniform(-.108, .108)
            length = .074 + .316 * rng.random() ** 1.34
            drift = .36 * np.sin(2.3 * point) + rng.uniform(-.36, .29)
            turn = rng.uniform(-.44, .42)
            old.stitch(lip + direction * np.array([-.13, -.033, .019, .53 * length, length]),
                       j + np.array([-.03, 0., .22 * drift, .6 * drift, drift + turn]),
                       np.array([-.00053, .00029, .00043, -.00016, rng.uniform(-.00111, .00042)]),
                       np.array([.00020, .00027, .000245, .000149, .000061]))
    for j in (ravel.LEFT + .49, ravel.LEFT + 1.07, ravel.RIGHT - .84, ravel.RIGHT - 4.53):
        old.stitch(upper + np.array([-.25, -.06, .31, .56, .904, 1.2]),
                   j + np.array([.08, .0, .09, .11, -.04, .09]),
                   np.array([-.0004, .00042, -.00046, -.00058, .00027, -.0005]), .00024)


class SeatedSkirt(NamedTuple):
    cloth: bpy.types.Object
    repair: bpy.types.Object
    knee: bpy.types.Object
    light: np.ndarray


def seated_skirt(collection, material, repair, *, hidden):
    """Cut the skirt over both knees. The skin and the split share a different drape in each pose."""
    rows, count = 62, rain_folds.SKIRT_COLUMNS
    theta = np.arange(count) * (2 * np.pi / count)
    s, c = -np.sin(theta), np.cos(theta)
    # z, half-width, front, back. The skirt rolls away from each knee under gravity into the side pleats.
    contour = np.array([[1.354, .014, -.279, -.265], [1.353, .078, -.293, -.248],
                        [1.325, .130, -.332, -.201], [1.271, .153, -.364, -.156],
                        [1.161, .167, -.384, -.096], [1.104, .176, -.411, .044],
                        [1.057, .184, -.428, .098], [.971, .197, -.457, .136],
                        [.874, .212, -.529, .167], [.816, .236, -.583, .185], [SEAT + .005, .257, -.616, .20]])
    parameter = np.linspace(0, len(contour) - 1, rows)
    profile = np.stack([np.interp(parameter, np.arange(len(column)), column) for column in contour.T], axis=1)
    rings = []
    for i, (z, width, front, back) in enumerate(profile):
        t = i / (rows - 1)
        pleats = np.sin(theta * 15 + np.sin(5 * theta) + t * 3.1) + .5 * np.sin(theta * 26 - t * 5)
        pleats *= (.0007 + .014 * t ** 1.23) * smooth(.008, .23, t)
        x = (width + pleats) * s
        saddle = np.exp(-(x / .038) ** 2) * (1 - smooth(.16, .63, t))
        y = (front + back) * .5 - ((back - front) * .5 + pleats) * c + .025 * saddle * c * smooth(.04, .25, t)
        # Behind the knees the fabric dips into the lap. Pull the bottom edge down to the wet mat.
        h = z - .052 * saddle - .016 * np.maximum(0, -c) * (1 - t) * smooth(.04, .20, t)
        h += .019 * np.tanh(x / .056) * (1 - t) ** 2
        h += .012 * np.sin(theta * 6 + t * 7) * t ** 2
        rings.append(np.stack([x, y, np.maximum(h, SEAT + .004)], axis=-1))
    # Keep the pooled edge on the ground when the figure leans over her knees.
    points = np.array(rings)
    tilt = 0 if hidden else INCLINE * smooth(1.135, .85, points[:, :, 2])
    y = points[:, :, 1]
    z = points[:, :, 2] - SEAT
    points[:, :, 2] = SEAT + z * np.cos(tilt) - y * np.sin(tilt)
    points[:, :, 1] = y * np.cos(tilt) + z * np.sin(tilt)
    for _ in range(4):
        points[1:-1] = .5 * points[1:-1] + .25 * (points[:-2] + points[2:])
    rain_folds.gather(points, rain_folds.knees(rows, theta))
    if hidden:
        # The lower half of the skirt pools sideways instead of repeating the vertical seat.
        fall = .051 + .157 * smooth(1.29, .88, points[:, :, 2])
        settle(points, fall, loft=.016)
        x = points[:, :, 0]
        press = smooth(1.043, 1.164, points[:, :, 2]) * smooth(-.384, -.285, points[:, :, 1])
        x += press * .016 * np.logaddexp(0, (-.123 - x) / .016)
        points[:, :, 1] += .012 * smooth(-.056, .034, x) * smooth(1.052, 1.125, points[:, :, 2])
    else:
        y = points[:, :, 1]
        gather = smooth(.96, 1.09, points[:, :, 2])
        y += .079 * gather * smooth(-.063, -.326, y)
        points[:, :, 0] *= 1 - .158 * gather
    y = points[:, :, 1]
    # Ease the cloth back from the chest, leaving the waist tucked beneath the tunic.
    lap = -.167 + .344 * smooth(1.145, 1.006, points[:, :, 2])
    y -= .020 * np.logaddexp(0., (y - lap) / .020)
    # Ease the deep fold where the skirt meets the lower edge of the robe.
    waist = smooth(-.264, -.191, y) * smooth(1.015, 1.08, points[:, :, 2]) * smooth(1.186, 1.136, points[:, :, 2])
    for _ in range(4):
        middle = points[1:-1]
        adjacent = np.roll(middle, -1, axis=1) + np.roll(middle, 1, axis=1) + points[2:] + points[:-2]
        middle += .15 * waist[1:-1, :, None] * (adjacent - 4 * middle)
    seam = rain_folds.hem(rows, theta)
    if hidden:
        seam *= smooth(.014, .049, bed_clearance(points))
    rain_folds.gather(points, seam)
    label = "Bed" if hidden else "Storm"
    knee, chart = ravel.backing(points)
    h, w = knee.shape[:2]
    start = np.arange(h * w).reshape(h, w)[:-1, :-1].ravel()
    corners = (start[:, None] + (0, 1, w + 1, w)).ravel()
    leg = scene.mesh_object(label + " knee", knee.reshape(-1, 3), corners, np.arange(0, len(corners), 4),
                            collection, uv=chart.reshape(-1, 2)[corners])
    points = ravel.bend(points)
    cloth = tube_grid(f"{label} gathered skirt", collection, points, [material], np.zeros(rows - 1),
                      close_top=True, opening=ravel.opening(rows, count))
    old = Needlework(points)
    loose_yarn(old)
    old.patch(48.2, 9.4, 4.2, 6.5)
    old.running(rows - 4.8, .0079, .73)
    patch, _ = old.piece(f"{label} patched hem", collection, repair)
    return SeatedSkirt(cloth, patch, leg, ravel.exposure(points, knee))


def lap(collection, material):
    """The front panel passes below the table apron, over her knees and falls in soft pleats.
    Its back turns under on the stool. No standing shins extend through the planks."""
    seat = STOOL_LEVEL - ACTOR_MARK[2] + .001
    ground = FLOOR - ACTOR_MARK[2] + .003
    contour = np.asarray([
        (1.132, .111, -.114, .042), (1.084, .116, -.119, .043),
        (1.053, .132, -.145, .059), (.988, .151, -.164, .095), (.883, .173, -.193, .148), (.744, .189, -.226, .167),
        (.732, .196, -.405, .162), (.717, .207, -.555, .125),
        (.706, .216, -.566, .051), (seat, .219, -.578, -.056),
        (seat - .009, .222, -.581, -.226), (.592, .225, -.566, -.296),
        (.497, .227, -.551, -.268), (.374, .226, -.55, -.21),
        (ground, .258, -.587, -.125)])
    theta = np.linspace(0, 2 * np.pi, 144, endpoint=False)
    rows = 74
    sample = np.linspace(0, len(contour) - 1, rows)
    rings = []
    for i, (z, width, front, back) in enumerate(np.stack(
            [np.interp(sample, np.arange(len(column)), column) for column in contour.T], axis=1)):
        t = i / (rows - 1)
        ripple = (.002 + .007 * t) * (np.sin(15 * theta + t * 1.8) + .44 * np.sin(34 * theta - 1.4 * t))
        x = -(width + ripple) * np.sin(theta)
        y = .5 * (front + back) - (.5 * (back - front) + ripple) * np.cos(theta)
        saddle = np.exp(-(x / .038) ** 2) * np.exp(-((t - .425) / .16) ** 2)
        z = z + .0022 * np.sin(8 * theta + t * 4) - .009 * saddle * np.maximum(0, np.cos(theta))
        rings.append(np.column_stack((x, y, z)))
    rings = np.asarray(rings)
    for _ in range(4):
        rings[1:-1] = .5 * rings[1:-1] + .25 * (rings[:-2] + rings[2:])
    return tube_grid("Supper lap", collection, rings, [material], np.zeros(rows - 1))


def sleeve(collection, materials, label, side, wrist, elbow, cap, repair):
    """Press the sleeve against the room before adding repairs and both rows of binding stitches."""
    rows = SLEEVE_ROWS
    sign = 1 if side == "L" else -1
    rings, lining, tension = shelter_sleeve.cut(label, side, wrist, elbow, cap)
    outer = rings[:rows]
    if label == "Bed":
        tension *= smooth(.022, .075, bed_clearance(outer))
    rain_folds.gather(outer, tension)
    panels = np.zeros(rows - 1, dtype=int)
    panels[-11:-4] = 1
    panels[-4:-3] = 2
    panels[-3:] = 1
    panels = np.r_[panels, 2, 1, 1, 1, 1]
    if label == "Bed":
        distance = np.arange(len(rings)) / (rows - 1)
        drop = .004 * smooth(.1, .33, distance) * (1 - smooth(.77, .97, distance))
        settle(rings, drop[:, None], margin=.012, loft=.020)
        settle(lining, 0., margin=.012, loft=.020)
    elif label == "Taking":
        surface = TABLE_LEVEL - ACTOR_MARK[2] + .007
        for part in (rings, lining):
            apron = smooth(-.177, -.229, part[:, :, 1])
            part[:, :, 2] += apron * .009 * np.logaddexp(0., (surface - part[:, :, 2]) / .009)
    bag = tube_grid(f"{label} hanging sleeve {side}", collection, rings, materials, panels)
    cuff = tube_grid(f"{label} turned cuff {side}", collection, lining, materials,
                     np.array([1] * 7 + [2, 1, 1, 2, 1]))
    old = Needlework(rings)
    old.running(rows - 5.60, .0065, sign)
    old.running(rows - 1.68, .0056, sign + 2.)
    if side == "R":
        old.patch(34.7, 3.2, 4.9, 9.4)
    else:
        # An earlier, narrower darn reaches up to the trim.
        for i, row in enumerate(np.arange(35., 40., .42)):
            old.stitch(row + np.array([-.13, -.02, .07]), np.array([32., 33., 34.]) + .19 * np.sin(i),
                       np.array([-.0006, .0016, -.0006]), .00054)
    old.frayed_edge(rows - 1, 4 if side == "R" else 38, 311 if side == "R" else 776)
    patch, coordinates = old.piece(f"{label} mended sleeve {side}", collection, repair)
    return bag, cuff, patch, coordinates
