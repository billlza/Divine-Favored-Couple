"""UV surfaces common to the game, packed Blender review and portable USD stage."""

from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from workshop import MAT, material


def tile(name, rgb, *, normal=False, coverage=None):
    height, width, count = rgb.shape
    if count != 3 or not np.isfinite(rgb).all() or rgb.min() < 0 or rgb.max() > 1:
        raise ValueError(f"Invalid RGB atlas {name}")
    rgba = np.ones((height, width, 4), np.float32)
    rgba[:, :, :3] = rgb
    if coverage is not None:
        if normal or coverage.shape != (height, width) or not np.isfinite(coverage).all() or coverage.min() < 0 or coverage.max() > 1:
            raise ValueError(f"Invalid coverage on {name}")
        rgba[:, :, 3] = coverage
    data = bpy.data.images.new(name, width, height, alpha=coverage is not None, is_data=normal)
    if coverage is not None:
        data.alpha_mode = "STRAIGHT"
    data.pixels.foreach_set(rgba.ravel())
    with TemporaryDirectory() as folder:
        data.filepath_raw = str(Path(folder) / data.name)
        data.file_format = "PNG"
        data.save()
        data.pack()
        if not data.packed_file:
            raise RuntimeError(f"Could not pack {name}")
        data.filepath_raw = "//textures/" + data.name
    return data


def _pack_scalar(image, settings, folder):
    """Replace triplicated eight-bit linear values with the same PNG samples in a single channel."""
    if image.is_float or image.depth != 24 or not image.colorspace_settings.is_data:
        raise ValueError(f"Expected linear RGB8 roughness on {image.name}")
    size = tuple(image.size)
    original = np.empty(size[0] * size[1] * 4, np.float32)
    image.pixels.foreach_get(original)
    path = folder / "roughness.png"
    image.save_render(filepath=str(path), scene=settings)
    encoded = path.read_bytes()
    if encoded[:8] != b"\x89PNG\r\n\x1a\n" or encoded[24:26] != b"\x08\x00":
        raise ValueError(f"Expected an eight-bit grayscale PNG for {image.name}")
    decoded = bpy.data.images.load(str(path), check_existing=False)
    try:
        decoded.colorspace_settings.name = "Non-Color"
        if tuple(decoded.size) != size:
            raise ValueError(f"Roughness dimensions changed on {image.name}")
        result = np.empty_like(original)
        decoded.pixels.foreach_get(result)
        if not np.array_equal(result, original):
            raise ValueError(f"Roughness values changed on {image.name}")
    finally:
        bpy.data.images.remove(decoded)
    image.pack(data=encoded, data_len=len(encoded))
    if not image.packed_file or image.packed_file.data != encoded:
        raise ValueError(f"Could not pack grayscale roughness on {image.name}")


def pack_roughness():
    """Compact the generated scalar maps without changing colour management on the authored scene."""
    settings = bpy.data.scenes.new("Scalar PNG encoding")
    try:
        settings.view_settings.view_transform = "Raw"
        settings.render.dither_intensity = 0
        output = settings.render.image_settings
        output.file_format = "PNG"
        output.color_depth = '8'
        output.color_mode = "BW"
        output.compression = 100
        with TemporaryDirectory() as temp:
            for image in list(bpy.data.images):
                if image.library is None and image.users and image.name.endswith("Roughness.png"):
                    _pack_scalar(image, settings, Path(temp))
    finally:
        bpy.data.scenes.remove(settings)


def chart(obj, coordinates, name="UVMap"):
    """One UV per vertex. Use only when seam vertices have already been split."""
    data = obj.data
    if len(coordinates) != len(data.vertices):
        raise ValueError(f"UV and vertex counts differ on {obj.name}")
    layer = data.uv_layers.new(name=name)
    for loop in data.loops:
        layer.data[loop.index].uv = coordinates[loop.vertex_index]
    return obj


def relief(height, *, repeat=True):
    """Tangent normal from height in texel units. Leave the pins at the ends of open charts one-sided."""
    if repeat:
        dx = (np.roll(height, 1, 1) - np.roll(height, -1, 1)) * .5
        dy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * .5
    else:
        dy, dx = np.gradient(-height)
    normals = np.stack([dx, dy, np.ones_like(height)], axis=-1)
    return .5 + .5 * normals / np.linalg.norm(normals, axis=2, keepdims=True)


def glaze(name, albedo, roughness, *, height=None, repeat=True, metal=0, emit=0):
    """sRGB reflectance, scalar roughness and optional open- or closed-chart height in bottom-up order."""
    varying = np.ndim(roughness) == 2
    material(name, tuple(albedo.mean((0, 1))), .5 if varying else roughness, metal)
    return coat(MAT[name], albedo, roughness, height=height, repeat=repeat, emit=emit)


def coat(finish, albedo, roughness, *, height=None, repeat=True, emit=0):
    """Add the same surface channels to an existing plain finish, preserving its slot and BRDF."""
    normals = None if height is None else relief(height, repeat=repeat)
    stem = finish.name.replace(" ", "")
    labels = {suffix: stem + suffix for suffix in ("Albedo", "Roughness", "Normal")}
    return texture_set(finish, labels, albedo, roughness, normals, repeat=repeat, emit=emit)


def texture_set(finish, labels, albedo, roughness, normals, *, repeat=False, emit=0, strength=1.):
    """Bind a colour image and linear data maps from the same UV chart."""
    name = finish.name
    tree = finish.node_tree
    bs = tree.nodes["Principled BSDF"]
    if any(bs.inputs[key].is_linked for key in ("Base Color", "Roughness", "Normal")):
        raise ValueError(f"Already textured finish {name}")
    varying = np.ndim(roughness) == 2
    if not varying:
        bs.inputs["Roughness"].default_value = roughness

    def sample(data, suffix, offset):
        if data.shape != albedo.shape:
            raise ValueError(f"Different UV domains on {name} {suffix}")
        node = tree.nodes.new("ShaderNodeTexImage")
        node.location = (-790, offset)
        filename = labels[suffix] + ".png"
        node.image = tile(filename, data, normal=suffix != "Albedo")
        node.extension = "REPEAT" if repeat else "EXTEND"
        return node.outputs["Color"]

    colour = sample(albedo, "Albedo", 420)
    tree.links.new(colour, bs.inputs["Base Color"])
    if emit:
        tree.links.new(colour, bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emit
    if varying:
        data = sample(np.repeat(roughness[:, :, None], 3, axis=2), "Roughness", 80)
        tree.links.new(data, bs.inputs["Roughness"])
    if normals is not None:
        normal = tree.nodes.new("ShaderNodeNormalMap")
        normal.location = (-395, -215)
        normal.inputs["Strength"].default_value = strength
        tree.links.new(sample(normals, "Normal", -255), normal.inputs["Color"])
        tree.links.new(normal.outputs["Normal"], bs.inputs["Normal"])
    return name
