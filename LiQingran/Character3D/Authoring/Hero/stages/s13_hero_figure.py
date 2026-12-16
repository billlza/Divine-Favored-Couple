"""The hero's figure: head H joined to her body at the neck in one surface (``lib/figure.py``).

    PY -I -B LiQingran/Character3D/Authoring/Hero/tools/produce.py s13_hero_figure

with Blender's own Python as PY. tools/produce.py runs the stage in Blender and puts its folder BUILD/s13_hero_figure in
place whole (``lib/products.py``); the stage itself uses nothing of Blender's.

The body is the one s12_hero_body made for head H, and the head is set on it as there. The stage lays the head's last
rings onto the generator's neck (``figure.blend``), bridges the head's open edge to the body's (``figure.bridge``) and
makes the head's skin, the bridge and the body one surface (``figure.assemble``), which must be closed and turned one way.

``figure.npz`` (``figure.write``, read back by ``figure.read``) holds, in the head's frame (``s12_hero_body``):

- ``points``, ``corners``, ``starts``, ``uv`` and ``material``: the figure, face by face (``figure.Figure``);
- ``head_vertex`` and ``body_vertex``: the head base's or the generator's vertex each vertex of the figure is, or -1;
- ``loop`` and ``interior``: the figure's vertices of the head's open edge and of the bridge's interior ring, both in the
  loop's order. An expression of the head moves the interior ring ``figure.INTERIOR`` times as far as the loop, which
  keeps the ring where it lies between the loop and the body's edge, which no expression moves;
- ``blend_vertices`` and ``blend_offsets``: the head base's vertices the blend moves, and by how much, which a head
  shaped by an expression is moved by too;
- ``bridge_smallest`` (degrees) and ``bridge_gap`` (metres): the smallest angle of the bridge's triangles, and how near
  the loop comes to the body's edge.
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

import numpy as np  # noqa: E402

from lib import figure, ict, neck, products, subject  # noqa: E402
from lib.paths import PARAMS, require  # noqa: E402

STAGE = "s13_hero_figure"
STYLE = PARAMS / "styles" / "h.json"        # the face chosen at the fifth gate, as s12_hero_body's


def main(arguments):
    making = products.Making(STAGE, arguments[arguments.index("--output") + 1])
    files = products.load("s12_hero_body")
    with np.load(files["body.npz"], allow_pickle=False) as pack:
        points, quads, uv = pack["points"], pack["quads"].astype(np.int64), pack["uv"]
    base = subject.Base.load()
    sitter = subject.Subject.styled(base, STYLE)
    require(sitter.style.identity in {path.resolve() for path in making.product.reads},
            f"{STYLE} names the identity {sitter.style.identity}, which lib/paths.py does not declare that {STAGE} reads")
    head, _ = sitter.posed()
    loop = neck.skin_loop(base.model)
    rings = neck.rings_above(base.model, loop)
    cut = neck.cut(quads, points)
    strip = figure.Strip.of(quads, uv, points, cut)
    moved = figure.blend(head, rings, ict.skin_triangles(base.model), strip)
    joined = figure.bridge(moved[loop], strip)
    made = figure.assemble(base.model, moved, loop, cut, quads, uv, points, joined)
    band = np.concatenate(rings)
    offsets = moved[band] - head[band]
    print("HERO_FIGURE", json.dumps({
        "vertices": len(made.points), "faces": len(made.starts) - 1, "head_faces": int((made.material == figure.HEAD).sum()),
        "bridge_faces": len(joined.starts) - 1, "bridge_smallest_degrees": round(joined.smallest, 3),
        "bridge_gap_mm": round(1000 * joined.gap, 3),
        "blend_mm_by_ring": [round(1000 * float(np.linalg.norm(moved[ring] - head[ring], axis=1).max()), 3) for ring in rings]}))
    # A warning that was dropped while the figure was made stops the stage here, before it writes the figure.
    halt.if_warned()
    figure.write(making.path("figure.npz"), made, band, offsets, joined)
    making.finish()


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
    halt.if_warned()
