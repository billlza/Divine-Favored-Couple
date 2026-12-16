"""Build the heroine's props and render each alone for review, in clay and shaded.

    Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s65_props.py -- --output .build/hero/s65_props

Every prop of ``lib/props.py`` is shown alone at life size: from the front, as the turnaround sheet's panel of props
draws it, from above and in front of its left, and close up on its finest work. Each picture is rendered twice, in one
matt grey to judge the form and with the prop's materials, into a folder of the prop's own:
``<output>/<prop>/<view>_<look>.png``. ``--props`` picks some of them.
"""
import argparse
import atexit
import os
import sys
import tempfile
from dataclasses import dataclass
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

from lib import ornaments, props, review, silverwork, views  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import BUILD, require  # noqa: E402
from lib.silverwork import Finish  # noqa: E402

# Every camera has a long lens, which draws a prop with little perspective, as the panel of props draws them.
LENS = 135.0
# Each picture leaves this share of what it frames free on either side.
MARGIN = 1.08
FRONT = (0.0, -1.0, 0.0)
ABOVE = (0.42, -0.82, 0.40)             # from above and in front of the prop's left (+X)


@dataclass(frozen=True)
class Close:
    """The close-up of a prop's finest work: the part of the prop between two shares of its size along one axis."""
    view: str
    axis: int
    low: float
    high: float


# The flute's tail with the eyelet and the tassel, the sword's hilt, the scabbard's throat, cord and locket, and the
# pendant's disc.
CLOSE = {"Flute": Close("tail", 0, 0.78, 1.0), "Sword": Close("hilt", 0, 0.70, 1.0), "Scabbard": Close("fittings", 0, 0.62, 1.0),
         "Pendant": Close("disc", 2, 0.42, 0.80)}
# Lights round the origin, where every prop lies, for props up to a metre long, as offsets in metres, watts and sizes: a
# large key above and in front of the props' left, a weaker fill low on their right, and a rim from behind and above that
# draws their upper edges.
LIGHTS = (("Key", (0.60, -1.20, 0.90), 60.0, 1.2), ("Fill", (-0.90, -1.00, -0.35), 18.0, 1.6), ("Rim", (-0.30, 1.10, 0.90), 35.0, 0.8))


def studio(scene, destination):
    """A pale grey backdrop, like the sheet the props are drawn on, which the silver and the lacquer reflect, and the
    ``LIGHTS``."""
    stage.world_color(scene, (0.60, 0.60, 0.59), strength=0.55)
    for name, offset, power, size in LIGHTS:
        stage.area_light(name, offset, (0.0, 0.0, 0.0), destination, power=power, size=size)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"


def box(where, close=None):
    """The corners of the box round the points ``where``, or round those of them in the part ``close`` frames."""
    low, high = where.min(axis=0), where.max(axis=0)
    if close is not None:
        size = high[close.axis] - low[close.axis]
        along = where[:, close.axis]
        where = where[(along >= low[close.axis] + close.low * size) & (along <= low[close.axis] + close.high * size)]
        require(len(where) > 0, f"The close-up {close.view} frames nothing")
        low, high = where.min(axis=0), where.max(axis=0)
    return low, high


def station(corners, direction, size):
    """Where a camera stands to frame the box ``corners`` from ``direction`` (towards the camera), the point it looks at,
    and the picture's width and height in pixels, its longer side ``size``. The picture takes the box's shape as the
    camera sees it, but no narrower than half its height and no wider than four times."""
    low, high = corners
    target = 0.5 * (low + high)
    direction = np.asarray(direction, dtype=np.float64) / np.linalg.norm(direction)
    right, up, forward = views.axes(target + direction, target)
    offsets = np.array([[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]) - target
    across, upward = MARGIN * np.abs(offsets @ right).max(), MARGIN * np.abs(offsets @ up).max()
    nearest = float((offsets @ -forward).max())
    shape = min(max(across / upward, 0.5), 4.0)
    width, height = (size, round(size / shape)) if shape >= 1.0 else (round(size * shape), size)
    # How far the picture reaches up and across, per metre in front of the lens.
    reach_up = 0.5 * views.SENSOR / LENS
    reach_across = reach_up * width / height
    distance = nearest + max(upward / reach_up, across / reach_across)
    return target + distance * direction, target, (width, height)


def build(made, materials, clay, destination):
    """Every prop's objects, shaded and in clay, each set in a collection of its own under ``destination``. Returns
    ``{(prop, look): collection}``."""
    collections = {}
    for name, prop in made.items():
        for look, worn, suffix in (("shaded", materials, ""), ("clay", dict.fromkeys(materials, clay), "_Clay")):
            pieces = {f"{piece}{suffix}": value for piece, value in prop.pieces.items()}
            collection = stage.collection(f"{name}_{look}", destination)
            ornaments.objects(pieces, collection, worn)
            # Each object kept the name it was made under: Blender renamed none to keep names unique.
            require(sorted(obj.name for obj in collection.objects) == sorted(pieces),
                    f"The objects of {name} in {look} are not those made: {sorted(obj.name for obj in collection.objects)}")
            collections[name, look] = collection
    return collections


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=review.folder, default=BUILD / "s65_props")
    parser.add_argument("--props", help="the props to show, their names separated by commas; every prop if not given")
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--size", type=int, default=1600, help="the longer side of every picture, in pixels")
    arguments = parser.parse_args(argv)
    made = props.made()
    require(set(CLOSE) == set(made), f"The close-ups are of {', '.join(CLOSE)}, but the props are {', '.join(made)}")
    shown = review.chosen(arguments.props, list(made))
    require(arguments.size >= 200, "Pictures need at least 200 pixels on their longer side")
    require(arguments.samples >= 1, "Every picture needs at least one sample")

    scene = stage.new_scene("Props")
    stage.use_cycles(scene, "METAL", samples=arguments.samples, width=arguments.size, height=arguments.size)
    lights, cameras, geometry = stage.collection("Studio"), stage.collection("Cameras"), stage.collection("Props")
    studio(scene, lights)
    materials = ornaments.materials(list(Finish), 1.0)
    clay = stage.principled("Clay", (0.55, 0.55, 0.55), roughness=0.6)
    collections = build({name: made[name] for name in shown}, materials, clay, geometry)
    shots = {}
    for name in shown:
        pieces = made[name].pieces
        where = silverwork.points(pieces)
        close = CLOSE[name]
        for view, direction, corners in (("front", FRONT, box(where)), ("above", ABOVE, box(where)),
                                         (close.view, ABOVE, box(where, close))):
            position, target, resolution = station(corners, direction, arguments.size)
            camera = stage.camera(f"{name}_{view}", tuple(position), tuple(target), cameras, lens=LENS)
            shots[name, view] = (camera, resolution)
        print(f"PROP {name}: {props.faces(pieces)} faces")
    # A warning that Blender dropped while the scene was built stops the stage here, before the renders, not after them.
    halt.if_warned()
    arguments.output.mkdir(parents=True, exist_ok=True)
    # Pictures an earlier run left in the folder of a prop shown now, of views since renamed or dropped, are removed
    # first, or they would be reviewed as this run's; nothing is removed if one of those folders, or a picture in one, is
    # not what the stage leaves (``lib/review.py``).
    review.clear(arguments.output, [name.lower() for name in shown])
    for (name, view), (camera, (width, height)) in shots.items():
        scene.render.resolution_x, scene.render.resolution_y = width, height
        for look in ("clay", "shaded"):
            for key, collection in collections.items():
                collection.hide_render = key != (name, look)
            stage.render(scene, camera, arguments.output / name.lower() / f"{view}_{look}.png")
    print("PROPS", arguments.output)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    halt.if_warned()
