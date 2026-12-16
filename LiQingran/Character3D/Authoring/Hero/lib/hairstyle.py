"""The hair style the groom follows, which section of the scalp every root grows in, where the tail's roots lie, which
clump each strand is drawn into, how the hair is cut and laid below the jaw and how wide it is measured to lie, and the
random numbers each strand group draws, in plain numpy.

The scalp is parted by how far round from the face a root lies, how high it lies and how far behind the hairline:
the fringe over the forehead, a lock before each ear that ends at the collarbone, the loose hair behind the ears that
falls down the back, and the crown between them, which is drawn up into the top knot. ``lib/groom.py`` lays each
section's strands on the head; it runs only in Blender, so what can be checked without the head lives here, and the head
as the hair meets it in ``lib/headtable.py``.

Below the jaw the hair is styled after it is grown (``cut_depths``, ``cut``, ``fall``): the fifth gate approved the head
with the hair as it lies on it down to the jaw, the second review of the whole figure asked for shorter side locks and
for back hair that leaves the shoulders bare, and the seventh gate's review for back hair cut to the drawing's length
in looser waves (journal, 2026-12-04). Styling what is grown, rather than growing it otherwise, leaves every point at or
above the jaw where the gate saw it.
"""
import math
import statistics
from dataclasses import dataclass

import numpy as np

from . import document
from .ease import smoothstep
from .paths import require

# What the checks on a style call it.
_STYLE = "hair style"
# Over this much of its width at each side (degrees) the fringe's tips fall and turn towards the temples, so a
# fringe must reach at least this far round from the face.
FRINGE_SIDES = 20.0
# How widely the tail's roots spread round the back of the head (degrees): the standard deviation of a normal
# spread, before it is cut off at ``Style.back_from``.
TAIL_SPREAD = 42.0
# A side lock's hairs are drawn LOCK_POINT of the way to the line of their ribbon at its end, so that it ends in a
# point as a wisp of the fringe does, which the groom pulls 0.88 of the way to its guide; over the first LOCK_LOOSE of
# the way down from the jaw to its end the ribbon lies as it was grown.
LOCK_POINT = 0.85
LOCK_LOOSE = 0.2
# The heights at which a ribbon's line is taken, from the jaw to its end: 2 mm apart and less for a lock that ends
# within 10 cm of the jaw.
CUT_ROWS = 48
# How a ribbon's hairs end above its end: the share of them that reach to within a given way of it grows as that way's
# 1 / CUT_TAPER-th power. With the fringe's THIN_TAPER, forty in a hundred of a ribbon's hairs reached to within 3 mm of
# its end, and the lock, a centimetre wide, read as cut straight (journal, 2026-12-04); with 1.3 it is fifteen in a
# hundred.
CUT_TAPER = 1.3
# The same law's power for the hairs of a wisp of the fringe (``groom.build``) and of a clump of the hair down the back
# (``fall``), which end nearer their wisp's or clump's end: half of them within 0.18 of the way they are thinned over.
THIN_TAPER = 2.5
# The hair down the back (``fall``); depths are metres below the jaw at life size, measured on her figure and on the
# three-view drawing (journal, 2026-12-04, where the readings are).
# By BEHIND_BY the hair has swept back behind the neck: at the sheet's edge the top of her trapezius lies 56 mm below
# the jaw, and hair still beside the neck there lands on it and is pushed out along the shoulder, as a cape.
BEHIND_BY = 0.055
# From ROUND_FROM to ROUND_BY the sheet turns from lying behind the back of the neck to bending round the back: above
# the first the shoulders are narrower than the sheet, at the second, her shoulder line, the back is wider than it.
# It bends no further round than ROUND forward of where the back lies behind the axis: at the sheet's edge her back lies
# 9 to 24 mm forward of that from the shoulder line to the waist band, and further round lie the sides of her waist and
# the gap between her body and her sleeves, where hair would be inside the garments.
ROUND_FROM, ROUND_BY = 0.07, 0.12
ROUND = 0.025
# The sheet is ``Style.back_spread`` times as wide as at the jaw at her shoulder line and where the drawing's hair is
# widest, a little below the top of the waist band.
SHOULDERS, WIDEST = 0.114, 0.36
# How far from its clump's depth in the sheet a hair lies, in the sheet's thickness.
LAYER_WITHIN = 0.1
# The steps ``behind`` takes round the body's outline to the point that lies a given way to the side: each leaves a
# share of the last one's error, none on a flat back and 0.36 of it 0.6 of the way out on a round one.
BEHIND_STEPS = 6
# The sheet's edge is where this share (percent) of its strands lie nearer its middle as they pass the jaw, and a
# clump's length that of this share of its hairs: one stray hair sets neither.
EDGE_SHARE = 98.0
LONGEST_SHARE = 95.0
# The hem rises towards the sheet's edges as this power of the way out from its middle. The drawing's is as wide as
# the sheet 114 mm above its lowest tip, 0.69 as wide 52 mm above it and 0.31 as wide 19 mm above it, and ends in a
# point. Cut at the drawing's length (``Style.back_cut``), with the clumps' own unevenness and thinning, 1.4 makes it
# 0.57 and 0.44 as wide there on her and 0.15 at the lowest tips; 2.0 leaves it 0.40 as wide at its lowest tips, and
# the 3.0 that suited the hair grown 17 cm longer, where 2.3 read as a long point, 0.43: a round hem (journal,
# 2026-12-04, section 174).
TAPER_POWER = 1.4
# How much of a clump's unevenness it shares with its neighbours (the rest is its own), and how far apart, across the
# sheet, the hem's longer and shorter wisps lie (metres at life size): the drawing's hem ends in five to eight wisps.
ALIKE = 0.6
WISPS = (0.023, 0.041, 0.067)
# A strand is drawn CLUMP of the way to its clump's guide down the back and FALL_POINT at the clump's end, as the groom
# draws it 0.55 of the way on the head: the drawing's hair hangs smooth to the shoulder blades and parts into wavy,
# pointed locks below them.
CLUMP = 0.60
FALL_POINT = 0.92
# The waves begin at WAVE_FROM and are full at WAVE_FULL (the drawing's hair is straight to below the shoulder blades
# and waved from the waist band down), swing WAVE_GAIN wider again at a clump's end, and take the hair WAVE_OUT of
# their swing off the back. They are drawn lock by lock (``locks_across``): the clumps that pass the jaw within a
# lock's width of its first, drawn between the two LOCK_WIDTH (metres at life size), wave as one, each clump OUT_OF_STEP
# radians out of step with its lock at most and each strand STRAND_OUT_OF_STEP with its clump, and each lock out of
# step with every other, 1 - WAVE_UNEVEN to 1 + WAVE_UNEVEN as wide as the style's and WAVELENGTH_SPREAD longer or
# shorter. Down a lock its waves come up to IRREGULAR radians early or late over BEAT of them, and swell and shrink by
# SWELL over SWELL_BEAT of them, and the lock sweeps to and fro across the sheet over its neighbours
# (``Style.back_sweep``) once every SWEEP_OVER metres. The drawing's locks are 2 to 4 cm wide and cross one another, their
# waves 9.5 to 12.4 cm long; clump by clump in step across smooth stretches of the sheet, all as long and as wide, they
# read as a crimp, and each clump on its own as a net of crossing locks (journal, 2026-12-04, section 175).
WAVE_FROM, WAVE_FULL = 0.16, 0.30
WAVE_GAIN = 0.3
WAVE_OUT = 0.25
LOCK_WIDTH = (0.012, 0.022)
WAVE_UNEVEN = 0.25
WAVELENGTH_SPREAD = 0.08
OUT_OF_STEP = 0.25
STRAND_OUT_OF_STEP = 0.2
IRREGULAR, BEAT = 0.3, 2.6
SWELL, SWELL_BEAT = 0.3, 1.7
SWEEP_OVER = 0.36
# The frizz below the jaw: full FRIZZ_BY below it, in slow turns of these many to a strand's length below the jaw, as
# the groom's on the head, which reads the turns from here (``groom._frizz``); one hair in STRAY strays STRAY_GAIN
# times as far, as one of the back hair as it is grown does there. Each turn takes a hair a normal draw of the frizz to
# the side, and FRIZZ_FURTHEST of it at most: unbounded, one stray hair in the sheet's 57,000 came 6 cm out of it, into
# the gap between her body and her sleeve, 29 mm inside the garments, and laying it over them was refused (journal,
# 2026-12-04).
FRIZZ_BY = 0.08
FRIZZ_TURNS = (0.7, 1.9, 4.3)
FRIZZ_FURTHEST = 2.0
STRAY = 0.015
STRAY_GAIN = 5.0
# The fewest points a strand may have below the jaw for its waves to be drawn.
FALL_FEWEST = 8
# The points of a strand of the back hair or the tail once it is laid below the jaw, which the groom hands to ``fall``:
# 18 mm apart there on her figure, six to one of its waves, where the 30 it is grown with lay 36 mm apart, three to a
# wave. Kept here, where the tests of the groom can read it: ``lib/groom.py`` is imported only in Blender.
FALL_POINTS = 48
# The fewest points of the hair near a height that say how wide it lies there (``half_width``): of a hundred, two lie
# beyond the edge that EDGE_SHARE gives.
WIDTH_FEWEST = 100


@dataclass(frozen=True, kw_only=True)
class Style:
    """Half-up hair with an airy fringe over the brows and a lock before each ear. Lengths are metres at life size.

    Both reference paintings show the fringe ending at about the brows in thin, separate, pointed wisps that the
    forehead shows through, and a lock falling from each temple over the front of the ear and down the side of the
    face, so that of each ear only the back and the lobe show, the earrings hanging from the lobes; the hair behind the
    ears falls down the back. In the three-view drawing each lock is thin and ends in a point about the collarbone,
    and the back hair hangs behind the shoulders, the robe showing on both, in a sheet little wider than the head
    that waves from the waist down, in loose waves whose locks cross one another, and ends in uneven, pointed wisps,
    its lowest about 56 cm below the chin. Angles round the head are measured from the face; every field is checked when
    a style is made.
    """
    strands: int = 100000
    # The fringe is cut from a shallow section that is combed forward whole, so the hairline never shows; the
    # section is shallow enough that the forehead shows between the wisps. Thinned at the hairline as well, a draft of
    # the fourth gate's fringe showed the forehead through its upper half too, like a veil (journal, 2026-11-20,
    # seventh round): it is thinned towards its tips instead, by parting into more and finer wisps. In both paintings
    # the wisps end at about the brows, which show between and below them; the fourth gate's, 5 mm lower, crossed the
    # whole brow (journal, 2026-11-21).
    fringe_band: float = 0.024        # how far behind the hairline the fringe takes its roots
    fringe_share: tuple = (1.0, 0.85)  # share of those roots at the hairline and at the back of the band
    # Behind the band the fringe's share falls to nothing over this distance, so that its roots and the crown's mix:
    # cut on a line, the fringe combed forward and the crown combed back part there and show the scalp as a dark band.
    fringe_feather: float = 0.012
    fringe_tip: float = 0.0150        # height of the central fringe tips above the pupils
    fringe_ragged: float = 0.0060     # how much the wisps differ in length (standard deviation)
    fringe_thin: float = 0.034        # how far above its tip a wisp's shortest hairs end, so that it tapers
    fringe_fall: float = 0.050        # how much lower the tips hang at the temples
    fringe_sweep: float = 10.0        # how far the temple locks turn back towards the ears (degrees)
    fringe_part: float = 0.5          # how far each half turns away from the centre line (degrees)
    fringe_locks: int = 85
    fringe_reach: float = 47.0        # how far round from the face the fringe takes its roots (degrees); the side locks start there
    lock_band: float = 0.055          # how far behind the temple hairline the side locks take their roots
    lock_share: float = 0.95
    lock_reach: float = 64.0          # how far round from the face the side locks take their roots (degrees)
    # The locks are grown to the waist and cut at the collarbone (``cut``): grown shorter they would be clumped and
    # frizzed otherwise beside the face, where the fifth gate approved them. The notch between her collarbones lies
    # 69 mm below her chin, 71 mm at life size (journal, 2026-12-04).
    lock_length: float = 0.42
    lock_cut: float = 0.066           # how far below the jaw a lock's longest hairs end
    # A lock's ribbons end one after another over this much, the one in the lock's middle the longest (``cut_depths``):
    # ending within 10 mm of each other by chance, the cards of a lock, 2 cm wide from the side, ended in three teeth
    # side by side (journal, 2026-12-04).
    lock_taper: float = 0.030
    lock_thin: float = 0.030          # how far above its end a ribbon's shortest hairs end, so that it tapers
    # The loose back hair takes its roots only further round from the face than this (degrees), and the tail over
    # it none nearer the face (``tail_offsets``).
    back_from: float = 84.0
    loose_split: float = 38.0         # behind the ears, hair below this elevation hangs loose (degrees)
    # The length the back hair is grown to; below the jaw it is laid anew and cut to a hem (``fall``).
    back_length: float = 0.74
    back_spread: tuple = (1.20, 1.40)  # how wide the hair lies at the shoulder line and at its widest, in its width at the jaw
    back_thick: float = 0.030         # how thick the hair lies on the back
    back_wave: float = 0.0080         # how far a wave swings to each side
    back_wavelength: float = 0.120    # from one wave to the next down the hair
    back_sweep: float = 0.010         # how far a lock sweeps to each side across the sheet as it falls
    # How far below the jaw the hair is cut where it is cut longest, before the hem's taper and unevenness: its lowest
    # tips end 556 mm below her chin, where the drawing's lowest is 557 mm (journal, 2026-12-04, section 174).
    back_cut: float = 0.587
    # The hem, in shares of the hair's length below the jaw.
    back_taper: float = 0.19          # how much shorter the hair at the edges is cut than in the middle
    back_ragged: float = 0.08         # how much shorter still a clump may be cut, so that the hem is uneven
    back_thin: float = 0.10           # how far above its end a clump's shortest hairs end, so that it tapers
    knot_elevation: float = 73.0      # degrees above the horizon, towards the back
    knot_radius: float = 0.036
    knot_height: float = 0.028
    knot_strands: int = 9000
    tail_strands: int = 11000
    hair_radius: float = 0.000045
    seed: int = 20261119

    def __post_init__(self):
        for name, count in (("strands", self.strands), ("fringe_locks", self.fringe_locks),
                            ("knot_strands", self.knot_strands), ("tail_strands", self.tail_strands)):
            require(type(count) is int and count >= 1, f"{_STYLE}: {name} = {count!r} is not a Python int of at least 1")
        # Sizes. The depth behind the hairline is counted in fringe bands, and the feather and the side locks' wave
        # are divided by their own width and length.
        for name, length in (("fringe_band", self.fringe_band), ("fringe_feather", self.fringe_feather),
                             ("lock_length", self.lock_length), ("lock_cut", self.lock_cut), ("back_length", self.back_length),
                             ("back_wavelength", self.back_wavelength), ("back_cut", self.back_cut), ("knot_radius", self.knot_radius),
                             ("knot_height", self.knot_height), ("hair_radius", self.hair_radius)):
            document.positive(_STYLE, name, length)
        # Amounts that are zero when a style does without them; a standard deviation cannot be negative.
        for name, amount in (("fringe_ragged", self.fringe_ragged), ("fringe_thin", self.fringe_thin),
                             ("fringe_fall", self.fringe_fall), ("fringe_sweep", self.fringe_sweep),
                             ("fringe_part", self.fringe_part), ("lock_band", self.lock_band),
                             ("lock_taper", self.lock_taper), ("lock_thin", self.lock_thin),
                             ("back_thick", self.back_thick), ("back_wave", self.back_wave), ("back_sweep", self.back_sweep)):
            document.number(_STYLE, name, amount, 0.0, math.inf)
        # A lock's shortest hair still ends below the jaw: the cut leaves what lies at and above it as it was grown.
        require(self.lock_taper + self.lock_thin < self.lock_cut,
                f"{_STYLE}: lock_taper = {self.lock_taper!r} and lock_thin = {self.lock_thin!r} together are not less than "
                f"lock_cut = {self.lock_cut!r}: a lock's shortest hairs would be cut above the jaw")
        require(type(self.back_spread) is tuple and len(self.back_spread) == 2,
                f"{_STYLE}: back_spread = {self.back_spread!r} is not a tuple of two widths, at the shoulder line and at the widest")
        for index, width in enumerate(self.back_spread):
            document.positive(_STYLE, f"back_spread[{index}]", width)
        # The hem cuts no hair away whole.
        for name, share in (("back_taper", self.back_taper), ("back_ragged", self.back_ragged), ("back_thin", self.back_thin)):
            document.number(_STYLE, name, share, 0.0, 1.0)
        require(self.back_taper + self.back_ragged < 1.0 and self.back_thin < 1.0,
                f"{_STYLE}: back_taper = {self.back_taper!r} and back_ragged = {self.back_ragged!r} together, or back_thin = "
                f"{self.back_thin!r}, leave a strand of the back hair no length below the jaw")
        document.finite(_STYLE, "fringe_tip", self.fringe_tip)
        require(type(self.fringe_share) is tuple and len(self.fringe_share) == 2,
                f"{_STYLE}: fringe_share = {self.fringe_share!r} is not a tuple of two shares, at the hairline and at the back of the band")
        for index, share in enumerate(self.fringe_share):
            document.number(_STYLE, f"fringe_share[{index}]", share, 0.0, 1.0)
        document.number(_STYLE, "lock_share", self.lock_share, 0.0, 1.0)
        # The sections follow each other round the head, so that no root can fall in two of them.
        document.number(_STYLE, "fringe_reach", self.fringe_reach, 0.0, 180.0)
        document.number(_STYLE, "lock_reach", self.lock_reach, 0.0, 180.0)
        document.number(_STYLE, "back_from", self.back_from, 0.0, 180.0)
        require(self.fringe_reach >= FRINGE_SIDES, f"{_STYLE}: fringe_reach = {self.fringe_reach!r} is less than the {FRINGE_SIDES} "
                                                   "degrees at each side over which the fringe's tips fall to the temples")
        require(self.lock_reach > self.fringe_reach, f"{_STYLE}: lock_reach = {self.lock_reach!r} is not further round from the face "
                                                     f"than fringe_reach = {self.fringe_reach!r}, where the side locks start")
        require(self.back_from >= self.lock_reach, f"{_STYLE}: back_from = {self.back_from!r} is nearer the face than lock_reach = "
                                                   f"{self.lock_reach!r}: the loose back hair would take the side locks' roots")
        require(self.back_from < 180.0, f"{_STYLE}: back_from = {self.back_from!r} leaves the loose back hair no roots")
        document.number(_STYLE, "loose_split", self.loose_split, -90.0, 90.0)
        document.number(_STYLE, "knot_elevation", self.knot_elevation, 0.0, 90.0)
        require(_seed_fits(self.seed), f"{_STYLE}: seed = {self.seed!r} is not a Python int from 0 to 2**128 - 1")


@dataclass(frozen=True, eq=False)
class Sections:
    """Which section every root grows in: one mask per section, which between them hold every root exactly once."""
    fringe: np.ndarray
    locks: np.ndarray
    back: np.ndarray
    crown: np.ndarray


@dataclass(frozen=True, eq=False)
class Clumps:
    """Which clump every strand of a group was drawn into: ``guides`` holds the strand each clump was drawn towards, by its
    place in the group, and ``members`` the clump of each strand, by its place in ``guides``.

    The groom draws its fringe, side locks, loose back hair and tail into clumps round guides it picks at random among
    their roots, each strand into the clump of its nearest guide (``lib/groom.py``), and the hair cards are swept along
    those clumps. Each guide is a strand of the group, no two clumps share one, and each clump holds its own guide, which
    lies nearest itself: so no clump is empty.
    """
    guides: np.ndarray
    members: np.ndarray

    def __post_init__(self):
        guides, members = self.guides, self.members
        for name, values in (("guides", guides), ("members", members)):
            require(isinstance(values, np.ndarray) and values.ndim == 1 and values.dtype.kind == "i",
                    f"A group's clumps need its {name} as a one-dimensional array of integers")
        require(len(guides) >= 1, "A group's clumps need one guide at least")
        require(bool(((guides >= 0) & (guides < len(members))).all()) and len(np.unique(guides)) == len(guides),
                f"Each of a group's {len(guides)} clumps must be drawn towards a strand of its own among the group's {len(members)}")
        require(bool(((members >= 0) & (members < len(guides))).all()),
                f"Every strand of the group must lie in one of its {len(guides)} clumps")
        require(bool(np.array_equal(members[guides], np.arange(len(guides)))),
                "Each clump must hold the strand it was drawn towards")


def fringe_share_at(depth, style):
    """The share of the roots ``depth`` fringe bands behind the hairline that the fringe takes, within its reach.

    ``fringe_share[0]`` up to a quarter of the band, easing to ``fringe_share[1]`` at its back, then to nothing over
    ``fringe_feather`` more, with no step and no kink on the way.
    """
    near, far = style.fringe_share
    share = near + (far - near) * smoothstep(depth, 0.25, 1.0)
    return share * (1.0 - smoothstep(depth, 1.0, 1.0 + style.fringe_feather / style.fringe_band))


def partition(azimuth, elevation, hairline, scale, style, draws):
    """The section each root grows in, on a head ``scale`` times life size.

    ``azimuth`` and ``elevation`` are the roots' directions from the cranium centre in radians, the azimuth measured
    from the face towards the subject's left, and ``hairline`` their distances to the hairline in metres. ``draws``
    holds three numbers in [0, 1) per root, one row for each choice: whether the fringe takes the root, whether a
    side lock does, and whether it hangs loose behind the ears.

    Each section has its own sector round the head (``Style.fringe_reach``, ``lock_reach``, ``back_from``), so a
    root can fall in one of them at most; what none takes grows in the crown.
    """
    azimuth, elevation, hairline, draws = (np.asarray(values, dtype=np.float64) for values in (azimuth, elevation, hairline, draws))
    require(azimuth.ndim == 1 and elevation.shape == hairline.shape == azimuth.shape,
            "Every root needs one azimuth, elevation and hairline distance")
    count = len(azimuth)
    require(draws.shape == (3, count), f"The parting needs three draws for each of the {count} roots, not an array of shape {draws.shape}")
    require(bool((np.abs(azimuth) <= math.pi).all() and (np.abs(elevation) <= 0.5 * math.pi).all()),
            "A root's azimuth must lie within pi of the face and its elevation within pi/2 of the horizon, in radians")
    require(bool(((hairline >= 0.0) & (hairline < math.inf)).all()),
            "A root's distance behind the hairline must be finite and not negative")
    require(bool(((draws >= 0.0) & (draws < 1.0)).all()), "The parting's draws must lie in [0, 1)")
    require(0.0 < scale < math.inf, f"The head's scale must be positive and finite, not {scale!r}")
    fringe_draw, lock_draw, back_draw = draws
    front = np.abs(azimuth)
    fringe = (front < math.radians(style.fringe_reach)) & (fringe_draw < fringe_share_at(hairline / (style.fringe_band * scale), style))
    locks = ((front >= math.radians(style.fringe_reach)) & (front < math.radians(style.lock_reach))
             & (hairline < style.lock_band * scale) & (lock_draw < style.lock_share))
    # Over the temples and the ears all but the side locks is drawn up to the knot; behind the ears the lower hair
    # hangs loose.
    split = math.radians(6.0) + math.radians(style.loose_split - 6.0) * smoothstep(front, math.radians(88.0), math.radians(125.0))
    loose = smoothstep(split + math.radians(6.0) - elevation, 0.0, math.radians(12.0))
    back = (front > math.radians(style.back_from)) & (back_draw < loose)
    return Sections(fringe=fringe, locks=locks, back=back, crown=~(fringe | locks | back))


def tail_offsets(style, draws):
    """How far round from straight behind each of the tail's roots lies, in radians, positive towards the subject's
    right (the groom puts a root at azimuth pi plus its offset): one for each draw in [0, 1).

    The tail leaves the back of the knot and lies over the loose hair. Its roots spread round the back of the head no
    nearer the face than ``back_from``, where the loose hair's roots begin: a tail strand rooted further forward, over
    the top of the head, ran down across the crown hair, against its combing, and over the temple to behind the ear.
    The spread is a normal one cut off there and no wider, so no roots pile up at the edge.
    """
    draws = np.asarray(draws, dtype=np.float64)
    require(draws.ndim == 1 and bool(((draws >= 0.0) & (draws < 1.0)).all()), "The tail needs one draw in [0, 1) for each root")
    spread = statistics.NormalDist(0.0, math.radians(TAIL_SPREAD))
    edge = spread.cdf(-math.radians(180.0 - style.back_from))
    return np.array([spread.inv_cdf(edge + (1.0 - 2.0 * edge) * share) for share in draws])


def first_below(paths, level):
    """The place along each strand of ``paths`` (S, P, 3) of its first point below the height ``level``, and P for a
    strand that has none."""
    below = paths[..., 2] < level
    return np.where(below.any(axis=1), below.argmax(axis=1), paths.shape[1])


def _checked(paths, level, clumps, what):
    """``paths`` as an array (S, P, 3) of finite numbers with a strand for each member of ``clumps``, and each strand's
    first point below ``level``, which is not its root."""
    paths = np.asarray(paths, dtype=np.float64)
    require(paths.ndim == 3 and paths.shape[2] == 3 and paths.shape[1] >= 2 and bool(np.isfinite(paths).all()),
            f"The {what} must be finite strands (S, P, 3) of two points or more")
    require(isinstance(clumps, Clumps) and len(clumps.members) == len(paths),
            f"The {what} need the clump of each of their {len(paths)} strands")
    require(math.isfinite(level), f"The height the {what} are styled below must be finite, not {level!r}")
    first = first_below(paths, level)
    require(int(first.min()) >= 1, f"A strand of the {what} starts below the height it is styled below")
    return paths, first


def arc_lengths(paths):
    """How far along each of ``paths`` (S, P, 3) each of its points lies, from its first point: (S, P)."""
    steps = np.linalg.norm(np.diff(paths, axis=1), axis=-1)
    return np.concatenate([np.zeros((len(paths), 1)), np.cumsum(steps, axis=1)], axis=1)


def resample(paths, lengths, at):
    """The points of ``paths`` (S, P, 3), whose arc lengths are ``lengths`` (S, P), at the arc lengths ``at``: the same
    for every path (K,), or each path's own (S, K). (S, K, 3), NaN past the end of a path; a length before its start is
    refused. The cut below the jaw (``cut``) and the hair cards (``lib/cards.py``) both read strands by it."""
    at = np.broadcast_to(at, (len(paths), np.shape(at)[-1]))
    early = at < lengths[:, :1]
    require(not bool(early.any()), f"A strand is read at {float(at[early].min(initial=0.0))!r} along it, before its start")
    segment = np.clip((lengths[:, :, None] <= at[:, None, :]).sum(axis=1) - 1, 0, paths.shape[1] - 2)
    start = np.take_along_axis(lengths, segment, axis=1)
    stop = np.take_along_axis(lengths, segment + 1, axis=1)
    share = np.clip((at - start) / np.maximum(stop - start, 1e-12), 0.0, 1.0)
    first = np.take_along_axis(paths, segment[..., None], axis=1)
    result = first + share[..., None] * (np.take_along_axis(paths, segment[..., None] + 1, axis=1) - first)
    result[at > lengths[:, -1:] + 1e-12] = np.nan
    return result


def _at_heights(lines, heights):
    """Where each of ``lines`` (S, K, 3) first comes down to each of ``heights`` (H,), which fall, and which of them it
    reaches: (S, H, 3) and (S, H). A line that rises again on its way is read as staying at the lowest it has been."""
    low = np.minimum.accumulate(lines[..., 2], axis=1)
    segment = np.clip((low[:, None, :] >= heights[None, :, None]).sum(axis=2) - 1, 0, lines.shape[1] - 2)
    top = np.take_along_axis(low, segment, axis=1)
    share = np.clip((top - heights[None, :]) / np.maximum(top - np.take_along_axis(low, segment + 1, axis=1), 1e-12), 0.0, 1.0)
    first = np.take_along_axis(lines, segment[..., None], axis=1)
    points = first + share[..., None] * (np.take_along_axis(lines, segment[..., None] + 1, axis=1) - first)
    return points, (heights[None, :] <= low[:, :1]) & (heights[None, :] >= low[:, -1:])


def cut(paths, level, clumps, ends, thin, short, point=LOCK_POINT):
    """The strands ``paths`` (S, P, 3) cut below the height ``level``, each of their ``clumps`` to a point.

    The longest hairs of clump ``c`` end ``ends[c]`` below ``level`` and a strand ends ``thin * short ** CUT_TAPER``
    above its clump's end, ``short`` holding a number in [0, 1) for each strand: a clump's hairs end one after another
    over ``thin``, so that it tapers. A strand that ends above its cut as it was grown stays as long as it is, and one
    that never comes below ``level`` stays as it is.

    No point before a strand's first below ``level`` moves: those are the grown ones, bit for bit. The points from there
    on are spread evenly along the strand's own way down, from its last point at or above ``level`` to its cut, and
    then drawn towards the clump's line - where its strands lie on average at each height - ``point`` of the way at the
    clump's end and less above it, none at all over the first LOCK_LOOSE of the way down from ``level``.
    """
    paths, first = _checked(paths, level, clumps, "strands to cut")
    count, points = paths.shape[:2]
    members = clumps.members
    ends, short = np.asarray(ends, dtype=np.float64), np.asarray(short, dtype=np.float64)
    require(ends.shape == clumps.guides.shape and bool(((ends > 0.0) & (ends < math.inf)).all()),
            f"The cut needs a positive, finite depth for each of the {len(clumps.guides)} clumps")
    require(short.shape == (count,) and bool(((short >= 0.0) & (short < 1.0)).all()),
            f"The cut needs a number in [0, 1) for each of the {count} strands")
    require(0.0 <= thin < math.inf and 0.0 <= point <= 1.0, f"The cut's thinning ({thin!r}) or point ({point!r}) is out of range")
    low = level - ends[members] + thin * short ** CUT_TAPER
    require(bool((low < level).all()), "A strand would be cut at or above the height the cut is made below")
    each, place = np.arange(count), np.arange(points)
    under = paths[..., 2] < low[:, None]
    reaches = under.any(axis=1)
    stop = np.where(reaches, under.argmax(axis=1), points - 1)
    before, after = paths[each, stop - 1], paths[each, stop]
    share = np.where(reaches, (before[:, 2] - low) / np.where(reaches, before[:, 2] - after[:, 2], 1.0), 1.0)
    end = before + share[:, None] * (after - before)
    anchor = np.minimum(first, points) - 1
    # Each strand from its last point at or above the level to its cut, as a line of P points: those past the cut all
    # lie at the cut.
    taken = np.minimum(anchor[:, None] + place[None, :], points - 1)
    lower = np.where((taken >= stop[:, None])[..., None], end[:, None, :], np.take_along_axis(paths, taken[..., None], axis=1))
    lengths = arc_lengths(lower)
    moved = place[None, :] > anchor[:, None]
    way = np.clip((place[None, :] - anchor[:, None]) / np.maximum(points - 1 - anchor, 1)[:, None], 0.0, 1.0)
    result = np.where(moved[..., None], resample(lower, lengths, lengths[:, -1:] * way), paths)
    if point == 0.0 or not moved.any():
        return result
    for clump in np.unique(members[moved.any(axis=1)]):
        mine = members == clump
        # The clump's line by height, from the level to its end; below the last height its strands reach, it runs
        # straight down.
        heights = level - ends[clump] * np.arange(CUT_ROWS + 1) / CUT_ROWS
        where, reached = _at_heights(lower[mine], heights)
        rows = np.nonzero(reached.any(axis=0))[0]
        line = np.where(reached[:, rows, None], where[:, rows, :2], 0.0).sum(axis=0) / reached[:, rows].sum(axis=0)[:, None]
        height = result[mine][..., 2]
        weight = point * smoothstep((level - height) / ends[clump], LOCK_LOOSE, 1.0) * moved[mine]
        for axis in (0, 1):
            result[mine, :, axis] += weight * (np.interp(-height, -heights[rows], line[:, axis]) - result[mine][..., axis])
    return result


def cut_depths(paths, level, clumps, locks, deepest, over):
    """How far below the height ``level`` each clump of the strands ``paths`` (S, P, 3) is cut (``cut``'s ``ends``) so
    that the locks they make taper: ``locks`` (C,) numbers the lock each clump is a ribbon of.

    A lock's ribbons end one after another, evenly: the one that passes ``level`` nearest the lock's middle - where its
    strands pass it on average - ``deepest`` below it, and the one furthest from the middle ``over`` above that. From
    every side the lock then narrows to one point, where its hair is thickest. Cut by chance, a lock's two longest
    ribbons lay at its two edges and it ended in a fork (journal, 2026-12-04). A lock of one ribbon is cut at
    ``deepest``; a strand that never comes below ``level`` does not say where its lock passes it.
    """
    paths, first = _checked(paths, level, clumps, "strands to cut")
    count = len(clumps.guides)
    locks = np.asarray(locks)
    require(locks.shape == (count,) and locks.dtype.kind == "i", f"The cut needs the lock of each of the {count} clumps, as an integer")
    require(0.0 <= over < deepest < math.inf,
            f"The depth the deepest clump is cut at ({deepest!r}) or the height the clumps end over ({over!r}) is out of range")
    passes = first < paths.shape[1]
    each = np.arange(len(paths))
    above, below = paths[each, first - 1], paths[each, np.minimum(first, paths.shape[1] - 1)]
    share = np.where(passes, (above[:, 2] - level) / np.where(passes, above[:, 2] - below[:, 2], 1.0), 0.0)
    crossing = above[:, :2] + share[:, None] * (below[:, :2] - above[:, :2])
    passing = np.bincount(clumps.members[passes], minlength=count)
    require(bool((passing > 0).all()), f"Clump {int(passing.argmin())} of the strands to cut never comes below the height it is cut below")
    depths = np.full(count, float(deepest))
    for lock in np.unique(locks):
        ribbons = np.nonzero(locks == lock)[0]
        if len(ribbons) == 1:
            continue
        middle = crossing[passes & np.isin(clumps.members, ribbons)].mean(axis=0)
        away = [np.linalg.norm(crossing[passes & (clumps.members == ribbon)].mean(axis=0) - middle) for ribbon in ribbons]
        depths[ribbons[np.argsort(away, kind="stable")]] = deepest - over * np.arange(len(ribbons)) / (len(ribbons) - 1.0)
    return depths


def _outline(body, bearing, height):
    """How far ``body`` reaches from its axis at each of ``bearing`` and ``height`` (arrays of one shape), as it gives it
    (see ``behind``): a finite distance for each, or it is refused with how many are not. A body whose outline has a
    hole would otherwise lay every hair that passes the hole nowhere, and say nothing: behind a body that gave no number
    from 0.30 to 0.32 m below the jaw, each of 600 strands came back with a point that was none (journal, 2026-12-04,
    section 170)."""
    reach = np.asarray(body(bearing, height), dtype=np.float64)
    require(reach.shape == height.shape, f"The body gives an array of shape {reach.shape} for the {height.shape} points it is asked at")
    holes = int(np.count_nonzero(~np.isfinite(reach)))
    require(holes == 0,
            f"The body gives no finite distance from its axis to its outline at {holes} of the {reach.size} points it is asked at")
    return reach


def behind(body, across, height):
    """How far behind its axis a body reaches at ``across`` to the side of the axis and at ``height`` (finite arrays of
    one shape), positive ``across`` towards the subject's left.

    ``body(bearing, height)`` is the distance from the axis to the body's outline, bearings in radians from straight
    ahead towards the subject's left, as ``groom.HeadField.body`` gives it: finite wherever it is asked, or refused
    (``_outline``). The outline is stepped round, BEHIND_STEPS times, from straight behind the axis to the point that
    lies ``across`` to the side; where the body does not reach that far to the side, there is nothing to lie behind,
    and the steps run down towards nothing.
    """
    across, height = np.asarray(across, dtype=np.float64), np.asarray(height, dtype=np.float64)
    require(across.shape == height.shape, "Behind a body is read at a height for each place across, "
                                          f"not at heights of shape {height.shape} for places of shape {across.shape}")
    require(bool(np.isfinite(across).all()) and bool(np.isfinite(height).all()),
            "Behind a body is read at finite heights and finite places across")
    back = _outline(body, np.full_like(height, math.pi), height)
    for _ in range(BEHIND_STEPS):
        angle = np.arctan2(across, np.maximum(back, 1e-9))
        back = _outline(body, np.where(angle >= 0.0, 1.0, -1.0) * (math.pi - np.abs(angle)), height) * np.cos(angle)
    return back


def locks_across(across, widths):
    """The lock each of the clumps that pass the jaw at ``across`` (C,) waves in, numbered from the subject's right: in
    order across, a lock takes each clump that lies within its width of its first, the locks' widths being ``widths``
    (C,) in turn. (C,) integers."""
    across, widths = np.asarray(across, dtype=np.float64), np.asarray(widths, dtype=np.float64)
    require(across.ndim == 1 and len(across) >= 1 and widths.shape == across.shape,
            f"The locks need a place across for each of one or more clumps and a width for each, not places of shape {across.shape} "
            f"and widths of shape {widths.shape}")
    require(bool(np.isfinite(across).all()) and bool(((widths > 0.0) & (widths < math.inf)).all()),
            "The locks need finite places across and positive, finite widths")
    order = np.argsort(across, kind="stable")
    lock = np.empty(len(across), dtype=np.int64)
    number, first = 0, across[order[0]]
    for clump in order:
        if across[clump] - first > widths[number]:
            number, first = number + 1, across[clump]
        lock[clump] = number
    return lock


def fall(paths, radii, points, level, axis_y, scale, clumps, body, margin, frizz, rng, style):
    """The hair that hangs down the back, laid anew below the height ``level`` as a sheet behind the shoulders, waved
    and cut to an uneven hem: ``(positions (S, points, 3), radii (points,))``.

    ``paths`` (S, P, 3) and ``radii`` (P,) are the strands as grown, each passing below ``level``, on a head ``scale``
    times life size whose body axis runs straight up at ``axis_y``; ``clumps`` are the clumps they were drawn into,
    ``body(bearing, height)`` the outline of the body they hang over (see ``behind``), finite wherever a hair hangs
    or refused with the number of points where it is not, ``margin`` how far off it the hair stays, ``frizz`` how far a
    hair strays from its way and ``rng`` the stream the styling draws from.

    No point before a strand's first below ``level`` moves, and none of the new points lies at or above it; the radii
    of the points every strand keeps stay as they were and run on from there to the same tip. Below ``level`` a strand
    starts where it passed it and hangs as deep as it did, less what the hem cuts off:

    - it keeps its place across the sheet, which grows ``Style.back_spread`` times as wide by the shoulder line and by
      its widest, and is swept back behind the neck by BEHIND_BY, where it lies on the back, round which the sheet
      bends, by ROUND at most: its outer hairs, ``Style.back_thick`` off the inner ones, fall straight from the furthest
      back they have been, as a curtain does, and the inner ones stay on the body, so the sheet fills the hollow of
      the waist;
    - it is drawn into its clump, to a point at the clump's end, and waves with the lock its clump lies in
      (``locks_across``): as far and as long as ``Style.back_wave`` and ``back_wavelength`` say, its waves coming early
      and late and swelling and shrinking down the lock, which sweeps to and fro across the sheet (``back_sweep``), less
      the nearer the sheet's edge it hangs;
    - it is cut ``Style.back_cut`` below ``level`` at most, a clump shorter the further from the middle of the sheet it
      hangs (``back_taper``) and unevenly from its neighbours (``back_ragged``), and its hairs end unevenly above its end
      (``back_thin``); a hair grown shorter than where its clump is cut ends unevenly above its own end alike, so that
      the cut draws no hair out longer than it was grown.

    Without ``frizz`` every new point from ROUND_BY down lies ``margin`` or more behind the body at its own place across
    (``behind``). Above that it need not: from BEHIND_BY down to ROUND_FROM a point is held ``margin`` behind where the
    body reaches straight behind its axis, whatever the body does to either side, and between ROUND_FROM and ROUND_BY it
    goes over from there to the body at its own place. Behind a back that lies deeper off the spine than on it, the
    hair of those two stretches is laid nearer the back than ``margin``, and inside it where the back is deeper by
    more than that: 10 mm inside, 70 mm below the jaw, behind a made-up back 2 cm deeper 6 cm off the spine (journal,
    2026-12-04, section 170). With ``frizz`` a stray hair may come nearer anywhere. Whatever ``fall`` leaves nearer
    the body than ``margin``, the groom rests on it afterwards (``groom._rested``).
    """
    paths, first = _checked(paths, level, clumps, "back hair")
    count, grown = paths.shape[:2]
    radii = np.asarray(radii, dtype=np.float64)
    require(radii.shape == (grown,) and bool(((radii > 0.0) & (radii < math.inf)).all()),
            f"The back hair needs a positive, finite radius for each of its {grown} points")
    require(0.0 < scale < math.inf and math.isfinite(axis_y) and 0.0 <= margin < math.inf and 0.0 <= frizz < math.inf,
            "The back hair's scale, axis, margin or frizz is out of range")
    most = int(first.max())
    require(most < grown, "A strand of the back hair does not come below the height it is laid below")
    require(type(points) is int and points - most >= FALL_FEWEST,
            f"The back hair needs {FALL_FEWEST} points or more below the height it is laid below, and {points!r} points leave "
            f"{points - most if type(points) is int else 'none'}")
    reach = level - paths[:, -1, 2]
    require(bool((reach > 0.0).all()), "A strand of the back hair ends above the height it is laid below")
    each = np.arange(count)
    above, under = paths[each, first - 1], paths[each, first]
    cross = above + ((above[:, 2] - level) / (above[:, 2] - under[:, 2]))[:, None] * (under - above)
    across, back = cross[:, 0], cross[:, 1] - axis_y
    guides, members = clumps.guides, clumps.members
    guide = guides[members]
    # The hem.
    edge = float(np.percentile(np.abs(across), EDGE_SHARE))
    require(edge > 0.0, "The back hair passes the height it is laid below on the body's middle line alone")
    longest = np.array([np.percentile(reach[members == clump], LONGEST_SHARE) for clump in range(len(guides))])
    wisps = rng.uniform(0.0, 2.0 * math.pi, len(WISPS))
    alike = 0.5 + 0.5 * sum(np.sin(2.0 * math.pi * across[guides] / (period * scale) + phase)
                            for period, phase in zip(WISPS, wisps)) / len(WISPS)
    ragged = style.back_ragged * (ALIKE * alike + (1.0 - ALIKE) * rng.uniform(size=len(guides)))
    out = np.minimum(np.abs(across[guides]) / edge, 1.0)
    ends = np.minimum(longest, style.back_cut * scale) * (1.0 - style.back_taper * out ** TAPER_POWER - ragged)
    tips = np.minimum(reach, ends[members]) * (1.0 - style.back_thin * rng.uniform(size=count) ** THIN_TAPER)
    # Each strand's points below the level, evenly down to its tip.
    share = np.clip((np.arange(points)[None, :] - first[:, None] + 1) / (points - first)[:, None], 0.0, 1.0)
    depth = tips[:, None] * share
    down = depth / scale
    along = np.minimum(depth / ends[members][:, None], 1.0)
    drawn = CLUMP * smoothstep(along, 0.05, 0.55) + (FALL_POINT - CLUMP) * smoothstep(along, 0.72, 1.0)
    wide = (1.0 + (style.back_spread[0] - 1.0) * smoothstep(down, 0.0, SHOULDERS)
            + (style.back_spread[1] - style.back_spread[0]) * smoothstep(down, SHOULDERS, WIDEST))
    sideways = (across[:, None] + drawn * (across[guide] - across)[:, None]) * wide
    hang = back[:, None] + drawn * (back[guide] - back)[:, None]
    # The waves, lock by lock: the clumps of a lock wave as one, each lock out of step with its neighbours, unevenly down
    # its length, and sweeping to and fro across the sheet over its neighbours.
    lock = locks_across(across[guides], scale * rng.uniform(LOCK_WIDTH[0], LOCK_WIDTH[1], len(guides)))
    length = style.back_wavelength * scale * (1.0 + WAVELENGTH_SPREAD * (2.0 * rng.uniform(size=len(guides)) - 1.0))
    start, beats = rng.uniform(0.0, 2.0 * math.pi, len(guides)), rng.uniform(0.0, 2.0 * math.pi, (4, len(guides)))
    uneven = 1.0 + WAVE_UNEVEN * (2.0 * rng.uniform(size=len(guides)) - 1.0)
    own = OUT_OF_STEP * (2.0 * rng.uniform(size=len(guides)) - 1.0)
    mine = lock[members]
    phase = start[mine] + own[members] + STRAND_OUT_OF_STEP * (2.0 * rng.uniform(size=count) - 1.0)
    wave = 2.0 * math.pi * depth / length[mine][:, None]
    turn = wave + IRREGULAR * np.sin(wave / BEAT + beats[0][mine][:, None]) + phase[:, None]
    swell = 1.0 + SWELL * np.sin(wave / SWELL_BEAT + beats[1][mine][:, None])
    ramp = smoothstep(down, WAVE_FROM, WAVE_FULL)
    swing = style.back_wave * scale * uneven[mine][:, None] * swell * ramp * (1.0 + WAVE_GAIN * along)
    # A lock sweeps the less the further out it hangs, and not at all at the sheet's edge, where it would sweep out of it.
    middle = np.bincount(lock, weights=across[guides]) / np.bincount(lock)
    sweep = style.back_sweep * scale * (1.0 - np.minimum(np.abs(middle) / edge, 1.0) ** 2)
    drift = sweep[mine][:, None] * ramp * np.sin(2.0 * math.pi * depth / (SWEEP_OVER * scale) + beats[2][mine][:, None])
    sideways = sideways + swing * np.sin(turn) + drift
    # Off the back each lock waves out of step with every other: in step, the sheet's edge read from the side as a
    # stack of level ridges.
    outwards = WAVE_OUT * swing * 0.5 * (1.0 + np.cos(turn + beats[3][mine][:, None]))
    # The frizz.
    astray = frizz * np.where(rng.uniform(size=(count, 1)) < STRAY, STRAY_GAIN, 1.0) * smoothstep(down, 0.0, FRIZZ_BY) / len(FRIZZ_TURNS)
    for turns in FRIZZ_TURNS:
        for offsets in (sideways, outwards):
            offsets += (astray * np.clip(rng.normal(0.0, 1.0, (count, 1)), -FRIZZ_FURTHEST, FRIZZ_FURTHEST)
                        * np.sin(2.0 * math.pi * (turns * share + rng.uniform(size=(count, 1)))))
    # Behind the neck, then on the back. A clump lies at one depth in the sheet, its hairs within LAYER_WITHIN of it: with
    # each hair at a depth of its own, a clump was as deep as the sheet is thick, and its card, turned into the plane it
    # is widest in, showed its face to the side, a ribbon 5 cm wide.
    layer = np.clip(rng.uniform(size=len(guides))[members] + LAYER_WITHIN * (2.0 * rng.uniform(size=count) - 1.0), 0.0, 1.0)[:, None]
    height = level - depth
    straight = _outline(body, np.full_like(height, math.pi), height)
    round_back = np.maximum(behind(body, sideways, height), straight - ROUND * scale)
    rest = straight + smoothstep(down, ROUND_FROM, ROUND_BY) * (round_back - straight) + margin + style.back_thick * scale * layer
    swept = hang + np.maximum(rest - hang, 0.0) * smoothstep(down, 0.0, BEHIND_BY)
    backwards = swept + layer * (np.maximum.accumulate(swept, axis=1) - swept) + outwards
    positions = np.stack([sideways, axis_y + backwards, height], axis=-1)
    kept = np.arange(most)[None, :] < first[:, None]
    positions[:, :most] = np.where(kept[..., None], paths[:, :most], positions[:, :most])
    return positions, np.concatenate([radii[:most], np.linspace(radii[most - 1], radii[-1], points - most + 1)[1:]])


def half_width(points, height, band):
    """How far to either side of the body's middle line the hair ``points`` (N, 3) reaches at ``height``: EDGE_SHARE of
    those within ``band`` of it lie nearer the line, as ``fall`` takes the sheet's edge where it passes the jaw, so that
    one stray hair does not set it."""
    points = np.asarray(points, dtype=np.float64)
    require(points.ndim == 2 and points.shape[1] == 3 and bool(np.isfinite(points).all()),
            "The hair whose width is measured must be finite points (N, 3)")
    require(math.isfinite(height) and 0.0 < band < math.inf,
            f"The height ({height!r}) or the band ({band!r}) the hair's width is measured at is out of range")
    near = points[np.abs(points[:, 2] - height) <= band]
    require(len(near) >= WIDTH_FEWEST, f"{len(near)} points of the hair lie within {band} of the height {height}: fewer than the "
                                       f"{WIDTH_FEWEST} that say how wide it is")
    return float(np.percentile(np.abs(near[:, 0]), EDGE_SHARE))


def _seed_fits(seed):
    """Whether ``seed`` can make a groom's streams. NumPy pads a seed of up to 128 bits with zeros to 128 bits before
    the codes of a stream's name follow it; a longer seed would run on into them, so that two different seeds and
    names could make the same stream."""
    return type(seed) is int and 0 <= seed < 2 ** 128


class Streams:
    """The random numbers of one groom: a stream for each strand group, made from ``seed`` and the group's name.

    Keyed by name rather than by a place in a list of groups, as ``SeedSequence(seed).spawn`` would key them, so that
    adding, removing or reordering a group, or drawing more or fewer numbers in one, leaves every other group's
    numbers as they were. One stream shared by all the groups once let a change to the fringe move the side locks'
    guides all to one side (journal, 2026-11-20, fourth round). Each name is handed out once, so that no two groups
    draw the same numbers.
    """

    def __init__(self, seed):
        require(_seed_fits(seed), f"A groom's seed must be a Python int from 0 to 2**128 - 1, not {seed!r}")
        self._seed = seed
        self._taken = set()

    def take(self, name):
        """The stream of the strand group ``name``, which no other group of this groom may take.

        The codes of the name's letters, two or more, make NumPy's spawn key. The streams that
        ``SeedSequence(seed).spawn`` hands out have keys one number long, and those spawned in turn from the first 65
        of them have keys that start below the code of any letter, so none of them is one of these streams.
        """
        require(isinstance(name, str) and name.isascii() and name.isalpha() and len(name) >= 2,
                f"A stream's name must be two or more ASCII letters, not {name!r}")
        require(name not in self._taken, f"The stream {name!r} has been taken already: two strand groups would draw the same numbers")
        self._taken.add(name)
        return np.random.default_rng(np.random.SeedSequence(self._seed, spawn_key=tuple(name.encode("ascii"))))
