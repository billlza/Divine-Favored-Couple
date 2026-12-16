"""The cameras the look-development stage renders the head from, as numbers: where each one stands, what it looks at
and which way up its picture is.

Pure numpy, so that what depends on a camera can be worked out without Blender: the stage turns the eyes towards the
camera ``--gaze`` names (``stages/s30_lookdev.py``), the groom's tests pose the head for a view as the stage does, and
the smiles are read as each camera sees them. The stage's cameras are set up from the same numbers (``scene.camera``).
The figure's cameras are here too, and the orthographic cameras of the three-view sheets (``sheet``,
``scene.orthographic``); where a point falls in the picture of a camera of either kind (``projected``,
``flat_projected``) is what Blender draws, and what the tests of what each camera frames go by.
"""
import math
from dataclasses import dataclass

import numpy as np

from .paths import require

FOCUS = np.array([0.0, -0.050, 0.012])
UP = np.array([0.0, 0.0, 1.0])
# The height of the sensor every lens is given on, in millimetres: the stage fits each picture to it (``scene.camera``).
SENSOR = 36.0


@dataclass(frozen=True)
class View:
    """One camera, in metres at life size."""
    offset: tuple                       # from the point it looks at to where it stands
    lens: float                         # focal length in millimetres, on a sensor SENSOR high
    shift: tuple = (0.0, 0.0, 0.0)      # from FOCUS to the point it looks at
    roll: float = 0.0                   # degrees the picture is turned clockwise about its centre


VIEWS = {
    "front": View((0.0, -1.00, 0.0), 85.0),
    "three_quarter": View((0.62, -0.785, 0.02), 85.0),
    "side": View((1.00, 0.0, 0.0), 85.0),
    "back": View((-0.45, 0.89, 0.05), 85.0),
    "eyes": View((0.0, -0.60, 0.0), 135.0, (0.0, -0.030, 0.022)),
    "face": View((0.10, -0.74, 0.02), 105.0, (0.0, -0.020, 0.006)),
    # A portrait from a little to one side, just above the eye line.
    "portrait": View((0.30, -0.86, 0.04), 85.0, (0.0, 0.0, 0.010)),
    # The bearings of the two reference paintings, for side-by-side sheets, both about level with the eyes. Both
    # face the viewer square on: in each, the outline of the face and the nose agree on a turn of a degree or two
    # towards the subject's right. Both tilt the head so that the eye on the picture's right is the higher one, by
    # 9.4 degrees in the 520 painting and 8.6 in the white one (measured between the pupils); the camera is rolled
    # the other way instead, which frames the face the same way. The rolls are a little larger than the tilts because
    # the head's own pupils are not quite level in these views: with them, F's pupils measure 9.5 and 8.7-9.0 degrees.
    "like_white": View((-0.02, -0.97, 0.05), 85.0, (0.0, 0.0, 0.012), -8.8),
    "like_520": View((-0.02, -0.97, 0.05), 85.0, (0.0, 0.0, 0.012), -9.6),
    # The game's own cameras, for 16:9 frames: a close-up at 0.72 m and the dialogue shot at 1.26 m, both
    # with a 45 degree vertical field of view, and the third-person follow distance of 4.65 m at 50 degrees.
    "game_close": View((0.150, -0.704, 0.02), 43.46),
    "game_dialogue": View((0.559, -1.129, 0.06), 43.46, (-0.125, -0.012, -0.008)),
    "game_follow": View((2.302, -3.988, 0.647), 38.60, (0.0, 0.050, -0.150)),
}
# The picture the game draws its shots in, wide by high: the gates render its cameras' views at --width 1920 --height 1080.
GAME_SIZE = (1920, 1080)


# The figure's cameras (``stages/s40_review.py``): her head and shoulders, about the seam at the base of her neck, from
# four sides, and the whole of her, in a frame 1.9 m high, from the same four. The head of the figure is set where the
# head stages put it, so FOCUS is where its face is (``s12_hero_body``). The head-and-shoulders frame is 0.41 m high,
# from 3 cm above the top of her head, 0.13 m above FOCUS, to 10 cm below the line of her shoulders, 0.17 m below it,
# measured on the first renders of the figure (journal, section 96).
SHOULDERS = (0.0, 0.040, -0.045)
WHOLE = (0.0, 0.050, -0.720)
# Seen three-quarters from her left, her right hand, held forward of her hip, came within 11 pixels of the picture's
# left edge, and dressed - a stand-in of the outfit, and the knot of her hair - she stood 20 pixels left of its middle:
# its camera looks 3.4 cm further to the picture's left than the other whole views', which puts her dressed 31 and 30
# pixels from its edges and bare 31 and 105 (journal, 2026-12-03).
THREE_QUARTER = (-0.026, 0.028, -0.720)
# The pictures' sizes in pixels, wide by high (``stages/s40_review.py``): the head and shoulders wider than high, to hold
# both shoulders, and the whole figure as high and narrower, as she is, 1125 pixels for a frame 1.9 m high. The cameras
# fit their pictures by height.
SHOULDERS_SIZE = (1125, 900)
FIGURE_SIZE = (500, 1125)
FIGURE = {
    "shoulders_front": View((0.0, -0.97, 0.0), 85.0, SHOULDERS),
    "shoulders_three_quarter": View((0.622, -0.743, 0.0), 85.0, SHOULDERS),
    "shoulders_side": View((0.97, 0.0, 0.0), 85.0, SHOULDERS),
    "shoulders_back": View((0.0, 0.97, 0.0), 85.0, SHOULDERS),
    "figure_front": View((0.0, -4.5, 0.0), 85.0, WHOLE),
    "figure_three_quarter": View((2.89, -3.45, 0.0), 85.0, THREE_QUARTER),
    "figure_side": View((4.5, 0.0, 0.0), 85.0, WHOLE),
    "figure_back": View((0.0, 4.5, 0.0), 85.0, WHOLE),
}


# The orthographic cameras of the three-view sheets (``lib/threeview.py``), by the turnaround's view: the direction from
# what each looks at to the camera. She faces -y with her left at +x: from in front; from her left, which puts her front
# on the picture's left, as the drawing has it; and from behind, which puts her left on the picture's left.
SHEET = {"front": (0.0, -1.0, 0.0), "left": (1.0, 0.0, 0.0), "back": (0.0, 1.0, 0.0)}
# How far a sheet's camera stands from what it looks at, in metres. An orthographic picture is the same from any
# distance; from this far all of her, 1.67 m tall and under a metre across dressed, lies ahead of the camera and nearer
# than the far limit of what it draws (``scene.orthographic``: 0.01 to 50 m).
SHEET_DISTANCE = 5.0


@dataclass(frozen=True)
class Flat:
    """An orthographic camera, in metres at life size: where it stands, the point it looks at, and how much height its
    picture holds from bottom to top."""
    position: tuple
    target: tuple
    height: float


def sheet(name, target, height):
    """The orthographic camera of the turnaround's view ``name`` (SHEET) that looks at ``target`` and holds ``height``
    metres from the bottom of its picture to the top."""
    require(name in SHEET, f"Unknown sheet view {name}")
    require(math.isfinite(height) and height > 0.0, f"A picture {height} m high holds nothing")
    target = np.asarray(target, dtype=np.float64)
    return Flat(tuple(target + SHEET_DISTANCE * np.array(SHEET[name])), tuple(target), float(height))


def projected(view, scale, points, size):
    """Where ``points`` fall in a picture ``size`` (width, height) pixels from the camera of ``view`` (a View) placed for a
    head ``scale`` times life size (``placed``): x and y in pixels from the top left corner of the picture, pixel (i, j)
    spanning [i, i + 1) by [j, j + 1), and how far ahead of the camera each lies. The lens fits the picture's height, as
    ``scene.camera`` sets it; a point behind the camera has no place in the picture and is refused."""
    position, target = placed(view, scale)
    right, up, forward = axes(position, target, math.radians(view.roll))
    offset = np.asarray(points, dtype=np.float64) - position
    ahead = offset @ forward
    require(bool(np.all(ahead > 0.0)), "A point lies behind the camera")
    width, height = size
    focal = view.lens / SENSOR * height
    return 0.5 * width + focal * (offset @ right) / ahead, 0.5 * height - focal * (offset @ up) / ahead, ahead


def flat_projected(camera, points, size):
    """Where ``points`` fall in a picture ``size`` (width, height) pixels from the orthographic camera ``camera`` (Flat),
    as ``projected`` gives them, and how far ahead of the camera each lies. Its pixels are square: the picture is as many
    metres wide as its height holds times its width over its height."""
    right, up, forward = axes(camera.position, camera.target)
    points = np.asarray(points, dtype=np.float64)
    offset = points - np.asarray(camera.target)
    width, height = size
    pixels = height / camera.height
    return 0.5 * width + pixels * (offset @ right), 0.5 * height - pixels * (offset @ up), (points - np.asarray(camera.position)) @ forward


def placed(view, scale):
    """Where the camera of ``view`` stands and the point it looks at, for a head ``scale`` times life size.

    The point it looks at grows with the head; the camera keeps its offset from that point, so a larger head fills
    more of the frame.
    """
    target = FOCUS * scale + np.array(view.shift) * scale
    return target + np.array(view.offset), target


def station(name, scale):
    """Where the camera of the view ``name`` (VIEWS) stands and the point it looks at, for a head ``scale`` times life
    size (``placed``)."""
    require(name in VIEWS, f"Unknown view {name}")
    return placed(VIEWS[name], scale)


def axes(position, target, roll=0.0):
    """The directions to the right of, up and into the picture of a camera at ``position`` that looks at ``target``:
    three unit vectors, each square to the others.

    The picture is upright, its right edge level, and then turned ``roll`` radians clockwise about its centre: the
    camera itself turns the other way about its line of sight, so its right side rises. A camera that looks straight
    up or down has no upright picture and is refused.
    """
    sight = np.asarray(target, dtype=np.float64) - np.asarray(position, dtype=np.float64)
    distance = float(np.linalg.norm(sight))
    require(distance > 0.0, "A camera cannot look at the point it stands on")
    forward = sight / distance
    level = np.cross(forward, UP)
    require(float(np.linalg.norm(level)) > 1e-6, "A camera that looks straight up or down has no upright picture")
    level = level / np.linalg.norm(level)
    upright = np.cross(level, forward)
    return (math.cos(roll) * level + math.sin(roll) * upright, math.cos(roll) * upright - math.sin(roll) * level, forward)


def frame(name, scale):
    """Where the camera of the view ``name`` stands for a head ``scale`` times life size, and the ``axes`` of its picture."""
    position, target = station(name, scale)
    return position, axes(position, target, math.radians(VIEWS[name].roll))
