"""The heroine's garments on her figure (``lib/garments.py``), the sleeves settled by Blender's cloth.

    PY -I -B LiQingran/Character3D/Authoring/Hero/tools/produce.py s60_outfit

with Blender's own Python as PY. tools/produce.py runs the stage in Blender on the number of threads lib/paths.py fixes
for it, as the cloth gives the same bits run after run only on the same number, and puts its folder BUILD/s60_outfit in
place whole (``lib/products.py``).

Every garment but the sleeves is made in plain numpy on the figure of s13_hero_figure and the skeleton of s12_hero_body
(``garments.dress``), as drawn and, the layers, as fitted. Each sleeve is lofted from its armhole to its opening, its
cap laid over the shoulder and the upper arm and the whole clear of the layers as fitted, and settled here by Blender's
cloth for ``FRAMES`` frames, pinned at the root and over the cap as the lofted sleeve's weights say, against the figure
and the garments it hangs by as fitted; the cloth runs twice, each time in a scene of its own, and the stage refuses the
outfit if the two runs differ in a single bit. Then it measures the outfit (``garments.checks``), prints what it
measured on the line ``HERO_OUTFIT`` and refuses the outfit for every check that failed, naming what failed and by how
much.

``outfit.npz`` holds the outfit as ``garments.Outfit.arrays`` lays it out, in the head's frame (metres, -y ahead, +z up,
+x her left): each piece's points, faces, UVs and materials, the sleeves' pin weights and lofted points, the pendant's
socket, and the outlines of the body and of the cloth that the hair is grown on (``clothed.fields``).
"""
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
# What the stage prints reaches its log a line at a time, ahead of any error that follows it, as tools/produce.py reads
# the log for reports.
sys.stdout.reconfigure(line_buffering=True)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from lib import dress, figure, garments, products, scene  # noqa: E402
from lib.paths import PRODUCTS, require  # noqa: E402

STAGE = "s60_outfit"
FRAMES = 80                 # frames the cloth runs, at Blender's 24 a second (journal 83: 40 to 80)
PIN_GROUP = "pin"
# The garments a sleeve hangs against besides the figure, as fitted (``garments.FITTED``), whatever grid they are drawn
# at; the shirt and the skirt lie under them.
COLLIDERS = ("robe", "band", "ribbon", "sheer", "bow", "tails")
# The cloth: a light linen that falls in folds rather than standing, its settings those that settled the lofted sleeves
# without tearing or jitter (journal, s60_outfit). Bent at 1, the sleeves' walls buckled along their length into rows
# of small wrinkles, a line of them down the back of each sleeve; at 5, between Blender's presets for cotton (0.5) and
# denim (10), they fall in broader folds, and at 15 the cloth still moved 4.3 mm in its last frame.
QUALITY = 10
MASS = 0.3                  # kg at each point
STIFFNESS = {"tension_stiffness": 15.0, "compression_stiffness": 15.0, "shear_stiffness": 5.0, "bending_stiffness": 5.0}
DAMPING = {"tension_damping": 5.0, "compression_damping": 5.0, "shear_damping": 5.0, "bending_damping": 0.5, "air_damping": 3.0}
COLLISION_QUALITY = 4
DISTANCE = 0.003            # the cloth keeps this far off what it hangs against, and half as far off itself
FRICTION = 5.0
THICKNESS = 0.002           # what it hangs against stands this much thicker outward
OBSTACLE_FRICTION = 5.0


def pinned(obj, pins):
    """Gives ``obj`` the vertex group ``PIN_GROUP`` with the weights ``pins``, the points weighed nothing left out."""
    group = obj.vertex_groups.new(name=PIN_GROUP)
    for weight in np.unique(pins[pins > 0.0]):
        group.add(np.flatnonzero(pins == weight).tolist(), float(weight), "REPLACE")


def settle(shape, dressed):
    """One run of the cloth on a scene of its own, round the figure ``shape``, from the sleeves as lofted: by sleeve name,
    its points at the last frame and at the one before, as Blender holds them (float32)."""
    made = scene.new_scene(STAGE)
    render = made.render
    require(render.threads_mode == "FIXED" and render.threads == PRODUCTS[STAGE].threads,
            f"Blender runs the cloth on {render.threads} threads ({render.threads_mode}), not the {PRODUCTS[STAGE].threads} "
            "fixed that lib/paths.py names for it, on which alone it gives the same bits")
    made.frame_start, made.frame_end = 1, FRAMES
    obstacles = scene.collection("Obstacles")
    hanging = scene.collection("Sleeves")
    things = [scene.mesh_object("figure", shape.points, shape.corners, shape.starts[:-1], obstacles)]
    things += [dress.piece_object(dressed.fitted[name], obstacles) for name in COLLIDERS]
    for thing in things:
        thing.modifiers.new("Collision", "COLLISION")
        thing.collision.thickness_outer = THICKNESS
        thing.collision.cloth_friction = OBSTACLE_FRICTION
    sleeves = {}
    for lofted in dressed.sleeves.values():
        obj = dress.piece_object(lofted.piece, hanging)
        pinned(obj, lofted.pins)
        cloth = obj.modifiers.new("Cloth", "CLOTH")
        settings = cloth.settings
        settings.quality, settings.mass = QUALITY, MASS
        for name, value in {**STIFFNESS, **DAMPING}.items():
            setattr(settings, name, value)
        settings.vertex_group_mass = PIN_GROUP
        collision = cloth.collision_settings
        collision.collision_quality, collision.distance_min, collision.friction = COLLISION_QUALITY, DISTANCE, FRICTION
        collision.use_self_collision, collision.self_distance_min = True, 0.5 * DISTANCE
        collision.collection = obstacles
        cloth.point_cache.frame_start, cloth.point_cache.frame_end = 1, FRAMES
        sleeves[lofted.piece.name] = obj
    kept = {name: [] for name in sleeves}
    for frame in range(1, FRAMES + 1):
        made.frame_set(frame)
        if frame >= FRAMES - 1:
            graph = bpy.context.evaluated_depsgraph_get()
            for name, obj in sleeves.items():
                vertices = obj.evaluated_get(graph).data.vertices
                points = np.empty(3 * len(vertices), dtype=np.float32)
                vertices.foreach_get("co", points)
                kept[name].append(points.reshape(-1, 3))
    return {name: (frames[1], frames[0]) for name, frames in kept.items()}


def main(arguments):
    making = products.Making(STAGE, arguments[arguments.index("--output") + 1])
    with np.load(products.load("s12_hero_body")["body.npz"], allow_pickle=False) as pack:
        skeleton = {name: pack[name] for name in ("points", "bones", "parents", "rest", "weight_vertices", "weight_bones",
                                                  "weight_values", "floor")}
    shape, _, _ = figure.read(products.load("s13_hero_figure")["figure.npz"])
    body = garments.Body.of(vars(shape), skeleton)
    dressed = garments.dress(body)
    first, second = settle(shape, dressed), settle(shape, dressed)
    runs = {name: garments.Runs(first=first[name][0], second=second[name][0], before=first[name][1]) for name in first}
    outfit = garments.finished(dressed, {name: made.first.astype(np.float64) for name, made in runs.items()})
    numbers, refusals = garments.checks(outfit, dressed.measured, body, dressed.frame, runs)
    print("HERO_OUTFIT", json.dumps({**numbers, "refusals": refusals}, allow_nan=False))
    require(not refusals, f"The outfit is refused: {'; '.join(refusals)}")
    # A warning that was dropped while the outfit was made stops the stage here, before it writes the outfit.
    halt.if_warned()
    np.savez_compressed(making.path("outfit.npz"), **outfit.arrays())
    making.finish()


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
    halt.if_warned()
