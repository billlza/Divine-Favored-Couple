"""Close-range portraits share the Pingxi facial topology, scalp fitting
and atlas. Translate the workshop surfaces to chapter materials and
parent the head, brows, hair and paired lids to the actor's neck.
"""

from dataclasses import replace
import sys
import numpy as np
from mathutils import Vector

from build_pingxi import configure_paths
from company import fittings
from geometry import Model
from movement import bind, joint

# Import only the portrait workshop with Pingxi's extra search paths.
# Later districts must still resolve their own materials and architecture.
_search_paths = sys.path.copy()
try:
    configure_paths()
    from townsfolk import forms, heads
    from townsfolk.eyelids import SWEEP
    import pingxi_skin
finally:
    sys.path[:] = _search_paths


class Portrait(forms.Figure):
    def __init__(self, name, role, origin, eye_height, *, iris="eyeStone"):
        self.iris = iris
        pattern = next(record for record in forms.PEOPLE if record.role == role)
        self.pattern = replace(
            pattern, height=eye_height, skin=(0.629, 0.377, 0.28), hair=(0.028, 0.021, 0.019), pitch=0, look=0
        )
        self.man = role == "porter"
        self.older = role == "mender"
        self.h = eye_height
        self.name = name
        self.origin = origin
        self.parts = dict(fittings(role))
        for mask in ("lips", "ears"):
            self.parts[mask] = self.parts[mask].astype(bool)
        self.pieces = []

    def make(self, name, vertices, faces, dye, *, tint=None, smooth_faces=True):
        key = {"face": "reader", "skin": "skin", "eye": self.iris, "hair": "hair", "madder": "turquoise", "reed": "gold"}[dye]
        title = "visage" if dye == "face" else name
        model = Model(f"{self.name} | {title}")
        points = np.asarray(vertices).reshape(-1, 3)
        for point in points:
            model.point(point)
        if tint is not None:
            for i, rgb in enumerate(np.broadcast_to(tint, points.shape)):
                model.paint[i] = rgb
        for ids in faces:
            if dye == "eye" and len(ids) > 4:
                # An ear cut along the rim of a 75 µm pupil cap can
                # collapse after the world transform is packed to Float.
                # A centre fan preserves winding, tint and the whole rim.
                ring = list(ids)
                pole = model.point(points[ring].mean(axis=0))
                if tint is not None:
                    model.paint[pole] = np.mean([model.paint[k] for k in ring], axis=0)
                for i, v in enumerate(ring):
                    model.face(key, pole, ring[i - 1], v)
            else:
                model.face(key, *ids)
        if name == "Combed hair":
            # The sleeper presents the circular opening at the ends of the
            # guides to the lens. Roll the last whorl into the knot.
            around = np.asarray(vertices).shape[1]
            ring = list(range(len(points) - around, len(points)))
            origin = points[ring].mean(axis=0)
            for step in range(1, 7):
                contour = []
                t = step / 6.25
                for j, delta in enumerate(points[-around:] - origin):
                    x, y, z = delta
                    ca, sa = np.cos(t * 1.73), np.sin(t * 1.73)
                    p = origin + (1 - t) * np.array([x * ca - y * sa, y * ca + x * sa, z]) + [0, 0, 0.0051 * t]
                    idx = model.point(p)
                    model.paint[idx] = np.asarray(self.pattern.hair) * (0.91 + 0.073 * np.sin(j * 0.631))
                    contour.append(idx)
                model.join("hair", ring, contour)
                ring = contour
            # The final whorl is nonplanar and less than a millimetre
            # across. A polygon fan from one point on the rim forms
            # nearly collinear ears after Float world-space conversion.
            pole = model.point(np.mean([model.points[j] for j in ring],axis=0))
            model.paint[pole] = np.mean([model.paint[j] for j in ring],axis=0)
            for j, point in enumerate(ring):
                model.face("hair", pole, ring[j-1], point)
        if smooth_faces:
            model.smooth = range(len(model.faces))
        piece = model.build()
        piece.location = self.origin
        if dye == "face":
            surface = piece.data.materials[0]
            surface["scan_uv"] = pingxi_skin.UV
            surface["walk_repeat"] = pingxi_skin.SPAN
            surface["walk_exposure"] = 0.668
        self.pieces.append(piece)
        return piece

    def attach(self, neck, timing=None):
        lids = {"Upper eyelid": [], "Lower eyelid": []}
        for part in self.pieces:
            if "blink_pivot" not in part:
                bind(part, neck)
                continue
            for label, layer in lids.items():
                if label in part.name:
                    layer.append(part)
                    break
            else:
                raise ValueError(f"Unknown lid {part.name}")
        # Both eyes rotate about one transverse line. The edge travel is
        # taken from the fitted closure, never from a different actor.
        for label, pair in lids.items():
            if len(pair) != 2:
                raise ValueError("Missing eyelid")
            values = []
            for part in pair:
                sweep = part.data.attributes[SWEEP]
                a = np.empty(len(sweep.data), dtype="f")
                sweep.data.foreach_get("value", a)
                values.append(a[np.argmax(np.abs(a))])
            amount = float(np.mean(values))
            # Sleep, startled opening, two short blinks and a steady gaze.
            if timing is None:
                timing = (
                    (0, 1),
                    (0.411, 1),
                    (0.577, 0.011),
                    (0.83, 0),
                    (1.153, 0.041),
                    (1.217, 1),
                    (1.343, 0),
                    (3.03, 0),
                    (3.117, 0.91),
                    (3.27, 0),
                    (4.91, 0),
                    (5.23, -0.13),
                    (5.96, 0),
                    (7.34, 0),
                    (7.42, 1),
                    (7.541, 0),
                    (8.75, 0),
                )
            hinge = Vector(self.origin) + Vector(pair[0]["blink_pivot"])
            motion = joint(
                f"{self.name} | swing {label}",
                hinge,
                [(time, (0, 0, 0), (amount * closure, 0, 0)) for time, closure in timing],
                parent=neck,
            )
            for part in pair:
                bind(part, motion)


def seated_portrait(name, role, origin, neck, eye_height):
    portrait = Portrait(name, role, origin, eye_height)
    heads.build(portrait)
    portrait.attach(neck)


def portrait_at(yaw, timing):
    """A portrait may be rotated in world space without moving the eyelid hinges."""

    def fit(name, role, origin, neck, eye_height):
        head = Portrait(name, role, origin, eye_height)
        heads.build(head)
        root = neck
        if yaw:
            root = joint(
                name + " | fitted brow", origin, [(s, (0, 0, 0), (0, 0, yaw)) for s in (0, 1)], parent=neck
            )
        head.attach(root, timing=timing)

    return fit
