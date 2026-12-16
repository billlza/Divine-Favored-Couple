"""Review renders of the hero's figure (s13_hero_figure) with its skin in one piece.

    Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s40_review.py -- --output .build/hero/s40_review

The figure is built as ``head.on_figure`` builds it: one skin, the head's on the head and the body's on the bridge and
the body, with the eyes, the teeth, the brows and the lashes, and no hair, which would hide the back of the neck. Her
head and shoulders are rendered with the skin shaded, under the look-development stage's lights about her face
(``studio.light``), from the front, three-quarter, side and back (the shoulders views of ``views.FIGURE``), to see that
the seam at the base of the neck does not show; then the whole figure in the clay study's grey, from the same four sides
(its figure views). Each picture is written as ``<view>.png`` into ``--output``, from which every picture an earlier run
left is removed first; a folder outside the build folder (``paths.BUILD``) is refused.
"""
import argparse
import atexit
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

from lib import figure, head, lighting, products, studio, subject, views  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import BUILD, PARAMS, require  # noqa: E402

STYLE = PARAMS / "styles" / "h.json"        # the face chosen at the fifth gate, which the figure was made with
# The views rendered with the skin shaded, and in clay (``views.FIGURE``).
SHADED = ("shoulders_front", "shoulders_three_quarter", "shoulders_side", "shoulders_back")
CLAY = ("figure_front", "figure_three_quarter", "figure_side", "figure_back")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=BUILD / "s40_review")
    parser.add_argument("--samples", type=int, default=160)
    parser.add_argument("--key", choices=lighting.KEY_SIDES, default="right",
                        help="the subject's side the key light is on; both paintings are lit from her left")
    arguments = parser.parse_args(argv)
    require(set(SHADED) | set(CLAY) == set(views.FIGURE), "Every view of the figure is rendered once, shaded or in clay")
    # Every picture in it is removed before the renders: only a folder of the build's is.
    require(arguments.output.resolve().is_relative_to(BUILD.resolve()), f"--output {arguments.output} lies outside {BUILD}")

    made, vertices, offsets = figure.read(products.load("s13_hero_figure")["figure.npz"])
    sitter = subject.Subject.styled(subject.Base.load(), STYLE)
    scene = stage.new_scene("FigureReview")
    stage.use_cycles(scene, "METAL", samples=arguments.samples, width=views.SHOULDERS_SIZE[0], height=views.SHOULDERS_SIZE[1])
    geometry, lights = stage.collection("Figure"), stage.collection("Studio")
    studio.light(scene, lights, views.FOCUS * sitter.scale, arguments.key)
    cameras = stage.cameras(sitter.scale, lights, views.FIGURE)
    parts = head.on_figure(made, vertices, offsets, sitter, geometry, bare=False, smoothed=True)
    # Every object made for the figure is in ``parts`` under its own name, so the clay study's grey reaches them all.
    built = sorted(obj.name for obj in geometry.all_objects)
    require(built == sorted(parts) and all(obj.name == name for name, (obj, _) in parts.items()),
            f"The figure's objects do not match the names they were made under: {built} against {sorted(parts)}")
    # A warning that Blender dropped while the scene was built stops the stage here, before the renders, not after them.
    halt.if_warned()
    arguments.output.mkdir(parents=True, exist_ok=True)
    # Pictures an earlier run left, of views since renamed or dropped among them, are removed first, or they would be
    # reviewed as this run's; the folder of the parity's pictures within (``stages/s41_bake_parity.py``) is that stage's.
    for stale in arguments.output.glob("*.png"):
        stale.unlink()
    for name in SHADED:
        print("REVIEW", stage.render(scene, cameras[name], arguments.output / f"{name}.png"))
    stage.clay(obj for obj, _ in parts.values())
    halt.if_warned()
    scene.render.resolution_x, scene.render.resolution_y = views.FIGURE_SIZE
    for name in CLAY:
        print("REVIEW", stage.render(scene, cameras[name], arguments.output / f"{name}.png"))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    halt.if_warned()
