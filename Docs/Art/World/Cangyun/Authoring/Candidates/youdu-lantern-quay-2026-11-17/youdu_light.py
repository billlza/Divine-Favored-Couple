"""Twilight sky, under-eave fill, and downriver air."""

import math

import bpy

from architecture import box
from landscape import area
from mountain_light import math_output
from surface_scans import map_range, mix_color, multiply, noise, packed_image, scale_vector
from youdu_layout import BRIDGE_Y, east_bank, west_bank
from youdu_materials import SKY_FILE, TEXTURES


def evening_sky(scene):
    world = bpy.data.worlds.new("Late blue hour above the city")
    world.use_nodes = True
    scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    coordinates = nodes.new("ShaderNodeTexCoord")
    outward = coordinates.outputs["Generated"]
    rotation = nodes.new("ShaderNodeVectorRotate")
    rotation.rotation_type = "Z_AXIS"
    rotation.inputs["Angle"].default_value = math.radians(314)
    links.new(outward, rotation.inputs["Vector"])
    panorama = nodes.new("ShaderNodeTexEnvironment")
    panorama.image = packed_image(TEXTURES / SKY_FILE, (4096, 2048))
    links.new(rotation.outputs[0], panorama.inputs["Vector"])
    axis = nodes.new("ShaderNodeSeparateXYZ")
    links.new(outward, axis.inputs[0])
    altitude = axis.outputs["Z"]
    low = map_range(nodes, links, altitude, (.013, .075), (0, .91))
    high = map_range(nodes, links, altitude, (.088, .162), (1, 0))
    opening = math_output(nodes, links, "MULTIPLY", low, high)
    stretched = scale_vector(nodes, links, outward, (4.3, 3.5, 18.0), "Broken cloud at the horizon")
    gaps = noise(nodes, links, stretched, 3.4, "Ragged sunset opening")["Fac"]
    broken = map_range(nodes, links, gaps, (.33, .62), (.16, 1.0))
    opening = math_output(nodes, links, "MULTIPLY", opening, broken)
    cool = multiply(nodes, links, panorama.outputs["Color"], (.30, .42, .68))
    warm = multiply(nodes, links, panorama.outputs["Color"], (1.07, .57, .37))
    sky_color = mix_color(nodes, links, opening, cool, warm)
    sky = nodes.new("ShaderNodeBackground")
    sky.inputs["Strength"].default_value = .48
    links.new(sky_color, sky.inputs["Color"])
    fill = nodes.new("ShaderNodeBackground")
    fill.inputs["Color"].default_value = (.52, .62, .85, 1)
    fill.inputs["Strength"].default_value = .76
    rays = nodes.new("ShaderNodeLightPath")
    see_sky = math_output(nodes, links, "MAXIMUM", rays.outputs["Is Camera Ray"], rays.outputs["Is Glossy Ray"])
    switch = nodes.new("ShaderNodeMixShader")
    links.new(see_sky, switch.inputs[0])
    links.new(fill.outputs[0], switch.inputs[1])
    links.new(sky.outputs[0], switch.inputs[2])
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(switch.outputs[0], output.inputs["Surface"])


def long_river_haze(lights):
    material = bpy.data.materials.new("Mist above the distant rooflines")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    geometry = nodes.new("ShaderNodeNewGeometry")
    axis = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geometry.outputs["Position"], axis.inputs[0])
    distance = map_range(nodes, links, axis.outputs["Y"], (26, 170), (.00043, .0091))
    low = map_range(nodes, links, axis.outputs["Z"], (3, 28), (1, .13))
    density = math_output(nodes, links, "MULTIPLY", distance, low)
    fog = nodes.new("ShaderNodeVolumePrincipled")
    fog.inputs["Color"].default_value = (.74, .83, .96, 1)
    fog.inputs["Density Attribute"].default_value = ""
    fog.inputs["Anisotropy"].default_value = .18
    links.new(density, fog.inputs["Density"])
    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(fog.outputs["Volume"], output.inputs["Volume"])
    volume = box("Blue haze above the river beyond the bridge", (0, 243, 39), (810, 574, 99), lights, material, 0)
    volume["asset_role"] = "river_haze"
    volume.display_type = "WIRE"


def lights_for_dusk(scene, lights):
    scene.view_settings.exposure = .05
    evening_sky(scene)
    long_river_haze(lights)
    area("Cool open sky on the teahouse frontage", (-9.3, -15, 10.6), (2.6, 10, 2.1),
         2280, (.70, .80, 1), 19.7, lights)
    area("Diffuse evening skylight lengthwise over the quay", (-7, 44, 22), (-7, 38, 2.4),
         2860, (.73, .80, .96), 35.0, lights)
    middle = (east_bank(BRIDGE_Y) + west_bank(BRIDGE_Y)) * .5
    area("Last evening light on the old bridge", (-9.2, BRIDGE_Y - 11.3, 7.1), (middle, BRIDGE_Y - 1, 1.31),
         448, (1.0, .79, .59), 8.18, lights)
    area("Dim fill over the west bank houses", (-5.5, 49.3, 14.1), (-13, 67.0, 3.46),
         1350, (.70, .77, .93), 23, lights)
