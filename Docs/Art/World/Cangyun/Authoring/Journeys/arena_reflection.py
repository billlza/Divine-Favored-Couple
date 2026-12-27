"""Static arena radiance from the ring, with transparent sky and filtered mip levels.

The live silver shell supplies the view vector. Avoid baking the combatants or a
second sun into the reflection. Positions are game metres, +Y up, -Z forward.
"""

from base64 import b64encode
from math import pi

import numpy as np

from book import BASIS, WALK

WIDTH, HEIGHT, LEVELS = 256, 128, 5


def directions():
    # Inverse of dawnUV, at texel centres.
    u = ((np.arange(WIDTH) + 0.5) / WIDTH - 0.45) * (2 * pi)
    v = ((np.arange(HEIGHT) + 0.5) / HEIGHT) * pi
    return np.stack(
        (np.outer(np.sin(v), np.cos(u)), np.outer(np.cos(v), np.ones_like(u)), np.outer(np.sin(v), np.sin(u))),
        axis=-1,
    )


def pyramid(pixels):
    for level in range(LEVELS):
        yield pixels.astype("<f2")
        if level + 1 == LEVELS:
            break
        # Binomial low pass in linear light. Wrap longitude, clamp latitude.
        wide = np.pad(pixels, ((0, 0), (1, 1), (0, 0)), mode="wrap")
        horizontal = sum(w * wide[:, i : i + pixels.shape[1] : 2] for i, w in enumerate((1, 3, 3, 1))) / 8
        high = np.pad(horizontal, ((1, 1), (0, 0), (0, 0)), mode="edge")
        pixels = sum(w * high[i : i + pixels.shape[0] : 2] for i, w in enumerate((1, 3, 3, 1))) / 8


def validate_reflection(item):
    from base64 import b64decode
    from binascii import Error

    center = np.asarray(item["center"], dtype=float)
    if center.shape != (3,) or not np.all(abs(center) < 100) or not 20 <= item["radius"] <= 60:
        raise ValueError("Invalid silver reflection bounds")
    count = sum((WIDTH >> i) * (HEIGHT >> i) * 4 for i in range(LEVELS))
    try:
        payload = b64decode(item["radiance"], validate=True)
    except Error as error:
        raise ValueError("Invalid silver reflection encoding") from error
    if len(payload) != 2 * count:
        raise ValueError("Invalid silver reflection size")
    image = np.frombuffer(payload, "<f2").reshape(-1, 4)
    light = image[:, :3]
    coverage = image[:, 3]
    if (
        not np.isfinite(image).all()
        or np.signbit(image).any()
        or light.max() > 16
        or light.max() <= 0
        or coverage.max() > 1
        or np.any(light[coverage == 0])
    ):
        raise ValueError("Invalid silver reflection pixel")
    full = image[: WIDTH * HEIGHT].reshape(HEIGHT, WIDTH, 4).astype(float)
    if not np.all(full[0, :, 3] == 0) or not np.all(full[-1, :, 3] == 1):
        raise ValueError("Inverted or incomplete silver reflection")
    # Each stored level is rounded once from the original linear radiance.
    # Accept half-precision rounding but reject missing or permuted levels.
    offset = 0
    for level in pyramid(full):
        n = level.shape[0] * level.shape[1]
        if not np.allclose(
            image[offset : offset + n].astype(float), level.reshape(n, 4).astype(float), rtol=0.0015, atol=2.0e-7
        ):
            raise ValueError("Incorrect silver reflection mip chain")
        offset += n


def mean_color(file):
    import bpy

    image = bpy.data.images.load(str(WALK / file), check_existing=False)
    try:
        w, h = image.size
        if not w or not h or image.channels != 4:
            raise ValueError(f"Undecodable arena finish: {file}")
        data = np.empty(w * h * 4, dtype=np.float32)
        image.pixels.foreach_get(data)
        return data.reshape(h, w, 4)[::8, ::8, :3].mean(axis=(0, 1), dtype=np.float64)
    finally:
        bpy.data.images.remove(image)


def palette(materials):
    from surfaces import PALETTE, SCANS

    scans = {}
    colors, lamps = [], []
    for material in materials:
        spec = PALETTE[material.name]
        pigment = np.asarray(spec.pigment, dtype=float)
        if spec.scan:
            file = SCANS[spec.scan][0]
            if file not in scans:
                scans[file] = mean_color(file)
            pigment *= scans[file]
        colors.append(pigment)
        lamps.append(spec.emission)
    return np.array(colors), np.array(lamps)


def bake(scene, lighting):
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    from arena import DUST
    from finale import CENTRE

    stage = scene.objects["Final | two gates and public steps"]
    if not np.allclose(np.array(stage.matrix_world), np.eye(4)):
        raise ValueError("Apply arena geometry transforms before baking the silver")
    geometry = stage.data
    pigment, emission = palette(geometry.materials)
    keep = [f for f in geometry.polygons if geometry.materials[f.material_index].name != "embers"]
    slots = np.array([f.material_index for f in keep])
    tree = BVHTree.FromPolygons([v.co[:] for v in geometry.vertices], [f.vertices[:] for f in keep])
    center = np.array([0, DUST + 1.555, -CENTRE])
    origin = Vector(BASIS.T @ center)
    sun = Vector(BASIS.T @ np.array(lighting["sun"])).normalized()
    raster = np.zeros((HEIGHT * WIDTH, 4), dtype=float)
    rows, tiles, normals, places, direct = [], [], [], [], []
    for j, vector in enumerate(directions().reshape(-1, 3) @ BASIS):
        ray = Vector(vector)
        p, n, face, _ = tree.ray_cast(origin, ray, 90)
        if face is None:
            continue
        if n.dot(ray) > 0:
            n.negate()
        key = max(0.0, n.dot(sun))
        if key and tree.ray_cast(p + 0.002 * n, sun, 95)[0] is not None:
            key = 0.0
        rows.append(j)
        tiles.append(slots[face])
        normals.append(n[:])
        places.append(p[:])
        direct.append(key)
    normal = np.array(normals) @ BASIS.T
    points = np.array(places) @ BASIS.T
    incident = np.outer(direct, lighting["light"]) + np.outer(0.49 + 0.35 * normal[:, 1], lighting["fill"])
    for i, light in enumerate(lighting["lamps"]):
        delta = light[:3] - points
        distance = np.linalg.norm(delta, axis=1)
        cos = np.clip((normal * delta).sum(axis=1) / np.maximum(distance, 1e-5), 0, 1)
        color = lighting["lampColors"][i] if "lampColors" in lighting else lighting["glow"]
        incident += np.outer(cos * light[3] / (1 + distance**2), color)
    raster[rows, :3] = pigment[tiles] * incident / pi + emission[tiles]
    raster[rows, 3] = 1
    image = raster.reshape(HEIGHT, WIDTH, 4)
    if not np.isfinite(image).all() or np.min(image) < 0 or np.max(image) > 16:
        raise ValueError("Invalid radiance in arena reflection")
    payload = b"".join(level.tobytes() for level in pyramid(image))
    return {"center": center.tolist(), "radius": 31.0, "radiance": b64encode(payload).decode("ascii")}
