"""Tileable, measured finishes for the food, bedding, shutters and the hearth."""

import math

import bpy
import numpy as np
import wanqing_pottery
from surface_image import coat, relief
from wanqing_fibre import GRAIN_METRES
from workshop import MAT


def field(rng, scale, size):
    """Smooth periodic value noise at integer spatial frequency."""
    data = rng.uniform(-1., 1., (scale, scale))
    pos = (np.arange(size) + .5) * (scale / size)
    lo = np.floor(pos).astype(int)
    hi = (lo + 1) % scale
    f = pos - lo
    f = f * f * (3 - 2 * f)
    rows = data[:, lo] + f * (data[:, hi] - data[:, lo])
    return rows[lo] + f[:, None] * (rows[hi] - rows[lo])


def bake_material(folder, name, color, height, metres):
    """Base colour is encoded sRGB. Normal data always stays linear."""
    bake_set(folder, {name: color}, height, metres)


def bake_set(folder, colours, height, metres):
    """Materials cut from one surface retain their dyes and share a single relief image."""
    def image(name, kind, pixels):
        filename = f"Wanqing_{name}_{kind}.png".replace(" ", "_")
        if pixels.shape != (*height.shape, 3) or not np.isfinite(pixels).all() or pixels.min() < 0 or pixels.max() > 1:
            raise ValueError(f"Invalid {kind} for {name}")
        data = bpy.data.images.new(filename, height.shape[1], height.shape[0], alpha=False, is_data=kind == "Normal")
        rgba = np.ones((*height.shape, 4), dtype=np.float32)
        rgba[:, :, :3] = pixels
        data.pixels.foreach_set(rgba.ravel())
        data.filepath_raw = str(folder / filename)
        data.file_format = "PNG"
        data.save()
        data.pack()
        return data

    normal = image(next(iter(colours)), "Normal", relief(2 * height))
    for name, color in colours.items():
        material = MAT[name]
        material["uv_meters"] = metres
        tree = material.node_tree
        shader = tree.nodes["Principled BSDF"]
        for kind, data in (("Base Color", image(name, "Base Color", color)), ("Normal", normal)):
            node = tree.nodes.new("ShaderNodeTexImage")
            node.image = data
            node.location = (-720, 320 if kind == "Base Color" else -40)
            source = node.outputs["Color"]
            if kind == "Normal":
                convert = tree.nodes.new("ShaderNodeNormalMap")
                convert.location = (-386, -40)
                tree.links.new(source, convert.inputs["Color"])
                source = convert.outputs["Normal"]
            tree.links.new(source, shader.inputs[kind])


def reflectance(name, colour):
    if not np.isfinite(colour).all() or colour.min() < 0 or colour.max() > 1:
        raise ValueError(f"Reflectance outside display gamut for {name}")
    return np.where(colour < .0031308, colour * 12.92, 1.055 * colour ** (1 / 2.4) - .055)


def tinted(folder, names, dye, height, metres):
    """Bake shared fabric or fibre relief with independent pigments in linear light."""
    colours = {}
    for name in names:
        base = np.array(MAT[name].diffuse_color[:3])
        colours[name] = reflectance(name, np.minimum(1., base * dye[:, :, None]))
    bake_set(folder, colours, height, metres)


def finishes(folder):
    size = 512
    rng = np.random.default_rng(3728)
    fine = field(rng, 129, size)
    mottling = .36 * field(rng, 7, size) + .32 * field(rng, 18, size) + .22 * field(rng, 47, size) + .10 * fine
    blisters = np.maximum(fine - .21, 0) ** 1.4
    roasted = np.clip(.60 + 1.47 * mottling + .21 * fine, .0, 1.)
    for name, dark, light, dry in (
        ("Glazed amber", (.066, .009, .002), (.46, .114, .016), .337),
        ("Roast chestnut", (.042, .005, .001), (.37, .08, .01), .349),
        ("Braised skin", (.172, .041, .005), (.714, .329, .078), .386),
    ):
        color = np.array(dark) + (np.array(light) - dark) * roasted[:, :, None]
        colour = reflectance(name, color * (.69, .59, .63))
        rough = dry + .082 * blisters - .124 * roasted + .037 * fine
        coat(MAT[name], colour, rough, height=.41 * blisters + .17 * mottling + .052 * fine)
    v, u = np.mgrid[0:1:size * 1j, 0:1:size * 1j]
    silk = ("Unbleached silk", "Willow silk", "Quilt trim", "Blanket indigo")
    pigment, relief, roughness = wanqing_pottery.kiln()
    coat(MAT["Celadon"], pigment, roughness, height=relief, repeat=False)
    dye = 1 + .084 * fine + .116 * mottling - .165 * blisters - .18 * np.cos(12 * np.pi * v) ** 34
    tinted(folder, ("Lattice wash", "Lantern paper"), dye, .07 * fine, .174)
    thread = np.sin(184 * np.pi * u) * np.cos(188 * np.pi * v)
    ornament = np.cos(8 * np.pi * u) * np.sin(8 * np.pi * v)
    pattern = np.exp(-np.square(13 * (ornament - .31))) + np.exp(-np.square(13 * (ornament + .31)))
    dye = 1 + .117 * thread + .28 * pattern + .18 * mottling
    tinted(folder, silk, dye, .083 * thread + .11 * pattern, .174)
    # Round nodes interrupt the parallel fibrils and catch the damp sheen in the broken hut.
    fibre = np.sin(292 * math.pi * v + 9 * mottling + .73 * np.sin(7 * math.tau * u))
    node = np.exp(-np.square(12 * np.sin(math.pi * u + .17 * mottling)))
    dye = .93 + .24 * mottling + .076 * fibre + .048 * fine - .28 * node
    tinted(folder, ("Rush fibre", "Waterlogged reed", "Cedar joinery"), dye, .092 * fibre - .19 * node, GRAIN_METRES)
    for name in ("Wet clay", "Torn earthen edge", "Fired clay", "Blackened iron"):
        base = np.array(MAT[name].diffuse_color[:3])
        pores = .27 * fine + .47 * mottling + .31 * field(rng, 29, size)
        colour = reflectance(name, base * (1.02 + .7 * pores)[:, :, None])
        bake_material(folder, name, colour, .29 * pores, .188)
