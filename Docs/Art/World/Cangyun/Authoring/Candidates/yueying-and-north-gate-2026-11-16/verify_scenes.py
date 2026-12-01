"""Reopen both location studies and verify the physical approaches and resources."""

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
sys.path[:0] = [str(ROOT), str(ROOT.parent / "mountain-sect-and-cliff-2026-11-12")]
sys.dont_write_bytecode = True

from glacial_surfaces import DARK_ROCK, SNOW_SCAN, TEXTURES
from landscape import ground_at, require, terrain_tree
from north_surfaces import CLIFF_SCAN, SCREE_SCAN
from surface_scans import STONE
from verify_landmarks import MOUNTAIN_SCANS, clear, floor_z, sha, solid, verify_scan_materials
from verify_north_terrain import path_contacts, terrain_in_frame


def stair_probes(walked, start, tread, rise, base, count):
    errors = []
    for i in range(count):
        y = start + (i + .5) * tread
        target = base + (i + 1) * rise
        for x in (-2.17, 0, 2.17):
            errors.append(abs(floor_z(walked, x, y, start=target + .38) - target))
    require(max(errors) < .082, f"Step surface differs from design by {max(errors):.3f} m")
    return len(errors)


def yueying_geometry():
    from yueying_gate import BRIDGE_END, BRIDGE_START, COURT, STAIRS, STAIR_BASE, STAIR_RISE, STAIR_START, STAIR_TREAD, bridge_grade

    terrain = bpy.data.objects["Yueying pond basin and woodland"]
    architecture = solid(bpy.data.collections["Stone bridge, mountain gate and galleries"])
    ground = terrain_tree([terrain]).tree
    structure = terrain_tree(architecture).tree
    walked = terrain_tree([terrain, *architecture]).tree
    deck = []
    for y in np.linspace(BRIDGE_START + .13, BRIDGE_END - .13, 72):
        grade = bridge_grade(y)
        for x in (-1.31, 0, 1.31):
            deck.append(abs(floor_z(walked, x, y, start=grade + .50) - grade))
    require(max(deck) < .11, f"Bridge deck is interrupted by {max(deck):.3f} m")
    for y in (-10.1, -7.1, -4.3):
        clear(walked, (-3.06, y, .29), (3.06, y, .29))
    for z in (COURT + .34, COURT + 1.42, COURT + 2.07):
        for x in (-1.43, 0, 1.43):
            clear(structure, (x, 11.5, z), (x, 20.1, z))
    for a, b in ((BRIDGE_START - .5, BRIDGE_START + .37), (BRIDGE_END - .33, STAIR_START + .29)):
        levels = [floor_z(walked, 0, y, start=2.22) for y in np.linspace(a, b, 28)]
        require(max(abs(r - l) for l, r in zip(levels, levels[1:])) < .23,
                "Bridge end has a discontinuous connection to the approach")
    require(ground_at(ground, 7, -6.5) < -.40, "Pond has no physical depth beneath its water")
    plinth = bpy.data.objects["Water pavilion stone plinth"]
    x, y, z = plinth.location
    require(z - plinth.dimensions.z * .5 < ground_at(ground, x, y), "Water pavilion is unsupported")
    camera = bpy.data.objects["Yueying_moonlit_gate"]
    moon = bpy.data.objects["Moon disk"]
    sky_point = sum((moon.matrix_world @ vertex.co for vertex in moon.data.vertices), Vector()) / len(moon.data.vertices)
    clear(ground, camera.location, sky_point)
    return {"bridge_deck_probes": len(deck), "maximum_deck_error_m": max(deck),
            "under_bridge_clear_rays": 3, "gate_passage_clear_rays": 9, "pond_depth_verified": True,
            "stair_probes": stair_probes(walked, STAIR_START, STAIR_TREAD, STAIR_RISE, STAIR_BASE, STAIRS)}


def north_gate_geometry():
    from north_basin import route_x
    from north_ruins import COURT, RISE, STAIRS, STAIR_BASE, STAIR_END, STAIR_START, TREAD

    terrain = bpy.data.objects["Far-north shelves and snow basin"]
    ruins = solid(bpy.data.collections["Gate piers, steps and the frozen approach"])
    walked = terrain_tree([terrain, *ruins]).tree
    for z in (COURT + .30, COURT + 1.12, COURT + 2.08):
        for x in (-3.45, 0, 3.45):
            clear(walked, (x, STAIR_END + .12, z), (x, 29.7, z))
    for y in np.linspace(STAIR_END + .14, 29.80, 30):
        require(abs(floor_z(walked, 0, y, start=COURT + .45) - COURT) < .09,
                f"Broken threshold lacks continuous paving at {y:.2f}")
    approach = [floor_z(walked, float(route_x(y)), y) for y in np.linspace(-42, STAIR_START, 126)]
    require(max(abs(r - l) for l, r in zip(approach, approach[1:])) < .32, "Frozen approach is obstructed")
    blocks = [ob for ob in ruins if ob.name.startswith(("Fractured pier core", "Jagged split crown"))]
    heights = [max((o.matrix_world @ Vector(v)).z for o in blocks if side * o.location.x > 0 for v in o.bound_box)
               for side in (-1, 1)]
    require(heights[0] - heights[1] > 6, "Gate piers should be clearly asymmetric")
    ice = [ob for ob in solid(bpy.data.collections["Tarn water and displaced ice plates"])
           if ob.name.startswith("Displaced tarn ice")]
    require(len(ice) >= 60, "Missing the individual cracked ice plates")
    beams = [ob for ob in ruins if ob.name.startswith("Fallen carved lintel")]
    supports = [ob for ob in ruins if ob.name.startswith("Crushed support beneath the fallen lintel")]
    require(len(beams) == len(supports) == 2,
            "Missing the ends of the collapsed lintel")
    contacts = []
    for beam, support in zip(sorted(beams, key=lambda obj: obj.location.x),
                             sorted(supports, key=lambda obj: obj.location.x), strict=True):
        x, y, z = support.location
        bearing = floor_z(terrain_tree([support]).tree, x, y, start=z + 5)
        underside, _, _, _ = terrain_tree([beam]).tree.ray_cast(Vector((x, y, z - 6)), Vector((0, 0, 1)), 14)
        require(underside is not None and .016 < bearing - underside.z < .48, f"Lintel has no bearing: {beam.name}")
        contacts.append(round(bearing - underside.z, 4))

    west = bpy.data.objects["West incised gate panel"]
    east = bpy.data.objects["East incised gate panel"]
    for stone in (west, east, *beams):
        mesh = bmesh.new()
        try:
            mesh.from_mesh(stone.data)
            require(len(mesh.faces) > 100 and all(edge.is_manifold for edge in mesh.edges)
                    and mesh.calc_volume(signed=True) > 0, f"Carved stone is not a closed solid: {stone.name}")
        finally:
            mesh.free()
    x, y, z = west.location
    cut = terrain_tree([west]).tree
    from_y = y - 1.4
    groove_z = z + 6.16 * .23 - .76 * 2.06 * .47
    carved, _, _, _ = cut.ray_cast(Vector((x, from_y, groove_z)), Vector((0, 1, 0)), 3)
    adjacent, _, _, _ = cut.ray_cast(Vector((x, from_y, groove_z - .23)), Vector((0, 1, 0)), 3)
    require(carved is not None and adjacent is not None and carved.y - adjacent.y > .12,
            "The west carving lacks physical recess depth")
    buttresses = [ob for ob in ruins if ob.name.startswith("Sloping gate buttress")]
    wall_stones = [ob for ob in ruins if ob.name.startswith("Stepping wall broken into courses")]
    require(len(buttresses) == 3 and len(wall_stones) > 90, "The ruins lack their sloping buttresses or broken walls")
    ground = solid(bpy.data.collections["Snow basin and glacier shoulders"])
    require(sum(o.name.startswith("Fissured glacier tongue") for o in ground) == 2, "Missing layered icefall surfaces")

    scene = bpy.context.scene
    camera = scene.camera
    crown_screen = []
    for side in (-1, 1):
        peaks = [ob.matrix_world @ Vector(point) for ob in blocks if side * ob.location.x > 0 for point in ob.bound_box]
        top = min(1 - world_to_camera_view(scene, camera, point).y for point in peaks)
        crown_screen.append(round(top, 4))
    return {"threshold_clear_rays": 9, "approach_probes": len(approach), "pier_tops_m": heights,
            "pier_top_image_y": crown_screen, "buttresses": len(buttresses), "wall_blocks": len(wall_stones),
            "west_incised_depth_m": round(carved.y - adjacent.y, 4), "lintel_support_overlap_m": contacts,
            "ice_plates": len(ice), "stair_probes": stair_probes(walked, STAIR_START, TREAD, RISE, STAIR_BASE, STAIRS),
            "trail": path_contacts(terrain, ruins), **terrain_in_frame()}


def north_sky():
    sky = json.loads((TEXTURES / "manifest.json").read_text())["sky"]
    nodes = bpy.context.scene.world.node_tree.nodes
    environment = next(node for node in nodes if node.type == "TEX_ENVIRONMENT")
    image = environment.image
    require(image and image.name == sky["path"] and image.packed_file and list(image.size) == sky["size"]
            and hashlib.sha256(image.packed_file.data).hexdigest() == sky["sha256"], "The packed HDR sky differs from the catalog")
    require(bool(environment.outputs["Color"].links), "The HDR sky is disconnected")
    return {"size": sky["size"], "sha256": sky["sha256"], "packed": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("location", choices=("yueying", "north_gate"))
    parser.add_argument("blend", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    filepath = args.blend.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(filepath), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.scale_length == 1, "Expected metre units")
    require(not bpy.data.libraries, "Scene contains linked external assets")
    require(not any(img.users and img.source == "FILE" and not img.packed_file for img in bpy.data.images),
            "Scene contains unpacked images")
    is_yueying = args.location == "yueying"
    checks = yueying_geometry() if is_yueying else north_gate_geometry()
    textures = verify_scan_materials(MOUNTAIN_SCANS if is_yueying else (DARK_ROCK, STONE, SNOW_SCAN, CLIFF_SCAN, SCREE_SCAN))
    name = "Yueying_moonlit_gate" if is_yueying else "North_gate_ruins"
    require(scene.camera.name == name, "Wrong scene review camera")
    img_path = filepath.parent / "Preview" / f"{name}.png"
    image = bpy.data.images.load(str(img_path), check_existing=False)
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    require(tuple(image.size) == (scene.render.resolution_x, scene.render.resolution_y)
            and np.isfinite(pixels).all() and pixels.std() > .07, f"Invalid full-size scene render {name}")
    result = {"location": args.location, "blender": bpy.app.version_string, "blend_sha256": sha(filepath),
              "reference_sha256": sha(ROOT / "Reference" / f"{name}.png"), "geometry": checks, "textures": textures,
              "render": {"camera": name, "size": list(image.size), "sha256": sha(img_path)}}
    if not is_yueying:
        result["sky"] = north_sky()
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(f"REOPEN_CHECKED {args.location} {checks}")


if __name__ == "__main__":
    main()
