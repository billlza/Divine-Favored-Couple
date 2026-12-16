"""First night in the hut. Separate cold lips, silt and drops from the dry portrait."""

import numpy as np

from .loom import smooth

NAME = "RainDust.png"
WATER = "RainFilm.png"
RELIEF = "RainFilmNormal.png"
CHILLED = "RainPorcelain.png"

# Millimetres from the bridge of the nose. Each channel washes a narrow
# trail out of the silt. A heavier bead gathers at its lower end.
RUNOFF = ((-41.5, .048, .91, -38.), (-33., .071, .57, -29.), (37., -.069, .68, -44.))


def sediment(x, z, cells, scale):
    """Smooth random clumps in the portrait's millimetre coordinates, continuous across UV seams."""
    u, v = x / scale, z / scale
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = smooth(0, 1, u - i), smooth(0, 1, v - j)

    def row(k):
        return (1 - a) * cells[k % len(cells), i % len(cells)] + a * cells[k % len(cells), (i + 1) % len(cells)]

    return (1 - b) * row(j) + b * row(j + 1)


def weather(x, z):
    """Skin attenuation and residual water depth in local millimetres, independent of the UV chart."""
    cells = np.random.default_rng(1611).uniform(-1, 1, size=(3, 256, 256))
    stain = sediment(x, z, cells[0], 3.4)
    grit = sediment(x, z, cells[1], .93)
    fleck = sediment(x, z, cells[2], .412)
    value = np.zeros_like(x, dtype=np.float64)
    # Centre, half length, half width, slope, amount. There is more on her right cheek.
    streaks = ((-40, -26, 14, 4.6, -.52, .42), (-45, -18, 10, 1.84, -.43, .31),
               (-31, -31, 4, 1, -.55, .44), (37, -34, 13, 4.3, .31, .32),
               (48, -25, 7, 1.1, .64, .31), (9, -78, 8, 3.4, .11, .21),
               (-27, 35, 13, 4.1, -.31, .38), (31, 38, 12, 3.1, .46, .28))
    for cx, cz, long, thin, slope, amount in streaks:
        u = x - cx
        v = z - cz - slope * u + 1.82 * stain + .56 * grit
        value += amount * np.exp(-(u / long) ** 2 - (v / thin) ** 2)
    earth = np.clip(value * (1.04 + .64 * stain + .62 * grit + .53 * fleck), 0, .81)
    # Narrow clean rivulets through the wet silt. Keep their course independent
    # of the UV chart and of the size of the texture being baked.
    depth = np.zeros_like(value)
    for centre, lean, width, bottom in RUNOFF:
        trace = x - centre - lean * z + .43 * stain + .14 * grit
        earth *= 1 - .72 * np.exp(-(trace / width) ** 2)
        film = np.exp(-(trace / width) ** 2) * smooth(-8., -14., z) * smooth(bottom - 1., bottom + 5., z)
        depth += film * (.075 + .031 * stain)
        bulb = ((x - centre - lean * z) / (width * 1.72)) ** 2 + ((z - bottom) / (width * 2.36)) ** 2
        depth += .69 * width * np.maximum(0., 1. - bulb)
    # Small drops at the temple and by the hairline. Do not put highlights in the colour map.
    for cx, cz, size in ((-46., -21., .81), (-39., -44., .56), (43., -17., .68), (32., -39., .62),
                         (19., 27., .94), (-21., 24., .72), (29., -27., .85), (-8., -26., .52)):
        bulb = ((x - cx) / size) ** 2 + ((z - cz) / (1.37 * size)) ** 2
        depth += .41 * size * np.maximum(0., 1. - bulb)
    under_eye = np.exp(-((np.abs(x) - 31) / 11) ** 2 - ((z + 9) / 4.3) ** 2)
    colour = 1 - earth[:, None] * (.678, .775, .837) - under_eye[:, None] * (.051, .134, .089)
    return colour, depth


def water_normal(depth, point):
    """Normal of the thin water layer in the face's tangent frame, allowing for UV stretch and skew.

    Pixels are top down, so the neighbour above is in the direction of increasing V.
    A discontinuity in face position marks a seam where central differences are invalid.
    """
    normal = np.zeros((*depth.shape, 3), dtype=np.float32)
    normal[:, :, 2] = 1
    row, col = np.nonzero(depth)
    if (row == 0).any() or (row == depth.shape[0] - 1).any() or (col == 0).any() or (col == depth.shape[1] - 1).any():
        raise ValueError("Water crossed the portrait tile boundary")
    u = point[row, col + 1] - point[row, col - 1]
    v = point[row - 1, col] - point[row + 1, col]
    du = depth[row, col + 1] - depth[row, col - 1]
    dv = depth[row - 1, col] - depth[row + 1, col]
    width = np.linalg.norm(u, axis=1)
    valid = np.isfinite(width) & (width > .001) & (width < 2.)
    tangent = np.zeros_like(u)
    tangent[valid] = u[valid] / width[valid, None]
    along = (v * tangent).sum(axis=1)
    across = np.linalg.norm(v - along[:, None] * tangent, axis=1)
    valid &= np.isfinite(across) & (across > .001) & (across < 2.) & (np.abs(along) < 2.)
    x = du[valid] / width[valid]
    y = (dv[valid] - along[valid] * x) / across[valid]
    rays = np.column_stack((-x, -y, np.ones_like(x)))
    normal[row[valid], col[valid]] = rays / np.linalg.norm(rays, axis=1, keepdims=True)
    return normal


def cold_lips(pigment, distance):
    """Reduce the red of the vermilion without losing the fine crease or colouring the teeth.

    The oval limits the operation to the mouth. The ratio of green to red
    distinguishes the vermilion from the skin, even at the shaded corners.
    """
    if (pigment.shape != (*distance.shape, 3) or not np.isfinite(pigment).all()
            or np.any((pigment < 0) | (pigment > 1)) or not np.isfinite(distance).all() or np.any(distance < 0)):
        raise ValueError("Invalid lip reflectance or distance from the contour")
    red = pigment[..., 0]
    ratio = pigment[..., 1] / np.maximum(red, .001)
    colour = smooth(.49, .25, ratio) * smooth(1., .60, distance) * smooth(.02, .18, red)
    pale = np.minimum(1., red[..., None] * (1.37, .663, .562))
    return pigment + (.944 * colour)[..., None] * (pale - pigment)


def shelter_colour(head, points, maps):
    """Give only the shelter material its own albedo. Keep the common UVs, normals and roughness."""
    import bpy
    from lib import texture
    from lib.paths import require

    from .binding import positions
    from .complexion import half_resolution_mask
    from .surfaces import read_data, write_data

    face = bpy.data.materials["Complexion"]
    source, = face.node_tree.nodes["Principled BSDF"].inputs["Base Color"].links
    node = source.from_node
    require(node.image.name == face["albedoMap"] == "Porcelain.png", "Missing dry portrait")
    origin = positions(head, shape="Basis")[list(head["lip_contour"])].mean(axis=0) * 1000
    distance = np.full(points.shape[:2], 2., dtype=np.float32)
    chart = np.isfinite(points).all(axis=2)
    distance[chart] = np.minimum(2., np.linalg.norm((points[chart] - origin) / (29., 23., 13.), axis=1))
    albedo = read_data(maps / node.image.name)[:, :, :3]
    require(albedo.shape[:2] == tuple(2 * n for n in distance.shape), "Wrong mouth sample ratio")
    rows = np.flatnonzero((distance < 1).any(axis=1))
    require(len(rows) > 0, "No mouth samples")
    first, stop = max(0, int(rows[0]) * 2 - 1), min(len(albedo), int(rows[-1]) * 2 + 3)
    depth = half_resolution_mask(distance, first, stop)
    local = depth < 1.
    strip = albedo[first:stop]
    dry = texture.linear(strip[local])
    pale = cold_lips(dry, depth[local])
    require(np.count_nonzero(pale[:, 1] - dry[:, 1] > .065) > 2000, "No colour change on the exposed lip")
    strip[local] = texture.srgb(pale)
    write_data(maps / CHILLED, albedo)
    node.image = bpy.data.images.load(str(maps / CHILLED), check_existing=False)
    node.image.colorspace_settings.name = "sRGB"
    require(node.image.name == CHILLED and tuple(node.image.size) == albedo.shape[:2], "Incomplete shelter albedo")
    face["albedoMap"] = CHILLED


def bake(head, directory, maps, side=2048):
    """Rasterise the skin coordinates into UV space. Exclude the body tile and the inside of the mouth."""
    from lib import texture
    from lib.paths import require

    from .binding import positions
    from .surfaces import write_data

    surface = head.data
    require(all(face.loop_total == 3 for face in surface.polygons), "Expected the triangulated portrait")
    vertices = np.empty(len(surface.loops), np.int32)
    uv = np.empty((len(vertices), 2), np.float32)
    slots = np.empty(len(surface.polygons), np.int32)
    surface.loops.foreach_get("vertex_index", vertices)
    surface.uv_layers.active.uv.foreach_get("vector", uv.ravel())
    surface.polygons.foreach_get("material_index", slots)
    points = positions(head)[vertices].reshape(-1, 3, 3)
    uv = uv.reshape(-1, 3, 2) * side - .5
    centre = points.mean(axis=1)
    selected = (slots == 0) & (centre[:, 1] < -.044) & (centre[:, 2] > 1.45) & (centre[:, 2] < 1.63)
    rgb = np.ones((side, side, 3), np.float32)
    samples, pixels = [], []
    for triangle, coords in zip(points[selected], uv[selected], strict=True):
        a, b, c = coords
        basis = np.column_stack((b - a, c - a))
        if abs(np.linalg.det(basis)) < .00001:
            continue
        x0, y0 = np.maximum(0, np.floor(coords.min(axis=0)).astype(int))
        x1, y1 = np.minimum(side, np.ceil(coords.max(axis=0)).astype(int) + 1)
        y, x = np.mgrid[y0:y1, x0:x1]
        u, v = np.linalg.inv(basis) @ (np.stack((x, y)).reshape(2, -1) - a[:, None])
        use = (u >= 0) & (v >= 0) & (u + v <= 1)
        a, b, c = triangle
        xyz = a + (b - a) * u[use, None] + (c - a) * v[use, None]
        samples.append(xyz)
        pixels.append(np.column_stack((side - 1 - y.ravel()[use], x.ravel()[use])))
    require(samples, "No skin on the weathering chart")
    xyz = np.concatenate(samples)
    row, column = np.concatenate(pixels).T
    colour, water = weather(xyz[:, 0] * 1000, (xyz[:, 2] - 1.558) * 1000)
    rgb[row, column] = colour
    require(.15 < rgb.min() < .7 and np.mean(rgb < .98) > .0001, "Facial dust failed to cover the portrait UVs")
    write_data(directory / NAME, texture.srgb(rgb))
    depth = np.zeros((side, side), dtype=np.float32)
    # Limit the water to the cheeks. Coordinates behind the lips can share the same projection.
    depth[row, column] = np.where(xyz[:, 1] < -.06, water, 0.)
    points = np.full((side, side, 3), np.nan, dtype=np.float32)
    points[row, column] = xyz * 1000
    shelter_colour(head, points, maps)
    normal = water_normal(depth, points)
    require(.4 < depth.max() < .9 and normal[:, :, 2].min() < .92, "Missing rain beads or normals")
    mask = smooth(.007, .072, depth)
    (directory / WATER).write_bytes(texture.png(texture.quantized(mask)))
    write_data(directory / RELIEF, .5 + normal * .5)


def bind(directory):
    """Cycles can multiply maps in the shader. The live scene binds the identical extra map by name."""
    import bpy

    material = bpy.data.materials["Complexion"]
    tree = material.node_tree
    base = tree.nodes["Principled BSDF"].inputs["Base Color"]
    source, = base.links
    dust = tree.nodes.new("ShaderNodeTexImage")
    dust.image = bpy.data.images.load(str(directory / NAME), check_existing=True)
    dust.location = (-820, 806)
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.location = (-360, 505)
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    tree.links.new(source.from_socket, mix.inputs[1])
    tree.links.new(dust.outputs["Color"], mix.inputs[2])
    tree.links.new(mix.outputs["Color"], base)
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Coat IOR"].default_value = 1.333
    shader.inputs["Coat Roughness"].default_value = .128
    film = tree.nodes.new("ShaderNodeTexImage")
    film.image = bpy.data.images.load(str(directory / WATER), check_existing=True)
    film.image.colorspace_settings.name = "Non-Color"
    film.location = (-825, -661)
    tree.links.new(film.outputs["Color"], shader.inputs["Coat Weight"])
    beads = tree.nodes.new("ShaderNodeTexImage")
    beads.image = bpy.data.images.load(str(directory / RELIEF), check_existing=True)
    beads.image.colorspace_settings.name = "Non-Color"
    beads.location = (-825, -1002)
    normal = tree.nodes.new("ShaderNodeNormalMap")
    normal.location = (-390, -724)
    tree.links.new(beads.outputs["Color"], normal.inputs["Color"])
    tree.links.new(normal.outputs["Normal"], shader.inputs["Coat Normal"])
