"""Packed architectural surface scans and details that respond to lantern light."""

from pathlib import Path

from landscape import surface
from mountain_light import math_output
from surface_scans import BARK, MASONRY, STONE, TIMBER, TIMBER_UV, Scan, map_range, mix_color, noise, photograph_material


TEXTURES = Path(__file__).resolve().parent / "Textures"
PLASTER = Scan("worn_plaster_wall", root=TEXTURES)
PAVERS = Scan("grey_stone_path", height_k=2, root=TEXTURES)
SKY_FILE = "evening_road_01_puresky_4k.hdr"
SCANS = (BARK, MASONRY, STONE, TIMBER, PLASTER, PAVERS)


def lamp_paper(name, base, tint, strength, *, lantern=False):
    material = surface(name, base, .60)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    coords = nodes.new("ShaderNodeTexCoord")
    pattern = coords.outputs["Generated"]
    fibres = noise(nodes, links, pattern, 29, "Uneven silk and paper fibres")["Fac"]
    illumination = map_range(nodes, links, fibres, (.18, .81), (.78 * strength, strength))
    shader.inputs["Emission Color"].default_value = (*tint, 1)
    if lantern:
        axis = nodes.new("ShaderNodeSeparateXYZ")
        links.new(pattern, axis.inputs[0])
        height = math_output(nodes, links, "SUBTRACT", axis.outputs["Z"], .48)
        rim = math_output(nodes, links, "ABSOLUTE", height)
        from_flame = map_range(nodes, links, rim, (.024, .49), (1, .19))
        illumination = math_output(nodes, links, "MULTIPLY", from_flame, illumination)
        color = mix_color(nodes, links, from_flame, (.76, .026, .008, 1), (*tint, 1))
        links.new(color, shader.inputs["Emission Color"])
    links.new(illumination, shader.inputs["Emission Strength"])
    return material


def timber(name, gain, *, projected=False):
    return photograph_material(surface(name, (.068, .045, .031), .70), TIMBER,
                               (1.27, 1.14, .83), gain, .54, .038, (.46, .86),
                               uv_name=None if projected else TIMBER_UV)


def wet(material, weight, roughness):
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = weight
    shader.inputs["Coat Roughness"].default_value = roughness
    return material


def damp_limewash(material):
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    position = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    axis = nodes.new("ShaderNodeSeparateXYZ")
    links.new(position, axis.inputs[0])
    seep = noise(nodes, links, position, 1.45, "Capillary wetting in limewash")["Fac"]
    seep = map_range(nodes, links, seep, (.24, .78), (-.65, .68))
    level = math_output(nodes, links, "ADD", axis.outputs["Z"], seep)
    damp = map_range(nodes, links, level, (.99, 2.48), (.73, .0))
    color = shader.inputs["Base Color"].links[0].from_socket
    links.new(mix_color(nodes, links, damp, color, (.047, .068, .054, 1)), shader.inputs["Base Color"])
    return material


def materials():
    stone = photograph_material(surface("Hewn grey pier stone", (.12, .15, .18), .70), STONE,
                                (1.61, 1.50, 1.55), (.68, .72, .79), .37, .078, (.48, .88), warp=.41)
    pavers = photograph_material(surface("Rain-dark jointed quay paving", (.20, .19, .18), .49), PAVERS,
                                 (3.17, 3.48, 2.44), (.76, .80, .88), .49, .075, (.18, .66), warp=.33)
    masonry = photograph_material(surface("Damp coursed quay granite", (.14, .15, .17), .71), MASONRY,
                                  (2.89, 2.71, 2.18), (.63, .69, .76), .44, .094, (.44, .87), warp=.38)
    plaster = photograph_material(surface("Weathered limewash and base scuffs", (.46, .43, .37), .83), PLASTER,
                                  (2.67, 2.42, 2.98), (1.03, 1.01, .97), .38, .068, (.55, .96), warp=.57)
    tile = photograph_material(surface("Blue-black fired roof pantiles", (.072, .092, .12), .62), STONE,
                               (.94, .93, .67), (.30, .37, .46), .26, .021, (.51, .82), warp=.20)
    bark = photograph_material(surface("Riverbank willow bark", (.10, .087, .06), .81), BARK,
                               (1.1, 1.1, 1.54), (.82, .90, .85), .58, .11, (.61, .95))
    return {
        "stone": wet(stone, .16, .26), "paving": wet(pavers, .40, .143), "masonry": masonry,
        "plaster": damp_limewash(plaster), "tile": wet(tile, .24, .27), "bark": bark,
        "wood": timber("Old cypress frame and dark joinery", (.67, .53, .43)),
        "oldwood": timber("Blackened timber under the eaves", (.43, .36, .31)),
        "plank": timber("Water-darkened boat strakes", (.61, .49, .37), projected=True),
        "paper": lamp_paper("Amber window paper", (.48, .27, .095), (1, .43, .132), 1.41),
        "silk": lamp_paper("Vermilion lantern silk", (.35, .016, .008), (1, .137, .025), 2.25, lantern=True),
        "clay": wet(surface("Soot-brown glazed jars", (.131, .061, .032), .43), .37, .21),
        "cane": surface("Braided reed and bamboo", (.28, .154, .055), .68),
        "rope": surface("Damp hemp rope", (.155, .112, .056), .78),
        "metal": surface("Oxidised iron fittings", (.079, .064, .052), .45, .59),
        "field": surface("Muted willow country beyond the city", (.055, .089, .080), .93),
        "cloth": surface("Indigo cloth bundles", (.094, .125, .18), .86),
    }


def river_material():
    material = surface("Blue-hour water with broken lantern reflections", (.028, .052, .074), .11)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["IOR"].default_value = 1.333
    shader.inputs["Transmission Weight"].default_value = .36
    position = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1.08, 3.64, 1.0)
    links.new(position, stretch.inputs[0])
    ripples = noise(nodes, links, stretch.outputs[0], 1.31, "Cross-current ripples")["Fac"]
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .38
    bump.inputs["Distance"].default_value = .038
    links.new(ripples, bump.inputs["Height"])
    links.new(bump.outputs[0], shader.inputs["Normal"])
    links.new(map_range(nodes, links, ripples, (.24, .76), (.061, .178)), shader.inputs["Roughness"])
    color = mix_color(nodes, links, ripples, (.022, .042, .061, 1), (.037, .062, .084, 1))
    links.new(color, shader.inputs["Base Color"])
    return material
