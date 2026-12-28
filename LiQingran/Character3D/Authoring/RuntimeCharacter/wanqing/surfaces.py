"""Compile the loom, eye optics and strand atlas into shared Blender / USD / Metal materials."""

import bpy
import numpy as np
from lib import bake, scene, skin, skinatlas, texture
from lib.paths import require

from . import dermis, iris, sable, tassels
from .complexion import half_resolution_mask, pore_normals
from .loom import FABRICS, gauze, linen, slope, smooth, yardage


def data_pixels(image):
    """Read a packed or on-disk numerical image with V=1 at row zero."""
    width, height = image.size
    require(width > 0 and height > 0 and image.colorspace_settings.is_data, f"Invalid data map {image.name}")
    rgba = np.empty((height, width, 4), dtype=np.float32)
    image.pixels.foreach_get(rgba.ravel())
    return rgba[::-1]


def read_data(path):
    """Read a numerical bake with Blender's PNG decoder, with v=1 at row zero."""
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        image.colorspace_settings.name = "Non-Color"
        return data_pixels(image)
    finally:
        bpy.data.images.remove(image)


def write_data(path, channels):
    """Write already-encoded channels. The fourth component is independent of the first three."""
    values = np.asarray(channels, dtype=np.float32)
    require(np.isfinite(values).all() and values.min() >= 0 and values.max() <= 1, f"Invalid map range in {path.name}")
    height, width, count = values.shape
    require(count in (3, 4), "The material format takes RGB or RGBA")
    pixels = np.ones((height, width, 4), dtype=np.float32)
    pixels[:, :, :count] = values[::-1]
    image = bpy.data.images.new(path.name, width, height, alpha=count == 4, is_data=True)
    try:
        image.alpha_mode = "CHANNEL_PACKED"
        image.pixels.foreach_set(pixels.ravel())
        image.file_format = "PNG"
        image.save(filepath=str(path))
    finally:
        bpy.data.images.remove(image)
    require(path.is_file(), f"Blender did not write {path}")


def surface_maps(folder, name, normal, roughness, *, skin=False):
    """Metal reads slope in RG and roughness in B. USD needs a full normal and a scalar.

    Keep the scalar out of the normal texture. Blender's USD writer also applies the
    normal decode (scale 2 and bias -1) to that texture's alpha channel.
    """
    packed = (normal + 1) * .5
    write_data(folder / f"{name}Normal.png", packed)
    channels = packed.copy()
    if skin:
        # Both outputs start at the same 8-bit samples seen by Metal.
        roughness = texture.quantized(roughness).astype(np.float32) / 255.
    channels[:, :, 2] = roughness
    write_data(folder / f"{name}Detail.png", channels)
    if np.ndim(roughness):
        require(roughness.shape == normal.shape[:2], f"Wrong roughness domain for {name}")
        # Match the broader reflection used by the native skin shader at the air boundary.
        field = dermis.exposed_roughness(roughness) if skin else roughness
        (folder / f"{name}Roughness.png").write_bytes(texture.png(texture.quantized(field)))


def travel_maps(folder):
    colour, height, roughness = linen()
    write_data(folder / "PlainLinen.png", texture.srgb(colour))
    surface_maps(folder, "PlainLinen", slope(height), roughness)


def silk_maps(folder):
    for name in FABRICS:
        color, height, roughness = yardage(name)
        pigment = texture.srgb(color)
        if name == "River":
            pigment = np.dstack((pigment, gauze(len(color))))
        write_data(folder / f"{name}.png", pigment)
        surface_maps(folder, name, slope(height), roughness)


def fibre_maps(folder, atlas):
    def channel(name):
        return read_data(atlas / f"{name}.png")[:, :, 0]

    root_tip, number, depth = (channel(key) for key in ("root_tip", "number", "depth"))
    # Keep the dark roots cool. The free tips transmit warmer daylight,
    # but the undercoat remains visible where the loose lengths overlap.
    roots = np.array([.0056, .0056, .0074], dtype=np.float32)
    ends = np.array([.0156, .0139, .0179], dtype=np.float32)
    cut = smooth(.056, .935, root_tip)
    grain = np.sin(9.21 * number + 4.71 * root_tip) * np.cos(18.3 * number - 4.6 * root_tip)
    pigment = roots + (ends - roots) * cut[:, :, None]
    mass = (.488 + .916 * number + .184 * grain) * (1. - .5 * depth)
    rgba = np.empty((*depth.shape, 4), dtype=np.float32)
    rgba[:, :, :3] = texture.srgb(pigment * mass[:, :, None])
    # Fine filaments fan away from the wider locks as they turn.
    coverage = channel("coverage") * smooth(.024, .123, root_tip)
    rgba[:, :, 3] = coverage * (1. - .376 * smooth(.722, .993, root_tip))
    write_data(folder / "InkStrands.png", rgba)
    normal = slope((1. - depth) * .484 + .122 * number + .064 * grain)
    roughness = .373 + .147 * depth + .049 * root_tip + .052 * grain
    surface_maps(folder, "InkStrands", normal, roughness + .182 * smooth(.187, .017, root_tip))


def complexion(maps, cavity, detail):
    """Bake the same ten-millimetre cavity response into the colour used by all three renderers."""
    rgb = read_data(maps["head_base_color.png"])[:, :, :3]
    require(rgb.shape[:2] == tuple(2 * n for n in cavity.shape), "Unexpected head/cavity sample ratio")
    for row in range(0, len(rgb), 128):
        strip = rgb[row:row + 128]
        field = half_resolution_mask(cavity, row, row + len(strip))
        amount = skin.FOLD_SHARE * smooth(*skin.FOLD, field)
        tint = np.stack([half_resolution_mask(layer, row, row + len(strip))
                         for layer in np.moveaxis(detail[:, :, :3], -1, 0)], axis=-1)
        linear = dermis.tint(texture.linear(strip), tint)
        strip[:] = texture.srgb(linear + amount[:, :, None] * (skin.FOLD_COLOR[:3] - linear))
    return rgb


def skin_maps(folder, source):
    maps = source.maps
    description = bake.read_description(maps[bake.FILES["document"]])
    micro = read_data(maps[bake.FILES["micro"]])[:, :, :3]
    masks = np.stack([read_data(maps[f"head_{name}.png"])[:, :, 0]
                      for name in ("thickness", "curvature", "cavity")], axis=2)
    for label, region in (("Porcelain", "head"), ("Nape", "body")):
        repeats = description["sets"][region]["micro_normal_repeat"]
        normal = pore_normals(read_data(maps[region + "_normal.png"])[:, :, :3], micro, repeats)
        tile = skinatlas.HEAD_SET if region == "head" else skinatlas.BODY_SET
        field = (read_data(maps["head_roughness.png"])[:, :, 0] if region == "head"
                 else np.full(normal.shape[:2], .43, dtype=np.float32))
        detail, film = dermis.atlas(source, tile, field)
        normal = dermis.emboss(normal, detail[:, :, 4])
        roughness = np.clip(field + detail[:, :, 3], 0., 1.)
        if region == "head":
            # Independent data channels. Opaque alpha denotes dry tissue,
            # including all of the original three-channel portraits.
            write_data(folder / "SkinResponse.png", np.dstack((masks, 1. - film)))
            colour = complexion(maps, masks[:, :, 2], detail)
        else:
            colour = read_data(maps["body_base_color.png"])[:, :, :3]
            covered = np.any(detail[:, :, :3] != 0, axis=-1)
            colour[covered] = texture.srgb(dermis.tint(texture.linear(colour[covered]), detail[covered, :3]))
        write_data(folder / (label + ".png"), colour)
        surface_maps(folder, label, normal, roughness, skin=True)


def eye_map(folder, spec):
    """A 32 mm square projected on the convex eye. Reflections belong to the lens, never the iris."""
    colour = iris.globe(spec.iris_diameter * iris.MAGNIFICATION, spec.pupil_diameter * iris.MAGNIFICATION * iris.PUPIL_IN_SHADE)
    write_data(folder / "TeaIris.png", texture.srgb(colour))


FILAMENTS = {
    "Guard": (.018, .014, .016),
    "Brow": (.051, .034, .024),
    "Lash": (.009, .005, .006),
}


class Palette:
    """Materials have an explicit base-colour role, independent of Blender's node iteration order."""

    def __init__(self, folder):
        self.folder = folder
        self.materials = {}

    def solid(self, name, colour, surface="cloth", roughness=.57, metal=0.0):
        require(name not in self.materials, f"Duplicate material {name}")
        material = scene.principled(name, colour, roughness, Metallic=metal)
        material["surface"] = surface
        material.diffuse_color = (*colour, 1)
        self.materials[name] = material
        return material

    def mapped(self, name, atlas, surface="cloth", roughness=.55, *, detail=True, cutout=False, metal=0.):
        material = self.solid(name, (1, 1, 1), surface, roughness, metal)
        tree = material.node_tree
        shader = tree.nodes["Principled BSDF"]

        def file_node(filename, data, location):
            image = bpy.data.images.load(str(self.folder / filename), check_existing=True)
            require(image.name == filename and min(image.size) > 0, f"Failed to load unique image {filename}")
            image.colorspace_settings.name = "Non-Color" if data else "sRGB"
            node = tree.nodes.new("ShaderNodeTexImage")
            node.image = image
            node.location = location
            return node

        base = file_node(atlas + ".png", False, (-820, 450))
        material["albedoMap"] = base.image.name
        tree.links.new(base.outputs["Color"], shader.inputs["Base Color"])
        if cutout:
            tree.links.new(base.outputs["Alpha"], shader.inputs["Alpha"])
        if detail:
            material["detailMap"] = atlas + "Detail.png"
            normal = file_node(atlas + "Normal.png", True, (-820, 80))
            convert = tree.nodes.new("ShaderNodeNormalMap")
            convert.location = (-410, 80)
            convert.inputs["Strength"].default_value = .76
            tree.links.new(normal.outputs["Color"], convert.inputs["Color"])
            tree.links.new(convert.outputs["Normal"], shader.inputs["Normal"])
            field = file_node(atlas + "Roughness.png", True, (-820, -276))
            tree.links.new(field.outputs["Color"], shader.inputs["Roughness"])
        return material

    def brow_strokes(self, pigment, alpha, relief, roughness):
        """Two independently fitted brows share one atlas. The raised hairs retain their width lookup."""
        dye = np.asarray(FILAMENTS["Brow"])
        rgba = np.dstack((texture.srgb(pigment[..., None] * dye), alpha))
        write_data(self.folder / (sable.ATLAS + ".png"), rgba)
        surface_maps(self.folder, sable.ATLAS, slope(relief), roughness)
        return self.mapped(sable.MATERIAL, sable.ATLAS, "hair", .71, cutout=True)

    def threads(self):
        """Keep the two silk profiles independent of cloth that changes for travel."""
        for label, (atlas, dye, roughness) in tassels.THREADS.items():
            colour, alpha = tassels.profile(dye)
            rgba = np.dstack((texture.srgb(colour), alpha))
            write_data(self.folder / (atlas + ".png"), rgba)
            material = self.mapped(label, atlas, "cloth", roughness, detail=False, cutout=True)
            material["fibreCoverage"] = True

    def make(self):
        for name, silk in FABRICS.items():
            material = self.mapped("Silk " + name, name, roughness=silk.sheen, cutout=name == "River")
            shader = material.node_tree.nodes["Principled BSDF"]
            shader.inputs["Sheen Weight"].default_value = .11
        face = self.mapped("Complexion", "Porcelain", "skin", .54)
        body = self.mapped("Complexion body", "Nape", "skin", .535)
        for layer in (face, body):
            shader = layer.node_tree.nodes["Principled BSDF"]
            shader.inputs["IOR"].default_value = 1.40
            shader.inputs["Subsurface Radius"].default_value = (1., .30, .17)
            shader.inputs["Subsurface Scale"].default_value = .0036
            shader.inputs["Subsurface Weight"].default_value = .43
            shader.inputs["Subsurface Anisotropy"].default_value = .75
            shader.subsurface_method = "RANDOM_WALK_SKIN"
        eye = self.mapped("Fitted eyes and tear film", "TeaIris", "eye", .18, detail=False)
        eye.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = .85
        self.mapped("Combed black hair", "InkStrands", "hair", .46, cutout=True)
        self.mapped("Coiled hair", "Coil", "hair", .44)
        self.mapped("Satin forelocks", "Forelock", "hair", .49, cutout=True)
        self.mapped("Tapered sidelocks", "Forelock", "hair", .49, cutout=True)
        for label, dye, roughness in (("Guard hairs", "Guard", .52), ("Soft sable brow", "Brow", .63), ("Lashes and roots", "Lash", .67)):
            material = self.mapped(label, dye, "hair", roughness, detail=False, cutout=True)
            material["fibreCoverage"] = True
        self.solid("Enamel", (.61, .545, .454), "lip", .37)
        self.solid("Oral mucosa", (.113, .022, .023), "lip", .48)
        self.solid("Burnished silver", (.68, .711, .747), "metal", .247, .89)
        self.solid("Glazed jade", (.025, .33, .326), "jade", .21, .07)
        self.threads()
        self.solid("Ink binding", FABRICS["Ink"].dye, "cloth", .535)
        self.solid("Corded rim", (.186, .325, .338), "cloth", .41)
        self.solid("Pearl couching", (.753, .714, .547), "metal", .39, .42)
        self.solid("Shoe sole", (.142, .122, .101))
        return self.materials
