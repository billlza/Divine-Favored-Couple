"""Idealised proportions on top of a solved identity.

The reference paintings do not show a real face. Against a real one with the same eyes, the face
below the eyes is shorter, though hardly narrower, and the eyes are a little larger with larger irises.
The identity space cannot go there - pushed that far its regions disagree and the surface lumps
(journal, 2026-11-20) - and the anatomy limits forbid it by design. So the departure is made here,
openly and within stated bounds: each eye grows about its own centre, the face below the eyes shrinks
towards the bridge of the nose - in height and depth by one scale, across by another - the jaw can narrow
further from its angle to the chin, the parts are blended into the unchanged skull through smooth per-vertex
weights, and a few soft spots of the face can be pushed by a few millimetres. That is the ``Rig``.

Every vertex ends up with one scale along each axis and one offset. An expression shape therefore carries
over by those scales, and whatever has weight one in a region - an eyeball with its lids - keeps its exact shape.

A style may also bring the upper lids down over the iris, raise the outer corners of the eyes and raise a roll of skin
under the lower lids: how far, and within what bounds, is said here (``Style.lid_drop``); the lids are shaped about the
eyes before the Rig, by ``lids.shaping``.
"""
import heapq
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import document, ict, segments
from .ease import smoothstep
from .fit import triangulate, vertex_normals
from .paths import require

L = ict.LANDMARKS_68
MM = 0.001
# Everything of one eye besides the skin of its lids: these go with the eye as a whole.
EYE_PARTS = ("eye_socket", "eyeball", "lacrimal", "eye_blend", "eye_occlusion", "lashes")
# The skin that goes with an eye: all of it inside EYE_CORE of an ellipsoid about the globe with the radii EYE_REACH
# (across, in depth, in height; metres), none beyond it. The reach takes in the brow, the temple, the side of the
# nose and the top of the cheek, so that the change of size from the eye to the face is spread over 25 mm and more
# of skin. Over a narrow band the skin creases under the eye and folds at the temple (journal, 2026-11-20).
EYE_REACH = (0.046, 0.075, 0.042)
EYE_CORE = 0.35
# A handle has its full effect on skin further from an eye than this share of the reach, and none inside the core:
# the lids keep their fit to the globe.
HANDLE_CLEAR = 0.60
# The skin, with the lining of the mouth that hangs from the lips.
SKIN_STOP = ict.REGIONS["mouth_socket"][1]
# The outside of the head and neck, where the handles sit.
SURFACE_STOP = ict.REGIONS["head_neck"][1]
# The lining of the mouth, which the gums and the teeth stand in.
LINING = slice(*ict.REGIONS["mouth_socket"])
# Gums, tongue and teeth: they ride with the lips as one piece.
INNER_MOUTH = slice(ict.REGIONS["gums_tongue"][0], ict.REGIONS["teeth"][1])
# The lining hangs from the lips by its rim, the vertices of it that share an edge with the skin inside the lips, and
# further in the gums, the tongue and the teeth stand in it. A handle moves the lining with the skin, each vertex by its
# own share of the push, and the inside of the mouth by the share of the lips. Where the two differed, the handles of H
# took the gums and the teeth through the lining at up to 251 of their vertices in a pose of the gate and 384 with the
# jaw open, by up to 2.6 mm. So away from its rim the lining also takes what the inside of the mouth is pushed by apart
# from it (``MouthLining``; distances along the lining on the neutral mesh): across itself, along its normal at rest,
# none of it up to ACROSS_START and all of it from ACROSS_FULL; along itself, none of it up to ALONG_START and all of it
# from ALONG_FULL, from where it moves with what stands in it in one piece. Taken whole from 3 mm, the push turned
# triangles of the lining over in a smile, where the corners of the mouth draw it out thin; taken across only however
# far in, it turned them over in the floor of the mouth and in the throat, where the lining is folded about as tightly
# as a push of the lips is long. As it is, it turns none over in an expression of H at full weight or a pose of the
# gate, and the handles of H take the gums and the teeth through the lining at up to 12 vertices in a pose of the gate
# and 47 with the jaw open, by up to 0.7 mm. A style that still turns a triangle of the lining over at rest is refused
# (``Rig``) (journal, 2026-11-23).
ACROSS_START, ACROSS_FULL = 0.003, 0.020
ALONG_START, ALONG_FULL = 0.020, 0.040

# The face below the eyes takes its own size gradually: none of it down to LOWER_START below the pupils, all of
# it from LOWER_FULL, about where the nose ends (metres at life size). The skull, the brow and the ears keep theirs.
LOWER_START, LOWER_FULL = 0.008, 0.048

# The largest departures a style may ask for. The model this pipeline replaces drew the irises at about
# 18.6 mm and the eyes at twice their size; these bounds keep each eye within 8% of its solved size, its iris
# within an eighth of the real one, and the face below the eyes within 15%.
# An iris may be as small as the anatomy limits allow, 11.44 - 1.5 x 0.58 mm (params/anatomy_priors.json). The
# paintings draw it as large as the tinted contact lenses that young women in China wear for it. The largest of
# those commonly sold are 14.5 mm across, but only their printed ring shows as iris, and that is about 13.8 mm
# (makers' specifications, e.g. 14.5 mm lenses printed to 13.8 mm); that is the largest a style may ask for.
FACE_SCALE = (0.85, 1.0)
EYE_SCALE = (1.0, 1.08)
EYE_SHIFT_MM = 3.0
LENS_IRIS_MM = 13.8
IRIS_MM = (10.6, LENS_IRIS_MM)
# The upper lid may be brought down over the iris (``lids.lowering``) until it hides this share of the iris's height
# at rest, seen along the base's forward axis. Laid over the eye afterwards (``lids.drape``), the edge rides up over the
# bulge of the cornea a little: a lid asked to hide a fifth hides about 0.19.
LID_COVER = (0.0, 0.3)
# A lid edge less than 2.5 mm above the centre of the pupil is the clinical mark of a drooping lid. Whatever share it
# hides, a lid is brought no closer to the pupil than this, in millimetres on the posed head: over the largest iris a style
# may draw, a lid that hides 0.3 of it stands 2.76 mm above the centre, over one of 12 mm only 2.4 mm.
LID_MARGIN_MM = 2.5
# Nor does it come down by more than this over the pupil, in millimetres on the posed head: one and a half standard
# deviations of the opening between the lids (params/anatomy_priors.json, fissure_height).
LID_DROP_MM = 2.25
# The outer corner of each eye may be raised this far, in millimetres on the posed head (``lids.lift``). Raised 2 mm at
# the end of a fissure 27 mm long (params/anatomy_priors.json, fissure_width), the line between the corners turns up by
# 4.2 degrees: within one and a half standard deviations of the canthal tilt (canthal_tilt, 4.4 degrees).
CORNER_LIFT_MM = (0.0, 2.0)
# A roll of skin under each lower lid, the pretarsal roll (``lids.roll``), may stand out this far below the pupil, in
# millimetres on the posed head. At the most, on the smallest head and eyes the bounds allow, it shears the skin by 0.51
# at most, below the 0.6 a style's handle may shear it by (HANDLE_SLOPE); a roll of 1 mm would shear it by 0.64.
ROLL_MM = (0.0, 0.8)
# The jaw may narrow from the height of its angle to the chin (``tapering``): at the height of the chin it is drawn
# towards the midline by up to this share of its breadth there, on top of ``face_width``. A taper shears the skin of
# the jaw in proportion to itself, on E by 1.68 times the taper: by 0.42 at a quarter, by 0.50 at 0.3 and by 0.67 at
# 0.4, and by the 0.6 a style may shear the skin by (HANDLE_SLOPE) at 0.357 (journal, 2026-11-21). So the most a style
# may ask for is 0.3: alone it stays a sixth below that slope, which leaves a handle on the jaw a little room. What a
# taper and the handles do together to the head in hand, the ``Rig`` measures.
JAW_TAPER = (0.0, 0.3)
# A handle moves the skin at its spot by the whole push and none at its radius, along an S-curve of the distance from
# the spot whose steepest slope, half way out, is 1.5 over the radius (``ease.smoothstep``). Two points of the skin
# differ in their distances from the spot by no more than they lie apart, so their shares of the push differ by at most
# 1.5 over the radius for each unit they lie apart: whichever way it pushes, the falloff of a handle shears the skin by
# no more than 1.5 times the length of the push over the radius. A push of 5 mm over 10 mm, a slope of 0.75, creased
# the base of the nostril (journal, 2026-11-20, fifth round), and a style may shear the skin by HANDLE_SLOPE at most.
# Three things are checked:
# - Each number of a push - outward, forward, up - lies within HANDLE_MM (``read``). That bounds the push along each
#   axis and not its length: the chin of F, G and H goes 0.5 mm forward and 6 mm up, 6.02 mm in all.
# - The length of a push is at most HANDLE_SLOPE x radius / 1.5, the length at which the falloff alone shears the skin
#   by HANDLE_SLOPE (``Handle.reach_mm``, ``read``).
# - The handles and the taper of a style, as they move the solved head together, shear no edge of its skin more steeply
#   than HANDLE_SLOPE (``shear``): the ``Rig`` measures it and refuses the style. The falloff is not all there is to
#   it: a push also dies away towards the eyes (HANDLE_CLEAR), handles that reach the same skin add up, and so do a
#   handle and the taper. The cheekbone pushed 6 mm shears the skin beside the eye by 0.74, where its falloff accounts
#   for 0.45; the lips pushed 6 mm forward and the chin 6 mm back shear the skin between them by 0.65, and by 0.34 and
#   0.40 alone (journal, 2026-11-21).
# The scale of the face and the size of the eyes are not pushes and are not held to HANDLE_SLOPE. Where the face meets
# the ears, which keep their size, the whole Rig shears the skin by 0.70 on F, G and H, whose face is 6% smaller in
# height and depth, and by 1.14 on E, whose face is 8% smaller every way (journal, 2026-11-21). Nor is the shaping of
# the lids part of what the Rig measures: it is done before the Rig, and the roll under the lids has its own bound
# (ROLL_MM).
HANDLE_MM = 6.0
HANDLE_SLOPE = 0.6


@dataclass(frozen=True)
class Handle:
    """A soft spot of the face: a blend of landmarks on the subject's left, how far it reaches, and whether there is one on each side.

    The landmarks blend to a point that may lie inside the face; the handle sits on the skin nearest to it, so
    the skin there moves by the whole push and the rest of the skin by less.
    """
    blend: dict
    radius: float
    paired: bool

    @property
    def reach_mm(self):
        """The longest push this handle may be given, in millimetres: the one whose falloff alone shears the skin by HANDLE_SLOPE."""
        return HANDLE_SLOPE * self.radius / (1.5 * MM)


HANDLES = {
    # The hollow under the cheekbone, between the corner of the mouth and the jaw line.
    "cheek": Handle({45: 0.25, 54: 0.25, 13: 0.50}, 0.030, True),
    # The cheekbone, below and outside the outer corner of the eye.
    "zygoma": Handle({45: 0.60, 15: 0.25, 54: 0.15}, 0.020, True),
    # The jaw line below the cheek, about 20 mm in front of the angle of the jaw, at the height of the angle: it barely
    # reaches the angle itself, where the jaw is broadest, and moves it by under a tenth of its push (journal, 2026-11-21).
    "jaw": Handle({12: 1.0}, 0.026, True),
    # The base of the nose with the upper lip under it: raised, the nose and the mouth sit closer to the eyes.
    "midface": Handle({33: 1.0}, 0.030, False),
    "lips": Handle({62: 0.5, 66: 0.5}, 0.026, False),
    # The front of the chin, below the fold under the lower lip.
    "chin": Handle({57: 0.35, 8: 0.65}, 0.022, False),
    # The jaw line beside the chin: pushed out, the chin rounds rather than pointing.
    "chin_side": Handle({9: 0.5, 10: 0.5}, 0.020, True),
    # The wing of the nostril: pulled in, the base of the nose narrows. It takes the skin beside the wing with it;
    # over 10 mm a pull of 5 mm creased the base of the wing (journal, 2026-11-20, fifth round).
    "nostril": Handle({35: 1.0}, 0.014, True),
    # The tip of the nose: raised and drawn back, the nose is shorter and turns up a little.
    "nose_tip": Handle({30: 1.0}, 0.012, False),
    # The corner of the mouth: pulled in, the mouth narrows.
    "mouth_corner": Handle({54: 1.0}, 0.010, True),
}


@dataclass(frozen=True)
class Style:
    """How far a face departs from its solved identity.

    Lengths are metres. Those of the eyes - the iris, the lids - are as the posed head has them, at its own size; the
    shift of the eyes and the pushes of the handles are at the base's size, before the head takes its own
    (``subject.Subject.sizes``), as the Rig moves the solved head.
    """
    identity: Path
    label: str
    face_scale: float         # the face below the eyes in height and depth, about the bridge of the nose
    face_width: float         # the same face across, about the midline
    jaw_taper: float          # the share of its breadth the jaw is drawn in by at the chin, and less up to its angle
    eye_scale: float          # each eye with its lids, about the centre of its globe
    eye_shift: tuple          # outward, back, up
    iris_diameter: float
    lid_cover: float          # the share of the iris's height the upper lid hides at least, at rest (``lid_drop``)
    corner_lift: float        # how far the outer corner of each eye is raised
    pretarsal_roll: float     # how far the roll of skin under each lower lid stands out below the pupil
    handles: dict             # name -> (outward, forward, up)

    @property
    def lid_height(self):
        """How far above the centre of the pupil an upper lid stands that hides ``lid_cover`` of the iris."""
        return (0.5 - self.lid_cover) * self.iris_diameter

    def lid_drop(self, shown, side):
        """How far the upper lid of the ``side`` eye has to come down over the pupil to hide ``lid_cover`` of the iris,
        where its edge stands ``shown`` above the centre of the pupil, both at rest on the posed head.

        None where it hides that much already, and none when the style asks for none, wherever the lid stands. It
        comes down by no more than LID_DROP_MM.
        """
        if self.lid_cover == 0.0:
            return 0.0
        drop = max(shown - self.lid_height, 0.0)
        require(drop <= LID_DROP_MM * MM, f"Hiding {self.lid_cover} of the iris would bring the {side} upper lid down "
                                          f"{1000.0 * drop:.2f} mm; a style may bring it down no more than {LID_DROP_MM} mm")
        return drop


def read(path):
    """Load a ``hero.style`` file. The identity it names is resolved against the file's own folder.

    Version 2 dropped version 1's ``lid_rest``, a share of a blink the upper lids held in every expression: it closed
    the eyes further than either painting shows them, and a blink held part of the way cuts the lids into the eye
    (journal, 2026-11-20, sixth round). Version 3 adds ``lid_cover`` and ``outer_corner_lift_mm``, which turn the lids
    about the eye instead (``lids.lowering``, ``lids.lift``), and version 4 ``pretarsal_roll_mm``, the roll of skin
    under the lower lids (``lids.roll``), and ``jaw_taper``, the narrowing of the jaw towards the chin (``tapering``);
    zero leaves them as solved. Earlier versions are refused.
    """
    loaded = document.load(path, "hero.style", 4, required=("identity", "face_scale", "face_width", "jaw_taper", "eyes", "handles"),
                           optional=("label", "notes"))
    eyes = document.fields(path, "eyes", loaded["eyes"], ("scale", "outward_mm", "back_mm", "up_mm", "iris_diameter_mm", "lid_cover",
                                                          "outer_corner_lift_mm", "pretarsal_roll_mm"))
    name = loaded["identity"]
    require(isinstance(name, str) and 0 < len(name) <= 255 and name.isprintable(),
            f"{path}: identity must name a file, as a path of 1 to 255 printable characters")
    identity = (path.parent / name).resolve()
    require(identity.is_file(), f"{path} names an identity that does not exist: {identity}")
    require(isinstance(loaded.get("label", ""), str), f"{path}: label must be text")
    require(isinstance(loaded["handles"], dict), f"{path}: handles must be an object")
    handles = {}
    for name, push in loaded["handles"].items():
        require(name in HANDLES, f"{path}: unknown handle {name}")
        require(isinstance(push, list) and len(push) == 3, f"{path}: handle {name} needs outward, forward and up in millimetres")
        outward, forward, up = (document.number(path, f"handle {name}", value, -HANDLE_MM, HANDLE_MM) for value in push)
        require(HANDLES[name].paired or outward == 0.0, f"{path}: handle {name} lies on the midline and cannot move sideways")
        length, reach = math.hypot(outward, forward, up), HANDLES[name].reach_mm
        require(length <= reach, f"{path}: handle {name} is pushed {length:.3f} mm, further than the {reach:.3f} mm at which its falloff "
                                 f"over {HANDLES[name].radius / MM:.0f} mm shears the skin by {HANDLE_SLOPE}")
        handles[name] = (outward * MM, forward * MM, up * MM)
    style = Style(
        identity=identity,
        label=loaded.get("label", ""),
        face_scale=document.number(path, "face_scale", loaded["face_scale"], *FACE_SCALE),
        face_width=document.number(path, "face_width", loaded["face_width"], *FACE_SCALE),
        jaw_taper=document.number(path, "jaw_taper", loaded["jaw_taper"], *JAW_TAPER),
        eye_scale=document.number(path, "eyes.scale", eyes["scale"], *EYE_SCALE),
        eye_shift=tuple(document.number(path, f"eyes.{name}", eyes[name], -EYE_SHIFT_MM, EYE_SHIFT_MM) * MM
                        for name in ("outward_mm", "back_mm", "up_mm")),
        iris_diameter=document.number(path, "eyes.iris_diameter_mm", eyes["iris_diameter_mm"], *IRIS_MM) * MM,
        lid_cover=document.number(path, "eyes.lid_cover", eyes["lid_cover"], *LID_COVER),
        corner_lift=document.number(path, "eyes.outer_corner_lift_mm", eyes["outer_corner_lift_mm"], *CORNER_LIFT_MM) * MM,
        pretarsal_roll=document.number(path, "eyes.pretarsal_roll_mm", eyes["pretarsal_roll_mm"], *ROLL_MM) * MM,
        handles=handles,
    )
    require(style.lid_height >= LID_MARGIN_MM * MM,
            f"{path}: hiding {style.lid_cover} of a {1000.0 * style.iris_diameter:.1f} mm iris leaves the upper lid "
            f"{1000.0 * style.lid_height:.2f} mm above the centre of the pupil; a style may bring it no closer than "
            f"{LID_MARGIN_MM} mm, the mark of a drooping lid")
    return style


def regions(points, masks, centres):
    """Weights of the left eye, the right eye, the skull and the face below the eyes at every vertex: ``(4, V)``, columns summing to one.

    ``points`` is the solved head, ``masks`` its segment weights (``segments.masks``) and ``centres`` the centre of each eye's globe.
    """
    require(masks.shape == (len(segments.NAMES), len(points)), "The segment weights must cover every vertex")
    eyes = {}
    for side in ("L", "R"):
        eyes[side] = 1.0 - smoothstep(np.linalg.norm((points - centres[side]) / np.asarray(EYE_REACH), axis=1), EYE_CORE, 1.0)
    for side, other in (("L", "R"), ("R", "L")):
        for part in EYE_PARTS:
            eyes[side][slice(*ict.REGIONS[f"{part}_{side}"])] = 1.0
            eyes[other][slice(*ict.REGIONS[f"{part}_{side}"])] = 0.0
    crowded = np.maximum(eyes["L"] + eyes["R"], 1.0)
    left, right = eyes["L"] / crowded, eyes["R"] / crowded
    rest = 1.0 - left - right
    segment = dict(zip(segments.NAMES, masks))
    height = points[:, 2]
    pupils = 0.5 * (centres["L"][2] + centres["R"][2])
    # The neck goes with the jaw where it meets it and stays where it meets the shoulders.
    skin = slice(0, ict.REGIONS["head_neck"][1])
    carried = smoothstep(height, float(height[skin].min()), float(points[L[8], 2]))
    face = segment["nose"] + segment["mouth"] + segment["jaw"] + segment["cheeks"] + segment["eyes"] + segment["neck"] * carried
    lower = rest * face * smoothstep(pupils - height, LOWER_START, LOWER_FULL)
    return np.stack([left, right, rest - lower, lower])


def tapering(points, masks, face):
    """The share of a style's ``jaw_taper`` that each vertex takes: ``(V,)``, from 0 to 1.

    ``points`` and ``masks`` are as for ``regions``, and ``face`` is the weight of the face below the eyes that it gives.
    The share is nothing down to the height of the angle of the jaw, where the jaw is broadest (landmark 12), and the
    whole from the height of the chin (landmark 8) down, rising between them with no slope at either end. It goes with
    the face and not with the neck, which keeps its breadth.

    The lining of the mouth and the gums, the tongue and the teeth in it take the share of the lips in one piece: none,
    as the lips lie above the angle of the jaw. The gums and the teeth keep their shape, so the lining round them keeps
    its breadth with them. Narrowed by its own height, the lining closes on them: at a taper of a quarter up to 74 of
    their vertices came through it, by up to 0.5 mm (journal, 2026-11-21).

    The ``Rig`` narrows the face across by that share of the taper, about the midline. Across a level section of the
    jaw the share follows the weight of the face, which falls to nothing towards the neck: on H, in one band of the
    jaw 4 mm high, it runs from none to 0.66 of the taper, and in the band at the chin from none to the whole (journal,
    2026-11-22). A section therefore narrows most at its front and less round towards the neck, as smoothly as the
    weights change. A handle that draws a spot of the jaw line in instead dents the cheek round the spot and creases it
    beside the chin (journal, 2026-11-21).
    """
    angle, chin = float(points[L[12], 2]), float(points[L[8], 2])
    require(angle > chin, "The angle of the jaw does not lie above the chin on the solved head, so the jaw cannot taper between them")
    share = face * (1.0 - masks[segments.NAMES.index("neck")]) * smoothstep(angle - points[:, 2], 0.0, angle - chin)
    lips = 0.5 * (share[L[62]] + share[L[66]])
    share[LINING] = lips
    share[INNER_MOUTH] = lips
    return share


def skin_edges(model):
    """The edges of the outside of the head and neck, the skin a style may shear only so steeply: pairs of vertices, ``(E, 2)``."""
    edges = ict.edges(model)
    return edges[np.all(edges < SURFACE_STOP, axis=1)]


@dataclass(frozen=True)
class MouthLining:
    """The lining of the mouth, as the ``Rig`` holds it to the gums, the tongue and the teeth that stand in it.

    ``reach`` is how far each vertex of the lining, in the order of ``LINING``, lies from its rim by the shortest way
    along the lining's own edges on the neutral mesh, in metres: ``(n,)``. ``triangles`` are the polygons wholly on the
    lining, as triangles of source vertex indices that face the way their polygons do: ``(T, 3)``. Every vertex of the
    lining is a corner of one, and triangles that share an edge face the same way, so that every vertex has a normal.
    """
    reach: np.ndarray
    triangles: np.ndarray

    def __post_init__(self):
        count = LINING.stop - LINING.start
        require(self.reach.shape == (count,) and bool(np.all(np.isfinite(self.reach) & (self.reach >= 0.0))),
                f"The lining of the mouth needs how far each of its {count} vertices lies from its rim, as a length")
        require(self.triangles.ndim == 2 and self.triangles.shape[1] == 3 and len(self.triangles) > 0
                and np.issubdtype(self.triangles.dtype, np.integer),
                "The triangles of the lining of the mouth are triples of vertex indices, at least one of them")
        require(bool(np.all((self.triangles >= LINING.start) & (self.triangles < LINING.stop))),
                "A triangle of the lining of the mouth has a corner off the lining")
        cornered = np.zeros(count, dtype=bool)
        cornered[self.triangles.ravel() - LINING.start] = True
        require(bool(cornered.all()), "The lining of the mouth has vertices that are corners of none of its triangles, and so no "
                                      f"normal: {int(count - cornered.sum())} of them")
        # Two triangles that share an edge and face the same way run along it in opposite directions.
        sides = np.concatenate([self.triangles[:, pair] for pair in ((0, 1), (1, 2), (2, 0))])
        require(len(np.unique(sides, axis=0)) == len(sides),
                "Triangles of the lining of the mouth that share an edge run along it the same way: they face opposite ways, or "
                "one repeats the other")

    @property
    def held_across(self):
        """How much of what the inside of the mouth is pushed by apart from it each vertex of the lining takes across
        itself, along its normal: ``(n,)``, none up to ACROSS_START from the rim and the whole from ACROSS_FULL, with no
        slope at either end."""
        return smoothstep(self.reach, ACROSS_START, ACROSS_FULL)

    @property
    def held_along(self):
        """How much of the same each vertex takes along the lining: ``(n,)``, none up to ALONG_START from the rim and the
        whole from ALONG_FULL, with no slope at either end."""
        return smoothstep(self.reach, ALONG_START, ALONG_FULL)

    def normals(self, points):
        """The normal of the lining at each of its vertices on the head ``points``, of unit length: ``(n, 3)``."""
        require(bool(np.isfinite(points[LINING]).all()), "On this head the lining of the mouth does not lie at finite places")
        normals = vertex_normals(points, self.triangles)[LINING]
        require(bool(np.all(np.abs(np.linalg.norm(normals, axis=1) - 1.0) < 1e-9)),
                "On this head the lining of the mouth has no normal at a vertex: its triangles there have no area, or cancel")
        return normals

    def turned(self, before, after):
        """How many triangles of the lining face, on the head ``after``, against the way they face on the head ``before``
        in the same frame, or lie edge on to it."""
        require(bool(np.isfinite(before[LINING]).all() and np.isfinite(after[LINING]).all()),
                "The lining of the mouth does not lie at finite places on both heads, so whether it turns over cannot be told")

        def faces(points):
            a, b, c = (points[self.triangles[:, corner]] for corner in range(3))
            return np.cross(b - a, c - a)
        return int(np.count_nonzero(np.sum(faces(before) * faces(after), axis=1) <= 0.0))


def mouth_lining(model):
    """The lining of the mouth of the source mesh (``MouthLining``). Its rim is the vertices of it that share an edge with the skin.

    A lining that meets anything but the skin, hangs from no skin, has vertices that cannot be reached along its own
    edges from its rim, or has no polygon wholly its own is refused.
    """
    points, edges = model.neutral, ict.edges(model)
    inside = (edges >= LINING.start) & (edges < LINING.stop)
    leaving = inside.any(axis=1) & ~inside.all(axis=1)
    require(bool(np.all(edges[leaving][~inside[leaving]] < LINING.start)), "The lining of the mouth meets something besides the skin")
    rim = np.unique(edges[leaving][inside[leaving]]).tolist()
    require(len(rim) > 0, "The lining of the mouth hangs from no skin")
    along = {}
    for first, second in edges[inside.all(axis=1)].tolist():
        length = float(np.linalg.norm(points[first] - points[second]))
        along.setdefault(first, []).append((second, length))
        along.setdefault(second, []).append((first, length))
    # The shortest way to every vertex, found outwards from the rim in order of distance (Dijkstra).
    reach = dict.fromkeys(rim, 0.0)
    queue = [(0.0, vertex) for vertex in rim]
    while queue:
        travelled, vertex = heapq.heappop(queue)
        if travelled > reach[vertex]:
            continue
        for neighbour, length in along.get(vertex, ()):
            if travelled + length < reach.get(neighbour, math.inf):
                reach[neighbour] = travelled + length
                heapq.heappush(queue, (travelled + length, neighbour))
    count = LINING.stop - LINING.start
    require(len(reach) == count,
            f"The lining of the mouth has vertices that cannot be reached along it from its rim: {count - len(reach)} of them")
    corners = model.poly_verts
    own = np.flatnonzero(np.logical_and.reduceat((corners >= LINING.start) & (corners < LINING.stop), model.poly_offsets[:-1]))
    require(len(own) > 0, "The lining of the mouth has no polygon wholly its own")
    loops, loop_starts = ict.polygon_loops(model, own)
    return MouthLining(reach=np.array([reach[vertex] for vertex in range(LINING.start, LINING.stop)]),
                       triangles=triangulate(corners[loops], loop_starts))


def shear(points, edges, moved):
    """How steeply a change of shape shears the skin: the most by which one end of an edge moves otherwise than the other,
    for each unit of the edge's length.

    ``points`` is the head before the change, ``edges`` the edges of its skin (``skin_edges``) and ``moved`` how far the
    change moves every vertex. Skin that moves in one piece is not sheared at all.
    """
    require(edges.ndim == 2 and edges.shape[1] == 2 and len(edges) > 0, "The edges of the skin are pairs of vertices, at least one of them")
    first, second = edges[:, 0], edges[:, 1]
    length = np.linalg.norm(points[first] - points[second], axis=1)
    require(bool(np.all(length > 0.0)), "The two ends of an edge of the skin lie in one place, so its shear cannot be measured")
    return float((np.linalg.norm(moved[first] - moved[second], axis=1) / length).max())


class Rig:
    """The scales and the offset that take each vertex of the solved head, in any expression, to its place in the styled one."""

    def __init__(self, points, masks, edges, lining, centre, style):
        """``points`` is the solved head at rest, at life size and in the base's frame.

        ``masks`` are its segment weights, ``edges`` the edges of its skin (``skin_edges``), ``lining`` the lining of its
        mouth (``mouth_lining``) and ``centre`` the centre of each eye's globe on it. A style whose handles and taper
        together shear that skin more steeply than HANDLE_SLOPE is refused, and so is one that turns a triangle of the
        lining of the mouth over on this head at rest.
        """
        left, right, skull, face = regions(points, masks, centre)
        # The face shrinks towards the bridge of the nose at the height of the pupils, so its front stays under the brow.
        pivot = np.array([0.0, points[L[27], 1], 0.5 * (centre["L"][2] + centre["R"][2])])
        outward, back, up = style.eye_shift
        lower = np.array([style.face_width, style.face_scale, style.face_scale])
        self.gain = (skull + (left + right) * style.eye_scale)[:, None] + face[:, None] * lower
        # The jaw narrows towards the midline, where the pivot lies: the taper changes no offset.
        narrowing = style.face_width * style.jaw_taper * tapering(points, masks, face)
        self.gain[:, 0] -= narrowing
        self.offset = face[:, None] * (1.0 - lower) * pivot
        for weight, side, sign in ((left, "L", 1.0), (right, "R", -1.0)):
            self.offset += weight[:, None] * (centre[side] * (1.0 - style.eye_scale) + np.array([sign * outward, back, up]))
        unpushed = self.offset.copy()
        # Handles push the skin. They leave the eyes alone, and the inside of the mouth follows the lips in one piece. The
        # lining of the mouth goes with the skin, and away from its rim it also takes what the inside of the mouth is
        # pushed by apart from it: across itself, along its normal at rest, from ACROSS_START, and along itself from
        # ALONG_START.
        free = np.zeros(len(points))
        free[:SKIN_STOP] = 1.0
        for side in ("L", "R"):
            free *= smoothstep(np.linalg.norm((points - centre[side]) / np.asarray(EYE_REACH), axis=1), EYE_CORE, HANDLE_CLEAR)
        normals = lining.normals(points)
        across, along = lining.held_across[:, None], lining.held_along[:, None]
        surface = points[:SURFACE_STOP]
        for name, (aside, forward, lift) in style.handles.items():
            handle = HANDLES[name]
            spot = sum(share * points[L[index]] for index, share in handle.blend.items())
            for sign in (1.0, -1.0) if handle.paired else (1.0,):
                place = surface[np.argmin(np.linalg.norm(surface - spot * np.array([sign, 1.0, 1.0]), axis=1))]
                push = np.array([sign * aside, -forward, lift])
                share = (1.0 - smoothstep(np.linalg.norm(points - place, axis=1), 0.0, handle.radius)) * free
                lips = 0.5 * (share[L[62]] + share[L[66]])
                self.offset += share[:, None] * push
                apart = (lips - share[LINING])[:, None] * push
                normal = np.sum(normals * apart, axis=1, keepdims=True) * normals
                self.offset[LINING] += across * normal + along * (apart - normal)
                self.offset[INNER_MOUTH] += lips * push
        # What the handles and the taper move the solved head by, apart from the scale of the face and the size of the eyes.
        moved = self.offset - unpushed
        moved[:, 0] -= narrowing * points[:, 0]
        steepest = shear(points, edges, moved)
        require(steepest <= HANDLE_SLOPE, f"The handles and the taper of the style together shear the skin of the head by {steepest:.3f}, "
                                          f"more steeply than the {HANDLE_SLOPE} a style may shear it by")
        turned = lining.turned(points, self.apply(points))
        require(turned == 0, f"The style turns triangles of the lining of the mouth over on this head at rest: {turned} of them")

    def apply(self, points):
        """The styled position of every vertex of the solved head ``points``, at rest or in an expression."""
        require(points.shape == self.offset.shape, "The style was built for another mesh")
        return points * self.gain + self.offset
