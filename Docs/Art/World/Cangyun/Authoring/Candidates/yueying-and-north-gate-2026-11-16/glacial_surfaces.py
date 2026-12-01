"""Windblown snow, exposed stone and broken ice for the far-north gate."""

import math
from pathlib import Path
import random

import numpy as np
from mathutils import Vector

from landscape import grid, mesh_object, smooth, surface
from mountain_light import math_output
from surface_scans import Scan, map_range, mix_color, noise as texture_noise, photograph_material, scale_vector

TEXTURES = Path(__file__).resolve().parent / "Textures"
DARK_ROCK = Scan("dark_rock", color_k=4, height_k=2, root=TEXTURES)
SNOW_SCAN = Scan("snow_02", height_k=2, root=TEXTURES)
TARN_CENTER = (-11.81, -23.17)
TARN_RADII = (11.20, 15.41)
TARN_LEVEL = 1.51


def tarn_distance(x, y):
    cx, cy = TARN_CENTER
    rx, ry = TARN_RADII
    return np.hypot((x - cx + .192 * (y - cy)) / rx, (y - cy + .62 * np.sin(x * .32)) / ry)


def drift_material():
    material = surface("Undulating snow on steps and rock cuts", (.75, .79, .83), .74)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Subsurface Weight"].default_value = .054
    return photograph_material(material, SNOW_SCAN, (1.85, 2.12, 2.20), (1.0, 1.0, 1.04),
                               .36, .039, (.46, .88), warp=.25)


def rime_on_masonry(material):
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    geometry = nodes.new("ShaderNodeNewGeometry")
    position = geometry.outputs["Position"]
    normal = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geometry.outputs["True Normal"], normal.inputs[0])

    strata = scale_vector(nodes, links, position, (.94, 1.12, 3.28), "Shallow bedding in hewn stone")
    drift = texture_noise(nodes, links, strata, .62, "Eroded mineral bands")
    shift = texture_noise(nodes, links, strata, 2.39, "Breaks in a straight stone vein")["Color"]
    displaced = scale_vector(nodes, links, shift, (.58, .49, .31), "Fragments of the seam")
    warp = nodes.new("ShaderNodeVectorMath")
    warp.operation = "ADD"
    links.new(strata, warp.inputs[0])
    links.new(displaced, warp.inputs[1])
    fractures = nodes.new("ShaderNodeTexVoronoi")
    fractures.label = "Hairline fractures in exposed layers"
    fractures.feature = "DISTANCE_TO_EDGE"
    fractures.inputs["Scale"].default_value = 1.32
    links.new(warp.outputs[0], fractures.inputs["Vector"])
    rift = map_range(nodes, links, fractures.outputs["Distance"], (.007, .032), (.35, 0))
    stone = shader.inputs["Base Color"].links[0].from_socket
    staining = mix_color(nodes, links, rift, stone, (.017, .025, .032, 1))
    links.new(staining, shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.label = "Incised mineral seams"
    bump.invert = True
    bump.inputs["Distance"].default_value = .052
    links.new(shader.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    links.new(rift, bump.inputs["Height"])
    links.new(bump.outputs[0], shader.inputs["Normal"])

    slope = map_range(nodes, links, normal.outputs["Z"], (.05, .78), (.055, .88))
    patches = map_range(nodes, links, drift["Fac"], (.39, .64), (0, 1))
    frost = math_output(nodes, links, "MULTIPLY", slope, patches)
    return photograph_material(material, SNOW_SCAN, (1.23, 1.86, 1.96), (.83, .90, .98),
                               .41, .022, (.42, .89), warp=.31, layer=frost)


def ice_material(name, *, glacier=False):
    material = surface(name, (.20, .32, .36), .34 if glacier else .23)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    position = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    scale = (.41, .56, .18) if glacier else (1.91, 1.47, .81)
    coordinates = scale_vector(nodes, links, position, scale, "Long ice crystals")
    grains = nodes.new("ShaderNodeTexNoise")
    grains.label = "Density of the ice grains"
    grains.inputs["Scale"].default_value = 2.83
    grains.inputs["Detail"].default_value = 4.5
    links.new(coordinates, grains.inputs["Vector"])
    cells = nodes.new("ShaderNodeTexVoronoi")
    cells.feature = "DISTANCE_TO_EDGE"
    cells.inputs["Scale"].default_value = 2.4
    links.new(coordinates, cells.inputs["Vector"])
    rifts = map_range(nodes, links, cells.outputs["Distance"], (.003, .047 if glacier else .038), (.79, 0))
    blue = mix_color(nodes, links, grains.outputs["Fac"], (.13, .235, .281, 1), (.38, .49, .53, 1))
    color = mix_color(nodes, links, rifts, blue, (.47, .59, .63, 1))
    frost = map_range(nodes, links, grains.outputs["Fac"], (.18, .75), (.17, .42))
    relief = nodes.new("ShaderNodeBump")
    relief.invert = True
    relief.inputs["Distance"].default_value = .12 if glacier else .034
    relief.inputs["Strength"].default_value = .61
    links.new(rifts, relief.inputs["Height"])
    links.new(relief.outputs["Normal"], shader.inputs["Normal"])
    links.new(color, shader.inputs["Base Color"])
    links.new(frost, shader.inputs["Roughness"])
    shader.inputs["IOR"].default_value = 1.31
    shader.inputs["Transmission Weight"].default_value = .29 if glacier else .52
    shader.inputs["Coat Weight"].default_value = .31
    shader.inputs["Coat Roughness"].default_value = .12
    shader.inputs["Subsurface Weight"].default_value = .10 if glacier else .032
    return material


def ice_cell(center, sites):
    """Clip an ice plate along the perpendicular bisectors of nearby cracks."""
    ring = [center + Vector(offset) for offset in ((-3.72, -3.72), (3.72, -3.72), (3.72, 3.72), (-3.72, 3.72))]
    for neighbor in sites:
        axis = neighbor - center
        if not .001 < axis.length < 5.0:
            continue
        midpoint = (center + neighbor) * .5
        distances = [(v - midpoint).dot(axis) for v in ring]
        clipped = []
        for i, a in enumerate(ring):
            j = (i + 1) % len(ring)
            left, right = distances[i], distances[j]
            if left <= 0:
                clipped.append(a)
            if (left <= 0) != (right <= 0):
                clipped.append(a.lerp(ring[j], left / (left - right)))
        ring = clipped
    return ring


def broken_tarn(collection, ice):
    rng = random.Random(31493)
    cx, cy = TARN_CENTER
    x, y = np.meshgrid(np.linspace(cx - 15.6, cx + 15.6, 99), np.linspace(cy - 16.8, cy + 16.8, 104))
    radius = tarn_distance(x, y)
    z = TARN_LEVEL - 2.55 * smooth(.89, 1.02, radius)
    water = surface("Dark water between the split ice", (.026, .056, .067), .095, .20)
    water.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = .44
    grid("Tarn water beneath the cracked ice", x, y, z, collection, water, "frozen_tarn")
    sites = [Vector((xx + rng.uniform(-.76, .76), yy + rng.uniform(-.86, .86)))
             for yy in np.arange(cy - 17.5, cy + 17.6, 1.77) for xx in np.arange(cx - 14.6, cx + 15.5, 1.68)]
    for center in sites:
        edge = tarn_distance(*center)
        channel = math.hypot((center.x - cx - 1.62) / 5.05, (center.y - cy - 2.67) / 8.10)
        broken_channel = .91 - .81 * smooth(.34, 1.02, channel)
        if edge > .94 or rng.random() < broken_channel:
            continue
        ring = [(v - center) * rng.uniform(.868, .982) + center for v in ice_cell(center, sites)]
        z = TARN_LEVEL + rng.uniform(.061, .217)
        tilt = Vector((rng.uniform(-.109, .109), rng.uniform(-.081, .081)))
        depth = rng.uniform(.133, .273)
        vertices = [(p.x, p.y, z + (p - center).dot(tilt) - delta) for delta in (depth, 0) for p in ring]
        count = len(ring)
        faces = [tuple(reversed(range(count))), tuple(range(count, count * 2))]
        for i in range(count):
            j = (i + 1) % count
            faces.append((i, j, j + count, i + count))
        obj = mesh_object("Displaced tarn ice", vertices, faces, collection, ice, "ice_floe")
        bevel = obj.modifiers.new("Worn ice edges", "BEVEL")
        bevel.width = .023
        bevel.segments = 2


def ice_teeth(name, tips, collection, material, rng):
    vertices, faces = [], []
    count = 6
    for x, y, z, radius, drop in tips:
        begin = len(vertices)
        lean = rng.uniform(-.59, .59) * radius
        phase = rng.uniform(0, math.tau)
        for t, breadth in ((0, .060), (.22, .35), (.61, .71), (1, 1)):
            for j in range(count):
                a = phase + j * math.tau / count
                r = radius * breadth * rng.uniform(.83, 1.13)
                vertices.append((x + math.cos(a) * r + lean * (1 - t),
                                 y + math.sin(a) * r, z - drop * (1 - t) + .08 * r * math.sin(a * 2)))
        for layer in range(3):
            first = begin + layer * count
            faces.extend((first + i, first + (i + 1) % count,
                          first + count + (i + 1) % count, first + count + i) for i in range(count))
        faces.extend((tuple(reversed(range(begin, begin + count))),
                      tuple(range(begin + 3 * count, begin + 4 * count))))
    return mesh_object(name, vertices, faces, collection, material, "ice_seracs")


def snow_patch(name, center, size, collection, material, rng):
    """A tapered snow deposit following a broken, nonrectangular margin."""
    x, y, z = center
    width, reach, height = size
    rim = []
    count = 14
    tilt = rng.uniform(-.27, .27)
    for i in range(count):
        angle = math.tau * i / count
        span = rng.uniform(.74, 1.16)
        u = width * .5 * math.cos(angle) * span
        v = reach * .5 * math.sin(angle) * span
        rim.append((u, v + tilt * u))
    points = [(x + u * scale, y + v * scale, z + h * height * rng.uniform(.76, 1.05))
              for scale, h in ((.91, -.53), (1, -.13), (.68, .38), (.26, .55)) for u, v in rim]
    faces = [(row + i, row + (i + 1) % count, row + count + (i + 1) % count, row + count + i)
             for row in (0, count, 2 * count) for i in range(count)]
    faces.extend((tuple(reversed(range(count))), tuple(range(3 * count, 4 * count))))
    obj = mesh_object(name, points, faces, collection, material, "snow_drift")
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj
