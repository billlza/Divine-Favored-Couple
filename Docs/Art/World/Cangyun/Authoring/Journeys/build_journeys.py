"""Model or export chapter walks. Run only from Blender in background mode."""

import argparse
import importlib
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "Atlas"),
    str(HERE.parent / "Candidates/pingxi-woodland-road"),
    str(HERE.parents[5] / "Scripts"),
]

from book import MODELS, SITES, PathProfile, route_file
from export_pingxi import digest
from packing import pack


ART = {
    "orchid_house": ("soul_bloom",),
    "briefing": ("hunt_briefing",),
    "summit_landing": ("summit_post",),
    "wisteria": ("quiet_reply",),
    "array_edge": ("array_edge",),
    "silent_peak": ("silent_peak",),
    "intercept": ("intercept",),
    "golden_lake": ("dragon_lake",),
    "returned_gift": ("returned_gift",),
    "star_chart": ("star_chart",),
    "auction": ("auction",),
    "spirit_sight": ("spirit_sight",),
    "reversed_rite": ("reversed_rite",),
    "ember_arm": ("ember_arm",),
    "osaka_height": ("osaka_height",),
    "visitation": ("soul_visit",),
    "hearth_memory": ("pepper_memory",),
    "mountain_medicine": ("roving_healers",),
    "private_inquiry": ("hidden_errand",),
    "unusual_gift": ("strange_ingredient",),
    "assembly": ("jiange_assembly",),
    "recollection": ("lost_disciple",),
    "divination": ("sky_trace",),
    "phoenix": ("phoenix_litter",),
    "patrol": ("mountain_patrol",),
    "challenge": ("qingyun_duel",),
    "tianquan": ("tianquan",),
    "lodge": ("ascendant_lodge",),
    "earthworks": ("dead_site",),
    "kiln": ("blood_kiln",),
    "linchuan": ("linchuan",),
    "departure": ("sect_sendoff",),
    "standoff": ("sect_standoff",),
    "rosy_cliff": ("rosy_cliff",),
    "sword_tomb": ("sword_tomb",),
    "soul_edge": ("soul_edge",),
    "breath_hall": ("dragon_breath",),
    "jade_audience": ("jade_report",),
    "ghost_disc": ("ghost_disc",),
    "vacant_court": ("vacant_court",),
    "wall_strike": ("wall_strike",),
    "yang_mirror": ("yang_mirror",),
    "hidden_sign": ("hidden_sign",),
    "immortal_array": ("immortal_array",),
    "silent_news": ("silent_news",),
    "closed_city": ("closed_city",),
    "broken_illusion": ("broken_illusion",),
    "two_lamps": ("two_lamps",),
    "jade_boxes": ("jade_boxes",),
    "one_use": ("one_use",),
    "twin_manuals": ("twin_manuals",),
    "four_patients": ("four_patients",),
    "crystal_crossing": ("crystal_crossing",),
    "yaochi": ("yaochi_cell", "yaochi_furnace"),
    "peach_storm": ("lingxi_storm",),
    "dan_ruins": ("dan_ruins",),
    "council": ("council",),
    "yaochi_heights": ("yaochi_garden", "yaochi_elixir"),
    "spring_witness": ("spring_witness",),
    "two_skies": ("two_skies",),
    "moon_rescue": ("moon_rescue",),
    "held_answer": ("held_answer",),
    "bait_plan": ("bait_plan",),
    "bare_scroll": ("bare_scroll",),
    "herbalists": ("lingxi","clear_pool"),
    "cafe": ("longteng",),
    "quarry": ("spirit_mine",),
    "forest_landing": ("pingxi_flight","hunter_house"),
    "looking_glass": ("soul_room","gate_mirror"),
    "registry": ("ascension_desk",),
    "siege": ("execution_dais","lotus_sea"),
    "encampment": ("night_camp",),
    "finale": ("arena_final",),
    "avenue": ("century_avenue",),
    "bureau": ("shelter", "nightclub"),
    "soul_lamp": ("soul_lamp",),
    "inverted_pool": ("inverted_pool",),
    "parting_bank": ("parting_bank",),
    "river_pass": ("river_pass",),
    "returning_flame": ("returning_flame",),
    "muted_jade": ("muted_jade",),
    "zhenwu_array": ("zhenwu_array",),
    "orders": ("zhenwu", "vault", "tiger_sword"),
    "needle_light": ("needle_light",),
    "black_tide": ("black_tide",),
    "roof_watch": ("roof_watch",),
    "black_saber": ("black_saber",),
    "scarred_gate": ("scarred_gate",),
    "qingfeng_visit": ("qingfeng_visit",),
    "unfamiliar_jade": ("unfamiliar_jade",),
    "night_dispatch": ("night_dispatch",),
    "street_supper": ("street_supper",),
    "quiet_mirror": ("quiet_mirror",),
    "golden_flame": ("golden_flame",),
    "black_smoke": ("black_smoke",),
    "chorus": ("chorus",),
    "elder_warning": ("elder_warning",),
    "closed_week": ("closed_week",),
    "stitched_turtle": ("stitched_turtle",),
    "unraised_hand": ("unraised_hand",),
    "rain_stag": ("rain_stag",),
    "sword_praise": ("sword_praise",),
    "grey_omen": ("grey_omen",),
    "voyage": ("sky_barge", "gale"),
    "guardians": ("tiger_spire", "demon_tower"),
    "weichi": ("peach_isle", "sword_mist", "cloud_kiosk"),
    "tribulation": ("thunder_basin", "thunder_prison", "undercourt"),
    "afterglow": ("farewell", "kunlun_peak", "heaven_gate"),
    "arena": ("coliseum",),
    "foothills": ("wanqing", "qingyun", "jiange"),
    "crossings": ("yueying", "cangbo", "youdu", "north_gate"),
    "earth": ("wetland",),
    "sanctuary": ("zhongzhou", "ruins", "wilds"),
    "thresholds": ("wedding", "canglan", "fire_bridge"),
    "ascension": ("tower_city", "sea_palace", "abyss", "daluo"),
}


def model(profile, source):
    name = profile.name
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = name
    scene["district"] = name
    scene["route"] = digest(route_file(name))
    scheme = profile.site.light
    scene["lamp_color"] = scheme.lamps
    scene.unit_settings.system = "METRIC"
    ambient = scene.world = bpy.data.worlds.new("Horizon")
    ambient.color = scheme.air
    light = bpy.data.lights.new("Key", "SUN")
    light.energy = max(scheme.key)
    light.angle = 0.042
    light.color = [v / light.energy for v in scheme.key]
    key = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(key)
    key.rotation_euler = (0.48, -0.68, -0.67)

    (module,) = [module for module, group in ART.items() if name in group]
    author = getattr(importlib.import_module(module), name)
    author(profile, random.Random("Cangyun." + name))
    if "chapter_still" in scene:
        scene.frame_set(scene["chapter_still"])
    if not any(obj.type == "MESH" for obj in scene.objects):
        raise ValueError(f"Empty scene {name}")
    camera = bpy.data.cameras.new("Walk and vista")
    camera.clip_end = 3200
    camera.angle = math.radians(profile.site.lens)
    obj = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(obj)
    d = profile.d[0] + 2
    obj.location = profile.site.eye or (profile.centre(d), d, profile.elevation(d) + 1.75)
    target = Vector(profile.site.aim or (profile.centre(d + 15), d + 15, profile.elevation(d + 15) + 2.5))
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = obj
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    guide = bpy.data.collections.new("Route in metres")
    scene.collection.children.link(guide)
    for i, y in enumerate(profile.d):
        anchor = bpy.data.objects.new(f"Station {i + 1:02}", None)
        anchor.location = (profile.centre(y), y, profile.elevation(y))
        anchor.empty_display_size = 0.16
        guide.objects.link(anchor)
    source.parent.mkdir(parents=True, exist_ok=True)
    if bpy.ops.wm.save_as_mainfile(filepath=str(source), relative_remap=False, compress=True) != {"FINISHED"}:
        raise OSError(source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "export", "all"])
    parser.add_argument("output", type=Path)
    parser.add_argument("names", nargs="+", choices=list(SITES))
    parser.add_argument("--quick", action="store_true", help="unshaded previews, rejected by the release verifier")
    parser.add_argument("--models", type=Path, default=MODELS, help="editable sources, only for export")
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if not bpy.app.background:
        raise RuntimeError("Use a background Blender process")
    output = options.output.resolve()
    for name in options.names:
        profile = PathProfile(name)
        if options.action in ("build", "all"):
            source = output / "Models" / (name + ".blend")
            model(profile, source)
        else:
            source = options.models.resolve() / (name + ".blend")
        if options.action != "build":
            pack(profile, source, output, quick=options.quick)


if __name__ == "__main__":
    main()
