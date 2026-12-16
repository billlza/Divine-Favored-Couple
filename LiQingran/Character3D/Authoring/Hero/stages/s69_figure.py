"""Render the heroine whole for review against the three-view: dressed, with her hair, her ornaments and her pendant.

    Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s69_figure.py -- --output .build/hero/s69_figure \
        --ffmpeg /opt/homebrew/bin/ffmpeg [--views NAME,...] [--samples N] [--scale K] [--frames N] [--save]

She is built by ``lib/heroine.py`` from the products s13_hero_figure and s60_outfit: her figure in the procedural skin
(the bake's look is s41's to show), her outfit in its fabrics, her hair grown on the outfit's cloth as the cards of the
first level of detail, the ornaments its knot and her ear lobes hold, and the pendant on the outfit's socket. She stands
in the rest pose of s13, her hands forward of her hips as it holds them, and is lit by the full-length light
(``studio.light_full_length``), its key on her right. The pictures (``showing.PICTURES``), each ``<name>.png`` in
``--output``, each drawing what ``showing.look`` says and setting every part of the scene it depends on, whatever the
picture before it left (``heroine.set_picture``):

- ``figure_front``, ``figure_three_quarter``, ``figure_side`` and ``figure_back``: the figure views of ``views.FIGURE``,
  ``--scale`` times ``views.FIGURE_SIZE``; and ``strands_front``, the front one with the hair's strands in place of its
  cards, as look development renders the hair;
- ``sheet1_<view>`` and ``sheet2_<view>`` for each view of the three-view: its orthographic cameras
  (``threeview.sheets``), her stature the drawing's and her head the drawing's, on a transparent film; each also laid
  beside the drawing's view and over it, as ``<name>_compared.png`` (``threeview.sheet``);
- ``game_close``, ``game_dialogue`` and ``game_follow``: the game's cameras at ``views.GAME_SIZE``;
- ``lineup``: her with the sword in its scabbard and the flute lying level beside her at life size, as the turnaround
  sheet's panel of props draws them (``lib/showing.py``), the one picture the props are in;
- ``turntable``: a turn of ``--frames`` frames from the front figure view's camera, wider (``showing.TURNTABLE_SIZE``),
  into ``turntable/``, and ``turntable.mp4`` of them, made by ``--ffmpeg``.

Beside them: ``sources.json``, the manifests of the products read and the drawing's path from the repository's root and
its sha256; ``faces.json`` and ``faces.txt``, her parts' faces against the plan's budgets (``budget.table``), the last
of the tables written: a figure of more triangles than the plan's limit is refused once they are (``budget.write``);
``proportions.json`` and ``proportions.txt``, the table of her dressed against the drawing (``threeview.dressed_table``);
``framing.json``, how many pixels clear of each edge of each picture all that is drawn in it lies; ``atlas/``, the hair
cards' pictures; and with ``--save``, ``figure.blend``, the scene with those pictures packed in it (``heroine.save``),
set as the front figure view draws her. ``--output`` is the review's own folder (``showing.FOLDER``) or a folder in it,
and the command line is checked before anything is built (``showing.command``). Everything an earlier run may have left
there of the review's own (``showing.FILES``, the turntable's frames and the atlas's pictures) is removed before the
first is written, and nothing else: the folder then holds only what this run's tables describe.

The three-view drawing is read only to measure her against it: its pixels go into the ``_compared`` pictures and
nowhere else, never into Blender, a texture or the file saved. The stage refuses to run without it, or with a drawing
whose bytes are not those its landmarks were read on (``threeview.drawing``).
"""
import atexit
import json
import os
import sys
import tempfile
from pathlib import Path

# Bytecode is neither written nor read, as in every stage (stages/s30_lookdev.py says why).
sys.dont_write_bytecode = True
sys.pycache_prefix = tempfile.mkdtemp(prefix="hero-no-bytecode-")
atexit.register(os.rmdir, sys.pycache_prefix)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import halt  # noqa: E402

# Every warning stops the stage, and what it prints reaches its log a line at a time, as in the look development stage.
halt.on_warnings()
sys.stdout.reconfigure(line_buffering=True)

import numpy as np  # noqa: E402

from lib import budget, figure, garments, heroine, ict, products, props, review, showing, studio, subject, threeview, views  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import PARAMS, PRODUCTS, REPO, require  # noqa: E402
from lib.showing import GAME, LOOK, SHEETS, STRANDS, TURNTABLE  # noqa: E402

STYLE = PARAMS / "styles" / "h.json"        # the face chosen at the fifth gate, which the figure was made with
SOURCES = ("s13_hero_figure", "s60_outfit")
KEY = "right"
# The game's cameras that frame her head; the follow camera frames the whole of her.
HEAD_SHOTS = ("game_close", "game_dialogue")
# The perspective cameras of the pictures that have them: the figure views', the game's, and the front figure view's for
# the strands.
PERSPECTIVE = {**{name: views.FIGURE[name] for name in LOOK}, STRANDS: views.FIGURE["figure_front"],
               **{name: views.VIEWS[name] for name in GAME}}
# The groups of her objects (``heroine.GROUPS``) each picture draws: the strands in their own picture, the cards in all
# the others.
DRAWN = ("figure", "outfit", "cards", "ornaments", "pendant")
DRAWN_WITH_STRANDS = ("figure", "outfit", "strands", "ornaments", "pendant")
TURN_SECONDS = 6.0          # one turn plays in this many seconds


def picture_size(name, scale):
    """The size of the picture ``name``, wide by high, for the look views ``scale`` times their own."""
    if name in LOOK or name == STRANDS:
        return tuple(scale * side for side in views.FIGURE_SIZE)
    if name in GAME:
        return views.GAME_SIZE
    require(name == "lineup", f"{name} has no fixed size")
    return showing.LINEUP_SIZE


def clear(x, y, size):
    """How many pixels clear of each edge of a picture ``size`` pixels the points at ``x``, ``y`` lie."""
    width, height = size
    return {"left": float(x.min()), "right": float(width - x.max()), "top": float(y.min()), "bottom": float(height - y.max())}


def main(argv):
    arguments = showing.command(argv, __doc__)
    shown, program = arguments.shown, arguments.ffmpeg
    # The drawing first: without it, or with other bytes than its landmarks were read on, nothing is built.
    turnaround = threeview.load()
    drawing = threeview.drawing(turnaround, program)

    made, vertices, offsets = figure.read(products.load("s13_hero_figure")["figure.npz"])
    with np.load(products.load("s60_outfit")["outfit.npz"], allow_pickle=False) as pack:
        outfit = garments.Outfit.of({name: pack[name] for name in pack.files})
    sources = {"products": {name: json.loads(PRODUCTS[name].manifest.read_text(encoding="utf-8")) for name in SOURCES},
               "drawing": {"path": turnaround.path.relative_to(REPO).as_posix(), "sha256": turnaround.sha256}}
    sitter = subject.Subject.styled(subject.Base.load(), STYLE)
    model = threeview.measured(made.points, made.points[made.head_vertex == ict.LANDMARKS_68[8]][0])

    scene = stage.new_scene("Figure")
    stage.use_cycles(scene, "METAL", samples=arguments.samples, width=views.FIGURE_SIZE[0], height=views.FIGURE_SIZE[1])
    lights, cameras_made, geometry = stage.collection("Studio"), stage.collection("Cameras"), stage.collection("Heroine")
    face = views.FOCUS * sitter.scale
    studio.light_full_length(scene, lights, face, KEY)
    made_props = props.made()
    her = heroine.build(made, vertices, offsets, sitter, outfit, made_props["Pendant"], geometry)
    lying = heroine.lineup_objects(made_props, model.soles, stage.collection("Lineup"))
    # A warning that Blender dropped while the scene was built stops the stage here, before it writes anything.
    halt.if_warned()
    arguments.output.mkdir(parents=True, exist_ok=True)
    output = arguments.output
    review.clear(output, [showing.FRAMES, showing.ATLAS], showing.FILES)
    her = heroine.with_cards(her, sitter, output / showing.ATLAS)
    drawn = {group: np.concatenate([heroine.points_of(obj) for obj in found.values()]) for group, found in her.objects.items()}
    props_points = np.concatenate([heroine.points_of(obj) for found in lying.values() for obj in found.values()])
    cameras = stage.cameras(sitter.scale, cameras_made, {name: view for name, view in PERSPECTIVE.items() if name != STRANDS})
    cameras[STRANDS] = cameras["figure_front"]
    flats, sizes = {}, {}
    for name in threeview.VIEWS:
        for index, (flat, size) in enumerate(threeview.sheets(turnaround, name, model), start=1):
            flats[f"sheet{index}_{name}"], sizes[f"sheet{index}_{name}"] = flat, size
    whole = np.concatenate([drawn[group] for group in DRAWN])
    flats["lineup"] = showing.lineup_camera(np.concatenate([whole, props_points]))
    for name, flat in flats.items():
        cameras[name] = stage.orthographic(name, flat, cameras_made)

    # What each picture draws, and how far its frame stands clear of it.
    framing = {}
    for name in shown:
        if name == TURNTABLE:
            pivot, view, size = showing.turn_pivot(sitter.scale), views.FIGURE[showing.TURN_VIEW], showing.TURNTABLE_SIZE
            found = [clear(*views.projected(view, sitter.scale, showing.turned(whole, pivot, -angle), size)[:2], size)
                     for angle in showing.turn_angles(arguments.frames)]
            framing[name] = {"size": list(size), "clear": {edge: min(each[edge] for each in found) for edge in found[0]}}
            continue
        points = whole if name != STRANDS else np.concatenate([drawn[group] for group in DRAWN_WITH_STRANDS])
        if name in HEAD_SHOTS:
            points = points[points[:, 2] >= model.chin]
        if name == "lineup":
            points = np.concatenate([points, props_points])
        size = sizes.get(name) or picture_size(name, arguments.scale)
        if name in flats:
            x, y, _ = views.flat_projected(flats[name], points, size)
        else:
            x, y, _ = views.projected(PERSPECTIVE[name], sitter.scale, points, size)
        framing[name] = {"size": list(size), "clear": clear(x, y, size)}
    highest = np.concatenate([drawn[group] for group in ("cards", "strands", "ornaments")])
    framing["highest_of_her_hair_and_ornaments"] = highest[np.argmax(highest[:, 2])].tolist()
    faces = budget.table(heroine.counted(her, lying))
    proportions = threeview.dressed_table(turnaround, model, outfit)
    # One that it dropped while the cards were made stops it here, before the tables and the renders.
    halt.if_warned()
    (output / "sources.json").write_text(json.dumps(sources, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (output / "proportions.json").write_text(json.dumps(proportions, indent=1) + "\n", encoding="utf-8")
    (output / "proportions.txt").write_text(threeview.text(proportions), encoding="utf-8")
    (output / "framing.json").write_text(json.dumps(framing, indent=1) + "\n", encoding="utf-8")
    # The last of the tables: a figure of more triangles than the plan's limit is refused here, its tables written.
    budget.write(faces, output)
    print("FACES", json.dumps(faces["total"]))
    groups = heroine.toggled(her, lying)
    if arguments.save:
        saved_as = showing.SAVED_AS
        heroine.set_picture(scene, groups, showing.look(saved_as), cameras[saved_as], picture_size(saved_as, arguments.scale))
        heroine.save(output / showing.SAVED, output / showing.ATLAS)

    for name in shown:
        if name == TURNTABLE:
            camera = cameras[showing.TURN_VIEW]
            heroine.set_picture(scene, groups, showing.look(name), camera, showing.TURNTABLE_SIZE)
            studio.turntable(scene, camera, lights, tuple(showing.turn_pivot(sitter.scale)), arguments.frames, output / showing.FRAMES)
            review.film(program, output / showing.FRAMES / "%04d.png", arguments.frames, TURN_SECONDS, output / showing.FILM)
            print("TURNTABLE", output / showing.FILM)
            continue
        size = sizes.get(name) or picture_size(name, arguments.scale)
        heroine.set_picture(scene, groups, showing.look(name), cameras[name], size)
        path = stage.render(scene, cameras[name], output / f"{name}.png")
        print("FIGURE", path)
        if name in SHEETS:
            view = name.split("_", 1)[1]
            picture = review.pixels(program, path.read_bytes(), 4)
            require(picture.shape[1::-1] == tuple(size), f"{path} is {picture.shape[1::-1]} pixels, not {size}")
            box = turnaround.views[view].box
            compared = threeview.sheet(threeview.cut(drawing, box, size[1]), picture, threeview.guides(turnaround, view, size[1]))
            review.write_picture(program, compared, output / f"{name}_compared.png")
    print("FIGURE REVIEW", output)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    halt.if_warned()
