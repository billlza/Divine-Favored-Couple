"""Build the two states of Wanqing and the shared forest in a staging directory.

Blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python Docs/Art/Interface/RentalRoom/Blender/hut.py -- --output <new-directory>
"""
import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector


def furnished():
    from wanqing_eaves import bar, porch
    from wanqing_shelter import BED, BED_LEVEL, bed, stonework, stove, timbers
    from wanqing_table import lamp, lay, seal
    from wanqing_textiles import folded_clothes
    from workshop import empty

    root = empty("Mended")
    timbers(root, False)
    stonework(root)
    porch(root)
    bar(root)
    bed(root)
    stove(root)
    lay(root)
    lamp(root, -.527, .874, 1.577)
    lamp(root, 1.612, .771, 1.726)
    seal(root, "WindowSeal", (-.619, 1.391, 1.42), (.016, .076, .005))
    seal(root, "DoorSeal", (1.973, -.382, 1.622), (0, .057, -1.571))
    seal(root, "RafterSeal", (.41, 1.381, 2.426), (.177, -.087, 0))
    # The new clothes are still folded and untouched when she first sees the change.
    folded_clothes(root, (BED[0] + .371, BED[1] - .309, BED_LEVEL))
    return root


def marks():
    from wanqing_eaves import stations
    from wanqing_layout import (
        ACTOR_MARK,
        BED_HIDE,
        BED_PIVOT,
        BED_ROTATION,
        INCLINE,
        SEAT,
        SITTING_DROP,
    )
    from wanqing_shelter import BED, MAT_LEVEL
    from workshop import camera, empty, light

    mark = empty("MatMark")
    mark.rotation_euler = (INCLINE, 0, -.46)
    anchor = Vector((BED[0] - .08, BED[1] + .10, MAT_LEVEL))
    mark.location = anchor - mark.rotation_euler.to_matrix() @ Vector((0, 0, SEAT))
    hidden = empty("BedMark")
    hidden.rotation_euler = BED_ROTATION
    hidden.location = Vector(BED_HIDE) - hidden.rotation_euler.to_matrix() @ Vector(BED_PIVOT)
    empty("ActorMark", ACTOR_MARK)
    camera("Leak", (-.177, -1.117, .932), (.294, .929, .483), 34)
    camera("Renewal", (.499, -.344, .245), (.393, .965, .293), 33)

    def seated(name, eye, target, lens):
        shift = Vector((0, 0, SITTING_DROP))
        return camera(name, Vector(eye) - shift, Vector(target) - shift, lens)

    portrait = seated("Meal", (.441, -1.796, 1.649), (.039, .013, 1.239), 40)
    seated("Reply", (-.273, -.943, 1.558), (.061, .137, 1.484), 47)
    seated("Fingers", (-.449, -.837, 1.364), (-.026, -.154, 1.064), 45)
    stations()
    camera("Wolves", (2.78, -2.37, 1.115), (3.93, 2.24, .751), 38)
    camera("Rinse", (3.551, -1.271, 1.095), (2.706, .763, .736), 36)
    camera("Shelter", (.695, -1.867, 1.046), (1.728, -.29, .916), 24)
    light("Cold window", (-.56, 1.163, 1.959), (.04, .18, 1.3), 89, (.52, .72, 1), 1.02)
    light("Fire bounce", (-1, -.43, 1.20), (.06, .16, 1.38), 51, (1, .55, .25), .73)
    light("Clouds", (.65, -1.22, 2.06), (0, .19, 1.43), 106, (.89, .82, .70), 1.42)
    return portrait


def hut(output, *, actor_library=None):
    from actor import export_usdz
    from bank_surfaces import assign_scan
    from blender_packing import index_textures
    from shape_normals import write_normals
    from surface_image import pack_roughness
    from wanqing_contacts import contacts
    from wanqing_glaze import finishes as glaze
    from wanqing_layout import camera_travel, on_set, organize
    from wanqing_shelter import damaged, finishes
    from wanqing_woods import build as woodland
    from workshop import metric_uv, palette, start

    output.mkdir(parents=True, exist_ok=True)
    start()
    palette()
    finishes()
    with TemporaryDirectory() as folder:
        for name, scan, metres, height in (("Granite", "granite_wall", 2.38, .029), ("Timber", "rough_wood", .89, .0046),
                                           ("Rain soil", "brown_mud_leaves_01", 1.63, .021), ("Bark", "chinese_cedar_bark", 1.20, .015)):
            assign_scan([name], scan, metres, height, output=folder)
        broken = damaged()
        mended = furnished()
        glaze(Path(folder))
        woodland(mended)
        contacts(Path(folder), broken, mended)
        stage = bpy.context.scene
        stage.camera = marks()
        camera_travel(stage)
        for obj in stage.objects:
            if obj.type == "MESH" and obj.data.materials and not obj.data.uv_layers:
                metric_uv(obj)
        stage.world = bpy.data.worlds.new("Rain clouds")
        stage.world.color = (.084, .129, .175)
        stage.render.engine = "CYCLES"
        stage.cycles.samples = 48
        stage.cycles.transparent_max_bounces = 64
        stage.cycles.use_denoising = True
        stage.render.resolution_x = 1600
        stage.render.resolution_y = 960
        stage.render.resolution_percentage = 100
        stage.view_settings.view_transform = "AgX"
        stage.view_settings.exposure = -1.13
        bpy.data.orphans_purge(do_recursive=True)
        if bpy.ops.file.pack_all() != {"FINISHED"}:
            raise RuntimeError("Failed to pack the shelter textures")
        pack_roughness()
        export_usdz("Hut", output=output)
        write_normals(output / "Hut.usdz", domain="forest_normals")
        index_textures("Wanqing")
    # Native Cycles supplies these contacts by path tracing.
    for obj in stage.objects:
        if obj.name.startswith("Contact falloff"):
            obj.hide_render = obj.hide_viewport = True
    # One Outliner switch per state. Keep the two sets editable at precisely the same origin.
    organize("Rain and broken walls", [broken, *broken.children_recursive], visible=False)
    organize("Room after repairs", [mended, *mended.children_recursive])
    answer = stage.objects["MealConsent"]
    organize("Consent after the question", [answer, *answer.children_recursive], visible=False)
    folder = output if actor_library is None else actor_library.parent
    if actor_library is not None:
        on_set(actor_library)
        stage.render.fps = 24
        stage.frame_end = 97
        stage.frame_set(1)
    result = bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Wanqing.blend"), compress=True, relative_remap=False)
    if result != {"FINISHED"}:
        raise RuntimeError(f"Blender failed to save Wanqing: {result}")


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[4] / "Scripts")]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    hut(parser.parse_args(sys.argv[sys.argv.index("--") + 1:]).output.resolve())
