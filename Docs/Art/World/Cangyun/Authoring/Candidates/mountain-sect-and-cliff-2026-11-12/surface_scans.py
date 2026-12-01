"""Packed image maps and projection for the mountain-scene materials."""

from dataclasses import dataclass
from pathlib import Path

import bpy

TEXTURE_ROOT = Path(__file__).resolve().parent / "Textures"
TIMBER_UV = "Timber grain"
ROOF_UV = "Slate courses"
CHANNELS = (("diff", "jpg", "sRGB"), ("rough", "jpg", "Non-Color"), ("disp", "png", "Non-Color"))


@dataclass(frozen=True)
class Scan:
    name: str
    color_k: int = 2
    height_k: int = 1
    root: Path = TEXTURE_ROOT

    def files(self):
        for (channel, suffix, space), k in zip(CHANNELS, (self.color_k, 1, self.height_k), strict=True):
            yield f"{self.name}_{channel}_{k}k.{suffix}", k * 1024, space


CLIFF = Scan("marble_cliff_04", color_k=4, height_k=2)
STONE = Scan("rock_01")
TIMBER = Scan("rough_wood")
SLATE = Scan("roof_slates_03")
BARK = Scan("chinese_cedar_bark")
MASONRY = Scan("granite_wall")
EARTH = Scan("brown_mud_leaves_01")
LEDGE = Scan("rock_wall_02")


def packed_image(path, size, space=None):
    image = bpy.data.images.load(str(path), check_existing=True)
    if tuple(image.size) != size:
        raise ValueError(f"{path.name}: expected {size}, got {tuple(image.size)}")
    if space is not None:
        image.colorspace_settings.name = space
    if space == "Non-Color":
        image.alpha_mode = "NONE"
    if not image.packed_file:
        image.pack()
    return image


def images(scan):
    for filename, size, space in scan.files():
        yield packed_image(scan.root / scan.name / filename, (size, size), space)


def scale_vector(nodes, links, source, factor, label):
    node = nodes.new("ShaderNodeVectorMath")
    node.operation = "MULTIPLY"
    node.label = label
    links.new(source, node.inputs[0])
    node.inputs[1].default_value = factor
    return node.outputs["Vector"]


def map_range(nodes, links, signal, domain, extent=(0, 1)):
    node = nodes.new("ShaderNodeMapRange")
    node.interpolation_type = "SMOOTHERSTEP"
    for name, value in zip(("From Min", "From Max", "To Min", "To Max"), (*domain, *extent), strict=True):
        node.inputs[name].default_value = value
    links.new(signal, node.inputs["Value"])
    return node.outputs["Result"]


def multiply(nodes, links, color, gain):
    node = nodes.new("ShaderNodeMixRGB")
    node.blend_type = "MULTIPLY"
    node.inputs[0].default_value = 1
    links.new(color, node.inputs[1])
    node.inputs[2].default_value = (*gain, 1)
    return node.outputs[0]


def mix_color(nodes, links, signal, first, second):
    node = nodes.new("ShaderNodeMixRGB")
    for index, value in enumerate((signal, first, second)):
        if isinstance(value, bpy.types.NodeSocket):
            links.new(value, node.inputs[index])
        else:
            node.inputs[index].default_value = value
    return node.outputs[0]


def noise(nodes, links, position, scale, name):
    node = nodes.new("ShaderNodeTexNoise")
    node.label = name
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = 3.0
    links.new(position, node.inputs["Vector"])
    return node.outputs


def coordinates(nodes, links, position, metres, uv_name, warp):
    if uv_name:
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = uv_name
        source = uv.outputs["UV"]
    else:
        source = position
    if warp:
        drift = noise(nodes, links, position, .117, "Irregular rock laminae")
        displacement = scale_vector(nodes, links, drift["Color"], (warp,) * 3, "Projection drift")
        add = nodes.new("ShaderNodeVectorMath")
        add.operation = "ADD"
        links.new(source, add.inputs[0])
        links.new(displacement, add.inputs[1])
        source = add.outputs["Vector"]
    return scale_vector(nodes, links, source, tuple(1 / m for m in metres), "Texture repeat in metres")


def photograph_material(material, scan, metres, gain, saturation, relief, roughness, *,
                        uv_name=None, warp=0, vertex_color=None, moss_scale=None, layer=None):
    """Project matched maps, optionally masking the new layer by an attribute or socket."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    geometry = nodes.new("ShaderNodeNewGeometry")
    position = geometry.outputs["Position"]
    projected = coordinates(nodes, links, position, metres, uv_name, warp)
    channels = []
    for image, label in zip(images(scan), ("Base color", "Roughness", "Height"), strict=True):
        texture = nodes.new("ShaderNodeTexImage")
        texture.label = label
        texture.image = image
        texture.projection = "FLAT" if uv_name else "BOX"
        texture.projection_blend = .23
        links.new(projected, texture.inputs["Vector"])
        channels.append(texture.outputs["Color"])
    photo, rough, height = channels
    grade = nodes.new("ShaderNodeHueSaturation")
    grade.inputs["Saturation"].default_value = saturation
    links.new(photo, grade.inputs["Color"])
    color = multiply(nodes, links, grade.outputs["Color"], gain)

    if vertex_color:
        tint = nodes.new("ShaderNodeAttribute")
        tint.attribute_name = vertex_color
        color = mix_color(nodes, links, .25, color, tint.outputs["Color"])
    if moss_scale:
        growth = noise(nodes, links, position, moss_scale, "Patchy moss and soil")
        wetness = map_range(nodes, links, growth["Fac"], (.50, .72), (0, .81))
        shelter = map_range(nodes, links, height, (.23, .80), (1, .44))
        mask = nodes.new("ShaderNodeMath")
        mask.operation = "MULTIPLY"
        links.new(wetness, mask.inputs[0])
        links.new(shelter, mask.inputs[1])
        color = mix_color(nodes, links, mask.outputs[0], color, (.038, .054, .019, 1))
    roughness = map_range(nodes, links, rough, (0, 1), roughness)
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = relief
    links.new(height, bump.inputs["Height"])
    if layer is not None:
        mask = layer
        if isinstance(layer, str):
            weight = nodes.new("ShaderNodeAttribute")
            weight.attribute_name = layer
            mask = weight.outputs["Fac"]
        base_color = shader.inputs["Base Color"].links[0].from_socket
        base_roughness = shader.inputs["Roughness"].links[0].from_socket
        base_normal = shader.inputs["Normal"].links[0].from_socket
        color = mix_color(nodes, links, mask, base_color, color)
        blend = nodes.new("ShaderNodeMix")
        blend.data_type = "FLOAT"
        links.new(mask, blend.inputs[0])
        links.new(base_roughness, blend.inputs[2])
        links.new(roughness, blend.inputs[3])
        roughness = blend.outputs[0]
        links.new(base_normal, bump.inputs["Normal"])
        links.new(mask, bump.inputs["Strength"])
    links.new(color, shader.inputs["Base Color"])
    links.new(roughness, shader.inputs["Roughness"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    sources = material.get("scan_sources", "").split()
    material["scan_sources"] = " ".join((*sources, scan.name))
    if uv_name:
        material["scan_uv"] = uv_name
    return material
