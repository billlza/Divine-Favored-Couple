"""Compare face landmark sets found by Apple Vision, in one frame: pupils level, inter-pupil distance 1, origin between the pupils, y down.

    python3 -I landmark_report.py NAME=report.json [NAME=report.json ...]
    python3 -I landmark_report.py --levels report.json

The reports are what ``measure_landmarks`` writes, for paintings and renders alike, each of exactly one face. This is for
comparison sheets only. Pure numpy; reads only the files named on the command line.

The frame is set by the pupils alone: the one further left in the image goes to (-0.5, 0) and the other to (0.5, 0).
A report is refused when its pupils are less than 20 pixels apart (the Swift likeness tools refuse the same), when it
lacks a region measured here, or when a coordinate is not a finite number. Lengths are in inter-pupil distances and
angles in degrees. Of an eye's points, the inner corner is the one nearest the midline and the outer corner the one
furthest from it. The detector's face outline is its own estimate of the face's edge; ``silhouette`` measures a render's
real edge.

    ipd_px                  distance between the pupils in pixels
    roll_deg                angle of the line from the left pupil to the right one; positive when the right one is lower
    eye_width               from the inner corner to the outer one, across; mean of both eyes
    eye_height              from the highest point of the eye to the lowest; mean of both eyes
    eye_open_ratio          eye_height / eye_width
    eye_tilt_deg            angle of the line from the inner corner up to the outer one; positive when the outer corner is
                            the higher (an upturned eye); mean of both eyes
    inner_canthi            distance across between the two inner corners
    nose_width              width of the ``nose`` region
    nose_bottom_y           the base of the nose: the lowest point of the ``nose`` region
    mouth_width             width of ``outerLips``
    mouth_y                 the mouth: halfway between the highest and the lowest points of ``outerLips``
    lips_height             height of ``outerLips``
    chin_y                  the lowest point of ``faceContour``
    face_width_at_nose      width of the face outline at the base of the nose; likewise at the mouth, halfway from the
    face_width_at_mouth     mouth to the chin (mid_jaw) and 0.15 above the chin (near_chin). The outline is split at its
    face_width_at_mid_jaw   lowest point, and each part, followed outward from there, gives one side where it first
    face_width_at_near_chin crosses the height.
    outline_centre_at_nose  halfway between the outline's two sides at the base of the nose
    nose_centre_x           halfway across ``nose``
    mouth_centre_x          halfway across ``outerLips``
    chin_x                  across position of the outline's lowest point
    brow_y                  mean height of the points of both eyebrows; only when both were found

A row is printed for every measure that any report has. A cell reads ``missing`` when that report has no such measure,
and ``undefined`` when its face outline does not reach that height; no measure is ever NaN.

``--levels`` prints the three heights of one report at which ``silhouette`` measures a render's own outline: the base of
the nose, halfway from it to the mouth, and the mouth, each as defined above.
"""
import contextlib
import json
import math
import sys
from pathlib import Path

import numpy as np

# Fewest pixels between the pupils that a face is measured by, as in the Swift likeness tools (likeness_io.swift). Every
# length is in inter-pupil distances, and below this a pixel of detector error is more than five per cent of that unit.
MINIMUM_IPD = 20.0
REGIONS = ("leftPupil", "rightPupil", "leftEye", "rightEye", "nose", "outerLips", "faceContour")
MISSING, UNDEFINED = "missing", "undefined"


class LandmarkError(Exception):
    """A landmark report that cannot be measured, or a command line that does not name reports."""


@contextlib.contextmanager
def finite_arithmetic():
    """Within it numpy stops with a LandmarkError where it would otherwise warn of an overflow, an invalid operation or a
    division by zero and go on with inf or NaN. The functions below that compute with a report's coordinates run in it."""
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            yield
    except FloatingPointError as error:
        raise LandmarkError(f"its coordinates are beyond what can be measured: {error}") from error


def points_of(name, value):
    """The point set ``value`` of the region ``name``, as read from a report, as an (N, 2) array of finite coordinates.

    Python's JSON reader takes NaN and Infinity, which JSON does not have, reads a decimal too large for a float as
    infinite and keeps a whole number of any size, which numpy cannot make a float of; numpy would also read the string
    "12" and true as numbers. Each of these is refused here.
    """
    if not (isinstance(value, list) and value and all(isinstance(point, list) and len(point) == 2 for point in value)):
        raise LandmarkError(f"{name} is not a list of (x, y) points")
    if not all(isinstance(c, (int, float)) and not isinstance(c, bool) for point in value for c in point):
        raise LandmarkError(f"{name} has a coordinate that is not a number")
    try:
        array = np.array(value, dtype=np.float64)
    except OverflowError as error:
        raise LandmarkError(f"{name} has a coordinate that is not a finite number") from error
    if not np.isfinite(array).all():
        raise LandmarkError(f"{name} has a coordinate that is not a finite number")
    return array


def load(path):
    """The named point sets of the one face of the report at ``path``, each an (N, 2) array of finite pixel coordinates."""
    try:
        report = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise LandmarkError(f"cannot be read: {error}") from error
    faces = report.get("faces") if isinstance(report, dict) else None
    if not isinstance(faces, list):
        raise LandmarkError("not a landmark report: it has no list of faces")
    if len(faces) != 1:
        raise LandmarkError(f"expected one face, found {len(faces)}")
    points = faces[0].get("points") if isinstance(faces[0], dict) else None
    if not isinstance(points, dict):
        raise LandmarkError("the face has no named point sets")
    regions = {name: points_of(name, value) for name, value in points.items()}
    absent = [name for name in REGIONS if name not in regions]
    if absent:
        raise LandmarkError(f"the face has no {', '.join(absent)}")
    return regions


@finite_arithmetic()
def normalise(regions):
    """The landmarks in the common frame, the inter-pupil distance in pixels, and the roll of the pupils in degrees."""
    left, right = sorted((regions["leftPupil"][0], regions["rightPupil"][0]), key=lambda point: point[0])
    axis = right - left
    ipd = math.hypot(axis[0], axis[1])
    if not math.isfinite(ipd):
        raise LandmarkError("the distance between the pupils is not a finite number")
    if ipd < MINIMUM_IPD:
        raise LandmarkError(f"the pupils are {ipd:.1f} pixels apart; at least {MINIMUM_IPD:.0f} are needed to measure by them")
    # Halfway along the axis, not the mean of the two pupils, whose sum can pass the largest float when the pupils cannot.
    centre = left + 0.5 * axis
    angle = math.atan2(axis[1], axis[0])
    c, s = math.cos(-angle), math.sin(-angle)
    rotate = np.array([[c, -s], [s, c]])
    return {name: ((points - centre) @ rotate.T) / ipd for name, points in regions.items()}, ipd, math.degrees(angle)


def nose_bottom_y(regions):
    """The base of the nose: the lowest point of the ``nose`` region."""
    return float(regions["nose"][:, 1].max())


def mouth_y(regions):
    """The mouth: halfway between the highest and the lowest points of ``outerLips``."""
    lips = regions["outerLips"][:, 1]
    return float(0.5 * (lips.max() + lips.min()))


def levels(regions):
    """The heights at which ``silhouette`` measures an outline: the base of the nose, halfway to the mouth, and the mouth."""
    nose, mouth = nose_bottom_y(regions), mouth_y(regions)
    return nose, 0.5 * (nose + mouth), mouth


def crossing(run, y):
    """Where the polyline ``run`` first crosses the height ``y``, or None when it does not reach it."""
    for a, b in zip(run[:-1], run[1:]):
        if (a[1] - y) * (b[1] - y) <= 0 and a[1] != b[1]:
            return float(a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
    return None


def outline(contour, y):
    """The left and right sides of the face outline at height ``y``, or None unless the outline reaches it on both sides.

    The outline is split at its lowest point, and each part, followed outward from there, gives one side where it first
    crosses the height: both sides are found the same way, so a face and its mirror image measure alike.
    """
    low = int(np.argmax(contour[:, 1]))
    sides = crossing(contour[low::-1], y), crossing(contour[low:], y)
    if None in sides:
        return None
    return min(sides), max(sides)


@finite_arithmetic()
def measures(regions):
    """The measures of the normalised landmarks ``regions``, as the module describes them; None where an outline width is undefined."""
    m = {}
    widths, heights, tilts, inners = [], [], [], []
    for eye in (regions["leftEye"], regions["rightEye"]):
        inner = eye[np.argmin(np.abs(eye[:, 0]))]
        outer = eye[np.argmax(np.abs(eye[:, 0]))]
        widths.append(abs(float(outer[0] - inner[0])))
        heights.append(float(eye[:, 1].max() - eye[:, 1].min()))
        tilts.append(math.degrees(math.atan2(inner[1] - outer[1], abs(outer[0] - inner[0]))))
        inners.append(float(inner[0]))
    if min(widths) <= 0.0:
        raise LandmarkError("an eye has no width")
    m["eye_width"] = sum(widths) / 2
    m["eye_height"] = sum(heights) / 2
    m["eye_open_ratio"] = m["eye_height"] / m["eye_width"]
    m["eye_tilt_deg"] = sum(tilts) / 2
    m["inner_canthi"] = abs(inners[0] - inners[1])
    nose = regions["nose"]
    m["nose_width"] = float(nose[:, 0].max() - nose[:, 0].min())
    m["nose_bottom_y"] = nose_bottom_y(regions)
    lips = regions["outerLips"]
    m["mouth_width"] = float(lips[:, 0].max() - lips[:, 0].min())
    m["mouth_y"] = mouth_y(regions)
    m["lips_height"] = float(lips[:, 1].max() - lips[:, 1].min())
    contour = regions["faceContour"]
    m["chin_y"] = float(contour[:, 1].max())
    outline_heights = (("nose", m["nose_bottom_y"]), ("mouth", m["mouth_y"]),
                       ("mid_jaw", 0.5 * (m["mouth_y"] + m["chin_y"])), ("near_chin", m["chin_y"] - 0.15))
    for label, y in outline_heights:
        sides = outline(contour, y)
        m[f"face_width_at_{label}"] = None if sides is None else sides[1] - sides[0]
    # How far the face is turned: a face seen square on has its outline centred on the pupils, and its nose, mouth
    # and chin on the same line.
    sides = outline(contour, m["nose_bottom_y"])
    m["outline_centre_at_nose"] = None if sides is None else 0.5 * (sides[0] + sides[1])
    m["nose_centre_x"] = float(0.5 * (nose[:, 0].min() + nose[:, 0].max()))
    m["mouth_centre_x"] = float(0.5 * (lips[:, 0].min() + lips[:, 0].max()))
    m["chin_x"] = float(contour[int(np.argmax(contour[:, 1])), 0])
    brows = [regions.get("leftEyebrow"), regions.get("rightEyebrow")]
    if all(brow is not None for brow in brows):
        m["brow_y"] = float(np.mean([brow[:, 1].mean() for brow in brows]))
    # Finite coordinates can still give a measure beyond the largest float, such as the openness of an eye whose width
    # rounds to almost nothing; the report never prints one.
    infinite = [key for key, value in m.items() if value is not None and not math.isfinite(value)]
    if infinite:
        raise LandmarkError(f"not a finite number: {', '.join(infinite)}")
    return m


def report(path):
    """The normalised landmarks of the report at ``path``, its inter-pupil distance in pixels and its roll in degrees."""
    try:
        return normalise(load(path))
    except LandmarkError as error:
        raise LandmarkError(f"{path}: {error}") from error


def named(argv):
    """The (name, path) of each NAME=report.json argument."""
    pairs = []
    for argument in argv:
        name, separator, path = argument.partition("=")
        if not (separator and name and path):
            raise LandmarkError(f"{argument!r} is not NAME=report.json")
        if any(name == other for other, _ in pairs):
            raise LandmarkError(f"the name {name} is given twice")
        pairs.append((name, path))
    return pairs


def _cell(values, key):
    if key not in values:
        return f"{MISSING:>13s}"
    if values[key] is None:
        return f"{UNDEFINED:>13s}"
    return f"{values[key]:13.3f}"


def table(sets):
    """The lines of the report on ``sets`` of (name, measures, ipd, roll): a column for each set, a row for each measure any set has."""
    keys = []
    for _, values, _, _ in sets:
        keys += [key for key in values if key not in keys]
    lines = [f"{'measure':24s}" + "".join(f"{name:>13s}" for name, _, _, _ in sets),
             f"{'ipd_px':24s}" + "".join(f"{ipd:13.1f}" for _, _, ipd, _ in sets),
             f"{'roll_deg':24s}" + "".join(f"{roll:13.1f}" for _, _, _, roll in sets)]
    lines += [f"{key:24s}" + "".join(_cell(values, key) for _, values, _, _ in sets) for key in keys]
    return lines


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    try:
        if argv[0] == "--levels":
            if len(argv) != 2:
                raise LandmarkError("--levels takes exactly one report")
            regions, _, _ = report(argv[1])
            print(" ".join(f"{height:.6f}" for height in levels(regions)))
            return
        sets = []
        for name, path in named(argv):
            regions, ipd, roll = report(path)
            try:
                values = measures(regions)
            except LandmarkError as error:
                raise LandmarkError(f"{path}: {error}") from error
            sets.append((name, values, ipd, roll))
        print("\n".join(table(sets)))
    except LandmarkError as error:
        raise SystemExit(f"landmark_report: {error}") from error


if __name__ == "__main__":
    main(sys.argv[1:])
