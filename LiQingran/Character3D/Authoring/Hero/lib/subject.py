"""The head being made: a solved identity, optionally a style on top of it, in any expression.

Every stage that needs the character's head asks here, so the order of the steps lives in one place:
the solved shape, the expression, the lids following the gaze and shutting with the blink, the style's shaping of
the lids, the rest of the style, the size of the head, the lids laid over the eyes the renderer builds, and last the
level carriage.
"""
import math
from dataclasses import dataclass, field

import numpy as np

from . import document, globe, ict, identity, lids, measure, posture, proportion, segments
from .paths import ICT_PACK, require

# How far an eye turns from straight ahead to look at something, in radians. A human eye turns about 45 to 50 degrees
# before the head has to turn with it; the limit is set at the upper end of that range, so that no gaze an eye can hold
# is refused. The cameras the gate turns the eyes to ask for 23 degrees at the most, the ones beside and behind the
# head for 92 and 152 (journal, 2026-11-21).
EYE_TURN = math.radians(50.0)


def read_pose(path, model):
    """Expression weights of a ``hero.pose`` file."""
    weights = document.load(path, "hero.pose", 1, required=("weights",), optional=("notes",))["weights"]
    require(isinstance(weights, dict), f"{path}: weights must be an object")
    for name, weight in weights.items():
        require(name in model.expression_names, f"Unknown expression in {path}: {name}")
        document.number(path, name, weight, 0.0, 1.0)
    return weights


@dataclass(frozen=True)
class Base:
    """The head base and what is derived from it once: its identity space, its ear region, its gauge, the edges of its skin
    and the lining of its mouth."""
    model: ict.IctModel
    space: identity.Space
    ears: np.ndarray
    gauge: measure.Gauge
    edges: np.ndarray
    mouth_lining: proportion.MouthLining

    @staticmethod
    def load():
        model = ict.IctModel.load(ICT_PACK)
        ears = identity.region("ears", len(model.neutral))
        return Base(model=model, space=identity.Space.load(model), ears=ears, gauge=measure.Gauge(model, ears),
                    edges=proportion.skin_edges(model), mouth_lining=proportion.mouth_lining(model))

    def region(self, name):
        """Per-vertex weight of a region the head correspondence carries ("scalp", "ears")."""
        return identity.region(name, len(self.model.neutral))


@dataclass(frozen=True)
class Subject:
    base: Base
    coefficients: np.ndarray
    scale: float
    style: object            # proportion.Style, or None for the solved head as it is
    # What the style does to the solved head, found on it at rest as the subject is made, so that a style this head
    # cannot take is refused before anything is built of it: the shaping of its lids (``lids.Shaping``, ``_shaping``),
    # and the scales and offsets of the rest (``proportion.Rig``). Neither is there without a style.
    shaping: object = field(init=False, repr=False, compare=False)
    rig: object = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        shaping = rig = None
        if self.style is not None:
            rest = self.rest()
            shaping = self._shaping(rest)
            rig = proportion.Rig(rest, self.base.space.masks, self.base.edges, self.base.mouth_lining, shaping.centres, self.style)
        # Set as a frozen dataclass sets what it derives from its fields.
        object.__setattr__(self, "shaping", shaping)
        object.__setattr__(self, "rig", rig)

    @staticmethod
    def solved(base, path):
        """The identity stored at ``path``, with its real proportions."""
        coefficients, scale = identity.read(path, base.space)
        return Subject(base=base, coefficients=coefficients, scale=scale, style=None)

    @staticmethod
    def styled(base, path):
        """The style stored at ``path``, on the identity it names."""
        style = proportion.read(path)
        coefficients, scale = identity.read(style.identity, base.space)
        return Subject(base=base, coefficients=coefficients, scale=scale, style=style)

    @staticmethod
    def anchor(base, name, scale):
        """One of the labelled starting heads, for studies."""
        require(name in base.space.anchors, f"Unknown anchor {name}")
        return Subject(base=base, coefficients=base.space.uniform(base.space.anchors[name]), scale=scale, style=None)

    @property
    def iris_diameter(self):
        return self.style.iris_diameter if self.style else globe.REAL_IRIS

    @property
    def sizes(self):
        """Size of the head, of the face below the eyes and of the eyes relative to life size: what is laid on each is sized by it.

        The face's is its height: a style that keeps the face's width (``face_width``) still sizes what is laid on the face by its height.
        """
        face, eyes = (self.style.face_scale, self.style.eye_scale) if self.style else (1.0, 1.0)
        return {"head": self.scale, "face": self.scale * face, "eyes": self.scale * eyes}

    @property
    def eye_spec(self):
        """The proportions of the eyes the renderer builds for this head."""
        return globe.EyeSpec.sized(self.iris_diameter, self.style.eye_scale if self.style else 1.0)

    def rest(self):
        """The solved head at rest: life size, the base's frame, no style."""
        return self.base.space.shape(self.base.model, self.coefficients)

    def shape(self, expression=None, gaze=posture.LEVEL_PITCH):
        """Vertex positions in the base's frame, at the head's own size.

        ``expression`` maps the base's shape names to weights. ``gaze`` is how far above the base's forward axis
        the eyes look, in radians: a level gaze on a level head by default. The lids follow it and are laid over
        eyes that look straight ahead along it.
        """
        points = self._composed(expression, gaze)
        # Straight ahead along the gaze, seen on the level head.
        ahead = posture.pitched(np.array([0.0, -1.0, 0.0]), posture.LEVEL_PITCH - gaze)
        return lids.drape(points, self._eyes(points, {side: ahead for side in lids.SIDES}), self.base.gauge.linings)

    def _eyes(self, points, sights):
        """The eyes of ``points`` (the base's frame, the head's size), each looking along its line of sight in ``sights``.

        The lines of sight are given on the level head, where kappa turns each optical axis about the vertical as
        the renderer turns the eyes it builds; the eyes are returned in the base's frame.
        """
        spec = self.eye_spec
        eyes = {}
        for side in lids.SIDES:
            centre, radius = self.base.gauge.globe(points, side)
            axis = posture.pitched(globe.optical_axis(sights[side], side), -posture.LEVEL_PITCH)
            eyes[side] = globe.Eye(centre=centre, radius=radius, axis=axis, spec=spec)
        return eyes

    def _composed(self, expression, gaze):
        """``shape`` before the lids are laid over the eyes."""
        model = self.base.model
        weights = dict(expression or {})
        rest = self.rest()
        blinks = {side: weights.get(f"eyeBlink_{side}", 0.0) for side in lids.SIDES}
        following = lids.follow(model, self.base.gauge, rest, gaze, blink=blinks)
        for name, weight in following.items():
            weights[name] = weights.get(name, 0.0) + weight
        points = rest.copy()
        for name, weight in weights.items():
            require(name in model.expression_names, f"Unknown expression: {name}")
            require(0.0 <= weight <= 1.0, f"Expression weight out of range: {name} = {weight:.3f}")
            points += weight * model.expression[model.expression_names.index(name)]
        for side in lids.SIDES:
            blink = weights.get(f"eyeBlink_{side}", 0.0)
            if blink:
                points += blink * lids.closure(model, self.base.gauge, rest, side)
        if self.style:
            # The lids are shaped about the eyes of the solved head before the Rig grows the eyes and moves the rest.
            points = self.rig.apply(self.shaping.apply(points, blinks))
        return points * self.scale

    def _shaping(self, rest):
        """The style's shaping of the lids of the solved head ``rest`` (``lids.shaping``).

        The style gives the lids' lengths on the posed head (``proportion.Style``), where the eyes are those of ``rest``
        grown by the style's scale and then with the head by its own (``sizes``); the shaping is found on ``rest``, so
        each length is divided by both. How far each upper lid stands above the pupil is read at rest along the base's
        forward axis, before the lids are laid over the eyes, which lifts the edge over the cornea a little.
        """
        gauge, size = self.base.gauge, self.sizes["eyes"]
        drops = {}
        for side in lids.SIDES:
            centre, _ = gauge.globe(rest, side)
            shown, _ = lids.show(gauge, rest, side, centre, 0.0)
            drops[side] = self.style.lid_drop(shown * size, side) / size
        return lids.shaping(self.base.model, gauge, rest, drops, self.style.corner_lift / size,
                            self.style.pretarsal_roll / size)

    def posed(self, expression=None, target=None):
        """The head held level on its neck, in metres: every vertex, and each eye as the renderer builds it (``globe.Eye``).

        The eyes look at the point ``target`` when one is given and straight ahead otherwise; the lids follow them
        and are laid over them. A target that either eye would have to turn further than EYE_TURN from straight ahead
        to look at is refused: the head, which is held level and faces forward, would have to turn to it.
        """
        neck = self.base.space.masks[segments.NAMES.index("neck")]

        def centres(points):
            """Where each eye's globe sits on the level head.

            It is found in the base's frame, where the lids were fitted to it, and rides on the skull.
            """
            joint, _ = posture.carriage(points, neck, self.base.ears, self.sizes["head"])
            return {side: posture.swung(self.base.gauge.globe(points, side)[0], joint, posture.LEVEL_PITCH) for side in lids.SIDES}

        gaze = posture.LEVEL_PITCH
        if target is not None:
            target = np.asarray(target, dtype=np.float64)
            require(target.shape == (3,) and bool(np.all(np.isfinite(target))), f"A target is a finite point, not {target!r}")
            seen = centres(self._composed(expression, 0.0))
            sight = target - 0.5 * (seen["L"] + seen["R"])
            distance = float(np.linalg.norm(sight))
            require(distance > 0.05, "The eyes cannot look at a point inside the head")
            gaze = math.asin(float(posture.pitched(sight / distance, -posture.LEVEL_PITCH)[2]))
        points = self._composed(expression, gaze)
        if target is None:
            sights = {side: np.array([0.0, -1.0, 0.0]) for side in lids.SIDES}
        else:
            seen = centres(points)
            sights = {side: target - seen[side] for side in lids.SIDES}
            for side, sight in sights.items():
                # The angle between the line of sight and straight ahead, which on the level head is along -y.
                turn = math.atan2(math.hypot(sight[0], sight[2]), -sight[1])
                require(turn <= EYE_TURN, f"The {side} eye would have to turn {math.degrees(turn):.1f} degrees from straight ahead to look "
                                          f"at the target, and an eye turns no further than {math.degrees(EYE_TURN):.0f}")
        eyes = self._eyes(points, sights)
        draped = lids.drape(points, eyes, self.base.gauge.linings)
        vertices, joint = posture.nod(draped, neck, self.base.ears, self.sizes["head"], posture.LEVEL_PITCH)
        return vertices, {side: globe.Eye(centre=posture.swung(eye.centre, joint, posture.LEVEL_PITCH), radius=eye.radius,
                                          axis=posture.pitched(eye.axis, posture.LEVEL_PITCH), spec=eye.spec)
                          for side, eye in eyes.items()}
