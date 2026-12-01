"""Far-north world gate at the mouth of a glaciated pass."""

from glacial_surfaces import DARK_ROCK, broken_tarn, drift_material, ice_material, rime_on_masonry
from landscape import group, surface, terrain_tree
from mountain_light import set_views, setup_scene
from north_basin import basin, cliff_shoulders, icefall
from north_debris import debris
from north_light import northern_dawn
from north_path import build_path
from north_ranges import mountains_beyond_pass
from north_ruins import gate_ruin
from north_surfaces import basin_material, cliff_material, snow_layer, trail_material
from surface_scans import STONE, photograph_material

VIEWS = {
    "North_gate_ruins": ((1.56, -45.4, 3.21), (.21, 19.8, 6.74), 37, (1672, 941)),
}


def materials():
    stone = photograph_material(surface("Blue-grey hewn trim", (.145, .17, .19), .76),
                                 STONE, (1.30, 1.30, 1.48), (.43, .49, .55), .32, .061, (.54, .91), warp=.24)
    dressed = photograph_material(surface("Carved and weathered gate stone", (.19, .20, .21), .78),
                                   STONE, (2.14, 2.14, 2.34), (.51, .57, .64), .36, .12, (.59, .93), warp=.32)
    broken = photograph_material(surface("Dark rock exposed by collapse", (.12, .14, .15), .79),
                                  DARK_ROCK, (3.47, 3.47, 4.22), (2.35, 2.62, 2.90), .38, .138, (.57, .91),
                                  warp=.63)
    rime_on_masonry(stone)
    rime_on_masonry(dressed)
    glacier = ice_material("Fissured blue ice and rime on the glacier", glacier=True)
    snow_layer(glacier, (2.81, 3.33, 2.61), .027, grain_scale=.77, transition=(.34, .72))
    return {"stone": stone, "dressed": dressed, "broken": broken, "faces": [dressed, stone],
            "basin": basin_material(), "trail": trail_material(),
            "cliff": cliff_material("Split rock strata and avalanche gullies", 1),
            "ranges": cliff_material("Sheer alpine faces and snowfields", 3.6),
            "snow": drift_material(), "ice": ice_material("Split lake ice"), "glacier": glacier}


def build():
    scene = setup_scene("Cangyun • Far-north world gate ruins")
    ground = group("Snow basin and glacier shoulders")
    ranges = group("Ridges at four distances beyond the gate")
    frozen = group("Tarn water and displaced ice plates")
    ruins = group("Gate piers, steps and the frozen approach")
    lights = group("Overcast light and glacial haze")
    m = materials()
    bed = basin(ground, m["basin"])
    surface_tree = terrain_tree([bed]).tree
    gate_ruin(ruins, m)
    debris(surface_tree, ruins, m)
    build_path(surface_tree, ruins, m)
    broken_tarn(frozen, m["ice"])
    icefall(surface_tree, ground, m)
    cliff_shoulders(surface_tree, ground, m)
    mountains_beyond_pass(ranges, m["ranges"])
    northern_dawn(scene, lights)
    set_views(scene, VIEWS)
    return scene
