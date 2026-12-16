"""Local contact shade for the skinned figure. Keep the full precision in the master."""
import numpy as np

ATTRIBUTE = "Ambient occlusion"
RAYS = 48


def soften(positions, edges, shade):
    """Filter within one connected surface. Work on the fraction of open sky,
    with a quadratic mean so a hidden triangle cannot draw a black notch in a seam.
    """
    if not np.isfinite(shade).all() or shade.min() < 0 or shade.max() > 1:
        raise ValueError("Invalid surface occlusion")
    a, b = edges.T
    length2 = np.sum((positions[a] - positions[b]) ** 2, axis=1)
    # Stronger local smoothing at closely spaced rows than across a wide pleat.
    weight = 1. / (1. + length2 / .009**2)

    def totals(indices, values):
        return np.bincount(indices, weights=values, minlength=len(shade))

    total = totals(a, weight) + totals(b, weight)
    if np.any(total <= 0) or not np.isfinite(total).all():
        raise ValueError("Detached or invalid point on the receiving surface")
    light = (1. - shade.astype(np.float64)) ** 2
    for _ in range(3):
        # Changes measured against the current point preserve a constant field exactly.
        difference = weight * (light[b] - light[a])
        light += .54 * (totals(a, difference) - totals(b, difference)) / total
    return 1. - np.sqrt(light)


def sample(objects, *, blockers=()):
    """Trace from the receivers in input order. Other meshes cast shade without emitting rays."""
    import bpy
    from blender_occlusion import occlusion
    from lib.paths import require
    from mathutils.bvhtree import BVHTree

    from .binding import positions

    graph = bpy.context.evaluated_depsgraph_get()
    points, normals, faces, below_hem = [], [], [], []
    offset = 0
    require(len(objects) > 0, "Missing contact receivers")
    for index, obj in enumerate((*objects, *blockers)):
        live = obj.evaluated_get(graph)
        mesh = live.data
        require(len(mesh.vertices) == len(obj.data.vertices) and np.allclose(live.matrix_world, np.eye(4), atol=1.e-6),
                f"Unexpected transform or topology on {obj.name}")
        p = positions(live)
        if index < len(objects):
            n = np.empty(p.shape, dtype=np.float32)
            mesh.vertices.foreach_get("normal", n.ravel())
            normals.append(n)
            below_hem.append(np.full(len(p), obj.name.startswith("Tailored shoe_")))
        mesh.calc_loop_triangles()
        indices = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", indices.ravel())
        points.append(p)
        faces.append(indices + offset)
        offset += len(p)
    xyz = np.concatenate(points)
    tree = BVHTree.FromPolygons(xyz.tolist(), np.concatenate(faces).tolist(), all_triangles=True)
    directions, feet = np.concatenate(normals), np.concatenate(below_hem)
    xyz = xyz[:len(directions)]
    result = np.empty(len(xyz), dtype=np.float32)
    # The draped skirt is several handbreadths away from the ankle. Use a
    # larger reach there than at the neckline or the edges of the sleeves.
    for mask, radius in ((feet, .44), (~feet, .14)):
        if np.any(mask):
            result[mask] = occlusion(tree, xyz[mask], directions[mask], radius=radius, offset=.00062, count=RAYS)
    return result


def covered_rays(owners, fraction, alpha, vertices, rays):
    """Area covered per skin vertex, measured over all rays including open sky."""
    if (owners.ndim != 1 or owners.dtype.kind not in "iu" or fraction.shape != owners.shape
            or alpha.shape != owners.shape or not np.all((fraction >= 0.) & (fraction <= 1.))
            or not np.all((alpha >= 0.) & (alpha <= 1.)) or rays < 1 or vertices < 1
            or not np.all((owners >= 0) & (owners < vertices))):
        raise ValueError("Invalid hair coverage samples")
    if np.bincount(owners, minlength=vertices).max() > rays:
        raise ValueError("Multiple hits per hair ray")
    covered = alpha * (1. - fraction) ** 1.46
    return np.bincount(owners, weights=covered, minlength=vertices) / rays


def canopy(collection, face):
    """Estimate the portion of the sky covered by the short locks above the face.

    These locks are fixed to the same bone as the forehead. Use the foremost
    intersection of each ray and its actual atlas coverage, never an opaque
    rectangle. Long hair and loose strands move independently and stay out.
    """
    import bpy
    from blender_occlusion import hemisphere
    from lib import fit
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from . import dermis
    from .binding import positions

    triangles, charts = [], []
    for name in ("Swept forelocks", "Temple sweep", "Falling sidelocks"):
        obj = collection.objects[name]
        mesh = obj.data
        if not mesh.materials or any(mat["albedoMap"] != "Forelock.png" for mat in mesh.materials):
            raise ValueError(f"Unexpected hair atlas on {name}")
        mesh.calc_loop_triangles()
        ids = np.asarray([tuple(tri.vertices) for tri in mesh.loop_triangles])
        loops = np.asarray([tuple(tri.loops) for tri in mesh.loop_triangles])
        image = np.empty((len(mesh.loops), 2), np.float32)
        mesh.uv_layers.active.uv.foreach_get("vector", image.ravel())
        charts.append(image[loops])
        triangles.append(positions(obj)[ids])
    cards = np.concatenate(triangles)
    corners = np.arange(cards.size // 3).reshape(-1, 3)
    tree = BVHTree.FromPolygons(cards.reshape(-1, 3).tolist(), corners.tolist(), all_triangles=True)
    radius = .050
    samples = hemisphere(RAYS)
    up = Vector((0., 0., 1.))
    hits = []
    for vertex in face.data.vertices:
        if tree.find_nearest(vertex.co, radius)[0] is None:
            continue
        origin = vertex.co + vertex.normal * .0004
        rotation = up.rotation_difference(vertex.normal)
        for sample in samples:
            hit, _, triangle, distance = tree.ray_cast(origin, rotation @ sample, radius)
            if hit is not None:
                hits.append((vertex.index, triangle, distance, *hit))
    if not hits:
        raise ValueError("No brow under the fringe")
    data = np.array(hits)
    indices = data[:, 1].astype(int)
    weight = fit.barycentric(data[:, 3:], *cards[indices].transpose(1, 0, 2))
    uv = np.einsum("ij,ijk->ik", weight, np.concatenate(charts)[indices])
    atlas = bpy.data.images["Forelock.png"]
    width, height = atlas.size
    pixels = np.empty((height, width, 4), dtype=np.float32)
    atlas.pixels.foreach_get(pixels.ravel())
    coverage = dermis.filtered(pixels[::-1, :, 3], uv)
    result = covered_rays(data[:, 0].astype(int), data[:, 2] / radius, coverage, len(face.data.vertices), RAYS)
    if result.max() < .1:
        raise ValueError("Missing fringe coverage")
    return result


def receivers(collection):
    """Exclude ornaments and sparse hair. Keep the dense weave of the outer skirt.

    Gauze coverage never drops below 70% and the same surface wears
    opaque linen in town. Its pleats need contact shade in both outfits.
    """
    def visible(obj):
        if obj["group"] == "ornaments":
            return False
        if obj["group"] == "hair":
            return not any(m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].is_linked for m in obj.data.materials)
        return True

    return [obj for obj in collection.objects if obj.type == "MESH" and visible(obj)]


def bake(collection, rig):
    """Sample both stride extremes. Prefer the most open pose so moving layers
    cannot leave a dark silhouette on their neighbours when they separate.
    """
    import bpy
    from lib.paths import require

    from .binding import positions

    stage = bpy.context.scene
    start, action = stage.frame_current, rig.animation_data.action
    objects = receivers(collection)
    try:
        values = [sample(objects)]
        rig.animation_data.action = bpy.data.actions["Qingran walking"]
        for frame in (8, 23):
            stage.frame_set(frame)
            values.append(sample(objects))
    finally:
        rig.animation_data.action = action
        stage.frame_set(start)
    field = .78 * np.min(values, axis=0) + .22 * np.mean(values, axis=0)
    require(field.max() > .6 and np.std(field) > .03, "Flat garment occlusion")
    first = 0
    for obj in objects:
        last = first + len(obj.data.vertices)
        if obj.name == "Qingran complexion":
            fringe = canopy(collection, obj)
            # Filter the fraction of the sky still visible after the opaque pass.
            field[first:last] += (1. - field[first:last]) * fringe
        elif obj["group"] in ("innerRobe", "outerRobe") or obj.active_material["surface"] == "eye":
            # The wet lower lid is very close to the globe. Smooth the sampled
            # light along the globe itself, never across the gap onto the lid.
            edges = np.empty((len(obj.data.edges), 2), dtype=np.int32)
            obj.data.edges.foreach_get("vertices", edges.ravel())
            field[first:last] = soften(positions(obj), edges, field[first:last])
        channel = obj.data.attributes.new(ATTRIBUTE, "FLOAT", "POINT")
        require(channel.name == ATTRIBUTE, f"Duplicated contact channel on {obj.name}")
        channel.data.foreach_set("value", field[first:last])
        first = last
    print(f"Contact shade: {first:,} vertices × {len(values)} poses × {RAYS} rays", flush=True)
