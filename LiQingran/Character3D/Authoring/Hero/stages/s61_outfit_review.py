"""Render the heroine's outfit (``s60_outfit``) on her figure (``s13_hero_figure``) for review against the three-view.

    Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s61_outfit_review.py -- --output .build/hero/s61_outfit_review

The figure is shown bare of hair and eyes in one plain skin tone: the garments are the subject. She is lit by the
full-length light (``studio.light_full_length``), its key on her right, as every picture of the whole of her is. The
figure views of ``views.FIGURE`` (``WHOLE``), ``--scale`` times ``views.FIGURE_SIZE``, frame her whole from four sides,
in clay (every garment one grey) and shaded (each cloth its own fabric, ``lib/fabric.py``); each of ``CLOSE`` comes near
a part of the outfit, shaded, through a long lens of its own. Nothing here is painted from the references: the skin and
the clay are plain colours named below, and the fabrics are drawn by nodes from numbers, no image read.
``sources.json`` beside the pictures holds the manifests of the products they were rendered from, as found current when
they were read.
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
# the environment. lib/halt.py says what is caught and what is not.
halt.on_warnings()
# What the stage prints reaches its log a line at a time, ahead of any error that follows it.
sys.stdout.reconfigure(line_buffering=True)

import numpy as np  # noqa: E402

from lib import dress, fabric, figure, garments, products, scene, studio, subject, views  # noqa: E402
from lib.paths import BUILD, PARAMS, PRODUCTS, require  # noqa: E402

STAGE = "s61_outfit_review"
SOURCES = ("s12_hero_body", "s13_hero_figure", "s60_outfit")
STYLE = PARAMS / "styles" / "h.json"        # the face the figure was made with, whose size the cameras are placed for
KEY = "right"
# The views of the whole of her: the figure views every stage that shows her whole shares.
WHOLE = ("figure_front", "figure_three_quarter", "figure_side", "figure_back")
LENS = 200.0                # mm: the close views' lens, from far enough off that little is foreshortened
# The close views by name: the direction to the camera, the point looked at (x, y, height above the floor) and how much
# height the picture holds, metres.
CLOSE = {"collar": ((0.0, -1.0, 0.15), (0.0, -0.05, 1.33), 0.34),
         "band_and_bow": ((-0.35, -1.0, 0.0), (-0.03, -0.10, 1.10), 0.36),
         "sleeve_opening": ((0.55, -1.0, -0.15), (0.27, -0.06, 0.86), 0.48),
         "hem_and_shoes": ((0.0, -1.0, 0.25), (0.0, -0.10, 0.10), 0.36)}
SKIN = (0.80, 0.62, 0.52)
CLAY = (0.62, 0.62, 0.62)


def looks():
    """The materials of each look, one for each of garments.MATERIALS in that order: in clay one grey for all, and
    shaded the outfit's own fabrics (``fabric.material``)."""
    clay = scene.principled("Clay", CLAY, roughness=0.6)
    return {"clay": [clay] * len(garments.MATERIALS), "shaded": [fabric.material(name) for name in garments.MATERIALS]}


def lit(made, destination, head_scale):
    """The review's light in the scene ``made``, made in ``destination``: the full-length light (``studio.light_full_length``)
    about the point the figure views frame for a head ``head_scale`` times life size, its key on her right (KEY), as every
    picture of the whole of her is lit."""
    studio.light_full_length(made, destination, views.FOCUS * head_scale, KEY)


def camera_for(name, toward, target, height, destination):
    """A camera ``LENS`` long that looks at ``target`` from the direction ``toward`` and holds ``height`` metres."""
    toward = np.asarray(toward, dtype=np.float64) / np.linalg.norm(toward)
    distance = height * LENS / views.SENSOR
    return scene.camera(name, tuple(np.asarray(target) + distance * toward), tuple(target), destination, lens=LENS)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=BUILD / STAGE)
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--scale", type=int, default=1, help="the whole views at this many times their own size")
    parser.add_argument("--close", type=int, default=900, help="width and height of the close views")
    arguments = parser.parse_args(argv)
    require(arguments.scale >= 1, "The whole views are rendered at their own size or larger")
    shape, _, _ = figure.read(products.load("s13_hero_figure")["figure.npz"])
    with np.load(products.load("s60_outfit")["outfit.npz"], allow_pickle=False) as pack:
        outfit = garments.Outfit.of({name: pack[name] for name in pack.files})
    with np.load(products.load("s12_hero_body")["body.npz"], allow_pickle=False) as pack:
        floor = float(pack["floor"])
    sources = {stage: json.loads(PRODUCTS[stage].manifest.read_text(encoding="utf-8")) for stage in SOURCES}
    made = scene.new_scene(STAGE)
    everything = scene.collection("Outfit")
    body = scene.mesh_object("figure", shape.points, shape.corners, shape.starts[:-1], everything)
    scene.assign(body, scene.principled("Skin", SKIN, roughness=0.55))
    materials = looks()
    pieces = {name: dress.piece_object(outfit.pieces[name], everything, materials["clay"]) for name in garments.PIECES}
    head_scale = subject.Subject.styled(subject.Base.load(), STYLE).scale
    cameras = scene.cameras(head_scale, everything, {name: views.FIGURE[name] for name in WHOLE})
    close = {name: camera_for(name, toward, (x, y, floor + height), size, everything)
             for name, (toward, (x, y, height), size) in CLOSE.items()}
    width, height = (arguments.scale * side for side in views.FIGURE_SIZE)
    scene.use_cycles(made, "METAL", samples=arguments.samples, width=width, height=height)
    lit(made, everything, head_scale)
    # A warning that was dropped while the scene was built stops the stage here, before it writes anything.
    halt.if_warned()
    arguments.output.mkdir(parents=True, exist_ok=True)
    (arguments.output / "sources.json").write_text(json.dumps(sources, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for look in ("clay", "shaded"):
        for obj in pieces.values():
            for slot, material in enumerate(materials[look]):
                obj.material_slots[slot].material = material
        for name, view in cameras.items():
            scene.render(made, view, arguments.output / f"{name}_{look}.png")
    made.render.resolution_x = made.render.resolution_y = arguments.close
    for name, view in close.items():
        scene.render(made, view, arguments.output / f"{name}_shaded.png")
    print("OUTFIT_REVIEW", arguments.output)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
    halt.if_warned()
