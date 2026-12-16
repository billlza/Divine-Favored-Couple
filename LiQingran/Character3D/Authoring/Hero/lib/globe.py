"""The eye the renderer builds, as numbers: a globe, a cornea over an iris that may be drawn larger than life,
and the direction it looks in.

The globe takes its centre and radius from the part of the head base's eyeball that the eyelids rest on, so the
lids keep their fit. What the viewer sees - iris diameter, corneal dome, pupil - uses human dimensions. The cornea
is as wide as the iris drawn on it and keeps the height of a real one: a tinted lens draws a larger iris on a
cornea of ordinary height, and a wider cornea of the real curvature would stand a millimetre further into the lids
(journal, 2026-11-20, sixth round).

Pure numpy, so that the lids can be laid over the very surface the eyes are built with (``lids.drape``) and the two
can be measured against each other in tests; ``eyes`` builds the Blender object from these numbers.
"""
import math
from dataclasses import dataclass

import numpy as np

from .ease import smoothstep
from .paths import require

# Visible iris of the solved, real-proportioned faces, in metres: the large end of what young Han women show.
REAL_IRIS = 0.0123
# Radius of curvature of a real cornea, in metres.
REAL_CORNEA = 0.0078
# How far a real cornea of that curvature stands over the plane of its limbus, the limbus being REAL_IRIS across:
# the height every cornea here keeps, scaled with its eye.
DOME = REAL_CORNEA - math.sqrt(REAL_CORNEA ** 2 - (0.5 * REAL_IRIS) ** 2)
# How far inside the shell the rim of the iris stays, in metres.
IRIS_CLEARANCE = 0.00005
# The optical axis of an eye lies this far outward of its line of sight (angle kappa).
KAPPA = math.radians(4.0)


@dataclass(frozen=True)
class EyeSpec:
    iris_diameter: float     # visible iris, which is also the width of the cornea, metres
    cornea_radius: float     # radius of curvature of the corneal cap
    pupil_diameter: float
    iris_recess: float       # iris rim behind the limbus plane
    iris_dish: float         # pupil plane behind the iris rim
    limbus_blend: float      # width of the cornea-to-sclera transition

    @staticmethod
    def sized(iris_diameter, scale):
        """An eye ``scale`` times life size showing an iris of ``iris_diameter``, under a cornea DOME times ``scale`` high."""
        require(iris_diameter > 0.0 and scale > 0.0, "An eye needs a positive iris and size")
        half, dome = 0.5 * iris_diameter, DOME * scale
        return EyeSpec(iris_diameter=iris_diameter, cornea_radius=(dome ** 2 + half ** 2) / (2.0 * dome),
                       pupil_diameter=0.0040 * scale, iris_recess=0.00035 * scale, iris_dish=0.00055 * scale,
                       limbus_blend=0.0009 * scale)


def surface(radius, spec, theta):
    """The outer surface of an eye whose globe has ``radius``, at ``theta`` radians off its axis.

    Returns the distance from the globe's centre to the surface along that direction, and how much of the surface
    there is cornea: 1 on the cornea, 0 on the sclera, between them across the limbus.
    """
    limbus = 0.5 * spec.iris_diameter
    require(limbus < radius and limbus < spec.cornea_radius, "The iris does not fit the globe or the cornea")
    theta = np.asarray(theta, dtype=np.float64)
    theta_limbus = math.asin(limbus / radius)
    # The cornea is a sphere through the limbus circle of the globe, its centre on the axis.
    offset = radius * math.cos(theta_limbus) - math.sqrt(spec.cornea_radius ** 2 - limbus ** 2)
    cornea = offset * np.cos(theta) + np.sqrt(np.maximum(spec.cornea_radius ** 2 - (offset * np.sin(theta)) ** 2, 0.0))
    blend = spec.limbus_blend / radius
    amount = smoothstep(theta, theta_limbus - blend, theta_limbus + blend)
    return (1.0 - amount) * cornea + amount * radius, 1.0 - amount


# The rings of the eye's mesh (``outer_profile``): every PROFILE_FINE degrees off the axis over the cornea, the limbus and
# the white the lids show, up to PROFILE_SPLIT, and every PROFILE_COARSE behind, where the head hides the globe. At 2
# degrees four rings cross the limbus's blend (``EyeSpec.limbus_blend``, 4.3 degrees either side of it on her eyes); a
# ring's edge between two rings 6 degrees apart on a globe 12 mm in radius stands 0.016 mm inside its round.
PROFILE_FINE, PROFILE_SPLIT, PROFILE_COARSE = 2.0, 44.0, 6.0


def outer_profile(radius, spec):
    """Polar angles of the rings the eye's mesh is built from, front pole first, with the surface's distance and cornea share at each."""
    fine = np.arange(0.0, math.radians(PROFILE_SPLIT), math.radians(PROFILE_FINE))
    coarse = np.arange(math.radians(PROFILE_SPLIT), math.pi, math.radians(PROFILE_COARSE))
    theta = np.concatenate([fine, coarse, [math.pi]])
    distance, cornea = surface(radius, spec, theta)
    return theta, distance, cornea


def iris_room(radius, spec, depth):
    """How far from the axis a flat disc ``depth`` behind the centre can reach and stay IRIS_CLEARANCE inside the shell."""
    reach = np.linspace(0.5 * spec.iris_diameter, radius, 4000)
    inside = np.hypot(reach, depth) <= surface(radius, spec, np.arctan2(reach, depth))[0] - IRIS_CLEARANCE
    require(bool(inside[0]), "The iris does not fit inside the cornea")
    return float(reach[-1] if inside.all() else reach[np.argmin(inside) - 1])


def optical_axis(sight, side):
    """The optical axis of the ``side`` eye ("L" or "R") whose line of sight runs along ``sight``.

    It is KAPPA outward of the line of sight, turned about the vertical (+Z); positive turns take -Y towards +X,
    the subject's left.
    """
    require(side in ("L", "R"), f"Unknown side {side}")
    line = np.asarray(sight, dtype=np.float64)
    length = float(np.linalg.norm(line))
    require(math.isfinite(length) and length > 0.0, "A line of sight needs a direction")
    line = line / length
    angle = KAPPA if side == "L" else -KAPPA
    cosine, sine = math.cos(angle), math.sin(angle)
    return np.array([cosine * line[0] - sine * line[1], sine * line[0] + cosine * line[1], line[2]])


def _even_directions(count):
    """``count`` unit vectors spread evenly over every direction: a Fibonacci lattice on the sphere."""
    k = np.arange(count) + 0.5
    z = 1.0 - 2.0 * k / count
    around = math.pi * (3.0 - math.sqrt(5.0)) * k
    across = np.sqrt(1.0 - z * z)
    return np.stack([across * np.cos(around), across * np.sin(around), z], axis=1)


@dataclass(frozen=True, eq=False)
class Eye:
    """One eye as the renderer builds it: the centre and radius of its globe, its optical axis and its proportions."""
    centre: np.ndarray
    radius: float
    axis: np.ndarray
    spec: EyeSpec

    def _offsets(self, points):
        """Each of ``points`` less the globe's centre, and its distance from it."""
        offset = np.asarray(points, dtype=np.float64) - self.centre
        distance = np.linalg.norm(offset, axis=-1)
        require(bool(np.all(distance > 0.0)), "A point at the centre of an eye lies in no direction from it")
        return offset, distance

    def clearance(self, points):
        """How far each of ``points`` stands outside the eye's surface, along the ray from the globe's centre; negative inside."""
        offset, distance = self._offsets(points)
        theta = np.arccos(np.clip((offset @ self.axis) / distance, -1.0, 1.0))
        return distance - surface(self.radius, self.spec, theta)[0]

    def bearing(self, points):
        """How far off the eye's axis each of ``points`` lies, in radians, seen from the globe's centre."""
        offset, distance = self._offsets(points)
        return np.arccos(np.clip((offset @ self.axis) / distance, -1.0, 1.0))

    def shell(self, offset, count):
        """``count`` points ``offset`` outside the eye's surface along the ray from the globe's centre, in directions spread
        evenly all round it: where ``clearance`` is ``offset``."""
        directions = _even_directions(count)
        theta = np.arccos(np.clip(directions @ self.axis, -1.0, 1.0))
        return self.centre + (surface(self.radius, self.spec, theta)[0] + offset)[:, None] * directions


def clear(points, eyes, margin, limit, name):
    """``points`` with every one that lies less than ``margin`` outside an eye moved out along the ray from that eye's
    centre until it lies ``margin`` outside, and how far each one moved.

    ``eyes`` holds a ``globe.Eye`` for each side, in the frame of ``points``, an array of any shape whose last axis holds
    the three coordinates; the moves have the shape of the rest. The move trims what was laid on a surface kept
    ``margin`` off the eyes, which it may miss a little between the places it was measured at: a point that would have to
    move further than ``limit`` was not laid on it, and is refused rather than moved. ``name`` says what the points are,
    for the refusal.
    """
    points = np.asarray(points, dtype=np.float64)
    require(points.shape[-1:] == (3,) and bool(np.all(np.isfinite(points))),
            "Points to keep off the eyes must be finite and in three dimensions")
    for label, amount in (("margin", margin), ("limit", limit)):
        require(math.isfinite(amount) and amount >= 0.0,
                f"Points are kept off the eyes with a {label} that is finite and not negative, not {amount!r}")
    result = points.reshape(-1, 3).copy()
    moved = np.zeros(len(result))
    for side, eye in eyes.items():
        offset, distance = eye._offsets(result)
        need = np.maximum(margin - eye.clearance(result), 0.0)
        # Every move is within the limit, or the points are refused: a move that is not a number is within none.
        if not np.all(need <= limit):
            worst = int(np.argmax(need))
            clearance = margin - float(need[worst])
            where = f"{1000.0 * clearance:.2f} mm outside" if clearance >= 0.0 else f"{-1000.0 * clearance:.2f} mm inside"
            raise RuntimeError(f"A point of {name} lies {where} the {side} eye, {1000.0 * margin:.2f} mm being kept off it: it "
                               f"would have to move {1000.0 * float(need[worst]):.2f} mm, and no more than {1000.0 * limit:.2f} mm "
                               "is made up")
        result += (need / distance)[:, None] * offset
        moved += need
    return result.reshape(points.shape), moved.reshape(points.shape[:-1])
