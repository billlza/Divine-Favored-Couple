"""Eyelids that follow the gaze, and that shut.

The lids of the head base are shaped for eyes that look straight ahead in its own frame. Whenever the
eyes turn up or down from there, the lids have to go with them - and holding the head level is such a
turn, because the base's frame is tipped back: without it the upper lid hangs over the iris and white
shows underneath, and the face looks drowsy. The base has look-up and look-down shapes that move the
lids, not the eyeballs. ``follow`` finds how much of them a gaze needs: enough that the upper lid
crosses the iris where it does at rest.

The base's blink shapes are the same for every face, and they barely shut the base's own lids. A face
whose lids stand further apart does not shut with them: the eye shows through a slit. ``closure`` gives
each blink the extra travel that one face needs.

A style may shape the lids of the solved face: ``lowering`` brings the upper lid down over the iris and
``lift`` raises the outer corner. Both turn the skin about the centre of the globe, as ``closure`` does,
so that it slides over the eye and never into it. ``roll`` raises a roll of skin under the lower lid, the pretarsal
roll, out from the centre of the globe, below the lashes. ``shaping`` finds all three for a head at rest, once, and
the ``Shaping`` it returns applies them to that head in any expression.

Last, ``drape`` lays the lids over the eyes the renderer builds, whatever the expression has done to them.

Which lid a piece of skin goes with is told by the line through the two corners of the eye (``corner_line``): what lies
above it (``above_the_corners``) is the upper lid's, which a blink and a lowering turn, and what lies below it the lower
lid's. The make-up (``makeup``) keeps its lines above the eye and its flush below it by the same line.
"""
import math
from dataclasses import dataclass

import numpy as np

from . import ict, measure, posture
from .ease import smoothstep
from .paths import require

SIDES = ("L", "R")
STEPS = 40
# How far the edge of a shut upper lid passes the edge of the lower lid, in metres, midway between the corners.
CLOSED_OVERLAP = 0.0003
# The base's shapes move every vertex by up to a micrometre of noise; a vertex a shape moves no further it leaves alone.
STILL = 1.0e-6
# How much of the lid edge, in metres, a vertex of the lid above it takes its turn from.
SPREAD = 0.002
# How far outside an eye's surface the skin of the lids stays, in metres: about the film of tears a real lid glides
# on, and room for the subdivision the renderer gives the skin, which rounds the margin of a lid towards its lining.
EYE_GAP = 0.0003
# How far the push given to one vertex of a lid carries to the skin around it, in metres, so that the lid moves out
# as a sheet and keeps its thickness: about the thickness of a lid at its margin.
DRAPE_SPREAD = 0.0015
# Skin further off an eye's axis than this lies beside the globe, where the lining of the lids meets it by design.
DRAPE_ANGLE = math.radians(70.0)
# The furthest the skin may have to move. Half way through a blink, where the straight path of the blend shape
# cuts deepest, the lids of every head so far need up to 3.3 mm, the solved head with life-sized eyes 3.1 mm
# (journal, 2026-11-20, sixth round). An eye that stands further into its lids is too large for them to be laid
# over without changing their shape, and is refused rather than hidden.
DRAPE_LIMIT = 0.004
# The outside of the face and head, whose lids are laid over the eyes; and all the skin, the linings of the eyes and
# the mouth included, which moves with them.
FACE_STOP = ict.REGIONS["head_neck"][1]
SKIN_STOP = ict.REGIONS["eye_socket_R"][1]
# How far from the outer corner of an eye its lift (``lift``) reaches, in metres: the skin at the corner turns by the
# whole of it, and none this far away, along an S-curve whose steepest slope is 1.5 times the rise over this distance.
# The edge of the lids over the pupil, about 15 mm from the corner, stays where it is. The skin of the temple lies
# further from the eye than the corner does and moves up to a third further for the same turn, so the lift shears the
# skin by at most twice the rise over this distance: 0.39 at the largest rise a style may ask for
# (``proportion.CORNER_LIFT_MM``) on the smallest head and eyes, 2.35 mm at the base's size, and 0.36 is the most found
# on the base's heads. That is below the 0.6 a style's handle may shear it by (``proportion.HANDLE_SLOPE``), and the
# 0.75 that creased the base of the nostril.
LIFT_REACH = 0.012
# The line of sight of the level head, in the base's frame: the axis a lift turns the outer corner about.
LEVEL_SIGHT = posture.pitched(np.array([0.0, -1.0, 0.0]), -posture.LEVEL_PITCH)
# The roll under a lower lid (``roll``) rises from the line its lashes grow from, this ring of lid skin
# (``measure.lid_rings``), and falls away again ROLL_WIDTH below it, in metres at the base's size: below the pupil over
# the next three rings, highest on the second, and towards the corners, where the rings close in, as far as rings 11 and
# 12. It is laid on the lower halves of the rings out to ring ROLL_RINGS - 1, which lies a millimetre and a half and more
# further below the line than that all round on the base's heads. Along the lid it fades out towards both corners as
# this power of a sine.
LASH_RING = 3
ROLL_WIDTH = 0.005
ROLL_RINGS = 15
ROLL_TAPER = 1.5
# The face seen from the front: what lies in front of or behind a point is set aside.
FRONT = np.array([1.0, 0.0, 1.0])


def show(gauge, points, side, centre, elevation):
    """Upper and lower lid edge of one eye, above and below its pupil.

    They are seen along a gaze ``elevation`` radians above the base's forward axis.
    """
    return gauge.lid_show(posture.pitched(points, elevation), side, posture.pitched(centre, elevation))


def follow(model, gauge, points, elevation, blink=None):
    """Weights of the base's look-up or look-down shapes that carry the lids to a gaze ``elevation`` radians above its forward axis.

    ``points`` is the head at rest, in the base's frame and at the base's size, so that the shapes add to it as
    they are. ``blink`` gives each side's blink weight: lids that are closing follow the gaze less, and closed
    lids not at all, or they would no longer meet.
    """
    blink = blink or {}
    require(set(blink) <= set(SIDES), "Blink weights are given per side, L and R")
    if elevation == 0.0:
        return {}
    name = "eyeLookUp" if elevation > 0.0 else "eyeLookDown"
    weights = {}
    for side in SIDES:
        shape = f"{name}_{side}"
        require(shape in model.expression_names, f"The head base has no {shape} shape")
        delta = model.expression[model.expression_names.index(shape)]
        centre, _ = gauge.globe(points, side)
        rest, _ = show(gauge, points, side, centre, 0.0)

        def miss(weight, delta=delta, side=side, centre=centre, rest=rest):
            return show(gauge, points + weight * delta, side, centre, elevation)[0] - rest

        low, high = 0.0, 1.0
        # Looking up, the lid starts too low and the shape raises it; looking down it starts too high and the shape lowers it.
        rising = elevation > 0.0
        require((miss(low) < 0.0) == rising and (miss(high) > 0.0) == rising,
                f"The {side} lids cannot follow a gaze of {elevation:.3f} radians")
        for _ in range(STEPS):
            middle = 0.5 * (low + high)
            if (miss(middle) < 0.0) == rising:
                low = middle
            else:
                high = middle
        weights[shape] = 0.5 * (low + high) * (1.0 - float(blink.get(side, 0.0)))
    return weights


def closure(model, gauge, points, side):
    """Extra displacement of every vertex that, added to the ``side`` blink shape, shuts the lids of the head ``points``.

    ``points`` is the head at rest, in the base's frame and at the base's size; the result is added with the
    blink's own weight. The lids shut like a zip: the point of the upper edge a given share of the way from the
    inner corner to the outer one meets the point of the lower edge the same share of the way along. At full
    weight the upper lid turns further down over the eye, about the globe's left-right axis, until every point
    of its edge passes its partner by ``CLOSED_OVERLAP`` midway between the corners and by nothing at the
    corners. Wherever the blink shape already takes the edge that far, the lid is left alone. Every other vertex
    of the upper lid turns in proportion to how far the blink shape moves it, at the rate of the edge near it,
    so the brow, which the blink leaves where it is, does not turn. Turning about the globe keeps each vertex
    as far from the eye as the blink shape leaves it.
    """
    delta = _blink(model, side)
    shut = points + delta
    centre, _ = gauge.globe(points, side)
    upper, lower = _edges(gauge, points, side)
    along = measure.along(points, upper)
    target = np.interp(along, measure.along(points, lower), shut[lower, 2]) - CLOSED_OVERLAP * np.sin(np.pi * along)
    y, z = shut[upper, 1] - centre[1], shut[upper, 2] - centre[2]
    reach = np.hypot(y, z)
    require(bool(np.all(np.abs(target - centre[2]) < reach)), f"The {side} upper lid cannot reach the lower lid by turning about the eye")
    turn = np.maximum(np.arctan2(z, -y) - np.arcsin((target - centre[2]) / reach), 0.0)
    # The corners belong to the lower edge as well and are their own partners: whatever turn they show is rounding.
    turn[[0, -1]] = 0.0
    angle = _upper_lid(points, delta, side, upper, lower, turn)
    moving = angle != 0.0
    result = np.zeros_like(points)
    result[moving] = posture.swung(shut[moving], centre, angle[moving]) - shut[moving]
    return result


def lowering(model, gauge, points, side, drop):
    """How far each vertex of one eye's upper lid turns down about its globe's left-right axis, in radians, for the
    edge to come down by ``drop`` metres over the pupil, seen along the base's forward axis (``show``).

    ``points`` is the head at rest, in the base's frame and at the base's size. Along the edge the lid comes down by
    the square of a sine over half a turn from corner to corner: most towards the middle of the eye and less towards
    the corners, which stay where they are, so its arc flattens rather than the whole lid sinking, and it eases in from
    each corner rather than bending there. The rest of the upper lid turns with the stretch of edge nearest to it, as in
    a blink (``closure``), so that the brow stays where it is. Turning about the globe keeps every vertex as far from
    the eye as it was. ``posture.swung`` applies the angles.
    """
    require(side in SIDES, f"Unknown side {side}")
    require(0.0 <= drop < math.inf, f"A lid can only be lowered by a finite distance that is not negative, not {drop!r}")
    delta = _blink(model, side)
    if drop == 0.0:
        return np.zeros(len(points))
    centre, _ = gauge.globe(points, side)
    upper, lower = _edges(gauge, points, side)
    profile = np.sin(np.pi * measure.along(points, upper)) ** 2
    # Scaled so that the edge comes down by exactly ``drop`` where ``show`` reads it, over the centre of the globe.
    over_pupil = gauge.at_pupil(points, centre, upper, profile)
    require(over_pupil > 0.5, f"The {side} pupil does not lie over the middle half of its upper lid's edge")
    y, z = points[upper, 1] - centre[1], points[upper, 2] - centre[2]
    reach = np.hypot(y, z)
    target = z - drop * profile / over_pupil
    require(bool(np.all(np.abs(target) < reach)), f"The {side} upper lid cannot come down {1000.0 * drop:.2f} mm by turning about the eye")
    turn = np.arctan2(z, -y) - np.arcsin(target / reach)
    # The corners do not move: the profile is nothing there, and whatever turn they show is rounding.
    turn[[0, -1]] = 0.0
    return _upper_lid(points, delta, side, upper, lower, turn)


def lift(gauge, points, side, rise):
    """How far each vertex turns about ``LEVEL_SIGHT`` through the centre of one eye's globe, in radians, to raise the
    outer corner of its lids by ``rise`` metres on the level head.

    ``points`` is the head at rest, in the base's frame and at the base's size. Turned about the line of sight, the
    corner moves round the eye rather than off it, and both lids go with it, together, as do their lining and lashes:
    they still meet when they shut. The skin at the corner turns by the whole angle and none LIFT_REACH from it, which
    is far short of the middle of the face; the eyeball does not turn, though it lies within that reach.
    ``posture.turned`` applies the angles.
    """
    require(side in SIDES, f"Unknown side {side}")
    require(0.0 <= rise < math.inf, f"A corner can only be raised by a finite distance that is not negative, not {rise!r}")
    if rise == 0.0:
        return np.zeros(len(points))
    centre, _ = gauge.globe(points, side)
    upper, _ = _edges(gauge, points, side)
    corner = upper[-1]
    up = posture.pitched(np.array([0.0, 0.0, 1.0]), -posture.LEVEL_PITCH)
    # The corner turns on a circle about the axis: its height there is the sum of two terms in the angle turned.
    offset = points[corner] - centre
    across = offset - (offset @ LEVEL_SIGHT) * LEVEL_SIGHT
    level, rising = float(across @ up), float(np.cross(LEVEL_SIGHT, across) @ up)
    radius = math.hypot(level, rising)
    require(abs(level + rise) < radius, f"The outer corner of the {side} eye cannot rise {1000.0 * rise:.2f} mm by turning about the eye")
    phase = math.atan2(rising, level)
    # Two turns bring the corner to that height; the smaller keeps it beside the eye, the other swings it round to the
    # far side of the circle.
    angle = phase - math.copysign(math.acos((level + rise) / radius), phase)
    share = 1.0 - smoothstep(np.linalg.norm(points - points[corner], axis=1), 0.0, LIFT_REACH)
    share[slice(*ict.REGIONS[f"eyeball_{side}"])] = 0.0
    return angle * share


def roll(model, gauge, points, side, height):
    """How far each vertex moves, in metres, to raise a roll of skin ``height`` high under one eye's lower lid, the
    pretarsal roll: out along the ray from the centre of its globe.

    ``points`` is the head at rest, in the base's frame and at the base's size. Below the lid the roll rises from the
    line the lower lashes grow from (LASH_RING) and falls away to nothing ROLL_WIDTH below it, as the square of a sine
    over half a turn of the distance from the line, so that it leaves the line and the cheek without a crease; along
    the lid it fades out towards both corners as the ROLL_TAPER power of a sine over half a turn of the share of the
    line nearest. Its crest stands out ``height`` below the pupil, read across the face as ``Gauge.at_pupil`` reads the
    lids. The margin of the lids up to the lash line, the lashes, the lining, the upper lid and the eyeball stay where
    they are.
    """
    require(side in SIDES, f"Unknown side {side}")
    require(0.0 <= height < math.inf, f"A roll can only be raised by a finite height that is not negative, not {height!r}")
    offsets = np.zeros((len(points), 3))
    if height == 0.0:
        return offsets
    centre, _ = gauge.globe(points, side)
    rings = measure.lid_rings(model, side, ROLL_RINGS)
    line = rings[LASH_RING][1]
    below = np.unique(np.concatenate([lower[1:-1] for _, lower in rings[LASH_RING + 1:]]))
    distance, share = _nearest_on(points[below], points[line])
    outermost = float(distance[np.isin(below, rings[-1][1])].min())
    require(outermost >= ROLL_WIDTH,
            f"The roll under the {side} eye reaches past the {ROLL_RINGS} rings of lid skin it is laid on: the outermost comes "
            f"within {1000.0 * outermost:.2f} mm of the lash line, and the roll reaches {1000.0 * ROLL_WIDTH:.2f} mm below it")
    profile = np.zeros(len(points))
    profile[below] = (np.where(distance < ROLL_WIDTH, np.sin(np.pi * distance / ROLL_WIDTH) ** 2, 0.0)
                      * np.sin(np.pi * share) ** ROLL_TAPER)
    crest = max(gauge.at_pupil(points, centre, lower, profile[lower]) for _, lower in rings[LASH_RING + 1:])
    require(crest > 0.5, f"The roll under the {side} eye does not rise below its pupil")
    ray = points[below] - centre
    offsets[below] = (height * profile[below] / crest / np.linalg.norm(ray, axis=1))[:, None] * ray
    return offsets


def _nearest_on(points, path):
    """How far each of ``points`` lies from the polyline through ``path``, and how far along it the point of it nearest
    lies, as a share of its length from its first point."""
    start, step = path[:-1], np.diff(path, axis=0)
    length = np.linalg.norm(step, axis=1)
    require(bool(np.all(length > 0.0)), "Two points of a line lie in the same place")
    t = np.clip(np.einsum("psk,sk->ps", points[:, None, :] - start[None, :, :], step) / length ** 2, 0.0, 1.0)
    gaps = np.linalg.norm(points[:, None, :] - (start[None, :, :] + t[..., None] * step[None, :, :]), axis=-1)
    nearest = np.argmin(gaps, axis=1)
    rows = np.arange(len(points))
    run = np.concatenate([[0.0], np.cumsum(length)])
    return gaps[rows, nearest], (run[nearest] + t[rows, nearest] * length[nearest]) / run[-1]


@dataclass(frozen=True, eq=False)
class Shaping:
    """A style's shaping of the lids of one head, found on it at rest (``shaping``) and applied to it in any expression.

    For each side, in radians: how far each vertex turns down about the left-right axis through the centre of the
    globe, to lower the upper lid (``lowering``), and how far each turns about ``LEVEL_SIGHT`` through that centre, to
    raise the outer corner (``lift``); and the centre itself. And for both sides, in metres, how far each vertex moves
    to raise the roll under the lower lids (``roll``).
    """
    centres: dict
    lowering: dict
    lift: dict
    roll: np.ndarray

    def apply(self, points, blinks):
        """``points``, the head in an expression, in the frame and at the size the shaping was found at, with the roll
        under each lower lid raised, each upper lid lowered and each outer corner raised.

        ``blinks`` gives each side's blink weight, from 0 to 1. A blink takes its lid's lowering back as it shuts, so
        that the closure (``closure``) shuts a lowered lid as it does any other; the roll stays, as the lower lid barely
        moves in a blink. The roll is raised first, so that the turns carry it with the skin.
        """
        require(set(blinks) == set(SIDES) and all(0.0 <= blinks[side] <= 1.0 for side in SIDES),
                f"Lids are shaped with a blink weight from 0 to 1 for each side, L and R, not {blinks!r}")
        points = np.array(points, dtype=np.float64)
        require(points.shape == self.roll.shape, "The lids were shaped for another mesh")
        points += self.roll
        for side in SIDES:
            centre = self.centres[side]
            angle = self.lowering[side] * (1.0 - blinks[side])
            moving = angle != 0.0
            points[moving] = posture.swung(points[moving], centre, angle[moving])
            moving = self.lift[side] != 0.0
            points[moving] = posture.turned(points[moving], centre, LEVEL_SIGHT, self.lift[side][moving])
        return points


def shaping(model, gauge, points, drops, rise, crest):
    """The shaping (``Shaping``) that brings the upper lid of each eye of the head ``points`` at rest down by
    ``drops[side]`` over the pupil (``lowering``), raises the outer corner of each by ``rise`` (``lift``) and raises a
    roll under each lower lid that stands out ``crest`` below the pupil (``roll``): metres at the size of ``points``."""
    require(set(drops) == set(SIDES), f"A drop is given for each side, L and R, not for {sorted(drops)}")
    return Shaping(centres={side: gauge.globe(points, side)[0] for side in SIDES},
                   lowering={side: lowering(model, gauge, points, side, drops[side]) for side in SIDES},
                   lift={side: lift(gauge, points, side, rise) for side in SIDES},
                   roll=sum(roll(model, gauge, points, side, crest) for side in SIDES))


def _blink(model, side):
    shape = f"eyeBlink_{side}"
    require(side in SIDES, f"Unknown side {side}")
    require(shape in model.expression_names, f"The head base has no {shape} shape")
    return model.expression[model.expression_names.index(shape)]


def _edges(gauge, points, side):
    """The upper and lower lid edges of one eye on ``points``, each from the inner corner to the outer, which they share."""
    upper, lower = gauge.lids[side]
    corners = np.intersect1d(upper, lower)
    require(len(corners) == 2 and {upper[0], upper[-1]} == set(corners) == {lower[0], lower[-1]},
            f"The {side} lid edges do not run between two shared corners")
    sign = 1.0 if side == "L" else -1.0
    require(upper[0] == lower[0] and points[upper[0], 0] * sign < points[upper[-1], 0] * sign,
            f"The {side} lid edges do not run from the inner corner to the outer")
    return upper, lower


def corner_line(points, edge):
    """The line through the two corners of one eye's lids, on the face seen from the front: the outer corner, and the
    unit direction from the inner corner to it.

    ``edge`` is an edge of the lids or a half of a ring of lid skin (``measure.lid_rings``): a run of vertices from the
    inner corner to the outer.
    """
    inner, corner = points[edge[0]], points[edge[-1]]
    run = (corner - inner) * FRONT
    length = float(np.linalg.norm(run))
    require(length > 0.01, "The corners of the lid are not an eye's width apart")
    return corner, run / length


def above_the_corners(points, edge):
    """How far each of ``points`` lies above the line through one eye's corners (``corner_line``), on the face seen from
    the front, in metres: skin above the line goes with the upper lid and skin below it with the lower, whichever way a
    ring of lid skin bends round the corners.

    ``edge`` is as for ``corner_line``.
    """
    corner, run = corner_line(points, edge)
    # Square to that line, upwards.
    up = np.array([0.0, 0.0, 1.0]) - run[2] * run
    return ((points - corner) * FRONT) @ (up / np.linalg.norm(up))


def _upper_lid(points, delta, side, upper, lower, turn):
    """The turn of every vertex of one eye's upper lid, in radians, given the turn ``turn`` of each vertex of its edge.

    The upper lid is what the blink shape ``delta`` moves, on this eye's half of the face, above the line through the
    corners (``above_the_corners``); with the whole upper edge and none of the lower one. Each vertex of it turns in
    proportion to how far the blink moves it, at the rate of the stretch of edge nearest to it, averaged over about
    SPREAD, and never further than that stretch of edge does: the brow, which the blink leaves where it is, does not
    turn.
    """
    travel = np.linalg.norm(delta, axis=1)
    require(bool(np.all(travel[upper][turn > 0.0] > STILL)), f"The {side} blink shape leaves part of the upper lid edge where it is")
    rate = np.divide(turn, travel[upper], out=np.zeros_like(turn), where=turn > 0.0)
    sign = 1.0 if side == "L" else -1.0
    lid = (above_the_corners(points, upper) > 0.0) & (travel > STILL) & (points[:, 0] * sign > 0.0)
    lid[upper] = True
    lid[lower] = False
    # Each vertex takes the rate of the stretch of edge nearest to it, averaged over about SPREAD.
    squared = np.sum((points[lid][:, None, :] - points[upper][None, :, :]) ** 2, axis=-1)
    weight = np.exp(-(squared - squared.min(axis=1, keepdims=True)) / (2.0 * SPREAD ** 2))
    weight /= weight.sum(axis=1, keepdims=True)
    angle = np.zeros(len(points))
    angle[lid] = np.minimum(weight @ rate * travel[lid], weight @ turn)
    angle[upper] = turn
    return angle


def drape(points, eyes, linings):
    """``points`` with the lids laid over ``eyes``, a ``globe.Eye`` for each side in the frame of ``points``.

    The base's lids are shaped for its own eyeballs, and a blend shape moves each vertex in a straight line: part of
    the way through a blink or a squint a lid cuts into the globe, and a cornea drawn wider than life stands into the
    lids even at rest (journal, 2026-11-20, sixth round). Every vertex of the face in front of an eye that is less than
    EYE_GAP outside its surface moves out along the ray from the globe's centre until it is EYE_GAP outside. The skin
    around it moves out with it, by less the further away it is, so that the lid keeps its thickness and no crease
    forms where the push ends. ``linings`` gives each side's lining of the lids (``measure.lid_lining``): it lies
    inside the globe by design, so it is not pushed out of it, only carried along with the margin in front of it.
    """
    points = np.asarray(points, dtype=np.float64)
    require(set(eyes) == set(SIDES) == set(linings), "Both eyes and both linings are needed to lay the lids over them")
    result = points.copy()
    face = points[:FACE_STOP]
    for side in SIDES:
        eye = eyes[side]
        need = EYE_GAP - eye.clearance(face)
        exposed = eye.bearing(face) < DRAPE_ANGLE
        exposed[linings[side]] = False
        sources = np.nonzero(exposed & (need > 0.0))[0]
        if not len(sources):
            continue
        deepest = float(need[sources].max())
        require(deepest <= DRAPE_LIMIT, f"The {side} eye stands {1000.0 * deepest:.2f} mm into its lids; "
                                        f"they can be laid over no more than {1000.0 * DRAPE_LIMIT:.1f} mm")
        offset = points[:SKIN_STOP] - eye.centre
        distance = np.linalg.norm(offset, axis=1)
        # Beyond a few spreads of the furthest source the push has died away to nothing.
        near = np.nonzero(distance < float(np.linalg.norm(face[sources] - eye.centre, axis=1).max()) + 4.0 * DRAPE_SPREAD)[0]
        squared = np.sum((points[near][:, None, :] - face[sources][None, :, :]) ** 2, axis=-1)
        push = np.max(need[sources][None, :] * np.exp(-squared / (2.0 * DRAPE_SPREAD ** 2)), axis=1)
        result[near] += (push / distance[near])[:, None] * offset[near]
    return result
