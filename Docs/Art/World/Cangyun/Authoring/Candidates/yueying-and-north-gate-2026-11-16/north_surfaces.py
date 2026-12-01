"""Separate rock, scree and snow scans with wind-eroded boundaries."""

import numpy as np

from glacial_surfaces import DARK_ROCK, SNOW_SCAN, TEXTURES
from landscape import surface
from mountain_light import math_output
from surface_scans import Scan, map_range, noise, photograph_material, scale_vector

CLIFF_SCAN = Scan("cliff_side", height_k=2, root=TEXTURES)
SCREE_SCAN = Scan("rocky_gravel", root=TEXTURES)
SNOW_ATTR = "Wind-packed snow"
ROCK_ATTR = "Exposed escarpment"


def point_weights(obj, name, values):
    attribute = obj.data.attributes.new(name, "FLOAT", "POINT")
    attribute.data.foreach_set("value", np.ascontiguousarray(values, dtype=np.float32).ravel())


def snow_layer(material, repeat, relief, *, grain_scale=2.38, transition=(.36, .64)):
    nodes, links = material.node_tree.nodes, material.node_tree.links
    packed = nodes.new("ShaderNodeAttribute")
    packed.attribute_name = SNOW_ATTR
    position = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    grain = scale_vector(nodes, links, position, (1.32, 3.1, 1.1), "Wind direction")
    erosion = noise(nodes, links, grain, grain_scale, "Wind-scoured snow edge")["Fac"]
    erosion = map_range(nodes, links, erosion, (.15, .87), (-.16, .16))
    edge = math_output(nodes, links, "ADD", packed.outputs["Fac"], erosion)
    mask = map_range(nodes, links, edge, transition)
    return photograph_material(material, SNOW_SCAN, repeat, (.96, .99, 1.04), .45, relief, (.47, .88),
                               warp=.40, layer=mask)


def basin_material():
    material = photograph_material(surface("Coarse moraine under the thin snow", (.16, .16, .17), .85),
                                   SCREE_SCAN, (1.65, 1.88, 1.8), (.66, .77, .93), .22, .083, (.57, .92), warp=.62)
    photograph_material(material, CLIFF_SCAN, (5.14, 4.63, 4.24), (.53, .62, .72),
                        .20, .43, (.56, .92), warp=1.26, layer=ROCK_ATTR)
    return snow_layer(material, (2.53, 2.15, 1.85), .039)


def cliff_material(name, repeat_scale):
    rock_repeat = tuple(m * repeat_scale for m in (7.23, 6.99, 5.98))
    snow_repeat = tuple(m * repeat_scale for m in (5.9, 6.2, 5.1))
    material = photograph_material(surface(name, (.14, .16, .19), .81), CLIFF_SCAN,
                                   rock_repeat, (.51, .61, .73), .14, .47, (.59, .95), warp=2.36)
    return snow_layer(material, snow_repeat, .043, grain_scale=.44 / repeat_scale, transition=(.27, .59))


def trail_material():
    material = photograph_material(surface("Cold split faces of the half-buried flagstones", (.13, .16, .18), .77),
                                   DARK_ROCK, (1.32, 1.60, 1.16), (1.89, 2.16, 2.41), .31, .084, (.53, .87), warp=.24)
    return snow_layer(material, (1.03, .96, 1.17), .021, transition=(.46, .69))
