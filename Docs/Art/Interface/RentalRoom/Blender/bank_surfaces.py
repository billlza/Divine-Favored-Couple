"""Prepare fine material relief for the sculpted river meshes, using the project's existing scans."""

from pathlib import Path

import bpy
import numpy as np
from workshop import GRAIN_UV, MAT, ROOT

SCANS = ROOT / "Docs/Art/World/Cangyun/Authoring/Candidates/mountain-sect-and-cliff-2026-11-12/Textures"


def relief_image(scan, metres, height, *, output=None):
    source = bpy.data.images.load(str(SCANS / scan / f"{scan}_disp_1k.png"), check_existing=True)
    source.colorspace_settings.name = "Non-Color"
    w, h = source.size
    pixels = np.empty((h, w, 4), "f")
    source.pixels.foreach_get(pixels.ravel())
    z = pixels[:, :, 0]
    dx = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) * (0.5 * w * height / metres)
    dy = (np.roll(z, -1, 0) - np.roll(z, 1, 0)) * (0.5 * h * height / metres)
    normal = np.stack((-dx, -dy, np.ones_like(z)), axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    generated = bpy.data.images.new(f"{scan}_bank_normal.png", w, h, alpha=False, is_data=True)
    pixels[:, :, :3] = 0.5 + 0.5 * normal
    pixels[:, :, 3] = 1.0
    generated.pixels.foreach_set(pixels.ravel())
    directory = Path(__file__).resolve().parent if output is None else Path(output)
    generated.filepath_raw = str(directory / generated.name)
    generated.file_format = "PNG"
    generated.save()
    generated.pack()
    return generated


def assign_scan(names, scan, metres, height, *, output=None):
    color = bpy.data.images.load(str(SCANS / scan / f"{scan}_diff_2k.jpg"), check_existing=True)
    roughness = bpy.data.images.load(str(SCANS / scan / f"{scan}_rough_1k.jpg"), check_existing=True)
    roughness.colorspace_settings.name = "Non-Color"
    normal = relief_image(scan, metres, height, output=output)
    for name in names:
        material = MAT[name]
        material["uv_meters"] = metres
        nodes, links = material.node_tree.nodes, material.node_tree.links
        shader = nodes["Principled BSDF"]
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = GRAIN_UV
        for image, channel in ((color, "Base Color"), (roughness, "Roughness"), (normal, "Normal")):
            texture = nodes.new("ShaderNodeTexImage")
            texture.image = image
            links.new(uv.outputs["UV"], texture.inputs["Vector"])
            value = texture.outputs["Color"]
            if channel == "Normal":
                normal_map = nodes.new("ShaderNodeNormalMap")
                normal_map.uv_map = uv.uv_map
                links.new(value, normal_map.inputs["Color"])
                value = normal_map.outputs["Normal"]
            links.new(value, shader.inputs[channel])
