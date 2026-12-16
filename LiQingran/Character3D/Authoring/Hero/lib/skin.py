"""Procedural skin: no photograph or reference image contributes a single pixel.

Colour zones are soft regions anchored on the head's own landmarks and
evaluated in object space, so the head and the body shade continuously across
the neck seam. The lips, and round the eyes the liner, the fold of the double lid, the shadow over the lids and
the flush below them, are per-vertex masks found on the mesh itself (``makeup``).

The body's skin (``body_material``) is the head's without what belongs to the face: the same tone, mottle, folds,
roughness, pores and scattering, built by the same lines (``_layers``) and evaluated in the same object space at the
same scale, so that where the two meet at the neck they are one skin. The face's zones end short of the seam and the
masks are nothing there (``tests/test_figure_skin.py``, ``tests/test_makeup.py``), and the masks are nothing on every
vertex of the body (``paint``).

Each shader has a bake mode (``baking``, for ``stages/s40_bake.py``): no occlusion node and no pores. The folds' shadow
is baked as a mask of its own (``cavity_material``) and laid on by whatever shades the baked skin (``textured_material``),
and the pores are drawn into a tileable normal map in numpy (``lib/micro.py``), which shares their numbers with the
shader; the scalp's dark under the hair is laid into the colour and the roughness that are baked.
"""
from collections import namedtuple

import numpy as np

from . import ict, makeup, micro, proportion, skinatlas
from .paths import require
from .shading import Graph, float_attribute

L = ict.LANDMARKS_68
# The eye make-up, by the masks it is painted with (``makeup.lid_masks``), in the order it is laid on: how much of its
# colour each lays over the skin where its mask is whole, and the colour. A warm, rosy brown shadow over the lids,
# deepest along the lashes and towards the outer corner, past which it runs on rising; the fold of the double lid in a
# deeper brown; a thin dark brown liner along the lashes; and a rosy pink flush over the roll of skin under the lower
# lashes, deepest towards the outer corner, as both paintings have it.
EYE_MAKEUP = {
    "shadow": (1.0, (0.505, 0.205, 0.160)),
    "crease": (0.75, (0.300, 0.130, 0.100)),
    "liner": (0.92, (0.040, 0.022, 0.018)),
    "flush": (0.75, (0.840, 0.415, 0.430)),
}


def anchors(points):
    """Zone centres in head space, on the subject's left (+X); shaders mirror them."""
    eye = 0.25 * (points[L[42]] + points[L[45]] + points[L[43]] + points[L[46]])
    return {
        "cheek": 0.5 * (points[L[45]] + points[L[54]]) + np.array([0.004, 0.0, 0.004]),
        # Under the cheekbone, where the cheek handle of a style sits.
        "hollow": sum(share * points[L[index]] for index, share in proportion.HANDLES["cheek"].blend.items()),
        "under_eye": 0.5 * (points[L[46]] + points[L[47]]) + np.array([0.0, 0.0, -0.007]),
        "nose": points[L[30]],
        "chin": points[L[8]] + np.array([0.0, 0.0, 0.012]),
        "eye": eye,
        "lid": 0.5 * (points[L[43]] + points[L[44]]) + np.array([0.0, 0.0, 0.004]),
        "forehead": points[L[27]] + np.array([0.0, 0.0, 0.045]),
        "ear": np.array([abs(points[L[16]][0]) + 0.012, points[L[16]][1] + 0.022, points[L[16]][2]]),
        "mouth": 0.5 * (points[L[62]] + points[L[66]]),
    }


# What the skin's shader is made of, as the sockets its lines end in: its colour, its roughness and its normal.
Layers = namedtuple("Layers", "color roughness normal")
# Deep folds - the nostrils, the ear canals, the corners of the mouth - hold shadow, not scattered light: the skin's own
# occlusion within FOLD_REACH (metres at life size) darkens it from where the occlusion is FOLD[0] to where it is FOLD[1],
# by up to FOLD_SHARE, towards FOLD_COLOR. The cavity mask the bake makes is that occlusion (``cavity_material``), with
# CAVITY_SAMPLES rays from each of the bake's samples where the render casts 8.
FOLD_REACH = 0.010
FOLD = (0.60, 0.25)
FOLD_SHARE = 0.85
FOLD_COLOR = (0.085, 0.040, 0.035, 1.0)
CAVITY_SAMPLES = 16
# The thickness mask (``thickness_material``) is the share of rays cast into the skin that travel THICKNESS_REACH
# (metres at life size) without meeting it again: 1 where the skin is thick, less where it is thin enough to let light
# through, the rim of the ear (2 to 5 mm) and the wings of the nose (3 to 4 mm) the least.
THICKNESS_REACH = 0.012
THICKNESS_SAMPLES = 16
# Under the hair the scalp is shaded dark and matt, so thin spots in the groom do not read as bald: where the scalp
# mask rises from SCALP[0] to SCALP[1].
UNDER_HAIR_COLOR = (0.012, 0.010, 0.010, 1.0)
UNDER_HAIR_ROUGHNESS = 0.8
SCALP = (0.2, 0.7)
# The roughness of the body where no mask of roughness is baked for it (``textured_material``): the shader's, where its
# finer noise is at its mean.
BODY_ROUGHNESS = 0.33


def _folded(g, occlusion, color):
    """``color`` darkened in the folds, by the skin's own ``occlusion`` (FOLD)."""
    return g.mix(g.math("MULTIPLY", g.smoothstep(occlusion, *FOLD), FOLD_SHARE), color, FOLD_COLOR)


def _layers(g, scale, zones, baking):
    """The skin's layers in the graph ``g``, at ``scale`` times life size: the face's with them where ``zones`` (from
    ``anchors``) are given, and none of the face's where ``zones`` is None, for the body. What the two share is made by
    the same lines, in the same order, and so is evaluated alike: in object space, at the same scale. ``baking`` leaves
    out the folds' occlusion and the pores."""
    position = g.object_coordinates()
    face = zones is not None
    if face:
        parts = g.separate(position)
        mirrored = g.combine(g.math("ABSOLUTE", g.out(parts, "X")), g.out(parts, "Y"), g.out(parts, "Z"))

    def zone(name, inner, outer):
        distance = g.vector_math("DISTANCE", mirrored, tuple(float(v) for v in zones[name]))
        return g.smoothstep(distance, outer * scale, inner * scale)

    mottle = g.noise(position, scale=95.0 / scale, detail=4.0, roughness=0.55)
    fine = g.noise(position, scale=900.0 / scale, detail=3.0, roughness=0.6)
    # Fair and rosy rather than golden: both paintings give her porcelain skin with a warm, peach glow. Sampled on
    # the cheek, the paintings are as bright as the renders but redder; the view transform takes some of it away.
    color = g.mix(mottle, (0.785, 0.462, 0.322, 1.0), (0.825, 0.503, 0.338, 1.0))
    if face:
        color = g.mix(g.math("MULTIPLY", zone("forehead", 0.020, 0.075), 0.35), color, (0.810, 0.492, 0.335, 1.0))
        # Blush over the apples of the cheeks, and a little of it on the nose, the chin and the ears.
        color = g.mix(g.math("MULTIPLY", zone("cheek", 0.006, 0.040), 0.62), color, (0.800, 0.340, 0.330, 1.0))
        color = g.mix(g.math("MULTIPLY", zone("nose", 0.004, 0.020), 0.36), color, (0.760, 0.360, 0.325, 1.0))
        color = g.mix(g.math("MULTIPLY", zone("chin", 0.004, 0.022), 0.16), color, (0.740, 0.385, 0.335, 1.0))
        color = g.mix(g.math("MULTIPLY", zone("ear", 0.012, 0.045), 0.40), color, (0.740, 0.340, 0.290, 1.0))
        # Around the eyes the skin is thin and a little redder; the lids are a little rosy under their make-up.
        color = g.mix(g.math("MULTIPLY", zone("eye", 0.006, 0.026), 0.12), color, (0.720, 0.400, 0.345, 1.0))
        color = g.mix(g.math("MULTIPLY", zone("lid", 0.003, 0.016), 0.25), color, (0.720, 0.330, 0.295, 1.0))
        # Light and shade the face has of its own, besides what the light gives it: a little shadow in the hollow under
        # the cheekbone and a little light under each eye, as both paintings model the face.
        color = g.mix(g.math("MULTIPLY", zone("hollow", 0.004, 0.026), 0.22), color, (0.690, 0.410, 0.335, 1.0))
        color = g.mix(g.math("MULTIPLY", zone("under_eye", 0.003, 0.016), 0.20), color, (0.862, 0.582, 0.440, 1.0))

        # The eye make-up (``EYE_MAKEUP``), each mask laid over what is under it.
        for name, (strength, paint) in EYE_MAKEUP.items():
            color = g.mix(g.math("MULTIPLY", g.attribute(name), strength), color, (*paint, 1.0))
        crease = g.attribute("crease")

        # Dusky rose lips, deepest where they meet, as both paintings have them. Sampled halfway through each lip, the
        # painted ones are about four fifths as bright as the cheek in red and about half as bright in green and blue.
        lips = g.attribute("lips")
        lip_core = g.smoothstep(lips, 0.35, 0.95)
        lip_inner = zone("mouth", 0.004, 0.017)
        lip_color = g.mix(lip_inner, (0.440, 0.125, 0.110, 1.0), (0.360, 0.040, 0.052, 1.0))
        lip_color = g.mix(0.92, (0.490, 0.210, 0.165, 1.0), lip_color)
        color = g.mix(lip_core, color, lip_color)

    if not baking:
        occlusion = g.node("ShaderNodeAmbientOcclusion", {"Distance": FOLD_REACH * scale}, samples=8, only_local=True)
        color = _folded(g, g.out(occlusion, "AO"), color)

    # A little dewy, as the paintings show it, with highlights on the forehead, the bridge of the nose and the cheeks;
    # a little more so down the middle of the face, where the skin is oilier.
    roughness = g.math("ADD", 0.33, g.math("MULTIPLY", g.math("SUBTRACT", fine, 0.5), 0.16))
    if face:
        oily = g.math("MAXIMUM", zone("forehead", 0.010, 0.050), zone("nose", 0.006, 0.026))
        roughness = g.math("SUBTRACT", roughness, g.math("MULTIPLY", oily, 0.06))
        roughness = g.mix(lip_core, roughness, 0.16, kind="FLOAT")
    # Pores: a small pit at the centre of every cell of a Voronoi pattern about 0.4 mm across, over finer noise
    # (``micro``, which draws them for the baked skin).
    if baking:
        height = g.math("MULTIPLY", fine, micro.FINE_SHARE)
    else:
        pores = g.node("ShaderNodeTexVoronoi", feature="F1", distance="EUCLIDEAN")
        g.set(pores, "Vector", position)
        g.set(pores, "Scale", micro.PORE_CELLS_PER_METRE / scale)
        pits = g.smoothstep(g.out(pores, "Distance"), *micro.PIT)
        height = g.math("ADD", g.math("MULTIPLY", pits, micro.PORE_SHARE), g.math("MULTIPLY", fine, micro.FINE_SHARE))
    if not face:
        return Layers(color, roughness, g.bump(height, micro.BUMP_STRENGTH, micro.BUMP_DISTANCE * scale))
    lip_lines = g.noise(g.vector_math("MULTIPLY", position, (2600.0, 300.0, 240.0)), scale=1.0 / scale, detail=2.0)
    height = g.mix(lip_core, height, lip_lines, kind="FLOAT")
    normal = g.bump(height, g.mix(lip_core, micro.BUMP_STRENGTH, 0.22, kind="FLOAT"), micro.BUMP_DISTANCE * scale)
    # The fold of the double lid is a groove in the skin, not only a line of colour.
    normal = g.bump(g.math("SUBTRACT", 1.0, crease), 0.9, 0.0004 * scale, normal=normal)
    return Layers(color, roughness, normal)


def _scattering(g, layers, scale):
    """The skin's surface in the graph ``g``: its ``layers`` over light scattered beneath it, as skin scatters it, at
    ``scale`` times life size."""
    shader = g.principled(
        Base_Color=layers.color, Roughness=layers.roughness, IOR=1.40, Normal=layers.normal,
        Subsurface_Weight=1.0, Subsurface_Radius=(1.0, 0.30, 0.17), Subsurface_Scale=0.0036 * scale,
        Subsurface_Anisotropy=0.75,
    )
    shader.subsurface_method = "RANDOM_WALK_SKIN"
    return shader


def material(zones, scale=1.0, baking=False):
    """The head's skin shader. ``zones`` comes from ``anchors``; ``scale`` is the head's size relative to life size.

    In its bake mode (``baking``) the scalp's dark is laid into the colour and the roughness of the one surface, where
    the render mixes a second, dark surface over the skin, so that what is baked holds it."""
    g = Graph("Skin")
    layers = _layers(g, scale, zones, baking)
    if baking:
        under = g.smoothstep(g.attribute("scalp"), *SCALP)
        layers = Layers(g.mix(under, layers.color, UNDER_HAIR_COLOR),
                        g.mix(under, layers.roughness, UNDER_HAIR_ROUGHNESS, kind="FLOAT"), layers.normal)
        return g.surface(_scattering(g, layers, scale).outputs[0])
    shader = _scattering(g, layers, scale)
    under_hair = g.principled(Base_Color=UNDER_HAIR_COLOR, Roughness=UNDER_HAIR_ROUGHNESS)
    return g.surface(g.mix_shader(g.smoothstep(g.attribute("scalp"), *SCALP), shader.outputs[0], under_hair.outputs[0]))


def body_material(scale, baking=False):
    """The body's skin shader: the head's (``material``) without what belongs to the face, at the scale the head's skin
    is given, so that the two are one skin where they meet at the neck; ``baking`` as for the head's."""
    g = Graph("BodySkin")
    return g.surface(_scattering(g, _layers(g, scale, None, baking), scale).outputs[0])


def cavity_material(scale):
    """The folds' occlusion (FOLD_REACH), given as light for the bake: 1 where nothing of the skin is near, less in the
    folds. Whatever shades the baked skin darkens it by this as the render does (``textured_material``)."""
    g = Graph("Cavity")
    occlusion = g.node("ShaderNodeAmbientOcclusion", {"Distance": FOLD_REACH * scale}, samples=CAVITY_SAMPLES, only_local=True)
    return g.surface(g.emission(g.out(occlusion, "AO")))


def thickness_material(scale):
    """How thick the skin is (THICKNESS_REACH), given as light for the bake: 1 where it is thick, less where it is thin."""
    g = Graph("Thickness")
    inside = g.node("ShaderNodeAmbientOcclusion", {"Distance": THICKNESS_REACH * scale}, samples=THICKNESS_SAMPLES,
                    only_local=True, inside=True)
    return g.surface(g.emission(g.out(inside, "AO")))


def textured_material(name, maps, micro_normal, repeat, scale):
    """The skin's shader with its layers read from baked textures, as the runtime is to shade the figure, for the render
    that holds it against the procedural skin (``stages/s41_bake_parity.py``).

    ``maps`` holds the images of one texture set by the name of the map (``bake.MAPS``): the base colour, and the
    normal, and the roughness and the cavity where the set has them. The colour is darkened in the folds by the cavity as
    the shader darkens it by its occlusion (``_folded``); without a mask of roughness the skin has BODY_ROUGHNESS. The
    pores' tile ``micro_normal``, repeated ``repeat`` times across a unit of UV, is laid over the baked normal in tangent
    space (the whiteout blend: the slopes added, the heights multiplied). The light is scattered beneath as the shader
    scatters it."""
    g = Graph(name)
    uv = g.node("ShaderNodeUVMap", uv_map="UVMap").outputs["UV"]
    color = g.out(g.image(maps["base_color"], uv), "Color")
    if "cavity" in maps:
        color = _folded(g, g.out(g.image(maps["cavity"], uv), "Color"), color)
    roughness = g.out(g.image(maps["roughness"], uv), "Color") if "roughness" in maps else BODY_ROUGHNESS
    baked = g.unpacked(g.out(g.image(maps["normal"], uv), "Color"))
    tiled = g.unpacked(g.out(g.image(micro_normal, g.vector_math("SCALE", uv, scale=repeat), extension="REPEAT"), "Color"))
    baked_parts, tiled_parts = g.separate(baked), g.separate(tiled)
    blended = g.vector_math("NORMALIZE", g.combine(
        g.math("ADD", g.out(baked_parts, "X"), g.out(tiled_parts, "X")),
        g.math("ADD", g.out(baked_parts, "Y"), g.out(tiled_parts, "Y")),
        g.math("MULTIPLY", g.out(baked_parts, "Z"), g.out(tiled_parts, "Z"))))
    normal = g.node("ShaderNodeNormalMap", {"Color": g.packed(blended)}, space="TANGENT", uv_map="UVMap").outputs["Normal"]
    return g.surface(_scattering(g, Layers(color, roughness, normal), scale).outputs[0])


def worn(points, scale, baking, body):
    """The skin's materials by the slot of the faces that wear them (``skinatlas.slots``): the head's skin with its zones
    laid on the head base's ``points`` (``anchors``), the inside of the mouth and, if ``body``, the body's skin, each
    sized by the face, ``scale``, and in its bake mode if ``baking``. A skin wears them in the order of their slots, so
    that each face's material is its slot."""
    made = {skinatlas.SKIN: material(anchors(points), scale=scale, baking=baking), skinatlas.MOUTH: mouth_material()}
    if body:
        made[skinatlas.BODY] = body_material(scale, baking=baking)
    require(list(made) == list(range(len(made))), "The skin's slots are numbered from 0 in the order it wears them")
    return made


def mouth_material():
    """Inner mouth, gums and tongue: wet, dark pink."""
    g = Graph("MouthInterior")
    shader = g.principled(
        Base_Color=(0.42, 0.10, 0.09, 1.0), Roughness=0.22, IOR=1.36,
        Subsurface_Weight=1.0, Subsurface_Radius=(1.0, 0.25, 0.18), Subsurface_Scale=0.004,
        Coat_Weight=0.6, Coat_Roughness=0.08,
    )
    return g.surface(shader.outputs[0])


def teeth_material():
    g = Graph("Teeth")
    shader = g.principled(
        Base_Color=(0.78, 0.72, 0.62, 1.0), Roughness=0.16, IOR=1.55,
        Subsurface_Weight=0.8, Subsurface_Radius=(0.9, 0.7, 0.5), Subsurface_Scale=0.0016,
        Coat_Weight=0.5, Coat_Roughness=0.05,
    )
    return g.surface(shader.outputs[0])


def paint(obj, head_vertex, model, points, scalp):
    """Attach the per-vertex masks the skin shader reads to the skin object ``obj``: the lips, the eye make-up and the
    scalp. ``head_vertex`` is the head base's vertex each of ``obj``'s is, ``points`` the head base's vertices as posed
    and ``scalp`` the scalp region's weight at every one of them.

    A vertex of ``obj`` that is none of the head base's, -1 in ``head_vertex`` as the body's are on the figure's skin,
    gets 0 under every mask: no lips, no eye make-up and no scalp. That is what every mask is on the head's skin where it
    meets the body (``tests/test_makeup.py``), so the paint, too, runs on across the neck unbroken.
    """
    head_vertex = np.asarray(head_vertex)
    require(head_vertex.ndim == 1 and head_vertex.dtype.kind == "i"
            and bool(np.all((head_vertex >= -1) & (head_vertex < len(model.neutral)))),
            "The skin's vertices are the head base's, or -1 for none of them")
    on_head = head_vertex >= 0

    def carried(mask):
        """``mask``, one value for each of the head base's vertices, at each of the skin's: 0 where it is none of them."""
        values = np.zeros(len(head_vertex), dtype=np.float32)
        values[on_head] = mask[head_vertex[on_head]]
        return values

    float_attribute(obj.data, "lips", carried(makeup.lip_mask(model, points)))
    masks = makeup.lid_masks(model)
    # The shader reads a mask that is not painted as nothing, without a word.
    require(set(masks) == set(EYE_MAKEUP), f"The skin shader lays on the eye make-up {sorted(EYE_MAKEUP)}, not {sorted(masks)}")
    for name, mask in masks.items():
        float_attribute(obj.data, name, carried(mask))
    float_attribute(obj.data, "scalp", carried(makeup.scalp_mask(model, scalp)))
