"""Reopen the final scene and probe the route with a full-size character footprint."""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def rainwater(scene, support, obstacles):
    """The centre must be in daylight, the entire edge below the ground, and the walk clear."""
    from landscape import ground_at, require
    from pingxi_layout import road
    from pingxi_reflections import locations

    water = locations(scene)
    depth, burial = [], []
    for name, (_, centre) in water.items():
        obj = scene.objects[name]
        if obj.get("asset_role") != "puddle":
            continue
        hit = obstacles.ray_cast(centre + Vector((0., 0., .006)), Vector((0., 0., 1.)), .35)[0]
        require(hit is None, f"Blocked reflection above {name}")
        depth.append(centre.z - ground_at(support, centre.x, centre.y))
        edges = [obj.matrix_world @ v.co for v in obj.data.vertices[1:]]
        for point, other in zip(edges, edges[1:] + edges[:1], strict=True):
            for x, y, z in (point, (point + other) / 2):
                left, right, _ = road(y)
                require(max(left - x, x - right) > .06, f"Puddle in the walk corridor at {name}")
                burial.append(ground_at(support, x, y) - z)
    require(len(depth) == 4 and len(burial) >= 512 and .01 < min(depth) and max(depth) < .03 and min(burial) > .003,
            "Open edge or missing depression under a puddle")
    return {"reflections": len(water), "depths_mm": [round(1000 * d, 3) for d in depth],
            "bank_probes": len(burial), "min_burial_mm": round(1000 * min(burial), 3)}


def check_courses(mesh, corners, faces, slots):
    """Check orientation, continuity at each corner and level dust where two charts meet."""
    from landscape import require
    from pingxi_materials import SURFACE_UV

    chart = np.empty((len(corners), 2), np.float32)
    mesh.uv_layers[SURFACE_UV].uv.foreach_get("vector", chart.ravel())
    charts = chart.reshape(-1, 4, 2)
    spacing = np.linalg.norm(np.roll(faces[:, :, :2], -1, axis=1) - faces[:, :, :2], axis=2)
    step = np.roll(charts, -1, axis=1) - charts
    ratio = np.linalg.norm(step, axis=2) / spacing
    after = np.roll(step, -1, axis=1)
    area = step[:, :, 0] * after[:, :, 1] - step[:, :, 1] * after[:, :, 0]
    require(np.all(area > 0) and ratio.min() > .42 and ratio.max() < 1.8, "Folded or distorted ground chart")

    colours = np.empty((len(mesh.vertices), 4), np.float32)
    mesh.color_attributes["Loam and field edges"].data.foreach_get("color", colours.ravel())
    masks = np.zeros(len(mesh.vertices), np.uint8)
    for index in range(3):
        use = np.repeat(slots == index, 4)
        ids = corners[use]
        unique, first, inverse = np.unique(ids, return_index=True, return_inverse=True)
        require(len(unique) > 0 and np.array_equal(chart[use][first][inverse], chart[use]), "Open seam within a ground chart")
        require(np.mean(colours[unique, 3]) > .55, "Missing ground texture away from the seams")
        masks[unique] |= 1 << index
    require(masks.min() > 0, "Detached ground vertex")
    joints = (masks & (masks - 1)) != 0
    require(joints.any() and np.all(colours[joints, 3] == 0), "An exposed edge between two materials")
    return {"blend_vertices": int(joints.sum()), "uv_scale_range": [round(float(f(ratio)), 4) for f in (np.min, np.max)]}


def paving(land):
    """Every walkable face in the reopened Blender mesh matches the surface heard in game."""
    from landscape import require
    from pingxi_layout import ROUTE, STATIONS, road
    from pingxi_materials import CARTWAY, EARTH, PAVING

    mesh = land.data
    require([m["scan_sources"] for m in mesh.materials] == [CARTWAY.name, PAVING.name, EARTH.name], "Missing street surfaces")
    for material in mesh.materials:
        inputs = material.node_tree.nodes["Principled BSDF"].inputs
        bump = inputs["Normal"].links[0].from_node
        blend = inputs["Roughness"].links[0].from_node
        require(material.get("walk_silt") and bump.type == "BUMP" and blend.type == "MIX"
                and blend.inputs[0].links[0].from_socket == bump.inputs["Strength"].links[0].from_socket,
                f"Unsynchronised silt on {material.name}")
    corners = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    points = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", points.ravel())
    faces = points[corners].reshape(-1, 4, 3)
    slots = np.empty(len(faces), np.int32)
    mesh.polygons.foreach_get("material_index", slots)
    x, y, _ = faces.mean(axis=1).T
    left, right, _ = road(y)
    route = (x >= left) & (x <= right) & (y >= STATIONS[0, 0]) & (y <= STATIONS[-1, 0])
    entry = ROUTE["townEntrance"]
    require(np.array_equal(slots[route], y[route] >= entry), "Broken course of paving on the walk")
    first = float(faces[slots == 1, :, 1].min())
    require(abs(first - entry) < 1e-5, "Paving crosses the town threshold")
    return {"start_m": round(first, 5), "walkable_faces": int(route.sum()), "paved_faces": int(slots[route].sum()),
            **check_courses(mesh, corners, faces, slots)}


def check_shingle(scene, floor):
    """Recover the individual chips and require every one to straddle the real ground."""
    from landscape import ground_at, require
    from pingxi_layout import road

    obj = scene.objects["Gravel banks above the ruts"]
    mesh = obj.data
    points = np.asarray([obj.matrix_world @ p.co for p in mesh.vertices])
    x, y, z = points.T
    left, right, _ = road(y)
    clearance = np.maximum(left - x, x - right)
    require(clearance.min() > .018, "Roadside gravel on the walking strip")
    gaps = z - np.array([ground_at(floor, a, b) for a, b in zip(x, y, strict=True)])
    neighbours = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        neighbours[a].add(b)
        neighbours[b].add(a)
    pending = set(range(len(points)))
    peaks = []
    while pending:
        group, stack = [], [pending.pop()]
        while stack:
            index = stack.pop()
            group.append(index)
            linked = pending.intersection(neighbours[index])
            stack.extend(linked)
            pending.difference_update(linked)
        burial = gaps[group]
        require(burial.min() < 0 < burial.max(), "Floating or buried chip at the roadside")
        peaks.append(burial.max())
    require(peaks and len(peaks) == obj["gravel_count"], "Joined or missing fragments on the verge")
    return {"count": len(peaks), "max_rise_mm": round(1000 * float(max(peaks)), 3), "margin_mm": round(1000 * float(clearance.min()), 3)}


def check_jar(obj):
    """Follow the actual waterline, cord fibres and meridian UVs on a reopened jar."""
    from landscape import require
    from pingxi_kiln import SIDES, SPAN, UV
    from townsfolk.check import Surface

    house, = obj.users_collection
    rope, = (item for item in house.objects if item.name.startswith("Rope on rain jar"))
    water, = (item for item in house.objects if item.name.startswith("Collected water"))
    jar, cords, fill = (Surface(part) for part in (obj, rope, water))
    jar.unfolded()
    cords.unfolded()
    jar.separate(cords)
    fill.separate(cords)
    require("water_centre" in water and len(fill.points) == 2 * SIDES, "Incomplete water surface")
    for point in fill.points[-SIDES:]:
        hit, normal, _, distance = jar.tree.find_nearest(point)
        require(distance < .001 and (Vector(point) - hit).dot(normal) < 0, "Exposed edge of the water inside the jar")
    strands = cords.points.reshape(6, -1, 3)
    gaps = [min(jar.tree.find_nearest(p)[3] for p in strand) for strand in strands]
    require(0 < min(gaps) and max(gaps) < .0007, "Loose rope around jar")
    uv = obj.data.uv_layers[UV].uv
    chart = np.empty((len(uv), 2), np.float32)
    uv.foreach_get("vector", chart.ravel())
    rows = (chart[:-2 * SIDES] / SPAN[:2]).reshape(-1, SIDES, 4, 2)
    require(np.allclose(rows[:, -1, 1, 0] - rows[:, 0, 0, 0], 1.) and
            np.allclose(rows[:, 1:, 0], rows[:, :-1, 1]) and np.allclose(rows[1:, :, 0], rows[:-1, :, 3])
            and np.all(rows[:, :, 2] > rows[:, :, 0]), "Split or inverted glaze chart")
    return {"waterline_samples": SIDES, "cord_gaps_mm": [round(1000 * d, 3) for d in gaps]}


def geometry(scene):
    from landscape import ground_at, require, terrain_tree
    from pingxi_cartway import GAUGE, TREAD
    from pingxi_layout import ROUTE, STATIONS, road
    from pingxi_materials import SURFACE_UV
    from townsfolk.check import check as check_residents
    from verify_pingxi_foliage import foliage
    from verify_pingxi_frontage import check as check_frontage

    land = bpy.data.objects["Continuous woodland, footpath and town street"]
    terrain = terrain_tree([land])
    support = terrain.tree
    obstacles = [obj for obj in scene.objects if obj.type == "MESH" and obj != land and
                 not any(m and m.node_tree and any(n.type == "VOLUME_PRINCIPLED" for n in m.node_tree.nodes)
                         for m in obj.data.materials)]
    solids = terrain_tree(obstacles).tree
    errors = []
    collisions = []
    probes = 0
    radius, height = .34, 1.73
    # Keep the old landing and village probes, then sample both paths around
    # the solid plinth. Include points where a body just touches each face.
    terrace = ROUTE["terrace"]
    west = terrace["left"] - radius
    east = terrace["right"] + radius
    near = terrace["near"] - radius
    far = terrace["far"] + radius
    steps = np.unique(np.r_[np.linspace(STATIONS[0, 0] + .38, 36 - .38, 149),
                            np.linspace(35.66, STATIONS[-1, 0] - .34, 1301),
                            STATIONS[1:-1, 0], near, far])
    for y in steps:
        left, right, floor = road(y)
        lo, hi = left + radius, right - radius
        if near < y < far:
            require(lo < west and hi > east, "Pavilion cuts off the path")
            samples = np.r_[np.linspace(lo, west, 6), np.linspace(east, hi, 6)]
        elif y > 35.62:
            samples = np.linspace(lo, hi, 15)
        else:
            samples = lo + (hi - lo) * np.array([.03, .25, .50, .75, .97])
        for x in samples:
            z = ground_at(support, x, y)
            errors.append(abs(z - float(floor)))
            for angle in np.linspace(0, math.tau, 9)[:-1]:
                xx, yy = x + radius * math.cos(angle), y + radius * math.sin(angle)
                expected = float(road(yy)[2])
                require(abs(ground_at(support, xx, yy) - expected) < .025,
                        f"Unstable foot support at {xx:.3f},{yy:.3f}")
                hit = solids.ray_cast(Vector((xx, yy, z + .10)), Vector((0, 0, 1)), height - .10)[0]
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
    jar_contacts, vessels = [], []
    for obj in scene.objects:
        if "jar_foot" in obj:
            x, y, z = obj["jar_foot"]
            delta = ground_at(support, x, y) - z
            require(-.012 < delta < .065, f"Rain jar foot misses the ground by {delta:.3f} m")
            jar_contacts.append(round(delta, 4))
            vessels.append(check_jar(obj))
    require(len(jar_contacts) == 4, "Expected four grounded jars")
    for obj in scene.objects:
        if obj.type == "MESH" and any(m and m.get("scan_uv") == SURFACE_UV for m in obj.data.materials):
            require(obj.data.uv_layers.get(SURFACE_UV) is not None, f"Missing metre UVs on {obj.name}")
    cart = bpy.data.objects["Parked cart on both wheels and its shoe"]
    tires = [child for child in cart.children if child.get("asset_role") == "wheel_tyre"]
    shoe = next(child for child in cart.children if child.name == "Parking shoe")
    require(len(tires) == 2, "Expected both iron tyres on the cart")
    hubs = []
    for tyre in tires:
        transform = cart.matrix_world.inverted() @ tyre.matrix_world
        ring = np.asarray([transform @ v.co for v in tyre.data.vertices])
        require(abs(np.ptp(ring[:, 0]) - TREAD) < 1.e-5, "Wheel print does not match the iron tyre")
        hubs.append(ring.mean(axis=0))
    require(abs(np.linalg.norm(hubs[0] - hubs[1]) - GAUGE) < 1.e-5, "Wheel gauge does not match the ruts")
    contacts = []
    for obj in [*tires, shoe]:
        points = (obj.matrix_world @ v.co for v in obj.data.vertices)
        gap = min(p.z - ground_at(support, p.x, p.y) for p in points)
        require(-.045 < gap < .012, f"{obj.name} misses the ground: {gap:.3f} m")
        contacts.append(round(gap, 4))
    return {"residents": check_residents(scene, obstacles, terrain), "rainwater": rainwater(scene, support, solids),
            "foliage": foliage(scene, support), "street": paving(land),
            "gravel": check_shingle(scene, support), "frontage": check_frontage(scene, support),
            "cart_support_gaps_m": contacts, "probe_count": probes, "body_height_m": height, "body_radius_m": radius,
            "jars": vessels, "jar_foot_embeds_m": jar_contacts, "max_floor_difference_m": round(max(errors), 6),
            "tree_root_embeds_m": root_embeds}


def main():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_pingxi import configure_paths

    configure_paths()
    from blender_packing import verify_textures
    from landscape import require
    from pingxi_layout import ROUTE_PATH, SIZE
    from pingxi_materials import SCANS
    from verify_landmarks import sha, verify_scan_materials

    blend, beauty, report = map(Path, sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    require(scene.camera.name == "Pingxi_woodland_road", "Unexpected camera")
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.scale_length == 1, "Expected metre scale")
    require(not bpy.data.libraries, "Scene has external libraries")
    require(not any(i.source == "FILE" and i.users and not i.packed_file for i in bpy.data.images), "Unpacked texture")
    verify_textures("Cangyun_Pingxi")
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
