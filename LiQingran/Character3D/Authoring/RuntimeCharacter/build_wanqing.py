"""Build the game character, both performances and the shelter. Only write into a new staging directory.

Run in background Blender with --factory-startup --disable-autoexec --python-exit-code 1.
The installed rig supplies the rest pose, idle and upper-body movement. Only the walk's
root, legs and drape are re-authored. Other animation payloads are checked before binding.
"""

import argparse
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy

HERE = Path(__file__).resolve().parent
HERO = HERE.parent / "Hero"
ROOT = HERE.parents[3]
WORKSHOP = ROOT / "Docs/Art/Interface/RentalRoom/Blender"
RESOURCES = ROOT / "Sources/DivineFavoredCoupleApp/Resources/LiQingran3D"


def master(folder, maps, native):
    from lib import halt, scene
    from wanqing import (
        actor,
        drapery,
        fringe,
        knot,
        occlusion,
        source,
        studio,
        surfaces,
    )

    stage = scene.new_scene("Wanqing")
    inputs = source.Source.load()
    originals = scene.collection("Fitting")
    atlas = maps / "Atlas"
    fitting = inputs.dress(originals, atlas)
    surfaces.silk_maps(maps)
    surfaces.fibre_maps(maps, atlas)
    surfaces.eye_map(maps, inputs.sitter.eye_spec)
    surfaces.skin_maps(maps, inputs)
    fringe.comb_maps(maps)
    knot.maps(maps)
    drapery.rain_cloth(maps)
    halt.if_warned()
    collection, binding = actor.assemble(inputs, fitting, maps, RESOURCES)
    if originals.all_objects:
        raise ValueError("Fitting geometry was left in the game collection")
    bpy.data.collections.remove(originals)
    studio.motion(binding)
    occlusion.bake(collection, binding.rig)
    studio.cameras(stage.name)
    for license_file in (HERO / "sources/licenses/ICT-FaceKit-LICENSE.txt", RESOURCES / "LIQINGRAN_BODY_LICENSE.md"):
        notice = bpy.data.texts.new(license_file.name)
        notice.write(license_file.read_text(encoding="utf-8"))
        notice.use_fake_user = True
        shutil.copyfile(license_file, native / license_file.name)
    path = folder / "Qingran_Wanqing.blend"
    studio.save(path)
    actor.native(collection, binding, maps, RESOURCES, native, path)
    return path


def chapter(path, maps, rain, *, riverside):
    from actor import export_usdz
    from lib import halt
    from shape_normals import write_normals
    from wanqing.texture_storage import pack_portrait
    from wanqing import (
        clearance,
        cloth_light,
        eyelids,
        gestures,
        mouth_light,
        music,
        passage,
        performance,
        skin_shading,
        studio,
        weather,
    )
    from wanqing_layout import organize
    from workshop import MAT

    view = "Riverside" if riverside else "Shelter"
    name = "QingranFlute" if riverside else "Qingran"
    collection, rig = studio.reopen(path, view)
    MAT.clear()
    # Use the same interior occlusion before fitting either performance.
    # The closed embouchure also exposes a line of enamel in close-up.
    mouth_light.bake(collection)
    if riverside:
        music.playing(collection, rig)
        music.verify_phrase()
    else:
        performance.wardrobe(collection, rig, maps)
        performance.move(rig)
        gestures.verify_grip()
        clearance.verify()
        cloth_light.bake(bpy.context.scene)
        weather.bake(collection.objects["Qingran complexion"], rain, maps)
    eyelids.animate(bpy.context.scene)
    bpy.data.orphans_purge(do_recursive=True)
    halt.if_warned()
    # Keep the 4K face in both performances. The smaller normal and roughness
    # maps are already band-limited, and scenery retains its own export budget.
    # Pack once, before either writer sees the image. Both the reopened
    # chapter and the USD must retain identical encoded bytes.
    if bpy.ops.file.pack_all() != {"FINISHED"}:
        raise RuntimeError(f"Could not pack the textures for {name}")
    pack_portrait(bpy.data.images["Porcelain.png" if riverside else weather.CHILLED])
    export_usdz(name, True, output=rain, texture_limit=4096)
    shading = skin_shading.prepare(bpy.context.scene, passage.inspection_frames()) if riverside else None
    write_normals(rain / (name + ".usdz"), verify_shared=riverside, smooth_skin=shading, prepare_animation=eyelids.resample)
    if riverside:
        organize("Bamboo and hands", (o for o in bpy.context.scene.objects if collection not in o.users_collection),
                 parent=collection)
    else:
        weather.bind(rain)
        parts = (("Storm ", False), ("Rinse ", False), ("Flight ", False), ("Kneeling ", False),
                 ("Bed ", False), ("Upright ", True), ("Supper ", True),
                 ("HeldChopstick", False), ("Await ", True), ("Taking ", False))
        for prefix, visible in parts:
            organize(prefix.strip(), (o for o in bpy.context.scene.objects if o.name.startswith(prefix)),
                     parent=collection, visible=visible)
    studio.cameras(view)
    result = path.parent / f"Qingran_{view}.blend"
    studio.save(result)
    return result


def build(output):
    if not bpy.app.background:
        raise RuntimeError("Use a separate background Blender process")
    if output.is_symlink() or (output.exists() and (not output.is_dir() or any(output.iterdir()))):
        raise ValueError(f"A new, empty staging directory is required: {output}")
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(HERO), str(HERE), str(WORKSHOP), str(ROOT / "Scripts")]
    from lib import halt

    halt.on_warnings()
    from hut import hut
    from wanqing.actor_layers import install_layers
    from wanqing.portrait_library import share_surfaces
    from wanqing_bank import river
    from wanqing_handset import handheld
    from wanqing_store import build as wood_store
    from wanqing_threshold import threshold

    folder, native, rain = (output / key for key in ("blender", "native", "rain"))
    for directory in (folder, native, rain):
        directory.mkdir(parents=True)
    with TemporaryDirectory(prefix="loom-", dir=output) as temp:
        maps = Path(temp)
        path = master(folder, maps, native)
        shelter = chapter(path, maps, rain, riverside=False)
        player = chapter(path, maps, rain, riverside=True)
        hut(rain, actor_library=shelter)
        river(rain, player)
        handheld(rain)
        threshold(rain)
        wood_store(folder, rain)
    halt.if_warned()
    share_surfaces(folder, native)
    install_layers(rain)
    halt.if_warned()
    print(f"Wanqing build complete in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    build(args.output.absolute())
