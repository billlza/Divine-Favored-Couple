"""The three-view comparison of the model with the turnaround drawing (``params/turnaround.json``): each of the
drawing's views of her - from the front, from her left and from behind - beside a picture of the model from an
orthographic camera that puts her on the drawing's own rows and column (``views.sheet``), and the two laid over each
other; and a table of her proportions in the drawing and in the model.

The drawing is for comparison only: its pixels go into the sheets and nowhere else. Its landmarks were read by eye on
enlargements of it and are kept with how each was read; before anything is read from the file, it is checked to be the
one they were read on. Pure numpy, so that the tests run it without Blender; pictures are decoded and encoded by ffmpeg
(``lib/review.py``).
"""
import hashlib
import math
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import document, garments, review, views
from .paths import PARAMS, REPO, require

KIND = "hero.turnaround"
VERSION = 1
TURNAROUND = PARAMS / "turnaround.json"
# The drawing's views of her, as views.SHEET names them, and the landmarks each shows: from behind, her chin is hidden,
# and so is the band at her waist, under her hair.
LANDMARKS = {
    "front": ("skull_top", "chin", "soles", "shoulders", "band_top", "hem", "sleeves"),
    "left": ("skull_top", "chin", "soles", "shoulders", "band_top", "hem", "sleeves"),
    "back": ("skull_top", "soles", "shoulders", "hem", "sleeves"),
}
VIEWS = tuple(LANDMARKS)
# The outline's edges on the shoulder line each view gives: both, left and right, from the front and from behind; from
# her left, the one in front of her, the one behind her being her hair's.
EDGES = {"front": ("edges",), "left": ("front",), "back": ("edges",)}
# The sleeves each view shows, by her side, and the two ends of each one's opening: across it from the front and from
# behind, along it from the side.
SLEEVES = {"front": ("right", "left"), "left": ("left",), "back": ("left", "right")}
ENDS = {"front": ("outer", "inner"), "left": ("front", "back"), "back": ("outer", "inner")}
# The axis across each view's picture, along which widths are measured: x from the front and from behind, y from her left.
ACROSS = {"front": 0, "left": 1, "back": 0}
# The garment that is each of her sleeves, by her side.
SLEEVE_PIECES = {"right": "sleeve_R", "left": "sleeve_L"}
# The rows of the table, in its order, before each view's sleeves.
ROWS = ("stature", "head", "shoulder_width", "band_top", "hem", "hem_width")
# How many pixels the views' statures, skull top to soles, may differ by for the front view's head to stand for the one
# hidden from behind: they are 874.5, 872.5 and 875.5 pixels, the skull tops read to within 3.
STATURES_AGREE = 4.0
# Half the height of the slab of her in which her front is found at the shoulder line: within 5 mm of it lie 63 of the
# figure's vertices, and the furthest forward lies 3.6 mm behind the furthest forward within 1 cm (s13, 2026-12-03).
SLAB = 0.005
# The colours of the sheets, as bytes of red, green and blue: the grey a picture of the model is laid on, the rows that
# lengthen the drawing where a sheet is taller than its box, the line between panels, the outline of the model laid
# over the drawing and its fill there, and the guide lines a head apart.
BACKDROP = (96, 96, 96)
PAD = (128, 128, 128)
GAP = (255, 255, 255)
OUTLINE = (230, 30, 30)
FILL = (255, 170, 60)
GUIDE = (0, 150, 255)
# The fill's share of each pixel of the model laid over the drawing, and the width of the line between panels.
FILL_SHARE = 0.25
GAP_WIDTH = 8


@dataclass(frozen=True)
class Box:
    """A part of the drawing: its left and top edges, its width and its height, in pixels."""
    left: int
    top: int
    width: int
    height: int


@dataclass(frozen=True)
class Sleeve:
    """A sleeve's opening as one view shows it: its two ends (ENDS) and its lowest point, each (x, y)."""
    ends: tuple
    lowest: tuple


@dataclass(frozen=True)
class Drawn:
    """One view of her in the drawing, in pixels of the whole drawing, x to the right and y down: its box; the top of her
    skull and her chin, each (x, y), the chin None where it is hidden; the row of her soles; the row of her shoulder
    line and the outline's edges on it (EDGES); the top of the band at her waist (x, y), or None; the lowest point of
    her hem and its two corners; and her sleeves' openings (Sleeve), by her side."""
    box: Box
    skull_top: tuple
    chin: object
    soles: float
    shoulder_line: float
    edges: tuple
    band_top: object
    hem: tuple
    corners: tuple
    sleeves: dict

    @property
    def stature(self):
        """Skull top to soles, in pixels."""
        return self.soles - self.skull_top[1]

    @property
    def anchor(self):
        """The column the sheets put her on: the middle of the shoulder line's edges, or its one edge from her left."""
        return sum(self.edges) / len(self.edges)


@dataclass(frozen=True)
class Turnaround:
    """The drawing: its file, the sha256 of the bytes its landmarks were read on, its size (width, height), the box of
    the props, and each view of her (Drawn), by its name."""
    path: Path
    sha256: str
    size: tuple
    props: Box
    views: dict

    def head(self, name):
        """Her head in the view ``name``, skull top to chin, in pixels; from behind, where her chin is hidden, the front
        view's, whose stature is that view's to within STATURES_AGREE."""
        drawn = self.views[name]
        source = drawn if drawn.chin is not None else self.views["front"]
        return source.chin[1] - source.skull_top[1]


def _text(path, name, value):
    require(isinstance(value, str) and value.strip() != "", f"{path}: {name} must say how it was read")
    return value


def _point(path, name, value, size):
    require(isinstance(value, list) and len(value) == 2, f"{path}: {name} needs x and y")
    x, y = (document.number(path, name, part, 0.0, limit) for part, limit in zip(value, size))
    return x, y


def _box(path, name, value, size):
    require(isinstance(value, list) and len(value) == 4 and all(type(part) is int for part in value),
            f"{path}: the box {name} needs a left, a top, a width and a height in whole pixels")
    box = Box(*value)
    require(box.left >= 0 and box.top >= 0 and box.width > 0 and box.height > 0 and box.left + box.width <= size[0]
            and box.top + box.height <= size[1], f"{path}: the box {name} {value} does not lie within the drawing")
    return box


def _drawn(path, name, found, box, size):
    """The view ``name`` of the document at ``path``, ``found`` its landmarks, checked."""
    landmarks = document.fields(path, name, found, LANDMARKS[name])
    where = f"{name} view"

    def marked(landmark, fields):
        entry = document.fields(path, f"{where} {landmark}", landmarks[landmark], (*fields, "read"))
        _text(path, f"{where} {landmark}", entry["read"])
        return entry

    skull_top = _point(path, f"{where} skull_top", marked("skull_top", ("at",))["at"], size)
    chin = _point(path, f"{where} chin", marked("chin", ("at",))["at"], size) if "chin" in landmarks else None
    soles = document.number(path, f"{where} soles", marked("soles", ("y",))["y"], 0.0, size[1])
    shoulders = marked("shoulders", ("y", *EDGES[name]))
    line = document.number(path, f"{where} shoulder line", shoulders["y"], 0.0, size[1])
    if name == "left":
        edges = (document.number(path, f"{where} shoulder edge", shoulders["front"], 0.0, size[0]),)
    else:
        require(isinstance(shoulders["edges"], list) and len(shoulders["edges"]) == 2,
                f"{path}: the {where}'s shoulder line needs two edges")
        edges = tuple(document.number(path, f"{where} shoulder edge", edge, 0.0, size[0]) for edge in shoulders["edges"])
        require(edges[0] < edges[1], f"{path}: the {where}'s shoulder edges {list(edges)} are not left to right")
    band_top = _point(path, f"{where} band_top", marked("band_top", ("at",))["at"], size) if "band_top" in landmarks else None
    hem = marked("hem", ("lowest", "corners"))
    lowest = _point(path, f"{where} hem", hem["lowest"], size)
    require(isinstance(hem["corners"], list) and len(hem["corners"]) == 2, f"{path}: the {where}'s hem needs two corners")
    corners = tuple(_point(path, f"{where} hem corner", corner, size) for corner in hem["corners"])
    require(corners[0][0] < corners[1][0], f"{path}: the {where}'s hem corners are not left to right")
    openings = marked("sleeves", SLEEVES[name])
    sleeves = {}
    for side in SLEEVES[name]:
        sleeve = document.fields(path, f"{where} {side} sleeve", openings[side], (*ENDS[name], "lowest"))
        ends = tuple(_point(path, f"{where} {side} sleeve {end}", sleeve[end], size) for end in ENDS[name])
        bottom = _point(path, f"{where} {side} sleeve lowest", sleeve["lowest"], size)
        require(all(end[1] <= bottom[1] for end in ends), f"{path}: the {where}'s {side} sleeve has an end below its lowest point")
        require(line < min(end[1] for end in ends) and bottom[1] < soles,
                f"{path}: the {where}'s {side} sleeve does not lie between the shoulder line and the soles")
        sleeves[side] = Sleeve(ends, bottom)
    # Down her, in order.
    down = [skull_top[1], *([chin[1]] if chin else []), line, *([band_top[1]] if band_top else []),
            max(corner[1] for corner in corners), lowest[1], soles]
    require(all(upper < lower for upper, lower in zip(down, down[1:])),
            f"{path}: the {where}'s skull top, chin, shoulder line, band top, hem corners, hem and soles are not in that order down her")
    drawn = Drawn(box, skull_top, chin, soles, line, edges, band_top, lowest, corners, sleeves)
    require(box.left <= drawn.anchor <= box.left + box.width and box.top <= skull_top[1] and soles <= box.top + box.height,
            f"{path}: the {where}'s box does not hold her skull top, her soles and the column she is put on")
    return drawn


def load(path=TURNAROUND):
    """The turnaround drawing's document at ``path`` (a ``hero.turnaround`` of VERSION), checked: every landmark within the
    drawing and in order down her, each with how it was read, every box within the drawing, and the views' statures
    within STATURES_AGREE of one another."""
    loaded = document.load(path, KIND, VERSION, required=("drawing", "boxes", "views"))
    drawing = document.fields(path, "drawing", loaded["drawing"], ("path", "sha256", "size", "read"))
    _text(path, "drawing", drawing["read"])
    name = drawing["path"]
    require(isinstance(name, str) and name != "" and not Path(name).is_absolute() and ".." not in Path(name).parts,
            f"{path}: the drawing's path must lead from the repository's root into it")
    require(isinstance(drawing["sha256"], str) and re.fullmatch("[0-9a-f]{64}", drawing["sha256"]) is not None,
            f"{path}: the drawing's sha256 must be 64 hexadecimal digits")
    size = drawing["size"]
    require(isinstance(size, list) and len(size) == 2 and all(type(part) is int and part > 0 for part in size),
            f"{path}: the drawing's size must be its width and height in whole pixels")
    boxes = document.fields(path, "boxes", loaded["boxes"], (*VIEWS, "props", "read"))
    _text(path, "boxes", boxes["read"])
    found = document.fields(path, "views", loaded["views"], VIEWS)
    drawn = {name: _drawn(path, name, found[name], _box(path, name, boxes[name], size), size) for name in VIEWS}
    statures = [view.stature for view in drawn.values()]
    require(max(statures) - min(statures) <= STATURES_AGREE,
            f"{path}: the views' statures {statures} differ by more than {STATURES_AGREE} pixels")
    return Turnaround(REPO / name, drawing["sha256"], tuple(size), _box(path, "props", boxes["props"], size), drawn)


def drawing(turnaround, program):
    """The drawing's pixels, rows of RGB from the top, as ``program`` (ffmpeg) decodes them, once its file is found to
    be the one the landmarks were read on: the bytes are read once, and those bytes are both checked and decoded. The
    check is against accidental replacement of the file, a candidate drawing, by another under its name."""
    data = turnaround.path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == turnaround.sha256,
            f"{turnaround.path} is not the drawing the turnaround's landmarks were read on (sha256 {turnaround.sha256})")
    rows = review.pixels(program, data, 3)
    require(rows.shape[1::-1] == turnaround.size, f"{turnaround.path} is {rows.shape[1]} by {rows.shape[0]}, not {turnaround.size}")
    return rows


@dataclass(frozen=True)
class Measured:
    """Her figure as the sheets and the table measure it, in metres, x to her left, y behind her and z up: the heights of
    the top of her skull, of her chin and of her soles; the points where her outline from the front turns through 45
    degrees from her neck into each arm, her right and her left; and where her front is, along y, at their height."""
    skull_top: float
    chin: float
    soles: float
    shoulders: np.ndarray
    front: float

    @property
    def stature(self):
        return self.skull_top - self.soles

    @property
    def head(self):
        return self.skull_top - self.chin

    def anchor(self, name):
        """The point the sheet of the view ``name`` puts on the drawing's column (``Drawn.anchor``): the middle of her
        shoulder points, or her front at their height from her left."""
        if name == "left":
            return np.array([0.0, self.front, float(self.shoulders[:, 2].mean())])
        return self.shoulders.mean(axis=0)


def measured(points, chin):
    """Her figure, ``points`` (N, 3) in metres, as the sheets and the table measure it (Measured), ``chin`` her menton.

    Seen from the front, the outline turns through 45 degrees where a line at 45 degrees touches it: at the point below
    her chin furthest up and out, along (1, 1) for her left and (-1, 1) for her right, as the drawing's are read where
    its outline goes one pixel out for every pixel down."""
    points = np.asarray(points, dtype=np.float64)
    chin_height = float(np.asarray(chin, dtype=np.float64)[2])
    below = points[points[:, 2] < chin_height]
    require(len(below) > 0, "Nothing of her lies below her chin")
    right = below[np.argmax(below[:, 2] - below[:, 0])]
    left = below[np.argmax(below[:, 2] + below[:, 0])]
    line = 0.5 * float(right[2] + left[2])
    slab = points[np.abs(points[:, 2] - line) <= SLAB]
    require(len(slab) > 0, f"Nothing of her lies within {SLAB * 1000:.0f} mm of her shoulder line")
    return Measured(float(points[:, 2].max()), chin_height, float(points[:, 2].min()), np.stack([right, left]), float(slab[:, 1].min()))


def _axes(name):
    """The directions to the right of and up the picture of the sheet camera of the view ``name``."""
    right, up, _ = views.axes(np.array(views.SHEET[name], dtype=np.float64), np.zeros(3))
    return right, up


def placed(turnaround, name, model, pixels, rows):
    """The orthographic camera of the view ``name`` (``views.sheet``) whose picture, the box's width by ``rows`` pixels
    with ``pixels`` to the metre, lies on the drawing's box of that view from its top: her skull top on the drawing's
    row of it and her anchor (``Measured.anchor``) on the drawing's column (``Drawn.anchor``)."""
    drawn = turnaround.views[name]
    box = drawn.box
    right, up = _axes(name)
    across = float(model.anchor(name) @ right) + (box.left + 0.5 * box.width - drawn.anchor) / pixels
    height = model.skull_top - (box.top + 0.5 * rows - drawn.skull_top[1]) / pixels
    return views.sheet(name, across * right + height * up, rows / pixels)


def sheets(turnaround, name, model):
    """The cameras of the view ``name``'s two sheets and their pictures' sizes (width, height): the first at the box's
    own size with her stature the drawing's, and the second with her head the drawing's, as tall as the box or as her
    soles need to lie as far above its bottom as the drawing's soles do above the box's."""
    drawn = turnaround.views[name]
    box = drawn.box
    first = drawn.stature / model.stature
    second = turnaround.head(name) / model.head
    below = box.top + box.height - drawn.soles
    rows = max(box.height, math.ceil(drawn.skull_top[1] - box.top + model.stature * second + below))
    return ((placed(turnaround, name, model, first, box.height), (box.width, box.height)),
            (placed(turnaround, name, model, second, rows), (box.width, rows)))


def cut(rows, box, height):
    """The box's part of the drawing's ``rows``, lengthened at the bottom to ``height`` rows with PAD."""
    part = rows[box.top:box.top + box.height, box.left:box.left + box.width]
    require(height >= box.height, f"A sheet {height} rows high cannot hold a box {box.height} rows high")
    return np.concatenate([part, np.broadcast_to(np.array(PAD, dtype=np.uint8), (height - box.height, box.width, 3))])


def inside(picture):
    """Where the model is in ``picture`` (rows of RGBA, straight, as Blender saves a transparent film): at least half
    covered."""
    return picture[:, :, 3] >= 128


def edge(mask):
    """The pixels of ``mask`` beside one that is not, or at the border of the picture."""
    around = np.pad(mask, 1, constant_values=False)
    whole = around[:-2, 1:-1] & around[2:, 1:-1] & around[1:-1, :-2] & around[1:-1, 2:]
    return mask & ~whole


def over(picture, backdrop):
    """``picture`` (rows of RGBA, straight) laid over the colour ``backdrop``, as rows of RGB."""
    alpha = picture[:, :, 3:4].astype(np.float64) / 255.0
    mixed = picture[:, :, :3] * alpha + np.array(backdrop, dtype=np.float64) * (1.0 - alpha)
    return np.rint(mixed).astype(np.uint8)


def overlaid(drawn, picture):
    """The drawing's part ``drawn`` (rows of RGB) in grey, with the model in ``picture`` (rows of RGBA of the same size)
    laid over it: its outline in OUTLINE, and FILL_SHARE of FILL inside it."""
    require(drawn.shape[:2] == picture.shape[:2], f"The drawing's part is {drawn.shape[:2]} and the picture {picture.shape[:2]}")
    grey = drawn.astype(np.float64) @ np.array([0.2126, 0.7152, 0.0722])
    result = np.repeat(grey[:, :, None], 3, axis=2)
    model = inside(picture)
    result[model] = (1.0 - FILL_SHARE) * result[model] + FILL_SHARE * np.array(FILL, dtype=np.float64)
    result = np.rint(result).astype(np.uint8)
    result[edge(model)] = OUTLINE
    return result


def guides(turnaround, name, rows):
    """The rows of a sheet of the view ``name``, ``rows`` high, that the guide lines are drawn on: the drawing's skull top
    and every head (``Turnaround.head``) below it."""
    drawn = turnaround.views[name]
    top, head = drawn.skull_top[1] - drawn.box.top, turnaround.head(name)
    return [int(math.floor(top + count * head)) for count in range(int((rows - 1 - top) // head) + 1)]


def sheet(drawn, picture, lines):
    """A sheet: the drawing's part ``drawn`` (rows of RGB), the model's ``picture`` (rows of RGBA of the same size) over
    BACKDROP, and the two laid over each other (``overlaid``), side by side GAP_WIDTH apart, with guide lines in GUIDE
    across all three on ``lines``."""
    height, width = drawn.shape[:2]
    gap = np.broadcast_to(np.array(GAP, dtype=np.uint8), (height, GAP_WIDTH, 3))
    result = np.concatenate([drawn, gap, over(picture, BACKDROP), gap, overlaid(drawn, picture)], axis=1)
    for line in lines:
        require(0 <= line < height, f"A guide line on row {line} lies outside a sheet {height} rows high")
        result[line] = GUIDE
    return result


def drawn_lengths(turnaround):
    """Every length of her the drawing gives, in pixels, by view and row: her stature and head; the width of her
    shoulder line; the heights above her soles of the top of the band at her waist and of her hem; the width of her hem
    from corner to corner; and the width of each sleeve's opening and its height above her soles,
    ``sleeve_width_<side>`` and ``sleeve_height_<side>``. A view gives those its landmarks give."""
    lengths = {}
    for name, drawn in turnaround.views.items():
        lengths[name, "stature"] = drawn.stature
        if drawn.chin is not None:
            lengths[name, "head"] = drawn.chin[1] - drawn.skull_top[1]
        if len(drawn.edges) == 2:
            lengths[name, "shoulder_width"] = drawn.edges[1] - drawn.edges[0]
        if drawn.band_top is not None:
            lengths[name, "band_top"] = drawn.soles - drawn.band_top[1]
        lengths[name, "hem"] = drawn.soles - drawn.hem[1]
        lengths[name, "hem_width"] = drawn.corners[1][0] - drawn.corners[0][0]
        for side, sleeve in drawn.sleeves.items():
            lengths[name, f"sleeve_width_{side}"] = abs(sleeve.ends[1][0] - sleeve.ends[0][0])
            lengths[name, f"sleeve_height_{side}"] = drawn.soles - sleeve.lowest[1]
    return lengths


def model_lengths(model):
    """The lengths of her figure the table gives in phase A, in metres, by view and row: her stature and head in every
    view, and the width of her shoulder line from the front and from behind."""
    width = float(model.shoulders[1, 0] - model.shoulders[0, 0])
    lengths = {(name, "stature"): model.stature for name in VIEWS}
    lengths.update({(name, "head"): model.head for name in VIEWS})
    lengths.update({(name, "shoulder_width"): width for name in ("front", "back")})
    return lengths


def outfit_lengths(model, outfit):
    """The lengths of her outfit (``garments.Outfit``) the table gives, in metres, by view and row, as the drawing's are
    read (``drawn_lengths``), each height above her soles (``model``, Measured): the top of the band at her waist, from
    the front and from her left; her hem's lowest point, the lowest of the skirt and the sheer over it, and its width, the
    two's furthest apart across the view, as they flare all the way to it; and the width across the view of each sleeve's
    opening, the last of its rings, and the height of the opening's lowest point."""
    skirts = np.concatenate([outfit.pieces["skirt"].points, outfit.pieces["sheer"].points])
    lengths = {}
    for name in VIEWS:
        across = ACROSS[name]
        if "band_top" in LANDMARKS[name]:
            lengths[name, "band_top"] = float(outfit.pieces["band"].points[:, 2].max()) - model.soles
        lengths[name, "hem"] = float(skirts[:, 2].min()) - model.soles
        lengths[name, "hem_width"] = float(np.ptp(skirts[:, across]))
        for side in SLEEVES[name]:
            rings = outfit.pieces[SLEEVE_PIECES[side]].points.reshape(garments.SLEEVE_RINGS, garments.SLEEVE_AROUND, 3)
            lengths[name, f"sleeve_width_{side}"] = float(np.ptp(rings[-1][:, across]))
            lengths[name, f"sleeve_height_{side}"] = float(rings[-1][:, 2].min()) - model.soles
    return lengths


def dressed_table(turnaround, model, outfit):
    """The table (``table``) of every length the drawing gives (``drawn_lengths``) against her figure's
    (``model_lengths``) and her outfit's (``outfit_lengths``): view by view in the order of VIEWS, the rows of ROWS and
    then each sleeve's width and height."""
    drawn = drawn_lengths(turnaround)
    lengths = {**model_lengths(model), **outfit_lengths(model, outfit)}
    rows = (*ROWS, *(f"sleeve_{what}_{side}" for side in ("right", "left") for what in ("width", "height")))
    wanted = [(name, row) for name in VIEWS for row in rows if (name, row) in drawn]
    require(len(wanted) == len(drawn), f"The table leaves out {sorted(set(drawn) - set(wanted))}, which the drawing gives")
    return table(turnaround, drawn, lengths, wanted)


def table(turnaround, drawn, model, wanted):
    """For each (view, row) of ``wanted``, the length in the drawing (``drawn_lengths``) and in the model
    (``model_lengths``, or another measure of it) as a share of the view's stature and in heads; the drawing's head from
    behind is the front view's (``Turnaround.head``). A row either lacks is refused."""
    rows = []
    for name, row in wanted:
        require((name, row) in drawn, f"The drawing gives no {row} from the {name} view")
        require((name, row) in model, f"The model's measures give no {row} from the {name} view")
        stature, head = turnaround.views[name].stature, turnaround.head(name)
        rows.append({"view": name, "row": row,
                     "drawing": {"of_stature": drawn[name, row] / stature, "in_heads": drawn[name, row] / head},
                     "model": {"of_stature": model[name, row] / model[name, "stature"],
                               "in_heads": model[name, row] / model[name, "head"]}})
    return rows


def text(rows):
    """The table ``rows`` (``table``) as lines of text."""
    lines = [f"{'view':6} {'row':22} {'drawing/stature':>16} {'model/stature':>14} {'drawing/heads':>14} {'model/heads':>12}"]
    for row in rows:
        lines.append(f"{row['view']:6} {row['row']:22} {row['drawing']['of_stature']:16.3f} {row['model']['of_stature']:14.3f} "
                     f"{row['drawing']['in_heads']:14.3f} {row['model']['in_heads']:12.3f}")
    return "\n".join(lines) + "\n"
