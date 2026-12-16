"""The baked skin rendered against the procedural skin, from the same cameras, zone by zone (``lib/parity.py``).

    Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
        --python LiQingran/Character3D/Authoring/Hero/stages/s41_bake_parity.py -- --output .build/hero/s40_review/parity

The figure is built as the review builds it (``head.on_figure``), on its base mesh, unsmoothed, as its textures are
baked on it and as the runtime draws it, under the look-development stage's lights about her face (``studio.light``).
From each camera of SHOWN, four pictures are rendered: the procedural skin; the procedural skin again with another
seed, whose difference from the first is the renders' own noise (the baked skin is rendered with the first seed, so
that much of its noise is the procedural picture's own and falls away in their difference); the baked skin
(``skin.textured_material``), on the UVs of the s40_bake product, with its base colour, normal and pores' tile, and on
the head's set its roughness and cavity, the inside of the mouth in its own shader in both; and the zones of the skin
(``parity.zones``), every zone that is a skin's seen by some camera, and some zone by every camera. The head's
thickness and curvature are read with the rest, but no shader draws them, and the iris is not compared. The
differences, zone by zone, go into ``parity.json`` with the sha256 of each file of the s40_bake product they were made
from, and each camera's procedural and baked pictures side by side, with the baked skin's difference from the
procedural drawn as a grey (white at DRAWN_FULL units or more), into ``<view>_sheet.png``; both are written last, once
every check has passed. The pictures themselves are kept in KINDS, a folder each. What an earlier run left in
``--output`` is removed first, and a folder outside the build folder (``paths.BUILD``) is refused.
"""
import argparse
import atexit
import math
import os
import sys
import tempfile
from pathlib import Path

# Bytecode is neither written nor read. Blender's Python ignores PYTHONDONTWRITEBYTECODE and has no -B, and a cache
# beside the sources can outlive an edit made within the same second (journal, 2026-11-20, sixth round); under a cache
# prefix Python looks for bytecode only there, and this one stays empty and is removed at exit.
sys.dont_write_bytecode = True
sys.pycache_prefix = tempfile.mkdtemp(prefix="hero-no-bytecode-")
atexit.register(os.rmdir, sys.pycache_prefix)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import halt  # noqa: E402

# Every warning stops the stage, as it fails a test: Blender's Python takes -W neither from its command line nor from
# the environment. lib/halt.py says what is caught and what is not.
halt.on_warnings()
# What the stage prints reaches its log a line at a time, ahead of any error that follows it.
sys.stdout.reconfigure(line_buffering=True)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from lib import bake, document, figure, head, lighting, micro, parity, products, shading, skin, skinatlas  # noqa: E402
from lib import studio, subject, texture, views  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import BUILD, PARAMS, require  # noqa: E402

STYLE = PARAMS / "styles" / "h.json"        # the face chosen at the fifth gate, which the figure was made with
# The cameras, each with the size of its pictures in pixels, wide by high: the face from the front and three-quarter in
# the look-development stage's frame (``views.VIEWS``), and the head and shoulders from the front and the back, about
# the seam (``views.FIGURE``, as ``stages/s40_review.py`` renders them).
SHOWN = {"front": (views.VIEWS, (900, 1125)), "three_quarter": (views.VIEWS, (900, 1125)),
         "shoulders_front": (views.FIGURE, (1125, 900)), "shoulders_back": (views.FIGURE, (1125, 900))}
SAMPLES = 128
RESEEDED = 1                # the seed of the second procedural picture; the first has Cycles' own, 0
DRAWN_FULL = 10.0           # the difference drawn white on the sheets
# The pictures of each camera, each kind in a folder of its own: the procedural skin, again with another seed, the
# baked skin, and the zones.
KINDS = ("procedural", "reseeded", "baked", "zones")
# How far, as a share, the repeat of the pores' tile the bake's document gives may lie from the one worked out again
# from its mesh: the same sums in the same order give the same bits, and this allows only for their last few.
REPEAT_SHARE = 1e-9


def fingerprint(files):
    """The sha256 of each of the s40_bake product's ``files`` (as ``products.load`` verified them), by name."""
    return {name: products.sha256(path) for name, path in sorted(files.items())}


def baked_textures(files, description, scale):
    """The images the baked skin is drawn with, from the s40_bake product's ``files`` (as ``products.load`` verified
    them), as ``description`` (its bake.json) lists them: the pores' tile, and each set's maps by name, by the set's
    name. A document that lists other maps than ``bake.MAPS``, or another tile than ``bake.micro_entry`` gives a head
    ``scale`` times life size, is refused."""
    require(description["micro_normal"] == bake.micro_entry(scale),
            f"The bake's document lists the pores' tile {description['micro_normal']}, not {bake.micro_entry(scale)}")
    maps = {}
    for texture_set, name in enumerate(skinatlas.SET_NAMES):
        given = description["sets"][name]["maps"]
        expected = {map_.name: {"file": bake.file_name(texture_set, map_.name), "size": map_.sizes[texture_set], "space": map_.space}
                    for map_ in bake.MAPS if texture_set in map_.sizes}
        require(given == expected, f"The bake's document lists for the {name} set {given}, not {expected}")
        maps[name] = {map_name: loaded(files, entry) for map_name, entry in given.items()}
    return loaded(files, description["micro_normal"]), maps


def loaded(files, entry):
    """The image of the bake's document ``entry`` (a file, its size and its colour space), from the product's verified
    ``files`` alone, read by Blender now, to find its size. A name the product does not hold, and an image of another
    size than the entry's, or that Blender cannot read, are refused, whatever the document says. Cycles reads the file
    again when it renders it, minutes later; ``main`` finds then that the product is still the one verified."""
    require(entry["file"] in files, f"The s40_bake product holds no file {entry['file']!r}")
    image = bpy.data.images.load(str(files[entry["file"]]))
    # Set before the pixels are read: a change of colour space has Blender read them again.
    image.colorspace_settings.name = entry["space"]
    # Asked its size, Blender reads its pixels.
    require(tuple(image.size) == (entry["size"], entry["size"]) and image.has_data,
            f"{entry['file']} is {tuple(image.size)} pixels, not {entry['size']} square")
    return image


def repeats(description, mesh, scale):
    """How often the pores' tile repeats across each set's textures, by the set's name, as ``description`` (the bake's
    document) gives it: refused unless it is what the set's density, worked out again from the bake's ``mesh`` at the
    size of the set's normal map (``skinatlas.density``), gives the tile of a head ``scale`` times life size
    (``bake.repeat``), within REPEAT_SHARE."""
    found = {}
    for texture_set, name in enumerate(skinatlas.SET_NAMES):
        size = bake.normal_size(texture_set)
        density = skinatlas.density(mesh.points, mesh.corners, mesh.starts, mesh.uv, mesh.texture_set == texture_set, size)
        expected = bake.repeat(size, density, micro.span(scale))
        given = description["sets"][name]["micro_normal_repeat"]
        require(isinstance(given, float) and math.isclose(given, expected, rel_tol=REPEAT_SHARE),
                f"The bake's document repeats the pores' tile {given!r} times across the {name} set, not {expected}")
        found[name] = given
    return found


def baked_skin(obj, textures, repeat, mesh, scale):
    """Shades the figure's skin ``obj`` with its baked ``textures`` (``baked_textures``): the bake's UVs, and each face
    of the skin the textured skin of its set, its pores' tile repeated across it ``repeat[name]`` times (``repeats``);
    the inside of the mouth keeps the shader it wore."""
    require(len(mesh.uv) == len(obj.data.loops) and len(mesh.texture_set) == len(obj.data.polygons), "The bake's mesh is not the figure's")
    tile, maps = textures
    mouth = obj.data.materials[skinatlas.MOUTH]
    obj.data.uv_layers["UVMap"].uv.foreach_set("vector", mesh.uv.astype(np.float32).ravel())
    obj.data.materials.clear()
    for name in skinatlas.SET_NAMES:
        obj.data.materials.append(skin.textured_material(f"Baked_{name}", maps[name], tile, repeat[name], scale))
    obj.data.materials.append(mouth)
    # Clearing the materials sets every face's to the first, so each face is given its set's, or the mouth's.
    worn = np.where(mesh.slot == skinatlas.MOUTH, len(skinatlas.SET_NAMES), mesh.texture_set)
    obj.data.polygons.foreach_set("material_index", worn.astype(np.int32))


def zoned(scene, parts, zone):
    """Makes the scene the picture of the zones: each face of the skin gives its zone's code as light (``parity.code``),
    everything else and the sky none, and each pixel is one sample, unfiltered, undithered and unaltered by the view
    transform, so that its level is its zone's exactly."""
    obj = parts["Skin"][0]
    attribute = obj.data.attributes.new("zone", "FLOAT", "FACE")
    attribute.data.foreach_set("value", parity.code(zone).astype(np.float32))
    coded = shading.Graph("Zones")
    coded.surface(coded.emission(coded.attribute("zone")))
    dark = shading.Graph("Unzoned")
    dark.surface(dark.emission((0.0, 0.0, 0.0, 1.0)))
    for name, (other, _) in parts.items():
        other.data.materials.clear()
        other.data.materials.append(coded.material if name == "Skin" else dark.material)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.use_adaptive_sampling = 1, False, False
    scene.cycles.filter_width = 0.01
    scene.render.dither_intensity = 0.0
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"


def rgb(path):
    """The red, green and blue of the eight-bit picture at ``path``."""
    return texture.read(path.read_bytes())[..., :3]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=BUILD / "s40_review" / "parity")
    parser.add_argument("--key", choices=lighting.KEY_SIDES, default="right",
                        help="the subject's side the key light is on; both paintings are lit from her left")
    arguments = parser.parse_args(argv)
    # What an earlier run left in it is removed before the renders: only a folder of the build's is.
    require(arguments.output.resolve().is_relative_to(BUILD.resolve()), f"--output {arguments.output} lies outside {BUILD}")

    made, vertices, offsets = figure.read(products.load("s13_hero_figure")["figure.npz"])
    files = products.load("s40_bake")
    held = fingerprint(files)
    description = bake.read_description(files[bake.FILES["document"]])
    mesh = bake.read_mesh(files[bake.FILES["mesh"]])
    require(all(np.array_equal(getattr(mesh, name), getattr(made, name)) for name in ("points", "corners", "starts")),
            "The bake was made from another figure")
    sitter = subject.Subject.styled(subject.Base.load(), STYLE)
    repeat = repeats(description, mesh, sitter.sizes["face"])
    scene = stage.new_scene("BakeParity")
    # Every image of the product read now, a few seconds after it was verified (``loaded``).
    textures = baked_textures(files, description, sitter.sizes["face"])
    stage.use_cycles(scene, "METAL", samples=SAMPLES)
    geometry, lights = stage.collection("Figure"), stage.collection("Studio")
    studio.light(scene, lights, views.FOCUS * sitter.scale, arguments.key)
    cameras = stage.cameras(sitter.scale, lights, {name: table[name] for name, (table, _) in SHOWN.items()})
    # On the base mesh, as the textures are baked on it and the runtime draws it.
    parts = head.on_figure(made, vertices, offsets, sitter, geometry, bare=False, smoothed=False)
    obj = parts["Skin"][0]
    lips = np.empty(len(obj.data.vertices), dtype=np.float32)
    obj.data.attributes["lips"].data.foreach_get("value", lips)
    zone = parity.zones(made, lips, [parts[f"Eye_{side}"][0].location[:] for side in ("L", "R")], mesh.texture_set, mesh.slot)
    # A warning that Blender dropped while the scene was built stops the stage here, before the renders, not after them.
    halt.if_warned()
    arguments.output.mkdir(parents=True, exist_ok=True)
    # What an earlier run left - its report, its sheets and its pictures, of views since renamed or dropped among them -
    # is removed first, or it would be reviewed as this run's.
    (arguments.output / "parity.json").unlink(missing_ok=True)
    for stale in [*arguments.output.glob("*_sheet.png"), *(found for kind in KINDS for found in (arguments.output / kind).glob("*.png"))]:
        stale.unlink()

    def rendered(kind):
        for name, (_, size) in SHOWN.items():
            scene.render.resolution_x, scene.render.resolution_y = size
            stage.render(scene, cameras[name], arguments.output / kind / f"{name}.png")

    rendered("procedural")
    scene.cycles.seed = RESEEDED
    rendered("reseeded")
    scene.cycles.seed = 0
    baked_skin(obj, textures, repeat, mesh, sitter.sizes["face"])
    # Each warning Blender drops while a skin is shaded stops the stage before the pictures of it.
    halt.if_warned()
    rendered("baked")
    zoned(scene, parts, zone)
    halt.if_warned()
    rendered("zones")

    report, sheets = {}, {}
    for name in SHOWN:
        procedural, baked = (rgb(arguments.output / kind / f"{name}.png") for kind in ("procedural", "baked"))
        found = parity.decoded(rgb(arguments.output / "zones" / f"{name}.png"))
        against_bake = parity.difference(procedural, baked)
        against_noise = parity.difference(procedural, rgb(arguments.output / "reseeded" / f"{name}.png"))
        report[name] = {"baked": parity.statistics(against_bake, found), "reseeded": parity.statistics(against_noise, found)}
        require(report[name]["baked"], f"The camera {name} sees no zone of the skin")
        for zone_name, numbers in report[name]["baked"].items():
            noise = report[name]["reseeded"][zone_name]
            print("PARITY", name, zone_name, f"pixels {numbers['pixels']} baked mean {numbers['mean']:.2f} p95 {numbers['p95']:.2f}; "
                  f"reseeded mean {noise['mean']:.2f} p95 {noise['p95']:.2f}")
        drawn = np.repeat(texture.quantized(np.clip(against_bake / DRAWN_FULL, 0.0, 1.0))[..., None], 3, axis=2)
        sheets[name] = texture.png(np.concatenate([procedural, baked, drawn], axis=1))
    seen = set().union(*(report[name]["baked"] for name in SHOWN))
    require(seen == set(parity.NAMES), f"No camera sees the zones {sorted(set(parity.NAMES) - seen)}")
    # Cycles read each texture again from its file as it rendered the baked skin: the product must still be the one
    # verified as the stage began, or the pictures may mix two bakes.
    require(fingerprint(products.load("s40_bake")) == held,
            "The s40_bake product changed while its parity was rendered: run the stage again")
    halt.if_warned()
    for name, data in sheets.items():
        (arguments.output / f"{name}_sheet.png").write_bytes(data)
    document.write(arguments.output / "parity.json", {"s40_bake": held, "views": report})
    print("PARITY_WRITTEN", arguments.output)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    halt.if_warned()
