"""Sample the CC0 body generator into plain arrays.

    env BLENDER_USER_CONFIG=... BLENDER_USER_SCRIPTS=... BLENDER_USER_DATAFILES=... BLENDER_USER_EXTENSIONS=... \
        Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s11_body_base.py

This is the only stage that runs the generator. It writes
``.build/hero/mpfb/variants.npz``: the construction topology, the vertex groups
later stages need, and the vertex positions of a small set of labelled bodies.
The labelled bodies give the identity solve its starting point and its
"female", "East Asian" and "young adult" directions; the hero body itself is
one of them.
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
# the environment. One that Blender raises in its own code and drops stops the stage at ``halt.if_warned`` instead;
# lib/halt.py says what is caught and what is not.
halt.on_warnings()

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from lib import mpfb  # noqa: E402
from lib.paths import GENERATOR_BODIES as OUTPUT, require  # noqa: E402

THIRDS = {"african": 1 / 3, "asian": 1 / 3, "caucasian": 1 / 3}
ASIAN = {"african": 0.0, "asian": 1.0, "caucasian": 0.0}
CAUCASIAN = {"african": 0.0, "asian": 0.0, "caucasian": 1.0}
AFRICAN = {"african": 1.0, "asian": 0.0, "caucasian": 0.0}
# Age 0.5 is the generator's 25-year-old adult. The character is an adult of 19;
# her body uses adult proportions, so nothing below 0.5 is used for the hero.
VARIANTS = {
    "average": mpfb.macro(0.5, 0.5, THIRDS),
    "female_asian": mpfb.macro(0.0, 0.5, ASIAN),
    "male_asian": mpfb.macro(1.0, 0.5, ASIAN),
    "female_caucasian": mpfb.macro(0.0, 0.5, CAUCASIAN),
    "female_african": mpfb.macro(0.0, 0.5, AFRICAN),
    "female_asian_older": mpfb.macro(0.0, 0.75, ASIAN),
    "female_asian_slim": mpfb.macro(0.0, 0.5, ASIAN, weight=0.3),
    "female_asian_heavy": mpfb.macro(0.0, 0.5, ASIAN, weight=0.7),
    "female_asian_lean": mpfb.macro(0.0, 0.5, ASIAN, muscle=0.3, weight=0.4),
}
GROUPS = ("body", "ears", "lips", "scalp", "helper-l-eye", "helper-r-eye", "helper-hair")


def main():
    require(bpy.app.background and not bpy.data.filepath, "Run in a fresh background process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mpfb.enable()
    arrays, topology, groups = {}, None, None
    for name, description in VARIANTS.items():
        human = mpfb.create_human(description)
        points = mpfb.world_points(human)
        require(bool(np.isfinite(points).all()), f"Variant {name} has non-finite vertices")
        if topology is None:
            corners = np.empty(len(human.data.loops), dtype=np.int32)
            human.data.loops.foreach_get("vertex_index", corners)
            starts = np.empty(len(human.data.polygons), dtype=np.int32)
            human.data.polygons.foreach_get("loop_start", starts)
            topology = (corners, starts)
            groups = mpfb.group_members(human)
            require(all(group in groups for group in GROUPS), "Expected vertex groups are missing")
        require(len(points) == len(groups["body"]) + len(groups["HelperGeometry"]) + len(groups["JointCubes"]),
                f"Variant {name} changed the construction mesh")
        arrays[f"points_{name}"] = points.astype(np.float32)
        bpy.data.objects.remove(human, do_unlink=True)
    joints = sorted(name for name in groups if name.startswith("joint-"))
    # A warning that Blender dropped while the bodies were made stops the stage here, before it writes them.
    halt.if_warned()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        OUTPUT,
        poly_verts=topology[0], poly_starts=topology[1],
        variant_names=np.array(list(VARIANTS)),
        variant_macros=np.array(json.dumps(VARIANTS)),
        joint_names=np.array(joints),
        **{f"group_{name}": groups[name] for name in GROUPS},
        **{f"group_{name}": groups[name] for name in joints},
        **arrays,
    )
    statures = {name: float(arrays[f"points_{name}"][groups["body"], 2].max()) for name in VARIANTS}
    print("BODY_BASE", json.dumps({"variants": len(VARIANTS), "stature_m": statures}))


if __name__ == "__main__":
    main()
    halt.if_warned()
