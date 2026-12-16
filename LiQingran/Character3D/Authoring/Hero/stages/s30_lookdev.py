"""Build the head for look development and render the review views.

    Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s30_lookdev.py -- \
        --identity LiQingran/Character3D/Authoring/Hero/params/identities/e.json --output .build/hero/s30_lookdev/e

``--style`` reads a ``hero.style`` file and the identity it names; ``--anchor`` with ``--scale`` shows one
of the labelled starting heads. The head is held level and its lids follow the level gaze.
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
# the environment. One that Blender raises in its own code and drops stops the stage at its next ``halt.if_warned``
# instead; lib/halt.py says what is caught and what is not.
halt.on_warnings()
# What the stage prints reaches its log as it is printed, a line at a time, as Blender's log and Python's errors do.
# Python holds back what it prints to a file until there are some kilobytes of it or the stage ends: it would follow an
# error that came after it, and tools/gate.sh, which shows the end of the log of a render that failed and looks for
# reports at the start of the lines of one that did not, would show the hair's lines in place of the error and could
# find a report part way through a line (journal, 2026-11-21).
sys.stdout.reconfigure(line_buffering=True)

import bpy  # noqa: E402

from lib import lighting, lookdev, studio, subject, views  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import BUILD, require  # noqa: E402


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--identity", type=Path, help="a hero.identity file, shown with its real proportions")
    source.add_argument("--style", type=Path, help="a hero.style file and the identity it names")
    source.add_argument("--anchor", help="a labelled starting head; needs --scale")
    parser.add_argument("--scale", type=float, default=None)
    parser.add_argument("--output", type=Path, default=BUILD / "s30_lookdev" / "latest")
    parser.add_argument("--samples", type=int, default=160)
    parser.add_argument("--width", type=int, default=900)
    parser.add_argument("--height", type=int, default=1125)
    parser.add_argument("--views", default="front,three_quarter")
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--bald", action="store_true", help="skip the hair groom and the ornaments it holds")
    parser.add_argument("--clay", action="store_true",
                        help="grey form study: no hair, brows, lashes, ornaments, collar or shading")
    parser.add_argument("--pose", type=Path, help="a hero.pose file of expression weights")
    parser.add_argument("--turntable", type=int, default=0, help="also render this many frames of a full turn")
    parser.add_argument("--gaze", default="front",
                        help="the view whose camera the eyes turn towards; one beside or behind the head, further round than an "
                             "eye turns, is refused")
    parser.add_argument("--key", choices=lighting.KEY_SIDES, default="right",
                        help="the subject's side the key light is on; both paintings are lit from her left")
    arguments = parser.parse_args(argv)
    shown = arguments.views.split(",")
    for name in shown + [arguments.gaze]:
        require(name in views.VIEWS, f"Unknown view {name}")
    require(arguments.turntable == 0 or arguments.turntable >= 8, "A turntable needs at least 8 frames")
    require((arguments.scale is not None) == (arguments.anchor is not None), "--scale goes with --anchor and with nothing else")

    base = subject.Base.load()
    if arguments.anchor:
        sitter = subject.Subject.anchor(base, arguments.anchor, arguments.scale)
    elif arguments.style:
        sitter = subject.Subject.styled(base, arguments.style)
    else:
        sitter = subject.Subject.solved(base, arguments.identity)
    expression = subject.read_pose(arguments.pose, base.model) if arguments.pose else None

    scene = stage.new_scene("HeadLookdev")
    stage.use_cycles(scene, "METAL", samples=arguments.samples, width=arguments.width, height=arguments.height)
    geometry, lights = stage.collection("Head"), stage.collection("Studio")
    focus = views.FOCUS * sitter.scale
    studio.light(scene, lights, focus, arguments.key)
    cameras = stage.cameras(sitter.scale, lights, views.VIEWS)
    points, globes = sitter.posed(expression, target=views.station(arguments.gaze, sitter.scale)[0])
    parts = lookdev.build(sitter, points, globes, geometry, hair=not arguments.bald, bare=arguments.clay)
    # Every object made for the head is in ``parts`` under its own name: none was dropped for a later one of the same
    # name, and Blender renamed none to keep names unique. A dropped one would escape the clay study's grey.
    made = sorted(obj.name for obj in geometry.all_objects)
    require(made == sorted(parts) and all(obj.name == name for name, (obj, _) in parts.items()),
            f"The head's objects do not match the names they were made under: {made} against {sorted(parts)}")
    if arguments.clay:
        stage.clay(obj for obj, _ in parts.values())
    # A warning that Blender dropped while the scene was built stops the stage here, before the renders, not after them.
    halt.if_warned()
    arguments.output.mkdir(parents=True, exist_ok=True)
    for name in shown:
        stage.render(scene, cameras[name], arguments.output / f"{name}.png")
    if arguments.turntable:
        studio.turntable(scene, cameras["front"], lights, focus, arguments.turntable, arguments.output / "turntable")
    if arguments.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(arguments.output / "head_lookdev.blend"), compress=True)
    print("LOOKDEV", arguments.output)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    halt.if_warned()
