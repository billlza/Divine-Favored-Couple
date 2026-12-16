"""Wood, ancient fired tiles, eroded limewash, clay and rain-dark earth."""

from pathlib import Path

import bpy
import numpy as np
import pingxi_cartway
import pingxi_flax
import pingxi_kiln
import pingxi_paving
import pingxi_wicker
from landscape import surface
from mountain_light import math_output
from pingxi_herb_maps import NAME, PIN, SPAN, UV
from pingxi_palms import NAME as HAND_NAME
from pingxi_skin import NAME as PORTRAIT_NAME
from surface_scans import (
    BARK,
    EARTH,
    MASONRY,
    STONE,
    TIMBER,
    TIMBER_UV,
    Scan,
    map_range,
    mix_color,
    noise,
    photograph_material,
)
from youdu_materials import PLASTER

HESSIAN = Scan("hessian_380", color_k=1, root=Path(__file__).resolve().parent / "Textures")
HERBS = Scan(NAME, color_k=1, root=HESSIAN.root)
CARTWAY = Scan(pingxi_cartway.NAME, color_k=pingxi_cartway.COLOR_K, root=HESSIAN.root)
PAVING = Scan(pingxi_paving.NAME, color_k=pingxi_paving.COLOR_K, root=HESSIAN.root)
PORTRAITS = Scan(PORTRAIT_NAME, color_k=1, root=HESSIAN.root)
PALMS = Scan(HAND_NAME, color_k=1, root=HESSIAN.root)
GLAZE = Scan(pingxi_kiln.NAME, color_k=1, root=HESSIAN.root)
FLAX = Scan(pingxi_flax.NAME, color_k=1, root=HESSIAN.root)
WICKER = Scan(pingxi_wicker.NAME, color_k=1, root=HESSIAN.root)
SCANS = (EARTH, BARK, MASONRY, STONE, TIMBER, PLASTER, HESSIAN, HERBS, CARTWAY, PAVING, PORTRAITS, PALMS, GLAZE, FLAX, WICKER)
SURFACE_UV = "Surface metres"


def scanned(name, scan, tint, gain, repeat, relief, *, uv=None, warm=.58, roughness=(.47, .93)):
    material = photograph_material(surface(name, tint, .76), scan, repeat, gain, warm, relief, roughness,
                                   uv_name=uv or SURFACE_UV, warp=0)
    material["walk_repeat"] = repeat
    material["walk_texture"] = next(scan.files())[0]
    material["walk_roughness"] = roughness
    # Metal uses a linear remap of the measured scalar. Keep the response
    # identical in Cycles, even on the polished rim of a glazed vessel.
    mapping = material.node_tree.nodes["Principled BSDF"].inputs["Roughness"].links[0].from_node
    if mapping.type != "MAP_RANGE":
        raise ValueError(f"Missing roughness mapping on {name}")
    mapping.interpolation_type = "LINEAR"
    return material


def sackcloth():
    return scanned("Handsewn jute grain sacking", HESSIAN, (.46, .30, .14), (.96, .82, .64),
                   (.274, .274, .274), .0016, uv="Sack weave", warm=.78)


def paint(material, layer, coverage):
    """Mix vertex pigment with a scanned surface. Alpha gives its local exposure."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    tint = nodes.new("ShaderNodeAttribute")
    tint.attribute_name = layer
    material["walk_exposure"] = coverage
    exposure = math_output(nodes, links, "MULTIPLY", tint.outputs["Alpha"], coverage)
    base = nodes["Principled BSDF"].inputs["Base Color"]
    links.new(mix_color(nodes, links, exposure, tint.outputs["Color"], base.links[0].from_socket), base)
    return exposure


def silt(material, layer, coverage):
    """At a road seam the same sediment covers the pigment, pores and specular lobe."""
    exposure = paint(material, layer, coverage)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    roughness = shader.inputs["Roughness"]
    blend = nodes.new("ShaderNodeMix")
    blend.data_type = "FLOAT"
    blend.inputs[2].default_value = roughness.default_value
    links.new(exposure, blend.inputs[0])
    links.new(roughness.links[0].from_socket, blend.inputs[3])
    links.new(blend.outputs[0], roughness)
    bump = shader.inputs["Normal"].links[0].from_node
    if bump.type != "BUMP" or bump.inputs["Strength"].is_linked:
        raise ValueError(f"Expected a single relief layer on {material.name}")
    links.new(exposure, bump.inputs["Strength"])
    material["walk_silt"] = True


def metric_uvs():
    """Choose UV axes in the mesh's own frame, before houses are placed and rotated."""
    mapped = set()
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.data in mapped or not any(m and m.get("scan_uv") == SURFACE_UV for m in obj.data.materials):
            continue
        mesh = obj.data
        mapped.add(mesh)
        # Tailored pieces already follow a continuous warp from hem to collar.
        if mesh.uv_layers.get(SURFACE_UV):
            continue
        uv = mesh.uv_layers.new(name=SURFACE_UV).uv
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


def glaze():
    material = scanned("Glazed charcoal-brown rain jars", GLAZE, (.089, .060, .048), (1., 1., 1.),
                       pingxi_kiln.SPAN, .00131, uv=pingxi_kiln.UV, warm=.96, roughness=(.165, .796))
    paint(material, "Kiln colour", .843)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .206
    shader.inputs["Coat Roughness"].default_value = .184
    return material


def wicker():
    material = scanned("Split osier and reed skin", WICKER, (.281, .193, .091), (.86, .84, .79),
                       pingxi_wicker.SPAN, pingxi_wicker.RELIEF, uv=pingxi_wicker.UV, warm=.87, roughness=(.37, .88))
    paint(material, pingxi_wicker.TINT, .548)
    return material


def rainwater():
    material = surface("Rain in the roadside hollows", (.036, .035, .020), .116)
    material["walk_reflections"] = True
    tree = material.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["IOR"].default_value = 1.333
    coordinates = tree.nodes.new("ShaderNodeTexCoord")
    ripple = tree.nodes.new("ShaderNodeTexNoise")
    ripple.inputs["Scale"].default_value = 8.1
    ripple.inputs["Detail"].default_value = 2
    tree.links.new(coordinates.outputs["Object"], ripple.inputs["Vector"])
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = .0029
    tree.links.new(ripple.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def materials():
    leaves = scanned("Leaf ribs and drying edges", HERBS, (.061, .1, .034), (.91, .92, .85), SPAN, .0012, uv=UV, warm=.91)
    leaves["walk_attachment"] = PIN
    return {
        "ground": scanned("Compact wet loam with leaf litter", EARTH, (.22, .165, .106),
                          (.88, .74, .62), (2.12, 2.87, 2.4), .038),
        "cartway": scanned("Wheel ruts in damp earth", CARTWAY, (.15, .101, .058), (1., 1., 1.),
                           pingxi_cartway.SPAN, pingxi_cartway.RELIEF, warm=.82, roughness=(.186, .95)),
        "paving": scanned("Worn flagstones inside the gate", PAVING, (.13, .11, .088),
                          (.94, .97, .98), pingxi_paving.SPAN, .024, warm=.72, roughness=(.203, .91)),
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
        "wicker": wicker(),
        "clay": glaze(),
        "water": rainwater(),
        "leaves": [surface(f"Woodland leaves {index + 1}", tint, .83) for index, tint in enumerate((
            (.052, .079, .020), (.107, .126, .032), (.182, .166, .061), (.069, .098, .048),
        ))],
        "herbs": leaves,
    }
