"""Reopen the final scene and probe the route with a full-size character footprint."""

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from build_pingxi import ROOT
from landscape import ground_at, require, terrain_tree
from pingxi_layout import ROUTE, ROUTE_PATH, SIZE, STATIONS, road
from pingxi_materials import SCANS, SURFACE_UV
from verify_landmarks import sha, verify_scan_materials


def geometry(scene):
    land = bpy.data.objects["Continuous woodland, footpath and town street"]
    support = terrain_tree([land]).tree
    obstacles = [obj for obj in scene.objects if obj.type == "MESH" and obj != land and
                 not any(m and m.node_tree and any(n.type == "VOLUME_PRINCIPLED" for n in m.node_tree.nodes)
                         for m in obj.data.materials)]
    solids = terrain_tree(obstacles).tree
    errors = []
    collisions = []
    probes = 0
    radius, height = .34, 1.73
    for y in np.linspace(STATIONS[0, 0] + .38, STATIONS[-1, 0] - .38, 149):
        left, right, floor = road(y)
        for across in (.03, .25, .50, .75, .97):
            x = float(left + radius + (right - left - 2 * radius) * across)
            z = ground_at(support, x, y)
            errors.append(abs(z - float(floor)))
            for angle in np.linspace(0, math.tau, 9)[:-1]:
                xx, yy = x + radius * math.cos(angle), y + radius * math.sin(angle)
                expected = float(road(yy)[2])
                require(abs(ground_at(support, xx, yy) - expected) < .025,
                        f"Unstable foot support at {xx:.3f},{yy:.3f}")
                hit, _, _, distance = solids.ray_cast(Vector((xx, yy, z + .10)), Vector((0, 0, 1)), height - .10)
                if hit is not None:
                    collisions.append((round(xx, 3), round(yy, 3), tuple(round(float(v), 3) for v in hit)))
                probes += 1
    require(not collisions, f"Character route meets scene geometry at {len(collisions)} probes, first hits {collisions[:12]}")
    require(max(errors) < .012, "The asset surface and runtime floor profile differ")
    root_embeds = []
    for obj in scene.objects:
        if obj.get("asset_role") == "hero_tree":
            x, y, z = obj["root"]
            embed = ground_at(support, x, y) - z
            require(.08 < embed < .24, "A landing tree floats above the ground")
            root_embeds.append(round(embed, 4))
    require(len(root_embeds) == 2, "Expected both landing trees")
    jar_contacts = []
    for obj in scene.objects:
        if "jar_foot" in obj:
            x,y,z = obj["jar_foot"]
            delta = ground_at(support,x,y) - z
            require(-.012 < delta < .065, f"Rain jar foot misses the ground by {delta:.3f} m")
            jar_contacts.append(round(delta,4))
    require(len(jar_contacts) == 4, "Expected four grounded jars")
    for obj in scene.objects:
        if obj.type == "MESH" and any(m and m.get("scan_uv") == SURFACE_UV for m in obj.data.materials):
            require(obj.data.uv_layers.get(SURFACE_UV) is not None, f"Missing metre UVs on {obj.name}")
    cart = bpy.data.objects["Parked cart on both wheels and its shoe"]
    tires = [child for child in cart.children if child.get("asset_role") == "wheel_tyre"]
    shoe = next(child for child in cart.children if child.name == "Parking shoe")
    require(len(tires) == 2, "Expected both iron tyres on the cart")
    contacts = []
    for obj in [*tires, shoe]:
        points = (obj.matrix_world @ v.co for v in obj.data.vertices)
        gap = min(p.z - ground_at(support, p.x, p.y) for p in points)
        require(-.045 < gap < .012, f"{obj.name} misses the ground: {gap:.3f} m")
        contacts.append(round(gap, 4))
    return {"cart_support_gaps_m": contacts, "probe_count": probes, "body_height_m": height, "body_radius_m": radius,
            "jar_foot_embeds_m": jar_contacts, "max_floor_difference_m": round(max(errors), 6), "tree_root_embeds_m": root_embeds}


def main():
    blend, beauty, report = map(Path, sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    require(scene.camera.name == "Pingxi_woodland_road", "Unexpected camera")
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.scale_length == 1, "Expected metre scale")
    require(not bpy.data.libraries, "Scene has external libraries")
    require(not any(i.source == "FILE" and i.users and not i.packed_file for i in bpy.data.images), "Unpacked texture")
    image = bpy.data.images.load(str(beauty.resolve()), check_existing=False)
    require(tuple(image.size) == SIZE, "Expected full-size render")
    result = {"scene": "Pingxi woodland landing and town road", "blender": bpy.app.version_string,
              "blend_sha256": sha(blend), "render_sha256": sha(beauty),
              "route_sha256": sha(ROUTE_PATH), "size": SIZE,
              "geometry": geometry(scene), "packed": verify_scan_materials(SCANS)}
    report.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["geometry"]))


if __name__ == "__main__":
    main()
