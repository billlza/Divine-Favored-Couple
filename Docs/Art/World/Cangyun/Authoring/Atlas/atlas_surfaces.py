"""Bind the source's wood, masonry, bark, snow and other surface tiles to the finished mesh."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
import sys

import bpy
import valley_surfaces
import numpy as np
from pxr import Gf, Sdf, UsdGeom, UsdShade

WALK = Path(__file__).resolve().parents[1] / "Candidates/pingxi-woodland-road"
sys.path.insert(0, str(WALK))
from walk_surfaces import pixels, write_rgb


@lru_cache(maxsize=24)
def tile_pixels(name):
    image = bpy.data.images[name]
    if not image.packed_file:
        raise ValueError(f"Unpacked source texture {name}")
    tile = image.copy()
    try:
        tile.scale(512, 512)
        return pixels(tile)[:, :, :3].copy()
    finally:
        bpy.data.images.remove(tile)


def texture_file(folder, name, parameters, make):
    # Multiple sites use the same scans and calibration. Share their tiles on disk.
    digest = sha256(repr((name, parameters)).encode()).hexdigest()[:12]
    path = folder / (Path(name).stem + "_" + digest + ".png")
    with NamedTemporaryFile(dir=folder) as temporary:
        write_rgb(Path(temporary.name), make())
        # Linking the complete file avoids readers observing a partial tile during parallel exports.
        try:
            path.hardlink_to(temporary.name)
        except FileExistsError:
            if path.read_bytes() != Path(temporary.name).read_bytes():
                raise ValueError(f"Inconsistent tile {path.name}")
    return path


def channel(shader, label, output, filename, color_space, coordinate):
    tex = UsdShade.Shader.Define(
        shader.GetPrim().GetStage(), shader.GetPath().GetParentPath().AppendChild(label)
    )
    tex.CreateIdAttr("UsdUVTexture")
    tex.CreateInput("file", Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath("Surfaces/" + filename))
    tex.CreateInput("sourceColorSpace", Sdf.ValueTypeNames.Token).Set(color_space)
    tex.CreateInput("st", Sdf.ValueTypeNames.Float2).ConnectToSource(coordinate)
    for axis in ("wrapS", "wrapT"):
        tex.CreateInput(axis, Sdf.ValueTypeNames.Token).Set("repeat")
    if output == "normal":
        tex.CreateInput("scale", Sdf.ValueTypeNames.Float4).Set((2, 2, 2, 1))
        tex.CreateInput("bias", Sdf.ValueTypeNames.Float4).Set((-1, -1, -1, 0))
    kind = Sdf.ValueTypeNames.Normal3f if output == "normal" else Sdf.ValueTypeNames.Color3f
    shader.CreateInput(output, kind).ConnectToSource(tex.CreateOutput("rgb", Sdf.ValueTypeNames.Float3))


def author_surface(stage, mesh, folder):
    name = mesh.GetPrim().GetCustomDataByKey("sourceMaterial")
    variant = mesh.GetPrim().GetCustomDataByKey("variant")
    source = bpy.data.materials[
        valley_surfaces.ROCK if variant == "rock" and name == valley_surfaces.SOIL else name
    ]
    nodes = source.node_tree.nodes
    pbr = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    surface = UsdShade.Material.Define(stage, "/Surfaces/" + mesh.GetPrim().GetName())
    shader = UsdShade.Shader.Define(stage, surface.GetPath().AppendChild("Surface"))
    shader.CreateIdAttr("UsdPreviewSurface")
    surface.CreateSurfaceOutput().ConnectToSource(
        shader.CreateOutput("surface", Sdf.ValueTypeNames.Token)
    )
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(pbr.inputs["Roughness"].default_value)
    shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(pbr.inputs["Metallic"].default_value)
    strength = pbr.inputs["Emission Strength"].default_value
    if pbr.inputs["Emission Strength"].is_linked:
        # The paper and silk shaders taper the bulb through a fibre-density range.
        fibre = next(
            (
                n
                for n in nodes
                if n.type == "MAP_RANGE"
                and n.inputs["Value"].is_linked
                and n.inputs["Value"].links[0].from_node.label == "Uneven silk and paper fibres"
            ),
            None,
        )
        if fibre:
            strength = 0.60 * fibre.inputs["To Max"].default_value
    emission = np.asarray(pbr.inputs["Emission Color"].default_value[:3]) * strength
    shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission))
    base_color = pbr.inputs["Base Color"].default_value[:3]
    diffuse = shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f)
    diffuse.Set(Gf.Vec3f(*base_color))
    images = [n.image for n in nodes if n.type == "TEX_IMAGE" and n.image]
    photo = next((i for i in images if "_diff" in i.name), None)
    if variant == "snow":
        photo = bpy.data.images["snow_02_diff_2k.jpg"]
    if photo is not None and variant not in ("crown", "leaves"):
        gain = next(
            (
                tuple(n.inputs[2].default_value[:3])
                for n in nodes
                if n.type == "MIX_RGB"
                and n.blend_type == "MULTIPLY"
                and (name not in valley_surfaces.METRES or not n.inputs[2].is_linked)
            ),
            (1, 1, 1),
        )
        saturation = next((n.inputs["Saturation"].default_value for n in nodes if n.type == "HUE_SAT"), 1)
        if variant == "snow":
            gain, saturation = (0.96, 0.99, 1.04), 0.45

        def albedo():
            raw = tile_pixels(photo.name)
            grey = raw @ np.array([0.2126, 0.7152, 0.0722], dtype="f")
            linear = np.maximum(0, (grey[:, :, None] + saturation * (raw - grey[:, :, None])) * gain)
            return np.where(linear < 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)

        uv = UsdShade.Shader.Define(stage, surface.GetPath().AppendChild("UV"))
        uv.CreateIdAttr("UsdPrimvarReader_float2")
        uv.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("st")
        st = uv.CreateOutput("result", Sdf.ValueTypeNames.Float2)
        colour_file = texture_file(folder, photo.name, (gain, saturation), albedo)
        channel(shader, "Grain", "diffuseColor", colour_file.name, "sRGB", st)
        stem = photo.name.split("_diff")[0]
        height = next((i for i in images if i.name.startswith(stem + "_disp")), None)
        bump = next((n for n in nodes if n.type == "BUMP"), None)
        if height and bump:
            repeats = next(
                (
                    tuple(n.inputs[1].default_value[:2])
                    for n in nodes
                    if n.label == "Texture repeat in metres"
                ),
                (1, 1),
            )
            distance = float(bump.inputs["Distance"].default_value)

            def normal_map():
                h = tile_pixels(height.name)[:, :, 0]
                dx = (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * (0.5 * h.shape[1] * distance * repeats[0])
                dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * (0.5 * h.shape[0] * distance * repeats[1])
                vector = np.stack((dx, dy, np.ones_like(h)), axis=-1)
                return 0.5 + 0.5 * vector / np.linalg.norm(vector, axis=2, keepdims=True)

            normal_file = texture_file(folder, height.name, (distance, repeats), normal_map)
            channel(shader, "Relief", "normal", normal_file.name, "raw", st)
    elif name == "Vermilion lantern silk":

        def lantern_transmission():
            v = np.linspace(0, 1, 256, dtype="f")[:, None, None]
            rim = np.clip((np.abs(v - 0.48) - 0.024) / (0.49 - 0.024), 0, 1)
            flame = 1 - 0.81 * rim * rim * (3 - 2 * rim)
            pleat = 0.91 + 0.09 * np.cos(2 * np.pi * 16 * v)
            tint = (1 - flame) * np.array([0.76, 0.026, 0.008]) + flame * np.array(
                pbr.inputs["Emission Color"].default_value[:3]
            )
            linear = np.maximum(0, tint * flame * pleat * strength)
            srgb = np.where(linear < 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)
            return np.repeat(srgb, 4, axis=1)

        glow = texture_file(folder, "LanternSilk", strength, lantern_transmission)
        uv = UsdShade.Shader.Define(stage, surface.GetPath().AppendChild("UV"))
        uv.CreateIdAttr("UsdPrimvarReader_float2")
        uv.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("st")
        channel(
            shader,
            "TransmittedLight",
            "emissiveColor",
            glow.name,
            "sRGB",
            uv.CreateOutput("result", Sdf.ValueTypeNames.Float2),
        )
    elif mesh.GetDisplayColorPrimvar().HasValue():
        attr = UsdShade.Shader.Define(stage, surface.GetPath().AppendChild("Tint"))
        attr.CreateIdAttr("UsdPrimvarReader_float3")
        attr.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("displayColor")
        diffuse.ConnectToSource(attr.CreateOutput("result", Sdf.ValueTypeNames.Float3))
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(surface)


def bind_surfaces(stage, output, stop):
    if stop == "wanqing":
        valley_surfaces.bind_scans()
    folder = output / "Surfaces"
    folder.mkdir(exist_ok=True)
    if stage.GetPrimAtPath("/Surfaces"):
        stage.RemovePrim("/Surfaces")
    meshes = [UsdGeom.Mesh(p) for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)]
    for mesh in meshes:
        author_surface(stage, mesh, folder)
    tiles = set()
    for prim in stage.Traverse():
        file = prim.GetAttribute("inputs:file")
        if file and file.Get():
            tiles.add(Path(file.Get().path).name)
    print(f"SURFACES {stop} {len(meshes)}", flush=True)
    return sorted(tiles)
