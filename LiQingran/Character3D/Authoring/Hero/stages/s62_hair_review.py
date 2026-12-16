"""Review the hair cards beside the strands they are made from: head H rendered once with each, from the same cameras.

    Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s62_hair_review.py -- \
        --output .build/hero/s62_hair_review/studio --ffmpeg /opt/homebrew/bin/ffmpeg \
        --pose LiQingran/Character3D/Authoring/Hero/params/poses/soft_smile.json

The head is look development's (``lib/lookdev.py``): its ``build`` makes the skin, the eyes, the brows, the lashes and
the stand-in collar, its ``grow`` grows the groom on the collar's cloth and its ``dress`` makes the strands and the
ornaments their knot holds; the lights are the studio's (``studio.light``). The cards are made of that groom, their
atlas rasterised into ``atlas/`` and read back as the cards' textures (``haircards.make``). Each view is rendered three
times into ``strands/``, ``cards_lod0/`` and ``cards_lod1/``, with the strands and the cards of each level of detail in
turn and everything else as it was, and ``sheets/`` gets the three side by side, and for the game's cameras the head -
its skin and its hair down to the jaw - cut out at the run's pixels (the game's own at --width 1920 --height 1080) and
enlarged without smoothing. ``cards.json`` holds the cards' counts, the pose and gaze they were made for and how far
their points were moved clear of the head; it is written last, once every picture is made, and what an earlier run left
in the folder is removed first. ``--ffmpeg`` names the ffmpeg the sheets are made with; Blender is run with the
environment emptied.
"""
import argparse
import atexit
import json
import os
import sys
import tempfile
from pathlib import Path

# Bytecode is neither written nor read. Blender's Python ignores PYTHONDONTWRITEBYTECODE and has no -B, and a cache
# beside the sources can outlive an edit made within the same second (journal, 2026-11-20, sixth round); under a cache
# prefix Python looks for bytecode only there, and this one stays empty and is removed at exit.
sys.dont_write_bytecode = True
sys.pycache_prefix = tempfile.mkdtemp(prefix="hero-no-bytecode-")
atexit.register(os.rmdir, sys.pycache_prefix)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import halt  # noqa: E402

# Every warning stops the stage, as it fails a test: Blender's Python takes -W neither from its command line nor from
# the environment. One that Blender raises in its own code and drops stops the stage at its next ``halt.if_warned``
# instead; lib/halt.py says what is caught and what is not.
halt.on_warnings()
# What the stage prints reaches its log as it is printed, a line at a time, ahead of any error that follows it.
sys.stdout.reconfigure(line_buffering=True)

import numpy as np  # noqa: E402

from lib import bust, groom, haircards, lookdev, review, studio, subject, views  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import PARAMS, require  # noqa: E402

STYLE = PARAMS / "styles" / "h.json"        # the face chosen at the fifth gate
# What each view is rendered with, in the order the sheets show them left to right.
VERSIONS = ("strands", "cards_lod0", "cards_lod1")
# The game's cameras (``views.VIEWS``), whose sheets also show the head at the game's own pixels, enlarged this many
# times without smoothing, with this share of the head's height round it.
GAME = ("game_close", "game_dialogue", "game_follow")
ENLARGED = 3
MARGIN = 0.08


def head_box(name, scale, points, width, height):
    """The pixels of a picture ``width`` by ``height`` from the camera of the view ``name`` that ``points`` fall in, with
    MARGIN of their height round them, kept within the picture: left, top, width and height, each even, as ffmpeg's
    crop takes them. The camera fits its lens to the picture's height (``scene.camera``), as ``views.projected`` draws it."""
    x, y, _ = views.projected(views.VIEWS[name], scale, points, (width, height))
    pad = MARGIN * float(y.max() - y.min())
    left, top = max(0, int(x.min() - pad)) // 2 * 2, max(0, int(y.min() - pad)) // 2 * 2
    right_edge, bottom = min(width, int(np.ceil(x.max() + pad))), min(height, int(np.ceil(y.max() + pad)))
    require(right_edge - left >= 2 and bottom - top >= 2, f"The head lies outside the picture of the {name} camera")
    return left, top, (right_edge - left) // 2 * 2, (bottom - top) // 2 * 2


def counts(hair, filled):
    """What the cards come to: triangles by part and level of detail, cards by group, zone and layer, the atlas's fill
    (``atlas.Atlas.fill``) and how many of LOD0's card points were moved clear of the head, by up to how far, in mm."""
    found = {"triangles": {f"lod{level}": hair.triangles(level) for level in range(len(hair.lods))},
             "cards": {}, "zones": {}, "layers": {}, "atlas": {"covered": filled[0], "slots": filled[1]},
             "cleared": {"points": hair.cleared[0], "furthest_mm": round(1000.0 * hair.cleared[1], 2)}}
    for card in hair.cards:
        for key, value in (("cards", card.group), ("zones", card.zone), ("layers", str(card.layer))):
            found[key][value] = found[key].get(value, 0) + 1
    for level in found["triangles"].values():
        level["total"] = sum(level.values())
    return found


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ffmpeg", type=Path, required=True, help="the ffmpeg the sheets are made with")
    parser.add_argument("--views", default="front,three_quarter,side,back")
    parser.add_argument("--gaze", default="front", help="the view whose camera the eyes turn towards")
    parser.add_argument("--pose", type=Path, help="a hero.pose file of expression weights; the face at rest without one")
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--width", type=int, default=720)
    parser.add_argument("--height", type=int, default=900)
    arguments = parser.parse_args(argv)
    shown = arguments.views.split(",")
    for name in shown + [arguments.gaze]:
        require(name in views.VIEWS, f"Unknown view {name}")
    # The ffmpeg checked is the one run: a bare name is a file here, not one found on the search path.
    program = arguments.ffmpeg.resolve()
    require(program.is_file() and os.access(program, os.X_OK), f"No ffmpeg can be run at {program}")

    base = subject.Base.load()
    sitter = subject.Subject.styled(base, STYLE)
    expression = subject.read_pose(arguments.pose, base.model) if arguments.pose else None
    scene = stage.new_scene("HairReview")
    stage.use_cycles(scene, "METAL", samples=arguments.samples, width=arguments.width, height=arguments.height)
    geometry, lights = stage.collection("Head"), stage.collection("Studio")
    studio.light(scene, lights, views.FOCUS * sitter.scale, "right")
    cameras = stage.cameras(sitter.scale, lights, views.VIEWS)
    points, globes = sitter.posed(expression, target=views.station(arguments.gaze, sitter.scale)[0])
    lookdev.build(sitter, points, globes, geometry, hair=False)
    # The hair lies on the cloth of the collar, as look development grows it (``lookdev.build``).
    fields = bust.fields(base.model, points, sitter.sizes["head"], base.ears, globes)
    groomed = lookdev.grow(sitter, points, globes, fields.cloth)
    dressed = lookdev.dress(groomed, sitter, points, geometry)
    strand_objects = [dressed[f"Hair_{name}"][0] for name in groomed.strands]
    # A warning that Blender dropped while the scene was built stops the stage here, before it writes anything.
    halt.if_warned()
    arguments.output.mkdir(parents=True, exist_ok=True)
    # What an earlier run left - its counts, and its pictures, of views since renamed or dropped among them - is removed
    # first, or it would be reviewed as this run's.
    (arguments.output / "cards.json").unlink(missing_ok=True)
    for kind in (*VERSIONS, "sheets"):
        for stale in (arguments.output / kind).glob("*.png"):
            stale.unlink()
    made = haircards.make(groomed, fields.cloth, points, groom.scalp_triangles(base.model, base.region("scalp")),
                          arguments.output / "atlas", (0, 1))
    hair = made.hair
    found = {"pose": str(arguments.pose) if arguments.pose else None, "gaze": arguments.gaze, **counts(hair, made.atlas.fill())}
    print("CARDS", json.dumps(found))
    shown_objects = {"strands": strand_objects, "cards_lod0": [obj for obj, _ in made.levels[0].values()],
                     "cards_lod1": [obj for obj, _ in made.levels[1].values()]}
    halt.if_warned()
    for version in VERSIONS:
        for name, objects in shown_objects.items():
            for obj in objects:
                obj.hide_render = name != version
        for name in shown:
            stage.render(scene, cameras[name], arguments.output / version / f"{name}.png")
    sheets = arguments.output / "sheets"
    sheets.mkdir(exist_ok=True)
    # The head: its skin and the hair over it, down to the jaw.
    every_point = np.concatenate([points] + [groomed.strands[name][0].reshape(-1, 3) for name in groomed.strands])
    every_point = every_point[every_point[:, 2] >= fields.cloth.jaw]
    for name in shown:
        inputs = [item for version in VERSIONS for item in ("-i", str(arguments.output / version / f"{name}.png"))]
        review.ffmpeg(program, [*inputs, "-filter_complex", f"hstack=inputs={len(VERSIONS)}"], sheets / f"{name}.png")
        if name in GAME:
            left, top, wide, tall = head_box(name, sitter.scale, every_point, arguments.width, arguments.height)
            cut = ";".join(f"[{index}]crop={wide}:{tall}:{left}:{top},scale=iw*{ENLARGED}:ih*{ENLARGED}:flags=neighbor[c{index}]"
                           for index in range(len(VERSIONS)))
            stacked = "".join(f"[c{index}]" for index in range(len(VERSIONS)))
            review.ffmpeg(program, [*inputs, "-filter_complex", f"{cut};{stacked}hstack=inputs={len(VERSIONS)}"],
                          sheets / f"{name}_head.png")
    (arguments.output / "cards.json").write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    print("HAIR REVIEW", arguments.output)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    halt.if_warned()
