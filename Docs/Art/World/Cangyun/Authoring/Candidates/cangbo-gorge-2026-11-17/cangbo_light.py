"""Broken storm sky and real suspended mist lit from the opening."""

import math

import bpy
from mathutils import Vector

from cangbo_layout import FORWARD, LENS, RIGHT, SENSOR, SIZE, UP
from cangbo_materials import SKY_FILE, TEXTURES
from landscape import area
from mountain_light import ClearAir, CloudBand, cloud_volume, math_output
from surface_scans import map_range, mix_color, multiply, packed_image


def cloud_color(nodes, links, direction, outside):
    """Align a sky-only texture by world ray direction, with HDR beyond its edges."""
    camera_axes = []
    for vector in (RIGHT, UP, FORWARD):
        dot = nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = tuple(vector)
        links.new(direction, dot.inputs[0])
        camera_axes.append(dot.outputs["Value"])
    x, z, depth = camera_axes
    safe = math_output(nodes, links, "MAXIMUM", depth, .001)
    u = math_output(nodes, links, "MULTIPLY", math_output(nodes, links, "DIVIDE", x, safe), LENS / SENSOR)
    v = math_output(nodes, links, "MULTIPLY", math_output(nodes, links, "DIVIDE", z, safe), LENS / SENSOR * SIZE[0] / SIZE[1])
    uv = nodes.new("ShaderNodeCombineXYZ")
    links.new(math_output(nodes, links, "ADD", u, .5), uv.inputs["X"])
    links.new(math_output(nodes, links, "ADD", v, .5), uv.inputs["Y"])
    dist = math_output(nodes, links, "MAXIMUM", math_output(nodes, links, "ABSOLUTE", u),
                       math_output(nodes, links, "ABSOLUTE", v))
    cover = map_range(nodes, links, dist, (.501, .554), (1, 0))
    cover = math_output(nodes, links, "MULTIPLY", cover, math_output(nodes, links, "GREATER_THAN", depth, 0))
    plate = nodes.new("ShaderNodeTexImage")
    plate.label = "Broken clouds aligned to the horizon"
    plate.image = packed_image(TEXTURES / "Gorge_clouds.png", SIZE, "sRGB")
    plate.extension = "EXTEND"
    links.new(uv.outputs[0], plate.inputs["Vector"])
    return mix_color(nodes, links, cover, outside, plate.outputs["Color"])


def broken_sky(scene):
    world = bpy.data.worlds.new("Cool broken cloud above the ravine")
    world.use_nodes = True
    scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    coords = nodes.new("ShaderNodeTexCoord")
    direction = coords.outputs["Generated"]
    rotate = nodes.new("ShaderNodeVectorRotate")
    rotate.rotation_type = "EULER_XYZ"
    rotate.inputs["Rotation"].default_value = (math.radians(18), 0, math.radians(230))
    links.new(direction, rotate.inputs["Vector"])
    texture = nodes.new("ShaderNodeTexEnvironment")
    texture.image = packed_image(TEXTURES / SKY_FILE, (4096, 2048))
    links.new(rotate.outputs[0], texture.inputs["Vector"])
    sky = nodes.new("ShaderNodeBackground")
    sky.inputs["Strength"].default_value = .91
    color = multiply(nodes, links, texture.outputs["Color"], (.77, .88, 1.09))
    links.new(cloud_color(nodes, links, direction, color), sky.inputs["Color"])
    fill = nodes.new("ShaderNodeBackground")
    fill.inputs["Strength"].default_value = .86
    fill.inputs["Color"].default_value = (.70, .76, .83, 1)
    ray = nodes.new("ShaderNodeLightPath")
    visible = math_output(nodes, links, "MAXIMUM", ray.outputs["Is Camera Ray"], ray.outputs["Is Glossy Ray"])
    mix = nodes.new("ShaderNodeMixShader")
    links.new(visible, mix.inputs[0])
    links.new(fill.outputs[0], mix.inputs[1])
    links.new(sky.outputs[0], mix.inputs[2])
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(mix.outputs[0], output.inputs["Surface"])


def light(scene, collection):
    broken_sky(scene)
    scene.view_settings.exposure = .24
    scene.cycles.transparent_max_bounces = 34
    data = bpy.data.lights.new("Pale sunlight spilling past the cloud", "SUN")
    data.color = (.89, .93, 1)
    data.energy = 2.43
    data.angle = math.radians(4.17)
    obj = bpy.data.objects.new(data.name, data)
    collection.objects.link(obj)
    obj.rotation_euler = (-Vector((.38, .53, .75))).to_track_quat("-Z", "Y").to_euler()
    area("Cool reflected light under the pine", (8, -15, 16), (-4.8, 19, 3.4),
         2680, (.91, .96, 1), 19.7, collection)
    area("Slant light on the exposed cleavages", (15, 4.3, 63), (-2.7, 120, -15),
         136000, (.96, .98, 1), 69, collection)
    # Keep the aerosol banks below the gap in the storm ceiling.
    cloud_volume(collection, (0, 810, -320), (
        CloudBand(-40, 14, .0045, 132), CloudBand(-82, 24, .0074, 171),
        CloudBand(-143, 27, .0076, 306), CloudBand(-219, 34, .0070, 514),
        CloudBand(-304, 49, .0054, 702)
    ), ClearAir((0, 0), 91, 212), (.80, .90, 1.0), haze_strength=.74, dimensions=(4200, 3760, 680))
