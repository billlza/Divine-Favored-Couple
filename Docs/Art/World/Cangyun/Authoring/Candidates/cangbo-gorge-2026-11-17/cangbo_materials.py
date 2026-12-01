"""Wet slate, moss, and portable scanned surface resources."""

from pathlib import Path

import bpy

from landscape import surface
from north_surfaces import CLIFF_SCAN, SCREE_SCAN
from surface_scans import BARK, map_range, mix_color, multiply, noise, packed_image, photograph_material, scale_vector


TEXTURES = Path(__file__).resolve().parent / "Textures"
ROCK_LIBRARY = TEXTURES / "rock_face_01/rock_face_01_2k.blend"
SKY_FILE = "approaching_storm_4k.hdr"
SLATE_FILE = "Gorge_slate.png"
FISSURE_UV = "Slate fissures"
SCANS = (BARK, CLIFF_SCAN, SCREE_SCAN)


def mossy_slate(material, *, scale, moisture):
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    geometry = nodes.new("ShaderNodeNewGeometry")
    position = geometry.outputs["Position"]
    bedding = scale_vector(nodes, links, position, (.72, 1.28, 1.56), "Clinging moss on joints")
    spread = noise(nodes, links, bedding, scale, "Moss islands and shaded seams")["Fac"]
    islands = map_range(nodes, links, spread, (.501, .703), (0, moisture))
    stone = shader.inputs["Base Color"].links[0].from_socket
    links.new(mix_color(nodes, links, islands, stone, (.044, .074, .024, 1)), shader.inputs["Base Color"])
    shader.inputs["Coat Weight"].default_value = .13
    shader.inputs["Coat Roughness"].default_value = .35
    return material


def fissure_detail(material, weight):
    """Drape the rock color tile over the UVs of the carved cliff."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = FISSURE_UV
    image = nodes.new("ShaderNodeTexImage")
    image.label = "Slate fractures and sheltered moss"
    image.image = packed_image(TEXTURES / SLATE_FILE, (1254, 1254), "sRGB")
    image.extension = "MIRROR"
    links.new(uv.outputs["UV"], image.inputs["Vector"])
    color = multiply(nodes, links, image.outputs["Color"], (1.08, 1.14, 1.19))
    rock = shader.inputs["Base Color"].links[0].from_socket
    color = mix_color(nodes, links, weight, rock, color)
    minerals = nodes.new("ShaderNodeAttribute")
    minerals.attribute_name = "Gorge minerals"
    links.new(mix_color(nodes, links, .22, color, minerals.outputs["Color"]), shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.label = "Fine etched joints over scanned relief"
    bump.inputs["Strength"].default_value = .31
    bump.inputs["Distance"].default_value = .17
    links.new(image.outputs["Color"], bump.inputs["Height"])
    links.new(shader.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def rain_patches(material):
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    mask = nodes.new("ShaderNodeAttribute")
    mask.attribute_name = "Rain pooling"
    color, roughness = shader.inputs["Base Color"], shader.inputs["Roughness"]
    tint = color.links[0].from_socket
    links.new(mix_color(nodes, links, mask.outputs["Fac"], tint, (.028, .032, .032, 1)), color)
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    links.new(mask.outputs["Fac"], mix.inputs[0])
    links.new(roughness.links[0].from_socket, mix.inputs[2])
    mix.inputs[3].default_value = .12
    links.new(mix.outputs[0], roughness)
    return material


def materials():
    wall = photograph_material(surface("Wet grey gorge schist", (.12, .15, .16), .78), CLIFF_SCAN,
                               (8.9, 8.3, 9.3), (.43, .47, .50), .18, .219, (.56, .91),
                               warp=1.37, vertex_color="Gorge minerals")
    face = photograph_material(surface("Broken bedding on the suspended slabs", (.16, .18, .19), .73), CLIFF_SCAN,
                               (3.67, 4.59, 3.77), (.49, .57, .62), .41, .17, (.48, .88),
                               warp=.48, vertex_color="Cleavage tint")
    flake = photograph_material(surface("Dark rain-wet shale flakes", (.06, .08, .09), .69), CLIFF_SCAN,
                                (1.23, 1.38, 1.34), (.30, .295, .285), .38, .070, (.51, .91), warp=.23)
    trail = photograph_material(surface("Slate chips and damp grit on the shelf", (.12, .12, .10), .71), SCREE_SCAN,
                                (1.34, 1.46, 1.20), (.39, .35, .30), .52, .072, (.48, .89), warp=.37)
    bark = photograph_material(surface("Weathered bark of the old pine", (.106, .078, .052), .81), BARK,
                               (.79, .88, 1.70), (.56, .487, .396), .79, .27, (.62, .94), warp=.22)
    near_wall = wall.copy()
    near_wall.name = "Split wet slate at the path edge"
    return {
        "wall": fissure_detail(mossy_slate(wall, scale=.42, moisture=.63), .83),
        "near_wall": fissure_detail(mossy_slate(near_wall, scale=.64, moisture=.52), .60),
        "face": mossy_slate(face, scale=.92, moisture=.71),
        "flake": mossy_slate(flake, scale=2.24, moisture=.36),
        "trail": rain_patches(mossy_slate(trail, scale=.93, moisture=.47)),
        "bark": bark,
        "needles": [surface(f"Old pine needle shade {i + 1}", color, .81)
                    for i, color in enumerate(((.025, .045, .027), (.047, .072, .039), (.095, .127, .064)))],
    }


def rock_scan():
    """Append one editable scan and pack the provider's three texture maps."""
    with bpy.data.libraries.load(str(ROCK_LIBRARY), link=False) as (source, current):
        if "rock_face_01" not in source.objects:
            raise ValueError("Missing rock_face_01 in the scan library")
        current.objects = ["rock_face_01"]
    obj = current.objects[0]
    for material in obj.data.materials:
        nodes, links = material.node_tree.nodes, material.node_tree.links
        for node in nodes:
            if node.type != "TEX_IMAGE":
                continue
            image = node.image
            image.filepath = str(ROCK_LIBRARY.parent / "textures" / Path(image.filepath).name)
            image.reload()
            if tuple(image.size) != (2048, 2048):
                raise ValueError(f"Unexpected scan map dimensions for {image.filepath}")
            image.pack()
        shaded = nodes.get("Principled BSDF")
        if shaded and shaded.inputs["Base Color"].is_linked:
            tone = nodes.new("ShaderNodeHueSaturation")
            tone.inputs["Saturation"].default_value = .29
            links.new(shaded.inputs["Base Color"].links[0].from_socket, tone.inputs["Color"])
            color = mix_color(nodes, links, .29, tone.outputs["Color"], (.10, .128, .145, 1))
            links.new(color, shaded.inputs["Base Color"])
    return obj
