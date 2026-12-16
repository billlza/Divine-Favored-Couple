"""Cut the everyday coats, crossed collars, sash, pleated skirts and bound trousers in metres."""

from itertools import pairwise

import numpy as np
from mathutils.bvhtree import BVHTree

from . import lapels
from .forms import TAU, Cords, smooth, unit


def horizontal(levels, columns, ripple=0, phase=0):
    """An elliptical cross section at each height, from skirt hem to waist or coat tail to collar."""
    z, x, y, width, depth = np.array(levels).T
    a = np.arange(columns) * (TAU / columns)
    waviness = np.sin(9 * a + phase + z[:, None] * 3.1) + .48 * np.cos(15 * a - 2 * phase - z[:, None] * 7)
    fold = np.asarray(ripple).reshape(-1, 1) * waviness
    return np.stack(np.broadcast_arrays(x[:, None] + (width[:, None] + fold) * np.sin(a),
                                        y[:, None] - (depth[:, None] + fold) * np.cos(a), z[:, None]), axis=2)


def repair(person, rings, corner, extent, cloth):
    """Turn in the perimeter of a worn patch and gather the cloth with small running stitches."""
    row, column = corner
    height, width = extent
    down, around = np.meshgrid(row + np.arange(height + 1), column + np.arange(width + 1), indexing="ij")
    cols = rings.shape[1]
    u, v = down, around % cols
    to_next = rings[u, (v + 1) % cols] - rings[u, (v - 1) % cols]
    upwards = rings[u + 1, v] - rings[u - 1, v]
    normals = unit(np.cross(to_next, upwards))
    edge = np.minimum.reduce((down - row, row + height - down, around - column, column + width - around))
    gather = .00062 * np.sin(3.17 * down + .8 * around) + .00048 * np.cos(2.31 * around + .43 * down)
    depth = .0016 + smooth(0., 1.9, edge) * (.00068 + gather)
    patch = rings[u, v] + depth[..., None] * normals
    person.panel("Pieced linen", patch, cloth)
    thread = Cords(5)
    for side in (0, -1):
        for line, axis in ((patch[side], normals[side]), (patch[:, side], normals[:, side])):
            for j, (a, b) in enumerate(pairwise(line)):
                count = max(1, round(np.linalg.norm(b - a) / .0065))
                for k in range(count):
                    start = (k + .083) / count
                    end = (k + .71 + .103 * np.sin(7 * k + 3.41 * j)) / count
                    first, last = (a + s * (b - a) for s in (start, end))
                    crown = (first + last) / 2 + .00053 * (axis[j] + axis[j + 1])
                    thread.length((first, crown, last), (.00047, .00076, .00045))
    thread.emit(person, "Uneven running stitches", "flax" if cloth != "flax" else "clay")


def border(person, name, grid, width, dye):
    trim = Cords()
    trim.length(grid, width, closed=True)
    trim.emit(person, name, dye)


def standing_collar(person, neck, edge, angles):
    """Fit the return of the collar to the throat, leaving room to turn under the chin."""
    axis = np.stack((np.sin(angles), -np.cos(angles), np.zeros_like(angles)), axis=1)
    level = person.h - .117 - .009 * np.maximum(0., np.cos(angles + .19)) ** 4 - .0023 * np.cos(angles)
    centres = np.column_stack((np.zeros_like(angles), np.full_like(angles, -.014), level))
    # The top of the collar sits low in the neck turn. Leave another
    # angular sample on each side for the fraction of yaw visible here.
    reach = []
    for centre, radial in zip(centres, axis, strict=True):
        depths = [neck.ray_cast(centre - (0., 0., fall), radial, .093)[3] for fall in (0., .005, .010)]
        if None in depths:
            raise ValueError("Open section across the throat")
        reach.append(max(depths))
    wall = np.maximum.reduce([np.roll(reach, d) for d in (-1, 0, 1)])
    radius = wall.copy()
    for _ in range(6):
        radius = .5 * radius + .25 * (np.roll(radius, 1) + np.roll(radius, -1))
    radius = np.maximum(radius, wall - .00045)
    rim = centres + axis * (radius + .0058)[:, None]
    rings = [edge]
    for t in (.26, .54, .82, 1.):
        fold = .0018 * np.sin(np.pi * t)
        rings.append((1 - t) * edge + t * rim + fold * axis)
    for bias, rise in ((-.0007, .001), (-.002, .0014), (-.0031, .00076), (-.0033, -.0006), (-.0014, -.0095)):
        rings.append(rim + bias * axis + (0., 0., rise))
    person.cloth("Folded inner collar", rings, person.pattern.under)
    thread = Cords(4)
    seam = rings[3] + .00032 * axis
    for a, b in pairwise(np.vstack((seam, seam[0]))):
        thread.length((a, .34 * a + .66 * b), .00038)
    thread.emit(person, "Collar stitches", "flax")


def torso(person, neck):
    """One chart on the coat supplies the seam locations for lapels, cuffs, patches and waistband."""
    h, p = person.h, person.pattern
    broad = 1.125 if person.man else (1.035 if person.older else .986)
    foot = h * (.454 if person.man else .498)
    belt = h * .67
    # Height, half-width, front-to-back radius, offset from the hip.
    control = np.array([
        (foot, .216, .177, 0), (foot + .067, .201, .163, 0), (belt - .063, .174, .132, -.006),
        (belt - .038, .162, .117, -.011), (belt + .036, .154, .112, -.013), (belt + .057, .164, .12, -.016),
        (h - .291, .179, .137, -.019), (h - .226, .186, .122, -.022), (h - .194, .175, .108, -.024),
        (h - .170, .128, .082, -.022), (h - .150, .086, .072, -.021), (h - .133, .066, .058, -.014)])
    count = 88
    heights = np.linspace(foot, h - .133, 58)
    width, depth, drift = [np.interp(heights, control[:, 0], field) for field in control[:, 1:].T]
    # Soften the change of slope between the chest, shoulder and neck.
    for curve in (width, depth, drift):
        for _ in range(3):
            curve[1:-1] = .25 * (curve[:-2] + 2 * curve[1:-1] + curve[2:])
    angle = np.arange(count) * TAU / count
    drape = np.sin(15 * angle + 11 * heights[:, None] + 1.72 * np.cos(3 * angle))
    creases = .0035 * drape + .0019 * np.cos(8 * angle - heights[:, None] * 19)
    # The neckline and shoulder yoke are supported by turned cloth. Keep the
    # long folds below the neck instead of pleating the cut of the collar.
    creases *= (.18 + .82 * smooth(h - .181, h - .271, heights))[:, None]
    creases *= (1 - .84 * smooth(belt - .07, belt - .02, heights) * smooth(belt + .065, belt + .027, heights))[:, None]
    # Compression above the sash pushes out a few short diagonal ridges.
    lift = heights[:, None] - belt
    strain = np.exp(-((lift - .078) / .042)**2) * np.sin(angle + .14)**2
    creases += .0067 * strain * np.cos(147 * lift + 3.18 * np.sin(3 * angle) - 2.3 * np.cos(4 * angle))
    x = (width[:, None] * broad + creases) * np.sin(angle)
    y = drift[:, None] - (depth[:, None] + creases) * np.cos(angle)
    tail = smooth(foot + .071, foot, heights)[:, None]
    z = heights[:, None] + tail * (.007 * np.sin(3 * angle) + .003 * np.cos(13 * angle))
    body = np.stack((x, y, z), axis=2)
    coat = person.cloth("Work coat", body, p.jacket, seams=2, ease=True)
    border(person, "Mended coat hem", body[0], .0025, p.under)
    border(person, "Standing collar", body[-1], .0026, p.under)
    standing_collar(person, neck, body[-1], angle)

    # Fit the lapels, both sleeve seams and the carrying straps to the same
    # diagonal of each twisted quad that the walking renderer will receive.
    mesh = coat.data
    mesh.calc_loop_triangles()
    fabric = BVHTree.FromPolygons([v.co[:] for v in mesh.vertices], [f.vertices[:] for f in mesh.loop_triangles], all_triangles=True)
    lapels.bind(person, fabric, heights[-1], belt)
    sections = [(belt + dz, 0, -.01, broad * radius, depth) for dz, radius, depth in (
        (-.045, .193, .151), (-.036, .188, .144), (-.022, .179, .141),
        (.006, .174, .138), (.016, .178, .14), (.033, .177, .141), (.043, .18, .144))]
    sash = horizontal(sections, count, .001)
    sash[:, :, 2] += .009 * np.sin(2 * angle + .74) + .002 * np.sin(9 * angle + 1.86 * np.arange(len(sash))[:, None])
    person.cloth("Twice-wrapped sash", sash, p.waist)
    cord = Cords()
    for j in (0, -1):
        cord.length(sash[j], .0017, closed=True)
    cord.emit(person, "Sash selvedge", p.under)
    person.bead("Waist binding", (-.075, -.146, belt), (.032, .023, .019), p.waist)
    for sign in (-1, 1):
        t = np.linspace(0, 1, 15)[:, None]
        u = np.linspace(-1, 1, 7)
        run = -.071 + sign * .074 * t + .0165 * u
        front = -.171 - .067 * np.sin(1.9 * t) - .004 * np.cos(3 * u) + .027 * smooth(-.067, -.157, run)
        if person.older:
            front -= .031 * smooth(.01, .26, t)
        strip = np.stack((run, front, belt - (.236 + .043 * sign) * t + .005 * np.sin(7 * u)), axis=2)[::-1]
        person.panel("Frayed sash end", strip, p.waist)
        loose = Cords(4)
        for j, (a, b) in enumerate(pairwise(strip[0])):
            for k in range(5):
                index = 5 * j + k
                start = a + (b - a) * (.1 + .2 * k)
                length = .0092 + .0045 * np.sin(index * 1.62) + .0027 * np.cos(5 * index)
                curl = .00172 * np.sin(index * 2.13)
                loose.length([start, start + (.00051 * sign, curl, -.44 * length),
                              start + (.0012 * sign, curl * .25, -length)], (.00054, .00045, .00017))
        loose.emit(person, "Unravelled warp", p.waist)
    repair(person, body, (3, 72 if person.man else 6), (9, 6), p.patch)
    repair(person, body, (30, 41), (9, 7), "reed" if person.man else p.under)
    return fabric


def skirt(person):
    p = person.pattern
    start = .102 if person.older else .087
    z = np.linspace(start, .675 * person.h, 52)
    angle = np.arange(96) * (TAU / 96)
    t = ((z - start) / (z[-1] - start))[:, None]
    front = angle + .19 * t**2
    pleat = .0092 * np.cos(21 * front + .57 * np.cos(6 * angle)) + .0049 * np.cos(8 * angle - 2.1 * t)
    fold = pleat * (1 - .78 * t)
    x = (.219 - .056 * t - .031 * smooth(.69, 1, t) + fold) * np.sin(angle)
    y = (.172 - .047 * t - .035 * smooth(.64, 1, t) + fold) * -np.cos(angle) - .008 * t
    height = z[:, None] + (.0055 * np.sin(12 * angle) + .007 * np.cos(5 * angle)) * (1 - t)**3
    skirt = np.stack((x, y, height), axis=-1)
    person.cloth("Patched under-skirt", skirt, p.lower, seams=2, ease=True)
    border(person, "Turned skirt hem", skirt[0], .0038, p.patch)
    repair(person, skirt, (3, 15), (8, 9), p.coat)
    repair(person, skirt, (14, -14), (9, 7), "reed" if person.older else "walnut")
    repair(person, skirt, (5, 46), (5, 5), p.waist)
    if person.older:
        u = np.linspace(-.687, .714, 32)
        t = np.linspace(0, 1, 42)[:, None]
        fold = .0046 * np.cos(24 * u + 2.71 * t)
        radius = .202 + .012 * np.sin(4 * t) - .076 * smooth(.846, .976, t) + fold
        x = (.254 - .037 * t - .05 * smooth(.846, .976, t)) * np.sin(u)
        y = -.017 - radius * np.cos(u)
        z = .225 + (.67 * person.h - .225) * t + .004 * np.cos(23 * u) * (1 - t) ** 2
        apron = np.stack((x, y, z), axis=-1)
        person.panel("Madder-stained apron", apron, "clay")
        ribbon = Cords(6)
        for path in (apron[:, 0], apron[:, -1], apron[0]):
            ribbon.length(path, .002)
        ribbon.emit(person, "Apron binding", "reed")


def legs(person):
    for side in (1, -1):
        foot = np.array([side * (.107 if person.man else .083), -.031 * side if person.man else -.012 * side, 0])
        x, y, _ = foot
        if person.man:
            heights = np.linspace(.159, .848, 43)
            fit = np.interp(heights, [.159, .192, .26, .442, .473, .681, .848], [.055, .051, .083, .091, .083, .104, .081])
            sections = []
            for z, r in zip(heights, fit, strict=True):
                hip = smooth(.54, .75, z)
                sections.append((z, x * (1 - .089 * hip), y * (1 - hip) + .01 * z, r * .91, r * (1.22 - .21 * hip)))
            leg = horizontal(sections, 40, .004, side * 1.2)
            person.cloth("Loose trouser leg", leg, person.pattern.lower, ease=True)
            if side > 0:
                repair(person, leg, (15, -3), (7, 7), "walnut")
        puttees = horizontal([(z, x, y, r, r) for z, r in ((.057, .055), (.115, .042), (.168, .044), (.217, .041))], 32)
        person.cloth("Bound gaiter", puttees, "reed", cap=True)
        wraps = Cords(6)
        theta = np.linspace(0, 5 * TAU, 86)
        z = .076 + .119 * theta / theta[-1]
        r = .004 + np.interp(z, [.057, .115, .168, .217], [.055, .042, .044, .041])
        wraps.length(np.stack((x + r * np.sin(theta), y + r * np.cos(theta), z), axis=1), .0037)
        wraps.emit(person, "Gaiter ties", "walnut")
        size = 1 if person.man else .87
        rows = ((0, .047, .116, -.047), (.011, .052, .119, -.047),
                (.021, .052, .119, -.047), (.028, .049, .118, -.047))
        sole = horizontal([(h, x, y + depth, width * size, length * size) for h, width, length, depth in rows], 40)
        shoe = person.cloth("Woven sole", sole, "walnut", cap=True)
        shoe["ground_ring"] = 40
        upper = horizontal([(h, x, y + depth, width * size, length * size) for h, width, length, depth in (
            (.023, .05, .116, -.047), (.046, .052, .117, -.047), (.060, .049, .109, -.041),
            (.069, .048, .079, -.015), (.082, .047, .057, -.006), (.103, .046, .05, 0))], 40)
        person.cloth("Cloth shoe", upper, "ink", cap=True)
        border(person, "Hemp sole binding", sole[2], .0032, "flax")


def build(person, neck):
    fabric = torso(person, neck)
    legs(person)
    if not person.man:
        skirt(person)
    return fabric
