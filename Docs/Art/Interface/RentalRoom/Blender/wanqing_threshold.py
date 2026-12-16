"""Build the dawn delivery and the opened keepsake for the same two game states."""

from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from wanqing_charm import charm
from wanqing_contacts import footprint, receiver, vignette
from wanqing_landing import landing
from wanqing_layout import camera_travel, organize
from wanqing_parcel import ORIGIN, PAPER_PLANE, opened_wrapper, stationery, wrapped
from wanqing_reach import LAST, approach
from workshop import camera, empty, light, palette, start

LETTER = "Dawn delivery"
SACHET = "Unwrapped gift"
BOX = "Arrival"
GIFT = "Keepsake and paper"


def entry():
    start()
    palette()
    landing()
    stationery()
    sealed = wrapped()
    opened = empty("Opened", ORIGIN)
    opened_wrapper(opened)
    pouch = charm(opened)
    approach(opened)
    with TemporaryDirectory(prefix="threshold-") as folder:
        vignette(Path(folder))
    footprint(sealed, (0, 0, .00027), (.144, .112), .033)
    receiver(opened, (0, 0, .00021), (.165, .133))
    receiver(pouch, (0, -.009, PAPER_PLANE + .000047), (.069, .073))
    door = camera("Door", (.144, -.317, .294), (.01, .238, .068), 41)
    camera("Charm", (.062, .026, .218), (.018, .203, .017), 44)
    light("Daybreak", (-.421, .982, 1.492), (.06, .215, .011), 27, (.613, .744, 1), 1.24)
    light("Warm hallway", (.475, -.471, .73), (.03, .195, .025), 7.7, (1, .723, .435), .621)
    return door


def threshold(output):
    from actor import export_usdz
    from wanqing import studio

    door = entry()
    stage = bpy.context.scene
    stage.render.fps = 24
    stage.frame_start, stage.frame_end = 1, LAST
    stage.frame_set(1)
    stage.camera = door
    camera_travel(stage)
    export_usdz("Landing", True, output=output)
    stage.name = LETTER
    stage.world = bpy.data.worlds.new("First light")
    stage.world.color = (.047, .058, .076)
    stage.render.engine = "CYCLES"
    stage.cycles.samples = 64
    stage.cycles.transparent_max_bounces = 64
    stage.cycles.use_denoising = True
    stage.render.resolution_x, stage.render.resolution_y = 1600, 960
    stage.render.resolution_percentage = 100
    stage.view_settings.view_transform = "AgX"
    stage.view_settings.look = "AgX - Medium High Contrast"
    for label, key in ((BOX, "Wrapped"), (GIFT, "Opened"), ("Damp terrazzo", "Terrazzo landing"),
                       ("Staircase", "Stair to landing"), ("Green door", "OpenDoor")):
        parent = stage.objects[key]
        organize(label, [parent, *parent.children_recursive])
    other = stage.copy()
    other.name = SACHET
    other.use_fake_user = True
    other.camera = stage.objects["Charm"]
    stage.view_layers[0].layer_collection.children[GIFT].exclude = True
    other.view_layers[0].layer_collection.children[BOX].exclude = True
    for item in stage.objects:
        if item.name.startswith("Contact falloff"):
            item.hide_render = item.hide_viewport = True
    studio.save(output.parent / "blender/Threshold.blend")
