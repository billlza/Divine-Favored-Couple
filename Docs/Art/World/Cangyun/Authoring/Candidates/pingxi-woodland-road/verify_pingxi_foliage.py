"""Check the real placement matrices, UV islands and bending weights on the saved flora."""

import bpy
import numpy as np
from landscape import ground_at, require, terrain_tree
from mathutils.bvhtree import BVHTree
from pingxi_herb_maps import GUTTER, PIN, SPAN, UV
from pingxi_layout import MORNING_SUN, ROUTE, WOODLAND, road


def blades(obj):
    mesh = obj.data
    corners = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    chart = np.empty((len(corners), 2), np.float32)
    mesh.uv_layers[UV].uv.foreach_get("vector", chart.ravel())
    chart *= 4 / np.asarray(SPAN[:2])
    cells = np.floor(chart).astype(int)
    faces = cells.reshape(-1, 4, 2)
    require(np.all(faces == faces[:, :1]), f"Leaf crosses a tile at {obj.name}")
    local = chart - cells
    require(local.min() > GUTTER - 1e-5 and local.max() < 1 - GUTTER + 1e-5, f"Missing gutter on {obj.name}")
    start = np.flatnonzero(np.all(np.abs(local - GUTTER) < 1e-5, axis=1))
    require(len(start) and np.all(start % 4 == 0), f"Incomplete leaf at {obj.name}")
    pins = np.empty(len(mesh.vertices), np.float32)
    mesh.attributes[PIN].data.foreach_get("value", pins)
    require(pins.min() >= 0 and pins.max() <= 1, f"Invalid pin weight on {obj.name}")
    root = corners[np.abs(local[:, 1] - GUTTER) < 1e-5]
    tips = corners[np.abs(local[:, 1] - (1 - GUTTER)) < 1e-5]
    require(len(tips) > 0 and np.all(pins[root] == 1), f"Loose leaf at {obj.name}")
    if obj["asset_role"] == "leaf_litter":
        require(np.all(pins == 1), f"Moving litter at {obj.name}")
    else:
        require(np.all(pins[tips] < 1), f"Rigid leaf at {obj.name}")
    return corners, local, start, set(map(tuple, np.unique(cells, axis=0)))


def foliage(scene, support):
    """Recover the root at the base of every individual UV island on the saved meshes."""

    tiles, roots, fallen = set(), [], []
    for obj in scene.objects:
        if obj.type != "MESH" or UV not in obj.data.uv_layers:
            continue
        mesh = obj.data
        corners, local, start, ids = blades(obj)
        tiles.update(ids)
        if obj["asset_role"] == "leaf_litter":
            # Probe the middle of each curled leaf using its actual height, independent of the road grade.
            ids = np.unique(corners[np.isclose(local[:, 0], .5) & (np.abs(local[:, 1] - .5) < .13)])
            require(len(ids) == 2 * len(start), f"Missing midribs on {obj.name}")
            for index in ids:
                x, y, z = obj.matrix_world @ mesh.vertices[index].co
                fallen.append(z - ground_at(support, x, y))
        else:
            for corner in start:
                first, following = corners[corner], corners[corner + 3]
                p = mesh.vertices[following].co
                if local[corner + 3, 0] > .75:  # Two-sided distant blade with no centre vertex.
                    p = .5 * (mesh.vertices[first].co + p)
                x, y, z = obj.matrix_world @ p
                roots.append(ground_at(support, x, y) - z)
    require(tiles == {(u, v) for u in range(4) for v in range(4)}, "Missing foliage tile")
    require(roots and min(roots) > .003 and max(roots) < .035, "Floating leaf root")
    require(fallen and min(fallen) >= 0 and max(fallen) < .002, "Floating or buried fallen leaf")
    return {"tiles": len(tiles), "rooted": len(roots), "min_embed_mm": round(1000 * min(roots), 3),
            "fallen": len(fallen) // 2, "max_litter_midrib_mm": round(1000 * max(fallen), 3),
            "canopy": canopy(scene), "woodland": woodland(scene)}


def coordinates(mesh):
    xyz = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", xyz.ravel())
    return xyz


def canopy(scene):
    """Check all placed boughs, including the wood and leaves inside instanced collections."""
    trees = [o for o in scene.objects if o.get("asset_role") == "hero_tree"]
    sockets = terrain_tree(trees).tree
    templates, heights, junctions = {}, [], []
    total = 0
    for obj in scene.objects:
        if obj.get("asset_role") != "elm_spray":
            continue
        source = obj.instance_collection
        require(source and obj.instance_type == "COLLECTION", f"Missing spray on {obj.name}")
        if source not in templates:
            wood, = (o for o in source.objects if o.get("asset_role") == "elm_twigs")
            laminae, = (o for o in source.objects if o.get("asset_role") == "elm_leaves")
            corners, _, start, _ = blades(laminae)
            stem = terrain_tree([wood]).tree
            leaves = coordinates(laminae.data)
            roots = leaves[corners[start + 3]]
            require(max(stem.find_nearest(p)[3] for p in roots) < .003, "Detached leaf on the elm")
            timber = coordinates(wood.data)
            require(np.linalg.norm(timber[:6].mean(axis=0)) < .0005, "Twig does not meet its placement origin")
            templates[source] = (len(start), np.vstack((leaves, timber)))
        count, vertices = templates[source]
        total += count
        matrix = np.asarray(obj.matrix_world)
        junctions.append(sockets.find_nearest(obj.matrix_world.translation)[3])
        x, y, z = (vertices @ matrix[:3, :3].T + matrix[:3, 3]).T
        left, right, floor = road(y)
        # Include a wider margin than the peak sideways displacement in wind.
        above = np.maximum(left - x, x - right) < .096
        if above.any():
            heights.append((z - floor)[above].min())
    require(len(templates) == 5 and len(junctions) == 324 and max(junctions) < .0001, "Missing twig or broken joint")
    require(heights and min(heights) > 1.86, "Low foliage across the footpath")
    return {"sprays": len(junctions), "blades": total, "min_height_m": round(float(min(heights)), 4),
            "max_joint_gap_mm": round(1000 * max(junctions), 5)}


def limbs(mesh):
    """Recover each closed tube independently. Its overlap with the trunk at the fork is intentional."""
    pending = {}
    neighbours = {}
    for face in mesh.polygons:
        if face.material_index == 1:
            pending[face.index] = tuple(face.vertices)
            for i in face.vertices:
                neighbours.setdefault(i, set()).add(face.index)
    points = [vertex.co for vertex in mesh.vertices]
    while pending:
        stack = {min(pending)}
        faces = []
        while stack:
            face = stack.pop()
            if face in pending:
                vertices = pending.pop(face)
                faces.append(vertices)
                for i in vertices:
                    stack.update(neighbours.pop(i, ()))
        tube = BVHTree.FromPolygons(points, faces)
        for i, j in tube.overlap(tube):
            require(not set(faces[i]).isdisjoint(faces[j]), f"Folded branch on {mesh.name}")
        yield tube


def branch_contacts(obj):
    """Check the opaque part of the stem, which sits to one side of the centre of each card."""
    mesh = obj.data
    material = mesh.materials[0]
    require(material.get("walk_cutout") and material.get("walk_attachment") == PIN, f"No wind anchor on {obj.name}")
    u, v = material["stem_uv"]
    image, = (n.image for n in material.node_tree.nodes if n.type == "TEX_IMAGE")
    width, height = image.size
    require((width, height) == (1536, 1024), "Unexpected spray dimensions")
    alpha = image.pixels[(int(height * v) * width + int(width * u)) * 4 + 3]
    require(alpha > .80, "The bough is attached by a transparent texel")
    uv = mesh.uv_layers["Branch spray"].uv
    masks = mesh.attributes[PIN].data
    leaves = [f for f in mesh.polygons if f.material_index == 0]
    trunk, *branches = limbs(mesh)
    require(branches and leaves and len(leaves) % (2 * len(branches)) == 0, "Unexpected bough topology")
    require(all(arm.overlap(trunk) for arm in branches), f"Detached branch on {obj.name}")
    shoots = len(leaves) // (2 * len(branches))
    require((len(branches), shoots) in ((18, 5), (19, 4)), f"Unexpected branch count on {obj.name}")
    for i, (a, b) in enumerate(zip(leaves[::2], leaves[1::2], strict=True)):
        require(len(a.vertices) == len(b.vertices) == 4 and a.vertices[3] == b.vertices[0] and a.vertices[2] == b.vertices[1],
                f"Broken branch on {obj.name}")
        for face, low, high in ((a, v, .5), (b, .5, 1.)):
            actual = [uv[i].vector[:] for i in face.loop_indices]
            require(np.allclose(actual, [(0., low), (1., low), (1., high), (0., high)]), f"Rotated leaf texture on {obj.name}")
        pins = [masks[i].value for i in [*a.vertices, b.vertices[2], b.vertices[3]]]
        require(np.allclose(pins, [1., 1., .74, .74, 0., 0.]), f"Branch comes loose in the wind on {obj.name}")
        point = mesh.vertices[a.vertices[0]].co.lerp(mesh.vertices[a.vertices[1]].co, u)
        near, normal, _, gap = branches[i // shoots].find_nearest(point)
        require(near is not None and gap < .09 and (point - near).dot(normal) <= .00003, f"Detached bough at {point} on {obj.name}")
    return len(leaves) // 2


def opening_axis(scene):
    """Recover the light direction from the reopened scene, not the planting transforms."""
    lights = [obj for obj in scene.objects if obj.type == "LIGHT" and obj.data.type == "SUN"]
    require(len(lights) == 1, "Expected a single morning sun")
    sun = np.asarray(lights[0].matrix_world)[:3, 2]
    require(np.allclose(sun, MORNING_SUN / np.linalg.norm(MORNING_SUN), atol=1e-6), "Sun direction differs from the street")
    direction = sun[:2] / np.linalg.norm(sun[:2])
    return direction, np.array([-direction[1], direction[0]])


def woodland(scene):
    """Recover the actual base rings from evaluated instances, after scale, yaw and placement."""
    slopes = [o for o in scene.objects if o.get("asset_role") in ("walk_surface", "field_ridge", "return_slope")]
    terrain = terrain_tree(slopes).tree
    rings, depths, sprays = {}, [], {}
    direction, across = opening_axis(scene)
    start = np.array([ROUTE["spawn"]["x"], ROUTE["spawn"]["distance"]])
    elms, margins = {}, []
    for placement in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = placement.object
        if not placement.is_instance or obj.get("asset_role") not in ("tree_template", "leaf_sprays"):
            continue
        key = obj.original.name
        if key not in rings:
            if obj.get("asset_role") == "leaf_sprays":
                sprays[key] = branch_contacts(obj)
            points = coordinates(obj.data)
            if placement.parent and placement.parent.original.name == WOODLAND:
                elms[key] = points
            foot = points[points[:, 2] < points[:, 2].min() + .145]
            require(len(foot) in (6, 9), f"Missing trunk on {key}")
            rings[key] = foot
        matrix = np.asarray(placement.matrix_world)
        bottom = rings[key] @ matrix[:3, :3].T + matrix[:3, 3]
        depths.append(min(ground_at(terrain, x, y) - z for x, y, z in bottom))
        if key in elms and (matrix[:2, 3] - start) @ direction > 0:
            crown = elms[key] @ matrix[:2, :3].T + matrix[:2, 3]
            sides = (crown - start) @ across
            # Opposite signs at the two extremes put a branch across the opening.
            margins.append(max(sides.min(), -sides.max()))
    require(len(elms) == 3 and margins and min(margins) >= .649, "The elm canopy shades the landing")
    require(len(rings) == 9 and depths and min(depths) > .03, "Exposed root ring on a hillside")
    require(len(sprays) == 6 and sorted(sprays.values()) == [76] * 3 + [90] * 3, "Incomplete grove or hill crowns")
    return {"trees": len(depths), "min_trunk_burial_mm": round(float(min(depths)) * 1000, 3),
            "sun_gap_mm": round(float(min(margins)) * 1000, 3),
            "boughs_per_prototype": dict(sorted(sprays.items()))}
