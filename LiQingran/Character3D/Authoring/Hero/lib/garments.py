"""The heroine's garments, made in plain numpy on her figure (``s13_hero_figure``) and skeleton (``s12_hero_body``).

The layers, from the skin out, as the three-view shows them (journal, s60_outfit; the user confirms the table at the
second gate). Left and right are the wearer's: +x is her left.

1. ``shirt``: the pale blue inner shirt, cross-collared with her left panel over her right (交领右衽): its left band runs
   on past the apex over the right panel, so that the two read as a lopsided letter y inside the robe's collar; its
   collar band darker.
2. ``robe``: the white upper garment, its lapels open in a narrow V down to the waist band and tucked under it, a band
   down each open front edge; its very wide ``sleeve_L`` and ``sleeve_R``, carried over the upper arm from a dropped
   shoulder, widen all the way to their openings and hang in a deep bag below the hands, which come out at the hips.
3. ``skirt``: the black pleated skirt, gathered under the band from 5 mm under its top and flaring to 7.5 cm above the
   floor, and over it ``sheer``, the sheer black layer, a little wider and 1.5 cm longer.
4. ``band``: the black waist band, over the skirt's gathers, from 1.075 m up to 1.165 m at her sides and behind her and
   to 1.188 m at the middle ahead (``band_top``).
5. ``ribbon``: the teal band round the waist band's lower part; ``bow``, tied at her right front, a knot and two loops,
   and ``tails``, three strips fanning from under it to about the knee (0.45 to 0.55 m; the knee's joint is at 0.48 m).
6. ``shoe_L`` and ``shoe_R``: soft white cloth shoes with rounded toes, their uppers up the instep to the ankle, under
   the hem, which leaves the rest of them in view.
7. ``socket_pendant_L``: where the pendant hangs on the ribbon at her left front.

How they are made:

- The body is measured as a radius about one vertical axis, by exact level sections with the arms left out and the gaps
  they leave closed by chords (``outline.without``). The axis stands midway between the body's front and back where
  they come nearest each other along the midline, so that it lies inside every section.
- The carrier (``carrier``): at each height the convex hull of that section, so that cloth spans the cleavage and the
  spine's groove; at each bearing, from the waist band up to the chest, the upper hull of those radii, so that cloth
  hangs straight from the bust to the band and from the shoulder blades to the small of the back.
- The shirt and the robe follow the carrier, offset along its normal in the level's plane through the axis (its
  meridian), from where they are tucked up to their collars' edge; their rows lie along that edge and run down at even
  steps of the offset curve's length, so that a row over the near-level top of the shoulder is as long as one on the
  chest. Each has the armholes cut out that the sleeves are sewn over.
- The skirt and the sheer hang from the band over a drape: at each bearing the upper hull of their top under the band,
  the hips eased by ``HIP_EASE`` and the hem, its corners rounded; over it a few broad folds, and on them fine rounded
  pleats, gathered under the band and opening towards the hem, each fold and pleat a little unlike the next by fixed
  patterns (``Ripple``). The sheer floats off the skirt's crests, its hem uneven.
- The band, the ribbon, the bow and its tails are built as such, on the carrier and the drape.
- The sleeves are lofted from the armhole's ring on the robe to the opening's below the wrist, their caps laid over the
  shoulder and the upper arm, then settled by Blender's cloth in ``stages/s60_outfit.py``, pinned at the root and the
  cap (``Sleeve.pins``), and checked to hang outside every layer.
- The shoes follow each foot's level hulls, grown by their offset all round (``grown_reach``) and rounded over the
  toes' top by a ball (``rolled``).
- Every garment is cut twice (``Resolution``): as fitted (``FITTED``), as finely as through gate 8, the layers the sleeves are
  lofted over, the cloth hangs them against and the hair is grown over; and as drawn (``DRAWN``), the plan's first
  level of detail, the pieces the stage writes and checks. So the grid they are drawn at moves neither the sleeves nor
  the hair.

Every piece has UVs in metres along and across it, and a material named for every face (``MATERIALS``).
"""
import math
from dataclasses import dataclass, replace

import numpy as np

from . import fit, ict, neck, outline
from .ease import smoothstep
from .paths import require

# --- Where the garments' edges fall: metres above the floor, read from the three-view against her stature (journal).
BAND = (1.075, 1.165)       # the waist band: its bottom, and its top at her sides and behind her, at her under-bust fold
# Ahead of her sides the band's top rises to BAND_FRONT at the middle, as the three-view's does: 0.714 of her stature
# from the front and 0.713 from her left, 1.188 m on her, and lower away from the middle, by 1.7 to 2.0 cm at the
# outline's edges from the front and by 1.4 cm 9 cm behind the front outline from her left: a band cut level and worn
# tilted, high under the bust. It has come down to BAND[1] by BAND_ARCH either side of the middle, short of where the
# sleeves' pinned roots come down to it, from 74 degrees back. Level all round at 1.188 m it stood in those roots: the
# cloth moved the sleeves 19 cm; under armholes cut 23 mm less deep the robe passed 1.4 mm into her arm in the armpit
# and the right sleeve's cloth went through the band's top edge by the bust, moving 8 to 26 mm a frame at the end
# (journal 139).
BAND_FRONT = 1.188
BAND_ARCH = math.radians(75.0)
RIBBON = (1.100, 1.125)     # the teal band round the waist band's lower part
SKIRT_UNDER = 0.005         # the skirt and the sheer are gathered up to this far under the band's top
SKIRT_HEM = 0.075           # every view shows the shoes whole below the hem, 7 cm up, not 2 cm
SHEER_HEM = 0.060           # the sheer hangs 1.5 cm below the skirt
ROBE_TUCK = 1.090           # where the robe and the shirt end, under the band: no white shows below it in any view
SHIRT_TUCK = 1.085
CHEST = 1.300               # below this the carrier hangs straight over hollows at each bearing
HIP_EASE = 0.008            # how far the drape stands off the hips
HIP_ROUND = 0.060           # how far up and down the drape's corners are rounded

# --- How far each layer stands off the carrier, metres: along its meridian normal for the shirt and the robe, which go
# over the near-level top of the shoulder, and out from the axis for the rest, which stand nearly upright.
SHIRT_OFFSET = 0.0025
ROBE_OFFSET = 0.0060
SKIRT_OFFSET = 0.0090       # the skirt's and the sheer's gathers under the band, over the robe's tucked edge
SHEER_OFFSET = 0.0100
BAND_INNER = 0.0115
BAND_THICKNESS = 0.0040
BAND_RIM = 0.0020           # the band's edges are rolled to this radius
RIBBON_OFFSET = 0.0165      # 1 mm over the band
SLEEVE_OVER = 0.0010        # the sleeve's root lies this far over the robe, which it leaves lying on it (ROOT_HOLD)

# --- The measurements.
BODY_FROM = 0.800           # the body is measured from here up: lower, level rays from the axis pass between the legs
ROW = 0.004                 # the outlines' rows, groom.HeadField's at life size
COLUMNS = 360               # the body outline's bearings
CLOTH_FROM = 0.500          # the cloth the hair rests on is measured from below the hips, which the back hair reaches
CLOTH_COLUMNS = 720
ABOVE_CHIN = 0.050          # both outlines reach this far above the chin, past groom.HeadField's jaw + 0.03
ARM_ROOTS = ("upperarm01.L", "upperarm01.R")   # the arms are these bones and every bone under them
ARM_SHARE = 0.5             # a vertex more than this share of whose weight is on the arms is on an arm
CHIN = 8                    # ict.LANDMARKS_68's chin
LEAST_DEPTH = 0.020         # the axis must stand this far inside the body's front and back along the midline

MATERIALS = ("Shirt", "ShirtBand", "Robe", "RobeBand", "Skirt", "Sheer", "WaistBand", "Ribbon", "Shoe", "ShoeSole")


@dataclass(frozen=True)
class Collar:
    """The upper edge of a cross-collared garment, metres: its apex, and its lapel on the wearer's left up from it as
    points ``(x, height above the floor)``, which the right lapel mirrors about the midline from the same apex; round the
    neck it rises to ``side`` at the side and ``back`` behind. A band ``band`` wide runs along it, ``rows`` rows of
    quads across, so that its inner edge runs along a row of points, standing ``proud`` of the garment. The apex lies on
    the wearer's right of the midline, as her left panel lies over her right, and where ``cross`` is more than nothing
    the left panel's band runs on past the apex as far, over the right panel down towards her right (``crossing``)."""
    apex: tuple
    lapel: tuple
    side: float
    back: float
    band: float
    proud: float
    cross: float
    rows: int

    def __post_init__(self):
        require(self.band > 0.0 and self.proud >= 0.0 and self.cross >= 0.0 and isinstance(self.rows, int) and self.rows >= 1,
                f"A collar's band is wide, stands proud by nothing or more, runs on past the apex by nothing or more and is a "
                f"row or more across: {self}")


# The shirt crosses at the sternum, 12 cm under the chin as in the three-view's front, its left panel over its right
# (交领右衽): its lapels run straight up to the sides of the neck, without the notch of a modern blouse's V, and its left
# band runs on past the crossing, under the robe's right lapel, which hides its end. The robe's lapels open in a narrow V
# from the neck down to the band, which hides their apex, each with a band 32 mm wide, as the front view's (journal 96).
# Six rows across the robe's band, 5.3 mm apart, let its quads cut the curve it turns down to the robe over by its inner
# edge, which came 0.042 mm off the shirt's band under it; twelve, 2.7 mm apart, keep it 1.43 mm off.
SHIRT_COLLAR = Collar(apex=(-0.003, 1.330), lapel=((0.012, 1.352), (0.024, 1.374), (0.034, 1.392), (0.040, 1.403)), side=1.418,
                      back=1.436, band=0.014, proud=0.0015, cross=0.100, rows=6)
ROBE_COLLAR = Collar(apex=(-0.004, 1.140), lapel=((0.020, 1.165), (0.030, 1.200), (0.040, 1.280), (0.046, 1.340), (0.050, 1.372)),
                     side=1.406, back=1.426, band=0.032, proud=0.0020, cross=0.0, rows=12)


def arm_share(bones, parents, weight_vertices, weight_bones, weight_values, count):
    """Each of the ``count`` body vertices' share of its weight on the arms (``ARM_ROOTS`` and every bone under them),
    and how many bones that is."""
    names = [str(name) for name in bones]
    require(all(root in names for root in ARM_ROOTS), f"The skeleton lacks {ARM_ROOTS}")
    on_arm = np.zeros(len(names), dtype=bool)
    for bone in range(len(names)):
        up, steps = bone, 0
        while up >= 0 and not on_arm[bone]:
            on_arm[bone] = names[up] in ARM_ROOTS
            up, steps = int(parents[up]), steps + 1
            require(steps <= len(names), "The skeleton's parents run in a loop")
    values = np.asarray(weight_values, dtype=np.float64)
    vertices, bones_of = np.asarray(weight_vertices, dtype=np.int64), np.asarray(weight_bones, dtype=np.int64)
    require(bool(np.isfinite(values).all()) and bool(np.all(values >= 0.0)), "Weights are finite and not below 0")
    require(bool(np.all((vertices >= 0) & (vertices < count))) and bool(np.all((bones_of >= 0) & (bones_of < len(names)))),
            "Weights name vertices and bones the body has")
    total = np.zeros(count)
    np.add.at(total, vertices, values)
    bare = int((total <= 0.0).sum())
    require(bare == 0, f"{bare} body vertices carry no weight, so none can be said to be on an arm")
    on = np.zeros(count)
    np.add.at(on, vertices[on_arm[bones_of]], values[on_arm[bones_of]])
    return on / total, int(on_arm.sum())


@dataclass(frozen=True, eq=False)
class Body:
    """What the garments are made on, in the head's frame (metres, -y ahead, +z up, +x her left): the figure's
    ``points`` and ``triangles``; ``arm``, whether each vertex is on an arm; the ``floor``'s and the ``chin``'s z; and
    her ``joints``, by side, ``(shoulder, elbow, wrist)``."""
    points: np.ndarray
    triangles: np.ndarray
    arm: np.ndarray
    floor: float
    chin: float
    joints: dict
    arm_bones: int

    @staticmethod
    def of(figure, skeleton):
        """The body of the arrays ``figure`` holds (``s13_hero_figure``'s figure.npz) on the skeleton ``skeleton``
        holds (``s12_hero_body``'s body.npz)."""
        points = np.asarray(figure["points"], dtype=np.float64)
        require(bool(np.isfinite(points).all()), "The figure's points are finite")
        corners, starts = np.asarray(figure["corners"], dtype=np.int64), np.asarray(figure["starts"], dtype=np.int64)
        require(len(starts) >= 2 and starts[0] == 0 and starts[-1] == len(corners) and bool(np.all(np.diff(starts) >= 3))
                and bool(np.all((corners >= 0) & (corners < len(points)))),
                "The figure's faces have three corners or more, listed one after another, each one of its points")
        mapped = np.asarray(figure["body_vertex"], dtype=np.int64)
        count = len(skeleton["points"])
        require(len(mapped) == len(points) and bool(np.all((mapped >= -1) & (mapped < count))),
                "The figure maps each vertex to one of the body's, or to none (-1)")
        share, arm_bones = arm_share(skeleton["bones"], skeleton["parents"], skeleton["weight_vertices"], skeleton["weight_bones"],
                                     skeleton["weight_values"], count)
        # A vertex of the head or the bridge is no body vertex, and on no arm: index -1 would read the last vertex's share.
        on_arm = np.zeros(len(points), dtype=bool)
        on_arm[mapped >= 0] = share[mapped[mapped >= 0]] > ARM_SHARE
        head = np.asarray(figure["head_vertex"], dtype=np.int64)
        chin = np.flatnonzero(head == ict.LANDMARKS_68[CHIN])
        require(len(chin) == 1, f"The figure has {len(chin)} vertices for the head's chin")
        names = [str(name) for name in skeleton["bones"]]
        rest = np.asarray(skeleton["rest"], dtype=np.float64)
        joints = {side: tuple(rest[names.index(f"{bone}.{side}"), :3, 3].copy() for bone in ("upperarm01", "lowerarm01", "wrist"))
                  for side in ("L", "R")}
        return Body(points=points, triangles=fit.triangulate(corners, starts[:-1]), arm=on_arm, floor=float(skeleton["floor"]),
                    chin=float(points[chin[0], 2]), joints=joints, arm_bones=arm_bones)

    @property
    def left_out(self):
        """Whether each triangle has a corner on an arm, and is left out of the body's outline."""
        return self.arm[self.triangles].any(axis=1)


def axis(body, heights):
    """Where the garments' vertical axis stands, its y: midway between the front and the back of the body along the
    midline (x = 0) where they come nearest each other over ``heights`` (z), the arms left out."""
    kept = body.triangles[~body.left_out]
    fronts, backs = [], []
    for height in heights:
        cut = outline.section(body.points, kept, height)
        start, end = cut.starts, cut.ends
        crossing = (start[:, 0] >= 0.0) != (end[:, 0] >= 0.0)
        share = start[crossing, 0] / (start[crossing, 0] - end[crossing, 0])
        along = start[crossing, 1] + share * (end[crossing, 1] - start[crossing, 1])
        require(len(along) >= 2, f"The body's section at {height - body.floor:.3f} m does not cross the midline")
        fronts.append(along.min())
        backs.append(along.max())
    front, back = max(fronts), min(backs)
    require(back - front >= 2.0 * LEAST_DEPTH, f"Along the midline the body is {1000.0 * (back - front):.1f} mm deep at its thinnest, "
                                               f"less than the {2000.0 * LEAST_DEPTH:.0f} mm an axis needs")
    return 0.5 * (front + back)


# --- How the pieces are laid out.
SAMPLES = 400               # samples along each column's profile, between which its rows are placed
BIAS = 1.25                 # rows of the shirt and the robe crowd towards the collar by this power of their share


@dataclass(frozen=True)
class Resolution:
    """How finely the garments are cut into faces: the shirt's and the robe's columns round and rows down (``upper``);
    the band's and the ribbon's columns round (``band``, ``ribbon``); the columns to each pleat, and the skirts' rows
    under the band, over the hips and down the flare (``skirts``, ``skirt_rows``); and each shoe's columns round and rows
    down (``shoe``)."""
    shirt: tuple
    robe: tuple
    band_columns: int
    pleat_columns: int
    skirt_rows: tuple
    shoe: tuple

    def __post_init__(self):
        for name, count in (("shirt", 2), ("robe", 2), ("band_columns", 1), ("pleat_columns", 1), ("skirt_rows", 3), ("shoe", 2)):
            value = getattr(self, name)
            sizes = value if count > 1 else (value,)
            require(isinstance(sizes, tuple) and len(sizes) == count and all(type(size) is int and size > 0 for size in sizes),
                    f"A resolution's {name} is {count} whole number{'s' if count > 1 else ''} over nought, not {value!r}")
        require(self.skirt_rows[2] >= 2, f"A resolution's flare has a row at the hips and one at the hem, not {self.skirt_rows[2]}")


# The garments as they were cut through gate 8, which the user passed (journal 184): the cloth hangs the sleeves against
# them, and the hair is grown over them (``dress``, ``finished``), however they are drawn. Hung against the garments
# as drawn, the left sleeve's opening settled 8.6 cm narrower from her side than at gate 8, too narrow, and its cloth
# still moved 5.9 mm in the last frame (journal 185).
FITTED = Resolution(shirt=(192, 44), robe=(288, 64), band_columns=256, pleat_columns=12, skirt_rows=(5, 14, 25), shoe=(128, 32))
# The garments as they are drawn, at the plan's first level of detail, the pieces the stage writes and checks (journal
# 185). The shirt and the robe: finer grids draw neither the robe's open front edges, which run down nearly as steeply
# as its columns, nor the shirt's crossing collar any better, and bring the edge's long quads nearer the shirt under it:
# 0.31 mm at 384 by 80 and 256 by 56 (journal 96). The robe's 48 rows keep it within 0.25 mm of the fitted robe at 99
# points in 100, but where its armholes are cut, under the sleeves' roots; fewer columns bring it within 0.3 mm of the
# shirt, and the shirt, at less than 192 by 44, inside the body under the bust. The band and the ribbon: at 128 columns
# the band's chords came within 0.22 mm of the sheer gathered under it. A pleat: 6 columns to the mean one, so that the
# narrowest, by the hem in a broad fold's hollow, 0.64 as wide, spans 3.8 of them; the skirt keeps within 0.46 mm of the
# fitted skirt at 99 points in 100 and the sheer within 0.67 mm, about half a pixel at the dialogue camera, and the
# pleats on the tests' hem stand no steeper for their width than the fitted ones (0.465); at 7 columns they measure
# 0.503 there, as the columns fall on the hollows. The skirts' rows: down the flare 4.3 cm apart, which leaves several
# rows across each bend where the skirt will swing with the legs. The shoe: its rows as fitted, some 2 mm apart down the
# toes' front from INSTEP down, half a dozen of them round SHOE_ROUND's quarter turn over the toes, of which SOLE_ROWS
# run down the sole's edge, so that over her toes it turns 26.4 degrees between two rows at the sharpest, where it
# turned 26.8 as fitted and 24.9 when it opened lower (journal 140); cut to 24 rows it turned 34.3, and to 28 from 27.2
# to 31.1 as its 64 to 112 columns fell. A column every 3.75 degrees, 11 mm apart at the toes 17 cm ahead of the ankle,
# where 48 columns cut 3.2 mm into the toes' rounded front between two of them (journal, s60_outfit): it keeps within
# 0.69 mm of the fitted shoe at 99 points in 100, and 1.3 mm at the front of its toes by the big toe.
DRAWN = Resolution(shirt=(192, 44), robe=(288, 48), band_columns=192, pleat_columns=6, skirt_rows=(4, 10, 18), shoe=(96, 32))
# The hem's curve, the skirt's before its folds, about a centre 1 cm ahead of the head's frame: half as wide as 0.257,
# reaching 0.162 ahead of that centre and 0.192 behind it. With its folds and the sheer over them the hem is then
# 0.598 m from side to side and 0.473 m from front to back, 0.359 and 0.284 of her stature, where the three-view's is
# 0.375 from the front, 0.348 from behind and 0.284 from her left. Half as wide as 0.315, 0.210 ahead and 0.256 behind,
# under deeper folds (``FOLD_DEPTH``), it was 0.435 and 0.360 (journal 138).
HEM = (-0.010, 0.257, 0.162, 0.192)
HEM_CORNERS = 2048


def place(centre, bearing, radius, z):
    """The points at ``bearing`` and ``radius`` from the vertical axis through ``centre`` ``(x, y)``, at ``z``."""
    return np.stack(np.broadcast_arrays(centre[0] + radius * np.sin(bearing), centre[1] - radius * np.cos(bearing), z), axis=-1)


def meridian(table, bearings, z):
    """Along the profiles ``z`` ``(n, K)``, each rising, at ``bearings`` ``(n,)`` of ``table``: the radius, and the
    unit normal in the plane through the axis, ``(n, K, 2)`` as (up, out), turned away from the axis."""
    r = table.radius(bearings[:, None], z)
    dz, dr = np.gradient(z, axis=1), np.gradient(r, axis=1)
    length = np.hypot(dz, dr)
    require(bool(np.all(length > 0.0)), "A profile has two samples at one point")
    return r, np.stack([-dr / length, dz / length], axis=-1)


def lengths(z, r):
    """How far along each curve ``(z, r)`` ``(n, K)`` each sample lies from its first, ``(n, K)``."""
    step = np.hypot(np.diff(z, axis=1), np.diff(r, axis=1))
    return np.concatenate([np.zeros((len(z), 1)), np.cumsum(step, axis=1)], axis=1)


def carrier(measured, floor):
    """The carrier the garments are laid on (``outline.Table``, on the heights and bearings of ``measured``, the
    body's outline, about its axis): at each height the convex hull of the section it measured, and at each bearing,
    from the band's bottom up to ``CHEST``, the upper hull of those radii."""
    columns = measured.radii.shape[1]
    bearings = outline.Table.bearings(columns)
    centre = np.array([0.0, measured.axis_y])
    radii = np.empty_like(measured.radii)
    for row in range(len(measured.heights)):
        found = outline.reach(measured.cut(row).hull(), centre, bearings)
        require(bool(found.hit.all()), f"At {measured.heights[row] - floor:.3f} m a level ray from the axis misses the hull of "
                                       "the body's section")
        radii[row] = found.far
    rows = np.flatnonzero((measured.heights >= floor + BAND[0]) & (measured.heights <= floor + CHEST))
    z = measured.heights[rows]
    for column in range(columns):
        top = outline.upper_hull(z, radii[rows, column])
        radii[rows, column] = np.interp(z, z[top], radii[rows[top], column])
    return outline.Table(heights=measured.heights.copy(), radii=radii)


def over_legs(table, body, centre):
    """``table``, the carrier of the figure ``body`` about the axis through ``centre``, run on down her legs: rows as far
    apart as its own, from under its lowest down to the last that lies over the skirt's hem, each the convex hull of
    the body's section there, her arms left out. Level rays from the axis pass between the legs, which is why the
    body's outline stops at ``BODY_FROM``; they do meet the hull round both legs, and that is what a skirt hangs over.
    Hung from the hips straight to a hem as narrow as the three-view's, the skirt passed 1.6 mm inside the front of her
    thigh at 0.71 m (journal 138)."""
    step = float(table.heights[1] - table.heights[0])
    over = float(table.heights[0]) - (body.floor + SKIRT_HEM)
    count = int(math.ceil(over / step - 1e-9)) - 1
    require(count >= 1, f"The carrier starts {1000.0 * over:.1f} mm over the skirt's hem, within a row of it: no row of the legs "
                        "lies between them")
    heights = table.heights[0] - step * np.arange(count, 0, -1)
    kept = body.triangles[~body.left_out]
    columns = table.radii.shape[1]
    bearings = outline.Table.bearings(columns)
    radii = np.empty((count, columns))
    for row, height in enumerate(heights):
        cut = outline.section(body.points, kept, height)
        require(len(cut) >= 3, f"The legs have no section at {height - body.floor:.3f} m for the skirt to hang over")
        found = outline.reach(cut.hull(), centre, bearings)
        require(bool(found.hit.all()), f"At {height - body.floor:.3f} m a level ray from the axis misses the hull of the legs' "
                                       "section")
        radii[row] = found.far
    return outline.Table(heights=np.concatenate([heights, table.heights]), radii=np.vstack([radii, table.radii]))


@dataclass(frozen=True, eq=False)
class Piece:
    """One garment's mesh, face by face as ``figure.Figure`` holds hers: ``points`` ``(V, 3)``; ``corners``, the
    faces' vertices one after another, a face's from ``starts[f]`` up to ``starts[f + 1]``, anticlockwise seen from
    outside; ``uv`` at every corner, in metres; and ``material``, each face's index into ``MATERIALS``."""
    name: str
    points: np.ndarray
    corners: np.ndarray
    starts: np.ndarray
    uv: np.ndarray
    material: np.ndarray

    def __post_init__(self):
        faces = len(self.starts) - 1
        require(self.points.ndim == 2 and self.points.shape[1] == 3 and bool(np.isfinite(self.points).all()),
                f"{self.name}: its points are finite (V, 3)")
        require(faces >= 1 and self.starts[0] == 0 and self.starts[-1] == len(self.corners) and bool(np.all(np.diff(self.starts) >= 3)),
                f"{self.name}: its faces have three corners or more, listed one after another")
        require(bool(np.all((self.corners >= 0) & (self.corners < len(self.points)))), f"{self.name}: its corners are its points")
        require(self.uv.shape == (len(self.corners), 2) and bool(np.isfinite(self.uv).all()), f"{self.name}: a finite UV at every corner")
        require(self.material.shape == (faces,) and bool(np.all((self.material >= 0) & (self.material < len(MATERIALS)))),
                f"{self.name}: a material of MATERIALS for every face")
        require(len(np.unique(self.corners)) == len(self.points), f"{self.name}: every point is a corner of a face")

    @property
    def faces(self):
        return len(self.starts) - 1

    @property
    def triangle_count(self):
        """The triangles its faces make, n - 2 for a face of n corners: what a frame draws of it (``budget``)."""
        return len(self.corners) - 2 * self.faces

    def triangles(self):
        return fit.triangulate(self.corners, self.starts[:-1])


def grid(name, points, material, keep=None, closed_columns=True, closed_rows=False):
    """The piece made of the grid ``points`` ``(R, C, 3)`` (``laid_out``)."""
    return laid_out(name, points, material, keep, closed_columns, closed_rows)[0]


def laid_out(name, points, material, keep=None, closed_columns=True, closed_rows=False):
    """The piece made of the grid ``points`` ``(R, C, 3)``, and which of the grid's points it keeps, by their place in
    it flattened: rows down it, columns round it the way the bearings run, and a quad between each two rows and two
    columns, round the turn where ``closed_columns`` and ``closed_rows`` say so. ``material`` names each quad's
    material, ``keep`` (a mask) which are made; the points no quad keeps are dropped.

    UVs are in metres: u along the rows, from column 0, and v down the columns, from row 0, each the length of the chords
    between the grid's points; a quad that closes a turn takes its far corners at the turn's whole length."""
    rows, columns = points.shape[:2]
    down = rows if closed_rows else rows - 1
    across = columns if closed_columns else columns - 1
    right, below = (np.arange(across) + 1) % columns, (np.arange(down) + 1) % rows
    u = np.concatenate([np.zeros((rows, 1)), np.cumsum(np.linalg.norm(points[:, right] - points[:, :across], axis=2), axis=1)], axis=1)
    v = np.concatenate([np.zeros((1, columns)), np.cumsum(np.linalg.norm(points[below] - points[:down], axis=2), axis=0)], axis=0)
    r, c = np.meshgrid(np.arange(down), np.arange(across), indexing="ij")
    corner_rows = np.stack([r, r + 1, r + 1, r], axis=-1)
    corner_columns = np.stack([c, c, c + 1, c + 1], axis=-1)
    vertex = (corner_rows % rows) * columns + corner_columns % columns
    uv = np.stack([u[corner_rows % rows, corner_columns], v[corner_rows, corner_columns % columns]], axis=-1)
    keep = np.ones((down, across), dtype=bool) if keep is None else np.asarray(keep, dtype=bool)
    material = np.broadcast_to(np.asarray(material, dtype=np.int64), (down, across))
    vertex, uv, material = vertex[keep], uv[keep], material[keep]
    used, corners = np.unique(vertex.reshape(-1), return_inverse=True)
    piece = Piece(name=name, points=points.reshape(-1, 3)[used], corners=corners.astype(np.int64),
                  starts=np.arange(0, 4 * len(vertex) + 1, 4, dtype=np.int64), uv=uv.reshape(-1, 2), material=material)
    return piece, used


def quad_mean(values):
    """The mean of ``values`` ``(R, C)`` at the four corners of each quad of a grid closed round its columns."""
    beside = np.roll(values, -1, axis=1)
    return 0.25 * (values[:-1] + values[1:] + beside[:-1] + beside[1:])


def joined(name, pieces):
    """One piece of ``pieces``, their points and faces together, in order."""
    shift = np.cumsum([0] + [len(piece.points) for piece in pieces])[:-1]
    reach_ = np.cumsum([0] + [len(piece.corners) for piece in pieces])[:-1]
    return Piece(name=name, points=np.concatenate([piece.points for piece in pieces]),
                 corners=np.concatenate([piece.corners + offset for piece, offset in zip(pieces, shift)]),
                 starts=np.concatenate([[0]] + [piece.starts[1:] + offset for piece, offset in zip(pieces, reach_)]),
                 uv=np.concatenate([piece.uv for piece in pieces]), material=np.concatenate([piece.material for piece in pieces]))


def side_bearing(reach, x, what):
    """The bearing, ahead of the axis, at which a surface ``reach(bearing)`` from the axis lies ``x`` to its side:
    found by halving the quarter turn towards that side, along which the surface's sideways reach must grow. ``what``
    names the surface where it does not reach that far."""
    low, high = 0.0, math.copysign(math.pi / 2.0, x)
    side = reach(high)
    require(abs(x) < side, f"{what} reaches {1000.0 * side:.1f} mm to the side, not {1000.0 * abs(x):.1f}")
    for _ in range(60):
        middle = 0.5 * (low + high)
        if abs(reach(middle) * math.sin(middle)) < abs(x):
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


@dataclass(frozen=True, eq=False)
class Frame:
    """Where pieces are laid: ``carrier`` about the vertical axis through ``centre`` ``(x, y)``, over the floor at
    ``floor`` (z)."""
    carrier: outline.Table
    centre: np.ndarray
    floor: float

    def bearing(self, x, height, offset):
        """The bearing, ahead of the axis, at which the carrier, ``offset`` further out, lies ``x`` to the side at
        ``height`` above the floor (``side_bearing``)."""
        z = self.floor + height
        return side_bearing(lambda bearing: float(self.carrier.radius(bearing, z)) + offset, x, f"The carrier at {height:.3f} m")


@dataclass(frozen=True)
class Armhole:
    """Where a sleeve is sewn on, on the carrier: an ellipse about the bearing ``bearing`` (radians) and the length
    ``middle`` up the carrier from the band's bottom, ``tall`` half as long along its long axis and ``wide`` half as wide
    across it, in metres, its long axis leaning ``lean`` (radians) from straight up the carrier, its top towards the
    back. Round the carrier a length is a turn at ``reach`` from the axis, not an arc at the carrier's own radius: that
    narrows over the shoulder, where an arc turned the ring far round onto the chest. The robe and the shirt are cut
    ``ARMHOLE_INSIDE`` inside it; the sleeve's root ring lies on it."""
    bearing: float
    middle: float
    tall: float
    wide: float
    lean: float
    reach: float

    def to_ellipse(self, bearing, along):
        """Where the carrier's points at ``bearing`` and ``along`` it lie across the ellipse and along its long axis, in
        metres: round the carrier at ``reach`` towards the back, on either side, and up it from ``middle``, turned by
        ``lean``."""
        turn = np.mod(np.asarray(bearing) - self.bearing + math.pi, 2.0 * math.pi) - math.pi
        round_, up = math.copysign(self.reach, self.bearing) * turn, np.asarray(along) - self.middle
        return round_ * math.cos(self.lean) - up * math.sin(self.lean), round_ * math.sin(self.lean) + up * math.cos(self.lean)

    def to_carrier(self, across, lengthways):
        """The bearing and the length up the carrier of the points ``across`` the ellipse and ``lengthways`` along its
        long axis: ``to_ellipse`` undone."""
        round_ = across * math.cos(self.lean) + lengthways * math.sin(self.lean)
        up = lengthways * math.cos(self.lean) - across * math.sin(self.lean)
        return self.bearing + round_ / math.copysign(self.reach, self.bearing), self.middle + up

    def inside(self, bearing, along, shrink=0.0):
        """Whether the carrier's points at ``bearing`` and ``along`` it lie inside the ellipse made ``shrink`` smaller
        all round."""
        across, lengthways = self.to_ellipse(bearing, along)
        return (across / (self.wide - shrink)) ** 2 + (lengthways / (self.tall - shrink)) ** 2 < 1.0


COLLAR_FALL = 0.002         # a band falls from proud to its garment over this much at its inner edge,
COLLAR_TURN = 0.003         # and its very edge turns in as far as it stands proud over this much
CROSS_ROWS = 40             # rows of quads along the left panel's band where it runs on past the apex (``crossing``)
CROSS_CLEAR = 0.0005        # how far that band lies over the right panel, and over the shirt's own band by the apex,
CROSS_RISE = 0.010          # rising from there to its full height over this much past the apex
EDGE_ROWS = 200             # rows each column is first laid at, finely, to find where it crosses the band's inner edge
LOOP_CHUNK = 512            # points measured against a loop at a time, which bounds the arrays to some megabytes
# The robe and the shirt are cut this far inside the ring their sleeve is sewn on, in the armhole's own measure (round the
# carrier at its reach), which hides the cut.
ARMHOLE_INSIDE = 0.012
# The arms' roots, where their chords closed the body's sections, lie from 1.244 to 1.360 m and from 66 to 110 degrees
# (journal). The sleeve's ring comes down to 1.191 m under the arm, 0.12 m up the carrier, so that the narrow gap under
# the arm lies inside the sleeve and its pinned root stands 26 mm over the band's top: coming down to 1.165 m, it passed
# 3.2 mm into the band. The reach is about the carrier's radius at 90 degrees over the roots, 0.145 to 0.163 m from 1.24
# to 1.34 m. Of the armholes that come down that far, measured round at that reach, and hold every root
# ARMHOLE_INSIDE + 4 mm inside them, this one keeps its ring farthest from the middle, 0.109 m out ahead and behind: an
# upright one as wide as an arc at the carrier's radius came in to 0.053 m ahead, over the chest, and the sleeve's root
# hung from the shoulder like a cape (journal).
ARMHOLE = Armhole(bearing=math.radians(90.0), middle=0.2293, tall=0.1150, wide=0.078, lean=math.radians(25.0), reach=0.150)


def armholes():
    """The two armholes: the wearer's left one, ``ARMHOLE``, and its mirror image on her right."""
    return {"L": ARMHOLE, "R": replace(ARMHOLE, bearing=-ARMHOLE.bearing)}


def collar_edge(frame, collar, bearings, offset):
    """The height above the floor of ``collar``'s edge at each of ``bearings``, on the carrier ``offset`` out."""
    heights = np.array([collar.apex[1]] + [height for _, height in collar.lapel])
    apex = frame.bearing(collar.apex[0], collar.apex[1], offset)
    left = np.array([apex] + [frame.bearing(x, height, offset) for x, height in collar.lapel])
    right = np.array([apex] + [frame.bearing(-x, height, offset) for x, height in collar.lapel])
    require(bool(np.all(np.diff(left) > 0.0)) and bool(np.all(np.diff(right) < 0.0)), "A lapel turns back on itself")
    side = math.pi / 2.0
    require(left[-1] < side and right[-1] > -side, "A lapel reaches the side of the neck")
    # Past each lapel's end the edge leaves it at its own slope and comes level at the side's height, by a cubic over a
    # span of twice its rise over that slope, which bends one way only and never passes the side's height. Where the
    # rest of the quarter turn is shorter, as the robe's is, the span is cut to it: the cubic still never passes the
    # side's height, but bends first up and then down. A smoothstep's flat start, from the lapel's end to the side,
    # notched the V.
    rise = collar.side - heights[-1]
    require(rise > 0.0 and heights[-1] > heights[-2], "A lapel's last step rises, and ends below the side of the neck")
    turns = {}
    for sign, reached, last in ((1.0, left[-1], left[-2]), (-1.0, -right[-1], -right[-2])):
        slope = (heights[-1] - heights[-2]) / (reached - last)
        turns[sign] = (reached, slope, min(side - reached, 2.0 * rise / slope))
    result = np.empty(len(bearings))
    for k, bearing in enumerate(bearings):
        if right[0] <= bearing <= left[-1]:
            result[k] = np.interp(bearing, left, heights)
        elif right[-1] <= bearing < right[0]:
            result[k] = np.interp(-bearing, -right, heights)
        else:
            reached, slope, span = turns[math.copysign(1.0, bearing)]
            away = abs(bearing)
            if away <= reached + span:
                t = (away - reached) / span
                result[k] = heights[-1] + rise * t * t * (3.0 - 2.0 * t) + slope * span * t * (1.0 - t) ** 2
            elif away <= side:
                result[k] = collar.side
            else:
                result[k] = collar.side + (collar.back - collar.side) * smoothstep(away, side, math.pi)
    return result


@dataclass(frozen=True, eq=False)
class Laid:
    """A piece laid on the carrier, and where on it each point was laid: its bearing, its height (z) and how far up
    the carrier from the band's bottom (``along``)."""
    piece: Piece
    bearing: np.ndarray
    z: np.ndarray
    along: np.ndarray


@dataclass(frozen=True, eq=False)
class Rows:
    """Rows laid down a carrier's columns at ``bearings`` ``(C,)``: at each row and column ``(R, C)`` the carrier's
    height ``z`` and ``radius`` there, its unit meridian normal ``(up, out)``, how far ``along`` the carrier that lies from
    where it was sampled from, and how far down the offset curve from its top (``down``)."""
    bearings: np.ndarray
    z: np.ndarray
    radius: np.ndarray
    up: np.ndarray
    out: np.ndarray
    along: np.ndarray
    down: np.ndarray

    def points(self, frame, offset):
        """The rows' points ``offset`` (a number or ``(R, C)``) out along the normals, ``(R, C, 3)``."""
        return place(frame.centre, self.bearings[None, :], self.radius + offset * self.out, self.z + offset * self.up)


def rows_down(frame, bearings, start, bottom, top, offset, rows, bias, split=None):
    """``rows`` rows down the carrier's columns at ``bearings``, from the heights (z) ``top`` (one a column) down to
    ``bottom``, at even steps along the carrier offset ``offset`` along its meridian normals, crowded towards the top by
    the power ``bias`` of their share; the carrier is sampled from ``start`` (z) up, which ``along`` counts from.

    With ``split``, ``(downs, count)``: the first ``count`` steps run evenly down to ``downs`` ``(C,)`` along each
    column's offset curve, so that row ``count`` lies there, and the rest from there down, crowded towards it."""
    columns = len(bearings)
    # Below where the carrier is sampled from, the foot would be read off the first sample, and the rows would stop short.
    require(bool(np.all((start <= bottom) & (bottom < top))),
            "Rows are laid down to a bottom between where the carrier is sampled from and every column's top")
    z = start + np.linspace(0.0, 1.0, SAMPLES)[None, :] * (top - start)[:, None]
    radius, normal = meridian(frame.carrier, bearings, z)
    along = lengths(z, radius)
    path = lengths(z + offset * normal[..., 0], radius + offset * normal[..., 1])
    foot = np.array([np.interp(bottom, z[j], path[j]) for j in range(columns)])
    total = path[:, -1] - foot
    if split is None:
        down = ((np.arange(rows) / (rows - 1)) ** bias)[None, :] * total[:, None]
    else:
        downs, count = split
        require(0 < count < rows - 1 and bool(np.all((downs > 0.0) & (downs < total))),
                "A split row lies on every column, between its top and its foot, with rows on either side of it")
        above = (np.arange(count + 1) / count)[None, :] * downs[:, None]
        below = downs[:, None] + ((np.arange(1, rows - count) / (rows - 1 - count)) ** bias)[None, :] * (total - downs)[:, None]
        down = np.concatenate([above, below], axis=1)
    target = path[:, -1][:, None] - down

    def at(values):
        return np.array([np.interp(target[j], path[j], values[j]) for j in range(columns)]).T

    up, out = at(normal[..., 0]), at(normal[..., 1])
    size = np.hypot(up, out)
    return Rows(bearings=bearings, z=at(z), radius=at(radius), up=up / size, out=out / size, along=at(along),
                down=(path[:, -1][:, None] - target).T)


def loop_distance(points, loop):
    """How far each of ``points`` ``(n, 3)`` lies from the closed polyline through ``loop`` ``(m, 3)``, in order, the
    last point joined back to the first."""
    points, start = np.asarray(points, dtype=np.float64), np.asarray(loop, dtype=np.float64)
    step = np.roll(start, -1, axis=0) - start
    length = np.einsum("ij,ij->i", step, step)
    require(bool(np.all(length > 0.0)), "Two points of a loop lie in the same place")
    result = np.empty(len(points))
    for first in range(0, len(points), LOOP_CHUNK):
        offset = points[first:first + LOOP_CHUNK, None, :] - start[None, :, :]
        share = np.clip(np.einsum("nmk,mk->nm", offset, step) / length, 0.0, 1.0)
        result[first:first + LOOP_CHUNK] = np.linalg.norm(offset - share[..., None] * step[None, :, :], axis=2).min(axis=1)
    return result


def band_edge(laid, points, band, name):
    """How far down each column of ``laid`` (``Rows``), whose points are ``points``, it first comes ``band`` from the
    collar's edge, its top row: how far each point lies from that edge is measured across the edge, which is the
    band's width wherever the edge runs, also by the apex, where a lapel's band meets the other's."""
    from_edge = loop_distance(points.reshape(-1, 3), points[0]).reshape(laid.z.shape)
    reached = from_edge >= band
    missed = int((~reached.any(axis=0)).sum())
    require(missed == 0, f"{name}: its collar band reaches its tucked edge at {missed} bearings")
    # Row 0 lies on the edge, so the first row that reaches the band's width is row 1 or a later one.
    row, columns = np.argmax(reached, axis=0), np.arange(reached.shape[1])
    low, high = from_edge[row - 1, columns], from_edge[row, columns]
    share = (band - low) / (high - low)
    return laid.down[row - 1, columns] + share * (laid.down[row, columns] - laid.down[row - 1, columns])


def band_proud(from_edge, collar):
    """How far ``collar``'s band stands proud of its garment ``from_edge`` its edge: ``collar.proud`` over the band,
    falling to nothing over ``COLLAR_FALL`` at its inner edge, and turned in as far over ``COLLAR_TURN`` at its very
    edge, which lies on the garment."""
    return (collar.proud * (1.0 - smoothstep(from_edge, collar.band - COLLAR_FALL, collar.band))
            - collar.proud * (1.0 - np.clip(from_edge / COLLAR_TURN, 0.0, 1.0)) ** 2)


def carrier_points(frame, bearings, z, offset):
    """The points of the carrier at ``bearings`` and ``z`` (each ``(n,)``) ``offset`` (a number or ``(n,)``) out along
    its meridian normals, and how far up the carrier each lies from the band's bottom, as ``rows_down`` measures it."""
    profile = z[:, None] + ROW * np.array([-1.0, 0.0, 1.0])[None, :]
    radius, normal = meridian(frame.carrier, bearings, profile)
    start = frame.floor + BAND[0]
    require(bool(np.all(z - ROW >= start)), "A point is laid on the carrier below where it is sampled from")
    fine = start + np.linspace(0.0, 1.0, SAMPLES)[None, :] * (z - start)[:, None]
    along = lengths(fine, meridian(frame.carrier, bearings, fine)[0])[:, -1]
    up, out = normal[:, 1, 0], normal[:, 1, 1]
    return place(frame.centre, bearings, radius[:, 1] + offset * out, z + offset * up), along


def crossing(frame, collar, offset, edge, name, material):
    """The left panel's band run on past ``collar``'s apex, ``collar.cross`` long, over the right panel down towards the
    wearer's right, as a ``Laid`` of its own: a strip ``collar.band`` wide along the line of the left lapel's lowest step,
    on its side away from the V, ``CROSS_ROWS`` rows by ``collar.rows``, laid on the carrier ``offset`` out like its
    garment, ``CROSS_CLEAR`` over it and over the garment's own band by the apex (whose edge is the loop ``edge``), and
    standing proud as that band does (``band_proud``) across it from its edge, which turns in, rising to that over
    ``CROSS_RISE``. ``name`` and ``material`` are the piece's."""
    apex = np.array(collar.apex)
    step = np.array(collar.lapel[0]) - apex
    way = -step / np.linalg.norm(step)
    across = np.array([-way[1], way[0]])
    down, over = np.linspace(0.0, collar.cross, CROSS_ROWS + 1), np.linspace(0.0, collar.band, collar.rows + 1)
    spots = (apex + down[:, None, None] * way + over[None, :, None] * across).reshape(-1, 2)
    bearings = np.array([frame.bearing(x, height, offset) for x, height in spots])
    z = frame.floor + spots[:, 1]
    lying, along = carrier_points(frame, bearings, z, offset)
    under = offset + band_proud(loop_distance(lying, edge), collar)
    rise = smoothstep(np.repeat(down, len(over)), 0.0, CROSS_RISE)
    points, _ = carrier_points(frame, bearings, z, under + CROSS_CLEAR + rise * band_proud(np.tile(over, len(down)), collar))
    piece = grid(name, points.reshape(len(down), len(over), 3), material, closed_columns=False)
    return Laid(piece=piece, bearing=bearings, z=z, along=along)


def upper(name, frame, collar, tuck, offset, size, cut, materials):
    """The shirt or the robe: on the carrier ``offset`` out along its meridian normals, from ``tuck`` (above the floor)
    up to ``collar``'s edge, ``size`` columns by rows, the armholes ``cut`` cut out; ``materials`` the cloth's and the
    collar band's. The band is the first ``collar.rows`` rows of quads, laid down each column to where it crosses the
    band's inner edge (``band_edge``), so that the band ends along a row and not by whole quads in steps. It stands
    proud and its very edge turns in as far (``band_proud``). Where the collar crosses, its left panel's band runs on
    past the apex (``crossing``), and the piece holds its faces after the garment's own."""
    columns, count = size
    bearings = outline.Table.bearings(columns)
    edge = frame.floor + collar_edge(frame, collar, bearings, offset)
    require(bool(np.all(edge > frame.floor + tuck + 0.02)), f"{name}: its collar comes down to its tucked edge")
    start, bottom = frame.floor + BAND[0], frame.floor + tuck
    fine = rows_down(frame, bearings, start, bottom, edge, offset, EDGE_ROWS, 1.0)
    inner = band_edge(fine, fine.points(frame, offset), collar.band, name)
    laid = rows_down(frame, bearings, start, bottom, edge, offset, count, BIAS, split=(inner, collar.rows))
    first = laid.points(frame, offset)
    from_edge = loop_distance(first.reshape(-1, 3), first[0]).reshape(laid.z.shape)
    points = laid.points(frame, offset + band_proud(from_edge, collar))
    band_ = np.broadcast_to((np.arange(count - 1) < collar.rows)[:, None], (count - 1, columns))
    # A quad is cut where any of its corners lies inside a hole, so that no point of the cloth that is kept does.
    holed = np.zeros(laid.z.shape, dtype=bool)
    for hole in cut:
        holed |= hole.inside(bearings[None, :], laid.along, ARMHOLE_INSIDE)
    keep = quad_mean(holed.astype(np.float64)) == 0.0
    material = np.where(band_, MATERIALS.index(materials[1]), MATERIALS.index(materials[0]))
    piece, used = laid_out(name, points, material, keep=keep)
    turn = np.broadcast_to(bearings[None, :], laid.z.shape)
    made = Laid(piece=piece, bearing=turn.reshape(-1)[used], z=laid.z.reshape(-1)[used], along=laid.along.reshape(-1)[used])
    if collar.cross <= 0.0:
        return made
    run = crossing(frame, collar, offset, first[0], name, MATERIALS.index(materials[1]))
    return Laid(piece=joined(name, [made.piece, run.piece]), bearing=np.concatenate([made.bearing, run.bearing]),
                z=np.concatenate([made.z, run.z]), along=np.concatenate([made.along, run.along]))


def hem(frame, bearings):
    """How far the hem's curve lies from the axis at ``bearings``: two half ellipses about ``HEM``'s centre, the one
    ahead of it and the one behind."""
    centre, wide, ahead, behind = HEM
    turn = 2.0 * math.pi * np.arange(HEM_CORNERS) / HEM_CORNERS
    depth = np.where(np.cos(turn) >= 0.0, ahead, behind)
    curve = np.stack([wide * np.sin(turn), centre - depth * np.cos(turn)], axis=1)
    found = outline.reach(outline.Section.polygon(curve), frame.centre, bearings)
    require(bool(found.hit.all()), "The axis lies outside the hem")
    return found.far


@dataclass(frozen=True)
class Ripple:
    """A fixed, smooth pattern round the axis, from -1 to 1: the sum of ``weight * cos(k * bearing + phase)`` over its
    ``terms`` ``(k, weight, phase)``, divided by the sum of their weights, each k a whole number so that it closes round
    the axis. It varies the folds from one to the next as cloth does, and in the same way on every run."""
    terms: tuple

    def __post_init__(self):
        require(len(self.terms) > 0 and all(isinstance(k, int) and k >= 1 and weight > 0.0 for k, weight, _ in self.terms),
                f"A ripple's terms are one or more, each a whole number of waves round and a weight above nothing: {self.terms}")

    def at(self, bearings):
        return sum(weight * np.cos(k * bearings + phase) for k, weight, phase in self.terms) / self.weight

    def turned(self, bearings):
        """The pattern's integral over the bearing (``at`` is its slope): a row of folds at ``count * (bearing + share *
        turned)`` lies ``1 + share * at`` times as close as an even row would, which ``share`` below 1 keeps above
        nothing."""
        return sum(weight / k * np.sin(k * bearings + phase) for k, weight, phase in self.terms) / self.weight

    @property
    def weight(self):
        return sum(weight for _, weight, _ in self.terms)


@dataclass(frozen=True)
class Pleats:
    """A skirt's fine pleats: ``count`` round it, each a rounded swell, a cosine across it, ``depth`` half as deep at the
    hem; deeper or shallower than that by up to ``vary`` of it as ``size`` says, and closer together or further apart
    by up to ``uneven`` of their spacing as ``spacing`` says (``Ripple``), besides opening over the broad folds' crests
    (``pleats``)."""
    count: int
    depth: float
    vary: float
    size: Ripple
    uneven: float
    spacing: Ripple


# --- The skirt's and the sheer's folds (journal, round 7): fine pleats, rounded, gathered under the band and opening
# towards the hem, over a few broad soft folds, so that the hem is no circle; the sheer floats off the skirt and its hem
# is uneven. Each varies from one fold to the next by a fixed Ripple. Sizes read by eye from the three-view against the
# review renders at its framing (s61_outfit_review).
# The skirt's pleats and the broad folds are as deep for their width as they were on the wider hem, the pleats 0.47 of
# it at the most and the folds 0.57: the pleats 4.5 mm deep and the folds 28 mm, on the narrower hem they were 0.67 and
# 0.77, and from the front the folds' walls stood in steps along the hem (journal 138).
SKIRT = Pleats(count=64, depth=0.0033, vary=0.30, size=Ripple(((4, 1.0, 1.1), (9, 0.7, 2.8), (15, 0.4, 0.2))),
               uneven=0.15, spacing=Ripple(((4, 1.0, 0.8), (9, 0.6, 1.7), (13, 0.4, 3.0))))
SHEER = Pleats(count=40, depth=0.0040, vary=0.30, size=Ripple(((3, 1.0, 2.4), (10, 0.7, 0.5), (17, 0.4, 3.9))),
               uneven=0.15, spacing=Ripple(((5, 1.0, 2.2), (7, 0.6, 0.4), (11, 0.4, 4.6))))
GATHER, GATHER_REACH = 0.45, 0.050  # the pleats, none at the band's bottom, are this share as deep this far under it
FOLDS = 14                  # broad folds round the skirt: the three-view's front shows six or seven across its hem
FOLD_DEPTH = 0.022          # half as deep as the deepest of them at the hem
FOLD_TOP = 0.950            # they grow from nothing here, below the hips, to the hem
FOLD_UNEVEN, FOLD_SPACING = 0.25, Ripple(((2, 1.0, 0.3), (3, 0.7, 2.0), (5, 0.5, 4.4)))
FOLD_VARY, FOLD_SIZE = 0.35, Ripple(((3, 1.0, 1.0), (5, 0.6, 2.5), (7, 0.4, 0.1)))
PLEAT_SPREAD = 0.40         # at the hem the pleats lie this share further apart over a broad fold's crest
SHEER_GAP = (0.001, 0.016)  # the sheer stands this far outside the skirt's crests under the band and at the hem,
SHEER_FLOAT, SHEER_BILLOW = 0.012, Ripple(((4, 1.0, 0.9), (6, 0.8, 3.3), (9, 0.5, 5.0)))     # and up to this further
SHEER_UNEVEN, SHEER_HEMLINE = 0.006, Ripple(((5, 1.0, 0.4), (8, 0.7, 2.6), (13, 0.4, 1.3)))  # its hem this far up or down


def fold_depth(frame, z):
    """How deep the deepest of the broad folds is at the heights ``z``, half its swing in or out of the drape: nothing
    from ``FOLD_TOP`` up, growing smoothly to ``FOLD_DEPTH`` at the skirt's hem."""
    return FOLD_DEPTH * smoothstep(z, frame.floor + FOLD_TOP, frame.floor + SKIRT_HEM)


def drape(frame, bearings, z):
    """The skirt's radius before its folds at ``bearings`` ``(C,)`` and the heights ``z`` ``(R, C)`` below the band's
    bottom, ``(R, C)``: at each bearing the upper hull of the skirt's top at the band's bottom, the hem, and between
    them every row of the carrier, the hips and the legs under them (``over_legs``), ``HIP_EASE`` out and as far again
    as the deepest broad fold is at its height (``fold_depth``), so that the hollow of a fold comes no nearer her than
    the ease; its corners rounded over ``HIP_ROUND`` up and down; below the hem it runs on as it ends."""
    top = frame.floor + BAND[0]
    rows = frame.carrier.heights[frame.carrier.heights < top]
    eased = HIP_EASE + fold_depth(frame, rows)
    fine = np.arange(frame.floor + SKIRT_HEM, top + 1e-9, 0.002)
    fine[-1] = top
    rims = hem(frame, bearings)
    result = np.empty(z.shape)
    for column, bearing in enumerate(bearings):
        heights = np.concatenate([[frame.floor + SKIRT_HEM], rows, [top]])
        radii = np.concatenate([[rims[column]], frame.carrier.radius(bearing, rows) + eased,
                                [float(frame.carrier.radius(bearing, top)) + SKIRT_OFFSET]])
        kept = outline.upper_hull(heights, radii)
        hull = np.interp(fine, heights[kept], radii[kept])
        # Each point averages the hull over a window as far up as down, which shrinks to nothing at the two ends.
        reach_ = np.minimum(HIP_ROUND, np.minimum(fine - fine[0], fine[-1] - fine))
        area = np.concatenate([[0.0], np.cumsum(0.5 * (hull[1:] + hull[:-1]) * np.diff(fine))])
        low, high = fine - reach_, fine + reach_
        mean = (np.interp(high, fine, area) - np.interp(low, fine, area)) / np.maximum(high - low, 1e-12)
        rounded = np.where(reach_ > 0.0, mean, hull)
        slope = (rounded[1] - rounded[0]) / (fine[1] - fine[0])
        at = z[:, column]
        result[:, column] = np.where(at >= fine[0], np.interp(at, fine, rounded), rounded[0] + slope * (at - fine[0]))
    return result


def fold_phase(bearings):
    """Where in the broad folds' turn each of ``bearings`` lies, radians: ``FOLDS`` of them round, closer together or
    further apart by up to ``FOLD_UNEVEN`` of their spacing as ``FOLD_SPACING`` says, a crest where it is a whole turn."""
    return FOLDS * (bearings + FOLD_UNEVEN * FOLD_SPACING.turned(bearings))


def folds(frame, bearings, z):
    """How far the broad folds stand out of the drape at ``bearings`` ``(C,)`` and the heights ``z`` ``(R, C)``,
    ``(R, C)``: nothing from ``FOLD_TOP`` up, growing smoothly to their depth at the skirt's hem, ``FOLD_DEPTH`` at the
    deepest, as each is deeper or shallower by up to ``FOLD_VARY`` as ``FOLD_SIZE`` says."""
    size = (1.0 + FOLD_VARY * FOLD_SIZE.at(bearings)) / (1.0 + FOLD_VARY)
    return fold_depth(frame, z) * size * np.cos(fold_phase(bearings))


def pleats(frame, pleat, bearings, z):
    """The fine pleats ``pleat`` (``Pleats``) at ``bearings`` ``(C,)`` and the heights ``z`` ``(R, C)``: how far each
    point stands out of the folds under it, and how far the pleat it lies on reaches either way, half its depth, each
    ``(R, C)``. None at the band's bottom, the pleats are ``GATHER`` of their depth ``GATHER_REACH`` under it, gathered,
    and grow from there to the hem, where they lie up to ``PLEAT_SPREAD`` further apart over the broad folds' crests
    and closer in their hollows, as cloth gathered at the waist opens out over a fold. Each pleat takes as much cloth
    as the next: one twice as wide is twice as deep, so that no pleat is sharper than the rest."""
    band = frame.floor + BAND[0]
    opened = smoothstep(z, band - GATHER_REACH, frame.floor + SKIRT_HEM)
    grown = smoothstep(z, band, band - GATHER_REACH) * (GATHER + (1.0 - GATHER) * opened)
    spread = PLEAT_SPREAD * smoothstep(z, frame.floor + FOLD_TOP, frame.floor + SKIRT_HEM)
    # How close the pleats lie, as a share of an even row's: the slope of their phase over count. The sine of the folds'
    # phase over FOLDS has its cosine, times the folds' own closeness, as its slope.
    phase = pleat.count * (bearings + pleat.uneven * pleat.spacing.turned(bearings) - spread * np.sin(fold_phase(bearings)) / FOLDS)
    close = (1.0 + pleat.uneven * pleat.spacing.at(bearings)
             - spread * np.cos(fold_phase(bearings)) * (1.0 + FOLD_UNEVEN * FOLD_SPACING.at(bearings)))
    require(bool(np.all(close > 0.0)), f"Pleats {pleat} lie {float(close.min()):.3f} times as close as an even row's: their "
                                       "row turns back on itself")
    reach = pleat.depth * grown * (1.0 + pleat.vary * pleat.size.at(bearings)) / close
    return reach * np.cos(phase), reach


def sheer_under(frame, bearings, z):
    """How far from the axis the hollows of the sheer's pleats lie at ``bearings`` ``(C,)`` and the heights ``z``
    ``(R, C)`` below the band, ``(R, C)``: over the skirt's drape and broad folds, outside the crest of the skirt's pleat
    at the same bearing by ``SHEER_GAP``, growing smoothly from the band to the hem, and up to ``SHEER_FLOAT`` further
    where ``SHEER_BILLOW`` says, growing as the folds do. Along every level ray from the axis the sheer so stands its
    gap outside the skirt."""
    _, reach = pleats(frame, SKIRT, bearings, z)
    gap = SHEER_GAP[0] + (SHEER_GAP[1] - SHEER_GAP[0]) * smoothstep(z, frame.floor + BAND[0], frame.floor + SKIRT_HEM)
    billow = SHEER_FLOAT * smoothstep(z, frame.floor + FOLD_TOP, frame.floor + SKIRT_HEM) * 0.5 * (1.0 + SHEER_BILLOW.at(bearings))
    return drape(frame, bearings, z) + folds(frame, bearings, z) + reach + gap + billow


def band_top(bearings):
    """How high above the floor the band's top lies at ``bearings``: ``BAND[1]`` from ``BAND_ARCH`` either side of the
    middle ahead, round her sides and behind her, and ahead of that rising to ``BAND_FRONT`` at the middle, level across
    it and coming level again at either end, with no crease."""
    aside = np.abs(np.mod(np.asarray(bearings, dtype=np.float64) + math.pi, 2.0 * math.pi) - math.pi)
    turn = 0.5 * math.pi * np.minimum(aside / BAND_ARCH, 1.0)
    return BAND[1] + (BAND_FRONT - BAND[1]) * smoothstep(np.cos(turn), 0.0, 1.0)


def skirt_rows(frame, bearings, hems, rows):
    """The heights ``(R, C)`` of a skirt's rows at its columns, at ``bearings`` ``(C,)``, from its top ``SKIRT_UNDER``
    under the band's down to its hem at ``hems`` ``(C,)`` above the floor: close under the band, where it turns from
    gathered to flared, and over the hips; fewer down the flare, which is nearly straight, and spread down to each
    column's hem. ``rows`` says how many under the band, over the hips and down the flare (``Resolution.skirt_rows``)."""
    f = frame.floor
    gathered_rows, hip_rows, lower_rows = rows
    gathered = np.linspace(f + band_top(bearings) - SKIRT_UNDER, np.full(len(bearings), f + BAND[0]), gathered_rows + 1)[:-1]
    hips = np.linspace(f + BAND[0], f + BODY_FROM, hip_rows + 1)[:-1]
    lower = f + BODY_FROM + np.linspace(0.0, 1.0, lower_rows)[:, None] * (np.asarray(hems) - BODY_FROM)[None, :]
    return np.concatenate([gathered, np.broadcast_to(hips[:, None], (len(hips), len(bearings))), lower])


def skirts(frame, resolution):
    """The skirt and its sheer layer, cut at ``resolution``: gathered under the band (``SKIRT_OFFSET``, ``SHEER_OFFSET`` out
    from the carrier), then over the drape with their broad folds and pleats (``SKIRT``); the sheer (``SHEER``) floats
    outside the skirt's crests (``sheer_under``), its hem ``SHEER_UNEVEN`` up or down about ``SHEER_HEM`` as
    ``SHEER_HEMLINE`` says."""
    made = []
    for name, pleat, offset, material in (("skirt", SKIRT, SKIRT_OFFSET, "Skirt"), ("sheer", SHEER, SHEER_OFFSET, "Sheer")):
        columns = pleat.count * resolution.pleat_columns
        bearings = outline.Table.bearings(columns)
        hems = np.full(columns, SKIRT_HEM) if name == "skirt" else SHEER_HEM + SHEER_UNEVEN * SHEER_HEMLINE.at(bearings)
        z = skirt_rows(frame, bearings, hems, resolution.skirt_rows)
        # The rows from the band's bottom up are the same ones at every column, however high each column's top.
        below = z[:, 0] < frame.floor + BAND[0]
        radius = np.empty(z.shape)
        radius[~below] = frame.carrier.radius(bearings[None, :], z[~below]) + offset
        offsets, reach = pleats(frame, pleat, bearings, z[below])
        if name == "skirt":
            radius[below] = drape(frame, bearings, z[below]) + folds(frame, bearings, z[below]) + offsets
        else:
            radius[below] = sheer_under(frame, bearings, z[below]) + reach + offsets
        made.append(grid(name, place(frame.centre, bearings[None, :], radius, z), MATERIALS.index(material)))
    return made


def band(frame, resolution):
    """The waist band, cut at ``resolution``: a closed tube round the carrier from ``BAND[0]`` up to its top at each bearing
    (``band_top``), ``BAND_INNER`` out and ``BAND_THICKNESS`` thick, its edges rolled. Its section runs down the outside,
    round the bottom, up the inside and round the top."""
    bearings = outline.Table.bearings(resolution.band_columns)
    low = np.full(resolution.band_columns, frame.floor + BAND[0] + BAND_RIM)
    high = frame.floor + band_top(bearings) - BAND_RIM
    face = np.linspace(high, low, 8)
    turn = np.linspace(0.0, math.pi, 5)[1:-1, None]
    z = np.concatenate([face, low - BAND_RIM * np.sin(turn), face[::-1], high + BAND_RIM * np.sin(turn)])
    # 1 out, -1 in, between the two faces; the rims' mid-depth at 0.
    side = np.concatenate([np.ones(8), np.cos(turn[:, 0]), -np.ones(8), -np.cos(turn[:, 0])])
    inner = frame.carrier.radius(bearings[None, :], z) + BAND_INNER
    radius = inner + 0.5 * BAND_THICKNESS * (1.0 + side)[:, None]
    points = place(frame.centre, bearings[None, :], radius, z)
    return grid("band", points, MATERIALS.index("WaistBand"), closed_rows=True)


def ribbon(frame, resolution):
    """The ribbon's band round the waist band, ``RIBBON_OFFSET`` out from the carrier, as many columns round as the band's
    at ``resolution``."""
    bearings = outline.Table.bearings(resolution.band_columns)
    z = frame.floor + np.linspace(RIBBON[1], RIBBON[0], 4)
    points = place(frame.centre, bearings[None, :], frame.carrier.radius(bearings[None, :], z[:, None]) + RIBBON_OFFSET, z[:, None])
    return grid("ribbon", points, MATERIALS.index("Ribbon"))


# --- The shoes.
SHOE_STEP = 0.002           # the foot's level hulls are taken this far apart, up to SHOE_REACH above the floor
SHOE_REACH = 0.090
SOLE_FLAT = 0.015           # below this the shoe's side stands upright, as wide as the foot is up to here: a flat sole
SHOE_OFFSET = 0.0025        # how far the shoe stands off the foot's level hulls all round, square off each side
TOE_ROOM = 0.005            # and how much further at the toe
# The opening's height above the floor over the toes and at the heel: round the ankle and all of it over the skirt's
# hem (SKIRT_HEM), so that seen level or from above a line of sight that passes under the hem falls on the shoe, and on
# no skin between the two (``instep_checks``). Open at 3 cm over the toes and 5 cm at the heel, the shoe left her instep
# bare below the hem in every view (journal 140).
SHOE_TOP = (0.078, 0.084)
# From its opening down to INSTEP[0] above the floor, where it used to open over the toes, the shoe's side runs up the
# instep and round the ankle, nearly straight, in INSTEP[1] even rows of quads; the rest of its rows lie from there
# down, over the toes' rounded top and front. Spread evenly all the way from the ankle, they lay 5.5 mm apart over the
# toes and her shoe turned 40.3 degrees between two of them; so it turns 26.8, the least of the levels from 24 to 32 mm
# with seven to nine rows above them but for 26.5 at 28 mm and eight (24.9 when it opened at 3 cm; journal 140).
INSTEP = (0.030, 8)
SOLE = 0.008                # the sole's edge, a band of its own up to here, which stands WELT further out
WELT = 0.0015
# A soft cloth shoe and not a box: it is rounded over every edge its columns turn at up the shoe, the toes' top above
# all (``rolled``), by a ball this big. Round the foot's level hulls it stands SHOE_OFFSET off them (``grown_reach``),
# which rounds their corners on circles of that radius. Rounded there by this ball instead and drawn back along the
# rays from the shoe's middle, it stood up to 15 mm further out where a ray meets the side of her forefoot aslant
# (journal 96). The ball is a whole number of SHOE_STEPs, so that its last row touches it at its pole; a tenth of a
# millimetre more left that row 1.3 mm off the pole, a step over which her shoe turned 47 degrees between rows
# (journal 97).
SHOE_ROUND = 0.008
ROUND_CORNERS = 64          # corners of the polygon round the disc that a hull is grown by
# Rows of a profile whose heights lie a ball apart to within this touch the ball at its pole (``rolled``). Two heights
# a metre or two from nought differ by a ball give or take some 1e-16 m, which decided at a shoe's every fourth row
# whether the row a ball away counted: from her floor none did, and her shoe turned 33.7 degrees between two rows
# where, counted, it turns 24.9 (journal 97).
ROLL_TOLERANCE = 1e-9
SOLE_ROWS = 4               # the last of the shoe's rows (``Resolution.shoe``), down the sole's edge
SOLE_RINGS = 3              # rings across the bottom, to its middle


def flipped(piece):
    """``piece`` with every face turned the other way: its corners, and their UVs, in reverse order."""
    order = np.concatenate([np.arange(piece.starts[f + 1] - 1, piece.starts[f] - 1, -1) for f in range(piece.faces)])
    return Piece(name=piece.name, points=piece.points, corners=piece.corners[order], starts=piece.starts, uv=piece.uv[order],
                 material=piece.material)


def capped(piece, ring, centre, uv_centre, material):
    """``piece`` with a fan of triangles from its points ``ring`` (in order round) to the new point ``centre``."""
    point = len(piece.points)
    following = np.roll(ring, -1)
    corners = np.stack([ring, np.full(len(ring), point), following], axis=1).reshape(-1)
    uv_of = {int(vertex): piece.uv[np.flatnonzero(piece.corners == vertex)[0]] for vertex in ring}
    uv = np.stack([np.stack([uv_of[int(a)], uv_centre, uv_of[int(b)]]) for a, b in zip(ring, following)]).reshape(-1, 2)
    return Piece(name=piece.name, points=np.vstack([piece.points, centre]), corners=np.concatenate([piece.corners, corners]),
                 starts=np.concatenate([piece.starts, piece.starts[-1] + 3 * np.arange(1, len(ring) + 1)]),
                 uv=np.vstack([piece.uv, uv]), material=np.concatenate([piece.material, np.full(len(ring), material)]))


def rolled(radii, heights, ball):
    """Each column of ``radii`` (rows at ``heights``, from the floor up) rounded over the edges it turns at, in its
    meridian's plane: the outer edge of a ball of radius ``ball`` rolled up it, drawn back ``ball`` towards the axis,
    rounds those it turns in at from below, as over the toes' top; that ball's edge leaves a ledge where it comes back
    to the column, which the same ball rolled over it from outside fills (a closing). Where the column stands upright
    for two balls' height either side it is as it was, and nowhere does it come inside it. Rows a ball apart, to within
    ``ROLL_TOLERANCE``, touch the ball at its pole."""
    require(ball > 0.0 and bool(np.isfinite(radii).all()) and bool(np.isfinite(heights).all()),
            f"A profile is rolled over by a ball above nothing ({ball}), its radii and heights finite")
    rise = np.abs(heights[:, None] - heights[None, :])
    near = (rise <= ball + ROLL_TOLERANCE)[:, :, None]
    reach = np.where(rise < ball - ROLL_TOLERANCE, np.sqrt(np.maximum(ball * ball - rise * rise, 0.0)), 0.0)[:, :, None]
    over = np.where(near, radii[None, :, :] + reach, -np.inf).max(axis=1) - ball
    grown = np.where(near, over[None, :, :] + reach, -np.inf).max(axis=1)
    return np.where(near, grown[None, :, :] - reach, np.inf).min(axis=1)


def grown_reach(cut, centre, bearings, by, what):
    """How far level rays from ``centre`` at ``bearings`` reach to the convex section ``cut`` grown by ``by`` all round:
    its sum with a disc of that radius (a polygon of ``ROUND_CORNERS`` round the disc, which holds it), ``by`` off each
    side square on however aslant a ray meets it, and round each corner on a circle about it. ``centre`` lies inside
    ``cut``, off its edges, and so at least ``by`` inside what it is grown to; ``what`` names the section in a refusal."""
    require(by > 0.0, f"{what[:1].upper()}{what[1:]} is grown by a disc of radius above nothing, not {by}")
    step = cut.ends - cut.starts
    turning = step[:, 0] * (centre[1] - cut.starts[:, 1]) - step[:, 1] * (centre[0] - cut.starts[:, 0])
    require(bool(np.all(turning > 0.0)) or bool(np.all(turning < 0.0)), f"The middle lies outside {what}, or on its edge")
    turn = 2.0 * math.pi * (np.arange(ROUND_CORNERS) + 0.5) / ROUND_CORNERS
    around = by / math.cos(math.pi / ROUND_CORNERS) * np.column_stack([np.cos(turn), np.sin(turn)])
    grown = outline.Section.polygon(outline.convex_hull((cut.starts[:, None, :] + around[None, :, :]).reshape(-1, 2)))
    return outline.reach(grown, centre, bearings).far


def shoe(body, side, resolution):
    """The shoe on the foot of ``side`` (``"L"`` or ``"R"``), cut at ``resolution``: round the foot's level hulls about its
    middle, ``SHOE_OFFSET`` off each all round (``grown_reach``), upright up to ``SOLE_FLAT`` and as wide there as the
    foot is anywhere below it, rounded over the edges its columns turn at (``rolled``), and ``TOE_ROOM`` further out from
    the middle at the toe, from the floor up to the opening at ``SHOE_TOP``, round the ankle, and flat across the floor.
    Where the hulls draw in above the toes the shoe's side turns in over them and runs on up the instep. Laid on that,
    and not off it along its normals, its rows never fold back where it turns in; they run evenly from the opening down
    to ``INSTEP``'s level and closer from there down. Its sole's edge, from ``SOLE`` down, is a band of ``SOLE_ROWS``
    rows of its own, ``WELT`` further out, level all round where it meets the upper."""
    require(side in ("L", "R"), f"A shoe is for the side L or R, not {side!r}")
    sign = 1.0 if side == "L" else -1.0
    corners = body.points[body.triangles]
    low = corners[..., 2].max(axis=1) < body.floor + 2.0 * SHOE_REACH
    foot = body.triangles[low & ((sign * corners[..., 0]).min(axis=1) > 0.02)]
    require(len(foot) > 0, f"The figure has no foot on the side {side}")
    heights = body.floor + np.arange(0.0, SHOE_REACH + 1e-9, SHOE_STEP)
    flat = int(np.searchsorted(heights, body.floor + SOLE_FLAT))
    # The floor itself, which the sole of the foot lies on, is not cut: every height over it is.
    hulls = {}
    for row in range(1, len(heights)):
        cut = outline.section(body.points, foot, heights[row])
        require(len(cut) >= 3, f"The foot on the side {side} has no section at {heights[row] - body.floor:.3f} m")
        hulls[row] = cut.hull()
    # The shoe is measured from the middle of the foot where its opening is highest, at the ankle: the foot draws back
    # towards it as it rises, so that a middle taken lower down, under the arch, lies ahead of its sections up there.
    centre = outline.centre_of_area(hulls[int(np.searchsorted(heights, body.floor + SHOE_TOP[1]))].starts)
    columns, rows = resolution.shoe
    bearings = outline.Table.bearings(columns)
    radii = np.empty((len(heights), columns))
    for row in range(1, len(heights)):
        radii[row] = grown_reach(hulls[row], centre, bearings, SHOE_OFFSET,
                                 f"the {side} foot's section at {heights[row] - body.floor:.3f} m")
    # Up to SOLE_FLAT the side stands upright over the furthest the foot reaches anywhere below it: the toes, which rest
    # on the floor, reach further ahead low down than at SOLE_FLAT.
    radii[:flat + 1] = radii[1:flat + 1].max(axis=0)
    toe = bearings[int(np.argmax(radii[flat] * np.cos(bearings)))]
    radii = rolled(radii, heights, SHOE_ROUND) + TOE_ROOM * np.maximum(np.cos(bearings - toe), 0.0) ** 4
    frame = Frame(carrier=outline.Table(heights=heights, radii=radii), centre=centre, floor=body.floor)
    top = body.floor + SHOE_TOP[0] + (SHOE_TOP[1] - SHOE_TOP[0]) * 0.5 * (1.0 - np.cos(bearings - toe))
    edge_top = np.full(columns, body.floor + SOLE)
    # How far down each column the instep's level lies from the opening, by the measure its rows are laid at.
    instep = rows_down(frame, bearings, heights[0], body.floor + INSTEP[0], top, 0.0, 2, 1.0).down[1]
    upper = rows_down(frame, bearings, heights[0], body.floor + SOLE, top, 0.0, rows - SOLE_ROWS, 1.0,
                      split=(instep, INSTEP[1])).points(frame, 0.0)
    edge = rows_down(frame, bearings, heights[0], heights[0], edge_top, 0.0, SOLE_ROWS, 1.0).points(frame, WELT)
    side_points = np.concatenate([upper, edge])
    bottom = side_points[-1]
    across = np.linspace(1.0, 0.0, SOLE_RINGS + 1)[1:-1]
    sole = np.stack([np.column_stack([centre + share * (bottom[:, :2] - centre), bottom[:, 2]]) for share in across])
    points = np.concatenate([side_points, sole])
    material = np.full((len(points) - 1, columns), MATERIALS.index("Shoe"))
    material[rows - SOLE_ROWS - 1:] = MATERIALS.index("ShoeSole")
    piece = grid(f"shoe_{side}", points, material)
    innermost = np.arange(len(points) - 1, len(points)) * columns
    ring = innermost[0] + np.arange(columns)
    return capped(piece, ring, np.array([centre[0], centre[1], body.floor]), piece.uv[piece.corners == ring[0]][0],
                  MATERIALS.index("ShoeSole"))


# --- The sleeves (journal): rings lofted from the armhole's to the opening's, settled by Blender's cloth.
SLEEVE_RINGS, SLEEVE_AROUND = 56, 64
SLEEVE_LEAD = 0.020         # how far the centre line leaves the armhole and meets the opening along their normals
# The opening, the sleeve's widest part, which it widens to all the way from the shoulder: from its outer corner, high
# by the back of the wrist, down, in and back to its inner corner, the bag's lowest, each (out to the side, y, height
# above the floor). The three-view's openings run from 0.34 m out at 0.88 to 0.92 m down to 0.19 to 0.22 m out at 0.70
# to 0.755 m, and the side view's from the hand down to behind it (journal 96): 0.162 to 0.167 m across from the front,
# 0.172 to 0.190 m from behind and 0.271 m from her left. Hers hang narrower from the front: the cloth lays the
# opening's outer end on her wrist, 0.318 m out, and its inner end can hang no further in than the flank of the skirt
# and the sheer, 0.199 m out beside her hip at this height and 0.165 m out 8 cm behind the axis. So the opening is cut
# near where the cloth hangs it: its outer corner 1.7 cm outside where it comes to lie, and its inner corner 11.2 cm
# behind the axis, where the flank has fallen away. The cloth hangs an opening narrower from her side than it is cut,
# by 2.1 cm at the middle of thirty sleeves: cut 0.294 m across from her side this one hangs 0.274 m, the three-view's
# 0.271 m. Cut where it hangs, 0.3175 and 0.167 m out, its side by the hand lay 18 mm inside the sheer. The cloth does
# not come to rest: cut for the three-view's outer corner, 0.350 m out, the sleeve fell 3.5 cm onto her arm and its bag
# swung on, and over 240 frames such openings moved between 0.116 and 0.158 m across from the front and 0.227 and
# 0.291 m from her side; at the stage's 80th frame seventeen such cuts hung 0.124 to 0.156 m across, as their corners
# or their turn fell. Cut near where they hang, six openings hung 0.114 to 0.163 m across at that frame, and this one
# 0.143 and 0.163 m, the nearest of them to the three-view; run on to 240 frames it moved between 0.130 and 0.176 m
# across, and from her side the left one closed to 0.204 m (journal 141). Its inner corner 0.225 m out and 0.070 m
# back, over the wider hem, the opening hung 0.133 and 0.118 m across by 0.220 and 0.240 m. At 0.210 m out and 0.720 m
# high, over the wider hem, the inner corner lay against the sheer's folds, and the right sleeve's cloth had not
# settled.
OPENING = ((0.335, -0.172, 0.922), (0.178, 0.112, 0.736))
# How far the opening reaches across from its long way at its outer corner and at its inner one: ahead and in, where the
# hand comes out, and behind and out, where the sleeve's back falls flat, so that seen from behind its rim runs straight
# from corner to corner and the bag does not swell out past it. By the hand it narrows to its inner corner, where it
# hangs along the skirt's flank: reaching 0.050 m there, cut 0.200 m out, it lay 13 mm inside the sheer by her hip
# (journal 141).
OPENING_HAND = (0.110, 0.015)
OPENING_FLAT = (0.025, 0.035)
# From the shoulder the sleeve heads for the corners its opening was first cut to, and turns to ``OPENING``'s ring by
# ring from SLEEVE_TURN of its length to its end: the cap is laid over her shoulder and upper arm from the sleeve as
# lofted (``laid_over``), and lofted straight for the wider opening its rings lay 2 to 3 mm further in and back there,
# on her skin at the front of her armpit, where laid they folded a face of each sleeve over, pinned in the cap, a dent
# on each shoulder; of 24 wider openings laid on her so, 22 folded a face of one sleeve or of both, at one place or
# another round the front of her armpit (journal 141). The cap ends CAP_END along the sleeve, at its 26th ring of 56.
SLEEVE_HEADING = ((0.350, -0.170, 0.920), (0.225, 0.070, 0.735))
SLEEVE_TURN = 0.5
# The cap: the part of each ring whose reach from the centre line points up, from none at the height share CAP_UP[0] of
# the reach to all of it at CAP_UP[1], lies CAP_CLEAR off the shoulder and the upper arm as far as CAP_FULL along the
# line and less and less up to CAP_END, the robe carried over the upper arm as a dropped shoulder: lofted over it, the
# cloth fell onto the arm and gathered into ridges by the pinned root (journal 96).
CAP_UP = (-0.5, 0.6)
CAP_FULL, CAP_END = 0.10, 0.20
CAP_CLEAR = 0.005
# As near the root as ROOT_HOLD every point of a ring whose reach points level or up (from none at the height share
# HOLD_UP[0] to all at HOLD_UP[1]) lies as far off the figure as its root's point does, and from there to ROOT_BLEND
# they rise or sink to the cap's clearance: the sleeve leaves the robe lying on it. Held all round, the points under the
# arm, each moved its own way out of the armpit, folded 34 of each sleeve's faces over, against 9 (journal 96).
HOLD_UP = (-0.3, 0.1)
ROOT_HOLD, ROOT_BLEND = 0.015, 0.050
PIN_FULL, PIN_NONE = 0.012, 0.045       # pinned whole over this much of the root along the centre line, and none past that
CAP_PIN_FULL, CAP_PIN_NONE = 0.100, 0.160   # and the cap so, by its share, over the shoulder and the upper arm
# A point of the cap lofted inside the figure is brought out of it before it is laid, in steps each as long as it lies
# inside, which reach no part of the surface, and SURFACE_PAST more, at most SURFACING of them: out from its nearest
# point as deep as SURFACE_DEEP[0], and turning from there to straight away from the upper arm's bone (``away_from``)
# by SURFACE_DEEP[1], where its nearest point is no guide. Moved out from its nearest point from 25 to 27 mm inside the upper arm, under the
# cap's top, each went its own way and three of each sleeve's faces there folded over, pinned where the cloth could not
# undo them; brought out along its spoke from the sleeve's centre line, by the front of the armpit, where the spokes run
# nearly along the skin, points slid up to 20 mm across it and folded five faces of their own (journal 96).
SURFACING, SURFACE_PAST = 32, 0.0005
SURFACE_DEEP = (0.010, 0.020)
# Laid, no point but the root's lies less than SLEEVE_OVER outside a layer along its level ray (``over_layers``): one
# that does is moved out along it to that, so that the cloth starts with none inside what it hangs against. Held off
# the figure, points by the root lay up to 1.04 mm inside the robe and the bag's 0.96 mm inside the sheer (journal 96).
# One that would move further than SLEEVE_PUSH has been laid wrong, and is refused.
SLEEVE_PUSH = 0.005


def rotated(vectors, axis_, angle):
    """``vectors`` ``(..., 3)`` turned by ``angle`` about the unit ``axis_``."""
    return (vectors * math.cos(angle) + np.cross(axis_, vectors) * math.sin(angle)
            + np.outer(vectors @ axis_, axis_).reshape(vectors.shape) * (1.0 - math.cos(angle)))


def armhole_ring(frame, hole, offset):
    """The ring round ``hole`` on the carrier ``offset`` out along its meridian normals: ``SLEEVE_AROUND`` points, the
    first at the lower end of its long axis, under the arm, and going round by the back, so that the quarter after the
    top lies ahead."""
    turn = math.pi + 2.0 * math.pi * np.arange(SLEEVE_AROUND) / SLEEVE_AROUND
    bearings, along = hole.to_carrier(-hole.wide * np.sin(turn), hole.tall * np.cos(turn))
    fine = np.linspace(frame.floor + BAND[0], frame.carrier.heights[-1], 2000)
    profile = np.broadcast_to(fine, (SLEEVE_AROUND, len(fine)))
    radius, normal = meridian(frame.carrier, bearings, profile)
    distance = lengths(profile, radius)
    # Past either end of where the carrier is sampled the ring would be read off its first or last sample.
    reaches = f"The armhole at {math.degrees(hole.bearing):.0f} degrees reaches"
    short = float((along - distance[:, -1]).max())
    require(short < 0.0, f"{reaches} {1000.0 * short:.1f} mm past the carrier's top")
    require(float(along.min()) >= 0.0, f"{reaches} {-1000.0 * float(along.min()):.1f} mm below the band's bottom")
    z = np.array([np.interp(along[k], distance[k], fine) for k in range(SLEEVE_AROUND)])
    picked = [np.interp(z[k], fine, values[k]) for values in (radius, normal[..., 0], normal[..., 1]) for k in range(SLEEVE_AROUND)]
    radius, up, out = np.array(picked).reshape(3, SLEEVE_AROUND)
    size = np.hypot(up, out)
    return place(frame.centre, bearings, radius + offset * out / size, z + offset * up / size)


@dataclass(frozen=True, eq=False)
class Sleeve:
    """A sleeve as it is lofted, before the cloth settles it: the piece, and the weight that pins each of its points."""
    piece: Piece
    pins: np.ndarray


def opening_reach(cosine):
    """How far the opening reaches across from its long way, by the hand and by its flat back, where the cosine of the
    turn round it is ``cosine``: from the outer corner's (``OPENING_HAND[0]``, ``OPENING_FLAT[0]``) at 1 to the inner
    one's at -1."""
    outer, inner = 0.5 * (1.0 + cosine), 0.5 * (1.0 - cosine)
    return OPENING_HAND[0] * outer + OPENING_HAND[1] * inner, OPENING_FLAT[0] * outer + OPENING_FLAT[1] * inner


@dataclass(frozen=True, eq=False)
class Opening:
    """The left sleeve's opening (``opening``): ``SLEEVE_AROUND`` ``points`` round it, the first at its inner corner,
    the bag's lowest, going round by its flat back, so that the quarter after its outer corner lies ahead and in, by the
    hand; its ``middle``; the unit way ``down`` its long way, from the outer corner to the inner one, ``half`` as long;
    and the unit level way ``back`` across it, towards its flat back."""
    points: np.ndarray
    middle: np.ndarray
    down: np.ndarray
    back: np.ndarray
    half: float

    @property
    def normal(self):
        """The unit normal out of the sleeve through the opening, which points down, as ``back`` is level."""
        return np.cross(self.down, self.back)

    def holds(self, point):
        """Whether ``point`` lies inside the sleeve behind the opening and, seen along its normal, inside its rim: where
        the wrist lies when the hand comes out of it."""
        offset = np.asarray(point, dtype=np.float64) - self.middle
        cosine = -float(offset @ self.down) / self.half
        if float(offset @ self.normal) >= 0.0 or abs(cosine) >= 1.0:
            return False
        hand, flat = opening_reach(cosine)
        across, width = float(offset @ self.back), math.sqrt(1.0 - cosine ** 2)
        return -hand * width < across < flat * width


def opening(frame):
    """The left sleeve's opening (``cut``) from ``OPENING``'s outer corner down to its inner one."""
    return cut(frame, OPENING)


def heading(frame):
    """The opening the left sleeve heads for from the shoulder (``cut``), between ``SLEEVE_HEADING``'s corners."""
    return cut(frame, SLEEVE_HEADING)


def cut(frame, corners):
    """An opening of the left sleeve (``Opening``): from the outer of ``corners`` down to the inner one, each (out to
    the side, y, height above the floor), reaching across from that long way as ``opening_reach`` says, by the hand
    ahead and in, and by its flat back behind and out."""
    outer, inner = (np.array([x, y, frame.floor + height]) for x, y, height in corners)
    half = 0.5 * float(np.linalg.norm(inner - outer))
    down = (inner - outer) / (2.0 * half)
    back = np.cross(down, np.array([0.0, 0.0, 1.0]))
    back /= np.linalg.norm(back)
    middle = 0.5 * (outer + inner)
    turn = math.pi + 2.0 * math.pi * np.arange(SLEEVE_AROUND) / SLEEVE_AROUND
    hand, flat = opening_reach(np.cos(turn))
    across = np.where(np.sin(turn) > 0.0, hand, flat) * np.sin(turn)
    return Opening(points=middle - np.outer(half * np.cos(turn), down) - np.outer(across, back), middle=middle, down=down,
                   back=back, half=half)


def lofted(ring, shape, side):
    """The left sleeve's rings, ``(SLEEVE_RINGS, SLEEVE_AROUND, 3)``, from the armhole's ``ring`` to the opening
    ``shape``'s points: round a centre line that leaves the ring and meets the opening along their normals, each ring
    turned and blended from the one's shape to the other's, so that the sleeve widens from its root to its opening.
    ``side`` names the sleeve in refusals."""
    root = ring.mean(axis=0)
    normal_a = np.linalg.svd(ring - root)[2][2]
    normal_a = normal_a if normal_a[0] > 0.0 else -normal_a
    normal_c = shape.normal
    require(float(normal_c @ (shape.middle - root)) > 0.0, f"The {side} sleeve's opening faces back up towards its armhole")
    hinge = np.cross(normal_a, normal_c)
    require(np.linalg.norm(hinge) > 1e-6, f"The {side} armhole and opening face the same way")
    angle = math.atan2(float(np.linalg.norm(hinge)), float(normal_a @ normal_c))
    hinge /= np.linalg.norm(hinge)
    share = np.linspace(0.0, 1.0, SLEEVE_RINGS)
    blend = smoothstep(share, 0.0, 1.0)
    ease = np.stack([(1.0 - share) ** 3, 3.0 * (1.0 - share) ** 2 * share, 3.0 * (1.0 - share) * share ** 2, share ** 3], axis=1)
    middle = shape.middle
    line = ease @ np.stack([root, root + SLEEVE_LEAD * normal_a, middle - SLEEVE_LEAD * normal_c, middle])
    rings = np.empty((SLEEVE_RINGS, SLEEVE_AROUND, 3))
    for k in range(SLEEVE_RINGS):
        rings[k] = line[k] + ((1.0 - blend[k]) * rotated(ring - root, hinge, blend[k] * angle)
                              + blend[k] * rotated(shape.points - middle, hinge, -(1.0 - blend[k]) * angle))
    rings[0], rings[-1] = ring, shape.points
    return rings


def turned(ring, first, shape, side):
    """The left sleeve's rings from the armhole's ``ring`` to the opening ``shape``'s points, lofted for the opening
    ``first`` (``lofted``) over ``SLEEVE_TURN`` of their number and from there turning smoothly, ring by ring, to those
    lofted for ``shape``, which the last of them is. ``side`` names the sleeve in refusals."""
    weight = smoothstep(np.linspace(0.0, 1.0, SLEEVE_RINGS), SLEEVE_TURN, 1.0)[:, None, None]
    return (1.0 - weight) * lofted(ring, first, side) + weight * lofted(ring, shape, side)


def surfaced(points, ways, body):
    """``points`` ``(n, 3)``, inside the figure ``body``, brought out along their unit ``ways`` to just outside it: each
    step goes as far as a point lies inside, which reaches no part of the surface, and ``SURFACE_PAST`` further."""
    _, gap = body_depth(points, body)
    for _ in range(SURFACING):
        inside = gap < 0.0
        if not inside.any():
            break
        points = points + ways * np.where(inside, SURFACE_PAST - gap, 0.0)[:, None]
        _, gap = body_depth(points, body)
    require(bool(np.all(gap >= 0.0)), f"{int((gap < 0.0).sum())} of a sleeve's points lofted inside the figure lie inside it still "
                                      f"after {SURFACING} steps out along their ways")
    return points


def away_from(points, bone):
    """The unit ways straight away from the segment ``bone``, a pair of points, from its nearest point to each of
    ``points`` ``(n, 3)``."""
    start, end = (np.asarray(point, dtype=np.float64) for point in bone)
    along = end - start
    share = np.clip((points - start) @ along / float(along @ along), 0.0, 1.0)
    ways = points - (start + share[:, None] * along)
    size = np.linalg.norm(ways, axis=1)
    require(bool(np.all(size > 0.0)), "A sleeve's point lies on the upper arm's bone, which gives it no way away from it")
    return ways / size[:, None]


def laid_over(rings, body, frame, layers, bone):
    """``rings`` ``(R, A, 3)`` as lofted, their cap laid over the shoulder and the upper arm of the figure ``body``, and
    the weight that pins each of their points ``(R, A)``. Each point moves out or in from its nearest point of the figure,
    to lie off it: as far as its root's point does near the root, rising or sinking to ``CAP_CLEAR`` by ``ROOT_BLEND``,
    by the hold's share of it (``ROOT_HOLD``, ``HOLD_UP``); in the cap by the cap's share of it (``CAP_UP``) along it
    (``CAP_FULL``); and any point of the cap's length that lies nearer than that is pushed out to it, one lofted deep
    inside the figure first brought out of it, from deep inside it straight away from the upper arm's ``bone``, its
    shoulder and elbow joints (``SURFACE_DEEP``, ``away_from``, ``surfaced``). Then no point lies less than ``SLEEVE_OVER`` outside
    any of the pieces ``layers``, by name, along its level ray from the axis of ``frame`` (``SLEEVE_PUSH``). The root
    ring stays on the armhole. The root is pinned all round and the cap by its share (``PIN_FULL``, ``CAP_PIN_FULL``)."""
    line = rings.mean(axis=1)
    distance = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    reach = rings - line[:, None, :]
    spoke = reach / np.linalg.norm(reach, axis=2, keepdims=True)
    up = spoke[..., 2]
    share = smoothstep(up, CAP_UP[0], CAP_UP[1])
    along = 1.0 - smoothstep(distance, CAP_FULL, CAP_END)
    rise = smoothstep(distance, ROOT_HOLD, ROOT_BLEND)[:, None]
    weight = np.maximum(along[:, None] * share, (1.0 - rise) * smoothstep(up, HOLD_UP[0], HOLD_UP[1]))
    found, gap = body_depth(rings.reshape(-1, 3), body)
    found, gap = found.reshape(rings.shape), gap.reshape(rings.shape[:2])
    target = (1.0 - rise) * gap[0][None, :] + rise * CAP_CLEAR
    moves = (along[:, None] > 0.0) & ((weight > 0.0) | (gap < target))
    moves[0] = False
    inside = moves & (gap < 0.0)
    # (point - nearest) / signed gap is the unit way out of the figure, from inside it too.
    out = (rings[inside] - found[inside]) / gap[inside][:, None]
    deep = smoothstep(-gap[inside], SURFACE_DEEP[0], SURFACE_DEEP[1])[:, None]
    ways = (1.0 - deep) * out + deep * away_from(rings[inside], bone)
    rings = rings.copy()
    rings[inside] = surfaced(rings[inside], ways / np.linalg.norm(ways, axis=1, keepdims=True), body)
    found, gap = body_depth(rings.reshape(-1, 3), body)
    found, gap = found.reshape(rings.shape), gap.reshape(rings.shape[:2])
    require(bool(np.all(gap[moves] != 0.0)), "A sleeve's point lies on the figure's skin, which gives it no way out from it")
    laid = np.where(gap > target, target + (gap - target) * (1.0 - weight), target)
    # (point - nearest) / signed gap is the unit way out of the figure.
    out = (rings - found) / np.where(moves, gap, 1.0)[..., None]
    placed = np.where(moves[..., None], found + out * laid[..., None], rings)
    clear = over_layers(placed[1:].reshape(-1, 3), layers, frame, tuple(layers)).reshape(len(rings) - 1, rings.shape[1])
    push = np.where(clear < SLEEVE_OVER, SLEEVE_OVER - clear, 0.0)
    deepest, most = _mm(push.max() - SLEEVE_OVER), _mm(SLEEVE_PUSH)
    require(float(push.max()) <= SLEEVE_PUSH,
            f"A sleeve's point laid {deepest} mm inside a layer would move further than {most} mm out of it")
    level = placed[1:, :, :2] - frame.centre
    placed[1:, :, :2] += level / np.linalg.norm(level, axis=2, keepdims=True) * push[..., None]
    pins = np.maximum((1.0 - smoothstep(distance, PIN_FULL, PIN_NONE))[:, None],
                      (1.0 - smoothstep(distance, CAP_PIN_FULL, CAP_PIN_NONE))[:, None] * share)
    return placed, pins


def sleeve(frame, ring, body, side, layers):
    """The sleeve of ``side`` lofted from the armhole's ``ring`` to its opening (``opening``, ``lofted``), which must
    hold the wrist of the figure ``body`` for the hand to come out of it, its cap laid over her shoulder and upper arm
    and the whole clear of the pieces ``layers``, by name (``laid_over``): the right one is lofted as the left one is,
    on the mirrored ring, mirrored back, and laid on her right arm."""
    sign = 1.0 if side == "L" else -1.0
    mirror = np.array([sign, 1.0, 1.0])
    shape = opening(frame)
    require(shape.holds(np.asarray(body.joints[side][2]) * mirror),
            f"The {side} wrist lies outside the sleeve's opening, which would not let the hand out")
    rings, pins = laid_over(turned(ring * mirror, heading(frame), shape, side) * mirror, body, frame, layers, body.joints[side][:2])
    piece = grid(f"sleeve_{side}", rings, MATERIALS.index("Robe"))
    # Seen from outside, a ring of the left sleeve runs clockwise, so its faces are turned in; mirroring turns the right's.
    if sign > 0.0:
        piece = flipped(piece)
    return Sleeve(piece=piece, pins=pins.reshape(-1))


# --- The ribbon's bow and tails, and where the pendant hangs: x and height above the floor, read from the front view.
KNOT = (-0.050, 0.5 * (RIBBON[0] + RIBBON[1]))      # the knot, at the wearer's right front
# The knot, the ribbon wound round the bow's bundle: its half-height, half-depth and width; across its middle it swells
# out by KNOT_SWELL of them, a barrel and not a flat band. The front view's knot stands some 2 cm square (journal 96).
KNOT_SIZE = (0.0100, 0.0090, 0.024)
KNOT_SWELL = 0.25
KNOT_STAND = 0.0045         # how far its inside stands off the ribbon, over the tails' tops under it
# Each loop's way along the band (-1 towards her right) and the tilt of its root, degrees up from level (less than
# nothing tilts it down); from there it bends LOOP_DROOP further down to its tip. The front view's loops reach some
# 6 cm from the knot's middle, the line to her right one's tip falling some 30 degrees and to her left one's some 15
# (journal 96).
LOOPS = ((-1.0, -15.0), (1.0, 0.0))
LOOP_DROOP = 30.0
# Each loop's length, half-depth and width: the ribbon's own width.
LOOP_SIZE = (0.058, 0.013, RIBBON[1] - RIBBON[0])
LOOP_CUP = 0.30             # a loop's ribbon bows out across its width by this share of half of it, puffed out
LOOP_PINCH = 0.55           # and is gathered to this share of its width where it leaves the knot,
LOOP_GATHER = 0.35          # opening out to all of it over this share of the way to the tip
LOOP_TWIST = 12.0           # degrees a loop turns about its length out to its tip, which shows its inside
# The middle of a loop's depth stands this far off the knot's spot on the ribbon, over the tails, so that its inside
# lies as far off the ribbon as the knot's; where the loop is puffed out (LOOP_CUP) the middle of its inner strand
# bows in towards the ribbon, to 2.1 mm off it, the nearest the bow comes (s60_outfit's ribbon under bow).
LOOP_STAND = KNOT_STAND + LOOP_SIZE[1]
LOOP_GRID = 64              # points round a loop or the knot
BOW_ACROSS = 7              # points across the ribbon of the knot and of each loop


@dataclass(frozen=True)
class Tail:
    """One of the bow's tails, as the front view shows it (journal 96). Below the bow it hangs along a line from where
    that line, run up to the knot's height, lies on the ribbon ``top`` to the side of the knot's middle (towards the
    wearer's left) to its end's middle, ``x`` to the side and ``height`` above the floor. Over ``TAIL_TURN`` below the
    knot it turns about its length by ``twist`` degrees, which it keeps down to its end, the edge on the wearer's left
    lifted for a positive twist; its end is cut at ``cut`` degrees, the corner on her right the lower for a positive
    cut."""
    top: float
    x: float
    height: float
    twist: float
    cut: float


# The front view's three tails leave the bow apart, the one nearest the middle from under the knot and the other two
# from under her right loop, and do not cross; the outermost hangs turned well over, a narrow strip to its end, which
# the side view shows face on down the skirt's front.
TAILS = (Tail(top=0.020, x=-0.074, height=0.547, twist=15.0, cut=35.0),
         Tail(top=-0.018, x=-0.155, height=0.527, twist=-20.0, cut=20.0),
         Tail(top=-0.040, x=-0.205, height=0.450, twist=60.0, cut=-35.0))
TAIL_WIDTH = LOOP_SIZE[2]   # the ribbon's own width
TAIL_ACROSS = 7             # points across a tail, each laid on what it hangs over at its own bearing
TAIL_FAN = 0.030            # the tails gather into the knot's middle over this drop below it, under the bow
TAIL_TURN = 0.120           # and turn about their lengths over this drop below it
TAIL_CLEAR = 0.002          # how far a tail hangs off what it hangs over
TAIL_ROWS = 96
PENDANT = (0.056, RIBBON[0])    # the pendant hangs from the ribbon's lower edge at the wearer's left front
TANGENT_STEP = 1e-5         # radians either side of a bearing over which a level curve's tangent is taken


def level_tangent(radius, bearings, centre, z):
    """The unit level tangents, towards the wearer's left (bearings growing), and the unit outward normals ``(n, 3)``
    at ``bearings`` ``(n,)`` of the level curves at ``z`` that lie ``radius(bearings)`` from the axis through ``centre``:
    a body is no circle about its axis, so these are not the circle's."""
    tangent = (place(centre, bearings + TANGENT_STEP, radius(bearings + TANGENT_STEP), z)
               - place(centre, bearings - TANGENT_STEP, radius(bearings - TANGENT_STEP), z))
    tangent[:, 2] = 0.0
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    return tangent, np.stack([tangent[:, 1], -tangent[:, 0], np.zeros(len(tangent))], axis=1)


def ribbon_spot(frame, x, height):
    """The point of the ribbon's surface ``x`` to the side at ``height`` above the floor, and its level tangent and
    outward normal there."""
    bearing = frame.bearing(x, height, RIBBON_OFFSET)
    z = frame.floor + height

    def surface(bearings):
        return frame.carrier.radius(bearings, z) + RIBBON_OFFSET

    tangent, normal = level_tangent(surface, np.array([bearing]), frame.centre, z)
    return place(frame.centre, bearing, float(surface(bearing)), z), tangent[0], normal[0]


def bow(frame):
    """The bow: the knot, the ribbon wound round the bundle at ``KNOT`` and swollen across its middle
    (``KNOT_SWELL``), and two loops (``LOOPS``), each a ribbon run out from the knot and back along a line that droops
    as it goes (``LOOP_DROOP``), puffed out across its width (``LOOP_CUP``), gathered where it leaves the knot
    (``LOOP_PINCH``) and turned a little about its length (``LOOP_TWIST``). Rows run across the ribbon, from the
    wearer's right edge to her left one, and columns round."""
    spot, along, out = ribbon_spot(frame, *KNOT)
    up = np.array([0.0, 0.0, 1.0])
    turn = 2.0 * math.pi * np.arange(LOOP_GRID) / LOOP_GRID
    across = np.linspace(-1.0, 1.0, BOW_ACROSS)
    swell = 1.0 - across ** 2
    tall, deep, wide = KNOT_SIZE
    section = np.outer(tall * np.cos(turn), up) - np.outer(deep * np.sin(turn), out)
    # Each row swells about a middle stood off by its own depth, so that its inside lies KNOT_STAND off the ribbon: about
    # one middle, the swollen rows came 2.25 mm nearer the tails' tops under them (journal 96).
    grown = (1.0 + KNOT_SWELL * swell)[:, None, None]
    knot = spot + (grown * deep + KNOT_STAND) * out + grown * section[None, :, :] + (0.5 * wide * across)[:, None, None] * along
    pieces = [grid("knot", knot, MATERIALS.index("Ribbon"))]
    length, depth, width = LOOP_SIZE
    share = 0.5 * (1.0 - np.cos(turn))
    fine = np.linspace(0.0, 1.0, 401)
    for way, tilt in LOOPS:
        angle = np.radians(tilt - LOOP_DROOP * fine)
        heading_ = way * np.cos(angle)[:, None] * along + np.sin(angle)[:, None] * up
        # The line out to the tip, its heading turning down as it goes: the heading's running mean, times the length.
        spine = length * np.concatenate([np.zeros((1, 3)), np.cumsum(0.5 * (heading_[1:] + heading_[:-1]), axis=0) / (len(fine) - 1)])
        line = spot + LOOP_STAND * out + np.stack([np.interp(share, fine, spine[:, k]) for k in range(3)], axis=1)
        line += np.outer(depth * np.sin(turn), out)
        tangent = np.stack([np.interp(share, fine, heading_[:, k]) for k in range(3)], axis=1)
        tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
        side = np.cross(tangent, out)
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        twist = np.radians(LOOP_TWIST) * share
        side = side * np.cos(twist)[:, None] + np.cross(tangent, side) * np.sin(twist)[:, None]
        # Puffed out from the loop's middle, half way to its tip, wherever the ribbon goes round.
        middle = spot + LOOP_STAND * out + np.array([np.interp(0.5, fine, spine[:, k]) for k in range(3)])
        puff = line - middle
        puff /= np.linalg.norm(puff, axis=1, keepdims=True)
        half = 0.5 * width * (LOOP_PINCH + (1.0 - LOOP_PINCH) * smoothstep(share, 0.0, LOOP_GATHER))
        points = (line[None, :, :] + (across[:, None] * half[None, :])[..., None] * side[None, :, :]
                  + (LOOP_CUP * swell[:, None] * half[None, :])[..., None] * puff[None, :, :])
        pieces.append(grid("loop", points, MATERIALS.index("Ribbon")))
    return joined("bow", pieces)


def envelope(frame, bearings, z):
    """How far out the outermost layer under a tail reaches at ``bearings`` and ``z`` (each ``(n,)``): the ribbon or
    the band over the band's height, and the sheer's crests below it."""
    result = np.empty(len(z))
    high = z >= frame.floor + BAND[0]
    ribbon_ = (z >= frame.floor + RIBBON[0]) & (z <= frame.floor + RIBBON[1])
    result[high] = frame.carrier.radius(bearings[high], z[high]) + np.where(ribbon_[high], RIBBON_OFFSET, BAND_INNER + BAND_THICKNESS)
    low = ~high
    if low.any():
        # One row of points, each at a bearing of its own; the sheer's crests stand twice their reach out of its hollows.
        heights = z[low][None, :]
        _, reach = pleats(frame, SHEER, bearings[low], heights)
        result[low] = (sheer_under(frame, bearings[low], heights) + 2.0 * reach)[0]
    return result


def tails(frame, under):
    """The bow's three tails (``TAILS``): strips ``TAIL_WIDTH`` wide from under the knot down over the band and the
    sheer, ``TAIL_ACROSS`` points across, each ``TAIL_CLEAR`` off the outermost layer under it at its own bearing
    (``envelope``), so that a tail lies on the sheer's folds across it: on that layer as far down as the bow reaches
    (``under``, z) and hung straight down across its dips below that. Each leaves the knot's middle and fans out to
    its own line over ``TAIL_FAN`` below it and turns about its length over ``TAIL_TURN``, its lifted edge as far off
    as the turn raises it and the strip narrowed round as much; its end is cut at its own angle, each column running
    down to its own end's height, so that no row folds back over the one above it. Rows run down a tail and columns
    across it, from the wearer's right edge."""
    spot, _, _ = ribbon_spot(frame, *KNOT)
    start = frame.bearing(KNOT[0], KNOT[1], RIBBON_OFFSET)
    across = np.linspace(-1.0, 1.0, TAIL_ACROSS)
    share = np.linspace(0.0, 1.0, TAIL_ROWS)
    made = []
    for number, tail in enumerate(TAILS):
        low = np.array([frame.floor + tail.height])
        end = side_bearing(lambda bearing: float(envelope(frame, np.array([bearing]), low)[0]) + TAIL_CLEAR, tail.x,
                           f"The sheer at {tail.height:.3f} m")
        ends = frame.floor + tail.height + across * 0.5 * TAIL_WIDTH * math.tan(math.radians(tail.cut))
        heights = spot[2] + share[:, None] * (ends[None, :] - spot[2])
        z = heights[:, TAIL_ACROSS // 2]
        free = np.flatnonzero(z < under)
        require(len(free) >= 2, f"The tail {number} ends under the bow")
        top = max(int(free[0]) - 1, 0)
        first = frame.bearing(KNOT[0] + tail.top, KNOT[1], RIBBON_OFFSET)
        middle = start + smoothstep(spot[2] - z, 0.0, TAIL_FAN) * (first + share * (end - first) - start)
        angle = math.radians(tail.twist) * smoothstep(spot[2] - z, 0.0, TAIL_TURN)
        reach = envelope(frame, middle, z) + TAIL_CLEAR
        bearings = middle[:, None] + (0.5 * TAIL_WIDTH * np.cos(angle) / reach)[:, None] * across[None, :]
        radius = envelope(frame, bearings.reshape(-1), heights.reshape(-1)).reshape(bearings.shape) + TAIL_CLEAR
        for column in range(TAIL_ACROSS):
            hung = top + outline.upper_hull(share[top:], radius[top:, column])
            radius[top:, column] = np.interp(share[top:], share[hung], radius[hung, column])
        lift = (1.0 + across[None, :] * np.sign(angle)[:, None]) * (0.5 * TAIL_WIDTH * np.abs(np.sin(angle)))[:, None]
        points = place(frame.centre, bearings, radius + lift, heights)
        made.append(grid(f"tail_{number}", points, MATERIALS.index("Ribbon"), closed_columns=False))
    return joined("tails", made)


def pendant_socket(frame):
    """Where the pendant hangs (``socket_pendant_L``), as a 4x4 matrix: on the ribbon's lower edge at ``PENDANT``,
    2 mm out from it, its x along the band towards the wearer's left, its y into the band, its z up. The pendant, which
    another stage makes, hangs from its origin."""
    spot, along, out = ribbon_spot(frame, *PENDANT)
    matrix = np.eye(4)
    matrix[:3, 0], matrix[:3, 1], matrix[:3, 3] = along, -out, spot + 0.002 * out
    return matrix


@dataclass(frozen=True, eq=False)
class Dressed:
    """Everything made before the cloth settles the sleeves: the ``frame`` the pieces are laid in; ``measured``, the
    body's outline and what shows that its arms were left out; ``laid``, the shirt and the robe as drawn and where on
    the carrier each of their points lies; ``pieces``, every piece but the sleeves, by name, as drawn (``DRAWN``);
    ``fitted``, the layers (``LAYERS``) by name as fitted (``FITTED``), which the sleeves are lofted over, the cloth
    hangs them against and the hair is grown over; ``sleeves``, by side, as lofted; and ``socket``, where the pendant
    hangs."""
    frame: Frame
    measured: outline.Without
    laid: dict
    pieces: dict
    fitted: dict
    sleeves: dict
    socket: np.ndarray


def levels(low, high, step):
    """Heights from ``low`` up to ``high`` at even steps ``step``, both ends included where the steps meet them."""
    return low + step * np.arange(int(math.floor((high - low) / step + 1e-9)) + 1)


def pieces_at(frame, body, holes, resolution):
    """The garments cut at ``resolution``, laid in ``frame`` on ``body``: the shirt and the robe, with the armholes
    ``holes`` cut out of them, the skirts, the band and the ribbon. Returns the shirt and the robe as laid (``upper``),
    and every piece by name."""
    cutouts = holes.values()
    laid = {"shirt": upper("shirt", frame, SHIRT_COLLAR, SHIRT_TUCK, SHIRT_OFFSET, resolution.shirt, cutouts, ("Shirt", "ShirtBand")),
            "robe": upper("robe", frame, ROBE_COLLAR, ROBE_TUCK, ROBE_OFFSET, resolution.robe, cutouts, ("Robe", "RobeBand"))}
    pieces = {name: made.piece for name, made in laid.items()}
    for piece in (*skirts(frame, resolution), band(frame, resolution), ribbon(frame, resolution)):
        pieces[piece.name] = piece
    return laid, pieces


def dress(body):
    """Every garment on ``body`` as drawn (``DRAWN``), and the layers as fitted (``FITTED``), over which the sleeves are
    lofted. The bow and its tails are cut alike whatever the resolution, so they are made once for both; the shoes lie
    under no layer, and are made only as drawn."""
    heights = levels(body.floor + BODY_FROM, body.chin + ABOVE_CHIN, ROW)
    axis_y = axis(body, heights)
    measured = outline.without(body.points, body.triangles, body.left_out, heights, COLUMNS, axis_y)
    centre = np.array([0.0, axis_y])
    frame = Frame(carrier=over_legs(carrier(measured.outline, body.floor), body, centre), centre=centre, floor=body.floor)
    holes = armholes()
    tied = bow(frame)
    hanging = {piece.name: piece for piece in (tied, tails(frame, float(tied.points[:, 2].min())))}
    fitted = {**pieces_at(frame, body, holes, FITTED)[1], **hanging}
    laid, pieces = pieces_at(frame, body, holes, DRAWN)
    pieces.update(hanging)
    pieces.update((piece.name, piece) for piece in (shoe(body, "L", DRAWN), shoe(body, "R", DRAWN)))
    sleeves = {side: sleeve(frame, armhole_ring(frame, holes[side], ROBE_OFFSET + SLEEVE_OVER), body, side, fitted) for side in ("L", "R")}
    return Dressed(frame=frame, measured=measured, laid=laid, pieces=pieces, fitted=fitted, sleeves=sleeves,
                   socket=pendant_socket(frame))


# --- The finished outfit: the sleeves as the cloth settled them, and what the hair rests on.
PIECES = ("shirt", "robe", "skirt", "sheer", "band", "ribbon", "bow", "tails", "sleeve_L", "sleeve_R", "shoe_L", "shoe_R")
SLEEVES = ("sleeve_L", "sleeve_R")
SOCKET = "socket_pendant_L"
PIECE_FIELDS = ("points", "corners", "starts", "uv", "material")
OUTLINE_FIELDS = ("heights", "radii", "axis_y", "segments", "offsets")
# The layers a level ray from the axis meets one after another, from the skin out: the tails hang from under the knot.
# The sleeves hang outside them all (``over_layers``). The hair rests on the layers and the sleeves (``cloth_outline``).
LAYERS = ("shirt", "robe", "skirt", "sheer", "band", "ribbon", "tails", "bow")


@dataclass(frozen=True, eq=False)
class Outfit:
    """What ``s60_outfit`` holds: every piece by name (``PIECES``), the sleeves as the cloth settled them; the weight
    that pinned each sleeve point (``pins``) and where it was lofted (``lofted``), by sleeve; where the pendant hangs
    (``socket``, a 4x4 matrix in the head's frame); and the outlines the hair is grown on (``outline.Outline``): ``body``,
    the body's own with its arms left out, and ``cloth``, that, the garments ``LAYERS`` and the sleeves together."""
    pieces: dict
    pins: dict
    lofted: dict
    socket: np.ndarray
    body: outline.Outline
    cloth: outline.Outline

    @staticmethod
    def keys():
        """The names of the arrays an outfit is held in, every one of them."""
        return ({"names", "materials", SOCKET} | {f"{name}_{field}" for name in PIECES for field in PIECE_FIELDS}
                | {f"{name}_{what}" for name in SLEEVES for what in ("pins", "lofted")}
                | {f"{which}_{field}" for which in ("body", "cloth") for field in OUTLINE_FIELDS})

    def arrays(self):
        """The outfit as the named arrays outfit.npz holds (``keys``)."""
        made = {"names": np.array(PIECES), "materials": np.array(MATERIALS), SOCKET: self.socket}
        for name in PIECES:
            made.update({f"{name}_{field}": getattr(self.pieces[name], field) for field in PIECE_FIELDS})
        for name in SLEEVES:
            made[f"{name}_pins"], made[f"{name}_lofted"] = self.pins[name], self.lofted[name]
        for which in ("body", "cloth"):
            shape = getattr(self, which)
            made.update({f"{which}_{field}": np.asarray(getattr(shape, field)) for field in OUTLINE_FIELDS})
        return made

    @staticmethod
    def of(arrays):
        """The outfit the named arrays ``arrays`` hold, which are all of ``keys`` and nothing besides."""
        expected, found = Outfit.keys(), set(arrays)
        require(found == expected, f"An outfit's arrays lack {sorted(expected - found)} and hold {sorted(found - expected)} besides")
        require([str(name) for name in arrays["names"]] == list(PIECES), f"An outfit holds the pieces {PIECES}, in that order")
        require([str(name) for name in arrays["materials"]] == list(MATERIALS), f"An outfit's materials are {MATERIALS}, in that order")
        pieces = {name: Piece(name=name, **{field: np.asarray(arrays[f"{name}_{field}"]) for field in PIECE_FIELDS}) for name in PIECES}
        pins = {name: np.asarray(arrays[f"{name}_pins"], dtype=np.float64) for name in SLEEVES}
        lofted = {name: np.asarray(arrays[f"{name}_lofted"], dtype=np.float64) for name in SLEEVES}
        for name in SLEEVES:
            count = len(pieces[name].points)
            require(pins[name].shape == (count,) and bool(np.all((pins[name] >= 0.0) & (pins[name] <= 1.0))),
                    f"{name}: a pin weight from 0 to 1 for each of its {count} points")
            require(lofted[name].shape == (count, 3) and bool(np.isfinite(lofted[name]).all()), f"{name}: a lofted point for each point")
        socket = np.asarray(arrays[SOCKET], dtype=np.float64)
        require(socket.shape == (4, 4) and bool(np.isfinite(socket).all()), f"{SOCKET} is a 4x4 matrix")
        shapes = {which: outline.Outline(heights=np.asarray(arrays[f"{which}_heights"], dtype=np.float64),
                                         radii=np.asarray(arrays[f"{which}_radii"], dtype=np.float64),
                                         axis_y=float(arrays[f"{which}_axis_y"]),
                                         segments=np.asarray(arrays[f"{which}_segments"], dtype=np.float64),
                                         offsets=np.asarray(arrays[f"{which}_offsets"], dtype=np.int64))
                  for which in ("body", "cloth")}
        return Outfit(pieces=pieces, pins=pins, lofted=lofted, socket=socket, body=shapes["body"], cloth=shapes["cloth"])


def cloth_outline(pieces, body, frame):
    """The outline the hair rests on, about the garments' axis: at the body outline's heights (``body``) and at every
    ``ROW`` below them down to ``CLOTH_FROM`` above the floor, and at ``CLOTH_COLUMNS`` bearings, the furthest of the
    body's outline, where it is measured, and of the crossings of the garments ``LAYERS`` and the sleeves, so that hair
    falling over a sleeve lies on it, not through it. Each height's radii are kept as the closed polygon they make,
    which ``outline.Outline.about`` measures again about the head's axis."""
    bearings = outline.Table.bearings(CLOTH_COLUMNS)
    below = int(round((BODY_FROM - CLOTH_FROM) / ROW))
    heights = np.concatenate([body.heights[0] - ROW * np.arange(below, 0, -1), body.heights])
    measured = outline.Table.bearings(body.radii.shape[1])
    names = LAYERS + SLEEVES
    triangles = {name: pieces[name].triangles() for name in names}
    radii = np.empty((len(heights), CLOTH_COLUMNS))
    for row, z in enumerate(heights):
        furthest = np.full(CLOTH_COLUMNS, -np.inf)
        if row >= below:
            furthest = np.interp(bearings, measured, body.radii[row - below], period=2.0 * math.pi)
        for name in names:
            found = outline.reach(outline.section(pieces[name].points, triangles[name], z), frame.centre, bearings)
            furthest = np.maximum(furthest, found.far)
        missed = int(np.isinf(furthest).sum())
        require(missed == 0, f"At {z - frame.floor:.3f} m, {missed} level rays from the axis meet neither the body nor a garment")
        radii[row] = furthest
    corners = place(frame.centre, bearings[None, :], radii, heights[:, None])[..., :2]
    segments = np.stack([corners, np.roll(corners, -1, axis=1)], axis=2).reshape(-1, 2, 2)
    return outline.Outline(heights=heights, radii=radii, axis_y=float(frame.centre[1]), segments=segments,
                           offsets=CLOTH_COLUMNS * np.arange(len(heights) + 1, dtype=np.int64))


def finished(dressed, settled):
    """The outfit of ``dressed`` with its sleeves at ``settled`` (points by sleeve name, as the cloth left them): its
    pieces as drawn, and the outline the hair is grown over taken of the layers as fitted and the sleeves
    (``cloth_outline``)."""
    pieces = dict(dressed.pieces)
    pins, lofted = {}, {}
    for made in dressed.sleeves.values():
        name = made.piece.name
        points = np.asarray(settled[name], dtype=np.float64)
        require(points.shape == made.piece.points.shape, f"{name}: the cloth settled {points.shape} points, not {made.piece.points.shape}")
        pieces[name] = Piece(name=name, points=points, corners=made.piece.corners, starts=made.piece.starts, uv=made.piece.uv,
                             material=made.piece.material)
        pins[name], lofted[name] = made.pins, made.piece.points
    require(set(pieces) == set(PIECES), f"The outfit's pieces are {sorted(pieces)}, not {sorted(PIECES)}")
    hung = {**dressed.fitted, **{name: pieces[name] for name in SLEEVES}}
    return Outfit(pieces={name: pieces[name] for name in PIECES}, pins=pins, lofted=lofted, socket=dressed.socket,
                  body=dressed.measured.outline, cloth=cloth_outline(hung, dressed.measured.outline, dressed.frame))


# --- What the stage holds the outfit to (journal, s60_outfit). Each refusal names what failed and by how much.
# A chord across an armpit may run this far outside the arm's skin, where the skin dips inside the chord's line: 1.07 mm
# at most, on 14 rays from 1.244 to 1.260 m.
CHORD_DIP = 0.002
# All the garments' triangles together, at least and at most: what the plan's budget leaves them (journal 83, 预算:
# 100-130k), in triangles as the plan counts its faces (journal 130); they were 204,324 at gate 8 (journal 185).
FACE_BUDGET = (100_000, 130_000)
LAYER_GAP = 0.0005          # an outer layer stands at least this far outside the one under it along a level ray
# The layers are compared on level sections LAYER_STEP apart, at LAYER_COLUMNS bearings round. Every 2 mm at 720
# bearings the robe's band lay 0.87 mm off the shirt where, between the sections, it came 0.042 mm off it, which a
# quarter of a millimetre at 1440 showed (journal 96).
LAYER_STEP = 0.00025
LAYER_COLUMNS = 1440
# No garment's point lies deeper than this inside the figure: the shoes' soles lie on the floor the feet stand on.
INSIDE_BODY = 0.001
# Further than the figure's middle lies from its skin anywhere: no point inside it lies further from its skin, so the
# skin is searched only this far round each piece.
BODY_REACH = 0.150
OVER_LAYERS = 0.001         # no sleeve point lies deeper than this inside the layers it hangs over and beside
# The feet stand on the soles, which lie on the floor: a point of a foot there touches its shoe, and none comes out
# through it further than this.
FOOT_OUT = 0.0001
SLEEVE_LOWEST = (0.650, 0.800)  # the sleeves' bags hang to between these heights (the three-view: 0.72 m)
# No sleeve's opening hangs narrower than this across from the front, nor from her side, in the cloth's last frame (the
# three-view's are 0.162 to 0.167 m and 0.271 m): the cloth does not come to rest, and at every tenth of the stage's 80
# frames an opening of this cut was 0.130 m across or wider and 0.256 m or wider from her side (``OPENING``). Narrower
# than this, the bag has closed.
SLEEVE_OPEN = (0.110, 0.220)
SETTLED = 0.005             # no sleeve point moves further than this in the cloth's last frame
SOCKET_OUT = (0.0015, 0.0025)   # how far the pendant's socket lies from the ribbon
BARYCENTRIC_ZERO = 1e-9     # a nearest point this near an edge of its triangle, as a share of it, lies on that edge


def depth(queries, points, triangles, searched=None):
    """The point of the closed surface of ``triangles`` over ``points``, turned outwards, nearest to each of
    ``queries`` (``neck.nearest``), and how far each query lies outside the surface, negative inside it: the distance to
    that point, signed by the pseudo-normal of what it lies on, a triangle's inside, an edge or a corner (angle-weighted,
    after Baerentzen and Aanaes), which tells inside from outside wherever the surface is closed, as a face's own normal
    does not by an edge or a corner.

    ``searched``, a mask of the triangles, limits the search for the nearest point to those: the caller vouches that it
    holds every triangle nearer to a query than the depths it means to read."""
    queries = np.asarray(queries, dtype=np.float64)
    points = np.asarray(points, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.int64)
    keys = outline.edge_keys(triangles, np.roll(triangles, -1, axis=1), len(points))
    edges, where, count = np.unique(keys.reshape(-1), return_inverse=True, return_counts=True)
    require(bool(np.all(count == 2)), f"{int((count != 2).sum())} edges of the surface do not lie between two of its triangles: "
                                      "it is not closed, and has no inside")
    kept = np.arange(len(triangles)) if searched is None else np.flatnonzero(searched)
    require(len(kept) > 0, "No triangle is searched for the nearest points")
    found, which, distance = neck.nearest(queries, points, triangles[kept])
    which = kept[which]
    corners = points[triangles]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    angles = np.empty((len(triangles), 3))
    for k in range(3):
        u, v = corners[:, (k + 1) % 3] - corners[:, k], corners[:, (k + 2) % 3] - corners[:, k]
        angles[:, k] = np.arctan2(np.linalg.norm(np.cross(u, v), axis=1), np.einsum("ij,ij->i", u, v))
    at_corner = np.zeros((len(points), 3))
    np.add.at(at_corner, triangles.reshape(-1), (angles[:, :, None] * normals[:, None, :]).reshape(-1, 3))
    along_edge = np.zeros((len(edges), 3))
    np.add.at(along_edge, where, np.repeat(normals, 3, axis=0))
    weights = fit.barycentric(found, corners[which, 0], corners[which, 1], corners[which, 2])
    zero = weights <= BARYCENTRIC_ZERO
    pseudo = normals[which]
    # A weight that is nothing puts the point on the edge across from its corner: the edge from the next corner on.
    edge = zero.sum(axis=1) == 1
    pseudo[edge] = along_edge[where.reshape(-1, 3)[which[edge], (np.argmax(zero[edge], axis=1) + 1) % 3]]
    corner = zero.sum(axis=1) == 2
    pseudo[corner] = at_corner[triangles[which[corner], np.argmin(zero[corner], axis=1)]]
    side = np.einsum("ij,ij->i", queries - found, pseudo)
    return found, np.where(distance > 0.0, np.copysign(distance, side), 0.0)


def opening_of(piece):
    """The points round the one opening of ``piece``, their numbers in order round it."""
    loops = neck.boundary_loops(piece.triangles())
    require(len(loops) == 1, f"{piece.name} has {len(loops)} openings, not one")
    return loops[0]


def closed(piece):
    """The points and triangles of ``piece``, which has one opening, with a fan across that opening from the middle of
    its corners, each triangle of the fan turned as the piece's beside it is: a closed surface, with an inside
    (``depth``)."""
    triangles = piece.triangles()
    round_ = opening_of(piece)
    first, second = triangles.reshape(-1), np.roll(triangles, -1, axis=1).reshape(-1)
    _, where, count = np.unique(outline.edge_keys(first, second, len(piece.points)), return_inverse=True, return_counts=True)
    rim = count[where] == 1
    # An edge of the opening runs one way in the piece's triangle and the other way in the fan's.
    fan_ = np.stack([second[rim], first[rim], np.full(int(rim.sum()), len(piece.points))], axis=1)
    return np.vstack([piece.points, piece.points[round_].mean(axis=0)]), np.concatenate([triangles, fan_])


def body_depth(points, body):
    """``depth`` of ``points`` ``(n, 3)`` against the figure ``body``, the nearest points searched for among the
    triangles within ``BODY_REACH`` of them, which hold every point of the figure nearer than that to them."""
    low, high = points.min(axis=0) - BODY_REACH, points.max(axis=0) + BODY_REACH
    corners = body.points[body.triangles]
    near = np.all((corners.max(axis=1) >= low) & (corners.min(axis=1) <= high), axis=1)
    return depth(points, body.points, body.triangles, near)


def layer_gaps(pieces, body, frame):
    """The least gap along level rays from the axis between each two layers a ray meets one after the other
    (``LAYERS``, over the body's outline ``body`` where it is measured), by ``"inner under outer"``, as ``(gap in
    metres, height above the floor, bearing in degrees)``: from the inner one's furthest crossing to the outer one's
    nearest, on sections every ``LAYER_STEP`` at ``LAYER_COLUMNS`` bearings."""
    bearings = outline.Table.bearings(LAYER_COLUMNS)
    triangles = {name: pieces[name].triangles() for name in LAYERS}
    low = min(float(pieces[name].points[:, 2].min()) for name in LAYERS)
    high = max(float(pieces[name].points[:, 2].max()) for name in LAYERS)
    names = ("body",) + LAYERS
    step = body.heights[1] - body.heights[0]
    least = {}
    for z in levels(low + 0.5 * LAYER_STEP, high, LAYER_STEP):
        last, last_far = np.full(LAYER_COLUMNS, -1), np.full(LAYER_COLUMNS, -np.inf)
        # The body's outline is read where the table holds the height, as it decides that itself.
        if 0.0 <= (z - body.heights[0]) / step <= len(body.heights) - 1:
            last[:], last_far = 0, body.radius(bearings, z)
        for number, name in enumerate(LAYERS, start=1):
            found = outline.reach(outline.section(pieces[name].points, triangles[name], z), frame.centre, bearings)
            met = found.hit & (last >= 0)
            gap = found.near - last_far
            for inner in np.unique(last[met]):
                rays = np.flatnonzero(met & (last == inner))
                worst = rays[np.argmin(gap[rays])]
                pair = f"{names[inner]} under {name}"
                if pair not in least or gap[worst] < least[pair][0]:
                    least[pair] = (float(gap[worst]), float(z - frame.floor), float(math.degrees(bearings[worst])))
            last = np.where(found.hit, number, last)
            last_far = np.where(found.hit, found.far, last_far)
    return least


def over_layers(points, pieces, frame, names=LAYERS):
    """How far each of ``points`` lies outside the furthest of the layers ``names`` among ``pieces`` along the level ray
    from the axis through it, on each layer's section at the point's own height; inf where the ray meets none of them.
    A sleeve lies over the robe at its root and hangs outside the band and the skirts below it: no layer lies outside
    any of it. A section a step away from the point is no measure of it where a layer runs nearly level, over the
    shoulder: one 1 mm higher put a point that lay 0.39 mm outside the robe 1.46 mm inside it (journal 96). Each layer
    is cut through only those of its triangles that reach the point's height, found among them sorted by their lowest
    corner."""
    offset = points[:, :2] - frame.centre
    bearings = outline.bearing_of(offset[:, 0], offset[:, 1])
    furthest = np.full(len(points), -np.inf)
    for name in names:
        piece = pieces[name]
        triangles = piece.triangles()
        spans = piece.points[triangles, 2]
        order = np.argsort(spans.min(axis=1), kind="stable")
        triangles, low, high = triangles[order], spans.min(axis=1)[order], spans.max(axis=1)[order]
        first = np.searchsorted(low, points[:, 2] - float((high - low).max()), side="left")
        last = np.searchsorted(low, points[:, 2], side="right")
        for index, z in enumerate(points[:, 2]):
            window = slice(first[index], last[index])
            crossing = triangles[window][high[window] >= z]
            if len(crossing):
                found = outline.reach(outline.section(piece.points, crossing, float(z)), frame.centre, bearings[index:index + 1])
                furthest[index] = max(furthest[index], float(found.far[0]))
    return np.where(np.isfinite(furthest), np.hypot(offset[:, 0], offset[:, 1]) - furthest, np.inf)


@dataclass(frozen=True, eq=False)
class Runs:
    """What the cloth made of one sleeve on each of the stage's two runs, as Blender holds points (float32): its points
    at the last frame of each, and at the frame before the last on the first."""
    first: np.ndarray
    second: np.ndarray
    before: np.ndarray


def _mm(value):
    return round(1000.0 * float(value), 3)


def face_checks(pieces):
    """The triangles of each of ``pieces`` and of all together (``Piece.triangle_count``), which must lie within
    ``FACE_BUDGET``."""
    faces = {name: piece.triangle_count for name, piece in pieces.items()}
    total = sum(faces.values())
    least, most = FACE_BUDGET
    refusals = []
    if total > most:
        refusals.append(f"The garments have {total} triangles, {total - most} more than the {most} budgeted")
    if total < least:
        refusals.append(f"The garments have {total} triangles, {least - total} fewer than the {least} budgeted")
    return {**faces, "total": total}, refusals


def arm_checks(measured):
    """What shows that the body outline ``measured`` (``outline.Without``) left the arms out: no radius of it lies on an
    arm; rays meet the arms, and where they do, no radius on the skin lies past where they first meet one, and none on a
    chord across an armpit by more than ``CHORD_DIP``."""
    finite = np.isfinite(measured.beyond)
    skin, chord = measured.beyond[finite & ~measured.chord], measured.beyond[finite & measured.chord]
    numbers = {"on_left_out": measured.on_left_out, "rays_meeting_them": int(finite.sum()),
               "skin_beyond_mm": _mm(skin.max()) if len(skin) else None, "chord_beyond_mm": _mm(chord.max()) if len(chord) else None}
    refusals = []
    if measured.on_left_out:
        refusals.append(f"{measured.on_left_out} of the body outline's radii lie on an arm")
    if not finite.any():
        refusals.append("No ray of the body outline meets an arm, which leaves nothing to show that the arms were left out")
    if len(skin) and skin.max() > 0.0:
        refusals.append(f"The body outline reaches {_mm(skin.max())} mm past where a ray first meets an arm")
    if len(chord) and chord.max() > CHORD_DIP:
        refusals.append(f"A chord across an armpit runs {_mm(chord.max())} mm outside the arm, more than {_mm(CHORD_DIP)} mm")
    return numbers, refusals


def layer_checks(pieces, body, frame):
    """The least gap between each two layers a level ray meets one after the other (``layer_gaps``), which must be
    ``LAYER_GAP`` or more."""
    gaps = layer_gaps(pieces, body, frame)
    numbers = {pair: [_mm(gap), round(height, 3), round(bearing, 1)] for pair, (gap, height, bearing) in gaps.items()}
    refusals = [f"{pair}: {_mm(gap)} mm apart at {height:.3f} m and {bearing:.1f} degrees, less than {_mm(LAYER_GAP)} mm"
                for pair, (gap, height, bearing) in gaps.items() if gap < LAYER_GAP]
    return numbers, refusals


def body_checks(pieces, body, floor):
    """How far each of ``pieces`` comes inside the figure ``body`` at its deepest (``body_depth``), which must be no
    deeper than ``INSIDE_BODY``; negative inside."""
    numbers, refusals = {}, []
    for name, piece in pieces.items():
        _, found = body_depth(piece.points, body)
        deepest = int(np.argmin(found))
        numbers[name] = _mm(found[deepest])
        if found[deepest] < -INSIDE_BODY:
            spot = piece.points[deepest]
            refusals.append(f"{name} lies {_mm(-found[deepest])} mm inside the figure at x {spot[0]:.3f}, y {spot[1]:.3f} and "
                            f"{spot[2] - floor:.3f} m, deeper than {_mm(INSIDE_BODY)} mm")
    return numbers, refusals


def foot_checks(pieces, body):
    """How far each foot comes out through its shoe at its furthest, negative inside: every point of the figure ``body``
    on the shoe's side lower than its opening anywhere (``SHOE_TOP``), against the shoe closed across its opening
    (``closed``), which must hold it, none of it further out than ``FOOT_OUT``."""
    numbers, refusals = {}, []
    for side, sign in (("L", 1.0), ("R", -1.0)):
        name = f"shoe_{side}"
        points, triangles = closed(pieces[name])
        low = body.points[(body.points[:, 2] < body.floor + SHOE_TOP[0]) & (sign * body.points[:, 0] > 0.0)]
        require(len(low) > 0, f"The figure has no foot under the opening of {name}")
        _, found = depth(low, points, triangles)
        furthest = int(np.argmax(found))
        numbers[name] = _mm(found[furthest])
        if found[furthest] > FOOT_OUT:
            spot = low[furthest]
            refusals.append(f"The foot comes {_mm(found[furthest])} mm out through {name} at x {spot[0]:.3f}, y {spot[1]:.3f} and "
                            f"{spot[2] - body.floor:.3f} m")
    return numbers, refusals


def instep_checks(pieces, floor):
    """How far over the skirt's hem each shoe's opening lies at its lowest, which must be no lower than the hem: what a
    line of sight, level or from above, meets of a foot under the hem is then its shoe, and no skin between the two;
    the sheer, which hangs lower, is seen through."""
    hem_ = float(pieces["skirt"].points[:, 2].min())
    numbers, refusals = {}, []
    for name in ("shoe_L", "shoe_R"):
        over = float(pieces[name].points[opening_of(pieces[name]), 2].min()) - hem_
        numbers[name] = _mm(over)
        if over < 0.0:
            refusals.append(f"The opening of {name} comes down to {_mm(-over)} mm below the skirt's hem at {hem_ - floor:.3f} m: the "
                            "instep would show bare between them")
    return numbers, refusals


def top_of_band(band, resolution, centre, bearings):
    """The height of the top of ``band``, cut at ``resolution``, at ``bearings`` about the axis through ``centre``, by the
    band's own points: the highest of each of its columns, and between two columns evenly by the bearing from the one's
    to the other's, as a table is read between its columns. On her band as drawn (``DRAWN``, 192 columns), which the
    stage checks, the straight edge that joins the two lies within 5.2 um of that all round her; on the band as fitted
    (``FITTED``, 256 columns), within 3.1 um (journals 169 and 186)."""
    columns = band.points.reshape(-1, resolution.band_columns, 3)
    crest = columns[np.argmax(columns[..., 2], axis=0), np.arange(resolution.band_columns)]
    offset = crest[:, :2] - centre
    return np.interp(bearings, outline.bearing_of(offset[:, 0], offset[:, 1]), crest[:, 2], period=2.0 * math.pi)


def skirt_top_checks(pieces, frame, resolution):
    """How far under the band's top, the band cut at ``resolution``, the skirt and the sheer each stay at the point of theirs
    that comes nearest it, which must lie under it: they hang from under the band, and a top level with the band's or
    over it would show above it. The band's top is read at each point's own bearing from the band as it is made
    (``top_of_band``), not from where the two are laid (``SKIRT_UNDER``); the layers are compared along level rays
    (``layer_gaps``), and no level ray meets the band above its top (journal 169)."""
    numbers, refusals = {}, []
    for name in ("skirt", "sheer"):
        points = pieces[name].points
        offset = points[:, :2] - frame.centre
        bearings = outline.bearing_of(offset[:, 0], offset[:, 1])
        top = top_of_band(pieces["band"], resolution, frame.centre, bearings)
        nearest = int(np.argmin(top - points[:, 2]))
        spot = points[nearest]
        under = float(top[nearest] - spot[2])
        numbers[name] = _mm(under)
        if not under > 0.0:
            refusals.append(f"The {name} stands {_mm(spot[2] - top[nearest])} mm over the band's top at x {spot[0]:.3f}, y {spot[1]:.3f} "
                            f"and {spot[2] - frame.floor:.3f} m, where it must lie under it")
    return numbers, refusals


def sleeve_layer_checks(pieces, frame):
    """How far each sleeve comes inside the layers it hangs over and beside at its deepest (``over_layers``), which
    must be no deeper than ``OVER_LAYERS``; none where no level ray through it meets a layer."""
    numbers, refusals = {}, []
    for name in SLEEVES:
        found = over_layers(pieces[name].points, pieces, frame)
        deepest = int(np.argmin(found))
        numbers[name] = _mm(found[deepest]) if math.isfinite(found[deepest]) else None
        if found[deepest] < -OVER_LAYERS:
            spot = pieces[name].points[deepest]
            refusals.append(f"{name} lies {_mm(-found[deepest])} mm inside a layer at x {spot[0]:.3f}, y {spot[1]:.3f} and "
                            f"{spot[2] - frame.floor:.3f} m, deeper than {_mm(OVER_LAYERS)} mm")
    return numbers, refusals


def hem_checks(pieces, floor):
    """How low each of ``pieces`` comes above the ``floor``, which must be no lower than the band for the shirt and the
    robe, so that no white shows below it, and within ``SLEEVE_LOWEST`` for the sleeves' bags, which hang from the
    opening's inner corner (``OPENING``) as the cloth leaves them.
    The skirt's hem is laid at ``SKIRT_HEM`` and the sheer's about ``SHEER_HEM``, up or down by ``SHEER_UNEVEN``,
    whatever the body, and are only reported."""
    lowest = {name: float(piece.points[:, 2].min() - floor) for name, piece in pieces.items()}
    refusals = []
    for name in ("shirt", "robe"):
        if lowest[name] < BAND[0]:
            refusals.append(f"The {name} comes down to {lowest[name]:.4f} m, {_mm(BAND[0] - lowest[name])} mm below the band")
    for name in SLEEVES:
        if not SLEEVE_LOWEST[0] <= lowest[name] <= SLEEVE_LOWEST[1]:
            refusals.append(f"The bag of {name} hangs to {lowest[name]:.3f} m, outside {SLEEVE_LOWEST[0]:.3f} to {SLEEVE_LOWEST[1]:.3f} m")
    return {name: round(value, 4) for name, value in lowest.items()}, refusals


def opening_checks(pieces):
    """How wide each sleeve's opening, the last of its rings, hangs across from the front and from her side, metres, as
    the three-view's is measured (``threeview.outfit_lengths``), which must be no narrower than ``SLEEVE_OPEN``: the
    cloth hangs it between her wrist and the skirt's flank, and what moves either can close it."""
    numbers, refusals = {}, []
    for name in SLEEVES:
        rim = pieces[name].points.reshape(SLEEVE_RINGS, SLEEVE_AROUND, 3)[-1]
        across = [float(np.ptp(rim[:, way])) for way in (0, 1)]
        numbers[name] = [round(value, 4) for value in across]
        for value, least, view in zip(across, SLEEVE_OPEN, ("the front", "her side")):
            if value < least:
                refusals.append(f"The opening of {name} hangs {value:.3f} m across from {view}, narrower than {least:.3f} m")
    return numbers, refusals


def side_checks(pieces, socket):
    """Which side the bow, its tails and the pendant's ``socket`` lie on: the bow's middle and every point of the tails
    at the wearer's right (-x), the socket at her left (+x), a turn and a move, ``SOCKET_OUT`` off the ribbon."""
    bow_x = float(pieces["bow"].points[:, 0].mean())
    tails_x = float(pieces["tails"].points[:, 0].max())
    rotation, origin = socket[:3, :3], socket[:3, 3]
    _, _, off_ribbon = neck.nearest(origin[None, :], pieces["ribbon"].points, pieces["ribbon"].triangles())
    error = float(np.abs(rotation.T @ rotation - np.eye(3)).max())
    numbers = {"bow_middle_x": round(bow_x, 4), "tails_furthest_x": round(tails_x, 4), "socket_x": round(float(origin[0]), 4),
               "socket_off_ribbon_mm": _mm(off_ribbon[0]), "socket_frame_error": error}
    refusals = []
    if bow_x >= 0.0:
        refusals.append(f"The bow's middle lies at x {bow_x:.4f}, not at the wearer's right (-x)")
    if tails_x >= 0.0:
        refusals.append(f"The tails reach x {tails_x:.4f}, past the middle towards the wearer's left")
    if origin[0] <= 0.0:
        refusals.append(f"The pendant's socket lies at x {origin[0]:.4f}, not at the wearer's left (+x)")
    if error > 1e-12 or np.linalg.det(rotation) <= 0.0 or np.any(socket[3] != (0.0, 0.0, 0.0, 1.0)):
        refusals.append(f"The pendant's socket is not a turn and a move: its axes are {error:.2e} from square and unit, or "
                        "left-handed, or its last row is not 0 0 0 1")
    if not SOCKET_OUT[0] <= off_ribbon[0] <= SOCKET_OUT[1]:
        refusals.append(f"The pendant's socket lies {_mm(off_ribbon[0])} mm from the ribbon, not {_mm(SOCKET_OUT[0])} to "
                        f"{_mm(SOCKET_OUT[1])} mm")
    return numbers, refusals


def cloth_checks(runs, pins, lofted):
    """What the cloth did to each sleeve on ``runs`` (``Runs`` by name), from its points as ``lofted`` with the weights
    ``pins``: the two runs the same to the bit, some points pinned whole and none of them moved by a bit from where they
    were lofted, as Blender holds them, and no point moved more than ``SETTLED`` in the last frame."""
    numbers, refusals = {}, []
    for name, made in runs.items():
        held = pins[name] == 1.0
        start = lofted[name].astype(np.float32)
        report = {"differing_bits": int((made.first.view(np.uint32) != made.second.view(np.uint32)).sum()),
                  "pinned": int(held.sum()),
                  "pinned_moved": int((made.first[held].view(np.uint32) != start[held].view(np.uint32)).any(axis=1).sum()),
                  "last_step_mm": _mm(np.linalg.norm(made.first.astype(np.float64) - made.before, axis=1).max()),
                  "moved_mm": _mm(np.linalg.norm(made.first.astype(np.float64) - lofted[name], axis=1).max())}
        numbers[name] = report
        if report["differing_bits"]:
            refusals.append(f"{name}: the two runs of the cloth differ in {report['differing_bits']} coordinates")
        if not report["pinned"]:
            refusals.append(f"{name}: no point is pinned whole, so nothing holds the sleeve at the armhole")
        if report["pinned_moved"]:
            refusals.append(f"{name}: {report['pinned_moved']} of its {report['pinned']} pinned points moved")
        if report["last_step_mm"] > _mm(SETTLED):
            refusals.append(f"{name}: a point moved {report['last_step_mm']} mm in the last frame, more than {_mm(SETTLED)} mm: "
                            "the cloth has not settled")
    return numbers, refusals


def checks(outfit, measured, body, frame, runs):
    """What the stage measures of ``outfit``, laid in ``frame`` on ``body`` whose outline ``measured`` is
    (``outline.Without``), its sleeves settled by the cloth on ``runs`` (``Runs`` by sleeve name): the numbers by check,
    and a refusal for each check that failed, naming what failed and by how much."""
    made = {"faces": face_checks(outfit.pieces), "arms": arm_checks(measured),
            "layer_gaps_mm": layer_checks(outfit.pieces, outfit.body, frame),
            "clear_of_body_mm": body_checks(outfit.pieces, body, frame.floor), "feet_out_of_shoes_mm": foot_checks(outfit.pieces, body),
            "shoes_over_hem_mm": instep_checks(outfit.pieces, frame.floor),
            "skirts_under_band_mm": skirt_top_checks(outfit.pieces, frame, DRAWN),
            "sleeves_over_layers_mm": sleeve_layer_checks(outfit.pieces, frame), "lowest_m": hem_checks(outfit.pieces, frame.floor),
            "openings_m": opening_checks(outfit.pieces), "sides": side_checks(outfit.pieces, outfit.socket),
            "cloth": cloth_checks(runs, outfit.pins, outfit.lofted)}
    return {name: numbers for name, (numbers, _) in made.items()}, [refusal for _, found in made.values() for refusal in found]
