"""Carry authored colour and measured surface response into the walking renderer."""
import struct
import zlib
from pathlib import Path

import bpy
import numpy as np


def write_rgb(path, image):
    height, width, channels = image.shape
    if channels != 3:
        raise ValueError("RGB image required")

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    data = np.zeros((height, 1 + width * channels), dtype=np.uint8)
    data[:, 1:] = np.rint(np.clip(image[::-1], 0, 1) * 255).astype(np.uint8).reshape(height, -1)
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
                     chunk(b"IDAT", zlib.compress(data.tobytes(), 6)) + chunk(b"IEND", b""))


def pixels(image):
    width, height = image.size
    values = np.empty(height * width * 4, dtype=np.float32)
    image.pixels.foreach_get(values)
    return values.reshape(height, width, 4)


def export_surface(material, target):
    shader = material.node_tree.nodes.get("Principled BSDF")
    source = material.get("walk_texture")
    color = list(shader.inputs["Base Color"].default_value)
    result = {"name": material.name, "texture": source, "color": color,
              "roughness": float(shader.inputs["Roughness"].default_value)}
    if material.get("walk_cutout"):
        image = next(n.image for n in material.node_tree.nodes if n.type == "TEX_IMAGE")
        path = target / Path(image.filepath).name
        path.write_bytes(image.packed_file.data)
        result.update(texture=path.name, color=[.64, .75, .58, 1], cutout=True, leafMotion=0.8, saturation=.88)
        return result
    if material.name.startswith("Woodland leaves"):
        result["leafMotion"] = 1
    if material.get("walk_attachment"):
        result["leafMotion"] = .384
    if not source:
        return result
    nodes = material.node_tree.nodes
    channels = {node.label: node.image for node in nodes if node.type == "TEX_IMAGE" and node.image}
    photo, roughness, height = (channels[key] for key in ("Base color", "Roughness", "Height"))
    if Path(photo.filepath).name != source or not all(im.packed_file for im in (photo, roughness, height)):
        raise ValueError(f"Missing packed surface maps for {source}")
    albedo = target / source
    if not albedo.exists():
        albedo.write_bytes(photo.packed_file.data)
    gains = next(n for n in nodes if n.type == "MIX_RGB" and n.blend_type == "MULTIPLY")
    result["color"] = list(gains.inputs[2].default_value)
    grade = next(n for n in nodes if n.type == "HUE_SAT")
    result["saturation"] = grade.inputs["Saturation"].default_value
    # UVs count repeats. Convert the height slope to metres before encoding tangent normals.
    relief = next(n for n in nodes if n.type == "BUMP").inputs["Distance"].default_value
    repeat = material["walk_repeat"]
    file = target / (source.split("_diff_")[0] + "_" + str(round(relief * 1000)) + "mm_surface.png")
    if not file.exists():
        h = pixels(height)[:, :, 0]
        rx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * (-0.5 * h.shape[1] * relief / repeat[0])
        ry = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * (0.5 * h.shape[0] * relief / repeat[1])
        length = np.sqrt(1 + rx * rx + ry * ry)
        rough = pixels(roughness)[:, :, 0]
        # Earlier landscape packs used a single interval for all matte scans.
        low, high = material.get("walk_roughness", (.47, .93))
        if not 0. <= low < high <= 1.:
            raise ValueError(f"Invalid roughness interval on {material.name}")
        write_rgb(file, np.stack((0.5 + 0.5 * rx / length, 0.5 + 0.5 * ry / length, low + (high - low) * rough), axis=2))
    result["surfaceMap"] = file.name
    if material.get("walk_silt"):
        result["silt"] = True
    if any(node.type == "ATTRIBUTE" and node.attribute_name == "Fields and windbreaks" for node in nodes):
        result["hillside"] = True
    return result


def daylight(linear):
    """Use the same exposure, highlight roll-off and sRGB transfer for sky and water probes."""
    exposed = np.maximum(linear * .84, 0)
    mapped = exposed / (1 + exposed)
    return np.where(mapped <= .0031308, mapped * 12.92, 1.055 * mapped ** (1 / 2.4) - .055)


def export_sky(scene, target, *, filename="pingxi_dawn.png", width=2048):
    env = next(n for n in scene.world.node_tree.nodes if n.type == "TEX_ENVIRONMENT")
    if not env.image.packed_file:
        raise ValueError("The authored sky must be packed in the source")
    sky = env.image.copy()
    try:
        if tuple(sky.size) != (width, width // 2):
            sky.scale(width, width // 2)
        path = target / filename
        write_rgb(path, daylight(pixels(sky)[:, :, :3]))
        return path.name
    finally:
        bpy.data.images.remove(sky)


def oct_encode(normals):
    p = normals / np.maximum(np.abs(normals).sum(axis=1, keepdims=True), 1.e-10)
    xy = p[:, :2].copy()
    lower = p[:, 2] < 0
    xy[lower] = (1 - np.abs(xy[lower, ::-1])) * np.where(xy[lower] >= 0, 1, -1)
    return xy
