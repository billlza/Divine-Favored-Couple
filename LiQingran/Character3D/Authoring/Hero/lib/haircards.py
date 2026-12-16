"""The hair cards (``lib/cards.py``) as Blender objects, and their material. Import only inside Blender.

In Blender the cards are alpha-tested, as the runtime's first pass tests them (plan B.3): a texel is drawn where the
atlas's coverage reaches ``atlas.COVERED`` and not at all elsewhere. The runtime's blended edges and its hair shading
come later (plan B.3, B.7); here the cards are shaded to stand beside the strands they were made from in the review.
"""
from dataclasses import dataclass

import bpy
import numpy as np

from . import atlas, cards
from . import scene as stage
from .paths import require
from .shading import Graph

# The pictures of the atlas the material reads, by the file name ``atlas.pictures`` gives each.
PICTURES = ("coverage.png", "depth.png", "number.png", "root_tip.png", "flow.png")
# The hair's colour: all but neutral black, as the strands' fibre is in shadow (``lookdev.dress``: melanin 0.93,
# redness 0.06), a little lighter towards the tips and darker in the depth of a card, and varied strand by strand.
# First matched by eye and by the mean of the back hair's pixels in the review's back view (journal, 2026-11-22, hair
# cards), where a browner base read brown beside the strands; then, once the sheen lay across the strands, raised 1.6
# times with SPECULAR lowered from 0.2 to 0.12, the nearest of five pairs to the strands pixel by pixel over the hair
# in the front and three-quarter views, which the game's cameras are near, and second nearest in the back view
# (journal, 2026-11-23, hair cards).
ROOT_COLOUR = (0.0136, 0.012, 0.0112)
TIP_COLOUR = (0.0256, 0.0216, 0.0192)
DEPTH_SHADE = 0.55
STRAND_VARIATION = 0.25
# Its sheen: a soft highlight drawn out across the strands, as a fibre's is - a cylinder's normals turn round its
# length, not along it, so it spreads a light's reflection round itself and keeps it narrow along itself - warm as the
# strands' is where light passes through the fibre, and broken up strand by strand by the atlas's depth, as a bump this
# strong over this distance. Cycles draws an anisotropic highlight out along the Tangent it is given, and SHEEN_TURN
# turns it a quarter, across the strands: given the strands' own direction, the sheen lay along them, in streaks
# (journal, 2026-11-23, hair cards).
ROUGHNESS = 0.45
ANISOTROPY = 0.85
SHEEN_TURN = 0.25
SPECULAR = 0.12
SPECULAR_TINT = (1.0, 0.8, 0.65)
BUMP = 0.3
BUMP_DISTANCE = 0.0005
# Hair lets light through: the cards add the light that reaches them from behind, through a layer of strands, at this
# share of their colour, as the strands' fibre passes it on - all of it, the most a card can pass on without giving out
# more than its colour lets in. It lifts the inner side of the back hair, which the front cameras see past the neck and
# which only the lights behind reach, a little and no more: of a front view's 540 by 675 pixels, 11,874 were all but
# black without it, 10,322 at half of it and 9,258 with all of it, against the strands' 788, and each step brought the
# cards nearer the strands pixel by pixel (journal, 2026-11-23, hair cards). The rest is the strands' depth, which
# light reaches between them, where an alpha-tested card is opaque.
TRANSLUCENCY = 1.0
# Blender's GREATER_THAN is strict: a texel is drawn whose coverage reaches atlas.COVERED, tested from just below it.
ALPHA_TEST = atlas.COVERED - 1e-6


def images(folder):
    """The atlas's pictures, written in ``folder`` by the stage (``atlas.pictures``), as Blender images that are read as
    data, not colour."""
    loaded = {}
    for name in PICTURES:
        path = folder / name
        require(path.is_file(), f"The atlas has no {name} in {folder}")
        image = bpy.data.images.load(str(path), check_existing=False)
        image.colorspace_settings.name = "Non-Color"
        require(tuple(image.size) == ((atlas.FLOW_SIZE,) * 2 if name == "flow.png" else (atlas.SIZE,) * 2),
                f"{path} is {tuple(image.size)} pixels, not the atlas's size")
        loaded[name] = image
    return loaded


def material(name, pictures, opaque):
    """The cards' material: the atlas's coverage tested against ``atlas.COVERED`` - or nothing tested, ``opaque``, for
    the cap and the knot's body - the colour from the strand number, the root-to-tip position and the depth, a sheen
    drawn out across the flow (SHEEN_TURN), and the light let through from behind (TRANSLUCENCY). The atlas's pictures are read no
    further than their edges: a card's texture coordinates keep a filtered read inside its slot (``atlas.INSET``)."""
    g = Graph(name)

    def picture(file, interpolation="Linear"):
        node = g.node("ShaderNodeTexImage", interpolation=interpolation, extension="EXTEND")
        node.image = pictures[file]
        return node

    number = g.out(picture("number.png", "Closest"), "Color")
    root_tip = g.out(picture("root_tip.png"), "Color")
    depth = g.out(picture("depth.png"), "Color")
    shade = g.math("MULTIPLY_ADD", g.math("SUBTRACT", number, 0.5), STRAND_VARIATION, 1.0)
    shade = g.math("MULTIPLY", shade, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", depth, DEPTH_SHADE)))
    colour = g.mix(root_tip, (*ROOT_COLOUR, 1.0), (*TIP_COLOUR, 1.0))
    colour = g.mix(1.0, colour, g.combine(shade, shade, shade), blend="MULTIPLY")
    # The flow is a direction in the slot, across (red) and along (green), each mapped from -1..1 to 0..1. Across the
    # card is the texture's first axis, whose direction on the surface the tangent node gives; along it is square to
    # that within the surface. The sheen's direction has no sign.
    flow = g.separate(g.vector_math("SUBTRACT", g.vector_math("MULTIPLY", g.out(picture("flow.png"), "Color"), (2.0, 2.0, 2.0)),
                                    (1.0, 1.0, 1.0)))
    tangent = g.out(g.node("ShaderNodeTangent", direction_type="UV_MAP"), "Tangent")
    normal = g.out(g.node("ShaderNodeNewGeometry"), "Normal")
    up = g.vector_math("CROSS_PRODUCT", normal, tangent)
    strand = g.vector_math("ADD", g.vector_math("SCALE", tangent, scale=g.out(flow, "X")),
                           g.vector_math("SCALE", up, scale=g.out(flow, "Y")))
    bumped = g.bump(g.math("SUBTRACT", 1.0, depth), BUMP, BUMP_DISTANCE)
    shader = g.principled(Base_Color=colour, Roughness=ROUGHNESS, Anisotropic=ANISOTROPY, Anisotropic_Rotation=SHEEN_TURN,
                          Tangent=g.vector_math("NORMALIZE", strand), Specular_IOR_Level=SPECULAR,
                          Specular_Tint=(*SPECULAR_TINT, 1.0), Normal=bumped)
    passed = g.mix(1.0, colour, (TRANSLUCENCY, TRANSLUCENCY, TRANSLUCENCY, 1.0), blend="MULTIPLY")
    through = g.node("ShaderNodeBsdfTranslucent", inputs={"Color": passed, "Normal": bumped})
    lit = g.node("ShaderNodeAddShader")
    g.tree.links.new(shader.outputs[0], lit.inputs[0])
    g.tree.links.new(g.out(through), lit.inputs[1])
    if opaque:
        return g.surface(g.out(lit))
    tested = g.math("GREATER_THAN", g.out(picture("coverage.png"), "Color"), ALPHA_TEST)
    return g.surface(g.mix_shader(tested, g.out(g.node("ShaderNodeBsdfTransparent")), g.out(lit)))


def materials(pictures):
    """The cards' materials, made once for every level of detail: the alpha-tested one, and the opaque one of the
    parts ``cards.OPAQUE``."""
    return {"tested": material("HairCards", pictures, opaque=False), "opaque": material("HairShell", pictures, opaque=True)}


def build(hair, lod, made, destination):
    """One object for each part of the level of detail ``lod`` of ``hair`` (``cards.Hair``), named
    HairCards_LOD<lod>_<part>, with its texture coordinates, the hull's normals, each triangle's layer and card, and
    the material of ``made`` (``materials``) that it takes. Returns ``{name: (object, None)}``."""
    built = {}
    for part, mesh in hair.lods[lod].items():
        name = f"HairCards_LOD{lod}_{part}"
        require(name not in bpy.data.objects, f"An object {name} is already in the file")
        corners = mesh.triangles.reshape(-1)
        obj = stage.mesh_object(name, mesh.points, corners, np.arange(0, len(corners), 3), destination, uv=mesh.uv[corners])
        obj.data.normals_split_custom_set_from_vertices(mesh.normals.tolist())
        for attribute, values in (("layer", mesh.layer), ("card", mesh.card)):
            layer = obj.data.attributes.new(attribute, "INT", "FACE")
            layer.data.foreach_set("value", values.astype(np.int32))
        stage.assign(obj, made["opaque"] if part in cards.OPAQUE else made["tested"])
        built[name] = (obj, None)
    return built


@dataclass(frozen=True, eq=False)
class Made:
    """What ``make`` makes: the cards (``cards.Hair``), their atlas (``atlas.Atlas``) and the objects of each level of
    detail built, ``{level: {name: (object, None)}}``."""
    hair: object
    atlas: object
    levels: dict


def make(groomed, field, scalp_points, scalp_triangles, folder, levels):
    """The hair cards of ``groomed`` on ``field`` (``cards.make``), their atlas rasterised and written into ``folder``,
    read back as their material, and the levels of detail ``levels`` built, each into a collection of its own."""
    hair = cards.make(groomed, field, scalp_points, scalp_triangles)
    require(len(levels) > 0 and len(set(levels)) == len(levels) and set(levels) <= set(range(len(hair.lods))),
            f"The levels of detail {levels} are not distinct levels the cards have (0 to {len(hair.lods) - 1})")
    drawn = atlas.rasterise(hair.drawn)
    folder.mkdir(exist_ok=True)
    for name, data in atlas.pictures(drawn).items():
        (folder / name).write_bytes(data)
    made = materials(images(folder))
    built = {level: build(hair, level, made, stage.collection(f"HairCards_LOD{level}")) for level in levels}
    return Made(hair=hair, atlas=drawn, levels=built)
