"""The heroine's skeleton, laid out on her in plain numpy (plan, appendix B.5): 159 bones in the head's frame.

The frame is every product's: metres, -y ahead, +z up, +x her left. A bone runs from its head to its tail. Its rest
matrix (4 x 4) holds its axes X, Y and Z as its first three columns and its head as its fourth; Y runs along the bone
from head to tail, as Blender's bones have it, and the three are square, unit and turn as x, y and z do. Bones are
listed parents first, ``root`` the first, and each is in one group (``GROUPS``).

The core, 65 bones (``core``, ``sockets``), is laid on the body generator's skeleton as s12_hero_body fits it to her
(``Generated``): ``root`` on the floor under the hips, and the torso, the eyes, the arms with a twist bone in the upper
arm and one in the forearm, the fingers, the legs with a twist bone in the thigh, and the four sockets the props are
held by (``props.Socket``). It keeps the names of the game's current skeleton (``RUNTIME``). A bone made of several of
the generator's takes the first one's axes, turned by the least turn that lays its Y along the new bone (``turned_onto``),
and the generator's weights of all of them (``takes``); a twist bone lies on its limb's bone with the same axes. A bone
that goes on from another starts exactly where that one ends: its tail is the head of the generator's bone that goes on
from it, as the generator's own bones meet only to within its single precision (0.16 micrometres).

The secondary chains, 94 bones, are laid on what hangs from her: the skirt (``skirt_chains``), the sleeves
(``sleeve_chains``), the ribbon's tails and the pendant (``ribbon_chains``, ``pendant_chain``), the hair below the jaw
(``hair_chains``) and the tassels (``drop_chain``). Each chain is a line of joints at equal lengths along a guide drawn
through the geometry it is laid on (``along``), its Z turned away from what it hangs from; a chain that would leave
that geometry is refused. ``checks`` holds the whole to its rules.
"""
import math
from dataclasses import dataclass

import numpy as np

from . import garments, hairstyle
from .paths import require

SIDES = (("L", 1.0), ("R", -1.0))       # her left lies at +x, her right at -x
# The fingers, by the generator's number for each: finger1 is the thumb, finger5 the little finger.
DIGITS = (("thumb", 1), ("index", 2), ("middle", 3), ("ring", 4), ("pinky", 5))
# The names of the game's current skeleton (Resources/LiQingran3D/liqingran.rig.json) that this one keeps; its hair_0..2,
# skirt_0..3 and sash_0..1 give way to the named chains (plan, appendix B.5).
RUNTIME = ("root", "spine", "chest", "neck", "head",
           *(f"{part}_{side}" for side, _ in SIDES for part in ("shoulder", "upperarm", "forearm", "hand")),
           *(f"{digit}_{joint}_{side}" for side, _ in SIDES for digit, _ in DIGITS for joint in range(3)),
           *(f"{part}_{side}" for side, _ in SIDES for part in ("thigh", "calf", "foot", "toe")))
# Each bone's group, and how many bones each holds (plan, appendix B.5: 159 in all).
GROUPS = {"torso": 7, "eye": 2, "arm": 12, "finger": 30, "leg": 10, "socket": 4,
          "skirt": 40, "sleeve": 16, "ribbon": 6, "pendant": 2, "hair": 22, "tassel": 8}
# root stands on the floor straight under the hips' head (``core``): her origin on the ground (plan, appendix B.5), the
# point the game moves her by and turns her about, under her hips rather than under the head's frame's origin, in her head.
ROOT_LENGTH = 0.10          # root stands this tall, straight up from the floor
SHORTEST = 0.005            # no bone is shorter
MIRRORED = 0.0005           # each of the core's bones on her left lies within this of its twin's mirror image
SQUARE = 1e-9               # how far a rest matrix's axes may be from square and unit, its Y from the bone's line
# The sockets (``sockets``), first placements that the extreme-pose sheet tries the props on (plan, appendix B.5). A hand
# holds a prop in a fist: its axis across the palm under the knuckles of the four fingers, this far in from the line
# through their middles, half the palm's thickness and half the grip's through the fist (the sword's grip is 23 mm
# across its flats, which lie against the palm; the flute's barrel is 20 mm across).
GRIP_DEPTH = 0.027
SOCKET_LENGTH = 0.05        # a socket bone's length, which only shows its Y
# The scabbard hangs at the height of the band's lower edge, this far further out than the band reaches anywhere to her
# left, its tip back and down at this angle below level: the band leans out towards its top, so at the hanger's own
# height the band lies further in than this. The flute stands at the middle of the band's height at her sides
# (``garments.BAND``), its axis this far further out than the band reaches anywhere to her right, its tail down and
# forward at this angle from upright. Both are only first placements, for the extreme-pose sheet to settle: as placed,
# each lies in the bag of the sleeve on its side, and the flute's upper end passes through the robe and the shirt over
# her ribs and its lower end through the ribbon's tails (journal 188).
SCABBARD_OUT = 0.010
SCABBARD_SLOPE = math.radians(45.0)
FLUTE_OUT = 0.004
FLUTE_LEAN = math.radians(25.0)


def unit(vector):
    """``vector`` scaled to length one; refused when it has no length to scale."""
    vector = np.asarray(vector, dtype=np.float64)
    length = float(np.linalg.norm(vector))
    require(math.isfinite(length) and length > 1e-12, f"{vector} has no direction")
    return vector / length


def frame(head, tail, up):
    """The axes (3 x 3, columns X, Y, Z) of a bone from ``head`` to ``tail``: Y along it, Z the part of ``up`` square to
    Y, and X = Y x Z. Refused when ``up`` lies along the bone."""
    y = unit(np.asarray(tail, dtype=np.float64) - np.asarray(head, dtype=np.float64))
    up = unit(up)
    z = up - (up @ y) * y
    require(float(np.linalg.norm(z)) > 1e-6, f"The direction {up} that turns a bone lies along it")
    z = unit(z)
    return np.stack([np.cross(y, z), y, z], axis=1)


def turned_onto(rotation, direction):
    """``rotation`` (3 x 3, columns X, Y, Z) turned by the least turn that lays its Y along ``direction``: about the axis
    square to both, by the angle between them. Refused for a direction opposite Y, about which no turn is least."""
    y, direction = rotation[:, 1], unit(direction)
    cosine = float(y @ direction)
    require(cosine > -1.0 + 1e-6, "A bone cannot be turned onto the direction opposite its own")
    axis = np.cross(y, direction)
    cross = np.array([[0.0, -axis[2], axis[1]], [axis[2], 0.0, -axis[0]], [-axis[1], axis[0], 0.0]])
    return (np.eye(3) + cross + cross @ cross / (1.0 + cosine)) @ rotation


def along(points, count):
    """``count`` points at equal lengths along the line through ``points`` (N, 3), the first and the last its ends, read
    off it as the hair's strands are (``hairstyle.resample``)."""
    points = np.asarray(points, dtype=np.float64)
    require(points.ndim == 2 and points.shape[1] == 3 and len(points) >= 2 and bool(np.isfinite(points).all()),
            "A line runs through two finite points or more")
    require(count >= 2, "A line's ends are two points")
    lengths = hairstyle.arc_lengths(points[None])
    require(float(lengths[0, -1]) > 0.0, "A line has a length")
    return hairstyle.resample(points[None], lengths, np.linspace(0.0, float(lengths[0, -1]), count))[0]


@dataclass(frozen=True, eq=False)
class Bone:
    """One bone: its name, its parent's (None for root), its head and tail, its axes (3 x 3, columns X, Y, Z) and its
    group (``GROUPS``)."""
    name: str
    parent: str | None
    head: np.ndarray
    tail: np.ndarray
    rotation: np.ndarray
    group: str


def chain(name, parent, joints, outward, group):
    """The bones ``name_0``, ``name_1``, ... from each joint of ``joints`` (N, 3) to the next, the first a child of
    ``parent`` and each other one of the bone before it; each turned so that its Z is the part of ``outward(head)``
    square to it."""
    bones = []
    for index in range(len(joints) - 1):
        head, tail = joints[index], joints[index + 1]
        bones.append(Bone(f"{name}_{index}", parent if index == 0 else f"{name}_{index - 1}", head.copy(), tail.copy(),
                          frame(head, tail, outward(head)), group))
    return bones


def away_from(centre):
    """The level direction from the upright line through ``centre`` towards a point: what the chains hung round her
    turn their Z to."""
    centre = np.asarray(centre, dtype=np.float64)

    def outward(point):
        return unit((point - centre) * (1.0, 1.0, 0.0))
    return outward


# --------------------------------------------------------------------------------------------------------- the core

@dataclass(frozen=True, eq=False)
class Generated:
    """The body generator's skeleton as s12_hero_body fits it to her (``body.npz``): its bones' names, each one's parent
    (-1 for its root), rest matrices (B, 4, 4) and tails (B, 3), in the head's frame, and the floor's height."""
    names: tuple
    parents: np.ndarray
    rest: np.ndarray
    tails: np.ndarray
    floor: float

    def __post_init__(self):
        count = len(self.names)
        require(count == len(set(self.names)), "The generator's bones have one name each")
        require(self.parents.shape == (count,) and self.rest.shape == (count, 4, 4) and self.tails.shape == (count, 3),
                "The generator's skeleton has a parent, a rest matrix and a tail for every bone")
        require(bool(np.isfinite(self.rest).all() and np.isfinite(self.tails).all()) and math.isfinite(self.floor),
                "The generator's skeleton is finite")
        roots = [index for index in range(count) if self.parents[index] < 0]
        require(roots == [0] and bool(np.all(self.parents[1:] < np.arange(1, count))),
                "The generator's skeleton lists its one root first and every parent before its children")

    @staticmethod
    def of(arrays):
        """The skeleton in s12_hero_body's arrays: ``bones``, ``parents``, ``rest``, ``tails`` and ``floor``."""
        return Generated(names=tuple(str(name) for name in arrays["bones"]), parents=np.asarray(arrays["parents"], dtype=np.int64),
                         rest=np.asarray(arrays["rest"], dtype=np.float64), tails=np.asarray(arrays["tails"], dtype=np.float64),
                         floor=float(arrays["floor"]))

    def index(self, name):
        require(name in self.names, f"The generator's skeleton has no bone {name}")
        return self.names.index(name)

    def head(self, name):
        return self.rest[self.index(name), :3, 3].copy()

    def tail(self, name):
        return self.tails[self.index(name)].copy()

    def rotation(self, name):
        return self.rest[self.index(name), :3, :3].copy()

    def below(self, name):
        """The bones under ``name``, at any depth."""
        found, pending = [], [self.index(name)]
        while pending:
            children = [int(child) for child in np.flatnonzero(self.parents == pending.pop())]
            found += children
            pending += children
        return [self.names[index] for index in found]


def takes(generated):
    """The generator's bones whose weights each core bone but root and the sockets takes, ``{name: [generator's
    bones]}``: every one of the generator's bones once. The head takes the face's and the tongue's bones with its own:
    the figure's head is the head base's, carried rigidly by the head (journal 187), and the generator's face is under
    it."""
    made = {"hips": ["root", "pelvis.L", "pelvis.R", "spine05"], "spine": ["spine04", "spine03"],
            "chest": ["spine02", "breast.L", "breast.R"], "upper_chest": ["spine01"], "neck": ["neck01", "neck02", "neck03"],
            "eye_L": ["eye.L"], "eye_R": ["eye.R"]}
    made["head"] = ["head"] + [name for name in generated.below("head") if name not in ("eye.L", "eye.R")]
    for side, _ in SIDES:
        made |= {f"shoulder_{side}": [f"clavicle.{side}", f"shoulder01.{side}"],
                 f"upperarm_{side}": [f"upperarm02.{side}"], f"upperarm_twist_{side}": [f"upperarm01.{side}"],
                 f"forearm_{side}": [f"lowerarm01.{side}"], f"forearm_twist_{side}": [f"lowerarm02.{side}"],
                 f"hand_{side}": [f"wrist.{side}"] + [f"metacarpal{number}.{side}" for number in range(1, 5)],
                 f"thigh_{side}": [f"upperleg02.{side}"], f"thigh_twist_{side}": [f"upperleg01.{side}"],
                 f"calf_{side}": [f"lowerleg01.{side}", f"lowerleg02.{side}"], f"foot_{side}": [f"foot.{side}"],
                 f"toe_{side}": [name for name in generated.names if name.startswith("toe") and name.endswith(f".{side}")]}
        for digit, number in DIGITS:
            made |= {f"{digit}_{joint}_{side}": [f"finger{number}-{joint + 1}.{side}"] for joint in range(3)}
    taken = [name for names in made.values() for name in names]
    require(sorted(taken) == sorted(generated.names),
            f"The core takes the generator's bones {sorted(set(taken) - set(generated.names))} it lacks, and leaves "
            f"{sorted(set(generated.names) - set(taken))}; or takes one twice")
    return made


@dataclass(frozen=True)
class Eye:
    """An eye's globe: its centre, the unit line of sight straight ahead, and its radius (``globe.Eye``)."""
    centre: np.ndarray
    axis: np.ndarray
    radius: float


def _limb(generated, name, parent, first, tail, group):
    """The bone ``name`` from the head of the generator's ``first`` to ``tail``, turned as ``first`` is (``_turned``)."""
    head = generated.head(first)
    return Bone(name, parent, head, tail, _turned(generated, first, head, tail), group)


def _turned(generated, source, head, tail):
    """The axes of a bone from ``head`` to ``tail`` turned as the generator's bone ``source`` is: its Z turned by the
    least turn that lays its Y along the bone (``turned_onto``), and made exactly square to the bone (``frame``). The
    generator's matrices come from Blender's single precision, square to about 1e-7, and the bone's Y is exactly along
    it only so."""
    return frame(head, tail, turned_onto(generated.rotation(source), tail - head)[:, 2])


def _twist(name, parent, limb, reach):
    """A twist bone on ``limb`` (``Bone``), with its axes, from ``reach[0]`` to ``reach[1]`` of its length."""
    span = limb.tail - limb.head
    return Bone(name, parent, limb.head + reach[0] * span, limb.head + reach[1] * span, limb.rotation.copy(), limb.group)


def _share(limb, point):
    """How far along ``limb`` (``Bone``) ``point`` lies, as a share of its length: the foot of the perpendicular."""
    span = limb.tail - limb.head
    return float((point - limb.head) @ span / (span @ span))


def core(generated, eyes):
    """The core's 61 bones that are not sockets, parents first: root, the torso, the eyes (``eyes``, ``{side: Eye}``),
    the arms and their fingers, the legs. Their names keep the game's current skeleton's (``RUNTIME``)."""
    require(set(eyes) == {side for side, _ in SIDES}, "The skeleton has a left eye L and a right eye R")
    head_of, hips = generated.head, generated.head("spine05")
    bones = [Bone("root", None, np.array([hips[0], hips[1], generated.floor]),
                  np.array([hips[0], hips[1], generated.floor + ROOT_LENGTH]),
                  np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]]), "torso"),
             _limb(generated, "hips", "root", "spine05", head_of("spine04"), "torso"),
             _limb(generated, "spine", "hips", "spine04", head_of("spine02"), "torso"),
             _limb(generated, "chest", "spine", "spine02", head_of("spine01"), "torso"),
             _limb(generated, "upper_chest", "chest", "spine01", head_of("neck01"), "torso"),
             _limb(generated, "neck", "upper_chest", "neck01", head_of("head"), "torso"),
             _limb(generated, "head", "neck", "head", generated.tail("head"), "torso")]
    for side, _ in SIDES:
        eye = eyes[side]
        centre, axis = np.asarray(eye.centre, dtype=np.float64), unit(eye.axis)
        require(eye.radius > 0.0, f"The {side} eye has a radius")
        bones.append(Bone(f"eye_{side}", "head", centre, centre + eye.radius * axis,
                          frame(centre, centre + axis, (0.0, 0.0, 1.0)), "eye"))
    for side, _ in SIDES:
        shoulder = _limb(generated, f"shoulder_{side}", "upper_chest", f"clavicle.{side}", head_of(f"upperarm01.{side}"), "arm")
        upperarm = _limb(generated, f"upperarm_{side}", shoulder.name, f"upperarm01.{side}", head_of(f"lowerarm01.{side}"), "arm")
        forearm = _limb(generated, f"forearm_{side}", upperarm.name, f"lowerarm01.{side}", head_of(f"wrist.{side}"), "arm")
        hand = _limb(generated, f"hand_{side}", forearm.name, f"wrist.{side}", head_of(f"finger3-1.{side}"), "arm")
        bones += [shoulder, upperarm,
                  _twist(f"upperarm_twist_{side}", upperarm.name, upperarm,
                         (0.0, _share(upperarm, generated.tail(f"upperarm01.{side}")))),
                  forearm,
                  _twist(f"forearm_twist_{side}", forearm.name, forearm, (_share(forearm, generated.head(f"lowerarm02.{side}")), 1.0)),
                  hand]
        for digit, number in DIGITS:
            for joint in range(3):
                source = f"finger{number}-{joint + 1}.{side}"
                parent = hand.name if joint == 0 else f"{digit}_{joint - 1}_{side}"
                head = generated.head(source)
                tail = generated.tail(source) if joint == 2 else generated.head(f"finger{number}-{joint + 2}.{side}")
                bones.append(Bone(f"{digit}_{joint}_{side}", parent, head, tail, _turned(generated, source, head, tail), "finger"))
    for side, _ in SIDES:
        thigh = _limb(generated, f"thigh_{side}", "hips", f"upperleg01.{side}", head_of(f"lowerleg01.{side}"), "leg")
        calf = _limb(generated, f"calf_{side}", thigh.name, f"lowerleg01.{side}", head_of(f"foot.{side}"), "leg")
        foot = _limb(generated, f"foot_{side}", calf.name, f"foot.{side}", head_of(f"toe3-1.{side}"), "leg")
        toe = _limb(generated, f"toe_{side}", foot.name, f"toe3-1.{side}", generated.tail(f"toe3-3.{side}"), "leg")
        bones += [thigh, _twist(f"thigh_twist_{side}", thigh.name, thigh, (0.0, _share(thigh, generated.tail(f"upperleg01.{side}")))),
                  calf, foot, toe]
    return bones


def palm(generated, side):
    """The ``side`` hand's grip: the middle of the line through the knuckles of its index and little fingers, that line
    from the index's knuckle, the unit normal out of the palm, and the way the fist points: from the wrist to that middle,
    square to the line (and so to the normal, which is square to both). The palm's side is the one the thumb lies on,
    which is checked."""
    sign = dict(SIDES)[side]
    wrist = generated.head(f"wrist.{side}")
    index, little = generated.head(f"finger2-1.{side}"), generated.head(f"finger5-1.{side}")
    # Seen from the back of her left hand, the turn about the wrist from the index's knuckle to the little finger's is
    # anticlockwise, so their cross product points out of its back; her right hand is its mirror image.
    normal = -sign * unit(np.cross(index - wrist, little - wrist))
    middle, across = 0.5 * (index + little), unit(little - index)
    require(float(normal @ (generated.tail(f"finger1-3.{side}") - middle)) > 0.0,
            f"The {side} thumb's tip lies behind its palm, not before it")
    reach = middle - wrist
    return middle, across, normal, unit(reach - (reach @ across) * across)


def sockets(generated, band, torso):
    """The four sockets the props are held by (``props.Socket``): the bone's axes X, Y and Z are the socket's x, y and z,
    x along the prop towards its far end and z its up. The sword in the right hand, its point out of the index finger's
    side; the flute in the left, its tail out of the little finger's; in each, z along the way the fist points
    (``palm``), so that the sword's edges lie in line with the knuckles and its flats against the palm, as a hand holds a
    blade, and the flute's holes face the fingers closed round it. The scabbard at her left hip and the flute by the band
    at her right (``band``, the band's points (V, 3)), each a child of the torso's bone (``torso``, ``holding``) that holds
    its height: first placements (SCABBARD_OUT, FLUTE_OUT)."""
    band = np.asarray(band, dtype=np.float64)
    require(band.ndim == 2 and band.shape[1] == 3 and len(band) > 0 and bool(np.isfinite(band).all()), "The band is finite points")
    made = []
    for name, side, far in (("socket_sword_R", "R", -1.0), ("socket_flute_L", "L", 1.0)):
        middle, across, normal, pointing = palm(generated, side)
        head = middle + GRIP_DEPTH * normal
        x = far * across
        axes = np.stack([x, np.cross(pointing, x), pointing], axis=1)
        made.append(Bone(name, f"hand_{side}", head, head + SOCKET_LENGTH * axes[:, 1], axes, "socket"))
    lowest = float(band[:, 2].min())
    left, right = band[np.argmax(band[:, 0])], band[np.argmin(band[:, 0])]
    hanger = np.array([left[0] + SCABBARD_OUT, left[1], lowest])
    x = np.array([0.0, math.cos(SCABBARD_SLOPE), -math.sin(SCABBARD_SLOPE)])
    z = np.array([0.0, math.sin(SCABBARD_SLOPE), math.cos(SCABBARD_SLOPE)])
    axes = np.stack([x, np.cross(z, x), z], axis=1)
    made.append(Bone("socket_scabbard", holding(torso, lowest), hanger, hanger + SOCKET_LENGTH * axes[:, 1], axes, "socket"))
    against = np.array([right[0] - FLUTE_OUT, right[1], generated.floor + 0.5 * (garments.BAND[0] + garments.BAND[1])])
    x = np.array([0.0, -math.sin(FLUTE_LEAN), -math.cos(FLUTE_LEAN)])
    z = np.array([-1.0, 0.0, 0.0])
    axes = np.stack([x, np.cross(z, x), z], axis=1)
    made.append(Bone("socket_flute_waist", holding(torso, float(against[2])), against, against + SOCKET_LENGTH * axes[:, 1], axes,
                     "socket"))
    return made


# ----------------------------------------------------------------------------------------------- the secondary chains

# The skirt's ten chains, by name and bearing in degrees: 0 straight ahead (-y), growing towards her left (+x), as the
# garments' bearings do (``lib/outline.py``).
SKIRT_CHAINS = (("F", 0.0), ("L1", 36.0), ("L2", 72.0), ("L3", 108.0), ("L4", 144.0), ("B", 180.0), ("R4", 216.0),
                ("R3", 252.0), ("R2", 288.0), ("R1", 324.0))
# Bones in each chain of a kind.
LENGTHS = {"skirt": 4, "sleeve": 4, "ribbon": 2, "pendant": 2, "hair_back": 4, "hair_lock": 3, "tassel": 2}
PLEAT_SAMPLES = 7           # samples across one pleat that a skirt chain's guide averages, the two ends half weighted
SLEEVE_TURN = 8             # a sleeve's chains run this many of its ring's points either side of its first, the inner corner
SLEEVE_SPREAD = 2           # and average this many points either side of that one, over its folds
INNER_CORNER = 4            # an opening is lowest within this many of its points of its first, its inner corner
BACK_CHAINS = 4             # the loose back hair and the tail hang as one curtain, in this many chains across
HAIR_LEVELS = 33            # heights a chain of hair's guide is drawn through, from the jaw to its tips
REACH = 0.015               # a chain's joints lie within this of the points it was laid on
# What hangs from her, the pendant and the drops, is made hanging straight down (``lib/props.py``, ``lib/silverwork.py``):
# each joint of its chain lies within this, level, of straight below where it hangs from (on her, 0.3 mm at most).
PLUMB = 0.001
# The strand sets the groom grows (``groom.Groom.strands``): the loose back hair and the tail hang below the jaw as one
# curtain and the side locks beside her face; the fringe, the crown and the knot stay on the head, above the jaw.
CURTAIN = ("Back", "Tail")
LOCKS = "Locks"
ON_HEAD = ("Fringe", "Crown", "Knot")


def bearing_points(rows, bearing):
    """The points of ``rows`` (R, C, 3), whose columns lie at the bearings ``outline.Table.bearings(C)``, at ``bearing``
    (radians): between the two columns either side of it, in proportion."""
    columns = rows.shape[1]
    place = ((bearing + math.pi) / (2.0 * math.pi) * columns) % columns
    first = int(math.floor(place))
    share = place - first
    return (1.0 - share) * rows[:, first % columns] + share * rows[:, (first + 1) % columns]


def reached(guide, points, what):
    """Refuses the ``guide`` (G, 3) a chain's joints are laid along unless each of its points lies within REACH of one of
    ``points`` (N, 3), those it was drawn through: the joints lie between its points, along it."""
    points = np.asarray(points, dtype=np.float64)
    for point in guide:
        nearest = float(np.min(np.linalg.norm(points - point, axis=1)))
        require(nearest <= REACH, f"A point of the guide of {what} lies {1000.0 * nearest:.1f} mm from what it was drawn "
                                  f"through, over {1000.0 * REACH:.0f}")


def holding(torso, height):
    """Of the torso's bones ``torso`` (hips to upper chest, ``Bone``), the one whose span of height holds ``height``."""
    for bone in torso:
        if bone.head[2] <= height < bone.tail[2]:
            return bone.name
    raise RuntimeError(f"No bone of the torso spans the height {height:.4f}")


def skirt_chains(grid, top, pleats, torso):
    """The skirt's chains (``SKIRT_CHAINS``), each down the skirt ``grid`` (R, C, 3: rows from under the band to the hem,
    columns at the garments' bearings, ``pleats`` pleats round it) from its row ``top``, at the band's bottom, to the hem:
    its guide, at every row, the mean over one pleat across its bearing, so the pleats' folds even out. Each chain is a
    child of the torso's bone (``torso``) that holds the band's bottom, and turns its Z away from the skirt's middle."""
    grid = np.asarray(grid, dtype=np.float64)
    require(grid.ndim == 3 and grid.shape[2] == 3 and bool(np.isfinite(grid).all()), "The skirt is a finite grid (R, C, 3)")
    rows, columns = grid.shape[:2]
    require(pleats >= 1 and columns % pleats == 0, f"The skirt's {columns} columns are not {pleats} pleats of one width")
    require(0 <= top < rows - 1, f"The skirt's row at the band's bottom, {top}, lies above its hem")
    hanging = grid[top:]
    period = 2.0 * math.pi / pleats
    weights = np.ones(PLEAT_SAMPLES)
    weights[[0, -1]] = 0.5
    weights /= weights.sum()
    offsets = np.linspace(-0.5 * period, 0.5 * period, PLEAT_SAMPLES)
    parent = holding(torso, float(hanging[0, :, 2].mean()))
    outward = away_from(hanging[0].mean(axis=0))
    bones = []
    for name, degrees in SKIRT_CHAINS:
        guide = sum(weight * bearing_points(hanging, math.radians(degrees) + offset) for weight, offset in zip(weights, offsets))
        reached(guide, hanging.reshape(-1, 3), f"the skirt's chain {name}")
        bones += chain(f"skirt_{name}", parent, along(guide, LENGTHS["skirt"] + 1), outward, "skirt")
    return bones


def away_from_line(start, stop):
    """The direction square to the line from ``start`` to ``stop`` towards a point: what a sleeve's chains turn their Z
    to, away from the forearm."""
    start = np.asarray(start, dtype=np.float64)
    direction = unit(np.asarray(stop, dtype=np.float64) - start)

    def outward(point):
        offset = point - start
        return unit(offset - (offset @ direction) * direction)
    return outward


def sleeve_bag(side, rings, elbow):
    """The ring of the ``side`` sleeve (``rings`` (K, A, 3), from the armhole's ring to the opening's) from which its bag
    hangs to the opening: the one whose middle is nearest the ``elbow``. Each ring's points go round from the inner corner
    of the opening, where the bag hangs lowest, by its flat back first, on either side (``garments.Opening``). Refused
    unless the rings are finite and have the points the chains take (``sleeve_chains``), the opening is lowest within
    INNER_CORNER of its inner corner, and the bag hangs below that ring."""
    rings = np.asarray(rings, dtype=np.float64)
    require(rings.ndim == 3 and rings.shape[2] == 3 and bool(np.isfinite(rings).all()), f"The {side} sleeve is finite rings (K, A, 3)")
    count, around = rings.shape[:2]
    require(around > 2 * (SLEEVE_TURN + SLEEVE_SPREAD), f"The {side} sleeve's rings have too few points for its chains")
    lowest = int(np.argmin(rings[-1, :, 2]))
    require(min(lowest, around - lowest) <= INNER_CORNER,
            f"The {side} sleeve's opening is lowest at its point {lowest}, not within {INNER_CORNER} of its inner corner")
    start = int(np.argmin(np.linalg.norm(rings.mean(axis=1) - np.asarray(elbow, dtype=np.float64), axis=1)))
    require(start < count - 1, f"The {side} sleeve's ring nearest the elbow is its opening")
    return start


def sleeve_chains(side, rings, forearm):
    """The ``side`` sleeve's two chains (``rings`` (K, A, 3), from the armhole's ring to the opening's), down its hanging
    bag (``sleeve_bag``) from the ring nearest the elbow to the opening: each along the ring's points SLEEVE_TURN either
    side of its first, the inner corner, averaged over SLEEVE_SPREAD either side of them. The chain on the points after
    the corner is the back one, that on the points before it, by the hand, the front one. Where the cloth has settled, the
    bag's two sides hang close together, so the points' order names them and not where they lie; and the bag's bottom is
    nearly flat, so the chains keep to the corner, not to the point the cloth leaves lowest, which wanders over it (on
    her, the left opening's points 61 to 3 lie within 3.6 mm of each other's height). Each is a child of ``forearm``
    (``Bone``) and turns its Z away from it."""
    rings = np.asarray(rings, dtype=np.float64)
    hanging = rings[sleeve_bag(side, rings, forearm.head):]
    around = rings.shape[1]
    made = {}
    for name, turn in (("front", -SLEEVE_TURN), ("back", SLEEVE_TURN)):
        columns = (turn + np.arange(-SLEEVE_SPREAD, SLEEVE_SPREAD + 1)) % around
        guide = hanging[:, columns].mean(axis=1)
        reached(guide, hanging.reshape(-1, 3), f"the {side} sleeve")
        made[name] = along(guide, LENGTHS["sleeve"] + 1)
    outward = away_from_line(forearm.head, forearm.tail)
    return [bone for name, joints in made.items() for bone in chain(f"sleeve_{side}_{name}", forearm.name, joints, outward, "sleeve")]


def ribbon_chains(ribbons, torso, centre):
    """The chains down the ribbon's tails (``ribbons`` (T, rows, across, 3), each from under the bow to its end), each along
    its tail's middle column; a child of the torso's bone (``torso``) that holds its top, turned away from the upright
    line through ``centre``."""
    ribbons = np.asarray(ribbons, dtype=np.float64)
    require(ribbons.ndim == 4 and ribbons.shape[3] == 3 and bool(np.isfinite(ribbons).all()),
            "The ribbon's tails are finite grids (T, rows, across, 3)")
    bones = []
    for number, tail in enumerate(ribbons):
        guide = tail[:, tail.shape[1] // 2]
        require(guide[0, 2] > guide[-1, 2], f"The ribbon's tail {number} runs up from its first row")
        joints = along(guide, LENGTHS["ribbon"] + 1)
        bones += chain(f"ribbon_{number}", holding(torso, float(joints[0, 2])), joints, away_from(centre), "ribbon")
    return bones


def tassel_ends(threads):
    """Where a tassel's ``threads`` (S, P, 3) hang from and where they end: the middles of their first and last points."""
    threads = np.asarray(threads, dtype=np.float64)
    require(threads.ndim == 3 and threads.shape[2] == 3 and threads.shape[1] >= 2 and bool(np.isfinite(threads).all()),
            "A tassel is finite threads (S, P, 3)")
    return threads[:, 0].mean(axis=0), threads[:, -1].mean(axis=0)


def plumb(joints, what):
    """Refuses the ``joints`` (N, 3) of ``what``, which hangs from the first of them, unless each of the others lies
    within PLUMB, level, of straight below it."""
    level = np.linalg.norm((joints[1:] - joints[0])[:, :2], axis=1)
    require(bool(np.all(level <= PLUMB)),
            f"{what} hangs {1000.0 * float(level.max()):.2f} mm from straight below where it hangs from, over {1000.0 * PLUMB:.0f}")


def pendant_chain(hook, above, below, threads, torso, centre):
    """The pendant's chain, from its ``hook`` on the ribbon to ``above``, where its chain holds its disc, and on to
    ``below``, where the disc holds the tassel's drop, a child of the torso's bone (``torso``) that holds the hook; and its
    tassel's (``threads``), in two from their top to their end, a child of the disc. Turned away from the upright line
    through ``centre``. Refused unless each joint lies below the one before it and straight below the hook (``plumb``)."""
    joints = np.array([hook, above, below], dtype=np.float64)
    top, end = tassel_ends(threads)
    hanging = np.concatenate([joints, [top, end]])
    require(bool(np.isfinite(joints).all()) and bool(np.all(np.diff(hanging[:, 2]) < 0.0)), "The pendant hangs down from its hook")
    plumb(hanging, "The pendant")
    outward = away_from(centre)
    return (chain("pendant", holding(torso, float(hook[2])), joints, outward, "pendant")
            + chain("pendant_tassel", f"pendant_{LENGTHS['pendant'] - 1}", along([top, end], LENGTHS["tassel"] + 1), outward, "tassel"))


def drop_chain(name, start, threads, parent, centre):
    """The chain ``name`` of a drop that hangs from ``start``: to the top of its tassel's ``threads``, and down the tassel;
    a child of ``parent``, turned away from the upright line through ``centre``. Refused unless each joint lies below the
    one before it and straight below ``start`` (``plumb``)."""
    top, end = tassel_ends(threads)
    joints = np.array([start, top, end], dtype=np.float64)
    require(bool(np.isfinite(joints).all()) and bool(np.all(np.diff(joints[:, 2]) < 0.0)), f"The {name} hangs down from where it hangs")
    plumb(joints, f"The {name}")
    return chain(name, parent, joints, away_from(centre), "tassel")


def crossing(strands, height):
    """Where each of ``strands`` (S, P, 3) first comes down to ``height`` from above it, its root: (S, 3), and which do
    (S,). A strand that ends at the height comes down to it."""
    z = strands[..., 2]
    below = z <= height
    first = below.argmax(axis=1)
    through = below.any(axis=1) & (first > 0)
    which = np.flatnonzero(through)
    upper, lower = strands[which, first[which] - 1], strands[which, first[which]]
    share = (upper[:, 2] - height) / (upper[:, 2] - lower[:, 2])
    points = np.full((len(strands), 3), np.nan)
    points[which] = upper + share[:, None] * (lower - upper)
    return points, through


def hanging_hair(strands, jaw, what):
    """``strands`` (S, P, 3) once each is found to come down through the ``jaw``'s height from above it and to fall from
    there to its tip, never rising: where they leave the head, as the groom lays them (``groom.HeadField.jaw``)."""
    strands = np.asarray(strands, dtype=np.float64)
    require(strands.ndim == 3 and strands.shape[2] == 3 and len(strands) > 0 and bool(np.isfinite(strands).all()),
            f"{what} is finite strands (S, P, 3)")
    _, through = crossing(strands, jaw)
    require(bool(through.all()), f"{int((~through).sum())} strands of {what} do not come down through the jaw's height")
    z = strands[..., 2]
    # From its first point at or below the jaw's height on, where it comes down through it (``crossing``), it only falls.
    fallen = np.cumsum(z <= jaw, axis=1) > 0
    rising = (np.diff(z, axis=1) > 0.0) & fallen[:, :-1]
    require(not bool(rising.any()), f"{int(rising.any(axis=1).sum())} strands of {what} rise below the jaw")
    return strands


def hair_chain(name, strands, jaw, length, parent, centre):
    """The chain ``name`` of ``length`` bones down ``strands`` from the ``jaw``'s height to their tips' middle height:
    its guide, at HAIR_LEVELS heights, the middle of the strands that come down through each. A child of ``parent``,
    turned away from the upright line through ``centre``."""
    tips = float(np.median(strands[:, -1, 2]))
    require(tips < jaw, f"The strands of {name} end above the jaw")
    guide = []
    for height in np.linspace(jaw, tips, HAIR_LEVELS):
        points, through = crossing(strands, height)
        require(bool(through.any()), f"No strand of {name} comes down to the height {height:.4f}")
        guide.append(points[through].mean(axis=0))
    guide = np.array(guide)
    reached(guide, strands.reshape(-1, 3), f"the hair's chain {name}")
    return chain(name, parent, along(guide, length + 1), away_from(centre), "hair")


def hair_chains(back, locks, jaw, head):
    """The hair's chains, each a child of ``head`` (``Bone``) and turned away from the upright line through its head:
    the loose back hair and the tail (``back``), one curtain, in BACK_CHAINS chains of the strands in turn across her
    back where they leave the head, ``hair_back_0`` the furthest on her right; and the side locks (``locks``), a chain each
    side, each lock on the side of her midline it comes down through the jaw's height on. A curtain of fewer strands than
    its chains, a lock on the midline, or a side without a lock is refused."""
    back = hanging_hair(back, jaw, "the back hair")
    locks = hanging_hair(locks, jaw, "the side locks")
    require(len(back) >= BACK_CHAINS, f"The back hair has {len(back)} strands, fewer than its {BACK_CHAINS} chains")
    bones = []
    across = crossing(back, jaw)[0][:, 0]
    order = np.argsort(across, kind="stable")
    for number, group in enumerate(np.array_split(order, BACK_CHAINS)):
        bones += hair_chain(f"hair_back_{number}", back[group], jaw, LENGTHS["hair_back"], head.name, head.head)
    across = crossing(locks, jaw)[0][:, 0]
    require(bool(np.all(across != 0.0)),
            f"{int(np.sum(across == 0.0))} side locks come down through the jaw's height on her midline, on neither side")
    for side, sign in SIDES:
        own = sign * across > 0.0
        require(bool(own.any()), f"No side lock comes down through the jaw's height on her side {side}")
        bones += hair_chain(f"hair_lock_{side}", locks[own], jaw, LENGTHS["hair_lock"], head.name, head.head)
    return bones


def hair_of(strands, jaw):
    """What of the groom's strand sets ``strands`` (``{name: (S, P, 3)}``) the hair's chains are laid on, as ``laid_out``
    takes it: ``(curtain, locks, jaw)``, the curtain's sets one after the other. Refused unless the sets are those named
    here, each once, and those on the head lie wholly above the ``jaw``'s height: no set the groom grows hangs without
    a chain."""
    named = (*CURTAIN, LOCKS, *ON_HEAD)
    require(sorted(strands) == sorted(named), f"The groom grows the strand sets {sorted(strands)}, not {sorted(named)}")
    for name in ON_HEAD:
        low = float(np.min(np.asarray(strands[name], dtype=np.float64)[..., 2]))
        require(low > jaw, f"The {name} comes down to {1000.0 * low:.1f} mm, not above the jaw at {1000.0 * jaw:.1f}")
    curtain = np.concatenate([np.asarray(strands[name], dtype=np.float64) for name in CURTAIN])
    return curtain, np.asarray(strands[LOCKS], dtype=np.float64), float(jaw)


# ------------------------------------------------------------------------------------------------------- the whole

@dataclass(frozen=True, eq=False)
class Garments:
    """What of her garments the skeleton is laid on, in the head's frame: the band's points (V, 3); the skirt's grid
    (``skirt_chains``) with its row at the band's bottom, its first row down the flare, below her hips, and its pleats;
    each sleeve's rings by side (``sleeve_chains``); and the ribbon's tails (``ribbon_chains``)."""
    band: np.ndarray
    skirt: np.ndarray
    skirt_top: int
    skirt_flare: int
    pleats: int
    sleeves: dict
    ribbons: np.ndarray


def worn(outfit):
    """What of ``outfit`` (``garments.Outfit``, as s60_outfit holds it) the skeleton is laid on (``Garments``): the band's
    points; the skirt's grid, ``garments.SKIRT``'s pleats each cut in ``garments.DRAWN``'s columns, its row at the band's
    bottom the first after its rows under the band, and its first row down the flare the first after its rows over the
    hips (``garments.skirt_rows``); each sleeve's ``garments.SLEEVE_RINGS``
    rings of ``garments.SLEEVE_AROUND`` points; and the ribbon's ``garments.TAILS``, each ``garments.TAIL_ROWS`` rows
    by ``garments.TAIL_ACROSS``. Each piece is its grid laid out row by row (``garments.laid_out``), none of its points
    left out, which its count of points shows."""
    pieces = outfit.pieces

    def grid(name, *shape):
        points = pieces[name].points
        require(len(points) == math.prod(shape),
                f"The {name} holds {len(points)} points, not a grid of {' by '.join(str(size) for size in shape)}")
        return points.reshape(*shape, 3)

    columns = garments.SKIRT.count * garments.DRAWN.pleat_columns
    return Garments(band=pieces["band"].points, skirt=grid("skirt", sum(garments.DRAWN.skirt_rows), columns),
                    skirt_top=garments.DRAWN.skirt_rows[0], skirt_flare=garments.DRAWN.skirt_rows[0] + garments.DRAWN.skirt_rows[1],
                    pleats=garments.SKIRT.count,
                    sleeves={side: grid(f"sleeve_{side}", garments.SLEEVE_RINGS, garments.SLEEVE_AROUND) for side, _ in SIDES},
                    ribbons=grid("tails", len(garments.TAILS), garments.TAIL_ROWS, garments.TAIL_ACROSS))


@dataclass(frozen=True, eq=False)
class Hangings:
    """What hangs from her, in the head's frame: the pendant's hook, the middle of its disc's upper bail and that of its
    lower one, and its tassel's threads; each earring's lobe and tassel's threads by side; the hairpin's drop's hook and
    its tassel's threads."""
    pendant: tuple
    pendant_tassel: np.ndarray
    earrings: dict
    hairpin: tuple


def hung(socket, bails, pendant_threads, earrings, hook, hairpin_threads):
    """What hangs from her (``Hangings``), in the head's frame: the pendant, its hook at the origin of ``socket`` (4 x 4,
    the outfit's ``socket_pendant_L``, a turn and a move), and the middles of its disc's ``bails`` (``props.pendant_bails``)
    and its tassel's ``pendant_threads`` (S, P, 3), in the pendant's own frame, placed by the socket as the figure's
    review hangs it; each earring's lobe and its tassel's threads by side, ``earrings``; and the hairpin's drop's ``hook``
    and its tassel's ``hairpin_threads``, in the head's frame already."""
    socket = np.asarray(socket, dtype=np.float64)
    turn = socket[:3, :3]
    require(socket.shape == (4, 4) and bool(np.isfinite(socket).all()) and np.array_equal(socket[3], (0.0, 0.0, 0.0, 1.0))
            and bool(np.allclose(turn.T @ turn, np.eye(3), atol=1e-12)) and float(np.linalg.det(turn)) > 0.0,
            "The pendant's socket is a turn and a move, 4 x 4")

    def placed(points):
        return np.asarray(points, dtype=np.float64) @ turn.T + socket[:3, 3]

    above, below = bails
    return Hangings(pendant=(socket[:3, 3].copy(), placed(above), placed(below)), pendant_tassel=placed(pendant_threads),
                    earrings={side: (np.asarray(lobe, dtype=np.float64), np.asarray(threads, dtype=np.float64))
                              for side, (lobe, threads) in earrings.items()},
                    hairpin=(np.asarray(hook, dtype=np.float64), np.asarray(hairpin_threads, dtype=np.float64)))


@dataclass(frozen=True, eq=False)
class Skeleton:
    """The whole skeleton: each bone's name, its parent's place in the list (-1 for root), rest matrix (N, 4, 4), tail
    (N, 3) and group, parents first."""
    names: tuple
    parents: np.ndarray
    rest: np.ndarray
    tails: np.ndarray
    groups: tuple

    @staticmethod
    def of(bones):
        names = tuple(bone.name for bone in bones)
        require(len(set(names)) == len(names), f"Bones named twice: {sorted({name for name in names if names.count(name) > 1})}")
        place = {name: index for index, name in enumerate(names)}
        parents = []
        for index, bone in enumerate(bones):
            require(bone.parent is None or place.get(bone.parent, index) < index,
                    f"{bone.name}'s parent {bone.parent} does not come before it")
            parents.append(-1 if bone.parent is None else place[bone.parent])
        rest = np.zeros((len(bones), 4, 4))
        rest[:, 3, 3] = 1.0
        rest[:, :3, :3] = [bone.rotation for bone in bones]
        rest[:, :3, 3] = [bone.head for bone in bones]
        return Skeleton(names=names, parents=np.array(parents, dtype=np.int64), rest=rest,
                        tails=np.array([bone.tail for bone in bones], dtype=np.float64), groups=tuple(bone.group for bone in bones))

    def arrays(self):
        """The arrays ``rig.npz`` holds: ``bones``, ``parents``, ``rest``, ``tails`` and ``groups``."""
        return {"bones": np.array(self.names), "parents": self.parents, "rest": self.rest, "tails": self.tails,
                "groups": np.array(self.groups)}

    @staticmethod
    def read(arrays):
        """The skeleton ``arrays`` holds (``arrays``)."""
        return Skeleton(names=tuple(str(name) for name in arrays["bones"]), parents=np.asarray(arrays["parents"], dtype=np.int64),
                        rest=np.asarray(arrays["rest"], dtype=np.float64), tails=np.asarray(arrays["tails"], dtype=np.float64),
                        groups=tuple(str(group) for group in arrays["groups"]))

    @property
    def heads(self):
        return self.rest[:, :3, 3]

    def index(self, name):
        require(name in self.names, f"The skeleton has no bone {name}")
        return self.names.index(name)


def laid_out(generated, eyes, garments, hair, hangings):
    """The whole skeleton, parents first: the core (``core``, ``sockets``), then the chains of the skirt, the sleeves,
    the ribbon's tails, the pendant and its tassel, the hair (``hair``, ``hair_of``), the earrings' drops and
    the hairpin's. The skirt's chains turn away from the middle of its row at the band's bottom, the sleeves' from their
    forearm, the hair's and the drops' on her head from the upright line through the head's head, and the ribbon's and
    the pendant's from the upright line through root."""
    bones = core(generated, eyes)
    named = {bone.name: bone for bone in bones}
    torso = [named[name] for name in ("hips", "spine", "chest", "upper_chest")]
    centre = named["root"].head
    bones += sockets(generated, garments.band, torso)
    bones += skirt_chains(garments.skirt, garments.skirt_top, garments.pleats, torso)
    for side, _ in SIDES:
        bones += sleeve_chains(side, garments.sleeves[side], named[f"forearm_{side}"])
    bones += ribbon_chains(garments.ribbons, torso, centre)
    bones += pendant_chain(*hangings.pendant, hangings.pendant_tassel, torso, centre)
    back, locks, jaw = hair
    head = named["head"]
    bones += hair_chains(back, locks, jaw, head)
    for side, _ in SIDES:
        lobe, threads = hangings.earrings[side]
        bones += drop_chain(f"earring_{side}", lobe, threads, head.name, head.head)
    hook, threads = hangings.hairpin
    bones += drop_chain("hairpin", hook, threads, head.name, head.head)
    return Skeleton.of(bones)


def checks(skeleton, floor):
    """What is wrong with ``skeleton``, a list of sentences, empty when nothing is: its count and its groups', each name
    once and the game's names among them; root first and on the ``floor``, every parent before its children; every
    bone's rest matrix and tail finite, without which nothing more is measured; each rest matrix square, unit and turned
    as x, y and z, its Y along its bone; no bone shorter than SHORTEST; and the core on her left the mirror image of
    that on her right within MIRRORED."""
    refusals = []
    names, count = skeleton.names, len(skeleton.names)
    if count != sum(GROUPS.values()):
        refusals.append(f"The skeleton has {count} bones, not {sum(GROUPS.values())}")
    found = {group: skeleton.groups.count(group) for group in sorted(set(skeleton.groups))}
    if found != dict(sorted(GROUPS.items())):
        refusals.append(f"The skeleton's groups hold {found}, not {dict(sorted(GROUPS.items()))}")
    if len(set(names)) != count:
        refusals.append("A name is given to two bones")
    missing = [name for name in RUNTIME if name not in names]
    if missing:
        refusals.append(f"The game's bones {missing} are missing")
    parents = skeleton.parents
    if count == 0 or names[0] != "root" or parents[0] != -1 or bool(np.any(parents[1:] < 0)) \
            or bool(np.any(parents[1:] >= np.arange(1, count))):
        refusals.append("root is not first and alone without a parent, or a parent does not come before its child")
    elif skeleton.rest[0, 2, 3] != floor:
        refusals.append(f"root stands at the height {skeleton.rest[0, 2, 3]:.6f}, not on the floor at {floor:.6f}")
    finite = np.isfinite(skeleton.rest).all(axis=(1, 2)) & np.isfinite(skeleton.tails).all(axis=1)
    if not bool(finite.all()):
        return refusals + [f"{names[index]}'s rest matrix or tail is not finite" for index in np.flatnonzero(~finite)]
    rotations = skeleton.rest[:, :3, :3]
    off_square = np.abs(np.einsum("nji,njk->nik", rotations, rotations) - np.eye(3)).max(axis=(1, 2))
    span = skeleton.tails - skeleton.heads
    lengths = np.linalg.norm(span, axis=1)
    along_y = np.linalg.norm(span / np.maximum(lengths, 1e-300)[:, None] - rotations[:, :, 1], axis=1)
    bottom = np.abs(skeleton.rest[:, 3] - (0.0, 0.0, 0.0, 1.0)).max(axis=1)
    for index in np.flatnonzero((off_square > SQUARE) | (np.linalg.det(rotations) <= 0.0) | (along_y > SQUARE) | (bottom > 0.0)):
        refusals.append(f"{names[index]}'s rest matrix is not a turn and a move with its Y along it")
    for index in np.flatnonzero(lengths < SHORTEST):
        refusals.append(f"{names[index]} is {1000.0 * lengths[index]:.2f} mm long, under {1000.0 * SHORTEST:.0f}")
    mirror = np.array([-1.0, 1.0, 1.0])
    for index, name in enumerate(names):
        if skeleton.groups[index] not in ("torso", "eye", "arm", "finger", "leg") or not name.endswith("_L"):
            continue
        twin = f"{name[:-2]}_R"
        if twin not in names:
            refusals.append(f"{name} has no twin {twin}")
            continue
        other = names.index(twin)
        apart = max(float(np.linalg.norm(skeleton.heads[index] - mirror * skeleton.heads[other])),
                    float(np.linalg.norm(skeleton.tails[index] - mirror * skeleton.tails[other])))
        if apart > MIRRORED:
            refusals.append(f"{name} lies {1000.0 * apart:.2f} mm from the mirror image of {twin}, over {1000.0 * MIRRORED:.1f}")
    return refusals
