"""Suspended waterfall with refractive curtains, frayed streams and droplets."""

import math
import random

from mathutils import Vector
import numpy as np

from cangbo_layout import CAMERA, FORWARD, point, rays
from landscape import mesh_object, noise, smooth, surface, terrain_tree
from mountain_light import math_output
from surface_scans import map_range, noise as shader_noise, scale_vector


# Projected centre line, half span, and the slight forward curl at the drop.
FLOW = ((41, 1500, 29, 0), (59, 1476, 29, -.06), (82, 1442, 41, -.22),
        (101, 1417, 47, -.87), (123, 1385, 50, -1.48), (154, 1365, 55, -3.31),
        (204, 1346, 65, -5.12), (259, 1327, 68, -6.72), (319, 1315, 72, -6.72),
        (383, 1304, 83, -6.5), (453, 1273, 83, -5.81), (524, 1250, 83, -5.11),
        (587, 1235, 79, -4.37), (638, 1222, 64, -3.52), (683, 1204, 43, -3.06),
        (718, 1178, 14, -2.39))


def curtain_material():
    material = surface("Foam and clear strands in the suspended waterfall", (.69, .81, .89), .235)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    water = nodes["Principled BSDF"]
    water.inputs["IOR"].default_value = 1.333
    water.inputs["Transmission Weight"].default_value = .29
    water.inputs["Coat Weight"].default_value = .28
    water.inputs["Coat Roughness"].default_value = .13
    water.inputs["Emission Color"].default_value = (.55, .70, .81, 1)
    water.inputs["Emission Strength"].default_value = .21
    geometry = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    striation = scale_vector(nodes, links, geometry, (1.8, 1.6, .24), "Falling streaks")
    grain = shader_noise(nodes, links, striation, 6.3, "Aerated stream and droplets")["Fac"]
    relief = nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = .28
    relief.inputs["Distance"].default_value = .052
    links.new(grain, relief.inputs["Height"])
    links.new(relief.outputs[0], water.inputs["Normal"])
    thickness = nodes.new("ShaderNodeAttribute")
    thickness.attribute_name = "Aeration"
    grain = map_range(nodes, links, grain, (.21, .84), (.31, 1))
    weight = math_output(nodes, links, "MULTIPLY", grain, thickness.outputs["Fac"])
    air = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(weight, mix.inputs[0])
    links.new(air.outputs[0], mix.inputs[1])
    links.new(water.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return material


def waterfall(collection, wall):
    rng = random.Random(1422)
    geometry = terrain_tree([wall]).tree
    py, px, span, curl = np.asarray(FLOW).T
    p, _, _, _ = geometry.ray_cast(Vector(CAMERA), Vector(rays(px[0], py[0])).normalized(), 900)
    if p is None:
        raise ValueError("Missing rock at the waterfall source")
    source = float((np.asarray(p) - CAMERA) @ FORWARD)
    material = curtain_material()
    vertices, faces, strengths = [], [], []
    for _ in range(139):
        u = rng.uniform(-1, 1)
        start = rng.uniform(45, 92)
        end = 713 - 76 * (u + .46) ** 2 + rng.uniform(-105, 20)
        width = rng.uniform(.75, 4.60) * (1.11 - .26 * abs(u))
        stream = np.linspace(start, end, 111)
        t = (stream - start) / (end - start)
        flow = np.interp(stream, py, px) + u * np.interp(stream, py, span)
        flow += (3.0 + 3.4 * t) * noise(u * 71.2, stream * .62, 17.4, 934)
        flow += 5.2 * smooth(.30, .95, t) * noise(u * 123, stream * .31, 29, 578)
        depth = source + np.interp(stream, py, curl) + rng.uniform(-.66, .52)
        # Narrow tips break apart and keep gaps between the lower silver strands.
        breadth = width * (1 - .77 * smooth(.76, 1, t)) * (1 + .38 * noise(flow, stream, 7.4, 137))
        shape = (1 - .92 * smooth(.87, 1, t)) * (.32 + .65 * smooth(48, 127, stream))
        current = .34 + .65 * smooth(-.44, .61, noise(u * 43, stream * .16, 9.7, 235))
        shape *= rng.uniform(.36, .94) * current * (1 - .34 * abs(u) ** 1.4)
        first = len(vertices)
        p = point(flow[:, None] + breadth[:, None] * np.array((-.52, 0, .49)), stream[:, None],
                  depth[:, None] + np.array((.04, -.12, .024)))
        vertices.extend(p.reshape(-1, 3).tolist())
        strengths.extend(np.repeat(shape, 3))
        for j in range(len(stream) - 1):
            for k in (0, 1):
                a = first + 3 * j + k
                faces.append((a, a + 1, a + 4, a + 3))
    obj = mesh_object("Frayed falling sheets held above the chasm", vertices, faces, collection, material,
                      "hanging_waterfall")
    attr = obj.data.attributes.new("Aeration", "FLOAT", "POINT")
    attr.data.foreach_set("value", np.asarray(strengths, dtype=np.float32))
    obj.data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    obj["source_point"] = point(px[0], py[0], source).tolist()
    obj["source_depth_m"] = source
    droplets(source, collection)
    return obj


def droplets(source, collection):
    rng = random.Random(9705)
    material = surface("Rounded water pearls caught in flight", (.69, .79, .86), .18)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["IOR"].default_value = 1.333
    shader.inputs["Transmission Weight"].default_value = .43
    vertices, faces = [], []
    py, px, _, _ = np.asarray(FLOW).T
    for _ in range(970):
        y = rng.triangular(152, 758, 577)
        x = float(np.interp(y, py, px)) + rng.uniform(-69, 42)
        depth = source + rng.uniform(-10, -1)
        radius = rng.uniform(.022, .11)
        a = len(vertices)
        p = point(x, y, depth)
        vertices.extend([tuple(p + radius * np.asarray(delta)) for delta in
                         ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.85), (0, 0, -1.85))])
        faces.extend((a + j, a + (j + 1) % 4, a + 4) for j in range(4))
        faces.extend((a + (j + 1) % 4, a + j, a + 5) for j in range(4))
    mesh_object("Isolated airborne droplets below the falls", vertices, faces, collection, material, "hanging_droplets")
