"""The heroine's skin weights (``lib/skinning.py``; plan, appendix B.5): her figure and her garments bound to her
skeleton.

    PY -I -B LiQingran/Character3D/Authoring/Hero/tools/produce.py s71_skin

with Blender's own Python as PY. tools/produce.py runs the stage in Blender and puts its folder BUILD/s71_skin in place
whole (``lib/products.py``).

The figure (s13_hero_figure) keeps on its body the body generator's own weights (s12_hero_body), each of the generator's
bones' given to the bone of the skeleton (s70_rig) that takes it (``skinning.generator_weights``) and made to mirror
across her midline (``skinning.symmetric``), and its head is carried by the head from the jaw up, and her neck below by
the neck bone between the body's weights and the head's (``skinning.figure_weights``). The garments (s60_outfit) move as
what they lie on, the layers from the skin out, the shirt and the robe reading only what they match and the sleeves
their arms so, and what hangs from her as the skeleton's chains laid on it (``skinning.garment_weights``). The stage
prints what it measured on the line ``HERO_SKIN`` and refuses weights that fail their checks (``skinning.checks``),
naming each.

``skin.npz`` holds them as ``skinning.arrays`` lays them out: the skeleton's names, s70_rig's, and for the figure and each
piece of the outfit each vertex's ``skinning.INFLUENCES`` bones, their places in that list, and their weights, the largest
first and summing to one.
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

from lib import figure, garments, products, skeleton, skinning  # noqa: E402
from lib.paths import require  # noqa: E402

STAGE = "s71_skin"


def per_mm(piece, influences, count):
    """How much the weights ``influences`` (``skinning.Influences``) of the garment ``piece`` (``garments.Piece``) change
    across each of its edges (``skinning.stiffness``), summed over the ``count`` bones, per millimetre."""
    edges, _ = skinning.stiffness(piece.points, piece.corners, piece.starts)
    return skinning.changes(piece.points, edges, influences.dense(count)) / 1000.0


def main(arguments):
    making = products.Making(STAGE, arguments[arguments.index("--output") + 1])
    with np.load(products.load("s12_hero_body")["body.npz"], allow_pickle=False) as pack:
        body = {name: pack[name] for name in pack.files}
    generated = skeleton.Generated.of({name: body[name] for name in ("bones", "parents", "rest", "tails", "floor")})
    made, _, _ = figure.read(products.load("s13_hero_figure")["figure.npz"])
    with np.load(products.load("s60_outfit")["outfit.npz"], allow_pickle=False) as pack:
        outfit = garments.Outfit.of({name: pack[name] for name in pack.files})
    with np.load(products.load("s70_rig")["rig.npz"], allow_pickle=False) as pack:
        rig = skeleton.Skeleton.read({name: pack[name] for name in pack.files})
    generator = skinning.generator_weights(generated, rig, body)
    dense = skinning.symmetric(body["points"], generator, rig)
    figured = skinning.figure_weights(made, dense, rig)
    parts = {"figure": figured.influences, **skinning.garment_weights(outfit, made, figured.influences, rig)}
    sizes = {"figure": len(made.points), **{name: len(outfit.pieces[name].points) for name in garments.PIECES}}
    refusals = skinning.checks(parts, sizes, len(rig.names))
    # How fast the weights change down her neck: across each edge with an end solved for, summed over the bones, per mm;
    # on how many of the vertices solved for the neck bone weighs most, and how much the head weighs on any of them below
    # the neck's joint.
    count = len(rig.names)
    edges, _ = skinning.stiffness(made.points, made.corners, made.starts)
    solved = edges[figured.solved[edges].any(axis=1)]
    weights = figured.influences.dense(count)
    rates = skinning.changes(made.points, solved, weights) / 1000.0
    neck = weights[figured.solved]
    below = made.points[figured.solved, 2] < rig.heads[rig.index("neck"), 2]
    # How fast the weights change across the edges of the garments matched to what they lie on, per mm.
    matched = {name: per_mm(outfit.pieces[name], parts[name], count)
               for name in skinning.MATCHED + tuple(f"sleeve_{side}" for side, _ in skeleton.SIDES)}
    # How much making the generator's weights mirror changed them, summed over the bones, at each of its vertices.
    mirrored = np.abs(dense - generator).sum(axis=1)
    numbers = {"bones": len(rig.names), "vertices": sizes,
               "symmetric": {"changed_over_0.001": int((mirrored > 1e-3).sum()), "most": round(float(mirrored.max()), 4)},
               # How many of each part's vertices weigh on one bone, on two, and so on.
               "influences": {name: np.bincount((part.weights > 0.0).sum(axis=1), minlength=skinning.INFLUENCES + 1)[1:].tolist()
                              for name, part in parts.items()},
               "neck": {"solved": int(figured.solved.sum()), "edges": len(solved),
                        "per_mm_p99": round(float(np.quantile(rates, 0.99)), 4), "per_mm_max": round(float(rates.max()), 4),
                        "neck_strongest": int((neck.argmax(axis=1) == rig.index("neck")).sum()),
                        "head_below_neck_joint": {"vertices": int((neck[below, rig.index("head")] > 0.0).sum()),
                                                  "most": round(float(neck[below, rig.index("head")].max(initial=0.0)), 4)}},
               "matched_per_mm": {name: {"p99": round(float(np.quantile(rate, 0.99)), 4), "max": round(float(rate.max()), 4)}
                                  for name, rate in matched.items()}}
    print("HERO_SKIN", json.dumps({**numbers, "refusals": refusals}, allow_nan=False))
    require(not refusals, f"The skin weights are refused: {'; '.join(refusals)}")
    halt.if_warned()
    np.savez_compressed(making.path("skin.npz"), **skinning.arrays(rig, parts))
    making.finish()


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
    halt.if_warned()
