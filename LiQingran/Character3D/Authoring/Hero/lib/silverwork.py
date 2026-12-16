"""The building blocks of the heroine's silverwork and props, in plain numpy.

Closed solids: tubes swept along a path, solids lofted through rings or turned about a line, balls and rings of round
wire; strips of openwork drawn flat; and what hangs from a hook, link rings, beads, a cap and a silk tassel. With them,
the checks they share: a style whose fields are not of the kinds its class declares, how near two strips' lines come, a
strip that would fold over or run into itself, and a ring whose hole is too small for the wires through it.
``lib/jewellery.py`` makes her hair ornaments and earrings from them and ``lib/props.py`` her props; ``lib/ornaments.py``
gives every finish its material in Blender. Lengths are metres. The wearer's left is +X, her front -Y and +Z is up;
what hangs, hangs straight down.
"""
import math
import typing
from dataclasses import dataclass, fields
from enum import Enum

import numpy as np

from . import fit
from .ease import smoothstep
from .paths import require

UP = np.array([0.0, 0.0, 1.0])
LEFT = np.array([1.0, 0.0, 0.0])
AHEAD = np.array([0.0, -1.0, 0.0])
# Points along the ornaments' bent wire and strips are about this far apart, in metres at life size; the props, which
# keep to budgets of faces, space theirs further apart.
STEP = 0.00025
# The rows of the fine table of a curve that its points are spaced along by length and turn (``spacing``).
SPACING_TABLE = 4097
# A mesh's crease (``Piece``) at which every face is shaded smoothly into the next, as the ornaments' are.
SMOOTH = 180.0
# The squareness (``oval``) of the section of a strip of openwork drawn flat (``flat``): flat on its faces, its edges
# rounded.
FLAT = 3.0
# How many pairs of segments ``apart`` and ``untangled`` measure at a time: a strip of a few thousand points has
# millions of pairs, and the arrays for all of them at once would take gigabytes. A quarter of a million pairs take
# some tens of megabytes (own design choice).
PAIRS = 2 ** 18
# The words a refusal counts the items of a tuple in.
_COUNTS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


def finite(value):
    """Whether ``value`` is a finite number: an int or a float, but not True or False."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _known(kind):
    """Whether the checks of ``well_formed`` know ``kind``: a class, or a tuple that says what each of its items is."""
    if typing.get_origin(kind) is None:
        return isinstance(kind, type) and kind is not tuple
    return typing.get_origin(kind) is tuple and all(item is Ellipsis or _known(item) for item in typing.get_args(kind))


def _conforms(value, kind):
    """Whether ``value`` is of ``kind``: a finite number for a float, a whole number (an int, but not True or False) for
    an int, a tuple of the kinds declared for its items, as many as are declared or any number of one, or else an
    instance of the class."""
    if kind is float:
        return finite(value)
    if kind is int:
        return isinstance(value, int) and not isinstance(value, bool)
    if typing.get_origin(kind) is tuple:
        items = typing.get_args(kind)
        if not isinstance(value, tuple):
            return False
        if items[-1] is Ellipsis:
            return all(_conforms(item, items[0]) for item in value)
        return len(value) == len(items) and all(_conforms(item, each) for item, each in zip(value, items))
    return isinstance(value, kind)


def _named(kind, many=False):
    """How a refusal names ``kind``: one of it, or several if ``many``."""
    if kind is float:
        return "finite numbers" if many else "a finite number"
    if kind is int:
        return "whole numbers" if many else "a whole number"
    if typing.get_origin(kind) is tuple:
        items = typing.get_args(kind)
        if items[-1] is Ellipsis:
            held = _named(items[0], True)
        elif len(set(items)) == 1:
            held = _named(items[0]) if len(items) == 1 else f"{_COUNTS.get(len(items), len(items))} {_named(items[0], True)}"
        else:
            held = " and ".join(_named(item) for item in items)
        return f"tuples of {held}" if many else f"a tuple of {held}"
    return f"{kind.__name__}s" if many else f"a {kind.__name__}"


def well_formed(style, what):
    """Refuses a style of ``what`` (the flute, the sword, a drop...), as it is made and before anything is built from it,
    with a field that is not of the kind its class declares: a float must be a finite number, which may be written as an
    int; an int a whole number, an int; neither may be True or False; a tuple must be a tuple of the kinds it declares,
    as many as it declares, or any number of one kind; and anything else an instance of its class. NaN would pass every
    comparison it fails, a count of 12.5 would build uneven rings, and a tuple one short would be read wrongly. A field
    declared a bare tuple, or as no class, is refused whatever it holds, as these checks could not hold it to anything."""
    kinds = typing.get_type_hints(type(style))
    for field in fields(style):
        kind, value = kinds[field.name], getattr(style, field.name)
        require(_known(kind), f"The {what}'s {field.name} is declared a tuple of nothing in particular, or as no class: {kind!r}")
        expected = "a whole number, an int" if kind is int else _named(kind)
        require(_conforms(value, kind), f"The {what}'s {field.name} must be {expected}, not {value!r}")


class Finish(Enum):
    """What a piece is made of; ``lib/ornaments.py`` gives each its material."""
    SILVER = "silver"
    BEAD = "bead"               # the cyan beads of the ornaments and the props
    SILK = "silk"               # cyan silk, for tassels and the scabbard's cord
    STEEL = "steel"             # a blade
    LACQUER = "lacquer"         # black lacquer, on the flute, the sword's grip and the scabbard
    GREY_SILK = "grey_silk"     # the pendant's tassel


@dataclass(frozen=True)
class Mesh:
    """Polygons: vertex positions (V, 3), the vertex at every polygon corner, and the first corner of every polygon."""
    points: np.ndarray
    loops: np.ndarray
    starts: np.ndarray

    @staticmethod
    def join(meshes):
        points, loops, starts, vertices, corners = [], [], [], 0, 0
        for mesh in meshes:
            points.append(mesh.points)
            loops.append(mesh.loops + vertices)
            starts.append(mesh.starts + corners)
            vertices += len(mesh.points)
            corners += len(mesh.loops)
        return Mesh(np.concatenate(points), np.concatenate(loops), np.concatenate(starts))


@dataclass(frozen=True)
class Threads:
    """Strands: positions (S, P, 3) and the radius at each point along a strand (P,)."""
    positions: np.ndarray
    radii: np.ndarray


@dataclass(frozen=True)
class Piece:
    """One object's worth of an ornament or a prop: its shape, what it is made of, and its crease. A mesh's crease is the
    angle, in degrees, past which two neighbouring faces are shaded with a sharp edge between them rather than smoothly
    into each other: at ``SMOOTH`` every face is shaded smooth, as the ornaments are; a prop's fittings are crisp where
    their faces meet square, and a blade, at nought, shows every facet flat. Threads have no faces, and their crease is
    None."""
    shape: Mesh | Threads
    finish: Finish
    crease: float | None

    def __post_init__(self):
        require(isinstance(self.shape, (Mesh, Threads)), f"A piece is a mesh or threads, not {type(self.shape).__name__}")
        require(isinstance(self.finish, Finish), f"A piece is made of a Finish, not {self.finish!r}")
        if isinstance(self.shape, Threads):
            require(self.crease is None, "Threads have no faces to shade with a crease")
        else:
            require(isinstance(self.crease, float) and 0.0 <= self.crease <= SMOOTH,
                    f"A mesh's crease is an angle between two faces, in degrees from 0.0 to {SMOOTH}, not {self.crease!r}")


def points(pieces):
    """Every point of ``pieces`` (``{name: Piece}``) in their own frame, ``(N, 3)``: the corners of the meshes' polygons
    and the points along the threads, piece by piece."""
    require(len(pieces) > 0, "Pieces to take the points of are one or more")
    return np.concatenate([piece.shape.points if isinstance(piece.shape, Mesh) else piece.shape.positions.reshape(-1, 3)
                           for piece in pieces.values()])


@dataclass(frozen=True)
class Stroke:
    """A strip of the openwork, drawn flat: a polyline (N, 2) in metres, its width, and whether it closes on itself."""
    path: np.ndarray
    width: float
    closed: bool = False


@dataclass(frozen=True)
class Drop:
    """What hangs from a hook: silver link rings, a silver bead on a pin, a bead, a silver cap and a silk tassel. The
    maker of the drop gives the bead and the tassel their finishes."""
    ring: float             # radius of each link ring, to the middle of its wire
    rings: int
    wire: float             # radius of the wire of the rings and of the bead pin
    gap: float              # how much of the bead pin shows between the last ring and the silver bead
    spacer: float           # radius of the silver bead
    bead: float             # radius of the bead
    cap: float              # radius of the rim of the silver cap the tassel is gathered under
    tassel: float           # length of the tassel below the cap's rim
    tassel_top: float       # radius of the bundle under the cap
    tassel_end: float       # radius of the bundle at its cut ends
    threads: int
    thread: float           # radius of one silk thread

    def __post_init__(self):
        well_formed(self, "drop")
        sizes = (self.ring, self.wire, self.spacer, self.bead, self.cap, self.tassel, self.tassel_top, self.tassel_end, self.thread)
        require(all(size > 0.0 for size in sizes) and self.gap >= 0.0, "A drop's sizes must be positive, and the gap of its pin no "
                "less than nought")
        require(self.rings >= 1 and self.threads >= 1, "A drop hangs by one ring or more and has one thread or more")


def faces(pieces):
    """The triangles of the polygons of ``pieces`` ({name: Piece}); threads have none."""
    return sum(int(np.sum(np.diff(np.append(piece.shape.starts, len(piece.shape.loops))) - 2))
               for piece in pieces.values() if isinstance(piece.shape, Mesh))


def budget(count, limit, what):
    """Refuses ``what`` if its ``count`` of triangles is more than ``limit``."""
    require(count <= limit, f"{what} has {count} faces, more than the {limit} the plan allows")


def oval(angle, squareness):
    """The points of the unit oval at ``angle`` (radians), as shares of its two half-axes, from the first towards the
    second: a circle at a ``squareness`` of 2, and flatter at its sides as it grows past 2, like a strip of sheet metal."""
    require(squareness > 0.0, "An oval's squareness must be positive")
    across = np.sign(np.cos(angle)) * np.abs(np.cos(angle)) ** (2.0 / squareness)
    through = np.sign(np.sin(angle)) * np.abs(np.sin(angle)) ** (2.0 / squareness)
    return across, through


def curl(start, heading, length, turn, tighten, step, width):
    """A scroll of the openwork in a plane, (N, 2): it leaves ``start`` along ``heading`` and turns by ``turn`` radians
    over ``length``, harder towards its end by the power ``tighten``, as a scroll winds into its eye. A positive
    ``turn`` winds counterclockwise. Its strip is ``width`` wide, and may bend no tighter than that allows."""
    require(0.0 < step < math.inf and length > 0.0, "A scroll needs a length, and its points a step between them")
    # The bend is sharpest at the eye, where its radius is length / (|turn| * tighten).
    require(tighten >= 1.0 and length > 0.5 * width * abs(turn) * tighten, "A scroll would wind tighter than its strip is wide")
    count = max(2, int(math.ceil(length / step))) + 1
    u = np.linspace(0.0, 1.0, count)
    angle = heading + turn * u ** tighten
    middle = 0.5 * (angle[1:] + angle[:-1])
    steps = (length / (count - 1)) * np.stack([np.cos(middle), np.sin(middle)], axis=1)
    return np.asarray(start, dtype=np.float64) + np.concatenate([np.zeros((1, 2)), np.cumsum(steps, axis=0)])


def spacing(table, step, turning=None, closed=False, least=2, odd=False):
    """Where to put the points of a line given as a fine table of its points, ``table`` (N, 2) or (N, 3): positions
    along the table in rows, the first at 0, so that no two neighbouring points lie more than ``step`` apart along the
    line and, with ``turning``, the chords between them turn by no more than that many radians where they meet. There
    are ``least`` of them at least, and three if the line closes on itself, and an odd number if ``odd``. An open
    line's last point is at its last row, N - 1; a closed one runs on from its last row to its first, and its positions
    lie below N. ``interpolated`` gives the points at them.

    Each stretch of the table, from one row to the next, counts the larger of its length in steps and its turn in
    shares of the turn allowed, its turn being half of each of the turns at its two ends, the angles there between it
    and the stretches either side; the points lie evenly by that count, so that the stretch between two neighbours
    counts one at most. A chord runs within the turns of its own stretch of the line, so two chords that meet differ by
    no more than the turn inside their two stretches, while that is no more than a right angle. Their count holds all
    that turn but up to half of each of the turns at the first and the last rows inside, counted into the stretches
    beyond their ends: so the turn is shared out at half of what ``turning`` leaves after the most the table turns at
    one row, and a table that turns by more than half ``turning`` at one row is refused, too coarse a table of its
    line. Shared out so, the count runs the same way along a table as back along it, and the middle point of an odd
    number on a table that is symmetric about its middle row lies at that row."""
    rows = np.asarray(table, dtype=np.float64)
    require(rows.ndim == 2 and rows.shape[1] in (2, 3) and len(rows) >= (3 if closed else 2) and bool(np.isfinite(rows).all()),
            "A line's table is finite points in a plane or in space, at least two of them, three if it closes on itself")
    require(0.0 < step < math.inf and (turning is None or 0.0 < turning <= 0.5 * math.pi),
            "A line's points need a finite step between them, and their chords a turn of no more than a right angle")
    require(isinstance(least, int) and least >= 2, "A line has two points at least")
    if closed:
        rows = np.concatenate([rows, rows[:1]])
    chords = np.diff(rows, axis=0)
    lengths = np.linalg.norm(chords, axis=1)
    require(bool(np.all(lengths > 0.0)), "The rows of a line's table must lie apart, the last apart from the first if it closes")
    count = lengths / step
    if turning is not None:
        # The turn at each row, between the stretches either side of it: none at an open line's two ends.
        turns = (_angles(np.roll(chords, 1, axis=0), chords) if closed
                 else np.concatenate([[0.0], _angles(chords[:-1], chords[1:]), [0.0]]))
        sharpest = float(turns.max())
        require(sharpest <= 0.5 * turning, "A line's table turns by more than half the turn allowed between its chords at one "
                "of its rows: it is too coarse a table of its line")
        held = 0.5 * (turns + np.roll(turns, -1)) if closed else 0.5 * (turns[:-1] + turns[1:])
        count = np.maximum(count, held / (0.5 * (turning - sharpest)))
    measure = np.concatenate([[0.0], np.cumsum(count)])
    points = max(least, 3 if closed else 2, int(math.ceil(measure[-1])) + (0 if closed else 1))
    points += int(odd and points % 2 == 0)
    return np.interp(np.linspace(0.0, measure[-1], points, endpoint=not closed), measure, np.arange(len(rows), dtype=np.float64))


def interpolated(rows, positions, closed=False):
    """``rows`` (N, ...) at ``positions`` (M,) along them in rows (``spacing``): each a straight share of the way from
    one row to the next, and on from the last row to the first if ``closed``."""
    rows, positions = np.asarray(rows, dtype=np.float64), np.asarray(positions, dtype=np.float64)
    end = len(rows) if closed else len(rows) - 1
    require(rows.ndim >= 1 and len(rows) >= 2 and positions.ndim == 1 and bool(np.isfinite(positions).all())
            and bool(np.all(positions >= 0.0)) and bool(np.all(positions < end if closed else positions <= end)),
            "Positions along rows lie from the first row to the last, or short of the first again if they close")
    if closed:
        rows = np.concatenate([rows, rows[:1]])
    low = np.minimum(np.floor(positions).astype(np.int64), len(rows) - 2)
    share = (positions - low).reshape((-1,) + (1,) * (rows.ndim - 1))
    return rows[low] * (1.0 - share) + rows[low + 1] * share


def _angles(first, second):
    """The angles in radians between each row of ``first`` and that of ``second``, vectors in a plane or in space."""
    if first.shape[1] == 2:
        across = np.abs(first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0])
    else:
        across = np.linalg.norm(np.cross(first, second), axis=1)
    return np.arctan2(across, np.einsum("ij,ij->i", first, second))


def loft(rings, closed=False, ends=None):
    """A solid through ``rings`` (N, S, 3), each of S points: polygons join every ring to the next, and the last to the
    first if ``closed``; an open one is closed by a fan round each of the two points ``ends``, the first round the first
    ring and the second round the last.

    Its faces point out when every ring runs anticlockwise as seen by one who looks the way the rings follow one another.
    """
    rings = np.asarray(rings, dtype=np.float64)
    require(rings.ndim == 3 and rings.shape[2] == 3 and rings.shape[1] >= 3 and len(rings) >= (3 if closed else 2),
            "A loft needs rings of at least three points: at least two rings, three if it closes on itself")
    require(bool(np.isfinite(rings).all()), "A loft's rings must be finite")
    require(closed == (ends is None), "An open loft is closed round two end points, and one that closes on itself has none")
    count, sides = rings.shape[:2]
    index = np.arange(count * sides).reshape(count, sides)
    following = np.roll(index, -1, axis=1)
    last = count if closed else count - 1
    quads = np.stack([index, np.roll(index, -1, axis=0), np.roll(following, -1, axis=0), following], axis=-1)[:last]
    loops = [quads.reshape(-1)]
    points = [rings.reshape(-1, 3)]
    if not closed:
        ends = np.asarray(ends, dtype=np.float64)
        require(ends.shape == (2, 3) and bool(np.isfinite(ends).all()), "A loft's two end points must be finite points in space")
        points.append(ends)
        centres = count * sides + np.arange(2)
        start_fan = np.stack([np.full(sides, centres[0]), index[0], following[0]], axis=-1)
        end_fan = np.stack([np.full(sides, centres[1]), following[-1], index[-1]], axis=-1)
        loops += [start_fan.reshape(-1), end_fan.reshape(-1)]
    loops = np.concatenate(loops)
    starts = np.arange(0, quads.size, 4)
    if not closed:
        starts = np.concatenate([starts, quads.size + np.arange(0, 6 * sides, 3)])
    return Mesh(np.concatenate(points), loops.astype(np.int64), starts.astype(np.int64))


def sweep(path, normals, half_width, half_thickness, sides=12, closed=False, ends=None, squareness=2.0):
    """A solid tube along ``path`` (N, 3).

    Its cross-section is an oval ``half_width`` across the path and ``half_thickness`` along ``normals``; each may be
    given per point or once for all. A ``squareness`` above 2 flattens the oval's sides like a strip of sheet metal.
    An open tube is closed by a fan at each end, round the path's end points or round the two points ``ends``.
    Every face winds so that its normal points out of the tube.
    """
    path = np.asarray(path, dtype=np.float64)
    count = len(path)
    require(path.ndim == 2 and path.shape[1] == 3 and count >= (3 if closed else 2),
            "A swept path needs at least two points, three if closed")
    require(bool(np.isfinite(path).all()), "A swept path must be finite")
    normals = np.broadcast_to(np.asarray(normals, dtype=np.float64), path.shape)
    half_width = np.broadcast_to(np.asarray(half_width, dtype=np.float64), (count,))
    half_thickness = np.broadcast_to(np.asarray(half_thickness, dtype=np.float64), (count,))
    require(bool((half_width > 0.0).all() and (half_thickness > 0.0).all()), "A swept tube needs a positive width and thickness")
    tangent = (np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)) if closed else np.gradient(path, axis=0)
    length = np.linalg.norm(tangent, axis=1, keepdims=True)
    require(bool((length > 0.0).all()), "A swept path doubles back on itself")
    tangent = tangent / length
    normal = normals - (normals * tangent).sum(axis=1, keepdims=True) * tangent
    size = np.linalg.norm(normal, axis=1, keepdims=True)
    require(bool((size > 1e-6).all()), "A swept tube's normal runs along its path")
    normal = normal / size
    binormal = np.cross(tangent, normal)
    across, through = oval(2.0 * math.pi * np.arange(sides) / sides, squareness)
    # Each ring runs from the binormal towards the normal: anticlockwise, seen looking along the path, as ``loft`` asks.
    rings = (path[:, None, :] + (half_width[:, None] * across[None, :])[..., None] * binormal[:, None, :]
             + (half_thickness[:, None] * through[None, :])[..., None] * normal[:, None, :])
    if closed:
        return loft(rings, closed=True)
    return loft(rings, ends=np.stack([path[0], path[-1]]) if ends is None else np.asarray(ends, dtype=np.float64).reshape(2, 3))


def lathe(base, direction, offsets, radii, sides=16, ends=None):
    """A solid of revolution about the line through ``base`` along the unit ``direction``: ``radii`` at ``offsets``,
    which follow one another along it; offsets out of order would fold the solid back through itself. Two neighbouring
    offsets may be one, with two different radii there, for a flat step in the solid's outline; but not three, where the
    tube swept round them would double back, nor the first two or the last two, round which its ends are closed."""
    direction = np.asarray(direction, dtype=np.float64)
    offsets, radii = np.asarray(offsets, dtype=np.float64), np.asarray(radii, dtype=np.float64)
    steps = np.diff(offsets) if offsets.ndim == 1 else np.zeros(0)
    require(offsets.ndim == 1 and offsets.shape == radii.shape and len(offsets) >= 2 and bool(np.all(steps >= 0.0))
            and steps[0] > 0.0 and steps[-1] > 0.0 and not bool(np.any((steps[1:] == 0.0) & (steps[:-1] == 0.0)))
            and bool(np.all(np.diff(radii)[steps == 0.0] != 0.0)),
            "A solid turned about a line needs its radii at two offsets or more, one after another along it")
    side = np.cross(direction, UP if abs(float(direction @ UP)) < 0.9 else LEFT)
    path = np.asarray(base, dtype=np.float64) + offsets[:, None] * direction
    return sweep(path, side, radii, radii, sides=sides, ends=ends)


def band(base, direction, offsets, radii, sides=16):
    """A ring turned about the line through ``base`` along the unit ``direction``, as a ferrule is round a rod: its
    section is the closed polygon of the points ``radii`` from that line at ``offsets`` along it, which runs along its
    outside towards ``direction`` and back along its inside. Every radius must be positive: a section that reaches the
    line makes a solid of revolution (``lathe``)."""
    direction = np.asarray(direction, dtype=np.float64)
    offsets, radii = np.asarray(offsets, dtype=np.float64), np.asarray(radii, dtype=np.float64)
    require(abs(float(np.linalg.norm(direction)) - 1.0) < 1e-9, "A band's axis must be a unit vector")
    require(offsets.shape == radii.shape and offsets.ndim == 1 and len(offsets) >= 3, "A band's section needs three corners or more")
    require(bool((radii > 0.0).all()), "A band's section must keep off its axis")
    # Its outline closed: no two of its edges that do not share a corner may meet, or the band would pass through itself.
    outline = np.stack([offsets, radii], axis=1)
    closed = np.concatenate([outline, outline[:1]])
    require(bool(np.all(np.linalg.norm(np.diff(closed, axis=0), axis=1) > 0.0)), "A band's section needs its corners apart")
    edges = len(outline)
    away = np.abs(np.arange(edges)[:, None] - np.arange(edges)[None, :])
    require(bool(np.all(segment_gaps(closed, closed)[(away > 1) & (away < edges - 1)] > 0.0)), "A band's section must not cross itself")
    # Twice the signed area the section encloses, drawn with its offsets to the right and its radii up: positive where it
    # runs anticlockwise round that area. Running along its outside to the right and back along its inside, as the
    # docstring says, it runs clockwise, and the sum is negative.
    area = float(np.sum(offsets * np.roll(radii, -1) - np.roll(offsets, -1) * radii))
    require(area < 0.0, "A band's section must run along its outside towards its axis' direction")
    side = np.cross(direction, UP if abs(float(direction @ UP)) < 0.9 else LEFT)
    side = side / np.linalg.norm(side)
    binormal = np.cross(direction, side)
    angle = 2.0 * math.pi * np.arange(sides) / sides
    round_line = np.cos(angle)[:, None] * binormal + np.sin(angle)[:, None] * side
    rings = (np.asarray(base, dtype=np.float64) + offsets[:, None, None] * direction
             + radii[:, None, None] * round_line[None, :, :])
    return loft(rings, closed=True)


def ball(centre, radius, axis=UP, sides=16, rings=12):
    """A sphere about ``centre``, its poles on ``axis``."""
    polar = np.linspace(0.0, math.pi, rings + 2)[1:-1]
    centre, axis = np.asarray(centre, dtype=np.float64), np.asarray(axis, dtype=np.float64)
    return lathe(centre, axis, -radius * np.cos(polar), radius * np.sin(polar), sides=sides,
                 ends=(centre - radius * axis, centre + radius * axis))


def holds(radius, wire, through, what):
    """Refuses ``what``, a ring of round wire ``radius`` to the middle of its ``wire``, whose hole is too small for the
    wires of the radii ``through`` that pass through it, one resting on the next."""
    require(radius - wire >= sum(through), f"{what} is too small for what passes through it")


def ring(centre, radius, wire, first, second, step, sides=10, least=24):
    """A round wire of radius ``wire`` bent into a circle of ``radius`` about ``centre``, in the plane of the unit
    vectors ``first`` and ``second``: its points ``step`` apart round it and ``least`` of them at least, ``sides``
    round the wire."""
    require(radius > wire > 0.0, "A ring's wire must be thinner than the ring is wide, so that it has a hole")
    require(0.0 < step < math.inf, "The points round a ring need a step between them")
    count = max(least, int(math.ceil(2.0 * math.pi * radius / step)))
    angle = 2.0 * math.pi * np.arange(count) / count
    path = centre + radius * (np.cos(angle)[:, None] * first + np.sin(angle)[:, None] * second)
    return sweep(path, np.cross(first, second), wire, wire, sides=sides, closed=True)


def flat(strokes, origin, first, second, thickness, sides=12):
    """Strips of the openwork ``strokes``, drawn in the plane of the unit vectors ``first`` and ``second`` through
    ``origin``: their widths lie in that plane and their ``thickness`` across it, and each is ``sides`` points round."""
    normal = np.cross(first, second)
    return Mesh.join([sweep(origin + stroke.path[:, :1] * first + stroke.path[:, 1:] * second, normal, 0.5 * stroke.width,
                            0.5 * thickness, sides=sides, closed=stroke.closed, squareness=FLAT) for stroke in strokes])


def circle(centre, radius, step, least=24):
    """A closed polyline round ``centre`` (2,), anticlockwise from its right: its points ``step`` apart and ``least``
    of them at least."""
    require(0.0 < step < math.inf, "The points round a circle need a step between them")
    count = max(least, int(math.ceil(2.0 * math.pi * radius / step)))
    angle = 2.0 * math.pi * np.arange(count) / count
    return np.asarray(centre, dtype=np.float64) + radius * np.stack([np.cos(angle), np.sin(angle)], axis=1)


def mirrored(strokes):
    """``strokes`` and their mirror images across the vertical line through the origin."""
    flipped = [Stroke(stroke.path * np.array([-1.0, 1.0]), stroke.width, stroke.closed) for stroke in strokes]
    return list(strokes) + flipped


def _polyline(points):
    """``points`` (N, 2) as a polyline in a plane, refused unless there are two or more, each apart from the next."""
    line = np.asarray(points, dtype=np.float64)
    require(line.ndim == 2 and line.shape[1] == 2 and len(line) >= 2, "A strip's line needs two points or more in a plane")
    require(bool(np.all(np.linalg.norm(np.diff(line, axis=0), axis=1) > 0.0)), "The points along a strip must lie apart")
    return line


def _stretches(count, against):
    """The stretches of ``count`` segments, (first, after the last), that ``apart`` and ``untangled`` measure at a time
    against ``against`` segments, so that no more than ``PAIRS`` pairs are measured at once."""
    size = max(1, PAIRS // against)
    return [(start, min(start + size, count)) for start in range(0, count, size)]


def _side(a, b, c):
    """Twice the signed area of the triangles ``a``, ``b``, ``c`` in a plane: positive where they turn anticlockwise."""
    return (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0])


def _to_segment(point, start, stop):
    """How far each ``point`` lies from the segment from ``start`` to ``stop``, in a plane; one of no length is its start."""
    step = stop - start
    length = np.sum(step * step, axis=-1)
    share = np.clip(np.sum((point - start) * step, axis=-1) / np.where(length > 0.0, length, 1.0), 0.0, 1.0)
    return np.linalg.norm(point - (start + share[..., None] * step), axis=-1)


def segment_gaps(first, second):
    """How near each segment of the polyline ``first`` (N, 2) in a plane comes to each segment of ``second`` (M, 2): an
    (N - 1, M - 1) array, nought where two cross or touch. Two segments that do not cross come nearest at an end of one
    of them."""
    first, second = _polyline(first), _polyline(second)
    p, q, r, s = first[:-1, None], first[1:, None], second[None, :-1], second[None, 1:]
    crossing = (_side(p, q, r) * _side(p, q, s) < 0.0) & (_side(r, s, p) * _side(r, s, q) < 0.0)
    return np.where(crossing, 0.0, np.minimum(np.minimum(_to_segment(p, r, s), _to_segment(q, r, s)),
                                              np.minimum(_to_segment(r, p, q), _to_segment(s, p, q))))


def line_distance(mesh, point, direction):
    """How near the line through ``point`` along ``direction`` comes to the faces of ``mesh``, each fan-triangulated as
    it is drawn: nought where it passes through one. Seen along the line, each triangle lies in the plane square to it
    and the line is the one point ``point`` of that plane: the triangle's distance is that point's from its outline, or
    nought inside it. A triangle seen edge-on is its outline alone."""
    direction = np.asarray(direction, dtype=np.float64)
    length = float(np.linalg.norm(direction))
    require(math.isfinite(length) and length > 0.0, "A line needs a finite direction")
    along = direction / length
    first = np.cross(along, LEFT if abs(float(along @ LEFT)) < 0.9 else UP)
    first = first / np.linalg.norm(first)
    second = np.cross(along, first)
    offset = np.asarray(mesh.points, dtype=np.float64) - np.asarray(point, dtype=np.float64)
    seen = np.stack([offset @ first, offset @ second], axis=1)[fit.triangulate(mesh.loops, mesh.starts)]
    a, b, c = seen[:, 0], seen[:, 1], seen[:, 2]
    here = np.zeros_like(a)
    turns = np.stack([_side(a, b, here), _side(b, c, here), _side(c, a, here)])
    inside = (_side(a, b, c) != 0.0) & (np.all(turns >= 0.0, axis=0) | np.all(turns <= 0.0, axis=0))
    outline = np.minimum(np.minimum(_to_segment(here, a, b), _to_segment(here, b, c)), _to_segment(here, c, a))
    return float(np.where(inside, 0.0, outline).min())


def apart(first, second):
    """How near two polylines in a plane, (N, 2) and (M, 2), come to each other: nought where they cross. The segments
    of ``first`` are measured a stretch at a time, so that a long strip takes memory as it is long, not as its square."""
    first, second = _polyline(first), _polyline(second)
    return min(float(segment_gaps(first[start:stop + 1], second).min()) for start, stop in _stretches(len(first) - 1, len(second) - 1))


def untangled(path, half_widths, what, closed=False):
    """Refuses ``what``, a strip drawn flat along the polyline ``path`` (N, 2), ``half_widths`` wide either side of it at
    each point (or once for all), that would not show as a strip. Where it bends tighter than half its width, the inside
    of the bend folds over itself: the circle through any three neighbouring points must be wider than the strip there.
    And where it comes back to itself it would run through itself: two segments of its line further apart along it than
    twice their half-widths together, the wider of each one's ends', must keep further apart than their half-widths
    together. That takes each segment for a stretch of strip with round ends, which reach past the strip's square-cut ends
    and round the outsides of its bends, and so it refuses some strips that would just keep clear of themselves. A strip
    that ``closed`` on itself runs on from its last point to its first. Its segments are measured a stretch at a time, as
    ``apart`` measures them."""
    path = np.asarray(path, dtype=np.float64)
    half = np.asarray(half_widths, dtype=np.float64)
    require(path.ndim == 2 and path.shape[1] == 2 and len(path) >= 2 and (half.ndim == 0 or half.shape == (len(path),))
            and bool(np.all(half > 0.0)), "A strip needs two points or more along it, and a width")
    half = np.broadcast_to(half, (len(path),))
    line = _polyline(np.concatenate([path, path[:1]]) if closed else path)
    # The circle through three points a, b and c has the radius |ab| |bc| |ca| / (4 * the triangle's area).
    if closed:
        a, b, c, middle = np.roll(path, 1, axis=0), path, np.roll(path, -1, axis=0), half
    else:
        a, b, c, middle = path[:-2], path[1:-1], path[2:], half[1:-1]
    product = np.linalg.norm(b - a, axis=1) * np.linalg.norm(c - b, axis=1) * np.linalg.norm(a - c, axis=1)
    twice_area = np.abs((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0])
    require(bool(np.all(product > 2.0 * twice_area * middle)), f"{what} would bend tighter than half its width")
    ends = np.concatenate([half, half[:1]]) if closed else half
    reach = np.maximum(ends[:-1], ends[1:])                 # each segment's half-width, the wider of its ends'
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    count = len(line) - 1
    for start, stop in _stretches(count, count):
        # How far along the strip from the end of segment i the start of a later segment j lies; round the far side of
        # one that closes on itself, too.
        along = arc[None, :-1] - arc[start + 1:stop + 1, None]
        if closed:
            along = np.minimum(along, arc[-1] - arc[None, 1:] + arc[start:stop, None])
        both = reach[start:stop, None] + reach[None, :]
        later = np.arange(count)[None, :] > np.arange(start, stop)[:, None]
        far = later & (along > 2.0 * both)
        gaps = segment_gaps(line[start:stop + 1], line)
        require(bool(np.all(gaps[far] > both[far])), f"{what} would run back into itself")


def tassel(top, length, top_radius, end_radius, count, thread, rng, points=16):
    """Silk threads hanging straight down from ``top``, the middle of the cap they are gathered under.

    The bundle is ``top_radius`` in radius under the cap and widens a little towards its cut ends, to ``end_radius``,
    which are trimmed to between 96% and all of ``length`` below ``top``. Each thread wanders a little round the
    bundle and stays inside it.
    """
    top = np.asarray(top, dtype=np.float64)
    angle = rng.uniform(0.0, 2.0 * math.pi, count)
    spread = np.sqrt(rng.uniform(0.0, 1.0, count))
    cut = length * (1.0 - 0.04 * rng.uniform(size=count))
    t = np.linspace(0.0, 1.0, points)
    bundle = top_radius + (end_radius - top_radius) * smoothstep(t, 0.0, 0.7)
    turned = angle[:, None] + 0.3 * rng.normal(0.0, 1.0, (count, 1)) * t[None, :]
    out = (spread[:, None] * bundle[None, :])[..., None] * np.stack([np.cos(turned), np.sin(turned), np.zeros_like(turned)], axis=-1)
    positions = top + out - (cut[:, None] * t[None, :])[..., None] * UP
    return Threads(positions=positions, radii=np.linspace(thread, 0.8 * thread, points))


def drop(hook, hold, style, scale, rng, step=STEP, sides=10, least=24, round_sides=16, round_rings=12):
    """What hangs from a level wire running along X (the wearer's left) whose middle passes through ``hook``, ``hold``
    metres thick above and below it: the first ring stands square to that wire, in the plane of up and ahead, loops round
    it and rests its inner edge on the wire's top.

    Returns the silver (rings, bead pin, silver bead and cap) as one mesh, the bead, and the tassel's threads. The link
    rings' points are ``step`` apart at life size: as finely as the rest of the silverwork unless the drop's maker has a
    budget of polygons to keep to; ``least`` of them round a ring at least, and ``sides`` round its wire. The cap has
    ``round_sides`` round it, as the spacer and the bead have, ``round_rings`` rings down them.
    """
    hook = np.asarray(hook, dtype=np.float64)
    radius, wire, step = style.ring * scale, style.wire * scale, step * scale
    inner = radius - wire
    # Each ring's hole holds the wire above it, the first's the wire it hangs from, and, below it, the top of the next
    # ring.
    for index in range(style.rings):
        holds(radius, wire, [hold if index == 0 else wire] + ([wire] if index < style.rings - 1 else []),
              "The first ring" if index == 0 else "A ring of a drop")
    centre = hook + (hold - inner) * UP
    silver = []
    for index in range(style.rings):
        # The first ring is square to the wire it hangs from; each further one is square to the ring above it.
        silver.append(ring(centre, radius, wire, UP, AHEAD if index % 2 == 0 else LEFT, step, sides=sides, least=least))
        if index < style.rings - 1:
            centre = centre - 2.0 * inner * UP
    eye = centre - inner * UP                       # the inner edge of the last ring, where the bead pin hangs
    spacer = eye - (2.0 * wire + style.gap * scale + style.spacer * scale) * UP
    bead = spacer - (style.spacer + style.bead) * scale * UP
    cap_top = bead - style.bead * scale * UP
    cap_height = 1.1 * style.cap * scale
    rim = cap_top - cap_height * UP
    depth = np.linspace(0.04, 1.0, 10) * cap_height
    radii = style.cap * scale * np.sin(0.5 * math.pi * depth / cap_height) ** 0.6
    # The threads begin this far up inside the cap from its rim. There every one lies inside the polygons round the cap,
    # whose faces lie inside its round by the cosine of half the angle each spans, so that none shows through the cap.
    tucked = 0.3 * cap_height
    require((style.tassel_top + style.thread) * scale
            <= float(np.interp(cap_height - tucked, depth, radii)) * math.cos(math.pi / round_sides),
            "A tassel's threads must begin inside its cap")
    silver.append(lathe(eye - wire * UP, -UP, np.array([0.0, float((eye - wire * UP - cap_top) @ UP) + 0.5 * cap_height]),
                        np.full(2, 0.6 * wire), sides=8))
    silver.append(ball(spacer, style.spacer * scale, sides=round_sides, rings=round_rings))
    silver.append(lathe(cap_top, -UP, depth, radii, sides=round_sides, ends=(cap_top, rim)))
    threads = tassel(rim + tucked * UP, style.tassel * scale + tucked, style.tassel_top * scale,
                     style.tassel_end * scale, style.threads, style.thread * scale, rng)
    return Mesh.join(silver), ball(bead, style.bead * scale, sides=round_sides, rings=round_rings), threads
