"""Wood, ancient fired tiles, eroded limewash, clay and rain-dark earth."""

from pathlib import Path

import bpy
import numpy as np

from landscape import surface
from mountain_light import math_output
from surface_scans import Scan, BARK, EARTH, MASONRY, STONE, TIMBER, TIMBER_UV, map_range, mix_color, noise, photograph_material
from youdu_materials import PLASTER


HESSIAN = Scan("hessian_380", color_k=1, root=Path(__file__).resolve().parent / "Textures")
SCANS = (EARTH, BARK, MASONRY, STONE, TIMBER, PLASTER, HESSIAN)
SURFACE_UV = "Surface metres"


def scanned(name, scan, tint, gain, repeat, relief, *, uv=None, warm=.58):
    material = photograph_material(surface(name, tint, .76), scan, repeat, gain, warm, relief, (.47, .93),
                                   uv_name=uv or SURFACE_UV, warp=0)
    material["walk_repeat"] = repeat
    material["walk_texture"] = next(scan.files())[0]
    return material


def sackcloth():
    return scanned("Handsewn jute grain sacking", HESSIAN, (.46,.30,.14), (.96,.82,.64),
                   (.274,.274,.274), .0016, uv="Sack weave", warm=.78)


def metric_uvs():
    """Choose UV axes in the mesh's own frame, before houses are placed and rotated."""
    mapped = set()
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.data in mapped or not any(m and m.get("scan_uv") == SURFACE_UV for m in obj.data.materials):
            continue
        mesh = obj.data
        mapped.add(mesh)
        uv = (mesh.uv_layers.get(SURFACE_UV) or mesh.uv_layers.new(name=SURFACE_UV)).uv
        for polygon in mesh.polygons:
            dominant = int(np.argmax(np.abs(polygon.normal)))
            axes = (1, 2) if dominant == 0 else ((0, 2) if dominant == 1 else (0, 1))
            for loop in polygon.loop_indices:
                p = mesh.vertices[mesh.loops[loop].vertex_index].co
                uv[loop].vector = (p[axes[0]], p[axes[1]])


def weather_infill(material, clay):
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    p = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    axis = nodes.new("ShaderNodeSeparateXYZ")
    links.new(p, axis.inputs[0])
    grime = noise(nodes, links, p, 2.76, "Frayed edge of the missing limewash")["Fac"]
    offset = map_range(nodes, links, grime, (.29, .73), (-.78, .78))
    wet_height = math_output(nodes, links, "ADD", axis.outputs["Z"], offset)
    decay = map_range(nodes, links, wet_height, (-.48, 1.0), (.89, 0))
    input_color = shader.inputs["Base Color"].links[0].from_socket
    links.new(mix_color(nodes, links, decay, input_color, (*clay, 1)), shader.inputs["Base Color"])
    return material


def materials():
    return {
        "ground": scanned("Compact wet loam with leaf litter", EARTH, (.22, .165, .106),
                          (.88, .74, .62), (2.12, 2.87, 2.4), .038),
        "plaster": weather_infill(scanned("Weathered limewash with exposed mud", PLASTER, (.71, .59, .44),
                                         (1.26, 1.12, .90), (2.3, 2.7, 2.65), .054), (.24, .131, .067)),
        "earth": weather_infill(scanned("Ochre clay and eroded rammed earth", PLASTER, (.55, .36, .19),
                                       (.98, .70, .48), (2.5, 1.91, 2.5), .066), (.145, .096, .050)),
        "stone": scanned("Moss-dark field stone", MASONRY, (.26, .27, .20), (.60, .65, .52),
                         (2.2, 1.85, 1.7), .074),
        "tile": scanned("Uneven grey kiln-fired pantiles", STONE, (.26, .27, .25), (.58, .62, .63),
                        (1.27, 1.47, 1.1), .027, warm=.29),
        "wood": scanned("Hand-hewn and worn timber", TIMBER, (.28, .19, .115), (.78, .65, .49),
                        (1.28, 1.28, 1.2), .041, uv=TIMBER_UV),
        "oldwood": scanned("Dark weathered timber", TIMBER, (.17, .12, .079), (.57, .47, .34),
                           (1.18, 1.15, 1.4), .035, uv=TIMBER_UV),
        "bark": scanned("Rain-scored bark of the landing trees", BARK, (.21, .161, .115),
                        (.82, .74, .61), (.97, 1.04, 2.05), .15),
        "cane": surface("Wattle, rushes and tied reeds", (.28, .186, .085), .84),
        "clay": surface("Glazed charcoal-brown rain jars", (.089, .060, .048), .26),
        "water": surface("Rain in the roadside hollows", (.044, .046, .036), .14),
        "leaves": [surface(f"Woodland leaves {index + 1}", tint, .83) for index, tint in enumerate((
            (.052, .079, .020), (.107, .126, .032), (.182, .166, .061), (.069, .098, .048),
        ))],
        "litter": [surface(f"Fallen leaf {index + 1}", tint, .92) for index, tint in enumerate((
            (.115, .057, .024), (.151, .088, .044), (.074, .061, .032),
        ))],
        "grass": [surface(f"Roadside herb {index + 1}", tint, .86) for index, tint in enumerate((
            (.054, .083, .026), (.104, .144, .050), (.249, .194, .095),
        ))],
    }
