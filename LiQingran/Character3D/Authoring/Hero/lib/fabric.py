"""The heroine's fabrics for rendering: the material of each of the outfit's cloths (``garments.MATERIALS``), drawn by
nodes from the numbers below and reading no image, so that no picture's pixels reach a garment. One definition, for
every stage that renders the outfit: ``material`` is the way in. Import only inside Blender.

Each cloth is its plain colour and opacity (``COLOURS``), ``ROUGHNESS`` rough, and textured over each piece's UVs,
which are in metres, u round it and v down it (journal 96): the robe's linen crinkled in fine creases that run down it,
each ``CRINKLE`` across and down, ``CRINKLE_DEPTH`` deep; the shirt and the skirt faintly woven, a thread every
``WEAVE``, rising and falling ``WEAVE_DEPTH``; and the sheer a gauze, its own opacity face on and wholly opaque edge
on, as an open weave is seen through more of its threads the more nearly it is seen along it, with a faint sheen and a
dimmer specular than the rest (``GAUZE_SPECULAR``). The rest are plain. These are look-development fabrics, the colours
chosen by eye against the three-view, not textures taken from it.
"""
import math

from . import shading
from .paths import require

# Each cloth's colour and how see-through it is (1 opaque).
COLOURS = {"Shirt": ((0.68, 0.79, 0.86), 1.0), "ShirtBand": ((0.47, 0.61, 0.72), 1.0), "Robe": ((0.90, 0.90, 0.88), 1.0),
           "RobeBand": ((0.84, 0.85, 0.84), 1.0), "Skirt": ((0.025, 0.025, 0.03), 1.0), "Sheer": ((0.035, 0.035, 0.04), 0.72),
           "WaistBand": ((0.018, 0.018, 0.022), 1.0), "Ribbon": ((0.09, 0.42, 0.45), 1.0), "Shoe": ((0.86, 0.86, 0.84), 1.0),
           "ShoeSole": ((0.62, 0.62, 0.60), 1.0)}
ROUGHNESS = 0.75
CRINKLED = ("Robe", "RobeBand")
WOVEN = ("Shirt", "ShirtBand", "Skirt")
GAUZE = ("Sheer",)
CRINKLE = (0.003, 0.018)
CRINKLE_DEPTH = 0.0005
WEAVE = 0.0012
WEAVE_DEPTH = 0.00003
# The gauze's sheen, and its specular level against the plain cloths' (Blender's 0.5): its threads catch less light
# than a smooth face. With a sheen of 0.5 and the plain specular, the black skirt under it read charcoal in the
# review's front view, its mean value 81 against round 6's 59 (journal 96); with these 63.
SHEEN = 0.15
GAUZE_SPECULAR = 0.15


def material(name):
    """A new material for the outfit's cloth ``name``, one of ``garments.MATERIALS``: its colour and opacity, and its
    texture, if it has one."""
    require(name in COLOURS, f"The outfit has no cloth {name!r}: its cloths are {', '.join(COLOURS)}")
    colour, alpha = COLOURS[name]
    graph = shading.Graph(name)
    inputs = {"Base_Color": (*colour, 1.0), "Roughness": ROUGHNESS, "Alpha": alpha}
    if name in CRINKLED or name in WOVEN:
        uv = graph.separate(graph.out(graph.node("ShaderNodeTexCoord"), "UV"))
        u, v = graph.out(uv, "X"), graph.out(uv, "Y")
        if name in CRINKLED:
            # A crease runs along where the noise, stretched down the cloth, crosses its middle.
            stretched = graph.combine(graph.math("DIVIDE", u, CRINKLE[0]), graph.math("DIVIDE", v, CRINKLE[1]), 0.0)
            height = graph.math("ABSOLUTE", graph.math("SUBTRACT", graph.noise(stretched, 1.0, detail=4.0), 0.5))
            inputs["Normal"] = graph.bump(height, 1.0, distance=CRINKLE_DEPTH)
        else:
            # The threads round the cloth and down it cross over and under one another a thread apart.
            waves = [graph.math("SINE", graph.math("MULTIPLY", along, 2.0 * math.pi / WEAVE)) for along in (u, v)]
            inputs["Normal"] = graph.bump(graph.math("MULTIPLY", *waves), 1.0, distance=WEAVE_DEPTH)
    if name in GAUZE:
        facing = graph.out(graph.node("ShaderNodeLayerWeight"), "Facing")
        inputs["Alpha"] = graph.math("ADD", graph.math("MULTIPLY", facing, 1.0 - alpha), alpha)
        inputs["Sheen_Weight"] = SHEEN
        inputs["Specular_IOR_Level"] = GAUZE_SPECULAR
    return graph.surface(graph.out(graph.principled(**inputs), "BSDF"))
