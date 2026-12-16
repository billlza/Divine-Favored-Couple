"""Probe the head base before any identity work depends on it.

    Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s10_base.py -- --output .build/hero/s10_base

Writes clay renders of the neutral head and of the expressions the character
needs most, plus ``base_probe.json`` with the numeric checks. Any failed check
stops the stage; the fallback base is then a deliberate decision, not a default.
"""
import argparse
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

import numpy as np  # noqa: E402

from lib import head, ict  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import BUILD, ICT_PACK, require  # noqa: E402

VIEWS = {
    "front": (0.0, -0.95, 0.0),
    "three_quarter": (0.60, -0.74, 0.02),
    "side": (0.95, 0.0, 0.0),
}
FOCUS = (0.0, -0.045, -0.005)
EXPRESSIONS = {
    "neutral": {},
    "blink_half": {"eyeBlink_L": 0.5, "eyeBlink_R": 0.5},
    "blink": {"eyeBlink_L": 1.0, "eyeBlink_R": 1.0},
    "jaw_half": {"jawOpen": 0.5},
    "jaw": {"jawOpen": 1.0},
    "smile_half": {"mouthSmile_L": 0.5, "mouthSmile_R": 0.5},
    "smile": {"mouthSmile_L": 1.0, "mouthSmile_R": 1.0},
}


def check_layout(model):
    """Vertex ranges of each material must match the published table."""
    polygons = model.polygons()
    ranges = {}
    for index, name in enumerate(model.material_names):
        used = np.unique(np.concatenate([polygons[i] for i in np.nonzero(model.poly_material == index)[0]]))
        ranges[name] = (int(used.min()), int(used.max()) + 1)
    expected = {
        "M_Face": ict.REGIONS["face"],
        "M_GumsTongue": ict.REGIONS["gums_tongue"],
        "M_Teeth": ict.REGIONS["teeth"],
        "M_ScleraLeft": ict.SUBREGIONS["sclera_L"],
        "M_IrisLeft": ict.SUBREGIONS["iris_L"],
        "M_ScleraRight": ict.SUBREGIONS["sclera_R"],
        "M_IrisRight": ict.SUBREGIONS["iris_R"],
        "M_LacrimalFluid": (ict.REGIONS["lacrimal_L"][0], ict.REGIONS["lacrimal_R"][1]),
        "M_EyeBlend": (ict.REGIONS["eye_blend_L"][0], ict.REGIONS["eye_blend_R"][1]),
        "M_EyeOcclusion": (ict.REGIONS["eye_occlusion_L"][0], ict.REGIONS["eye_occlusion_R"][1]),
        "M_EyeLashes": (ict.REGIONS["lashes_L"][0], ict.REGIONS["lashes_R"][1]),
    }
    for name, span in expected.items():
        require(ranges.get(name) == span, f"{name} covers {ranges.get(name)}, the published range is {span}")
    require(ranges["M_BackHead"][1] == ict.REGIONS["eye_socket_R"][1], "Back-of-head range changed")
    return {name: list(span) for name, span in ranges.items()}


def mirror_error(points):
    """Distance from each mirrored face vertex to its nearest face vertex."""
    start, stop = ict.REGIONS["face"]
    face = points[start:stop]
    mirrored = face * np.array([-1.0, 1.0, 1.0])
    nearest = np.empty(len(face))
    for begin in range(0, len(face), 1024):
        block = mirrored[begin:begin + 1024, None, :] - face[None, :, :]
        nearest[begin:begin + 1024] = np.linalg.norm(block, axis=2).min(axis=1)
    return nearest


def uv_density(model, points):
    """Texels per millimetre of the face region for a 4096 map, as a per-polygon ratio."""
    ratios = []
    for index in np.nonzero(model.poly_material == model.material_names.index("M_Face"))[0]:
        loops = slice(model.poly_offsets[index], model.poly_offsets[index + 1])
        corners = points[model.poly_verts[loops]]
        texels = model.uv[model.poly_uvs[loops]] * 4096.0
        area = 0.5 * np.linalg.norm(np.cross(corners[1] - corners[0], corners[2] - corners[0]))
        a, b = texels[1] - texels[0], texels[2] - texels[0]
        uv_area = 0.5 * abs(a[0] * b[1] - a[1] * b[0])
        require(area > 0.0, f"Face polygon {index} of the head base has no area")
        ratios.append(np.sqrt(uv_area / area) / 1000.0)
    return np.array(ratios)


def build_stage(model, output):
    scene = stage.new_scene("HeadBaseProbe")
    stage.use_cycles(scene, "METAL", samples=64, width=720, height=900)
    stage.world_color(scene, (0.05, 0.05, 0.055))
    geometry = stage.collection("HeadBase")
    studio = stage.collection("Studio")
    parts = head.build(model, model.neutral, geometry)
    clay = stage.principled("Clay", (0.56, 0.54, 0.52), roughness=0.62)
    dark = stage.principled("ClayDark", (0.10, 0.09, 0.09), roughness=0.45)
    wet = stage.principled("ClayWet", (0.72, 0.70, 0.68), roughness=0.25)
    for name, (obj, _) in parts.items():
        stage.assign(obj, dark if name in ("Lashes", "Iris_L", "Iris_R") else wet if name.startswith("Sclera") else clay)
    for hidden in ("Lacrimal", "EyeBlend", "EyeOcclusion"):
        parts[hidden][0].hide_render = True
    stage.area_light("Key", (-0.55, -0.80, 0.55), FOCUS, studio, power=16, size=0.7)
    stage.area_light("Fill", (0.80, -0.45, 0.10), FOCUS, studio, power=3.5, size=1.0)
    stage.area_light("Rim", (0.25, 0.75, 0.45), FOCUS, studio, power=10, size=0.5)
    views = {
        name: stage.camera(name, tuple(np.add(location, FOCUS)), FOCUS, studio, lens=85.0)
        for name, location in VIEWS.items()
    }
    return scene, parts, views


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=BUILD / "s10_base")
    parser.add_argument("--checks-only", action="store_true")
    arguments = parser.parse_args(argv)
    model = ict.IctModel.load(ICT_PACK)

    report = {"layout": check_layout(model)}
    nearest = mirror_error(model.neutral)
    report["mirror"] = {"within_0p2mm": float((nearest < 2e-4).mean()), "worst_mm": float(nearest.max() * 1000)}
    require(report["mirror"]["within_0p2mm"] >= 0.995, "Fewer than 99.5% of face vertices have a mirror partner")
    largest_x = np.abs(model.identity[:, :, 0]).max()
    report["identity_modes"] = {"largest_delta_mm": float(np.linalg.norm(model.identity, axis=2).max() * 1000),
                                "largest_x_mm": float(largest_x * 1000)}
    density = uv_density(model, model.neutral)
    report["uv"] = {
        "texels_per_mm_median": float(np.median(density)),
        "texels_per_mm_p05": float(np.percentile(density, 5)),
        "outside_unit_square": int(((model.uv < 0) | (model.uv > 1)).any(axis=1).sum()),
    }
    arguments.output.mkdir(parents=True, exist_ok=True)
    if not arguments.checks_only:
        scene, parts, views = build_stage(model, arguments.output)
        for label, weights in EXPRESSIONS.items():
            head.pose(parts, model.shape(expression=weights))
            for name, view in views.items():
                if label != "neutral" and name == "side":
                    continue
                stage.render(scene, view, arguments.output / f"{label}_{name}.png")
    (arguments.output / "base_probe.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("BASE_PROBE", json.dumps(report["mirror"]), json.dumps(report["uv"]))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    halt.if_warned()
