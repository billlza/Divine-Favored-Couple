"""Reopen Cangbo and measure real silhouette rays, support, and packed assets."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np


ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent / "mountain-sect-and-cliff-2026-11-12"),
                str(ROOT.parent / "yueying-and-north-gate-2026-11-16")]
sys.dont_write_bytecode = True

from cangbo_layout import ROCKS, SIZE, height_point
from cangbo_materials import SCANS, TEXTURES
from landscape import ground_at, require, terrain_tree
from verify_landmarks import sha, verify_scan_materials


def closed_volume(obj):
    mesh = bmesh.new()
    try:
        mesh.from_mesh(obj.data)
        volume = mesh.calc_volume(signed=True)
        require(volume > 0 and all(edge.is_manifold for edge in mesh.edges), f"{obj.name} has open or inward faces")
        return round(volume, 2)
    finally:
        mesh.free()


def in_outline(x, y, outline):
    inside = np.zeros(x.shape, dtype=bool)
    for (ax, ay), (bx, by) in zip(outline, (*outline[1:], outline[0]), strict=True):
        if ay != by:
            inside ^= ((ay > y) != (by > y)) & (x < ax + (bx - ax) * (y - ay) / (by - ay))
    return inside


def silhouettes(scene):
    """IoU against the hand-measured outlines, at full-resolution pixel centres."""
    camera = scene.camera
    frame = camera.data.view_frame(scene=scene)
    left, right = min(v.x for v in frame), max(v.x for v in frame)
    lower, upper = min(v.y for v in frame), max(v.y for v in frame)
    origin = camera.matrix_world.translation
    depsgraph = bpy.context.evaluated_depsgraph_get()
    checks = []
    for plan in ROCKS:
        px, py = np.asarray(plan.outline).T
        x, y = np.meshgrid(np.arange(px.min() - 10, px.max() + 11) + .5,
                           np.arange(py.min() - 10, py.max() + 11) + .5)
        target = in_outline(x, y, plan.outline).ravel()
        projected = []
        for x0, y0 in zip(x.ravel(), y.ravel(), strict=True):
            p = Vector((left + (right - left) * x0 / SIZE[0], upper + (lower - upper) * y0 / SIZE[1], frame[0].z))
            ray = (camera.matrix_world @ p - origin).normalized()
            hit, _, _, _, obj, _ = scene.ray_cast(depsgraph, origin, ray, distance=camera.data.clip_end)
            projected.append(hit and obj.name == plan.name)
        measured = np.asarray(projected, dtype=bool)
        iou = np.count_nonzero(target & measured) / np.count_nonzero(target | measured)
        require(iou >= .95, f"The visible silhouette of {plan.name} overlaps the reference guide by {iou:.3f}")
        checks.append({"object": plan.name, "outline_iou": round(float(iou), 5),
                       "volume_m3": closed_volume(bpy.data.objects[plan.name])})
    return checks


def geometry(scene):
    shelf = bpy.data.objects["Walkable granite shelf above the chasm"]
    ground = terrain_tree([shelf]).tree
    pine = bpy.data.objects["Old wind-shaped pine with exposed roots"]
    x, y, z = pine["root_point"]
    sink = ground_at(ground, x, y) - z
    require(.07 < sink < .37, "The pine is above the shelf")
    points = ((171, 910), (164, 836), (237, 756), (275, 699), (312, 668))
    probes = 0
    for a, b in zip(points, points[1:]):
        for px, py in np.linspace(a, b, 15):
            x, y, _ = height_point(px, py, .64)
            require(ground_at(ground, x, y) > -.25, "There is a gap in the approach shelf")
            probes += 1

    walls = [obj for obj in scene.objects if obj.get("asset_role") == "cleft_wall"]
    relief = [obj for obj in scene.objects if obj.get("asset_role") in ("cleft_wall", "distant_range", "rooted_scan")]
    require(len(walls) == 3 and len(relief) >= 12, "Missing depth and relief in the gorge")
    valley = terrain_tree(relief).tree
    water = bpy.data.objects["Frayed falling sheets held above the chasm"]
    _, _, _, gap = valley.find_nearest(Vector(water["source_point"]))
    require(gap is not None and gap < .50, "The waterfall inlet misses the rock wall")
    lower = sorted((v.co.copy() for v in water.data.vertices), key=lambda p: p.z)[:393]
    open_air = []
    for v in lower[::17]:
        _, _, _, hit = valley.ray_cast(v, Vector((0, 0, -1)), 40)
        open_air.append(40 if hit is None else hit)
    require(min(open_air) > 3, "Waterfall tail meets gorge geometry")
    end = world_to_camera_view(scene, scene.camera, lower[0])
    return {"shelf_volume_m3": closed_volume(shelf), "shelf_probes": probes, "pine_root_embed_m": round(sink, 3),
            "suspended_rock_guides": silhouettes(scene), "waterfall_lowest_vertex_frame_y": round(1 - end.y, 4),
            "waterfall_min_open_drop_lower_bound_m": round(min(open_air), 2)}


def resource_hashes(scene):
    textures = verify_scan_materials(SCANS)
    catalog = json.loads((TEXTURES / "manifest.json").read_text())
    assets = [*catalog["rock_scan"]["maps"], catalog["sky"], catalog["clouds"], catalog["slate_veins"]]
    nodes = [node for mat in bpy.data.materials if mat.node_tree is not None for node in mat.node_tree.nodes]
    nodes.extend(scene.world.node_tree.nodes)
    stamps = {}
    for asset in assets:
        name = Path(asset["path"]).name
        match = [node for node in nodes if node.type in ("TEX_IMAGE", "TEX_ENVIRONMENT") and node.image
                 and Path(node.image.filepath).name == name and any(port.is_linked for port in node.outputs)]
        require(bool(match), f"{name} is unreferenced")
        for node in match:
            image = node.image
            require(image.packed_file and hashlib.sha256(image.packed_file.data).hexdigest() == asset["sha256"],
                    f"The packed pixels of {name} changed")
        stamps[name] = asset["sha256"]
    return textures, stamps


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("blend", type=Path)
    cli.add_argument("render", type=Path)
    cli.add_argument("report", type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    require(scene.camera.name == "Cangbo_hanging_falls", "Wrong review camera")
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.scale_length == 1, "Wrong scene scale")
    require(not bpy.data.libraries and not any(i.source == "FILE" and i.users and not i.packed_file
                                             for i in bpy.data.images), "Incomplete packed scene")
    require(not any("Cangbo_hanging_falls" in i.name for i in bpy.data.images), "Reference image is in the scene")
    checks = geometry(scene)
    scans, added = resource_hashes(scene)
    image = bpy.data.images.load(str(args.render.resolve()), check_existing=False)
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    require(tuple(image.size) == SIZE and np.isfinite(pixels).all() and pixels.std() > .07,
            "Expected the full-resolution Cycles render")
    result = {"scene": "Cangbo hanging falls", "blender": bpy.app.version_string, "blend_sha256": sha(args.blend),
              "reference_sha256": sha(ROOT / "Reference/Cangbo_hanging_falls.png"), "geometry": checks,
              "scans": scans, "packed_resources": added, "render": {"size": SIZE, "sha256": sha(args.render)}}
    args.report.write_text(json.dumps(result, indent=2) + "\n")
    print(f"REOPEN_CHECKED CANGBO {checks}")


if __name__ == "__main__":
    main()
