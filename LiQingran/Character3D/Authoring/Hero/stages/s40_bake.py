"""The textures of the hero's figure's skin and of her iris, baked, and the mesh they are baked for (``lib/bake.py``).

    PY -I -B LiQingran/Character3D/Authoring/Hero/tools/produce.py s40_bake

with Blender's own Python as PY. tools/produce.py runs the stage in Blender and puts its folder BUILD/s40_bake in place
whole (``lib/products.py``).

The figure (s13_hero_figure) is laid out in two texture sets (``skinatlas.layout``), and its skin is built as the
review's is (``head.figure_skin``): painted with the head as the figure holds it, and dressed in the skin's shaders in
their bake mode (``skin.worn``). It is baked on the CPU (``lib/baking.py``), each map of ``bake.MAPS`` into each set that
has it, with the material ``baking.material_for`` makes from each face's shader: the colour and the roughness as light;
the normal as light, in the frame the mesh is written with (``baking.bake_frame``, ``shading.emitted_normal``); and
the masks from materials of their own (``baking.mask_materials``), the curvature measured in numpy
(``bake.curvature``). The iris is baked on a square across the eye, and the pores' tile is drawn in numpy
(``micro.normal_map``). No reference image is read: every pixel comes from a shader or from numpy.

Everything is baked twice, each time in a scene built afresh, and the stage refuses unless the two give the same bytes
in every file (``bake.repeated``). It writes:

- ``<set>_<map>.png`` for each map of each set, and ``iris_base_color.png`` and ``micro_normal.png`` (``bake.FILES``);
- ``mesh.npz``: the mesh the textures are baked for (``bake.Mesh``): the figure as figure.npz holds it, laid out, the
  triangles Blender split its faces into for the bake, and the frame of the normal maps on them (``tangents.frame``);
- ``bake.json``: how to read the rest (``bake.description``, written by ``bake.write_description``).
"""
import atexit
import json
import os
import sys
import tempfile
import time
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

import numpy as np  # noqa: E402

from lib import bake, baking, eyes, figure, head, micro, products, shading, skinatlas, subject, texture  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import PARAMS, require  # noqa: E402

STAGE = "s40_bake"
STYLE = PARAMS / "styles" / "h.json"        # the face chosen at the fifth gate, which the figure was made with


def baked_files(made, vertices, offsets, sitter, found, rates):
    """Everything the stage makes but its document, by file name, as bytes, baked in a scene built afresh."""
    scene = stage.new_scene("Bake")
    stage.use_cycles(scene, "CPU", samples=bake.SAMPLES)
    destination = stage.collection("Bake")
    dressed = head.figure_skin(made, vertices, offsets, sitter, destination, found.uv, baking=True)
    obj = dressed.obj
    # The mesh, with the frame its normal maps are baked in, which, worked out in numpy, is the same to the bit every
    # time, as Blender's own is not; written, and so checked (``bake.write_mesh``), before anything is baked in it.
    files = {bake.FILES["mesh"]: bake.write_mesh(made, found, *baking.bake_frame(obj.data))}
    shading.float_attribute(obj.data, baking.CURVATURE, bake.curvature_mask(rates).astype(np.float32))
    scale = sitter.sizes["face"]
    masks = baking.mask_materials(scale)
    for map_ in bake.MAPS:
        began = time.monotonic()
        images = {texture_set: baking.bake_target(bake.file_name(texture_set, map_.name), size, bake.EMPTY[map_.holds])
                  for texture_set, size in map_.sizes.items()}
        baking.bake_sets(scene, obj, found, lambda slot: baking.material_for(map_, dressed.materials[slot], masks), images,
                         bake.MARGIN, bake.SAMPLES)
        for texture_set, image in images.items():
            files[bake.file_name(texture_set, map_.name)] = bake.encoded(map_, baking.baked(image))
        print("BAKED", map_.name, f"{time.monotonic() - began:.1f} s")
    # The iris on a square across the eye, in the eye's own frame, where its shader draws it (``eyes.iris_material``).
    iris = shading.emitted(eyes.iris_material(sitter.eye_spec), "Base Color")
    files[bake.FILES["iris"]] = bake.encoded(bake.IRIS, baking.bake_square(
        scene, "Iris", bake.iris_half_width(sitter.eye_spec.iris_diameter), iris, bake.IRIS_SIZE, destination, bake.MARGIN,
        bake.SAMPLES))
    files[bake.FILES["micro"]] = texture.png(texture.normals(micro.normal_map(scale)))
    return files


def main(arguments):
    making = products.Making(STAGE, arguments[arguments.index("--output") + 1])
    made, vertices, offsets = figure.read(products.load("s13_hero_figure")["figure.npz"])
    sitter = subject.Subject.styled(subject.Base.load(), STYLE)
    require(sitter.style.identity in {path.resolve() for path in making.product.reads},
            f"{STYLE} names the identity {sitter.style.identity}, which lib/paths.py does not declare that {STAGE} reads")
    found = skinatlas.layout(made)
    rates = bake.curvature(made.points, made.corners, made.starts)
    densities = [skinatlas.density(made.points, made.corners, made.starts, found.uv, found.texture_set == texture_set,
                                   bake.normal_size(texture_set)) for texture_set in range(len(skinatlas.SET_NAMES))]
    print("BAKE_LAYOUT", json.dumps({
        "tile_1002": bake.moved_islands(found), "pixels_per_mm_at_the_normal": [round(density / 1000.0, 3) for density in densities],
        "faces": {name: int((found.texture_set == index).sum()) for index, name in enumerate(skinatlas.SET_NAMES)}}))
    passes = []
    for _ in range(2):
        began = time.monotonic()
        passes.append(baked_files(made, vertices, offsets, sitter, found, rates))
        print("BAKE_PASS", f"{time.monotonic() - began:.1f} s")
    files = bake.repeated(*passes)
    print("BAKE_REPEATED", json.dumps({"files": len(files), "bytes": sum(len(data) for data in files.values())}))
    # A warning that was dropped while the textures were baked stops the stage here, before it writes them.
    halt.if_warned()
    for name, data in files.items():
        making.path(name).write_bytes(data)
    half = bake.iris_half_width(sitter.eye_spec.iris_diameter)
    bake.write_description(making.path(bake.FILES["document"]), found, densities, sitter.sizes["face"], half)
    making.finish()


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
    halt.if_warned()
