"""Reopen the festival scene and test the physical route and packed resources."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
import numpy as np


ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent / "mountain-sect-and-cliff-2026-11-12")]
sys.dont_write_bytecode = True

from landscape import require, terrain_tree
from verify_landmarks import clear, floor_z, sha, verify_scan_materials
from youdu_buildings import HERO, HERO_DOOR, shop_floor
from youdu_layout import BRIDGE_Y, QUAY_LEVEL, WATER_LEVEL, east_bank
from youdu_materials import SCANS, TEXTURES
from youdu_quay import bridge_grade, bridge_span


def meshes(name):
    return [obj for obj in bpy.data.collections[name].all_objects if obj.type == "MESH"]


def walking_surfaces():
    quay = meshes("Masonry quays, moorings and paving")
    street = meshes("Open street-front buildings")
    props = meshes("Reeds, pottery, woven baskets and shop props")
    span = meshes("Arch bridge, treads and stone railings")
    skid = meshes("Fishers' loading skid at the river stairs")
    ground = terrain_tree([*quay, *street, *props, *span, *skid]).tree
    samples = np.linspace(-8, 54.5, 125)
    for y in samples:
        for offset in (2.31, 2.94, 3.54):
            z = floor_z(ground, east_bank(y) + offset, y, start=QUAY_LEVEL + 2.15)
            require(abs(z - QUAY_LEVEL) < .075, f"Quay walking surface is blocked at {y:.2f}")
    for y, end in zip(samples[::4], samples[4::4]):
        for h in (.35, 1.10, 1.92):
            clear(ground, (east_bank(y) + 2.94, y, QUAY_LEVEL + h),
                  (east_bank(end) + 2.94, end, QUAY_LEVEL + h))

    frame = bpy.data.objects[f"{HERO.name} placement"].matrix_world
    entrance = terrain_tree(meshes(HERO.name)).tree
    for offset in (-.73, 0, .73):
        for h in (.24, 1.12, 2.05):
            point = Vector((HERO_DOOR + offset, -.69, shop_floor(HERO) + h))
            clear(entrance, frame @ point, frame @ (point + Vector((0, 2.04, 0))))
    porch = [floor_z(ground, *(frame @ Vector((HERO_DOOR, y, 0))).xy, start=shop_floor(HERO) + .78)
             for y in np.linspace(-1.50, .54, 41)]
    require(max(abs(b - a) for a, b in zip(porch, porch[1:])) < .23, "Teahouse porch is discontinuous")

    west, east = bridge_span()
    for x in np.linspace(west + .16, east - .16, 68):
        for offset in (-.83, 0, .83):
            z = floor_z(ground, x, BRIDGE_Y + offset, start=bridge_grade(x) + 1.2)
            require(abs(z - bridge_grade(x)) < .14, f"Bridge deck discontinuity at {x:.2f}")
    arch = terrain_tree(span).tree
    for x in np.linspace((west + east) * .5 - 2.02, (west + east) * .5 + 2.02, 5):
        for z in (.28, .96, 1.58):
            clear(arch, (x, BRIDGE_Y - 3.4, z), (x, BRIDGE_Y + 3.4, z))
    return {"quay_deck_probes": len(samples) * 3, "quay_clear_rays": len(samples[4::4]) * 3,
            "open_teahouse_rays": 9, "porch_probes": len(porch), "bridge_tread_probes": 204, "arch_clear_rays": 15}


def boat_geometry(scene):
    objects = [obj for obj in scene.objects if obj.get("asset_role") == "boat_hull"]
    require(len(objects) == 1, "Missing the editable lantern boat hull")
    hull = objects[0]
    mesh = bmesh.new()
    try:
        mesh.from_mesh(hull.data)
        require(all(edge.is_manifold for edge in mesh.edges) and mesh.calc_volume(signed=True) > 0,
                "Boat hull is not closed")
    finally:
        mesh.free()
    heights = [(hull.matrix_world @ vertex.co).z for vertex in hull.data.vertices]
    require(min(heights) < WATER_LEVEL - .20 and max(heights) > WATER_LEVEL + .50,
            "Boat hull does not intersect the river at the waterline")
    channel = terrain_tree(meshes("Wet river channel")).tree
    x, y = hull.parent.matrix_world.translation.xy
    require(abs(floor_z(channel, x, y) - WATER_LEVEL) < .018, "The hull is outside the river surface")
    ropes = [obj for obj in scene.objects if obj.name.startswith("Tied line between boat and quay bollard")]
    require(len(ropes) == 2 and all(obj.type == "CURVE" for obj in ropes), "Missing the attached mooring lines")
    cleats = terrain_tree([obj for obj in meshes("Moored festival tower boat")
                           if obj.name.startswith("Crosspiece of the mooring cleat")]).tree
    piers = terrain_tree([obj for obj in meshes("Masonry quays, moorings and paving")
                          if obj.name.startswith("Tapered stone bollard")]).tree
    for rope in ropes:
        points = rope.data.splines[0].points
        for end, tree in ((points[0], cleats), (points[-1], piers)):
            _, _, _, gap = tree.find_nearest(rope.matrix_world @ end.co.xyz)
            require(gap is not None and gap < .038, f"Detached rope end on {rope.name}")
    lanterns = [obj for obj in scene.objects if obj.get("asset_role") == "festival_lantern"]
    require(len(lanterns) > 22, "Missing the atmospheric street and boat lanterns")
    puddles = [obj for obj in scene.objects if obj.get("asset_role") == "rain_puddle"]
    require(len(puddles) == 3, "Missing the rainwater surfaces")
    return {"closed_hull_waterline_m": [round(min(heights), 3), round(max(heights), 3)],
            "attached_mooring_lines": len(ropes), "meshed_lanterns": len(lanterns), "puddles": len(puddles)}


def sky_checked(scene):
    expected = json.loads((TEXTURES / "manifest.json").read_text())["sky"]
    node = next(node for node in scene.world.node_tree.nodes if node.type == "TEX_ENVIRONMENT")
    image = node.image
    require(image.name == expected["path"] and image.packed_file and list(image.size) == expected["size"]
            and node.outputs["Color"].is_linked, "The evening panorama is unpacked or disconnected")
    require(hashlib.sha256(image.packed_file.data).hexdigest() == expected["sha256"], "The packed panorama differs")
    return {"size": expected["size"], "packed": True, "sha256": expected["sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blend", type=Path)
    parser.add_argument("render", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.scale_length == 1, "Not a metre-scale scene")
    require(not bpy.data.libraries, "There are external libraries")
    require(not any(img.source == "FILE" and img.users and not img.packed_file for img in bpy.data.images),
            "There are unpacked file images")
    require(scene.camera.name == "Youdu_lantern_quay", "Wrong scene camera")
    geometry = walking_surfaces() | boat_geometry(scene)
    textures = verify_scan_materials(SCANS)
    sky = sky_checked(scene)
    image = bpy.data.images.load(str(args.render.resolve()), check_existing=False)
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    require(tuple(image.size) == (1672, 941) and np.isfinite(pixels).all() and pixels.std() > .07,
            "Missing the full-size rendered image")
    result = {"name": "Youdu lantern quay", "blender": bpy.app.version_string, "blend_sha256": sha(args.blend),
              "reference_sha256": sha(ROOT / "Reference/Youdu_lantern_quay.png"), "geometry": geometry,
              "textures": textures, "sky": sky, "render": {"size": list(image.size), "sha256": sha(args.render)}}
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"REOPEN_CHECKED Youdu {geometry}")


if __name__ == "__main__":
    main()
