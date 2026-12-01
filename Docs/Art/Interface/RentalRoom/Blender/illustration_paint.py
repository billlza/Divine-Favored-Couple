"""Prepare skin reflectance from the registered 520 portrait. Output is baked to the mesh UVs."""

from pathlib import Path
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[5]
PORTRAIT = ROOT / "LiQingran/Character3D/Deliverables/HeadShoulders_2026-09-30/Preview/Original_Reference.png"


def smooth(lo, hi, a):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def linear(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def srgb(a):
    return np.where(a <= 0.0031308, 12.92 * a, 1.055 * np.maximum(a, 0) ** (1 / 2.4) - 0.055)


def read_rgb(image):
    w, h = image.size
    data = np.empty((h, w, 4), "f")
    image.pixels.foreach_get(data.ravel())
    return data[::-1, :, :3].copy()


def ellipse(x, y, cx, cy, rx, ry, tilt=0):
    return np.hypot((x - cx) / rx, (y - cy - tilt * (x - cx)) / ry)


def skin_study(base):
    source = bpy.data.images.load(str(PORTRAIT), check_existing=False)
    try:
        rgb = read_rgb(source)
    finally:
        bpy.data.images.remove(source)
    if rgb.shape != (640, 780, 3):
        raise ValueError("Expected the registered 780 by 640 portrait crop")
    # Only skin, the vermilion of the lips and the actual lids contribute. Exposed
    # brow and lash hairs remain separate geometry; reflected light comes from the scene.
    y, x = np.indices(rgb.shape[:2], dtype="f")
    ys = [284, 308, 336, 356, 382, 408, 435, 460, 483, 499, 505]
    left = np.interp(y, ys, [392, 358, 343, 341, 344, 351, 360, 380, 408, 445, 450])
    right = np.interp(y, ys, [471, 501, 515, 521, 521, 516, 512, 505, 488, 455, 451])
    hair = np.interp(
        x,
        [338, 354, 374, 391, 413, 425, 442, 451, 465, 486, 503, 518],
        [363, 337, 319, 322, 323, 321, 318, 289, 289, 306, 331, 357],
    )
    skin = smooth(0, 8, x - left) * smooth(0, 8, right - x) * smooth(0, 6, y - hair) * smooth(0, 9, 506 - y)
    eyes = np.minimum(ellipse(x, y, 378, 350, 36, 18, -0.16), ellipse(x, y, 487, 331, 35, 18, -0.19))
    lips = ellipse(x, y, 449, 439, 41, 15, -0.17)
    nose = ellipse(x, y, 449, 394, 27, 23, -0.12)
    clean = linear(rgb)
    # Diffuse-colour input cannot contain the narrow reflected streak on the nose.
    shine = (nose < 1.25) & (clean.min(2) > 0.47) & (rgb.max(2) - rgb.min(2) < 0.19)
    if shine.any():
        patch = clean[354:419, 419:481].copy()
        mask = shine[354:419, 419:481]
        for _ in range(65):
            pad = np.pad(patch, ((1, 1), (1, 1), (0, 0)), mode="edge")
            neighbors = (pad[1:-1, :-2] + pad[1:-1, 2:] + pad[:-2, 1:-1] + pad[2:, 1:-1]) * 0.25
            patch[mask] = neighbors[mask]
        clean[354:419, 419:481] = patch
    luminance = clean @ np.array([0.2126, 0.7152, 0.0722], dtype="f")
    xx = (x - 432) / 97
    yy = (y - 395) / 112
    fields = np.stack([np.ones_like(x), xx, yy, xx * yy, xx * xx, yy * yy], axis=-1)
    use = (
        (skin > 0.8) & (eyes > 1.40) & (lips > 1.45) & (nose > 1.10) & (luminance > 0.26) & (luminance < 0.72)
    )
    if np.count_nonzero(use) < 1000:
        raise ValueError("Too little visible skin for illumination fitting")
    X = fields[use]
    Y = luminance[use]
    weights = np.ones_like(Y)
    for _ in range(4):
        coefficients = np.linalg.lstsq(X * weights[:, None], Y * weights, rcond=None)[0]
        weights = np.minimum(1, 0.055 / np.maximum(np.abs(X @ coefficients - Y), 0.001))
    illumination = np.clip(fields @ coefficients, 0.235, 0.63)
    identity = np.maximum.reduce(
        (1 - smooth(0.97, 1.38, eyes), 1 - smooth(0.92, 1.38, lips), 1 - smooth(0.84, 1.25, nose))
    )
    # Keep natural folds, lip colour and nostril pigment. Remove broad source lighting;
    # outside visible skin the artist's neutral diffuse extends to the whole head and neck.
    response = np.clip(luminance / illumination, 0.035, 1.35) ** (0.51 + 0.45 * identity)
    chroma = clean / np.maximum(0.024, luminance[:, :, None])
    neutral = np.asarray(base)
    strength = skin * smooth(0.026, 0.11, luminance)
    strength = np.maximum(strength, skin * 0.98 * identity)
    color = np.clip(
        (neutral @ np.array([0.2126, 0.7152, 0.0722])) * response[:, :, None] * chroma, 0.008, 0.94
    )
    rgba = np.empty((640, 780, 4), "f")
    rgba[:, :, :3] = srgb(color)
    rgba[:, :, 3] = strength
    return rgba[::-1].copy()


def pigment(head, frame, directory):
    base = (0.635, 0.388, 0.300)
    body = bpy.data.materials["Complexion body"]
    body.diffuse_color = (*base, 1)
    body_shader = body.node_tree.nodes["Principled BSDF"]
    body_shader.inputs["Base Color"].default_value = body.diffuse_color
    body_shader.inputs["Roughness"].default_value = 0.55
    skin = head.data.materials.get("Complexion")
    shader = skin.node_tree.nodes["Principled BSDF"]
    nodes = skin.node_tree.nodes
    links = skin.node_tree.links
    for node in list(nodes):
        if node.type == "TEX_IMAGE" and node.image and node.image.name == "face_albedo.png":
            nodes.remove(node)
    # Bake only the skin mesh. The eye geometry has a separate optical material and UV.
    import bmesh

    target = head.copy()
    target.data = head.data.copy()
    bpy.context.scene.collection.objects.link(target)
    target.modifiers.clear()
    bm = bmesh.new()
    bm.from_mesh(target.data)
    bmesh.ops.delete(
        bm, geom=[f for f in bm.faces if target.data.materials[f.material_index] != skin], context="FACES"
    )
    bm.to_mesh(target.data)
    bm.free()
    data = target.data
    ptr = data.attributes["Original_reference_uv"]
    coord = np.empty((len(data.vertices), 3), "f")
    ptr.data.foreach_get("vector", coord.ravel())
    vi = np.empty(len(data.loops), dtype=np.int32)
    data.loops.foreach_get("vertex_index", vi)
    uv = data.uv_layers.new(name="Skin registration")
    uv.data.foreach_set("uv", coord[vi, :2].astype("f").ravel())
    # Mask rear-facing surface at the same projected coordinates.
    original = frame.local(np.asarray([v.co[:] for v in data.vertices]))
    mask = smooth(-0.055, -0.018, original[:, 1])
    valid = data.color_attributes.new(name="Visible skin", type="FLOAT_COLOR", domain="POINT")
    valid.data.foreach_set("color", np.tile(mask[:, None], (1, 4)).astype("f").ravel())
    prep = skin_study(base)
    # Separate the mask from RGB. Blender's straight-alpha image sampler otherwise
    # premultiplies colours along the edge of the face and produces a dark fringe.
    study = bpy.data.images.new("Dermal sample", 780, 640, alpha=False)
    opacity = bpy.data.images.new("Dermal coverage", 780, 640, alpha=False, is_data=True)
    coverage = np.repeat(prep[:, :, 3:], 4, axis=2)
    coverage[:, :, 3] = 1
    opacity.pixels.foreach_set(coverage.ravel())
    prep[:, :, 3] = 1
    study.pixels.foreach_set(prep.ravel())
    ink = bpy.data.materials.new("Skin bake")
    target.data.materials.clear()
    target.data.materials.append(ink)
    n = ink.node_tree.nodes
    l = ink.node_tree.links
    coordinate = n.new("ShaderNodeUVMap")
    coordinate.uv_map = uv.name

    def sample(image):
        tex = n.new("ShaderNodeTexImage")
        tex.image = image
        tex.extension = "CLIP"
        l.new(coordinate.outputs["UV"], tex.inputs["Vector"])
        return tex.outputs["Color"]

    color_input = sample(study)
    alpha = sample(opacity)
    weight = n.new("ShaderNodeMath")
    weight.operation = "MULTIPLY"
    visibility = n.new("ShaderNodeVertexColor")
    visibility.layer_name = valid.name
    l.new(alpha, weight.inputs[0])
    l.new(visibility.outputs["Color"], weight.inputs[1])
    mix = n.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (*base, 1)
    l.new(weight.outputs[0], mix.inputs[0])
    l.new(color_input, mix.inputs[2])
    em = n.new("ShaderNodeEmission")
    l.new(mix.outputs[0], em.inputs["Color"])
    l.new(em.outputs[0], n.get("Material Output").inputs["Surface"])
    atlas = bpy.data.images.new("QingranPaint.png", 4096, 4096, alpha=False)
    atlas.generated_color = (*base, 1)
    dst = n.new("ShaderNodeTexImage")
    dst.image = atlas
    n.active = dst
    data.uv_layers.active = data.uv_layers["RuntimeUV"]
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.cycles.samples = 1
    bpy.ops.object.bake(type="EMIT", margin=20, use_clear=False, uv_layer="RuntimeUV")
    atlas.filepath_raw = str(directory / atlas.name)
    atlas.file_format = "PNG"
    atlas.save()
    atlas.pack()
    bpy.data.objects.remove(target, do_unlink=True)
    bpy.data.materials.remove(ink)
    bpy.data.images.remove(study)
    bpy.data.images.remove(opacity)
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = atlas
    mapped = nodes.new("ShaderNodeUVMap")
    mapped.uv_map = "RuntimeUV"
    links.new(mapped.outputs["UV"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.52
    shader.inputs["Specular IOR Level"].default_value = 0.32
