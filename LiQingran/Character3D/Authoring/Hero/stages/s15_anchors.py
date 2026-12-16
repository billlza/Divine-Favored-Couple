"""Express the labelled generator heads as head-base coefficients.

    Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s15_anchors.py [-- --renders]

The head base is registered once to the generator's average head. That gives a
fixed correspondence (a point on the generator surface for every head-base skin
vertex), through which each labelled head becomes a coefficient vector. The arithmetic is in
``lib/correspondence.py``; this stage supplies Blender's closest-point search and writes
``.build/hero/s15_anchors/anchors.npz`` and ``anchors.json``, each replaced whole.

A labelled head that repeats an earlier one gets no anchor of its own; ``anchors.json`` names it under ``repeated``.
The anchor every identity starts from (``identity.BASE_ANCHOR``) must be one of those kept. For every anchor the
stage also stores the turn that lays the base's face on that head's face (``face_rotation_<name>``); a test holds
the level of the head in ``lib/posture.py`` to the start anchor's. ``--renders`` renders the fit of two anchors
into ``renders/``, which every run clears first.
"""
import argparse
import atexit
import io
import math
import os
import shutil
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

import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from lib import correspondence, document, fit, head, ict, identity, posture  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import GENERATOR_BODIES as VARIANTS, ICT_PACK, require  # noqa: E402

OUTPUT = identity.ANCHORS.parent
RENDERS = OUTPUT / "renders"    # made with --renders; removed whenever the anchors are written, so none outlive them
SKIN_STOP = ict.REGIONS["head_neck"][1]
NECK_CUT = -0.105          # head-base vertices below this height (metres) are the bust, not fitted


class Surface:
    """Closest points on a triangle surface, for ``correspondence.register``."""

    def __init__(self, points, triangles):
        self.points, self.triangles = points, triangles
        self.tree = BVHTree.FromPolygons([Vector(p) for p in points], [tuple(int(i) for i in t) for t in triangles], all_triangles=True)

    def closest(self, queries):
        locations = np.empty((len(queries), 3))
        normals = np.empty((len(queries), 3))
        indices = np.empty(len(queries), dtype=np.int64)
        for row, query in enumerate(queries):
            location, normal, index, _ = self.tree.find_nearest(Vector(query))
            require(location is not None, "Closest-point query found nothing")
            locations[row], normals[row], indices[row] = location, normal, index
        return locations, normals, indices


def render_comparison(model, basis, anchors, transforms, generator, output):
    scene = stage.new_scene("Anchors")
    stage.use_cycles(scene, "METAL", samples=48, width=420, height=540)
    stage.world_color(scene, (0.05, 0.05, 0.055))
    geometry, studio = stage.collection("Geometry"), stage.collection("Studio")
    focus = (0.0, -0.045, 0.0)
    parts = head.build(model, model.neutral, geometry)
    clay = stage.principled("Clay", (0.56, 0.54, 0.52), roughness=0.62)
    dark = stage.principled("ClayDark", (0.10, 0.09, 0.09), roughness=0.45)
    for name, (obj, _) in parts.items():
        stage.assign(obj, dark if name in ("Lashes", "Iris_L", "Iris_R") else clay)
        obj.hide_render = name in ("Lacrimal", "EyeBlend", "EyeOcclusion")
    stage.area_light("Key", (-0.55, -0.80, 0.55), focus, studio, power=16, size=0.7)
    stage.area_light("Fill", (0.80, -0.45, 0.10), focus, studio, power=3.5, size=1.0)
    stage.area_light("Rim", (0.25, 0.75, 0.45), focus, studio, power=10, size=0.5)
    views = {
        "front": stage.camera("front", (0.0, -1.0, 0.0), focus, studio),
        "three_quarter": stage.camera("three_quarter", (0.62, -0.78, 0.02), focus, studio),
        "side": stage.camera("side", (1.0, 0.0, 0.0), focus, studio),
    }
    for name, coefficients in anchors.items():
        head.pose(parts, model.neutral + np.tensordot(coefficients, basis, axes=1))
        for label, view in views.items():
            stage.render(scene, view, output / f"{name}_fit_{label}.png")
    for obj, _ in parts.values():
        obj.hide_render = True
    points, triangles = generator
    reference = None
    for name in anchors:
        scale, rotation, translation = transforms[name]
        local = (points[name] - translation) @ rotation / scale
        if reference is None:
            reference = stage.mesh_object("Generator", local, triangles.ravel(), np.arange(0, triangles.size, 3), geometry)
            stage.assign(reference, clay)
        else:
            stage.set_points(reference, local)
        for label, view in views.items():
            stage.render(scene, view, output / f"{name}_source_{label}.png")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renders", action="store_true")
    arguments = parser.parse_args(argv)
    model = ict.IctModel.load(ICT_PACK)
    require(VARIANTS.is_file(), f"{VARIANTS} is missing. Run stages/s11_body_base.py first.")
    with np.load(VARIANTS, allow_pickle=False) as pack:
        names = [str(name) for name in pack["variant_names"]]
        groups = {key[len("group_"):]: pack[key] for key in pack.files if key.startswith("group_")}
        variants = {name: pack[f"points_{name}"].astype(np.float64) for name in names}
        loop_vertices, loop_starts = pack["poly_verts"], pack["poly_starts"]

    pairs = fit.mirror_pairs(model.neutral, ict.mirrored_parts(), SKIN_STOP)
    basis, kept = fit.symmetric_basis(model.identity, pairs)

    selection = np.nonzero(model.neutral[:SKIN_STOP, 2] > NECK_CUT)[0]
    weights = np.where(selection < correspondence.NARROW_FACE_STOP, 1.0,
                       np.where(selection < ict.REGIONS["face"][1], 0.6, 0.35))

    average = variants["average"]
    triangles = correspondence.generator_head(average, groups, loop_vertices, loop_starts)
    fitted = correspondence.register(
        model.neutral, basis, selection, weights, ict.skin_triangles(model), Surface(average, triangles).closest,
        correspondence.head_base_landmarks(model.neutral), correspondence.generator_landmarks(average, groups))
    corners = triangles[fitted.faces]
    weights3 = fit.barycentric(fitted.locations, average[corners[:, 0]], average[corners[:, 1]], average[corners[:, 2]])

    def membership(group):
        member = np.zeros(len(average))
        member[groups[group]] = 1.0
        return correspondence.membership(member, corners, weights3, fitted.valid)

    targets = {name: (variants[name][corners] * weights3[:, :, None]).sum(axis=1) for name in names}
    names, repeated = correspondence.distinct_heads(targets, fitted.valid, identity.BASE_ANCHOR)
    anchors, faces = {}, {}
    report = {"registration_rms_mm": fitted.history[-1], "registration_valid": float(fitted.valid.mean()),
              "modes_kept": int(len(kept)), "modes_dropped": sorted(set(range(ict.IDENTITY_COUNT)) - set(kept.tolist())),
              "repeated": repeated, "variants": {}}
    for name in names:
        anchors[name] = correspondence.transfer(
            model.neutral, basis, selection, weights, fitted.valid, targets[name], fitted.coefficients, name)
        faces[name] = correspondence.face_similarity(model.neutral, selection, fitted.valid, targets[name])
        report["variants"][name] = {
            "rms_mm": anchors[name].rms_mm,
            "rounds": anchors[name].rounds,
            "scale": anchors[name].transform[0],
            "pitch_deg": math.degrees(posture.pitch_of(anchors[name].transform[1])),
            "face_pitch_deg": math.degrees(posture.pitch_of(faces[name][1])),
            "norm": float(np.linalg.norm(anchors[name].coefficients)),
            "largest": float(np.abs(anchors[name].coefficients).max()),
        }
    # A warning that Blender dropped on the way here stops the stage before it replaces the anchors.
    halt.if_warned()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if RENDERS.exists():
        shutil.rmtree(RENDERS)
    packed = io.BytesIO()
    np.savez_compressed(
        packed,
        modes=kept, pairs=pairs, selection=selection, valid=fitted.valid, weights=weights,
        triangles=triangles, corners=corners, barycentric=weights3,
        scalp=membership("scalp"), ears=membership("ears"),
        variant_names=np.array(names),
        **{f"w_{name}": anchors[name].coefficients for name in names},
        **{f"scale_{name}": np.array(anchors[name].transform[0]) for name in names},
        **{f"rotation_{name}": anchors[name].transform[1] for name in names},
        **{f"translation_{name}": anchors[name].transform[2] for name in names},
        **{f"face_rotation_{name}": faces[name][1] for name in names},
    )
    document.replace(identity.ANCHORS, packed.getvalue())
    document.write(OUTPUT / "anchors.json", report)
    print("ANCHORS", report)
    if arguments.renders:
        RENDERS.mkdir()
        shown = ("average", "female_asian")
        render_comparison(model, basis, {name: anchors[name].coefficients for name in shown},
                          {name: anchors[name].transform for name in shown}, (variants, triangles), RENDERS)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    halt.if_warned()
