"""Shapes and places of the heroine's silver hair ornaments and earrings, in plain numpy.

Both reference paintings show the same silverwork, with cyan beads and silk tassels:

- a long straight pin through the top knot, running across the head, each end curled into a flat scroll; a short
  string of links, a bead and a tassel hangs from the end on the subject's left;
- a small openwork crown on the front of the knot, held by the pin, which passes through an eyelet at each of its ends;
- an earring from each lobe: a hoop through the lobe, an openwork medallion, a bead and a short tassel.

They are built here as polygons and strands from the building blocks of ``lib/silverwork.py``; ``lib/ornaments.py``
makes them into objects with their materials.
Lengths are metres at life size and are multiplied by the head's ``scale``. The subject's left is +X, the face looks
down -Y and +Z is up. What hangs, hangs straight down.
"""
import math
from dataclasses import dataclass

import numpy as np

from .paths import require
from .silverwork import (AHEAD, FLAT, LEFT, SMOOTH, SPACING_TABLE, UP, Drop, Finish, Mesh, Piece, Stroke, ball, budget, circle, curl,
                         drop, faces, flat, interpolated, lathe, line_distance, mirrored, ring, spacing, sweep)

SEED = 20261120
# How finely the ornaments are drawn, as the plan's first level of detail lets them be (journal 185): as drawn at life
# size, their points lie no more than STEP apart along each strip and round each ring's or circle's wire, and where a
# strip bends its chords turn by no more than TURNING where they meet; a ring or a circle has LEAST points round it at
# least, so that the smallest turn by more between two of them. SIDES points go round a strip or a wire, ROUND round a
# ball, a knob, the rod and a tassel's cap, and ROUND_RINGS rings down a ball; the rod, straight but for its turned
# collars, has its points up to 4 STEP apart along it, and a quarter of STEP at those. Drawn at the silverwork's own
# grain (0.25 mm, 12 points round a strip) they took 83,760 triangles, some 46 to each pixel of the crown at the dialogue
# camera, 1.26 m away.
STEP = 0.0010
TURNING = math.radians(15.0)
SIDES = 6
LEAST = 12
ROUND = 10
ROUND_RINGS = 6
# The ornaments' triangles together, at most, as the plan's first level of detail allots them (journals 185 and 186):
# enough for every knot they are made for (KNOT). On a grid of those knots, every 2 mm of radius and 4 mm of
# half-height, leaning from 10 degrees forward to 40 back, the ones the other checks keep draw 18,368 at most, on a knot
# of 60 mm by 24 leaning back 25 degrees; on the head's knots they draw 17,264 (the groom checks' knot) and 17,024
# (look development's).
FACES = 18_500
# The same, as a drop (``silverwork.drop``) is given them.
DROP_GRAIN = {"step": STEP, "sides": SIDES, "least": LEAST, "round_sides": ROUND, "round_rings": ROUND_RINGS}
# The radius and the half-height, in metres at life size, of the top knots the ornaments are made for.
KNOT = (0.020, 0.060)
# The two sides of the head: which way along X each lies, and its name.
_SIDES = {"L": (1.0, "left"), "R": (-1.0, "right")}


@dataclass(frozen=True)
class PinStyle:
    """The hairpin, 发簪. Lengths are metres at life size.

    In both paintings it is about two and a half times as long as the knot is wide and reaches well past both its sides.
    """
    length: float = 0.195               # from the outer edge of one scroll to that of the other
    rod: float = 0.0015                 # radius of the rod
    scroll: float = 0.021               # diameter of the circle each scroll fits in, round the centre it winds about;
    #                                     the strip's outer edge touches that circle where it leaves the rod
    turns: float = 1.6                  # how far each scroll winds
    eye: float = 0.0025                 # how far from that centre the scroll ends
    strip: tuple = (0.0026, 0.0015)     # width of a scroll's strip where it leaves the rod and where it ends
    flat: tuple = (0.0018, 0.0012)      # its thickness, front to back, at the same places
    knob: float = 0.0022                # radius of the knob where the rod meets each scroll
    collar_inset: float = 0.012         # how far inside each knob the turned collar sits
    collar: float = 0.0026              # radius of the collar's bead
    collar_length: float = 0.0045       # length of the collar's bead
    collar_ring: float = 0.0020         # radius of the thin ring on either side of the bead
    collar_gap: float = 0.0007          # from each end of the bead to the middle of the ring beside it
    collar_ring_length: float = 0.0009
    drop: Drop = Drop(ring=0.0020, rings=2, wire=0.0004, gap=0.0008, spacer=0.0013, bead=0.0035, cap=0.0022,
                      tassel=0.047, tassel_top=0.0017, tassel_end=0.0038, threads=540, thread=0.00009)


@dataclass(frozen=True)
class CrownStyle:
    """The small openwork crown, 发冠, on the front of the knot. Lengths are metres at life size."""
    span: float = 60.0                  # degrees round the knot's axis from the crown's middle to the eyelet at each end
    foot: float = 120.0                 # degrees from the top of the knot to the middle of the crown's lower edge
    middle: float = 0.018               # height in the middle, up the knot's axis
    side: float = 0.009                 # height at each end
    peak: float = 1.6                   # how sharply the top edge rises to the middle
    rounding: float = 0.0010            # how far either side of the middle the top edge's peak is rounded off
    lift: float = 0.0025                # how far the inner face stands off the squashed sphere the knot's hair winds round
    thickness: float = 0.0010
    band: float = 0.0030                # width of the band along the foot
    rim: float = 0.0019                 # width of the rim along the top edge
    lace: float = 0.0015                # width of the scrolls inside
    eyelet: float = 0.0034              # radius of each eyelet, to the middle of its strip
    # The scrolls of the openwork on the subject's left; the right has their mirror images. Each leaves the band at a
    # distance from the middle, in a direction (degrees from across), runs a length, winds by an angle (degrees,
    # counterclockwise positive) and winds harder towards its eye by a power. The first, from the middle, is half of the
    # cloud scroll under the peak, which its mirror image completes like a heart; the rest are smaller towards the eyelet.
    scrolls: tuple = ((0.0, 35.0, 0.021, 330.0, 2.6), (0.0075, 64.0, 0.024, -330.0, 2.3), (0.0195, 64.0, 0.015, -330.0, 2.3),
                      (0.0275, 64.0, 0.0105, -320.0, 1.9))


@dataclass(frozen=True)
class EarringStyle:
    """Each earring, 耳坠. Lengths are metres at life size."""
    pierce: float = 0.0025              # how far above the lowest point of the lobe the hoop passes through it
    hoop: float = 0.0028                # radius of the hoop, to the middle of its wire
    hoop_wire: float = 0.00045
    link: float = 0.0013                # radius of the ring between the hoop and the medallion
    link_wire: float = 0.00035
    bail: float = 0.0008                # radius of the small rings soldered to the top and the bottom of the medallion
    bail_wire: float = 0.0003
    medallion: float = 0.0125           # outer diameter of the medallion
    frame: float = 0.0013               # width of its round frame
    lace: float = 0.0008                # width of the lens and the bar inside the frame
    lens: float = 0.62                  # how far the lens bulges, as a share of the frame's inner radius
    boss: float = 0.0010                # radius of the silver bead at the medallion's centre
    thickness: float = 0.0010
    drop: Drop = Drop(ring=0.0012, rings=1, wire=0.0003, gap=0.0006, spacer=0.0010, bead=0.0025, cap=0.0016,
                      tassel=0.025, tassel_top=0.0012, tassel_end=0.0026, threads=260, thread=0.00008)


@dataclass(frozen=True)
class Frame:
    """The top knot's own axes and size: ``axis`` up through the knot, ``across`` level towards the subject's left, and
    ``ahead`` towards the face, square to both."""
    centre: np.ndarray
    across: np.ndarray
    ahead: np.ndarray
    axis: np.ndarray
    radius: float           # of the squashed sphere the knot's hair winds round, across its axis
    height: float           # its half-height along the axis

    @staticmethod
    def of(bun, scale):
        """The frame of ``bun``, a ``groom.Knot`` on a head ``scale`` times life size. A knot whose axis leans more than
        60 degrees from upright or to one side at all, or whose size at life size is outside ``KNOT``, is refused."""
        centre = np.asarray(bun.centre, dtype=np.float64)
        axis = np.asarray(bun.axis, dtype=np.float64)
        require(centre.shape == (3,) and axis.shape == (3,), "The knot's centre and axis must be single points in space")
        require(bool(np.isfinite(centre).all() and np.isfinite(axis).all()), "The knot's centre and axis must be finite")
        require(abs(float(np.linalg.norm(axis)) - 1.0) < 1e-9, "The knot's axis must be a unit vector")
        require(float(axis @ UP) > 0.5, "The knot's axis leans more than 60 degrees from upright: it is not a top knot")
        require(abs(float(axis @ LEFT)) < 1e-9,
                "The knot's axis leans to one side; the ornaments are made for a knot that leans only forward or back")
        life = (float(bun.radius) / scale, float(bun.height) / scale)
        require(all(KNOT[0] <= size <= KNOT[1] for size in life),
                f"The knot's radius and half-height are {life[0] * 1000:.1f} and {life[1] * 1000:.1f} mm at life size; "
                f"the ornaments are made for {KNOT[0] * 1000:.0f} to {KNOT[1] * 1000:.0f} mm")
        return Frame(centre=centre, across=LEFT.copy(), ahead=np.cross(LEFT, axis), axis=axis,
                     radius=float(bun.radius), height=float(bun.height))

    def shell(self, radius, height, angle, along):
        """Points and outward normals on a squashed sphere of ``radius`` and half-height ``height`` about the knot's
        centre, ``angle`` radians round the axis from straight ahead towards the subject's left and ``along`` metres up it."""
        angle, along = np.asarray(angle, dtype=np.float64), np.asarray(along, dtype=np.float64)
        reach = radius * np.sqrt(1.0 - (along / height) ** 2)
        out = np.cos(angle)[..., None] * self.ahead + np.sin(angle)[..., None] * self.across
        points = self.centre + reach[..., None] * out + along[..., None] * self.axis
        normals = (reach / radius ** 2)[..., None] * out + (along / height ** 2)[..., None] * self.axis
        return points, normals / np.linalg.norm(normals, axis=-1, keepdims=True)


@dataclass(frozen=True)
class Seat:
    """Where the crown sits on the knot: on the squashed sphere through the middle of its thickness. The line its foot
    is drawn from runs level across the head however far the knot leans back, as in both paintings; the metal's lowest
    edge follows it to within about 0.3 mm, since the strips are laid out up the knot's axis rather than over its
    curve. Heights are metres up the knot's axis from its centre."""
    frame: Frame
    radius: float           # half-axes of that sphere
    height: float
    level: float            # how far the foot lies above the knot's centre, straight up
    crossing: float         # height of the eyelets' centres, where the pin passes through
    reach: float            # distance of the eyelets' centres from the knot's axis
    half: float             # length of the arc at that distance from the crown's middle to each eyelet

    @staticmethod
    def of(frame, scale, style=CrownStyle()):
        grow = (style.lift + 0.5 * style.thickness) * scale
        radius, height = frame.radius + grow, frame.height + grow
        polar = math.radians(style.foot)
        level = radius * math.sin(polar) * float(frame.ahead @ UP) + height * math.cos(polar) * float(frame.axis @ UP)
        require(abs(float(_foot(frame, radius, height, level, 0.0)) - height * math.cos(polar)) < 1e-9 * height,
                "The crown's foot cannot lie level where its style puts it on a knot that leans this far forward")
        span = math.radians(style.span)
        crossing = float(_foot(frame, radius, height, level, span)) + 0.5 * style.side * scale
        require(abs(crossing) < height, "The crown's eyelets would stand above the knot")
        reach = radius * math.sqrt(1.0 - (crossing / height) ** 2)
        return Seat(frame=frame, radius=radius, height=height, level=level, crossing=crossing, reach=reach, half=reach * span)

    def foot(self, angle):
        """Height up the knot's axis of the line the crown's foot is drawn from, ``angle`` radians round from its middle."""
        return _foot(self.frame, self.radius, self.height, self.level, angle)


def _foot(frame, radius, height, level, angle):
    """Where the level plane ``level`` above the knot's centre crosses the line down the squashed sphere of ``radius``
    and ``height`` from its top over its front to its bottom, ``angle`` radians round the axis from straight ahead.
    Returns the height of the crossing up the axis; where the line crosses the plane twice, the one where it runs
    downward through it."""
    # The point at polar angle p from the top lies sin(p) * across + cos(p) * along above the centre, which is
    # hypot(across, along) * sin(p + atan2(along, across)).
    across = radius * np.cos(angle) * float(frame.ahead @ UP)
    along = height * float(frame.axis @ UP)
    reach = np.hypot(across, along)
    require(bool(np.all(np.abs(level) < reach)), "The crown's foot would leave the knot")
    polar = math.pi - np.arcsin(level / reach) - np.arctan2(along, across)
    require(bool(np.all((polar > 0.0) & (polar < math.pi))), "The crown's foot would pass under the knot")
    return height * np.cos(polar)


def lobes(points, ears):
    """The bottom of each earlobe: ``{"L": point, "R": point}``, the lowest vertex of each ear.

    ``points`` are the posed vertices (V, 3) and ``ears`` the ear region's weight at every vertex. A vertex belongs
    to an ear where its weight is over one half, to the left ear on the subject's left (+X) and to the right on -X.
    """
    points, ears = np.asarray(points, dtype=np.float64), np.asarray(ears, dtype=np.float64)
    require(points.ndim == 2 and points.shape[1] == 3, "Points must be (V, 3)")
    require(ears.shape == (len(points),), "Ear weights must cover every vertex")
    require(bool(np.isfinite(points).all() and np.isfinite(ears).all()), "Points and ear weights must be finite")
    ear = ears > 0.5
    require(not bool((ear & (points[:, 0] == 0.0)).any()), "An ear vertex lies on the midline, where it belongs to neither ear")
    result = {}
    for side, (sign, name) in _SIDES.items():
        own = np.nonzero(ear & (sign * points[:, 0] > 0.0))[0]
        require(len(own) > 0, f"The head has no {name} ear to hang an earring from")
        result[side] = points[own[np.argmin(points[own, 2])]].copy()
    return result


def spiral(outer, inner, turns, step, turning):
    """The pin's scroll in its own plane: from the origin it rises, curls over the top towards +x and winds in about
    (``outer``, 0), ``turns`` times round, to ``inner`` from that centre. It closes in slowly at first, so that the
    outer turn is the roundest. Returns its points (N, 2), spaced along it by length and turn (``silverwork.spacing``):
    no two neighbours more than ``step`` apart along it, and its chords turning by no more than ``turning`` radians
    where they meet. Also returns how far along its winding each point lies (N,), from 0 at the origin to 1 at its eye."""
    require(0.0 < inner < outer and turns > 0.0, "A scroll winds inward from its outer radius")
    swept = 2.0 * math.pi * turns
    share = np.linspace(0.0, 1.0, SPACING_TABLE)
    radius = outer - (outer - inner) * share ** 1.3
    angle = math.pi - swept * share
    table = np.stack([outer + radius * np.cos(angle), radius * np.sin(angle)], axis=1)
    at = spacing(table, step, turning)
    return interpolated(table, at), at / (SPACING_TABLE - 1)


def scroll(outward, up, style, scale):
    """One end of the pin, its rod ending at the origin: the spiral in the plane of the unit vectors ``outward`` and
    ``up``, its strip's width in that plane and its thickness square to it. Also returns the point of the outer turn's
    lowest part and the strip's half-width there, where a drop can hang."""
    k = scale
    outer = 0.5 * (style.scroll - style.strip[0]) * k
    plane, t = spiral(outer, style.eye * k, style.turns, STEP * k, TURNING)
    width = (style.strip[0] + (style.strip[1] - style.strip[0]) * t) * k
    thickness = (style.flat[0] + (style.flat[1] - style.flat[0]) * t) * k
    path = plane[:, :1] * outward + plane[:, 1:] * up
    mesh = sweep(path, np.cross(outward, up), 0.5 * width, 0.5 * thickness, sides=SIDES, squareness=FLAT)
    first_turn = np.nonzero(t <= 1.0 / style.turns)[0]
    lowest = first_turn[np.argmin(plane[first_turn, 1])]
    return mesh, path[lowest], 0.5 * width[lowest]


def _rod(style, joint, scale):
    """Offsets along the pin from its middle and the rod's radius there: plain, with a turned collar inside each end,
    a bead between two thin rings. The plain rod is sampled sparsely and each collar finely, so that it keeps its round
    profile."""
    k = scale
    half = 0.5 * style.collar_length * k
    ring_middle, ring_half = half + style.collar_gap * k, 0.5 * style.collar_ring_length * k
    reach = ring_middle + ring_half + STEP * k
    middles = [sign * (joint - style.collar_inset * k) for sign in (-1.0, 1.0)]
    sparse = np.linspace(-joint, joint, int(math.ceil(2.0 * joint / (4.0 * STEP * k))) + 1)
    # The sparse samples keep half their spacing clear of each collar's fine ones.
    plain = np.all([np.abs(sparse - middle) > reach + 2.0 * STEP * k for middle in middles], axis=0)
    fine = [np.linspace(middle - reach, middle + reach, int(math.ceil(2.0 * reach / (0.25 * STEP * k))) + 1) for middle in middles]
    offsets = np.sort(np.concatenate([sparse[plain]] + fine))
    radius = np.full(len(offsets), style.rod * k)
    for middle in middles:
        for centre, extent, size in ((middle, half, style.collar), (middle - ring_middle, ring_half, style.collar_ring),
                                     (middle + ring_middle, ring_half, style.collar_ring)):
            inside = np.abs(offsets - centre) < extent
            radius[inside] = np.maximum(radius[inside], size * k * np.sqrt(1.0 - ((offsets[inside] - centre) / extent) ** 2))
    return offsets, radius


def pin_line(bun, scale, crown_style=CrownStyle()):
    """Where the pin runs: the point at its middle and its unit direction, towards the subject's left.

    The pin holds the crown: it passes through the eyelets at the crown's two ends, which puts it in front of the
    knot's centre and through the knot's hair. Square to the knot's axis and level across the head, it is horizontal
    when the head is level.
    """
    frame = Frame.of(bun, scale)
    seat = Seat.of(frame, scale, crown_style)
    ahead = seat.reach * math.cos(math.radians(crown_style.span))
    require((ahead / frame.radius) ** 2 + (seat.crossing / frame.height) ** 2 < 0.8 ** 2, "The pin would not pass through the knot")
    return frame.centre + seat.crossing * frame.axis + ahead * frame.ahead, frame.across


def _pin(bun, scale, style, crown_style):
    """The pin's middle and its direction (``pin_line``), the scroll at each end by the side it points to (``scroll``:
    its mesh, the hook the drop hangs from and the hook's half thickness) and how far each end lies from the middle."""
    middle, direction = pin_line(bun, scale, crown_style)
    # The scrolls stand upright in the level pin's plane. They mirror each other, so the rod stops equally short of both ends.
    ends = {sign: scroll(sign * direction, UP, style, scale) for sign in (-1.0, 1.0)}
    joint = 0.5 * style.length * scale - float(np.max(ends[1.0][0].points @ direction))
    require(joint > 2.0 * style.collar_inset * scale, "The pin is too short for its scrolls and collars")
    return middle, direction, ends, joint


def drop_hook(bun, scale, style=PinStyle(), crown_style=CrownStyle()):
    """Where the drop at the pin's end on the subject's left hangs (``hairpin``): the middle of the hook's wire, which its
    first ring hangs round and about which it swings (``skeleton.drop_chain``)."""
    middle, direction, ends, joint = _pin(bun, scale, style, crown_style)
    return middle + joint * direction + ends[1.0][1]


def hairpin(bun, scale, rng, style=PinStyle(), crown_style=CrownStyle()):
    """The pin through the knot, with its two scrolls and the drop from the end on the subject's left."""
    middle, direction, ends, joint = _pin(bun, scale, style, crown_style)
    parts, hooks = [], {}
    for sign, (mesh, hook, hold) in ends.items():
        end = middle + sign * joint * direction
        parts += [Mesh(mesh.points + end, mesh.loops, mesh.starts),
                  ball(end, style.knob * scale, axis=direction, sides=ROUND, rings=ROUND_RINGS)]
        hooks[sign] = (end + hook, hold)
    offsets, radius = _rod(style, joint, scale)
    parts.append(lathe(middle, direction, offsets, radius, sides=ROUND))
    silver, bead, threads = drop(*hooks[1.0], style.drop, scale, rng, **DROP_GRAIN)
    parts.append(silver)
    return {"Hairpin": Piece(Mesh.join(parts), Finish.SILVER, SMOOTH), "Hairpin_Bead": Piece(bead, Finish.BEAD, SMOOTH),
            "Hairpin_Tassel": Piece(threads, Finish.SILK, None)}


def _crown_top(across, half, style, scale):
    """Height above the foot of the crown's top edge, ``across`` metres from its middle: ``style.middle`` there,
    falling to ``style.side`` at the eyelets ``half`` metres either side, its peak rounded so that the rim can bend
    over it."""
    rounding = style.rounding * scale
    # A rounded |across|: nought in the middle and one at the eyelets.
    share = (np.sqrt(np.square(across) + rounding ** 2) - rounding) / (math.hypot(half, rounding) - rounding)
    return (style.side + (style.middle - style.side) * np.clip(1.0 - share, 0.0, 1.0) ** style.peak) * scale


def crown_strokes(half, style, scale):
    """The crown's design, unrolled flat and drawn finely: strokes with x metres across from its middle (the subject's
    left positive) and y metres up the knot's axis from the foot, each a fine table of its line, which ``crown_lines``
    lays on the knot and spaces its points along. ``half`` is how far each eyelet's centre lies from the middle. The
    rim along the top edge comes first, its peak its middle row, then the band along the foot, then the openwork on the
    subject's left and its mirror image on the right."""
    k = scale
    side, eyelet, lace = style.side * k, style.eyelet * k, style.lace * k
    outward = np.linspace(0.0, half, SPACING_TABLE)
    across = np.concatenate([-outward[:0:-1], outward])
    rim = Stroke(np.stack([across, _crown_top(across, half, style, scale) - 0.5 * style.rim * k], axis=1), style.rim * k)
    rest = (style.band - 0.3 * style.lace) * k
    flank = [Stroke(curl((start * k, rest), math.radians(heading), length * k, math.radians(turn), tighten,
                         length * k / (SPACING_TABLE - 1), lace), lace)
             for start, heading, length, turn, tighten in style.scrolls]
    reach = max(float(np.max(stroke.path[:, 0])) for stroke in flank) + 0.5 * lace
    require(reach < half - eyelet - 0.5 * style.rim * k,
            "The crown's openwork does not fit between its eyelets: the knot is too small or leans forward too far")
    flank.append(Stroke(circle((half, 0.5 * side), eyelet, 2.0 * math.pi * eyelet / (SPACING_TABLE - 1), least=LEAST),
                        style.rim * k, closed=True))
    ends = half - eyelet
    band = Stroke(np.linspace([-ends, 0.5 * style.band * k], [ends, 0.5 * style.band * k], 2 * SPACING_TABLE - 1),
                  style.band * k)
    return [rim, band] + mirrored(flank)


@dataclass(frozen=True)
class Laid:
    """A strip of the crown as it is drawn on the knot: the points of its centre line (N, 3), the knot's outward unit
    normals there (N, 3), its width and whether it closes on itself."""
    path: np.ndarray
    normals: np.ndarray
    width: float
    closed: bool = False


def crown_lines(bun, scale, style=CrownStyle()):
    """The strips of the crown as drawn on the front of the knot, ``Laid``: each stroke of its design laid on the
    squashed sphere through the middle of its thickness, ``style.lift`` off the knot's own, and its points spaced along
    the line it makes there, so that as drawn they keep to the ornaments' grain. The design stretches as it is laid, and
    the more, the further the knot leans. The rim's peak is one of its points."""
    frame = Frame.of(bun, scale)
    seat = Seat.of(frame, scale, style)
    step = STEP * scale

    def laid(stroke, odd=False):
        angle = stroke.path[:, 0] / seat.reach
        along = seat.foot(angle) + stroke.path[:, 1]
        require(bool(np.all(along < 0.8 * seat.height)), "The crown would reach over the top of the knot")
        points, normals = frame.shell(seat.radius, seat.height, angle, along)
        if stroke.closed:
            at = spacing(points, step, closed=True, least=LEAST)
        else:
            at = spacing(points, step, TURNING, odd=odd)
        normals = interpolated(normals, at, stroke.closed)
        return Laid(interpolated(points, at, stroke.closed), normals / np.linalg.norm(normals, axis=1, keepdims=True),
                    stroke.width, stroke.closed)

    # The rim is symmetric about its peak, its middle row, so an odd number of points has the middle one there.
    rim, *rest = crown_strokes(seat.half, style, scale)
    return [laid(rim, odd=True)] + [laid(stroke) for stroke in rest]


def crown(bun, scale, style=CrownStyle()):
    """The openwork crown on the front of the knot, lying on its hair ``style.lift`` off the knot's squashed sphere."""
    meshes = [sweep(line.path, line.normals, 0.5 * line.width, 0.5 * style.thickness * scale, sides=SIDES, closed=line.closed,
                    squareness=FLAT) for line in crown_lines(bun, scale, style)]
    return {"Crown": Piece(Mesh.join(meshes), Finish.SILVER, SMOOTH)}


def medallion_strokes(style, scale):
    """The earring's medallion, drawn flat about its centre: a round frame, and inside it a lens drawn with two arcs
    from the top of the frame to its bottom, crossed by a bar along the same line."""
    k, step = scale, STEP * scale
    frame = 0.5 * (style.medallion - style.frame) * k
    inner = frame - 0.5 * style.frame * k
    lace = style.lace * k
    # Each arc runs through the top and the bottom of the frame's inside edge and bulges out to ``bulge``.
    bulge = style.lens * inner
    radius = 0.5 * (inner ** 2 + bulge ** 2) / bulge
    reach = math.atan2(inner, radius - bulge)
    # Each arc's points no more than ``step`` apart and twelve stretches at least, an even number of them, so that the
    # bulge is one of its points.
    angle = np.linspace(-reach, reach, 2 * max(6, int(math.ceil(reach * radius / step))) + 1)
    arc = np.stack([bulge - radius + radius * np.cos(angle), radius * np.sin(angle)], axis=1)
    end = inner + 0.2 * style.frame * k
    bar = np.linspace([0.0, -end], [0.0, end], int(math.ceil(2.0 * end / step)) + 1)
    return ([Stroke(circle((0.0, 0.0), frame, step, least=LEAST), style.frame * k, closed=True), Stroke(bar, lace)]
            + mirrored([Stroke(arc, lace)]))


def earring(lobe, side, scale, rng, style=EarringStyle()):
    """The earring hanging from ``lobe``, the lowest point of the ``side`` ("L" or "R") earlobe."""
    require(side in _SIDES, f"An earring hangs from the left lobe L or the right lobe R, not {side!r}")
    sign, name = _SIDES[side]
    lobe = np.asarray(lobe, dtype=np.float64)
    require(lobe.shape == (3,) and bool(np.isfinite(lobe).all()), f"The {name} lobe must be one finite point")
    require(sign * lobe[0] > 0.0, f"The {name} lobe must lie on the subject's {name}")
    k, step = scale, STEP * scale
    # The hoop passes through the lobe from its outer face to its inner one and hangs below it, facing the front. Its
    # hole holds the lobe below the piercing and, under the lobe, the top of the link. The link hangs round the bottom
    # of the hoop's wire and holds the bail on top of the medallion; the bail under it holds the drop. The openwork
    # meets the frame at its top and bottom, so nothing can pass round the frame itself there.
    require(2.0 * (style.hoop - style.hoop_wire) >= style.pierce - style.hoop_wire + 2.0 * style.link_wire,
            "The hoop is too small to go round both the lobe and the link")
    require(style.link - style.link_wire >= style.hoop_wire + style.bail_wire,
            "The link is too small to go round both the hoop and the bail")
    require(style.bail - style.bail_wire >= max(style.link_wire, style.drop.wire), "The bails are too small for the rings through them")
    hoop = lobe + (style.pierce - style.hoop) * k * UP
    silver = [ring(hoop, style.hoop * k, style.hoop_wire * k, LEFT, UP, step, sides=SIDES, least=LEAST)]
    link_inner = (style.link - style.link_wire) * k
    link = hoop - (style.hoop - style.hoop_wire) * k * UP - link_inner * UP
    silver.append(ring(link, style.link * k, style.link_wire * k, UP, AHEAD, step, sides=SIDES, least=LEAST))
    # Each bail's wire runs along the frame's outer edge, half sunk into it as if soldered.
    above = link - (link_inner + (style.bail - style.bail_wire) * k) * UP
    centre = above - (style.bail + 0.5 * style.medallion) * k * UP
    below = centre - (style.bail + 0.5 * style.medallion) * k * UP
    silver += [ring(bail, style.bail * k, style.bail_wire * k, LEFT, UP, step, sides=SIDES, least=LEAST) for bail in (above, below)]
    silver += [flat(medallion_strokes(style, scale), centre, LEFT, UP, style.thickness * k, sides=SIDES),
               ball(centre, style.boss * k, axis=AHEAD, sides=ROUND, rings=ROUND_RINGS)]
    hanging, bead, threads = drop(below - style.bail * k * UP, style.bail_wire * k, style.drop, scale, rng, **DROP_GRAIN)
    silver.append(hanging)
    title = f"Earring_{side}"
    return {title: Piece(Mesh.join(silver), Finish.SILVER, SMOOTH), f"{title}_Bead": Piece(bead, Finish.BEAD, SMOOTH),
            f"{title}_Tassel": Piece(threads, Finish.SILK, None)}


def pieces(bun, lobes, scale):
    """Every ornament: ``bun`` is the top knot (a ``groom.Knot``), ``lobes`` the lowest point of each earlobe (see
    ``lobes``) and ``scale`` the head's size relative to life size. Returns ``{name: Piece}``."""
    require(math.isfinite(scale) and scale > 0.0, "The head's scale must be positive")
    require(set(lobes) == set(_SIDES), "Earrings hang from exactly the two lobes L and R")
    pin, crown_style, earring_style = PinStyle(), CrownStyle(), EarringStyle()
    # Each piece draws its tassel from a stream of its own, so that changing one piece leaves the others as they were.
    streams = [np.random.default_rng(seed) for seed in np.random.SeedSequence(SEED).spawn(1 + len(_SIDES))]
    result = hairpin(bun, scale, streams[0], pin, crown_style)
    result.update(crown(bun, scale, crown_style))
    # The eyelets lie on the knot, so the pin passes through them aslant, the more so the further the knot leans.
    middle, direction = pin_line(bun, scale, crown_style)
    require(line_distance(result["Crown"].shape, middle, direction) > pin.rod * scale,
            "The pin would cut through the crown's eyelets, which it meets too aslant on this knot")
    for side, stream in zip(_SIDES, streams[1:]):
        result.update(earring(lobes[side], side, scale, stream, earring_style))
    budget(faces(result), FACES, "The set of ornaments")
    return result
