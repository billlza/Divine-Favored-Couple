"""Compile the pose-independent hand and keratin look into packed USD Preview Surface inputs."""

from hand_surface import bake, keratin
from surface_image import relief, texture_set
from workshop import MAT, material


def skin(source, prefix):
    """Keep the established texture filenames on the hands of both characters."""
    colour, normals, roughness = bake(source, prefix)
    name = prefix + " skin"
    material(name, (.59, .39, .35), .652)
    bs = MAT[name].node_tree.nodes["Principled BSDF"]
    bs.inputs["Specular IOR Level"].default_value = .27
    labels = {"Albedo": prefix + "Palm", "Normal": prefix + "Creases", "Roughness": prefix + "PalmRoughness"}
    texture_set(MAT[name], labels, colour, roughness, normals, strength=.84)
    finish(prefix)


def finish(prefix):
    """Separate keratin, half moon, nail bed and free edge from the palm atlas."""
    name = prefix + " nail"
    material(name, (.67, .44, .416), .407)
    colour, roughness, height = keratin(prefix)
    labels = {"Albedo": prefix + "Nail", "Normal": prefix + "NailNormal", "Roughness": prefix + "NailRoughness"}
    texture_set(MAT[name], labels, colour, roughness, relief(height, repeat=False))
    MAT[name].node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = .17
