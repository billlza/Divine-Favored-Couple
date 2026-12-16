"""Interior light admitted by the mouth during speech. Keep the original jaw, teeth and occlusion."""

import numpy as np

from .loom import smooth

SIZE = 512
RAYS = 256


def light_ramp(exposure, depth, *, enamel):
    """A warm indirect floor even in a fully shaded recess. Direct light reveals the crowns."""
    if (exposure.shape != depth.shape or not np.isfinite(exposure).all() or not np.isfinite(depth).all()
            or exposure.min() < 0 or exposure.max() > 1):
        raise ValueError("Invalid oral exposure or distance")
    if enamel:
        amount = smooth(.007, .402, exposure) ** .52
        direct = amount * (.99 - .64 * smooth(.007, .028, depth))
        color = (.018, .0049, .0041) + direct[..., None] * (.567, .503, .414)
        rough = .856 - .424 * direct
    else:
        direct = smooth(.0002, .097, exposure) ** .52
        diffuse = smooth(.047, .004, depth)
        color = (.033, .0041, .0058) + diffuse[..., None] * (.038, .0053, .008) + direct[..., None] * (.073, .014, .018)
        rough = .789 - .271 * direct
    return np.concatenate((color, rough[..., None]), axis=-1)


def triangles(mesh):
    mesh.calc_loop_triangles()
    return np.asarray([f.vertices[:] for f in mesh.loop_triangles], np.int32)


def exposure(tree, points, faces):
    """Count cosine-weighted rays that can leave through the lips, excluding the open neck."""
    from blender_occlusion import hemisphere
    from mathutils import Vector

    a, b, c = points[faces].transpose(1, 0, 2)
    normals = np.zeros_like(points)
    cross = np.cross(b - a, c - a)
    for corner in faces.T:
        np.add.at(normals, corner, cross)
    length = np.linalg.norm(normals, axis=1)
    if not np.isfinite(length).all() or length.min() < 1.e-10:
        raise ValueError("Invalid oral surface normal")
    normals /= length[:, None]
    samples, up = hemisphere(RAYS), Vector((0, 0, 1))
    output = np.zeros(len(points), np.float32)
    for i, (position, normal) in enumerate(zip(points.tolist(), normals.tolist(), strict=True)):
        normal = Vector(normal)
        origin = Vector(position) + .000046 * normal
        turn = up.rotation_difference(normal)
        for sample in samples:
            ray = turn @ sample
            if ray.y < 0 and tree.ray_cast(origin, ray, .125)[0] is None:
                output[i] += 1. / RAYS
    return output


def sampled(face, tongue, teeth):
    """All three meshes use the same head frame and Speak weight."""
    from mathutils.bvhtree import BVHTree

    from .binding import positions

    parts = (face, tongue, teeth)
    base = [positions(obj, shape="Basis") for obj in parts]
    jaw = [positions(obj, shape="Speak") - rest for obj, rest in zip(parts, base, strict=True)]
    topology = [triangles(obj.data) for obj in parts]
    offsets = np.cumsum([0, len(base[0]), len(base[1])])
    faces = np.vstack([ids + offset for ids, offset in zip(topology, offsets, strict=True)]).tolist()
    opening = np.array(face["lip_contour"])
    origin = base[0][opening].mean(axis=0)
    samples = []
    for weight in (0., .50, 1.):
        shape = [a + weight * b for a, b in zip(base, jaw, strict=True)]
        tree = BVHTree.FromPolygons(np.vstack(shape).tolist(), faces, all_triangles=True)
        samples.append([exposure(tree, shape[i], topology[i]) for i in (1, 2)])
    for i, obj in enumerate((tongue, teeth)):
        values = np.stack([v[i] for v in samples])
        yield obj, values, base[i + 1][:, 1] - origin[1]


def coat_interior(obj, shade, *, enamel):
    from lib import texture
    from lib.paths import require
    from surface_image import coat
    from uv_fields import bleed, raster

    mesh = obj.data
    require(len(mesh.uv_layers) == 1, f"Expected one dental chart on {obj.name}")
    layer = mesh.uv_layers.active.uv
    uv = np.empty((len(mesh.loops), 2), np.float32)
    layer.foreach_get("vector", uv.ravel())
    # The portrait stores both halves of the dental arch together on UDIM
    # 1004 and the soft tissue on 1003. USDZ uses one image per material.
    uv[:, 0] -= 3 if enamel else 2
    if not np.isfinite(uv).all() or uv.min() < .001 or uv.max() > .999:
        raise ValueError(f"Wrong oral UV tile on {obj.name}")
    layer.foreach_set("vector", uv.ravel())
    faces = triangles(mesh)
    corners = np.asarray([f.loops[:] for f in mesh.loop_triangles])
    painted = raster(shade, faces, uv[corners], SIZE)
    occupied = np.isfinite(painted[:, :, 0])
    require(occupied.mean() > .53, f"Missing chart islands on {obj.name}")
    bleed(painted, occupied, 6)
    painted[~np.isfinite(painted[:, :, 0])] = (.018, .005, .006, .86)
    material = mesh.materials[0]
    if not enamel:
        # The lips share the original mucosa finish, in another UV domain.
        material = material.copy()
        material.name = "Gums and tongue"
        mesh.materials[0] = material
    coat(material, texture.srgb(painted[:, :, :3]), painted[:, :, 3], repeat=False)
    print(f"{obj.name}: {occupied.mean():.2%} UV coverage, {len(uv):,} corners")


def bake(collection):
    meshes = (collection.objects[name] for name in ("Qingran complexion", "GumsTongue", "Teeth"))
    for obj, samples, depth in sampled(*meshes):
        ivory = obj.name == "Teeth"
        # Favour the open vowel where the player sees the largest area.
        # The dialogue controller attenuates this further during closure.
        admitted = np.average(samples, axis=0, weights=(1, 3, 6))
        coat_interior(obj, light_ramp(admitted, depth, enamel=ivory), enamel=ivory)
