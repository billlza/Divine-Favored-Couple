"""The deep chasm and hanging waterfall of the Cangbo Mountains."""

from cangbo_distance import backdrop
from cangbo_layout import VIEWS
from cangbo_light import light
from cangbo_materials import materials
from cangbo_pines import cliff_canopy, ledge_groundcover, old_pine
from cangbo_rocks import cliff_outcrops, land_dressing, ledge, suspended_slabs, walls
from cangbo_water import waterfall
from landscape import group
from mountain_light import set_views, setup_scene


def build():
    scene = setup_scene("Cangyun • The suspended falls of Cangbo")
    rocks = group("Layered cliffs and near slabs")
    approach = group("Wet shelf and scattered shale")
    canopy = group("Old wind-shaped pine and cliff woods")
    floats = group("Three detached rock solids")
    cascade = group("Falling water held clear of the ravine")
    ranges = group("Distant mountain ranges")
    air = group("Storm light and chasm fog")
    m = materials()
    walls(rocks, m)
    ground = ledge(approach, m)
    cliff_outcrops(rocks, rocks.objects)
    land_dressing(ground, approach, m)
    bpy_walls = {obj.name: obj for obj in rocks.objects if obj.get("asset_role") == "cleft_wall"}
    old_pine(ground, canopy, m)
    cliff_canopy(canopy, bpy_walls, m)
    ledge_groundcover(canopy, bpy_walls["West wall with deep roots and clefts"], m["needles"])
    suspended_slabs(floats, m)
    waterfall(cascade, bpy_walls["East stepped rock wall below the waterfall"])
    backdrop(ranges)
    light(scene, air)
    set_views(scene, VIEWS)
    return scene
