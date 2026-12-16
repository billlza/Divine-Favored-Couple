"""Sleeves drafted around the elbow and a pair of hands in a carrying pose."""
from dataclasses import dataclass
from itertools import pairwise

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from .clothing import border, repair
from .forms import TAU, Cords, smooth, unit
from .palms import hand


@dataclass(frozen=True)
class Carry:
    # Torso coordinates. Z offsets are below the eyes. The palm normal points inwards.
    elbow: tuple
    wrist: tuple
    fingers: tuple
    palm: tuple
    curl: tuple
    gather: float


# The first hand in each pair is the wearer's left.
CARRY = {
    "mender": (
        Carry((.274, -.094, -.433), (.168, -.32327, -.362), (-.924, -.132, .31),
              (0, 1, 0), (.1443, .5224, .330, .255, .369), .56),
        Carry((-.283, -.112, -.467), (-.168, -.30845, -.411), (.864, -.114, -.096),
              (0, 1, .54), (.2402, .2196, .0752, .0934, .2095), .49)),
    "porter": (
        Carry((.333, -.149, -.442), (.224, -.230, -.324), (-.817, .02, .626),
              (0, 1, 0), (.04, .6162, .5872, .8583, 1.0398), .58),
        Carry((-.367, -.067, -.468), (-.291, -.125, -.682), (.069, -.24, -.946), (1, -.18, 0), (0., .31, .31, .31, .31), .65)),
    "dyer": (
        Carry((.276, -.109, -.445), (.147, -.229, -.516), (-.84, -.493, -.027),
              (0, 0, 1), (-.2257, .1936, .1994, .3145, .5875), .49),
        Carry((-.292, -.131, -.462), (-.136, -.25, -.344), (.906, -.303, -.221),
              (0, 0, -1), (-.1164, .0387, .0397, .1868, .476), .59)),
}


def undercuff(person, palm, centre, direction, rim):
    """Turn the cuff around the wrist. A shallow return fold hides the end of the forearm."""
    tree = BVHTree.FromObject(palm, bpy.context.evaluated_depsgraph_get())
    # The outer cuff is cut on the bias. Project each spoke into the anatomical
    # section so it cannot leave the mesh at the far end of the forearm.
    spokes = rim - centre
    radial = unit(spokes - (spokes @ direction)[:, None] * direction)

    # Probe from the centre of the wrist outwards onto the actual smoothed hand.
    def row(axial, gap):
        origin = centre - axial * direction
        distances = [tree.ray_cast(origin, ray, .064)[3] for ray in radial]
        if any(d is None or d < .006 for d in distances):
            raise ValueError(f"Incomplete wrist section inside {palm.name}")
        return origin + (np.asarray(distances) + gap)[:, None] * radial

    inner = row(.006, .0028)
    angle = TAU * np.arange(len(rim)) / len(rim)
    fold = .00092 * np.sin(11 * angle) + .00067 * np.cos(5 * angle)
    rings = [rim]
    for t in (.13, .27, .42, .61, .80, .92):
        displacement = np.sin(t * np.pi) * (.0031 + fold)
        rings.append(rim + t * (inner - rim) + displacement[:, None] * direction)
    rings.extend([inner, row(.008, .0021), row(.010, .0019), row(.013, .0021)])
    person.cloth("Inner wrist binding", rings, person.pattern.under)
    # A loose backstitch just inside the piping, including the join on the underside.
    stitches = Cords(4)
    line = rings[2] + .00035 * direction
    for a, b in zip(line, np.roll(line, -1, axis=0), strict=True):
        stitches.length([a, .68 * b + .32 * a], .00046)
    stitches.emit(person, "Wrist backstitch", "flax")


def armhole(person, rings, coat):
    """Find the side seam on the worn coat. The inside of the elbow emerges much lower than the cap."""
    seam = []
    for line in rings.transpose(1, 0, 2):
        hits = []
        for a, b in pairwise(line):
            step = b - a
            length = np.linalg.norm(step)
            point = coat.ray_cast(a, step / length, length)[0]
            if point is not None:
                hits.append(point)
        if len(hits) != 1:
            raise ValueError(f"Expected one attachment to the coat, found {len(hits)}")
        seam.append(hits[0])
    border(person, "Shoulder welt", np.asarray(seam), .00148, person.pattern.coat)


def sleeve(person, sign, elbow, wrist, fingers, palm, coat):
    # A cubic centreline blends the elbow. Keep the last four rows aligned
    # with the wrist so the roll does not slice through the heel of the palm.
    shoulder = np.array((sign * (.115 if person.man else .106), -.016, person.h - .218))
    entry = shoulder + np.array((sign * .120, -.009, -.049))
    axis = unit(fingers)
    end = wrist - .015 * axis
    start = shoulder
    bent = elbow - np.array([sign * .021, .007, .014])
    control = np.array([start, entry, bent, elbow, end - .061 * axis, end])
    t = np.linspace(0, 1, 40)
    sections = np.array([1, 5, 10, 10, 5, 1], dtype=float)
    i = np.arange(6)
    basis = sections * (1 - t[:, None]) ** (5 - i) * t[:, None] ** i
    raw = basis @ control
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(raw, axis=0), axis=1))]
    arc = t * distance[-1]
    line = np.column_stack([np.interp(arc, distance, coord) for coord in raw.T])
    # Average along arc length. Rings normal to a tight elbow would meet
    # inside the fold. Let the turn begin and end further along the cloth.
    chord = np.gradient(line, axis=0)
    kernel = np.exp(-.5 * ((arc[:, None] - arc) / .074) ** 2)
    tangent = unit(kernel @ chord)
    theta = TAU * np.arange(40) / 40
    width = np.interp(t, [0, .17, .31, .56, .75, .88, .96, 1], [.042, .067, .069, .072, .063, .055, .047, .047])
    width *= 1.055 if person.man else 1.
    bend_rate = np.gradient(tangent, arc, axis=0)
    advance = np.sum(tangent * np.gradient(line, arc, axis=0), axis=1)
    trace = []
    transverse = np.array((0., -1., 0.))
    for j, along in enumerate(tangent):
        transverse = unit(transverse - along * np.dot(transverse, along))
        around = np.cross(along, transverse)
        way = np.cos(theta)[:, None] * transverse + np.sin(theta)[:, None] * around
        # Long ridges fall from the shoulder and gather into diagonal folds
        # at the crook of the arm. Spare fabric hangs below the elbow.
        u = t[j]
        fold = .0035 * np.sin(7 * theta + u * 11) + .0016 * np.cos(13 * theta + 2 * u)
        fold *= 1 - .57 * smooth(.84, .946, u)
        crease = np.sin(45 * u + 3.1 * np.sin(theta + sign * 5.3 * u)) + .28 * np.sin(63 * u + 5 * theta)
        ease = .0051 * crease * np.exp(-((u - .582) / .233) ** 2)
        fullness = smooth(.18, .54, u) * smooth(.95, .65, u)
        # On the insides of tight turns the radial offset cannot exceed
        # the local radius of curvature. Compress only that side of the fold.
        radius = width[j] + fold + ease
        curvature = np.maximum(way @ bend_rate[j], 0.) / advance[j]
        radius /= (1 + (radius * curvature / .86) ** 8) ** .125
        row = line[j] + radius[:, None] * way
        row[:, 2] -= .016 * fullness * np.maximum(0, -way[:, 2])
        trace.append(row)
    rings = np.array(trace)
    # End the underlayer inside the turn. Its former final course crossed the
    # inward return at the oblique side of the wrist.
    person.cloth("Carry sleeve", rings[:-3], person.pattern.jacket, ease=True)
    armhole(person, rings[:-3], coat)
    cuff = line[-5:, None] + (rings[-5:] - line[-5:, None]) * 1.041
    person.cloth("Turned cuff", cuff, person.pattern.under)
    border(person, "Cuff stitching", cuff[-1], .0023, person.pattern.waist)
    border(person, "Cuff seam", cuff[0], .00128, person.pattern.waist)
    undercuff(person, palm, end, axis, cuff[-1])
    if sign > 0 or person.man:
        repair(person, rings, (13, -5), (6, 8), person.pattern.patch)


def build(person, coat):
    for sign, pose in zip((1, -1), CARRY[person.pattern.role], strict=True):
        eye = np.array([0., 0., person.h])
        wrist = eye + pose.wrist
        palm = hand(person, sign, wrist, pose)
        sleeve(person, sign, eye + pose.elbow, wrist, pose.fingers, palm, coat)
