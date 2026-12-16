"""Game hair cards made from a strand groom, in plain numpy (plan B.3; journal, 2026-11-22, section 83).

Each clump the groom drew its strands into becomes a card: a strip three vertices across, swept along the clump's line -
the mean of its strands, point for point along their length - in a frame carried along the line without turning over,
turned about the line into the plane the clump is widest in and as wide as the clump is there, its root ring sunk under
an opaque cap over the scalp and the rest of it kept clear of the cap, and its normals those of a smooth hull round the
head and the body, so that a card is lit as the hair round it is and not as a flat strip. The crown, which the groom
combs whole, is gathered into clumps here by farthest-point sampling of its roots, with no random numbers, and its cards
lie on the head as the hull does; the knot is a shell, an ellipsoid round its axis, with a few cards wound over it and
kept clear of it, gathered the same way by the strands' whole paths. Every card samples a slot of its zone in the atlas
(``lib/atlas.py``), drawn from the strands of one clump laid flat in that clump's card; the cap and the shell sample
slots drawn from the strands over them.

The builder takes any groom (``groom.Groom``: strands, clumps and knot) on any field it lies on (``groom.HeadField``, or
anything with its ``centre``, ``scale``, ``axis_y``, ``jaw``, ``outside``, ``on_head`` and ``clear_head``), so that the
hair grown on the dressed body can be fed to it as the hair of the look-development bust is. Lengths are metres.
"""
import dataclasses
import math
from dataclasses import dataclass
from functools import partial

import numpy as np

from . import atlas, hairstyle
from .ease import smoothstep
from .headtable import angles, unit
from .paths import require

# Which zone of the atlas each strand group's cards take their slots from (``atlas.ZONES``).
ZONE = {"Fringe": "hairline", "Locks": "locks", "Crown": "crown", "Knot": "knot", "Back": "back", "Tail": "back"}
# The zones whose slots cards take: every zone of the atlas but the cap's, whose one slot the cap takes.
CARD_ZONES = tuple(zone for zone in atlas.ZONES if zone != "cap")
# The groups the groom draws into clumps, which every groom must give for the groups it grows; the crown is gathered
# here and the knot made a shell.
CLUMPED = ("Fringe", "Locks", "Back", "Tail")
# Layers, from the head out (plan B.3: the runtime draws the blended edges in a fixed order from the inside out): the
# cap and the knot's body, then the crown's layer close to the head, then the hair over it - the fringe, the side
# locks, the back hair and the cards wound over the knot - and outermost the tail that lies over the back hair and the
# flyaways.
LAYER = {"cap": 0, "shell": 0, "Crown": 1, "Fringe": 2, "Locks": 2, "Back": 2, "Knot": 2, "Tail": 3, "flyaways": 3}
# The parts of a level of detail that are drawn opaque, the cap and the knot's body; every other is alpha-tested.
OPAQUE = ("cap", "shell")
# How long a card's segments are along it, at life size, by the group it is swept from (a flyaway by its own group's):
# the back hair and the tail hang straight to below the shoulder blades and wave from there down, 12 cm from one wave to
# the next (``hairstyle.fall``), and take the longest, five to a wave; the locks wave, and the short fringe, crown and
# knot hair curve over the head. Each card has MIN_SEGMENTS at least, a strip that can still bend once over a short
# clump. On her LOD0 comes to 65,927 triangles, and LOD1, which keeps of them the rings LOD1_WITHIN asks for, to 34,415,
# within the budget below (journal, 2026-12-04, section 175; 74,155 and 40,143 before her back hair was cut to the
# drawing's length, sections 170 and 173; 80,000 and 42,000 while the side locks fell to the waist, the back hair hung
# as one sheet and LOD1 kept every other ring: journal, 2026-11-23, hair cards).
SEGMENT = {"Fringe": 0.007, "Locks": 0.012, "Crown": 0.006, "Knot": 0.010, "Back": 0.022, "Tail": 0.022}
MIN_SEGMENTS = 4
# The budget (plan B.3; journal section 83): LOD0 no more than 90,000 triangles, about 200 a card, and LOD1 about half.
LOD0_LIMIT = 90000
LOD1_LIMIT = 45000
# LOD1 has LOD0's rings but for those it can leave out with its strip still this near each of them, at life size
# (``rings_kept``): a card keeps its two ends alone where it is straight, and what its curve needs where it curves or
# waves. Leaving out every other ring whatever the card did, LOD1 lay 4.7 mm off a ring left out of the back hair's
# waves, 5.45 rings to a wave, at the median card's worst below the shoulders, over half the card's own half-width on
# 227 of 260 cards, and 14.8 mm off one by a card's end. Within 2.5 mm the median card's worst there is 1.9 mm, as on
# the same hair as it was grown, before it was laid in waves (2.0 mm), and LOD1 takes about the triangles it took:
# 40,143 on her against 39,207, 37,867 on head H against 38,931. Within 2.0 mm it would take 45,047 on her, 47 over its
# budget, and within 3.0 mm 36,455 (journal, 2026-12-04, sections 170 and 173). Those are of the back hair as it was
# then; cut to the drawing's length and waved lock by lock, it leaves LOD1 34,415 on her (section 175).
# Nor is a ring left out where an edge of LOD1's strip would then pass under the cap or, over the knot, into its shell
# anywhere along it (``uncovered``): a card's points stand CLEAR off both, and the strip between two rings kept cuts the
# corner the card turns between them. Left out every other ring, the ring after the root with them, LOD1's strip ran on
# under the cap from a card's sunk root past the place of that ring on 247 of her 601 cards. Within the distance alone
# it still did on 18 cards of her crown, 0.7 mm under the skin there at the deepest, and between rings further along
# the strips of three side locks passed 0.6 mm off her temples, nearer than the cap stands, and one of the tail's inside
# the head's table behind an ear (the same section). Asked only at the point of each edge nearest a vertex left out,
# an edge of a card of her back hair still ran 1.4 mm inside the head's table by her left ear between two such points,
# and edges of seven of her knot's cards up to 1% of its size into its shell; the edges of the strip from a card's
# root, which is sunk under the skin (``_strip``), lie under the cap where they leave it, so that asked along the whole
# of them LOD1 keeps the ring after the root as well, which 108 of her cards had left out, and its strip comes out from
# under the cap as LOD0's does, with no rule of its own for it. Held so, LOD1 takes 264 triangles more on her (journal,
# 2026-12-04, section 173).
LOD1_WITHIN = 0.0025
# The crown is gathered into this many clumps, and this many flyaways - the strands of the crown and the back hair that
# stray furthest from their clumps - stand off them: about as many crown cards as the fringe has clumps (85), and a
# flyaway to every eight of them, as the review of head H's cards settled on (journal, 2026-11-22, hair cards).
CROWN_CLUMPS = 96
FLYAWAYS = 12
WILD = ("Crown", "Back", "Tail")
# The knot gets this many cards wound over its shell. Its strands are gathered by the whole of their way round it, their
# points at KNOT_SAMPLES even shares of their length, so that a card's strands wind together; and a card ends where its
# line comes within KNOT_TOP degrees of the knot's axis (as ``groom.build`` measures it round the knot), where every
# strand of the knot comes together and the shell's top shows them: cards that ran on stood up there in a tuft.
KNOT_CARDS = 8
KNOT_SAMPLES = 5
KNOT_TOP = 40.0
# A card turns about its line into the plane its clump's strands spread widest in, measured ring by ring and summed
# over the rings within about this length of each (at life size): a side lock of head H's groom, when it fell to the
# waist, turned by some 60 degrees over its 0.4 to 0.6 m, flat at the top and the bottom and round in between, where
# its card takes the turn of its neighbours. A card's frame is carried along its line over the same length (``frames``).
TWIST = 0.03
# The side locks hang free beside the face, where the game's cameras see them from the front and from the side, and are
# round over much of their length: each gets a second card on its line, turned a quarter round it (``crossing``), so
# that it shows about as wide as its strands from any side. Seen edge on, a lock's single card showed a fifth of its
# strands' width from the dialogue camera.
CROSSED = ("Locks",)
# A card is as wide, either side of its line, as this share of its strands lie from the line across it, and no
# narrower than NARROWEST (at life size), about ten strands side by side: a clump whose strands all but meet still
# makes a card that can be seen. The few strands at a clump's edges leave a card's alpha-tested edges thin: at 85 per
# cent the side locks showed half the width of the strands' from the front.
WIDTH_SHARE = 95.0
NARROWEST = 0.0015
# Strands fade out of a clump's line over this much of their length before their tips (at life size), so that the line
# does not jump where a short strand ends, down to this weight, which only counts where nothing else reaches; and a card
# runs as far as this share of its strands reach, so that one long strand does not draw the card out past the rest.
FADE = 0.03
FAINT = 1e-6
REACH_SHARE = 95.0
# A card ends at the ring before its line first turns back on itself, by more than this many degrees from one segment
# to the next: past such a fold the line is the mean of strands ending in different places, not a lock of hair, and
# its card turned over there. On head H's groom 43 of 601 cards' lines folded so, 37 of them within two rings of their
# tips and six of the crown's short cards by the knot (journal, 2026-11-23, hair cards).
TURN_BACK = 90.0
# The middle of a card stands this share of its half-width off the plane of its edges, out from the head, so that a
# card seen from the side still shows as a curved strip: about the curve of the clumps of head H's back hair across.
BULGE = 0.15
# A card's normal is leant towards the way it faces by as much as it lies less than this far in front of it (the
# cosine of the angle between them), which leaves it at least FRONT / sqrt(1 + FRONT ** 2) in front: with twice the
# slope of the bulge, in front of both halves of the strip. A crossing card's hull normal lies in its own plane, and
# Cycles shades a triangle whose normal lies behind it black from either side: half the crossing cards' triangles were
# (journal, 2026-11-23, hair cards).
FRONT = 2.0 * BULGE
# A card's root ring is sunk until the highest of its vertices lies this far under the skin (at life size), so that the
# cap over the scalp hides where it ends however wide or turned the card is there.
ROOT_DEPTH = 0.003
# The cap stands this far off the scalp (at life size), as high as the crown's strands are lifted at their roots
# (``groom.build``); every other point of a card over the head stands at least CLEAR off it, twice as far, so that no
# card runs under the cap - the crown's cards did, for most of their length, on a head as round as H's - or meets it.
# No point is moved further than CLEAR_FURTHEST to keep it clear: one deeper in the head was not laid over it, and is
# refused. On head H's groom the furthest moved 8.8 mm at life size, the edge of a card of back hair behind an ear,
# where the head's table rises over the ear's cover; 120 of LOD0's 56,715 card vertices past their root rings moved at
# all, and the 5 that moved more than 3 mm are all edges of wide cards of back hair at the ears' height, on the ring
# after the root (journal, 2026-11-23, hair cards).
# The knot's shell is the ellipsoid its strands are wound round, this share of its size, and the knot's cards are kept
# CLEAR off it.
CAP_LIFT = 0.0008
CLEAR = 0.0016
CLEAR_FURTHEST = 0.012
SHELL = 1.0
# Where a coarser level of detail's strip may pass, the head is read along each edge of it at points no further apart
# than this, at life size (``uncovered``): its table is read between directions 1.5 degrees apart (``headtable.layout``),
# some 2 mm apart over the head, and by her ears it rises by up to 20 mm from one of them to the next, onto the ears'
# cover. On her LOD1 keeps the same rings read every 0.25 mm as every 0.1 mm, and read every 0.02 mm its strip passes
# no nearer her head than 0.85 mm where it leaves rings out, the cap standing 0.78 mm off it (journal, 2026-12-04,
# section 173).
CAP_STEP = 0.0001
# The cap's texture is a view of the head from above, out to this many degrees below the crown of the head (the
# scalp reaches 155.5 degrees below it at the nape on head H): a slot's corner lies at its edge.
CAP_SPAN = 170.0
# The shell runs from the top of the knot down to this many degrees from its axis, where it meets the crown's hair, in
# this many rings and round its axis in this many columns, a quad about every 7 mm round head H's knot; its LOD1 takes
# every other ring and column.
SHELL_POLAR = 130.0
SHELL_RINGS = 12
SHELL_COLUMNS = 32
# What the slots are drawn from: the strands of the cap's and the shell's slots are thinned to these many at most, the
# cap's taken over the first CAP_REACH of their length (at life size), where they lie on the scalp; and no slot of a
# card draws more strands than DRAWN_STRANDS, which already covers a slot of the widest card. More strands drawn only
# cover pixels already covered, at the cost of the rasteriser's time.
CAP_STRANDS = 6000
CAP_REACH = 0.04
SHELL_STRANDS = 3000
DRAWN_STRANDS = 600
# A strand's depth in its card's slot runs from the front (0) to the back (1) over the depth of this share of the
# card's strands, so that the few that stray furthest do not flatten the rest; on the cap, over this share of the
# strands' heights off the head; round the shell, over this share of its size either side of it. A card of one strand,
# which lies in its own line, has no depth: no less than DEPTH_FLOOR (metres) is spread over.
CARD_DEPTH_SHARE = 90.0
CAP_DEPTH_SHARE = 95.0
SHELL_DEPTH = 0.2
DEPTH_FLOOR = 1e-9
# The hull's normals turn from out of the head to out from the body axis over this height round the jaw (at life size),
# about the height of the jaw's own curve under the ear.
HULL_BLEND = 0.05
# The hull's normal, made square to a card's line, squared and averaged along it (``frames``), comes to less than this
# where the line runs along it for all its length: such a line has no way out to face.
ALONG_NORMAL = 1e-6
# Strand numbers are the fractional parts of the multiples of the golden ratio's inverse, which spread evenly.
GOLDEN = 0.6180339887498949


@dataclass(frozen=True)
class Hull:
    """The smooth surface the cards' normals are taken from: out from the cranium centre ``centre`` over the head, and
    straight out from the body axis, which runs up at ``axis_y``, below the ``jaw``, turning from one to the other over
    HULL_BLEND round the jaw; the head is ``scale`` times life size."""
    centre: np.ndarray
    axis_y: float
    jaw: float
    scale: float

    @staticmethod
    def of(field):
        """The hull of a head field (``groom.HeadField``)."""
        return Hull(centre=np.asarray(field.centre, dtype=np.float64), axis_y=float(field.axis_y), jaw=float(field.jaw),
                    scale=float(field.scale))

    def normal(self, points):
        """The hull's unit normal at each of ``points`` (..., 3). Over the head it is the ball's alone, so a point there
        may lie on the body axis - the top of the head does - but not by the jaw or below it, nor on the cranium centre."""
        radial = points - self.centre
        level = points - np.array([0.0, self.axis_y, 0.0])
        level[..., 2] = 0.0
        flat = np.linalg.norm(level, axis=-1)
        below = smoothstep(self.jaw + 0.5 * HULL_BLEND * self.scale - points[..., 2], 0.0, HULL_BLEND * self.scale)
        require(bool(np.all(np.linalg.norm(radial, axis=-1) > 0.0)),
                "A card point lies on the cranium centre, where the hull has no normal")
        require(bool(np.all((flat > 0.0) | (below == 0.0))),
                "A card point by the jaw or below it lies on the body axis, where the hull has no normal")
        level = np.divide(level, flat[..., None], out=np.zeros_like(level), where=flat[..., None] > 0.0)
        return unit((1.0 - below[..., None]) * unit(radial) + below[..., None] * level)


@dataclass(frozen=True)
class KnotHull:
    """The knot's own hull: the ellipsoid of its ``radius`` across its ``axis`` and ``height`` along it, round ``centre``
    (``groom.Knot``), whose normals the shell and the cards wound over it take."""
    centre: np.ndarray
    axis: np.ndarray
    radius: float
    height: float

    @staticmethod
    def of(knot):
        """The hull of a knot (``groom.Knot``)."""
        return KnotHull(centre=np.asarray(knot.centre, dtype=np.float64), axis=np.asarray(knot.axis, dtype=np.float64),
                        radius=float(knot.radius), height=float(knot.height))

    def ratio(self, points):
        """How far out each of ``points`` (..., 3) lies from the centre, as a share of the ellipsoid through it: 1 on it."""
        offset = points - self.centre
        along = offset @ self.axis
        across = offset - along[..., None] * self.axis
        return np.sqrt(np.linalg.norm(across, axis=-1) ** 2 / self.radius ** 2 + along ** 2 / self.height ** 2)

    def least(self, starts, ends):
        """The least ``ratio`` along each straight edge from ``starts`` to ``ends`` (N, 3 each): squared, the ratio is a
        quadratic along the edge, least where its slope is nought or else at an end."""
        offset, edge = starts - self.centre, ends - starts
        along, rise = offset @ self.axis, edge @ self.axis
        across, turn = offset - along[:, None] * self.axis, edge - rise[:, None] * self.axis
        slope = (across * turn).sum(axis=1) / self.radius ** 2 + along * rise / self.height ** 2
        curve = (turn * turn).sum(axis=1) / self.radius ** 2 + rise ** 2 / self.height ** 2
        share = np.clip(np.divide(-slope, curve, out=np.zeros(len(edge)), where=curve > 0.0), 0.0, 1.0)
        return self.ratio(starts + share[:, None] * edge)

    def normal(self, points):
        offset = points - self.centre
        along = offset @ self.axis
        across = offset - along[..., None] * self.axis
        return unit(across / self.radius ** 2 + (along / self.height ** 2)[..., None] * self.axis)


@dataclass(frozen=True, eq=False)
class Card:
    """One card: its ``group`` (a strand group, or "flyaways") and the zone, layer and atlas slot (by its place in
    ``atlas.LAYOUT``, None until one is chosen) it takes; its rings, from the root to the tip, at arc lengths ``along``
    on its line ``line``, each with the unit direction ``across`` it, the unit direction ``face`` its front faces
    (square to the line and to ``across``), the hull's ``normal`` carried along the line (``frames``), which it is lit
    by, and the half-width ``half``; and the strands it was swept from, by their place in the strand group ``source``
    (``members``), which a slot may be drawn from."""
    group: str
    source: str
    zone: str
    layer: int
    line: np.ndarray
    across: np.ndarray
    face: np.ndarray
    normal: np.ndarray
    half: np.ndarray
    along: np.ndarray
    members: np.ndarray
    slot: int | None = None

    @property
    def length(self):
        return float(self.along[-1])

    def but(self, **changed):
        """This card with the fields ``changed`` changed."""
        return dataclasses.replace(self, **changed)


@dataclass(frozen=True, eq=False)
class Mesh:
    """Triangles with a corner's texture coordinates and normal at each vertex: ``points`` (V, 3), ``triangles`` (T, 3),
    ``uv`` (V, 2), ``normals`` (V, 3), and for each triangle the ``layer`` it is drawn in and the ``card`` it belongs to
    (by place in ``Hair.cards``), -1 on the cap and the shell."""
    points: np.ndarray
    triangles: np.ndarray
    uv: np.ndarray
    normals: np.ndarray
    layer: np.ndarray
    card: np.ndarray


@dataclass(frozen=True, eq=False)
class Hair:
    """What ``make`` makes: the ``cards``; the meshes of each level of detail (``lods``, LOD0 first), each by part - the
    cap, the shell and each zone's cards; what each slot of the atlas is drawn from (``drawn``, ``atlas.Drawn``); and
    how many vertices of LOD0's cards were moved to keep them clear of the head, and how far the furthest one was, in
    metres (``cleared``, ``clear``)."""
    cards: list
    lods: tuple
    drawn: list
    cleared: tuple

    def triangles(self, lod):
        """How many triangles each part of the level of detail ``lod`` has."""
        return _counted(self.lods[lod])


def _counted(parts):
    return {name: len(mesh.triangles) for name, mesh in parts.items()}


def line(paths, rings, scale):
    """The line of a clump of strands ``paths`` (S, P, 3) and its card's arc lengths: ``rings`` + 1 points from the mean
    root out to where REACH_SHARE of the strands reach, each the mean of the strands' points that far along them.

    Each strand counts fully until FADE before its tip and fades out to all but nothing there (FAINT), so that the line
    does not jump where a short strand ends, and where only strands about to end reach, the line is their mean. Returns
    the line (rings + 1, 3), its points' distances along the strands (rings + 1,), and the strands resampled there
    (S, rings + 1, 3), NaN past each strand's end.
    """
    lengths = hairstyle.arc_lengths(paths)
    reach = float(np.percentile(lengths[:, -1], REACH_SHARE))
    require(reach > 0.0, "A clump's strands have no length")
    at = np.linspace(0.0, reach, rings + 1)
    points = hairstyle.resample(paths, lengths, at)
    weight = smoothstep(lengths[:, -1:] - at[None, :], 0.0, FADE * scale) + FAINT
    weight[np.isnan(points[..., 0])] = 0.0
    total = weight.sum(axis=0)
    require(bool(np.all(total > 0.0)), "A clump's line runs past every strand of it")
    mean = (np.nan_to_num(points) * weight[..., None]).sum(axis=0) / total[:, None]
    return mean, at, points


def _carried(along, steps):
    """A unit direction square to a line at each of its points, carried from each point to the next with as little
    turning about the line as can be: the rotation-minimising frame of double reflection (Wang, Juettler, Zheng and Liu,
    2008), from the axis that lies furthest from the line's first direction. ``along`` (K, 3) are the line's unit
    directions at its points and ``steps`` (K - 1, 3) the steps between them."""
    seed = np.eye(3)[int(np.argmin(np.abs(along[0])))]
    carried = np.empty_like(along)
    carried[0] = unit(seed - (seed @ along[0]) * along[0])
    for index, step in enumerate(steps):
        reach = step @ step
        reflected = carried[index] - (2.0 / reach) * (step @ carried[index]) * step
        turned = along[index] - (2.0 / reach) * (step @ along[index]) * step
        rest = along[index + 1] - turned
        # Where the first reflection already turns the direction along the line onto the next, it is the whole turn.
        if rest @ rest > 0.0:
            reflected = reflected - (2.0 / (rest @ rest)) * (rest @ reflected) * rest
        carried[index + 1] = unit(reflected - (reflected @ along[index + 1]) * along[index + 1])
    return carried


def frames(points, at, hull, scale):
    """For a line ``points`` (K, 3) at arc lengths ``at`` (K,): the unit direction along it, the unit direction its card
    faces out, square to the line, which the card is lit by, and the unit direction across it, face cross along, each
    (K, 3).

    The face is found against a frame carried along the line without turning about it (``_carried``): the plane through
    the line that holds the hull's normal is measured against that frame ring by ring, averaged over the rings near each,
    weighted by how near (TWIST) and by the square of how far the line runs from the normal, and carried on from ring to
    ring without jumping by a half turn; the face then takes the side of that plane that faces out over the line as a
    whole. Over a ball the two frames turn alike, and the face is the normal made square to the line. Where the line
    runs along the normal - the back hair down the nape, the crown's hair rising into the knot - the normal made square
    to it is small and flips over as the line passes it: the plane there is its neighbours', and the card faces on as
    it did. Taken ring by ring, the cards of 26 of head H's clumps turned over between two rings there.
    """
    steps = np.diff(points, axis=0)
    require(bool(np.all(np.linalg.norm(steps, axis=1) > 0.0)), "A card's line stands still")
    along = np.gradient(points, axis=0)
    require(bool(np.all(np.linalg.norm(along, axis=1) > 0.0)), "A card's line turns straight back on itself")
    along = unit(along)
    out = hull.normal(points)
    out = out - (out * along).sum(axis=1, keepdims=True) * along
    carried = _carried(along, steps)
    other = np.cross(along, carried)
    c, d = (out * carried).sum(axis=1), (out * other).sum(axis=1)
    near = np.exp(-0.5 * ((at[:, None] - at[None, :]) / (TWIST * scale)) ** 2)
    cosine, sine = near @ (c * c - d * d), near @ (2.0 * c * d)
    require(bool(np.all(np.hypot(cosine, sine) > ALONG_NORMAL)),
            "A card's line runs along the hull's normal all its length: it faces no way out")
    roll = 0.5 * np.unwrap(np.arctan2(sine, cosine))
    face = np.cos(roll)[:, None] * carried + np.sin(roll)[:, None] * other
    if float((face * out).sum()) < 0.0:
        face = -face
    return along, face, unit(np.cross(face, along))


def segments(length, group, scale):
    """How many segments a card ``length`` long takes in ``group``."""
    return max(MIN_SEGMENTS, int(math.ceil(length / (SEGMENT[group] * scale))))


def turn(at, sideways, outwards, scale):
    """How far each ring of a card turns about its line, from its ``across`` towards its normal, to lie in the plane
    its clump's strands spread widest in: ``sideways`` and ``outwards`` (S, K) are the strands' offsets from the line
    along those two, NaN past a strand's end, at the rings' arc lengths ``at`` (K,). The spread's moments of the rings
    near each are summed, weighted by how near (TWIST), so that where the clump is round the ring takes the turn of its
    neighbours; a clump with no spread does not turn.

    A plane turned half round is the same plane, so the turn is carried on from ring to ring without jumping by a half
    turn, and then taken as near none as can be over the whole card, so that it faces out from the head over most of
    its length. Taken ring by ring between -90 and 90 degrees, 14 cards of head H's locks, back hair and tail turned
    over between two rings, where their clumps' widest way passed through the normal."""
    reached = ~np.isnan(sideways)
    a, n = np.where(reached, sideways, 0.0), np.where(reached, outwards, 0.0)
    near = np.exp(-0.5 * ((at[:, None] - at[None, :]) / (TWIST * scale)) ** 2)
    double = np.unwrap(np.arctan2(2.0 * near @ (a * n).sum(axis=0), near @ (a * a - n * n).sum(axis=0)))
    turned = 0.5 * double
    return turned - math.pi * round(float(turned.mean()) / math.pi)


def _unfolded(points, group):
    """How many of the points of a line of ``group`` (K, 3) come before it first turns back on itself by more than
    TURN_BACK (all of them where it never does): two segments at least, or the line is refused."""
    steps = np.diff(points, axis=0)
    require(bool(np.all(np.linalg.norm(steps, axis=1) > 0.0)), "A card's line stands still")
    steps = unit(steps)
    folds = np.nonzero((steps[1:] * steps[:-1]).sum(axis=1) < math.cos(math.radians(TURN_BACK)))[0]
    keep = len(points) if len(folds) == 0 else int(folds[0]) + 2
    require(keep >= 3, f"A {group} card's line turns back on itself at its first ring")
    return keep


def sweep(group, paths, members, hull, scale):
    """The card of the clump ``members`` (by place in the group) of ``group``'s strands ``paths``: its line, its rings
    as wide as WIDTH_SHARE of its strands lie from the line across it, with its ``layer`` and zone; ``hull`` gives its
    normals. A clump the groom drew (CLUMPED) is a lock of hair, flat or round as the groom made it, and its card turns
    into the plane it is widest in (``turn``); the crown's and the knot's clumps are only gathered here, patches of the
    hair over the head and the knot, and their cards lie as the hull does."""
    clump = paths[members]
    reach = float(np.percentile(hairstyle.arc_lengths(clump)[:, -1], REACH_SHARE))
    middle, at, points = line(clump, segments(reach, group, scale), scale)
    keep = _unfolded(middle, group)
    middle, at, points = middle[:keep], at[:keep], points[:, :keep]
    along, normal, across = frames(middle, at, hull, scale)
    offset = points - middle[None]
    face = normal
    if group in CLUMPED:
        angle = turn(at, (offset * across[None]).sum(axis=-1), (offset * normal[None]).sum(axis=-1), scale)[:, None]
        across, face = np.cos(angle) * across + np.sin(angle) * normal, np.cos(angle) * normal - np.sin(angle) * across
    return Card(group=group, source=group, zone=ZONE[group], layer=LAYER[group], line=middle, across=across, face=face,
                normal=normal, half=_half(np.abs((offset * across[None]).sum(axis=-1)), scale), along=at, members=members)


def _half(spread, scale):
    """The half-widths (K,) of a card whose strands lie ``spread`` (S, K) from its line across it, NaN past a strand's
    end: WIDTH_SHARE of them at each ring, smoothed over three rings, and NARROWEST at least. Every ring has a strand:
    the line runs no further than the longest strand reaches."""
    reached = ~np.isnan(spread)
    half = np.array([np.percentile(spread[reached[:, k], k], WIDTH_SHARE) for k in range(spread.shape[1])])
    return np.maximum(np.convolve(np.pad(half, 1, mode="edge"), np.full(3, 1.0 / 3.0), mode="valid"), NARROWEST * scale)


def crossing(card, paths, scale):
    """The card that crosses ``card``, as swept from its group's strands ``paths``: on the same line, turned a quarter
    round it, and as wide as its strands lie from the line that way."""
    clump = paths[card.members]
    offset = hairstyle.resample(clump, hairstyle.arc_lengths(clump), card.along) - card.line[None]
    return card.but(across=card.face, face=-card.across, half=_half(np.abs((offset * card.face[None]).sum(axis=-1)), scale))


def strays(paths, card):
    """How far each strand of ``card``'s clump (``paths`` are its group's) lies from the card's line at its furthest,
    over the card's rings it reaches."""
    clump = paths[card.members]
    points = hairstyle.resample(clump, hairstyle.arc_lengths(clump), card.along)
    distance = np.linalg.norm(points - card.line[None], axis=-1)
    return np.where(np.isnan(distance), 0.0, distance).max(axis=1)


def gather(points, count):
    """At most ``count`` clumps of ``points`` (S, D) by farthest-point sampling, with no random numbers: the first seed
    is the point furthest from their mean, each next the point furthest from every seed so far, the first such in order
    where two are as far, until ``count`` are taken or every point lies on a seed, so that no two seeds lie in one place
    and no clump is empty; then every point joins its nearest seed (the first in order where two are as near). Returns
    the seeds' places and each point's clump."""
    require(len(points) >= 1 and count >= 1, "Nothing to gather into clumps")
    seeds = [int(np.argmax(np.linalg.norm(points - points.mean(axis=0), axis=1)))]
    nearest = np.linalg.norm(points - points[seeds[0]], axis=1)
    while len(seeds) < count and float(nearest.max()) > 0.0:
        seeds.append(int(np.argmax(nearest)))
        nearest = np.minimum(nearest, np.linalg.norm(points - points[seeds[-1]], axis=1))
    seeds = np.array(seeds)
    member = np.empty(len(points), dtype=np.int64)
    for begin in range(0, len(points), 4096):
        block = points[begin:begin + 4096, None, :] - points[seeds][None, :, :]
        member[begin:begin + 4096] = np.linalg.norm(block, axis=2).argmin(axis=1)
    return seeds, member


def clear(points, field):
    """``points`` (..., 3) with every one over the head - above the jaw, where ``field.outside`` measures the head -
    that lies nearer the head than CLEAR moved out to CLEAR along the line from the cranium centre
    (``field.clear_head``), and how far each was moved (...). However many move - the crown's cards lie as low as the
    cap over much of their length - none may move further than CLEAR_FURTHEST: a point deeper in the head was not laid
    over it, and is refused rather than moved."""
    flat = points.reshape(-1, 3)
    over = flat[:, 2] > field.jaw
    moved, moves = flat.copy(), np.zeros(len(flat))
    moved[over], moves[over] = field.clear_head(flat[over], CLEAR * field.scale, 1.0, CLEAR_FURTHEST * field.scale, "a hair card")
    return moved.reshape(points.shape), moves.reshape(points.shape[:-1])


def off_shell(points, hull, scale):
    """``points`` (..., 3) with every one nearer the knot's shell (``hull``, a ``KnotHull``) than CLEAR (at life size,
    along the knot's shorter half-axis) moved straight out from the knot's centre to that far. The line of a card wound
    over the knot is the mean of strands that curve round it, and lies inside them: on head H's knot every card's line
    ran 4 to 8 per cent of the knot's size inside the shell, which hid them."""
    least = SHELL + CLEAR * scale / min(hull.radius, hull.height)
    ratio = hull.ratio(points)
    require(bool(np.all(ratio > 0.0)), "A point of a knot card lies on the knot's centre, in no direction from it")
    return np.where((ratio < least)[..., None], hull.centre + (points - hull.centre) * (least / ratio)[..., None], points)


def uncovered(starts, ends, field, knot=None):
    """Whether the whole of each straight edge from ``starts`` to ``ends`` (N, 3 each) lies where neither the cap nor the
    knot's shell covers it: over the head - above the jaw, where ``field.outside`` measures the head, as in ``clear`` -
    no nearer the head than the cap stands off it (CAP_LIFT, at the field's size), which is read along each edge that
    rises above the jaw at points no further apart than CAP_STEP, at the field's size, its ends among them; and, asked
    for a card of the knot (``knot``, its ``KnotHull``), nowhere inside the knot's shell (``KnotHull.least``). An edge
    of no length is its one point. A card's own points stand CLEAR off both (``clear``, ``off_shell``); this is asked of
    the edges of the strip a coarser level of detail draws between the rings it keeps (``rings_kept``), which cut the
    corners the card turns over them."""
    starts, ends = (np.asarray(points, dtype=np.float64) for points in (starts, ends))
    require(starts.ndim == 2 and starts.shape[1] == 3 and ends.shape == starts.shape,
            f"Edges asked about run from points of three numbers each to as many more, not from an array of shape {starts.shape} "
            f"to one of {ends.shape}")
    require(bool(np.isfinite(starts).all() and np.isfinite(ends).all()), "The ends of the edges asked about must be finite")
    free = np.ones(len(starts), dtype=bool)
    over = np.maximum(starts[:, 2], ends[:, 2]) > field.jaw
    if over.any():
        first, edge = starts[over], ends[over] - starts[over]
        counts = np.ceil(np.linalg.norm(edge, axis=1) / (CAP_STEP * field.scale)).astype(int) + 1
        owner = np.repeat(np.arange(len(counts)), counts)
        begins = np.cumsum(counts) - counts
        share = (np.arange(int(counts.sum())) - begins[owner]) / np.maximum(counts - 1, 1)[owner]
        points = first[owner] + share[:, None] * edge[owner]
        high = points[:, 2] > field.jaw
        off_cap = np.ones(len(points), dtype=bool)
        off_cap[high] = field.outside(points[high]) >= CAP_LIFT * field.scale
        free[over] = np.logical_and.reduceat(off_cap, begins)
    if knot is not None:
        free &= knot.least(starts, ends) >= SHELL
    return free


def _strip(card, rings, field, knot):
    """The vertices of ``card``'s rings ``rings`` (by place; the root's first), three across each, their texture
    coordinates in its slot and their normals, the strip's triangles, each turned to face along the card's ``face``, and
    how far each vertex but the root ring's was moved to keep it clear of the head (``clear``).

    The root ring is moved whole straight in, along the line from the cranium centre to the card's root, until the
    highest of its vertices lies ROOT_DEPTH under the skin, so that the cap hides where the card ends: sunk at its line
    alone, the edges of wide and turned cards' roots stood up to 9 mm off head H, and each vertex sunk along its own line
    would fold a ring that stands out from the head, as a crossing card's does, onto one point. A knot card's root lies
    on the knot, and its whole strip is kept clear of the knot's shell (``knot``, ``off_shell``). Each ring's normal is
    its hull normal leant towards its face (FRONT)."""
    require(card.slot is not None, f"A {card.group} card takes no slot of the atlas")
    slot = atlas.LAYOUT[card.slot]
    middle, across, face, half = card.line[rings], card.across[rings], card.face[rings], card.half[rings]
    points = np.stack([middle - half[:, None] * across, middle + BULGE * half[:, None] * face, middle + half[:, None] * across], axis=1)
    if card.group == "Knot":
        points = off_shell(points, knot, field.scale)
    else:
        sink = float(field.outside(points[0]).max()) + ROOT_DEPTH * field.scale
        points[0] = points[0] - sink * unit(card.line[0] - field.centre)
    points[1:], moves = clear(points[1:], field)
    down = 1.0 - card.along[rings] / card.length
    uv = slot.uv(np.tile([0.0, 0.5, 1.0], len(rings)), np.repeat(down, 3))
    index = np.arange(3 * len(rings)).reshape(-1, 3)
    a, b, c, d = index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]
    # Across, then down the card: (across x down) faces opposite ``face``, so each quad goes a, d, c and a, c, b, cut
    # along the diagonal from a, vertex j of a ring, to c, vertex j + 1 of the next (``_edges``).
    triangles = np.concatenate([np.stack([a, d, c], axis=-1), np.stack([a, c, b], axis=-1)], axis=1).reshape(-1, 3)
    normal = card.normal[rings]
    normal = unit(normal + np.maximum(FRONT - (normal * face).sum(axis=1), 0.0)[:, None] * face)
    return points.reshape(-1, 3), uv, np.repeat(normal, 3, axis=0), triangles, moves


def _merge(parts):
    """One ``Mesh`` of ``parts``: (points, uv, normals, triangles, layer, card) each."""
    offsets = np.cumsum([0] + [len(part[0]) for part in parts])
    return Mesh(points=np.concatenate([part[0] for part in parts]), uv=np.concatenate([part[1] for part in parts]),
                normals=np.concatenate([part[2] for part in parts]),
                triangles=np.concatenate([part[3] + offset for part, offset in zip(parts, offsets)]),
                layer=np.concatenate([np.full(len(part[3]), part[4]) for part in parts]),
                card=np.concatenate([np.full(len(part[3]), part[5]) for part in parts]))


def _off_edges(strip, first, last):
    """How far each vertex of the rings of ``strip`` (K, 3, 3) between its rings ``first`` and ``last`` lies off the
    straight edge between the same vertex of those two, an edge of the strip through them alone (``_edges``):
    (last - first - 1, 3). Where the two rings share a vertex the edge is that point."""
    start, edge = strip[first], strip[last] - strip[first]
    offset = strip[first + 1:last] - start
    length = (edge * edge).sum(axis=-1)
    share = np.divide((offset * edge).sum(axis=-1), length, out=np.zeros(offset.shape[:-1]), where=length > 0.0)
    return np.linalg.norm(offset - np.clip(share, 0.0, 1.0)[..., None] * edge, axis=-1)


def _edges(strip, first, last):
    """The edges of the strip through the rings ``first`` and ``last`` of ``strip`` (K, 3, 3) alone, between the two:
    from each vertex of the first to the same vertex of the last, and the diagonals its two quads there are cut along,
    from vertex j of the first to vertex j + 1 of the last (``_strip``): their starts and their ends, (5, 3) each."""
    return np.concatenate([strip[first], strip[first, :2]]), np.concatenate([strip[last], strip[last, 1:]])


def _spared(strip, first, last, within, free):
    """Whether the rings of ``strip`` between its rings ``first`` and ``last`` are left out when those two are kept
    (``rings_kept``)."""
    if float(_off_edges(strip, first, last).max()) > within:
        return False
    if free is None:
        return True
    starts, ends = _edges(strip, first, last)
    told = np.asarray(free(starts, ends))
    require(told.shape == (len(starts),) and told.dtype == np.bool_,
            f"Where a strip may pass is told by a truth for each of the {len(starts)} edges asked about, "
            f"not by an array of shape {told.shape} of {told.dtype}")
    return bool(told.all())


def rings_kept(strip, within, free=None):
    """The rings of ``strip`` (K, 3, 3: K rings of three vertices, root first) that a coarser level of detail keeps: the
    first, the last, and those between that hold every ring left out within ``within`` of the strip through the rings
    kept - each of its three vertices within ``within`` of the straight edge between the same vertex of the rings kept
    on either side of it, which is an edge of that strip - and hold that strip where it may pass: ``free``, where one is
    given, tells of straight edges from points (N, 3) to points (N, 3) whether the whole of each lies where a strip may
    (N truths), and is asked about every edge of the strip between two rings kept with rings left out between them
    (``_edges``). From each ring kept the next is the last one before the first that would leave a ring between them
    further off, or an edge where it may not pass, so that a straight strip that may pass anywhere keeps its two ends
    alone however many rings it has, and one that curves, waves, turns about its line or lies close over what it may not
    enter what that needs, wherever along it."""
    require(strip.ndim == 3 and strip.shape[1:] == (3, 3) and len(strip) >= 2,
            f"A strip is two rings or more of three points each, not an array of shape {strip.shape}")
    holes = int(np.count_nonzero(~np.isfinite(strip)))
    require(holes == 0, f"{holes} of a strip's {strip.size} coordinates are not finite")
    require(math.isfinite(within) and within >= 0.0, f"A ring is left out within a finite distance that is not negative, not {within!r}")
    kept, last = [0], len(strip) - 1
    while kept[-1] < last:
        following = kept[-1] + 1
        while following < last and _spared(strip, kept[-1], following + 1, within, free):
            following += 1
        kept.append(following)
    return np.array(kept)


def cap_uv(points, centre):
    """Where ``points`` over the scalp fall in the cap's slot: a view of the head from straight above its cranium centre
    ``centre``, the face towards the top of the slot, out to CAP_SPAN degrees from the crown of the head at its edge."""
    azimuth, elevation = angles(unit(points - centre))
    reach = (0.5 * math.pi - elevation) / math.radians(CAP_SPAN)
    require(bool(np.all(reach <= 1.0)), f"A point of the cap or drawn on it lies more than {CAP_SPAN} degrees below the crown of the head")
    return np.stack([0.5 + 0.5 * reach * np.sin(azimuth), 0.5 + 0.5 * reach * np.cos(azimuth)], axis=-1)


def cap(points, triangles, field, hull):
    """The opaque cap over the scalp: the scalp's triangles ``triangles`` of the head ``points``, each vertex lifted to
    CAP_LIFT off the head along the line from the cranium centre. Returns its parts for ``_merge`` and its texture
    coordinates' function."""
    used, local = np.unique(triangles, return_inverse=True)
    lifted = field.on_head(unit(points[used] - field.centre), np.full(len(used), CAP_LIFT * field.scale))
    slot = atlas.LAYOUT[atlas.slots("cap")[0]]
    place = cap_uv(lifted, field.centre)
    uv = slot.uv(place[:, 0], place[:, 1])
    corners = local.reshape(-1, 3)
    normals = hull.normal(lifted)
    # Turn every triangle to face out along the hull.
    facing = np.cross(lifted[corners[:, 1]] - lifted[corners[:, 0]], lifted[corners[:, 2]] - lifted[corners[:, 0]])
    flip = (facing * normals[corners].mean(axis=1)).sum(axis=1) < 0.0
    corners[flip] = corners[flip][:, ::-1]
    return lifted, uv, normals, corners


def _shell_slot():
    """The slot of the knot's zone the shell takes: the one that wraps round its axis."""
    return next(index for index in atlas.slots("knot") if atlas.LAYOUT[index].wrap)


def _knot_frame(knot):
    reference = unit(np.cross(knot.axis, np.array([1.0, 0.0, 0.0])))
    return reference, np.cross(knot.axis, reference)


def _knot_polar(points, knot):
    """How far round from the knot's top each of ``points`` lies, in radians: the angle from its axis on the sphere the
    knot's ellipsoid is squashed from, as the groom winds its strands (``groom.build``)."""
    offset = points - knot.centre
    along = offset @ knot.axis
    return np.arctan2(np.linalg.norm(offset - along[..., None] * knot.axis, axis=-1) / knot.radius, along / knot.height)


def _knot_place(points, knot):
    """Where ``points`` round the knot fall in the shell's slot: round its axis across, from its top (1) down to
    SHELL_POLAR degrees from its axis (0) along."""
    reference, other = _knot_frame(knot)
    offset = points - knot.centre
    wind = np.mod(np.arctan2(offset @ other, offset @ reference), 2.0 * math.pi)
    return wind / (2.0 * math.pi), 1.0 - _knot_polar(points, knot) / math.radians(SHELL_POLAR)


def _below_top(card, knot):
    """``card``, wound over the knot, up to its first ring within KNOT_TOP degrees of the knot's axis."""
    near = np.nonzero(_knot_polar(card.line, knot) < math.radians(KNOT_TOP))[0]
    keep = len(card.along) if len(near) == 0 else int(near[0]) + 1
    require(keep > MIN_SEGMENTS, f"A card of the knot comes within {KNOT_TOP} degrees of its axis {keep - 1} segments from its root")
    return card.but(line=card.line[:keep], across=card.across[:keep], face=card.face[:keep], normal=card.normal[:keep],
                    half=card.half[:keep], along=card.along[:keep])


def shell(knot, rings, columns):
    """The knot's body: the ellipsoid of its size (SHELL of it) from its top down to SHELL_POLAR degrees from its axis,
    in ``rings`` rings of ``columns`` columns, with the seam's column doubled for the slot's two edges. Returns its parts
    for ``_merge``."""
    reference, other = _knot_frame(knot)
    polar = np.radians(np.linspace(0.0, SHELL_POLAR, rings + 1))
    wind = np.linspace(0.0, 2.0 * math.pi, columns + 1)
    p, w = np.meshgrid(polar, wind, indexing="ij")
    round_axis = np.cos(w)[..., None] * reference + np.sin(w)[..., None] * other
    points = (knot.centre + SHELL * (np.sin(p)[..., None] * knot.radius * round_axis
                                     + np.cos(p)[..., None] * knot.height * knot.axis)).reshape(-1, 3)
    uv = atlas.LAYOUT[_shell_slot()].uv((w / (2.0 * math.pi)).ravel(), (1.0 - p / math.radians(SHELL_POLAR)).ravel())
    index = np.arange(len(points)).reshape(rings + 1, columns + 1)
    a, b, c, d = index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]
    # The first ring is the knot's top, one point many times over: of its quads only the triangles a, d, c are not flat.
    quads = np.concatenate([np.stack([a, d, c], axis=-1).reshape(-1, 3), np.stack([a, c, b], axis=-1)[1:].reshape(-1, 3)])
    normals = KnotHull.of(knot).normal(points)
    # The top ring is the knot's pole: its normal is the axis.
    normals[:columns + 1] = knot.axis
    facing = np.cross(points[quads[:, 1]] - points[quads[:, 0]], points[quads[:, 2]] - points[quads[:, 0]])
    flip = (facing * normals[quads].mean(axis=1)).sum(axis=1) < 0.0
    quads[flip] = quads[flip][:, ::-1]
    return points, uv, normals, quads


def _numbers(places):
    """A number from 0 to 1 for each strand at ``places`` in its group that tells neighbours apart: the fractional parts
    of the multiples of GOLDEN, which spread evenly with no random numbers."""
    return np.mod((np.asarray(places, dtype=np.float64) + 1.0) * GOLDEN, 1.0)


def _thinned(count, most):
    """At most ``most`` of ``count`` places, spread evenly over them."""
    return np.unique(np.linspace(0, count - 1, min(count, most)).round().astype(np.int64))


def project(points, line, along):
    """The arc length (N,) of the place on the line ``line`` (K, 3), whose points lie at arc lengths ``along`` (K,),
    nearest each of ``points`` (N, 3); the first such place where two are as near."""
    start, step = line[:-1], np.diff(line, axis=0)
    span = (step ** 2).sum(axis=1)
    require(bool(np.all(span > 0.0)), "A card's line stands still")
    offset = points[:, None, :] - start[None]
    share = np.clip((offset * step[None]).sum(axis=-1) / span[None], 0.0, 1.0)
    segment = ((offset - share[..., None] * step[None]) ** 2).sum(axis=-1).argmin(axis=1)
    return along[segment] + share[np.arange(len(points)), segment] * np.diff(along)[segment]


def _drawn_in_card(card, paths, radii, slot):
    """The strands of ``card`` laid flat in it, for ``slot``: each point where it lies nearest the card's line
    (``project``), across the card from one edge (0) to the other (1) and along it from the tip (0) to the root (1),
    with its depth through the card from the front (0) to the back (1), the strand's root-to-tip position, and the
    slot's scale across. A strand is drawn from its root until it passes the card's tip."""
    chosen = card.members[_thinned(len(card.members), DRAWN_STRANDS)]
    clump = paths[chosen]
    lengths = hairstyle.arc_lengths(clump)
    runs, depths, places, kept = [], [], [], []
    deepest = []
    for index in range(len(clump)):
        at = project(clump[index], card.line, card.along)
        inside = np.cumprod(at < card.length).astype(bool)
        if inside.sum() < 2:
            continue
        at = at[inside]

        def there(values):
            return np.stack([np.interp(at, card.along, values[:, axis]) for axis in range(3)], axis=1)

        offset = clump[index][inside] - there(card.line)
        half = np.interp(at, card.along, card.half)
        runs.append(np.stack([0.5 + 0.5 * (offset * unit(there(card.across))).sum(axis=1) / half, 1.0 - at / card.length], axis=1))
        depths.append((offset * unit(there(card.face))).sum(axis=1))
        places.append(lengths[index][inside] / lengths[index][-1])
        kept.append(index)
        deepest.append(np.abs(depths[-1]).max())
    require(kept, f"No strand of a {card.group} card lies in it")
    reach = max(float(np.percentile(deepest, CARD_DEPTH_SHARE)), DEPTH_FLOOR)
    starts = np.cumsum([0] + [len(run) for run in runs[:-1]])
    return atlas.Drawn(slot=slot, points=np.concatenate(runs), starts=starts,
                       depth=np.clip(0.5 - 0.5 * np.concatenate(depths) / reach, 0.0, 1.0),
                       root_tip=np.concatenate(places), number=_numbers(kept),
                       radius=np.full(len(kept), float(radii.mean())),
                       scale=atlas.LAYOUT[slot].span / (2.0 * float(card.half.mean())))


def _drawn_on_cap(strands, field, slot):
    """The strands over the scalp as the cap's slot shows them (``cap_uv``): the first CAP_REACH of each of at most
    CAP_STRANDS of them, spread over every group but the knot's, with their depth from the front (the furthest off the
    head, 0) to the back (on it, 1)."""
    runs, depths, places, numbers, radii, distances = [], [], [], [], [], []
    names = [name for name in ("Crown", "Fringe", "Locks", "Back", "Tail") if name in strands]
    total = sum(len(strands[name][0]) for name in names)
    for name in names:
        paths, radius = strands[name]
        chosen = _thinned(len(paths), max(1, round(CAP_STRANDS * len(paths) / total)))
        for index, own in zip(chosen, hairstyle.arc_lengths(paths[chosen])):
            inside = own <= CAP_REACH * field.scale
            if inside.sum() < 2:
                continue
            points = paths[index][inside]
            runs.append(cap_uv(points, field.centre))
            depths.append(field.outside(points))
            distances.append(np.linalg.norm(points - field.centre, axis=1))
            places.append(own[inside] / own[-1])
            numbers.append(float(_numbers(index)))
            radii.append(float(radius.mean()))
    require(runs, "No strand lies over the scalp to draw the cap from")
    lift = np.concatenate(depths)
    deepest = max(float(np.percentile(lift, CAP_DEPTH_SHARE)), DEPTH_FLOOR)
    starts = np.cumsum([0] + [len(run) for run in runs[:-1]])
    # Half the slot's span takes the arc from the crown of the head out to CAP_SPAN, on a ball as far from the cranium
    # centre as the strands drawn lie.
    arc = math.radians(CAP_SPAN) * float(np.median(np.concatenate(distances)))
    return atlas.Drawn(slot=slot, points=np.concatenate(runs), starts=starts, depth=np.clip(1.0 - lift / deepest, 0.0, 1.0),
                       root_tip=np.concatenate(places), number=np.array(numbers), radius=np.array(radii),
                       scale=0.5 * atlas.LAYOUT[slot].span / arc)


def _drawn_on_shell(paths, radii, knot, slot):
    """The knot's strands as the shell's slot shows them (``_knot_place``): at most SHELL_STRANDS of them, each run
    unwound round the axis so that it crosses the slot's seam without a jump, with their depth from the front (outside
    the shell, 0) to the back (inside it, 1), over SHELL_DEPTH of its size."""
    chosen = _thinned(len(paths), SHELL_STRANDS)
    hull = KnotHull.of(knot)
    runs, depths, places = [], [], []
    for index in chosen:
        wind, along = _knot_place(paths[index], knot)
        wind = np.unwrap(wind * 2.0 * math.pi) / (2.0 * math.pi)
        runs.append(np.stack([wind, along], axis=1))
        depths.append(np.clip(0.5 - (hull.ratio(paths[index]) - SHELL) / SHELL_DEPTH, 0.0, 1.0))
        places.append(np.linspace(0.0, 1.0, len(wind)))
    starts = np.cumsum([0] + [len(run) for run in runs[:-1]])
    return atlas.Drawn(slot=slot, points=np.concatenate(runs), starts=starts, depth=np.concatenate(depths),
                       root_tip=np.concatenate(places), number=_numbers(chosen), radius=np.full(len(chosen), float(radii.mean())),
                       scale=atlas.LAYOUT[slot].span / (2.0 * math.pi * knot.radius))


def _assign_slots(cards, zone):
    """Each card of ``zone`` with a slot of its zone, and the cards the slots are drawn from.

    A card's width sets how many pixels of its slot a metre of it spans, and so how thick a strand drawn in the slot
    shows on it: the zone's cards are ranked by their mean half-width (the first in order where two are as wide) and
    split into as many runs of neighbouring ranks as the zone has slots, or cards where it has fewer, each run as long
    as the next or one shorter; the cards of each run take one slot, drawn from the card in the middle of the run. Taken
    by how many strands a card holds, every flyaway took one slot, and the side locks' wide cards sampled slots drawn
    from their narrow crossing cards (journal, 2026-11-23, hair cards)."""
    places = [index for index in atlas.slots(zone) if not atlas.LAYOUT[index].opaque]
    here = [index for index, card in enumerate(cards) if card.zone == zone]
    result, sources = list(cards), {}
    if not here:
        return result, sources
    ranked = np.argsort([float(cards[index].half.mean()) for index in here], kind="stable")
    runs = min(len(places), len(here))
    run_of = np.arange(len(here)) * runs // len(here)
    for run in range(runs):
        members = ranked[run_of == run]
        sources[places[run]] = here[int(members[len(members) // 2])]
        for position in members:
            result[here[int(position)]] = cards[here[int(position)]].but(slot=places[run])
    return result, sources


def _check(groomed, scale, scalp_points, scalp_triangles):
    """Refuses, by what is wrong with it, a groom or a scalp the cards cannot be made of."""
    require(math.isfinite(scale) and scale > 0.0, f"The field's scale must be positive and finite, not {scale!r}")
    strands = groomed.strands
    require(set(strands) <= set(ZONE), f"No zone of the atlas takes the strand groups {sorted(set(strands) - set(ZONE))}")
    require("Knot" in strands, "The groom has no knot strands, which the knot's shell is drawn from and its cards are made of")
    for name, (positions, radii) in strands.items():
        require(positions.ndim == 3 and positions.shape[0] >= 1 and positions.shape[1] >= 2 and positions.shape[2] == 3,
                f"The {name} strands must be (strands, points, 3) with a strand and two points at least, not {positions.shape}")
        require(radii.shape == positions.shape[1:2], f"The {name} strands need a radius for each of their {positions.shape[1]} points")
        require(bool(np.isfinite(positions).all()) and bool(np.isfinite(radii).all()), f"The {name} strands are not all finite")
        require(bool(np.all(radii > 0.0)), f"The {name} strands' radii must be positive")
        require(bool(np.all(hairstyle.arc_lengths(positions)[:, -1] > 0.0)), f"A strand of the {name} group has no length")
    for name in CLUMPED:
        if name in strands:
            require(name in groomed.clumps and len(groomed.clumps[name].members) == len(strands[name][0]),
                    f"The groom gives no clumps for its {name} strands, or clumps of another number of strands")
    require(scalp_points.ndim == 2 and scalp_points.shape[1:] == (3,) and bool(np.isfinite(scalp_points).all()),
            "The scalp's points must be finite (N, 3)")
    require(scalp_triangles.ndim == 2 and scalp_triangles.shape[1:] == (3,) and np.issubdtype(scalp_triangles.dtype, np.integer),
            "The scalp's triangles must be (T, 3) whole numbers")
    require(len(scalp_triangles) >= 1, "The scalp needs one triangle at least, for the cap that hides the cards' roots")
    require(bool(np.all((scalp_triangles >= 0) & (scalp_triangles < len(scalp_points)))),
            "The scalp's triangles index points it does not have")


def _levels(cards, field, knot, cap_part):
    """The meshes of each level of detail of ``cards`` - the cap ``cap_part``, the shell of the knot (``knot``, a
    ``KnotHull``) and each zone's cards - and how many vertices of LOD0's cards were moved clear of the head (``clear``)
    and how far the furthest was. LOD0 has every ring of every card, and LOD1 its root ring and those that hold its
    strip within LOD1_WITHIN, at the field's size, of each ring it leaves out, and every edge of it there wholly from
    under the cap and out of the knot's shell (``rings_kept``, of LOD0's strip as it lies: sunk at its root and cleared
    of the head; ``uncovered``), which keeps the ring after a root sunk under the skin; the cap is whole in both, and
    the shell has half its rings and columns in LOD1, which leaves a vertex of LOD0's 1.3 mm off it at the furthest on
    her knot, at life size."""
    lods, cleared, strips = [], None, {}
    for level, (rings, columns) in enumerate(((SHELL_RINGS, SHELL_COLUMNS), (SHELL_RINGS // 2, SHELL_COLUMNS // 2))):
        parts = {"cap": _merge([(*cap_part, LAYER["cap"], -1)]), "shell": _merge([(*shell(knot, rings, columns), LAYER["shell"], -1)])}
        moves = []
        for zone in CARD_ZONES:
            pieces = []
            for index, card in enumerate(cards):
                if card.zone == zone:
                    if level == 0:
                        keep = np.arange(len(card.along))
                    else:
                        # Every card's root but the knot's is sunk under the skin, and the edges from it lie under the
                        # cap where they leave it: asked along the whole of them, LOD1 keeps the ring after the root,
                        # where LOD0's strip has come out from under the cap.
                        free = partial(uncovered, field=field, knot=knot if card.group == "Knot" else None)
                        keep = rings_kept(strips[index], LOD1_WITHIN * field.scale, free)
                    *piece, moved = _strip(card, keep, field, knot)
                    if level == 0:
                        strips[index] = piece[0].reshape(-1, 3, 3)
                    pieces.append((*piece, card.layer, index))
                    moves.append(moved.ravel())
            if pieces:
                parts[zone] = _merge(pieces)
        lods.append(parts)
        if level == 0:
            every = np.concatenate(moves)
            cleared = (int(np.count_nonzero(every)), float(every.max(initial=0.0)))
    return tuple(lods), cleared


def make(groomed, field, scalp_points, scalp_triangles):
    """The hair cards of ``groomed`` (``groom.Groom``) lying on ``field``, over the scalp ``scalp_triangles`` of the head
    ``scalp_points``: a ``Hair``. Refused, with the count, when a level of detail has more triangles than its limit -
    before the atlas's slots are drawn, the long part of the work."""
    strands, scale = groomed.strands, float(field.scale)
    _check(groomed, scale, np.asarray(scalp_points), np.asarray(scalp_triangles))
    hull, knot = Hull.of(field), KnotHull.of(groomed.knot)
    cards, wild = [], []
    for name in ("Crown", "Fringe", "Locks", "Back", "Tail"):
        if name not in strands:
            continue
        paths = strands[name][0]
        if name == "Crown":
            seeds, member = gather(paths[:, 0], CROWN_CLUMPS)
            count = len(seeds)
        else:
            member, count = groomed.clumps[name].members, len(groomed.clumps[name].guides)
        for clump in range(count):
            card = sweep(name, paths, np.nonzero(member == clump)[0], hull, scale)
            if name in WILD:
                wild += [(float(far), name, int(index)) for far, index in zip(strays(paths, card), card.members)]
            cards.append(card)
            if name in CROSSED:
                cards.append(crossing(card, paths, scale))
    # The flyaways: the strands of the crown and the back hair that stray furthest from their clumps' lines, each a
    # narrow card of its own (the first in group and order where two stray as far).
    for _, name, index in sorted(wild, key=lambda item: (-item[0], item[1], item[2]))[:FLYAWAYS]:
        card = sweep(name, strands[name][0], np.array([index]), hull, scale)
        cards.append(card.but(group="flyaways", zone="flyaways", layer=LAYER["flyaways"], half=np.full(len(card.half), NARROWEST * scale)))
    knot_paths = strands["Knot"][0]
    lengths = hairstyle.arc_lengths(knot_paths)
    ways = hairstyle.resample(knot_paths, lengths / lengths[:, -1:], np.linspace(0.0, 1.0, KNOT_SAMPLES))
    seeds, member = gather(ways.reshape(len(knot_paths), -1), KNOT_CARDS)
    for clump in range(len(seeds)):
        cards.append(_below_top(sweep("Knot", knot_paths, np.nonzero(member == clump)[0], knot, scale), groomed.knot))
    sources = {}
    for zone in CARD_ZONES:
        cards, chosen = _assign_slots(cards, zone)
        sources.update(chosen)
    lods, cleared = _levels(cards, field, knot, cap(np.asarray(scalp_points), np.asarray(scalp_triangles), field, hull))
    for level, limit in enumerate((LOD0_LIMIT, LOD1_LIMIT)):
        counted = _counted(lods[level])
        total = sum(counted.values())
        require(total <= limit, f"LOD{level} of the hair cards has {total} triangles, more than its {limit}: "
                                f"{', '.join(f'{name} {count}' for name, count in counted.items())}")
    drawn = [_drawn_in_card(cards[index], *strands[cards[index].source], slot) for slot, index in sorted(sources.items())]
    drawn.append(_drawn_on_cap(strands, field, atlas.slots("cap")[0]))
    drawn.append(_drawn_on_shell(*strands["Knot"], groomed.knot, _shell_slot()))
    return Hair(cards=cards, lods=lods, drawn=drawn, cleared=cleared)
