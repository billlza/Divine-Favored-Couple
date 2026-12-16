"""Strand groom for look development: a full fringe, face-framing locks, a top knot and loose back hair.

Everything is generated from the head itself: roots are sampled on the scalp
region, and each strand follows a styled path expressed around the cranium
centre so that it stays outside the skin and off the eyes. Free-hanging lengths are kept off the
neck and shoulders with a slice-wise body outline. The style, which section
of the scalp each root grows in, and how the side locks are cut and the back hair is laid
below the jaw, are in ``lib/hairstyle.py``; the head as the hair
meets it, a table of radii round the cranium centre, is in ``lib/headtable.py``.
"""
import copy
import math
from dataclasses import dataclass

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import globe, hairstyle, headtable, ict, measure, strands
from .ease import smoothstep
from .hairstyle import Style
from .headtable import angles, direction, unit
from .paths import require

EXTERIOR_STOP = ict.REGIONS["head_neck"][1]
# Fringe hair that its frizz takes back into the head is moved out until it lies this far outside it (metres at life size).
HEAD_CLEARANCE = 0.0005
# The frizz takes in stray hairs and no more. On the heads of styles G and H, in every pose and with every gaze the
# fifth gate renders them in, 0.12 to 0.21% of the fringe's points are moved back out; on the other styles and the
# starting heads, at the tests' density, with other seeds and with 30 wisps and more, 0.04 to 0.32%, the furthest by
# 11.6 mm at life size. A fringe of which more than HEAD_MOVED_SHARE would have to move, three times the most measured,
# was not laid on the head: one gathered into 20 wisps or fewer is drawn through the forehead by the gathering itself,
# up to 1.7% of its points with 20 wisps and 5% with 10. Nor was one with a point that would have to move further than
# HEAD_MOVED_FURTHEST (metres at life size): of 40 million stray hairs drawn as the frizz draws them, over a fringe
# 2 mm nearer a flat head than it is laid, the furthest would have to move 18.8 mm (journal, 2026-11-21).
HEAD_MOVED_SHARE = 0.01
HEAD_MOVED_FURTHEST = 0.020
# The body axis is centred in the neck pass by pass until a pass moves it less than this (metres at life size).
AXIS_SETTLED = 1e-6
AXIS_PASSES = 4
# Hair is kept off the neck and shoulders only below this height above the jaw (metres at life size).
CLEARED_ABOVE_JAW = 0.02


@dataclass(frozen=True)
class Knot:
    """Where the top knot sits and how large it is, in metres: what the crown hair is drawn to and the ornaments hold."""
    base: np.ndarray        # where the knot's axis leaves the scalp
    axis: np.ndarray        # unit direction of that axis, out of the head
    centre: np.ndarray      # centre of the squashed sphere the knot's hair winds round
    radius: float           # the sphere's radius across the axis
    height: float           # its half-height along the axis


@dataclass(frozen=True)
class Moved:
    """How many points of a strand set were moved to keep them out of the head or off the eyes, and the furthest one
    was moved, in metres."""
    points: int
    furthest: float

    @staticmethod
    def of(moves):
        """What ``moves``, how far each point of a strand set was moved, adds up to."""
        return Moved(points=int(np.count_nonzero(moves)), furthest=float(np.max(moves, initial=0.0)))


@dataclass(frozen=True, eq=False)
class Groom:
    """What ``build`` makes: every strand set by name, as ``(positions (S, P, 3), radii (P,))``; the top knot the
    crown hair is drawn into, which the ornaments are made to hold; how far strands were moved: the fringe's out
    of the head where its frizz took them in (``off_head``), and every set's off the eyes (``off_eyes``); and the clumps
    the fringe, the side locks, the loose back hair and the tail were drawn into (``clumps``, ``hairstyle.Clumps``),
    which the crown and the knot, combed and wound whole, have not."""
    strands: dict[str, tuple[np.ndarray, np.ndarray]]
    knot: Knot
    off_head: dict[str, Moved]
    off_eyes: dict[str, Moved]
    clumps: dict[str, hairstyle.Clumps]


def _slerp(a, b, t):
    """Great-arc interpolation; ``a`` (S, 3), ``b`` (S, 3), ``t`` (P,) -> (S, P, 3)."""
    omega = np.arccos(np.clip((a * b).sum(axis=-1), -1.0, 1.0))[:, None]
    t = t[None, :]
    close = omega < 1e-4
    sine = np.where(close, 1.0, np.sin(omega))
    # Nearly coincident directions interpolate linearly; the spherical weights are 0/0 there.
    from_a = np.where(close, 1.0 - t, np.sin((1.0 - t) * omega) / sine)
    from_b = np.where(close, t, np.sin(t * omega) / sine)
    return from_a[..., None] * a[:, None, :] + from_b[..., None] * b[:, None, :]


class HeadField(headtable.HeadTable):
    """The head's table (``headtable.HeadTable``), its skin measured by rays cast from the cranium centre, and the body
    outline below the jaw."""

    def __init__(self, model, points, scale, ears, eyes):
        """``ears`` is the ear region's weight at every vertex, and ``eyes`` the eyes posed with ``points``, a
        ``globe.Eye`` for each side: hair lies over the ears, not through them, and keeps off the eyes.

        The eyes are kept off as the renderer builds them for this pose of the head and this gaze: hair laid on this field
        may come nearer an eye that turns another way.
        """
        triangles = exterior_triangles(model)
        self.tree = BVHTree.FromPolygons([Vector(p) for p in points], [tuple(int(i) for i in t) for t in triangles], all_triangles=True)
        eyeballs = {side: points[measure.globe_band(model.neutral, side)] for side in ("L", "R")}
        super().__init__(scale, self._skin(scale), points, ears, eyes, eyeballs)
        self.jaw = float(points[ict.LANDMARKS_68[8], 2])
        self.floor = float(points[:EXTERIOR_STOP, 2].min())
        self.heights = np.arange(self.floor + 0.004 * scale, self.jaw + 0.03 * scale, 0.004 * scale)
        self.bearings = np.radians(np.arange(-180.0, 180.5, 3.0))
        self.axis_y = self._centred_axis()
        self.outline = self._outline()

    def _skin(self, scale):
        """Distance from the cranium centre of a head ``scale`` times life size to its skin in every direction of the
        table (``headtable.layout``), NaN where a ray meets none."""
        centre, elevations, azimuths = headtable.layout(scale)
        table = np.full((len(elevations), len(azimuths)), np.nan)
        origin = Vector(centre)
        for i, elevation in enumerate(elevations):
            for j, azimuth in enumerate(azimuths):
                hit = self.tree.ray_cast(origin, Vector(direction(azimuth, elevation)))
                if hit[0] is not None:
                    table[i, j] = hit[3]
        return table

    def _section(self, axis_y, bearings):
        """Level distances from the body axis, which runs straight up at ``axis_y``, to the skin: one row for every
        height of the outline, one column for every bearing in ``bearings``, NaN where a ray meets no skin."""
        result = np.full((len(self.heights), len(bearings)), np.nan)
        for i, height in enumerate(self.heights):
            start = Vector((0.0, axis_y, height))
            for j, bearing in enumerate(bearings):
                hit = self.tree.ray_cast(start, Vector((math.sin(bearing), -math.cos(bearing), 0.0)))
                if hit[0] is not None:
                    result[i, j] = hit[3]
        return result

    def _centred_axis(self):
        """How far forward or back the body axis stands: midway between the front and the back of the neck.

        Each pass measures from where the last one put the axis, so a pass whose rays started outside the neck in
        some slices is put right by the next; the outline is measured once the axis has settled.
        """
        straight = self.bearings[[len(self.bearings) // 2, 0]]       # ahead and behind
        axis_y = 0.0
        for _ in range(AXIS_PASSES):
            front, behind = self._section(axis_y, straight).T
            require(bool(np.isfinite(front).any() and np.isfinite(behind).any()), "The body axis is outside the neck")
            moved = 0.5 * float(np.nanmedian(behind) - np.nanmedian(front))
            axis_y += moved
            if abs(moved) < AXIS_SETTLED * self.scale:
                return axis_y
        raise RuntimeError(f"The body axis has not settled between the front and the back of the neck after {AXIS_PASSES} passes: "
                           f"the last moved it {moved * 1000:.3f} mm")

    def _outline(self):
        """The body outline around the axis: the distance to the neck at every height and bearing.

        The head base ends in an open cut across the neck, below the jaw and lower at the front than behind. A level
        ray that passes under the cut meets nothing, so each bearing may lack a run of slices up from the lowest, below
        the jaw. Those cells take the median of the measured outline, standing in for the neck the cut took away; a
        field ``dressed`` in a torso takes the torso's where that is wider. The slices above the first one at or above
        ``CLEARED_ABOVE_JAW`` move no strand (``clear_body`` gives them no weight) and the highest of them reach the
        mouth, where a ray can leave between open lips: a miss there takes the same median, so that it stays finite
        where it is weighted by 0. A ray that misses anywhere else has passed through a hole in the neck or started
        outside it, and nothing is made up for it. An axis outside the neck only in the lowest slices would look like
        the cut, and is not caught here.
        """
        outline = self._section(self.axis_y, self.bearings)
        hit = np.isfinite(outline)
        rows = np.arange(len(self.heights))[:, None]
        under_cut = (rows < hit.argmax(axis=0)[None, :]) & (self.heights < self.jaw)[:, None]
        # A point below CLEARED_ABOVE_JAW reads the slices on either side of it, the highest being the first at or above.
        weighted = rows <= np.searchsorted(self.heights, self.jaw + CLEARED_ABOVE_JAW * self.scale)
        missed = [f"{math.degrees(self.bearings[j]):.0f} degrees at {(self.heights[i] - self.jaw) * 1000.0:+.1f} mm"
                  for i, j in zip(*np.nonzero(~hit & ~under_cut & weighted))]
        require(not missed, f"Level rays from the body axis meet no skin at {'; '.join(missed[:6])} ({len(missed)} in all; bearings "
                            "round from straight ahead towards the subject's left, heights above the jaw), where only rays below the "
                            "jaw and below every ray that meets skin at their bearing may pass under the open cut across the neck: "
                            "the neck has a hole there or the axis is outside it")
        outline[~hit] = np.median(outline[hit])
        return outline

    def dressed(self, torso, cloth):
        """This field with ``torso`` (see ``bust.Torso``) under the neck, ``cloth`` metres thicker than the body."""
        step = self.heights[1] - self.heights[0]
        added = np.arange(self.heights[0] - step, torso.floor - 0.5 * step, -step)[::-1]
        require(len(added) > 0, "The stand-in torso does not reach below the head base")
        heights = np.concatenate([added, self.heights])
        cover = torso.radius(self.bearings[None, :], heights[:, None]) + cloth
        result = copy.copy(self)
        result.heights = heights
        result.outline = np.maximum(np.concatenate([np.zeros((len(added), len(self.bearings))), self.outline]), cover)
        return result

    def body(self, bearing, height):
        """Radius of the body outline around its axis; below the lowest slice the outline continues straight down."""
        i = np.clip((height - self.heights[0]) / (self.heights[1] - self.heights[0]), 0, len(self.heights) - 1.001)
        j = (bearing - self.bearings[0]) / (self.bearings[1] - self.bearings[0])
        i0, j0 = np.floor(i).astype(int), np.clip(np.floor(j).astype(int), 0, len(self.bearings) - 2)
        fi, fj = i - i0, j - j0
        o = self.outline
        return ((1 - fi) * (1 - fj) * o[i0, j0] + (1 - fi) * fj * o[i0, j0 + 1]
                + fi * (1 - fj) * o[i0 + 1, j0] + fi * fj * o[i0 + 1, j0 + 1])

    def clear_body(self, positions, margin):
        """Push points below the jaw outward so they stay ``margin`` off the neck and shoulders."""
        z = positions[..., 2]
        dx, dy = positions[..., 0], positions[..., 1] - self.axis_y
        limit = self.body(np.arctan2(dx, -dy), z) + margin
        distance = np.sqrt(dx * dx + dy * dy)
        below = smoothstep(self.jaw + CLEARED_ABOVE_JAW * self.scale - z, 0.0, 0.03 * self.scale)
        push = np.maximum(limit - distance, 0.0) * below
        factor = (distance + push) / np.maximum(distance, 1e-6)
        result = positions.copy()
        result[..., 0] = dx * factor
        result[..., 1] = dy * factor + self.axis_y
        return result


def _knot(field, scale, style):
    """The top knot ``style`` asks for on the head ``field`` describes, the head being ``scale`` times life size."""
    axis = direction(np.array(math.pi), np.array(math.radians(style.knot_elevation)))
    base = field.on_head(axis[None, :], np.array([0.0]))[0]
    return Knot(base=base, axis=axis, centre=base + 0.82 * style.knot_height * scale * axis,
                radius=style.knot_radius * scale, height=style.knot_height * scale)


def exterior_triangles(model):
    """The triangles of the skin's outside, the face and the head down to the neck, as source vertex indices."""
    triangles = ict.skin_triangles(model)
    return triangles[(triangles < EXTERIOR_STOP).all(axis=1)]


def scalp_triangles(model, weight):
    """The triangles of the skin's outside that hair grows from: those whose corners lie in the scalp region, half of
    it or more on average. ``weight`` is the scalp region's weight at every vertex."""
    triangles = exterior_triangles(model)
    return triangles[weight[triangles].mean(axis=1) > 0.5]


def scalp_roots(model, points, weight, count, rng):
    """Random roots on the scalp with their distance to the hairline. ``weight`` is the scalp region's weight at every vertex."""
    triangles = exterior_triangles(model)
    covered = scalp_triangles(model, weight)
    require(len(covered) > 500, "The scalp region is missing from the head correspondence")
    a, b, c = points[covered[:, 0]], points[covered[:, 1]], points[covered[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    chosen = rng.choice(len(covered), size=count, p=area / area.sum())
    u, v = rng.uniform(size=count), rng.uniform(size=count)
    flip = u + v > 1.0
    u, v = np.where(flip, 1.0 - u, u), np.where(flip, 1.0 - v, v)
    roots = a[chosen] + u[:, None] * (b[chosen] - a[chosen]) + v[:, None] * (c[chosen] - a[chosen])
    edge_vertices = np.unique(triangles[(weight[triangles] > 0.5).any(axis=1) & (weight[triangles] <= 0.5).any(axis=1)])
    edge = points[edge_vertices[weight[edge_vertices] <= 0.5]]
    hairline = np.empty(count)
    for start in range(0, count, 4096):
        block = roots[start:start + 4096, None, :] - edge[None, :, :]
        hairline[start:start + 4096] = np.linalg.norm(block, axis=2).min(axis=1)
    return roots, hairline


def _assign(roots, rng, guides):
    """Choose guide strands among ``roots`` and give every strand its nearest guide.

    Returns the guides' strand indices and, per strand, the position of its guide in that list.
    """
    count = len(roots)
    guide_index = rng.choice(count, size=min(guides, count), replace=False)
    nearest = np.empty(count, dtype=np.int64)
    for begin in range(0, count, 4096):
        block = roots[begin:begin + 4096, None, :] - roots[guide_index][None, :, :]
        nearest[begin:begin + 4096] = np.linalg.norm(block, axis=2).argmin(axis=1)
    return guide_index, nearest


def _pull(paths, guide_index, nearest, rng, strength, spread, start=0.05, stop=0.75):
    """Draw strands towards their guide along their length, leaving a lock ``spread`` thick."""
    count, points = paths.shape[:2]
    target = paths[guide_index][nearest] + rng.normal(0.0, spread, (count, 1, 3))
    pull = strength * smoothstep(np.linspace(0.0, 1.0, points), start, stop)[None, :, None]
    return paths * (1.0 - pull) + target * pull


def _clump(paths, roots, rng, guides, strength, spread, start=0.05, stop=0.75):
    """``paths`` drawn into clumps round guides chosen among them (``_assign``, ``_pull``), with the guides, by place in
    ``paths``, and the clump of each path, by place in the guides: no paths make no clumps."""
    if len(paths) == 0:
        return paths, np.empty(0, dtype=np.int64), np.empty(0, dtype=np.int64)
    guide_index, nearest = _assign(roots, rng, guides)
    return _pull(paths, guide_index, nearest, rng, strength, spread, start, stop), guide_index, nearest


def _frizz(paths, rng, amplitude, stray, stray_gain=hairstyle.STRAY_GAIN):
    """``paths`` frizzed: each hair taken ``amplitude`` to the side by its tip, in slow turns of ``hairstyle.FRIZZ_TURNS``
    to its length, and one hair in ``stray`` ``stray_gain`` times as far. The turns, the gain and the back hair's
    ``stray`` are those of the frizz below the jaw (``hairstyle.fall``), and the two are not one recipe: this one grows
    evenly from the root to the tip, in every direction, as far as a hair's draw takes it, and that one is full a little
    below the jaw, sideways and off the back alone, and bounded."""
    count, points = paths.shape[:2]
    t = np.linspace(0.0, 1.0, points)[None, :, None]
    gain = np.where(rng.uniform(size=(count, 1, 1)) < stray, stray_gain, 1.0)
    wave = sum(
        rng.normal(0.0, 1.0, (count, 1, 3)) * np.sin(2.0 * math.pi * (k * t + rng.uniform(size=(count, 1, 1))))
        for k in hairstyle.FRIZZ_TURNS
    ) / len(hairstyle.FRIZZ_TURNS)
    return paths + amplitude * gain * t * wave


def _curtain(paths, field, name):
    """Strands that, past the widest part of their way down the head, no longer follow it inwards.

    They fall straight from there, as a curtain falls from the widest part of what it hangs over: hair that has
    passed over an ear hangs from it instead of tucking in under it.
    """
    across = paths[..., :2] - field.centre[:2]
    reach = np.linalg.norm(across, axis=-1)
    require(bool(np.all(reach > 1e-6)), f"A {name} strand passes over the axis of the head")
    result = paths.copy()
    result[..., :2] = field.centre[:2] + across * (np.maximum.accumulate(reach, axis=1) / reach)[..., None]
    return result


def _rested(styled, grown, field, margin):
    """``styled``, which ``hairstyle.cut`` or ``hairstyle.fall`` made of the strands ``grown``, kept ``margin`` off the
    neck and shoulders from each strand's first point below the jaw on. The points before it are the grown ones, which
    rest there already: cleared again, those within CLEARED_ABOVE_JAW of the jaw would move a second time."""
    below = np.arange(styled.shape[1])[None, :] >= hairstyle.first_below(grown, field.jaw)[:, None]
    return np.where(below[..., None], field.clear_body(styled, margin), styled)


def _hang(start, heading, length, points, field, margin, rng, drift=(0.0, 0.0), curl=0.0, settle=0.035):
    """Free-hanging lengths: leave along ``heading`` and settle to straight down within ``settle`` metres."""
    count = len(start)
    t = np.linspace(0.0, 1.0, points)
    down = np.array([0.0, 0.0, -1.0])
    outward = start - np.array([0.0, field.axis_y, 0.0])
    outward[:, 2] = 0.0
    outward = unit(outward)
    inward = np.minimum((heading * outward).sum(axis=1), 0.0)
    heading = unit(heading - inward[:, None] * outward)
    arc = length[:, None] * (t[None, :] ** 1.35)
    turn = smoothstep(arc / (settle * field.scale), 0.0, 1.0)[..., None]
    side = np.array([drift[0], drift[1], 0.0])
    directions = unit((1.0 - turn) * heading[:, None, :] + turn * (down + side))
    steps = np.diff(arc, axis=1)[..., None]
    path = start[:, None, :] + np.concatenate([np.zeros((count, 1, 3)), np.cumsum(directions[:, :-1] * steps, axis=1)], axis=1)
    if curl:
        phase = rng.uniform(0.0, 2.0 * math.pi, (count, 1))
        path[..., 0] += curl * np.sin(2.4 * math.pi * t[None, :] + phase) * smoothstep(t, 0.15, 0.6)[None, :]
    return field.clear_body(path, margin)


def build(model, points, scale, scalp, field, eye_level, style=Style()):
    """Every strand set and the top knot the crown hair is drawn into, as a ``Groom``.

    ``scalp`` is the scalp region's weight at every vertex, ``field`` the head and body the hair lies on and
    ``eye_level`` the height of the pupils. The roots, the parting and every strand set draw their random numbers
    from streams of their own (``hairstyle.Streams``): a change to one set leaves the numbers of the others as they were.
    The clumps the sets are drawn into are returned as they were drawn, for the hair cards to be swept along.
    """
    streams = hairstyle.Streams(style.seed)
    roots, hairline = scalp_roots(model, points, scalp, style.strands, streams.take("roots"))
    root_direction = unit(roots - field.centre)
    azimuth, elevation = angles(root_direction)
    sections = hairstyle.partition(azimuth, elevation, hairline, scale, style, streams.take("sections").random((3, len(roots))))
    fringe, locks, back, crown = sections.fringe, sections.locks, sections.back, sections.crown
    front = np.abs(azimuth)
    result, off_head, clumps = {}, {}, {}

    # Fringe: forward over the hairline, then down in front of the forehead. It is a full layer that gathers
    # into wisps of uneven length, ends at about the brows, and falls to the cheekbones at the sides.
    if fringe.any():
        rng = streams.take("Fringe")
        fringe_roots, fringe_azimuth, fringe_elevation = roots[fringe], azimuth[fringe], elevation[fringe]
        n, p = len(fringe_roots), 18
        t = np.linspace(0.0, 1.0, p)
        wisps, wisp = _assign(fringe_roots, rng, guides=style.fringe_locks)
        lock_height = rng.normal(0.0, style.fringe_ragged * scale, len(wisps))[wisp]
        side = smoothstep(np.abs(fringe_azimuth), math.radians(style.fringe_reach - hairstyle.FRINGE_SIDES),
                          math.radians(style.fringe_reach))
        thinned = style.fringe_thin * scale * rng.uniform(size=n) ** hairstyle.THIN_TAPER
        tip_height = eye_level + style.fringe_tip * scale + lock_height + thinned - style.fringe_fall * scale * side
        tip_elevation = np.arctan2(tip_height - field.centre[2], 0.100 * scale)
        tip_azimuth = (fringe_azimuth * (1.0 + 0.08 * rng.normal(0.0, 1.0, n))
                       + np.sign(fringe_azimuth) * np.radians(style.fringe_part + style.fringe_sweep * side))
        path_elevation = fringe_elevation[:, None] + (tip_elevation - fringe_elevation)[:, None] * (t[None, :] ** 0.9)
        path_azimuth = fringe_azimuth[:, None] + (tip_azimuth - fringe_azimuth)[:, None] * t[None, :] ** 1.5
        # Lifted at the roots, as high as the crown hair beside them, and still clear of the skin at the tips. The
        # fringe lies flat over the hairline as in both paintings: any fullness there stands up as a ridge, like
        # the edge of a band, across the top of the forehead. Over the middle of the forehead it stands off a
        # little further, so that it falls in a soft curve rather than a flat sheet.
        lift = scale * (0.0035 + 0.0040 * smoothstep(t, 0.0, 0.45) - 0.0040 * smoothstep(t, 0.60, 1.0))
        paths = field.on_head(direction(path_azimuth, path_elevation), lift[None, :])
        # The fringe stays a closed layer over the upper forehead and parts into its wisps only over the lower half;
        # a few hairs stray from them, so that the wisps look cut and loose rather than bunched.
        paths = _pull(paths, wisps, wisp, rng, strength=0.88, spread=0.0004 * scale, start=0.32, stop=1.0)
        # The frizz takes a few stray hairs back into the head, through the skin or into the eyes (journal, 2026-11-21):
        # they are moved back out of it, and a fringe of so few strands that one is more than HEAD_MOVED_SHARE of it may
        # have one moved whole. The other groups are left where their frizz takes them: at the stage's density, into the
        # skin 13 to 29 of the crown's 680,000 points, under the knot, and of the points they have over the head up to 7
        # of the back hair's 500,000, behind the ears, and up to 2 of the side locks' 75,000, before the ears, by 6.3 mm
        # at life size at most (journal, 2026-11-21). The skin hides what lies inside it, and none of those groups
        # passes before the eyes, where a hair inside the head may be a hair in an eye; one that did come too near an
        # eye is refused by the trim off the eyes below.
        frizzed, moves = field.clear_head(_frizz(paths, rng, 0.0014 * scale, stray=0.05), HEAD_CLEARANCE * scale,
                                          max(HEAD_MOVED_SHARE, 1.0 / n), HEAD_MOVED_FURTHEST * scale, "the Fringe hair")
        off_head["Fringe"] = Moved.of(moves)
        result["Fringe"] = (frizzed, strands.taper(style.hair_radius * scale, 0.45 * style.hair_radius * scale, p))
        clumps["Fringe"] = hairstyle.Clumps(guides=wisps, members=wisp)

    # Face-framing locks: from the temples down over the front of the ears, grown on down the chest and cut at the
    # collarbone. They keep the order they grow in, so each side falls as a soft ribbon, and they thin out towards the
    # ends.
    if locks.any():
        rng = streams.take("Locks")
        n, head_points, hang_points = int(locks.sum()), 10, 18
        sign = np.sign(azimuth[locks])
        t = np.linspace(0.0, 1.0, head_points)
        across = (front[locks] - math.radians(style.fringe_reach)) / math.radians(style.lock_reach - style.fringe_reach)
        # They leave the head at the height of the jaw, from beside the cheek to over the front of the ear, which
        # lies 74 degrees and more round from the face: they cover the front of the ear and the side of the face
        # beside it, and the back of the ear and its lobe show behind them.
        end_azimuth = sign * np.radians(44.0 + 12.0 * across + rng.normal(0.0, 2.0, n))
        end_elevation = np.radians(-42.0 - 6.0 * across) + rng.normal(0.0, math.radians(2.5), n)
        path_azimuth = azimuth[locks][:, None] + (end_azimuth - azimuth[locks])[:, None] * t[None, :] ** 0.8
        path_elevation = elevation[locks][:, None] + (end_elevation - elevation[locks])[:, None] * t[None, :] ** 1.15
        lift = scale * (0.002 + 0.004 * smoothstep(t, 0.0, 0.5))
        on_head = _curtain(field.on_head(direction(path_azimuth, path_elevation), lift[None, :]), field, "side lock")
        heading = unit(on_head[:, -1] - on_head[:, -2])
        length = style.lock_length * scale * (1.08 - 0.85 * rng.uniform(size=n) ** 1.8)
        margin = 0.004 * scale
        # A little forward as they fall, so that they come down in front of the shoulders onto the chest.
        hanging = _hang(on_head[:, -1], heading, length, hang_points, field, margin, rng, drift=(0.0, -0.06))
        # One slow wave per side, away from the jaw and back towards the collarbone.
        down = (hanging[:, :1, 2] - hanging[..., 2]) / (style.lock_length * scale)
        hanging[..., 0] += sign[:, None] * 0.014 * scale * np.sin(2.0 * math.pi * np.clip(down, 0.0, 1.0) * 0.85)
        paths = np.concatenate([on_head[:, :-1], hanging], axis=1)
        # Each side gathers into soft ribbons of its own: a strand drawn to a guide on the other side would cross the
        # face. Drawn into two tight ribbons, as in the third gate, each side read as a pair of cords. The clumps of the
        # subject's right side come first, then her left side's.
        guides, members = [], np.full(n, -1, dtype=np.int64)
        for side in (-1.0, 1.0):
            here = sign == side
            paths[here], side_guides, side_members = _clump(paths[here], roots[locks][here], rng, guides=5, strength=0.55,
                                                            spread=0.0028 * scale, start=0.1, stop=0.6)
            members[here] = side_members + sum(len(each) for each in guides)
            guides.append(np.nonzero(here)[0][side_guides])
        require(bool((members >= 0).all()), "A side lock grows on neither side of the face")
        clumps["Locks"] = hairstyle.Clumps(guides=np.concatenate(guides), members=members)
        # The wave, the clumping and the frizz come after the hang; the locks rest on the cloth only once they are done.
        grown = field.clear_body(_frizz(paths, rng, 0.0045 * scale, stray=0.05), margin)
        # Grown to the waist, as the fifth gate saw them beside the face, the locks are cut at the collarbone, each
        # ribbon to a point of its own (``hairstyle.cut``) and each side's ribbons one after another, the one in the
        # lock's middle the longest (``hairstyle.cut_depths``): what lies at and above the jaw stays as it was grown. To
        # the waist they lay on the robe and its bow, which the hair's laying had to move them 31.7 mm clear of
        # (journal, 2026-12-04).
        sides = np.repeat(np.arange(len(guides)), [len(each) for each in guides])
        ends = hairstyle.cut_depths(grown, field.jaw, clumps["Locks"], sides, style.lock_cut * scale, style.lock_taper * scale)
        shorn = hairstyle.cut(grown, field.jaw, clumps["Locks"], ends, style.lock_thin * scale, rng.uniform(size=n))
        result["Locks"] = (_rested(shorn, grown, field, margin),
                           strands.taper(style.hair_radius * scale, 0.45 * style.hair_radius * scale, paths.shape[1]))

    # Top knot: combed along the scalp to the knot's base.
    bun = _knot(field, scale, style)
    if crown.any():
        rng = streams.take("Crown")
        n, p = int(crown.sum()), 16
        t = np.linspace(0.0, 1.0, p)
        approach = root_direction[crown] - (root_direction[crown] @ bun.axis)[:, None] * bun.axis
        require(bool(np.all(np.linalg.norm(approach, axis=1) > 1e-6)), "A crown root lies on the axis of the top knot")
        approach = unit(approach)
        rim = bun.base + 0.72 * bun.radius * approach + 0.004 * scale * bun.axis
        rim_direction = unit(rim - field.centre)
        side_of_head = (smoothstep(front[crown], math.radians(35.0), math.radians(75.0))
                        * (1.0 - smoothstep(elevation[crown], math.radians(30.0), math.radians(60.0))))
        via = direction(
            np.sign(azimuth[crown]) * np.minimum(front[crown] + math.radians(42.0) * side_of_head, math.radians(172.0)),
            elevation[crown] + (math.radians(34.0) - elevation[crown]) * 0.75 * side_of_head)
        first = _slerp(root_direction[crown], via, t ** 0.92)
        second = _slerp(via, rim_direction, t ** 0.92)
        blend = (t ** 0.92)[None, :, None]
        directions = unit((1.0 - blend) * first + blend * second)
        comb = 0.5 + 0.5 * np.sin(azimuth[crown] * 46.0 + elevation[crown] * 9.0)
        # The hair lies flat where it grows, stands off the scalp on its way up - most over the temples - and is
        # drawn in again at the knot. Lifted at the roots it would hang over the forehead like the peak of a cap.
        # Drawn up into the knot, the hair still stands a little off the crown and fuller over the temples, so the
        # head is round above the fringe as in both paintings; the ridges of the comb barely show.
        body = smoothstep(t, 0.04, 0.50) * (1.0 - smoothstep(t, 0.72, 1.0))
        full = (0.0080 + 0.0080 * side_of_head + 0.0004 * comb)[:, None] * body[None, :]
        lift = scale * (0.0008 + (0.0025 + 0.0002 * comb[:, None]) * smoothstep(t, 0.0, 0.35)[None, :] + full)
        paths = field.on_head(directions, lift)
        paths[:, -1] += 0.006 * scale * bun.axis
        result["Crown"] = (_frizz(paths, rng, 0.0009 * scale, stray=0.02, stray_gain=7.0),
                           strands.taper(style.hair_radius * scale, 0.8 * style.hair_radius * scale, p))

    # The knot itself: strands wound around a squashed sphere.
    rng = streams.take("Knot")
    n, p = style.knot_strands, 20
    t = np.linspace(0.0, 1.0, p)[None, :]
    first = rng.uniform(0.0, 2.0 * math.pi, (n, 1))
    wind = first + (1.3 + 0.9 * rng.uniform(size=(n, 1))) * math.pi * t
    polar = np.radians(118.0 - (118.0 - 14.0) * (t ** 0.9) + rng.normal(0.0, 5.0, (n, 1)))
    shell = 1.0 + 0.05 * rng.normal(0.0, 1.0, (n, 1)) - 0.10 * rng.uniform(size=(n, 1)) ** 3
    reference = unit(np.cross(bun.axis, np.array([1.0, 0.0, 0.0])))
    other = np.cross(bun.axis, reference)
    ring = ((np.cos(wind)[..., None] * reference + np.sin(wind)[..., None] * other)
            * (np.sin(polar) * shell * bun.radius)[..., None])
    paths = bun.centre + ring + (np.cos(polar) * shell * bun.height)[..., None] * bun.axis
    result["Knot"] = (_frizz(paths, rng, 0.0008 * scale, stray=0.03, stray_gain=6.0),
                      strands.taper(style.hair_radius * scale, 0.8 * style.hair_radius * scale, p))

    # Loose back hair: down the scalp to the nape, then down the back.
    def falling(start_direction, start_lift, count, name, length_scale, guides, rng):
        head_points, hang_points = 9, 22
        t = np.linspace(0.0, 1.0, head_points)
        start_azimuth, start_elevation = angles(start_direction)
        # Hair that starts beside the ear is tucked behind it; the rest hangs where it grows.
        end_azimuth = np.sign(start_azimuth) * np.maximum(np.abs(start_azimuth),
                                                          math.radians(116.0) + rng.normal(0.0, math.radians(4.0), count))
        end_elevation = np.minimum(start_elevation - math.radians(6.0), math.radians(-34.0) + rng.normal(0.0, math.radians(3.0), count))
        path_azimuth = start_azimuth[:, None] + (end_azimuth - start_azimuth)[:, None] * t[None, :]
        path_elevation = start_elevation[:, None] + (end_elevation - start_elevation)[:, None] * t[None, :] ** 1.1
        lift = start_lift[:, None] + scale * (0.004 + 0.005 * rng.uniform(size=(count, 1))) * smoothstep(t, 0.0, 0.8)[None, :]
        on_head = field.on_head(direction(path_azimuth, path_elevation), lift)
        on_head = _curtain(on_head, field, name)
        heading = unit(on_head[:, -1] - on_head[:, -2])
        length = style.back_length * length_scale * scale * rng.uniform(0.88, 1.05, count)
        margin = 0.008 * scale
        hanging = _hang(on_head[:, -1], heading, length, hang_points, field, margin, rng,
                        drift=(0.0, 0.03), curl=0.005 * scale)
        # The hair fans out a little as it leaves the head.
        fan = np.sin(end_azimuth)[:, None] * 0.055 * scale * smoothstep(np.linspace(0.0, 1.0, hang_points), 0.05, 0.6)[None, :]
        hanging[..., 0] += fan
        paths = np.concatenate([on_head[:, :-1], hanging], axis=1)
        paths, guide_index, nearest = _clump(paths, on_head[:, 0], rng, guides=guides, strength=0.55, spread=0.004 * scale,
                                             start=0.2, stop=0.9)
        clumps[name] = hairstyle.Clumps(guides=guide_index, members=nearest)
        # The fan, the clumping and the frizz come after the hang; the hair rests on the cloth only once they are done.
        grown = field.clear_body(_frizz(paths, rng, 0.0050 * scale, stray=hairstyle.STRAY), margin)
        # Below the jaw the hair is laid anew, behind the shoulders, waved and cut to an uneven hem (``hairstyle.fall``):
        # hung as above, it lay out over both shoulders as a straight sheet as wide as they are, cut straight across
        # (journal, 2026-12-04). What lies at and above the jaw stays as it was grown, as the fifth gate saw it.
        laid, radii = hairstyle.fall(grown, strands.taper(style.hair_radius * scale, 0.5 * style.hair_radius * scale, paths.shape[1]),
                                     hairstyle.FALL_POINTS, field.jaw, field.axis_y, scale, clumps[name], field.body, margin,
                                     0.0040 * scale, rng, style)
        result[name] = (_rested(laid, grown, field, margin), radii)

    if back.any():
        falling(root_direction[back], np.full(int(back.sum()), 0.0015 * scale), int(back.sum()), "Back", 1.0, guides=260,
                rng=streams.take("Back"))
    # A tail leaves the back of the knot and lies over the loose hair, its roots spread round the back of the head
    # (``hairstyle.tail_offsets``).
    rng = streams.take("Tail")
    n = style.tail_strands
    tail_direction = direction(math.pi + hairstyle.tail_offsets(style, rng.random(n)),
                               np.radians(style.knot_elevation - 10.0 - 8.0 * rng.uniform(size=n)))
    falling(tail_direction, scale * (0.006 + 0.004 * rng.uniform(size=n)), n, "Tail", 1.04, guides=120, rng=rng)
    # Hair laid on the head keeps ``headtable.EYE_CLEARANCE`` off the eyes up to ``headtable.EYE_SHORTFALL`` of it, and
    # the hair that hangs from it falls far below them: what the head misses is made up here, and a strand that would
    # need more has come near an eye some other way, and is refused.
    off_eyes = {}
    for name, (positions, radii) in result.items():
        kept, moves = globe.clear(positions, field.eyes, headtable.EYE_CLEARANCE * scale,
                                  headtable.EYE_SHORTFALL * headtable.EYE_CLEARANCE * scale, f"the {name} hair")
        result[name] = (kept, radii)
        off_eyes[name] = Moved.of(moves)
    return Groom(strands=result, knot=bun, off_head=off_head, off_eyes=off_eyes, clumps=clumps)
