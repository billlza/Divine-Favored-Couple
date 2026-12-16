"""Render one matched pair for the offline model review, without saving the input scene.

In a new Blender process use -b --factory-startup --disable-autoexec --python-exit-code 1
-P <this-file> -- Portrait --output <new-directory>. Use --model to inspect a staged .blend.
"""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np


def edge_quads(obj, eye, half_width):
    """A narrow camera-facing strip for each actual edge, including the rims of open holes."""
    from wanqing.geometry import unit

    data = obj.data
    vertices = np.empty((len(data.vertices), 3), np.float32)
    edges = np.empty((len(data.edges), 2), np.int32)
    data.vertices.foreach_get("co", vertices.ravel())
    data.edges.foreach_get("vertices", edges.ravel())
    if not len(edges) or edges.min() < 0 or edges.max() >= len(vertices):
        raise ValueError(f"Invalid edge domain on {obj.name}")
    matrix = np.asarray(obj.matrix_world)
    ends = (vertices @ matrix[:3, :3].T + matrix[:3, 3])[edges]
    axis = unit(ends[:, 1] - ends[:, 0])
    front = unit(eye - ends.mean(axis=1))
    across = unit(np.cross(axis, front)) * half_width
    # Keep the strip just clear of the face, along the view ray. Its depth
    # still lets foreground geometry occlude it on the far side of an object.
    first, last = (ends + front[:, None, :] * (.82 * half_width)).transpose(1, 0, 2)
    return np.stack((first - across, last - across, last + across, first + across), axis=1)


def trace_meshes(stage, traces):
    from lib import scene
    from lib.paths import require

    clay = (scene.principled("Fine clay", (.51, .571, .542), .49), scene.principled("Indigo", (.034, .085, .105), .59))
    ink = (scene.principled("Carbon", (.005, .036, .039), .55), scene.principled("Bronze", (.79, .553, .281), .49))
    graph = bpy.context.evaluated_depsgraph_get()
    eye = np.asarray(stage.camera.matrix_world.translation)
    require(traces and len({t.obj for t in traces}) == len(traces), "Empty or repeated review geometry")
    for trace in traces:
        part = trace.obj
        mesh = part.evaluated_get(graph)
        require(part.type == "MESH" and part.visible_get() and not mesh.hide_render and mesh.visible_camera,
                f"Expected a visible mesh for {part.name}")
        points = edge_quads(mesh, eye, trace.half_width_um * 1.e-6).reshape(-1, 3)
        line = scene.mesh_object("Edges of " + part.name, points, np.arange(len(points)), np.arange(0, len(points), 4),
                                 stage.collection, smooth=False)
        line.visible_shadow = line.visible_diffuse = line.visible_glossy = False
        scene.assign(line, ink[trace.indigo])
        # Keep the original material in the mouth and on all unselected details.
        for slot in part.material_slots:
            if slot.material.name != "Oral mucosa":
                slot.link = "OBJECT"
                slot.material = clay[trace.indigo]
        print(f"{part.name}: {len(points) // 4:,} evaluated edges")


def render(args, view, folder):
    from lib import scene
    from lib.paths import require
    from wanqing.validation import image_size

    model = (args.model or view.model).resolve(strict=True)
    require(model.is_file() and model.suffix == ".blend", f"Expected a Blender file at {model}")
    result = bpy.ops.wm.open_mainfile(filepath=str(model), load_ui=False, use_scripts=False)
    require(result == {"FINISHED"} and not any(item.is_missing for item in bpy.data.libraries), f"Cannot open complete scene {model}")
    stage = bpy.context.scene
    stage.frame_set(1)
    traces = view.arrange(stage)
    bpy.context.view_layer.update()
    size = tuple(round(n * args.scale / 100) for n in view.pixels)
    transform, look = stage.view_settings.view_transform, stage.view_settings.look
    scene.use_cycles(stage, args.device, args.samples, *size, threshold=view.threshold)
    stage.view_settings.view_transform, stage.view_settings.look = transform, look
    require(stage.cycles.samples == args.samples, f"Unsupported sample count {args.samples}")
    for mode in ("beauty", "wire"):
        if mode == "wire":
            trace_meshes(stage, traces)
        output = scene.render(stage, stage.camera, folder / f"{args.view}-{mode}.png")
        require(image_size(output) == size, f"Unexpected resolution for {output}")


def main():
    if not bpy.app.background:
        raise RuntimeError("Run the study in a fresh background Blender process")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_wanqing import HERO

    sys.path.insert(0, str(HERO))
    from lib.scene import DEVICES
    from wanqing.study_views import VIEWS

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("view", choices=VIEWS)
    parser.add_argument("--output", type=Path, required=True, help="New directory for both PNGs")
    parser.add_argument("--model", type=Path, help="Override the view's source .blend")
    parser.add_argument("--device", choices=DEVICES, default="CPU")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--scale", type=int, default=100, help="Percentage of the full resolution")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not 1 <= args.scale <= 100 or args.samples < 1:
        parser.error("Use a scale from 1 to 100 and a positive sample count")
    dest = args.output.absolute()
    if dest.exists() or dest.is_symlink():
        parser.error(f"Output already exists: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Never expose half of a pair, or replace an existing review.
    with TemporaryDirectory(dir=dest.parent) as scratch:
        pair = Path(scratch) / args.view
        render(args, VIEWS[args.view], pair)
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        pair.rename(dest)
    print(f"Saved {args.view} study to {dest}")


if __name__ == "__main__":
    main()
