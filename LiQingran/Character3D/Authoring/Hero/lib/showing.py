"""What the figure's review (``stages/s69_figure.py``) shows beyond the cameras every stage shares (``lib/views.py``): its
pictures, what each draws and the command line that picks them (``command``), and the files it writes into a folder of
its own, which it clears of what an earlier run left; the lineup, the sword in its scabbard and the flute beside her at
life size, so that their lengths read against her, with the orthographic camera that holds her and them from the front;
and the turntable, a full turn of the front figure view's camera about her, in a frame wide enough to hold her at every
turn. Plain numpy.

In the lineup the props lie level at her left, as the turnaround sheet's panel of props draws them, each in its own frame's pose
(``lib/props.py``): along X, the face each shows the front - the sword's flat, the flute's holes - facing the camera, and
what hangs from them hanging straight down. Stood upright they would not hang so: the stems of their tassels are rigid
silver, made to hang from a level prop, and would stand out sideways. The scabbard is made in the sword's frame, the
sword sheathed in it, and lies with it as one.
"""
import argparse
import math
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import review, threeview, views
from .paths import BUILD, require

# The review's pictures: the figure views; the front one with the hair's strands in place of its cards; the two sheets
# of each of the three-view's views; the game's cameras; the lineup; and the turntable.
LOOK = ("figure_front", "figure_three_quarter", "figure_side", "figure_back")
STRANDS = "strands_front"
SHEETS = tuple(f"sheet{index}_{name}" for index in (1, 2) for name in threeview.VIEWS)
GAME = ("game_close", "game_dialogue", "game_follow")
TURNTABLE = "turntable"
PICTURES = (*LOOK, STRANDS, *SHEETS, *GAME, "lineup", TURNTABLE)
# The review's own folder under the build's: it writes into it, or into a folder in it, and nowhere else.
FOLDER = BUILD / "s69_figure"
# What a run writes into its folder besides each still picture, ``<name>.png``, and each sheet laid beside the drawing,
# ``<name>_compared.png``: its tables; the turntable's film, and its frames in a folder of their own; the hair cards'
# atlas, in another; and the scene saved, which Blender would keep beside a newer one as ``figure.blend1``.
TABLES = ("sources.json", "faces.json", "faces.txt", "proportions.json", "proportions.txt", "framing.json")
FILM = "turntable.mp4"
FRAMES = "turntable"
ATLAS = "atlas"
SAVED = "figure.blend"
# The picture whose camera, look and size the scene is saved with: the review's first, her from the front.
SAVED_AS = "figure_front"
FILES = (*(f"{name}.png" for name in PICTURES if name != TURNTABLE), *(f"{name}_compared.png" for name in SHEETS), *TABLES, FILM,
         SAVED, f"{SAVED}1")
# The fewest frames a turntable is made of.
FEWEST_FRAMES = 8


@dataclass(frozen=True)
class Look:
    """What a picture of the review draws besides her figure, her outfit, her ornaments and her pendant: the props of the
    lineup, the hair's strands or its cards; and whether its film is transparent."""
    lineup: bool
    strands: bool
    cards: bool
    transparent: bool


def look(name):
    """What the picture ``name`` (one of PICTURES) draws: the props only in the lineup, the strands only in their own
    picture and the cards in every other, and only the sheets on a transparent film, which ``threeview.sheet`` lays over
    the drawing."""
    require(name in PICTURES, f"{name!r} is none of the review's pictures: {', '.join(PICTURES)}")
    return Look(lineup=name == "lineup", strands=name == STRANDS, cards=name != STRANDS, transparent=name in SHEETS)


def command(argv, description):
    """The review's command line ``argv``, checked, before anything is built: argparse's namespace, with ``shown``, the
    pictures ``--views`` names in its order, each once. ``--output`` is ``FOLDER`` or a folder in it, and, when the
    turntable is shown, holds no ``%``, which would be read as part of its frames' pattern only once every frame was
    rendered; ``--ffmpeg`` is a program that can be run, the one named and not one found on the search path."""
    parser = argparse.ArgumentParser(prog="s69_figure.py", description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=review.folder, default=FOLDER)
    parser.add_argument("--ffmpeg", type=Path, required=True, help="the ffmpeg the drawing is read and the sheets and the film made with")
    parser.add_argument("--views", default=",".join(PICTURES), help="the pictures to render, their names separated by commas")
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--scale", type=int, default=1, help="the figure views at this many times their own size")
    parser.add_argument("--frames", type=int, default=72, help="the turntable's frames")
    parser.add_argument("--save", action="store_true", help="also write the scene as figure.blend")
    arguments = parser.parse_args(argv)
    shown = arguments.views.split(",")
    for index, name in enumerate(shown):
        require(name in PICTURES, f"--views names {name!r}, which is none of the pictures: {', '.join(PICTURES)}")
        require(name not in shown[:index], f"--views names {name} more than once")
    require(arguments.samples >= 1 and arguments.scale >= 1 and arguments.frames >= FEWEST_FRAMES,
            f"Every picture needs a sample, the figure views their own size or more, and a turntable {FEWEST_FRAMES} frames or more")
    require(arguments.output.resolve().is_relative_to(FOLDER.resolve()),
            f"--output {arguments.output} lies outside the review's folder {FOLDER}")
    require(TURNTABLE not in shown or "%" not in str(arguments.output),
            f"--output {arguments.output} holds a %, which the turntable's film would read as part of its frames' pattern")
    program = arguments.ffmpeg.resolve()
    require(program.is_file() and os.access(program, os.X_OK), f"No ffmpeg can be run at {program}")
    arguments.ffmpeg, arguments.shown = program, shown
    return arguments


# What lies at each place: the props that lie together as one, and the height of their middle above the floor, metres.
# The sword in its scabbard lies at her waist, its middle within her waistband's 1.075 to 1.165 m above her soles; the
# flute lies below it, from 0.532 to 0.708 m, 0.28 m under the lowest of the sword, its tassel at 0.988 m (2026-12-03).
PLACES = {"sword": (("Sword", "Scabbard"), 1.10), "flute": (("Flute",), 0.62)}
# How far from her middle line the near end of each lies, at her left, metres: 0.13 m clear of the sheer's hem, her
# widest, which reaches 0.366 m from it (s60_outfit, 2026-12-03).
NEAR = 0.50
# The lineup's picture: as many metres high as it holds and as many pixels wide and high. She stands 1.716 m from her
# soles to the top of the knot of her hair (journal, section 124); 1.84 m leaves 6 cm over and under her, 54 pixels of
# 1600, and 1760 pixels hold 2.02 m across, her right half and the sword's 0.95 m beside her with 9 cm to spare on
# either side.
LINEUP_HEIGHT = 1.84
LINEUP_SIZE = (1760, 1600)
# The turntable: the figure view whose camera goes round her, and its picture: as high as that view's but for a row, as
# an H.264 film in the colours a player shows needs every side even (review.film), and wide enough to hold her dressed at
# every turn. Dressed, she reaches 0.403 m from the turn's axis; the widest of the 72 frames of a turn spans 452 pixels,
# and 560 pixels leave at least 41 clear of either side in every frame, nearly twice the frame's 2 per cent, 22 (journal,
# section 124).
TURN_VIEW = "figure_front"
TURNTABLE_SIZE = (560, 1124)


def places(points, floor):
    """Where each prop lies, as a 4 x 4 matrix from its own frame to hers, by its name: ``points`` gives each prop's
    points in its own frame, ``{name: (N, 3)}``, every prop of ``PLACES``, and ``floor`` the height of her soles. The props
    that lie together are moved by all their points as one, unturned: their near end ``NEAR`` from her middle line at her
    left, their middle from front to back on that line, and their middle in height where PLACES puts it."""
    wanted = {name for names, _ in PLACES.values() for name in names}
    require(set(points) == wanted, f"The lineup lays out {sorted(wanted)}, not {sorted(points)}")
    placed = {}
    for names, height in PLACES.values():
        together = np.concatenate([np.asarray(points[name], dtype=np.float64) for name in names])
        require(len(together) > 0 and bool(np.isfinite(together).all()), f"{', '.join(names)} have no finite points to lie by")
        low, high = together.min(axis=0), together.max(axis=0)
        matrix = np.eye(4)
        matrix[:3, 3] = (NEAR - low[0], -0.5 * (low[1] + high[1]), floor + height - 0.5 * (low[2] + high[2]))
        for name in names:
            placed[name] = matrix
    return placed


def moved(matrix, points):
    """``points`` ``(N, 3)`` taken by the 4 x 4 ``matrix``."""
    return np.asarray(points, dtype=np.float64) @ matrix[:3, :3].T + matrix[:3, 3]


def lineup_camera(points):
    """The lineup's orthographic camera (``views.Flat``), from her front, its picture ``LINEUP_HEIGHT`` metres high and as
    wide as ``LINEUP_SIZE`` makes it, centred on the box round ``points``, all of her and the props as they lie, which it
    must hold."""
    points = np.asarray(points, dtype=np.float64)
    low, high = points.min(axis=0), points.max(axis=0)
    wide = LINEUP_HEIGHT * LINEUP_SIZE[0] / LINEUP_SIZE[1]
    require(high[2] - low[2] < LINEUP_HEIGHT and high[0] - low[0] < wide,
            f"A picture {wide:.3f} by {LINEUP_HEIGHT} m cannot hold her and the props, {high[0] - low[0]:.3f} by "
            f"{high[2] - low[2]:.3f} m")
    return views.sheet("front", (0.5 * (low[0] + high[0]), 0.0, 0.5 * (low[2] + high[2])), LINEUP_HEIGHT)


def turn_pivot(scale):
    """The point the turntable's camera goes round, upright, for a head ``scale`` times life size: the one the camera
    of ``TURN_VIEW`` looks at (``views.placed``)."""
    return views.placed(views.FIGURE[TURN_VIEW], scale)[1]


def turned(points, pivot, angle):
    """``points`` ``(N, 3)`` turned by ``angle`` radians about the upright line through ``pivot``, anticlockwise seen from
    above: as the turntable's camera sees them once it has gone that far round the other way."""
    points = np.asarray(points, dtype=np.float64)
    cosine, sine = math.cos(angle), math.sin(angle)
    x, y = points[:, 0] - pivot[0], points[:, 1] - pivot[1]
    return np.column_stack([pivot[0] + cosine * x - sine * y, pivot[1] + sine * x + cosine * y, points[:, 2]])


def turn_angles(frames):
    """How far round the turntable's camera has gone at each of ``frames`` frames, in radians, as ``studio.turntable``
    turns it: anticlockwise seen from above, the first frame where it stands."""
    require(frames >= 1, "A turn has a frame or more")
    return 2.0 * math.pi * np.arange(frames) / frames
