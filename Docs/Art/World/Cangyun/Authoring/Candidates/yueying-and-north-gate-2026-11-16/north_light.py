"""A photographed dawn sky with raking light and separate valley fog."""

import math

import bpy
from mathutils import Vector

from glacial_surfaces import TEXTURES
from landscape import area
from mountain_light import ClearAir, CloudBand, cloud_volume, math_output
from surface_scans import map_range, mix_color, noise, packed_image, scale_vector

PANORAMA = "kloppenheim_01_puresky_4k.hdr"


def overcast_color(nodes, links, outward, photograph):
    bands = nodes.new("ShaderNodeSeparateXYZ")
    links.new(outward, bands.inputs[0])
    altitude = bands.outputs["Z"]
    glow_bottom = map_range(nodes, links, altitude, (.039, .155), (0, .97))
    glow_top = map_range(nodes, links, altitude, (.223, .274), (1, 0))
    opening = math_output(nodes, links, "MULTIPLY", glow_bottom, glow_top)
    lateral = map_range(nodes, links, bands.outputs["X"], (-.46, .39), (.96, .58))
    opening = math_output(nodes, links, "MULTIPLY", opening, lateral)
    horizon = mix_color(nodes, links, opening, photograph, (2.89, 1.91, .89, 1))

    height = math_output(nodes, links, "MAXIMUM", altitude, .037)
    reach = math_output(nodes, links, "DIVIDE", 1.0, height)
    plane = nodes.new("ShaderNodeVectorMath")
    plane.operation = "SCALE"
    links.new(outward, plane.inputs["Vector"])
    links.new(reach, plane.inputs["Scale"])
    spread = scale_vector(nodes, links, plane.outputs["Vector"], (1.45, 2.8, 1), "Perspective in the cloud deck")
    billows = noise(nodes, links, spread, 1.60, "Overcast cloud lobes")["Fac"]
    rising = map_range(nodes, links, altitude, (.117, .286), (-.30, .33))
    depth = math_output(nodes, links, "ADD", billows, rising)
    ceiling = map_range(nodes, links, depth, (.42, .61), (0, .995))
    lighting = map_range(nodes, links, billows, (.27, .67), (.04, .78))
    cloud_shade = mix_color(nodes, links, lighting, (.011, .018, .035, 1), (.218, .244, .289, 1))
    return mix_color(nodes, links, ceiling, horizon, cloud_shade)


def sunlight(lights, name, direction, energy, color, angle):
    light = bpy.data.lights.new(name, "SUN")
    light.energy = energy
    light.color = color
    light.angle = math.radians(angle)
    obj = bpy.data.objects.new(name, light)
    lights.objects.link(obj)
    obj.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()


def northern_dawn(scene, lights):
    world = bpy.data.worlds.new("Dawn under broken overcast")
    world.use_nodes = True
    scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    coordinates = nodes.new("ShaderNodeTexCoord")
    outward = coordinates.outputs["Generated"]
    bearing = nodes.new("ShaderNodeVectorRotate")
    bearing.rotation_type = "Z_AXIS"
    bearing.inputs["Angle"].default_value = math.radians(128)
    links.new(outward, bearing.inputs["Vector"])
    panorama = nodes.new("ShaderNodeTexEnvironment")
    panorama.image = packed_image(TEXTURES / PANORAMA, (4096, 2048))
    links.new(bearing.outputs[0], panorama.inputs["Vector"])
    dawn = nodes.new("ShaderNodeBackground")
    dawn.inputs["Strength"].default_value = .89
    links.new(overcast_color(nodes, links, outward, panorama.outputs["Color"]), dawn.inputs["Color"])
    fill = nodes.new("ShaderNodeBackground")
    fill.inputs["Color"].default_value = (.71, .77, .87, 1)
    fill.inputs["Strength"].default_value = .68
    ray = nodes.new("ShaderNodeLightPath")
    visibility = math_output(nodes, links, "MAXIMUM", ray.outputs["Is Camera Ray"], ray.outputs["Is Glossy Ray"])
    combine = nodes.new("ShaderNodeMixShader")
    links.new(visibility, combine.inputs[0])
    links.new(fill.outputs[0], combine.inputs[1])
    links.new(dawn.outputs[0], combine.inputs[2])
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(combine.outputs[0], output.inputs["Surface"])

    sunlight(lights, "Diffuse raking sunlight", (-.80, -.37, .31), 1.97, (1, .86, .69), 3.1)
    sunlight(lights, "Warm light through the gap beyond the pass", (-.42, .86, .26), .57, (1, .81, .57), 4.6)
    area("Soft light on carved gate faces", (-22, -32, 25), (-1, 22, 8), 8900,
         (.84, .91, 1), 34.2, lights)
    area("Warm break falling across the eastern snow gullies", (-26, -13, 79), (48, 98, 26), 92900,
         (1, .75, .53), 40, lights)
    cloud_volume(lights, (0, 918, 390), (
        CloudBand(-7, 13, .0050, 137), CloudBand(24, 13, .0042, 236),
        CloudBand(53, 16, .0035, 394), CloudBand(112, 19, .0021, 621),
        CloudBand(192, 22, .0017, 1143),
    ), ClearAir((0, -17), 65, 145), (1, .94, .81), haze_strength=.55)
