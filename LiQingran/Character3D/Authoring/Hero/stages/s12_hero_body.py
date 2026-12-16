"""The hero's body: the generator's body that head H is set on, as tall as she is, in the rest pose she is built in.

    PY -I -B LiQingran/Character3D/Authoring/Hero/tools/produce.py s12_hero_body

with Blender's own Python as PY. tools/produce.py runs the stage in Blender, from the body generator's isolated profile,
and puts its folder BUILD/s12_hero_body in place whole (``lib/products.py``).

The body is the generator's (MPFB 2.0.17) at the macros chosen for her (journal, 2026-11-22, section 83), its height
macro found by bisection. Each height tried makes a body, fits the generator's standard skeleton to it and lowers the
arms to the rest pose (ARM_DROP), sets the head on its neck (``neck.fit``) and measures the figure from the top of the
head's skin to the soles, until that is STATURE within WITHIN. Every body tried is made to the end so, so that the one
kept was measured as it is; it is made once more at the height found, and must measure the same.

``body.npz`` holds, in the head's frame (metres, the face looking down -y, z up: the frame ``Subject.posed`` puts the
head in, where the later stages build, and from which only the export moves the figure to stand on the floor):

- ``points``: the body's vertices, all of them and by the generator's own indices, its head and neck too, which
  ``neck.cut`` takes away where the head is joined;
- ``quads`` and ``uv``: the body's quads and the UV of each corner;
- ``bones``, ``parents``, ``rest`` and ``tails``: the skeleton at rest, each bone after its parent;
- ``weight_vertices``, ``weight_bones`` and ``weight_values``: the generator's weights for the bones, every one above zero;
- ``macros`` (JSON), ``height``, ``shift`` (what moves the head from its frame onto the generator's body, which is
  here moved back by it), ``stature``, ``floor`` (how high the soles are), ``fit_rms``, ``fit_worst``, ``fit_steps``
  and ``arm_drop``.
"""
import atexit
import json
import math
import os
import sys
import tempfile
from dataclasses import dataclass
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
# the environment. One that Blender raises in its own code and drops stops the stage at ``halt.if_warned`` instead;
# lib/halt.py says what is caught and what is not.
halt.on_warnings()
# What the stage prints reaches its log a line at a time, ahead of any error that follows it, as tools/produce.py reads
# the log for reports.
sys.stdout.reconfigure(line_buffering=True)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from lib import mpfb, neck, products, subject  # noqa: E402
from lib.paths import PARAMS, require  # noqa: E402

STAGE = "s12_hero_body"
STYLE = PARAMS / "styles" / "h.json"        # the face chosen at the fifth gate (journal, 2026-11-22, section 82)
ASIAN = {"african": 0.0, "asian": 1.0, "caucasian": 0.0}
# The generator's macros for her, all but the height (journal, 2026-11-22, section 83): a young adult woman of East Asian
# build, slim, and with the longest legs for her height the generator makes.
MACROS = dict(gender=0.0, age=0.5, race=ASIAN, muscle=0.5, weight=0.4, proportions=1.0, cupsize=0.5, firmness=0.5)
# How tall she stands, from the top of the head's skin to the soles, in metres: within the plan's 1.66 to 1.68 m
# (appendix B.1, journal section 83).
STATURE = 1.665
WITHIN = 0.0005
# The height macro is sought in the upper half of the generator's range: she is taller than its average woman.
HEIGHTS = (0.5, 1.0)
BISECTIONS = 30
# How far the upper arms hang out from straight down at rest, seen from the front. The three-view's arms hang about 16
# degrees out, shoulder to hand, and the generator's upper arms 42.8; the rest pose holds them at 20, so that the hands
# and the wide sleeves built about the arms keep clear of the hips and the skirt (journal, 2026-11-22, section 84).
ARM_DROP = math.radians(20.0)


@dataclass(frozen=True)
class Made:
    """A body made at one height macro, in the rest pose, with the head set on it."""
    human: object
    armature: object
    points: np.ndarray        # the body's vertices, in the generator's frame
    quads: np.ndarray
    uv: np.ndarray
    placement: neck.Placement
    stature: float


def make(height, head, loop, fitted):
    """The body at the height macro ``height``: made, fitted with the skeleton, its arms lowered, and the head
    ``head``, whose open edge is ``loop``, set on it by the vertices ``fitted``."""
    human = mpfb.create_human(mpfb.macro(height=height, **MACROS))
    armature = mpfb.add_skeleton(human)
    mpfb.lower_arms(armature, ARM_DROP)
    body = mpfb.group_members(human)["body"]
    require(np.array_equal(body, np.arange(len(body))), "The generator's body is not its first vertices")
    points = mpfb.world_points(human)[:len(body)]
    quads, uv = mpfb.quads(human, len(body))
    cut = neck.cut(quads, points)
    placement = neck.fit(head, loop, fitted, points, neck.band(cut, quads, points), cut.ring)
    return Made(human=human, armature=armature, points=points, quads=quads, uv=uv, placement=placement,
                stature=neck.stature(head, placement, points))


def solve(head, loop, fitted):
    """The height macro at which the figure stands STATURE within WITHIN, and each height tried with its stature."""
    tried = []

    def stature(height):
        made = make(height, head, loop, fitted)
        mpfb.remove(made.human, made.armature)
        tried.append((height, made.stature))
        return made.stature

    low, high = HEIGHTS
    shortest, tallest = stature(low), stature(high)
    require(shortest < STATURE < tallest,
            f"The figure stands {shortest:.4f} to {tallest:.4f} m over the height macros {low} to {high}, which do not reach {STATURE} m")
    for _ in range(BISECTIONS):
        middle = 0.5 * (low + high)
        found = stature(middle)
        if abs(found - STATURE) < WITHIN:
            return middle, tried
        low, high = (middle, high) if found < STATURE else (low, middle)
    raise RuntimeError(f"The figure is not within {1000 * WITHIN} mm of {STATURE} m after {BISECTIONS} halvings of the height macro")


def main(arguments):
    require(bpy.app.background and not bpy.data.filepath, "Run in a fresh background process")
    making = products.Making(STAGE, arguments[arguments.index("--output") + 1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mpfb.enable()
    base = subject.Base.load()
    sitter = subject.Subject.styled(base, STYLE)
    require(sitter.style.identity in {path.resolve() for path in making.product.reads},
            f"{STYLE} names the identity {sitter.style.identity}, which lib/paths.py does not declare that {STAGE} reads")
    head, _ = sitter.posed()
    loop = neck.skin_loop(base.model)
    fitted = np.concatenate(neck.rings_above(base.model, loop))
    height, tried = solve(head, loop, fitted)
    made = make(height, head, loop, fitted)
    require(made.stature == tried[-1][1], f"The generator made another body at the height macro {height} the second time")
    shift = made.placement.shift
    bones, parents, rest, tails = mpfb.skeleton(made.armature)
    rest[:, :3, 3] -= shift
    vertices, chosen, values = mpfb.weights(made.human, bones, len(made.points))
    points = made.points - shift
    macros = mpfb.macro(height=height, **MACROS)
    print("HERO_BODY", json.dumps({
        "height": height, "stature_mm": round(1000 * made.stature, 3), "shift_mm": [round(1000 * value, 3) for value in shift],
        "fit_rms_mm": round(1000 * made.placement.rms, 3), "fit_worst_mm": round(1000 * made.placement.worst, 3),
        "fit_steps": made.placement.steps, "heights_tried": len(tried), "vertices": len(points), "quads": len(made.quads),
        "bones": len(bones), "weights": len(values)}))
    # A warning that Blender dropped while the body was made stops the stage here, before it writes the body.
    halt.if_warned()
    np.savez_compressed(
        making.path("body.npz"),
        points=points, quads=made.quads.astype(np.int32), uv=made.uv,
        bones=np.array(bones), parents=parents, rest=rest, tails=tails - shift,
        weight_vertices=vertices, weight_bones=chosen, weight_values=values,
        macros=np.array(json.dumps(macros, sort_keys=True)), height=np.float64(height), shift=shift,
        stature=np.float64(made.stature), floor=np.float64(points[:, 2].min()), fit_rms=np.float64(made.placement.rms),
        fit_worst=np.float64(made.placement.worst), fit_steps=np.int32(made.placement.steps), arm_drop=np.float64(ARM_DROP),
    )
    making.finish()


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
    halt.if_warned()
