"""Require the saved views from a fresh full game test run on each Mac."""

import hashlib
from pathlib import Path
import struct
import sys

# Lower bounds per location, including the spawn. Adding a frame never
# masks a missing close-up: the numbered sequence has to be contiguous.
VIEWS = {
    "osaka_height": 44,
    "ember_arm": 44,
    "reversed_rite": 39,
    "spirit_sight": 39,
    "auction": 38,
    "star_chart": 35,
    "returned_gift": 37,
    "intercept": 33,
    "silent_peak": 33,
    "array_edge": 36,
    "quiet_reply": 30,
    "summit_post": 36,
    "soul_bloom": 31,
    "hunt_briefing": 32,
    "dragon_lake": 42,
    "soul_visit": 33,
    "pepper_memory": 29,
    "roving_healers": 32,
    "hidden_errand": 27,
    "strange_ingredient": 24,
    "jiange_assembly": 31,
    "lost_disciple": 28,
    "sky_trace": 33,
    "phoenix_litter": 35,
    "wanqing": 8,
    "qingyun": 7,
    "jiange": 9,
    "wetland": 10,
    "zhongzhou": 7,
    "ruins": 18,
    "wilds": 7,
    "yueying": 8,
    "cangbo": 9,
    "youdu": 9,
    "north_gate": 8,
    "wedding": 11,
    "canglan": 7,
    "fire_bridge": 9,
    "tower_city": 10,
    "sea_palace": 10,
    "abyss": 9,
    "shelter": 10,
    "nightclub": 9,
    "zhenwu": 9,
    "vault": 9,
    "tiger_sword": 9,
    "peach_isle": 10,
    "cloud_kiosk": 9,
    "sword_mist": 11,
    "sky_barge": 10,
    "gale": 11,
    "tiger_spire": 13,
    "demon_tower": 10,
    "thunder_basin": 10,
    "undercourt": 10,
    "thunder_prison": 11,
    "farewell": 11,
    "kunlun_peak": 11,
    "heaven_gate": 12,
    "coliseum": 14,
    "pingxi_flight": 11,
    "hunter_house": 13,
    "lingxi": 13,
    "longteng": 14,
    "clear_pool": 12,
    "spirit_mine": 13,
    "soul_room": 12,
    "gate_mirror": 13,
    "execution_dais": 13,
    "arena_final": 17,
    "night_camp": 17,
    "lotus_sea": 14,
    "ascension_desk": 19,
    "century_avenue": 21,
    "mountain_patrol": 15,
    "qingyun_duel": 14,
    "tianquan": 23,
    "ascendant_lodge": 21,
    "dead_site": 23,
    "linchuan": 27,
    "blood_kiln": 27,
    "sect_sendoff": 23,
    "sect_standoff": 27,
    "rosy_cliff": 27,
    "yaochi_cell": 29,
    "yaochi_furnace": 27,
    "sword_tomb": 38,
    "dan_ruins": 33,
    "lingxi_storm": 38,
    "council": 40,
    "yaochi_garden": 46,
    "yaochi_elixir": 50,
    "daluo": 10,
}
CUES = [
    "osaka_height",
    "ember_arm",
    "reversed_rite",
    "spirit_sight",
    "auction",
    "star_chart",
    "returned_gift",
    "intercept",
    "silent_peak",
    "array_edge",
    "quiet_reply",
    "summit_post",
    "soul_bloom",
    "hunt_briefing",
    "dragon_lake",
    "soul_visit",
    "pepper_memory",
    "roving_healers",
    "hidden_errand",
    "strange_ingredient",
    "jiange_assembly",
    "lost_disciple",
    "sky_trace",
    "phoenix_litter",
    "yaochi_elixir",
    "yaochi_garden",
    "council",
    "lingxi_storm",
    "dan_ruins",
    "sword_tomb",
    "yaochi_furnace",
    "yaochi_cell",
    "rosy_cliff",
    "ruins",
    "sect_standoff",
    "sect_sendoff",
    "blood_kiln",
    "linchuan",
    "dead_site",
    "ascendant_lodge",
    "tianquan",
    "qingyun_duel",
    "mountain_patrol",
    "century_avenue",
    "ascension_desk",
    "lotus_sea",
    "night_camp",
    "arena_final",
    "execution_dais",
    "gate_mirror",
    "soul_room",
    "spirit_mine",
    "clear_pool",
    "longteng",
    "lingxi",
    "hunter_house",
    "coliseum",
    "heaven_gate",
    "kunlun_peak",
    "farewell",
    "thunder_prison",
    "undercourt",
    "thunder_basin",
    "demon_tower",
    "tiger_spire",
    "gale",
    "sky_barge",
    "sword_mist",
    "cloud_kiosk",
    "peach_isle",
    "tiger_sword",
    "vault",
    "zhenwu",
    "qingyun",
    "zhongzhou",
    "north_gate",
    "sea_palace",
    "daluo",
]


def require_frame(url):
    data = url.read_bytes()
    if url.suffix == ".png":
        if (
            data[:8] != b"\x89PNG\r\n\x1a\n"
            or len(data) < 24
            or struct.unpack(">II", data[16:24]) != (1600, 1000)
            or data[-8:-4] != b"IEND"
        ):
            raise ValueError(f"Missing or damaged Metal capture {url.name}")
    elif data[:2] != b"\xff\xd8" or data[-2:] != b"\xff\xd9":
        raise ValueError(f"Damaged atlas capture {url.name}")
    return hashlib.sha256(data).digest()


def verify_event(walk, name):
    """Hold the clock, camera and wind still before advancing the performance.

    The same renderer encodes both control captures during one visit. Scattered
    bright fragments can disappear when the Swift test samples its thumbnail.
    """
    start, repeated, played = (
        require_frame(walk / f"Event_{name}_{pose}.png") for pose in ("start", "repeat", "played")
    )
    if start != repeated:
        raise ValueError(f"Unstable full-resolution control for the {name} event")
    if start == played:
        raise ValueError(f"No visible change in the {name} event")


def verify(walk, atlas):
    profiles = Path(__file__).resolve().parents[1] / "Sources/GameKernel/Config"
    locations = {f.stem[len("cangyun_walk_") :] for f in profiles.glob("cangyun_walk_*.json")}
    expected = set(VIEWS) | {"pingxi"}
    if expected != locations:
        raise ValueError(f"Update the capture list for {locations ^ expected}")
    for name in sorted(locations):
        files = [atlas / f"{name}-{label}.jpg" for label in ("model", "orbit", "clay")]
        if len(set(map(require_frame, files))) != 3:
            raise ValueError(f"{name}: orbit and clay controls did not change the presentation")
    for name, count in VIEWS.items():
        frames = {require_frame(walk / f"Walk_{name}_{i}.png") for i in range(count)}
        if len(frames) != count:
            raise ValueError(f"Repeated camera on {name}")
    details = (
        "osaka_height.duct", "osaka_height.cracks", "osaka_height.outlook", "osaka_height.spire", "osaka_height.bridge",
        "ember_arm.track", "ember_arm.ashes", "ember_arm.scars", "ember_arm.blow", "ember_arm.dust",
        "reversed_rite.drain", "reversed_rite.seal", "reversed_rite.offer", "reversed_rite.bow", "reversed_rite.watch",
        "spirit_sight.ribbon", "spirit_sight.fist", "spirit_sight.threads", "spirit_sight.nose", "spirit_sight.below",
        "spirit_sight.out",
        "auction.case", "auction.cost", "auction.decision", "auction.bidder", "auction.trail",
        "star_chart.relief", "star_chart.vault", "star_chart.taishan", "star_chart.palm", "star_chart.ridge",
        "returned_gift.bridge", "returned_gift.breath", "returned_gift.consider", "returned_gift.porcelain", "returned_gift.farewell", "returned_gift.overlook",
        "intercept.letterpress", "intercept.news", "intercept.smile", "intercept.map", "intercept.roof",
        "silent_peak.needles", "silent_peak.eyelash", "silent_peak.pause", "silent_peak.stillness", "silent_peak.moon", "silent_peak.lookout",
        "array_edge.path", "array_edge.hilt", "array_edge.stubble", "array_edge.pursuit", "array_edge.siege", "array_edge.valley",
        "quiet_reply.vine", "quiet_reply.reply", "quiet_reply.palm", "quiet_reply.pool",
        "summit_post.flight", "summit_post.colour", "summit_post.entrance", "summit_post.nothing",
        "soul_bloom.roots", "soul_bloom.aside", "soul_bloom.soul", "soul_bloom.cocoon",
        "hunt_briefing.seats", "hunt_briefing.delegate", "hunt_briefing.chart",
        "dragon_lake.chain", "dragon_lake.seal", "dragon_lake.order", "dragon_lake.eddy",
        "soul_visit.kitchen", "soul_visit.walk", "soul_visit.parting",
        "pepper_memory.taste", "pepper_memory.hearth", "pepper_memory.table",
        "roving_healers.journey", "roving_healers.venom", "roving_healers.fee",
        "hidden_errand.order", "hidden_errand.question", "hidden_errand.flavours",
        "strange_ingredient.stores", "strange_ingredient.parcel", "strange_ingredient.doubt",
        "jiange_assembly.guests", "jiange_assembly.welcome", "jiange_assembly.lesson",
        "lost_disciple.valley", "lost_disciple.choice", "lost_disciple.silence",
        "sky_trace.wind", "sky_trace.restraint", "sky_trace.echo",
        "phoenix_litter.mirror", "phoenix_litter.report", "phoenix_litter.curtain",
        "yaochi_elixir.silk", "yaochi_elixir.procession", "yaochi_elixir.scent",
        "yaochi_garden.visit", "yaochi_garden.garden", "yaochi_garden.room",
        "council.elders", "council.bottle", "council.awakening",
        "lingxi_storm.buds", "lingxi_storm.flute", "lingxi_storm.breach",
        "dan_ruins.trail", "dan_ruins.ashes", "dan_ruins.thanks",
        "sword_tomb.request", "sword_tomb.promise", "sword_tomb.startle",
        "yaochi_furnace.again", "yaochi_furnace.kiln", "yaochi_furnace.dust",
        "yaochi_cell.voice", "yaochi_cell.bars", "yaochi_cell.look",
        "rosy_cliff.guard", "rosy_cliff.found", "rosy_cliff.wounded",
        "ruins.cells",
        "sect_standoff.exit", "sect_standoff.circle", "sect_standoff.return",
        "sect_sendoff.cloud", "sect_sendoff.pupils", "sect_sendoff.words",
        "blood_kiln.approach", "blood_kiln.camera", "blood_kiln.mouth",
        "linchuan.task", "linchuan.claw", "linchuan.bronze",
        "dead_site.four", "dead_site.search", "dead_site.mist",
        "ascendant_lodge.pier", "ascendant_lodge.guard", "ascendant_lodge.pouch",
        "tianquan.gate", "tianquan.iron",
        "qingyun_duel.blade", "qingyun_duel.hat",
        "mountain_patrol.company", "mountain_patrol.stream",
        "century_avenue.traffic", "century_avenue.city", "century_avenue.lions",
        "ascension_desk.wait", "ascension_desk.bell", "ascension_desk.portrait",
        "lotus_sea.blaze", "lotus_sea.blade",
        "night_camp.signal", "night_camp.report",
        "arena_final.doors", "arena_final.last",
        "execution_dais.answer", "execution_dais.breath",
        "gate_mirror.watch", "gate_mirror.silent",
        "soul_room.ring",
        "soul_room.room",
        "spirit_mine.sky",
        "clear_pool.bow",
        "longteng.dim",
        "longteng.blade",
        "lingxi.plants",
        "lingxi.falls",
        "hunter_house.basket",
        "hunter_house.meal",
    )
    for detail in details:
        require_frame(walk / f"Detail_{detail}.png")
    # The renderer compares centre and surround pixels. Ensure CI retains
    # the controls as well as every presentation that those checks used.
    mirrors = (
        ("Dresser", ("left", "blank", "right", "hold")),
        ("Mirror", ("wait", "hold", "turn")),
        ("Glass", ("sleep", "awake", "lowered", "lit", "hold", "turn")),
    )
    for name, states in mirrors:
        poses = {pose: require_frame(walk / f"{name}_{pose}.png") for pose in states}
        unique = [v for k, v in poses.items() if k != "hold"]
        if len(set(unique)) != len(unique):
            raise ValueError(f"Missing mirror transition in {name}")
    replays = (
        ("osaka_height_wide", "osaka_height_focus", "osaka_height_look", "osaka_height_brow",
         "osaka_height_smoke", "osaka_height_raise", "osaka_height_veins", "osaka_height_worry",
         "osaka_height_trace", "osaka_height_warmth", "osaka_height_notice", "osaka_height_ward",
         "osaka_height_withdraw", "osaka_height_whole"),
        ("osaka_height_still", "osaka_height_tilt", "osaka_height_mask", "osaka_height_toward",
         "osaka_height_horizon", "osaka_height_gaze", "osaka_height_horn", "osaka_height_rim",
         "osaka_height_cross", "osaka_height_tower", "osaka_height_river", "osaka_height_city",
         "osaka_height_watch"),
        ("ember_arm_bent", "ember_arm_tip", "ember_arm_spark", "ember_arm_bicep", "ember_arm_elbow",
         "ember_arm_forearm", "ember_arm_gauntlet", "ember_arm_wrist", "ember_arm_palm",
         "ember_arm_finger", "ember_arm_clench", "ember_arm_claw"),
        ("ember_arm_dimming", "ember_arm_twitch", "ember_arm_cut", "ember_arm_crossed", "ember_arm_blade",
         "ember_arm_tremor", "ember_arm_rally", "ember_arm_rise", "ember_arm_roar", "ember_arm_peak",
         "ember_arm_lower", "ember_arm_glare", "ember_arm_steady"),
        ("ember_arm_watch", "ember_arm_walk", "ember_arm_stride", "ember_arm_decelerate",
         "ember_arm_draw", "ember_arm_guard", "ember_arm_reach", "ember_arm_hit", "ember_arm_shatter",
         "ember_arm_shock", "ember_arm_split", "ember_arm_yield", "ember_arm_mirror", "ember_arm_fall",
         "ember_arm_fade", "ember_arm_alone", "ember_arm_end"),
        ("reversed_rite_stand", "reversed_rite_raised", "reversed_rite_fingers", "reversed_rite_touch",
         "reversed_rite_seal", "reversed_rite_release", "reversed_rite_floor", "reversed_rite_pressure",
         "reversed_rite_step", "reversed_rite_recoil", "reversed_rite_rising", "reversed_rite_distant",
         "reversed_rite_column", "reversed_rite_sky", "reversed_rite_spiral", "reversed_rite_waning",
         "reversed_rite_closed"),
        ("reversed_rite_still", "reversed_rite_open", "reversed_rite_eyes", "reversed_rite_alert",
         "reversed_rite_down", "reversed_rite_palms", "reversed_rite_hands", "reversed_rite_support",
         "reversed_rite_blade", "reversed_rite_lift", "reversed_rite_kneel", "reversed_rite_shift",
         "reversed_rite_second", "reversed_rite_rest", "reversed_rite_lean", "reversed_rite_fold",
         "reversed_rite_bow", "reversed_rite_low", "reversed_rite_forehead", "reversed_rite_hem",
         "reversed_rite_hold", "reversed_rite_rise", "reversed_rite_upright", "reversed_rite_steady",
         "reversed_rite_end"),
        ("spirit_sight_gallery", "spirit_sight_raise", "spirit_sight_elbow", "spirit_sight_fold",
         "spirit_sight_thumb", "spirit_sight_fist", "spirit_sight_sleeve", "spirit_sight_warn",
         "spirit_sight_nod", "spirit_sight_pain", "spirit_sight_speak", "spirit_sight_brows",
         "spirit_sight_gaze", "spirit_sight_listen", "spirit_sight_turn"),
        ("spirit_sight_follow", "spirit_sight_first", "spirit_sight_discover", "spirit_sight_three",
         "spirit_sight_hot", "spirit_sight_glow", "spirit_sight_left", "spirit_sight_loss",
         "spirit_sight_far", "spirit_sight_waning", "spirit_sight_dim", "spirit_sight_dusk",
         "spirit_sight_gone"),
        ("spirit_sight_answer", "spirit_sight_register", "spirit_sight_approach", "spirit_sight_nose",
         "spirit_sight_touch", "spirit_sight_brush", "spirit_sight_contact", "spirit_sight_release",
         "spirit_sight_open", "spirit_sight_lower", "spirit_sight_heard", "spirit_sight_end"),
        ("auction_camp", "auction_approach", "auction_ask", "auction_open", "auction_price",
         "auction_money", "auction_speech", "auction_gesture", "auction_silence", "auction_exchange",
         "auction_surprise", "auction_glad", "auction_owners", "auction_mistake", "auction_return"),
        ("auction_turn", "auction_raise", "auction_reach", "auction_eye", "auction_wipe",
         "auction_corner", "auction_release", "auction_lift", "auction_forward", "auction_point",
         "auction_chosen", "auction_otherSide", "auction_recipient", "auction_bidder", "auction_hand",
         "auction_protest", "auction_object", "auction_reply", "auction_late", "auction_across",
         "auction_refuse", "auction_wide"),
        ("star_chart_terrace", "star_chart_before", "star_chart_lift", "star_chart_fingers",
         "star_chart_gilded", "star_chart_turn", "star_chart_moon", "star_chart_ray", "star_chart_haze",
         "star_chart_emerge", "star_chart_spread", "star_chart_halo", "star_chart_reach",
         "star_chart_ridge", "star_chart_lakes", "star_chart_earth", "star_chart_peak",
         "star_chart_orbit", "star_chart_sink", "star_chart_withdraw", "star_chart_receive",
         "star_chart_exchange"),
        ("star_chart_ponder", "star_chart_brow", "star_chart_narrow", "star_chart_squint",
         "star_chart_separate", "star_chart_open", "star_chart_draw", "star_chart_hit",
         "star_chart_strike", "star_chart_catch", "star_chart_withdrawFist", "star_chart_arms",
         "star_chart_thought", "star_chart_words", "star_chart_reply", "star_chart_trust",
         "star_chart_wait"),
        ("returned_gift_arrival", "returned_gift_descend", "returned_gift_air", "returned_gift_low",
         "returned_gift_land", "returned_gift_arms", "returned_gift_breathe", "returned_gift_nose",
         "returned_gift_recoil", "returned_gift_lift", "returned_gift_recognition", "returned_gift_wind"),
        ("returned_gift_see", "returned_gift_think", "returned_gift_raise", "returned_gift_near",
         "returned_gift_touch", "returned_gift_chin", "returned_gift_doubt", "returned_gift_leave",
         "returned_gift_lower", "returned_gift_part", "returned_gift_offer"),
        ("returned_gift_together", "returned_gift_seat", "returned_gift_slip", "returned_gift_take",
         "returned_gift_above", "returned_gift_read", "returned_gift_rim", "returned_gift_pill",
         "returned_gift_turn", "returned_gift_eyes", "returned_gift_watch", "returned_gift_speak",
         "returned_gift_decline", "returned_gift_nod", "returned_gift_forward", "returned_gift_pass",
         "returned_gift_restore", "returned_gift_grip", "returned_gift_release",
         "returned_gift_gratitude", "returned_gift_receiver", "returned_gift_return",
         "returned_gift_close"),
        ("intercept_open", "intercept_notice", "intercept_north", "intercept_report",
         "intercept_assembly", "intercept_look", "intercept_room", "intercept_stop", "intercept_question",
         "intercept_voice", "intercept_doubt", "intercept_hand", "intercept_reply", "intercept_nod",
         "intercept_promise", "intercept_arrival"),
        ("intercept_still", "intercept_focus", "intercept_squint", "intercept_eyes", "intercept_edge",
         "intercept_smile", "intercept_lift", "intercept_lower", "intercept_chin", "intercept_jacket",
         "intercept_turn", "intercept_glance", "intercept_table", "intercept_map"),
        ("silent_peak_hello", "silent_peak_blink", "silent_peak_arm", "silent_peak_cheek",
         "silent_peak_hush", "silent_peak_stride", "silent_peak_second", "silent_peak_stop",
         "silent_peak_think", "silent_peak_lunch", "silent_peak_breath", "silent_peak_withhold",
         "silent_peak_lower", "silent_peak_puzzled", "silent_peak_reply", "silent_peak_shift"),
        ("silent_peak_hills", "silent_peak_cloud", "silent_peak_look", "silent_peak_quiet",
         "silent_peak_calm", "silent_peak_gaze", "silent_peak_moon", "silent_peak_mists",
         "silent_peak_lord", "silent_peak_sleeve", "silent_peak_hand", "silent_peak_eyes",
         "silent_peak_laugh", "silent_peak_air", "silent_peak_pine", "silent_peak_crest",
         "silent_peak_stillness"),
        ("array_edge_ridge", "array_edge_mist", "array_edge_rest", "array_edge_grip", "array_edge_slide",
         "array_edge_turn", "array_edge_motion", "array_edge_cut", "array_edge_arc", "array_edge_fall",
         "array_edge_lin", "array_edge_glance", "array_edge_behind", "array_edge_past", "array_edge_pace",
         "array_edge_cross", "array_edge_path", "array_edge_leave"),
        ("array_edge_wait", "array_edge_eyes", "array_edge_hand", "array_edge_halt", "array_edge_signal",
         "array_edge_wave", "array_edge_close", "array_edge_leap", "array_edge_rush",
         "array_edge_landing", "array_edge_rise", "array_edge_rim", "array_edge_five"),
        ("quiet_reply_ask", "quiet_reply_name", "quiet_reply_listen", "quiet_reply_lower",
         "quiet_reply_first", "quiet_reply_lift", "quiet_reply_second", "quiet_reply_shy",
         "quiet_reply_point", "quiet_reply_protest", "quiet_reply_raise", "quiet_reply_sweep",
         "quiet_reply_near", "quiet_reply_hush", "quiet_reply_cover", "quiet_reply_flush",
         "quiet_reply_wait", "quiet_reply_back", "quiet_reply_leave", "quiet_reply_end"),
        ("summit_post_valley", "summit_post_air", "summit_post_glide", "summit_post_approach",
         "summit_post_hover", "summit_post_descent", "summit_post_settle", "summit_post_ground",
         "summit_post_sliding", "summit_post_open"),
        ("summit_post_cabin", "summit_post_lin", "summit_post_step", "summit_post_both",
         "summit_post_grass", "summit_post_pass", "summit_post_pine", "summit_post_look",
         "summit_post_crest", "summit_post_door", "summit_post_forward", "summit_post_cross",
         "summit_post_inside", "summit_post_stop", "summit_post_empty"),
        ("soul_bloom_earth", "soul_bloom_beforePull", "soul_bloom_grasp", "soul_bloom_yank",
         "soul_bloom_root", "soul_bloom_curl", "soul_bloom_cover", "soul_bloom_shift",
         "soul_bloom_approach", "soul_bloom_tray", "soul_bloom_release", "soul_bloom_aside"),
        ("soul_bloom_clear", "soul_bloom_link", "soul_bloom_veins", "soul_bloom_dragon",
         "soul_bloom_beast", "soul_bloom_return", "soul_bloom_rise", "soul_bloom_membrane",
         "soul_bloom_wrapped", "soul_bloom_follow", "soul_bloom_breath", "soul_bloom_chamber"),
        ("hunt_briefing_meeting", "hunt_briefing_carry", "hunt_briefing_raise", "hunt_briefing_hooks",
         "hunt_briefing_hang", "hunt_briefing_open", "hunt_briefing_free", "hunt_briefing_turn",
         "hunt_briefing_pointer", "hunt_briefing_mark", "hunt_briefing_survey", "hunt_briefing_slope",
         "hunt_briefing_return", "hunt_briefing_look", "hunt_briefing_listen", "hunt_briefing_group"),
        ("dragon_lake_branch", "dragon_lake_pull", "dragon_lake_links", "dragon_lake_firstWave",
         "dragon_lake_wakes", "dragon_lake_stillWater"),
        ("dragon_lake_shelf", "dragon_lake_inStep", "dragon_lake_cliffs", "dragon_lake_braking",
         "dragon_lake_liftEyes", "dragon_lake_glimpse", "dragon_lake_follow", "dragon_lake_heaven"),
        ("dragon_lake_listening", "dragon_lake_resolve", "dragon_lake_fingers", "dragon_lake_bareBlade",
         "dragon_lake_launch", "dragon_lake_trace", "dragon_lake_pursuit", "dragon_lake_air"),
        ("dragon_lake_duel", "dragon_lake_advance", "dragon_lake_withdraw", "dragon_lake_falter",
         "dragon_lake_pressure", "dragon_lake_cease", "dragon_lake_lookDown", "dragon_lake_gathering",
         "dragon_lake_gold", "dragon_lake_underGold", "dragon_lake_blackWater", "dragon_lake_deep"),
        ("soul_visit_beside", "soul_visit_firstSteps", "soul_visit_aQuestion", "soul_visit_handsTogether",
         "soul_visit_affirm", "soul_visit_bothStop"),
        ("soul_visit_departing", "soul_visit_brake", "soul_visit_toChen", "soul_visit_reachUnder",
         "soul_visit_takingWeight", "soul_visit_fromTray", "soul_visit_noodles", "soul_visit_entrusted",
         "soul_visit_lookBack", "soul_visit_quietFarewell"),
        ("pepper_memory_taste", "pepper_memory_firstHint", "pepper_memory_unexpected",
         "pepper_memory_appetite", "pepper_memory_packetClose", "pepper_memory_remember",
         "pepper_memory_mother", "pepper_memory_father", "pepper_memory_oneMeal", "pepper_memory_oldTimes"),
        ("roving_healers_herbTrail", "roving_healers_willowPack", "roving_healers_spiced",
         "roving_healers_turnAside", "roving_healers_travelTogether", "roving_healers_passCamera",
         "roving_healers_atTheBend", "roving_healers_mountainRoad"),
        ("roving_healers_byTheClinic", "roving_healers_listenIn", "roving_healers_antidote",
         "roving_healers_affordable", "roving_healers_hundred", "roving_healers_stones",
         "roving_healers_surprise", "roving_healers_handsRise", "roving_healers_thanks",
         "roving_healers_returnGaze", "roving_healers_healthy"),
        ("hidden_errand_shopfront", "hidden_errand_upright", "hidden_errand_askAfter",
         "hidden_errand_puzzled", "hidden_errand_exhale", "hidden_errand_relief",
         "hidden_errand_purchased", "hidden_errand_flavours", "hidden_errand_whichOne",
         "hidden_errand_unsure"),
        ("strange_ingredient_underVault", "strange_ingredient_unusual", "strange_ingredient_packet",
         "strange_ingredient_ingredient", "strange_ingredient_suspicion", "strange_ingredient_defiance",
         "strange_ingredient_whyFood", "strange_ingredient_dispute", "strange_ingredient_estimate",
         "strange_ingredient_doubt"),
        ("jiange_assembly_lectern", "jiange_assembly_cough", "jiange_assembly_firstWelcome",
         "jiange_assembly_gathered", "jiange_assembly_misread", "jiange_assembly_gudong",
         "jiange_assembly_checkTerm", "jiange_assembly_aside", "jiange_assembly_correction",
         "jiange_assembly_embarrassed", "jiange_assembly_together"),
        ("lost_disciple_afterStorm", "lost_disciple_questioner", "lost_disciple_twoSects",
         "lost_disciple_threeYears", "lost_disciple_chosen", "lost_disciple_lostNovice",
         "lost_disciple_archedBrow", "lost_disciple_recognition", "lost_disciple_lookingAway"),
        ("sky_trace_gathering", "sky_trace_raisedEyes", "sky_trace_senseWind", "sky_trace_instinct",
         "sky_trace_checkPalm", "sky_trace_holdBack", "sky_trace_hiddenPower", "sky_trace_secondWind",
         "sky_trace_lookDownhill", "sky_trace_searchOther", "sky_trace_lesser", "sky_trace_measured",
         "sky_trace_clearWater", "sky_trace_noStrike"),
        ("phoenix_litter_mirrorSensed", "phoenix_litter_fadeAway", "phoenix_litter_herald",
         "phoenix_litter_reported", "phoenix_litter_onTheSeat", "phoenix_litter_askAgain",
         "phoenix_litter_noAnswer", "phoenix_litter_toRise", "phoenix_litter_leanForward",
         "phoenix_litter_leavingSeat", "phoenix_litter_goToScreen", "phoenix_litter_reachSilk",
         "phoenix_litter_pulling", "phoenix_litter_letGo", "phoenix_litter_firstAcross",
         "phoenix_litter_throughDoor", "phoenix_litter_emerging", "phoenix_litter_pointing",
         "phoenix_litter_reprimand", "phoenix_litter_remonstrate", "phoenix_litter_fellSilent"),
        ("resolve", "debate", "skyward", "danBai", "presenting", "pellet"),
        ("breathing", "meditation", "threshold", "pressure", "goldenCore", "astonished", "gesture", "assurance", "glance"),
        ("knees", "refusal", "clench"),
        ("approach", "blinkstep", "kick", "balance", "temple"),
        ("dungeon", "shiver", "protest", "clap", "summons"),
        ("brazier", "glaze", "trial", "saucer", "realization"),
        ("homage", "lowering", "bowFirst", "bowSecond", "bowThird", "rise", "remains"),
        ("challenge", "embouchure", "reedNotes", "gust", "embrace", "guard", "gathering", "crescent", "edge", "sweep", "breach", "tumult", "rift", "sundering", "aftermath", "quiet"),
        ("entrance", "whiteRobe", "boundHair", "doubleGrip", "follow", "precede", "gather", "hallway", "offering", "resting", "handle", "uncover", "hunyuan", "recognise", "confirm"),
        ("ascent", "footOfHill", "sensing", "unmoved", "climbing", "mistEdge", "encounter", "courtesy", "invitation", "concealment"),
        ("ledge", "companions", "vigil"),
        ("grate", "crossing", "cell"),
        ("selfie", "presenter"),
        ("assembly", "counsel"),
        ("gate", "flight", "elders", "pupils", "defence"),
    )
    labels = [beat.casefold() for beats in replays for beat in beats]
    if len(set(labels)) != len(labels):
        raise ValueError("Replay names collide on case-insensitive file systems")
    for beats in replays:
        if len({require_frame(walk / f"Replay_{beat}.png") for beat in beats}) != len(beats):
            raise ValueError(f"Missing moment in playback {beats}")
    handset = {p: require_frame(walk / f"Broadcast_{p}.png")
               for p in ("still","talk","repeat","turn","smile","reduced","rest")}
    if len({handset[state] for state in ("still","talk","turn","smile")}) != 4:
        raise ValueError("Missing motion in the broadcast display")
    search = {pose: require_frame(walk / f"Search_{pose}.png") for pose in ("unlit", "beam", "repeat", "clear", "mist")}
    if search["unlit"] == search["beam"] or search["clear"] == search["mist"]:
        raise ValueError("No change in the hand lamp or reverse view")
    for reach in ("River", "Lake", "Pond", "Ravine"):
        river = {pose: require_frame(walk / f"{reach}_{pose}.png") for pose in ("sky", "bridge", "current", "return")}
        if len({river[k] for k in ("sky", "bridge", "current")}) != 3:
            raise ValueError(f"Missing reflection or surface movement at {reach}")
    for mode in ("Off", "On"):
        require_frame(walk / f"Pond_gallery{mode}.png")
    fall = {pose: require_frame(walk / f"Fall_{pose}.png") for pose in ("rigid", "settled", "repeat")}
    if fall["rigid"] == fall["settled"]:
        raise ValueError("No change between the armature and the draped garment")
    for feature in ("Departure", "Diagnosis", "Pursuit", "Retreat", "Courier", "Question", "Answer", "Offer", "Objection"):
        poses = {key: require_frame(walk / f"{feature}_{key}.png") for key in ("rigid", "active", "repeat")}
        if poses["active"] == poses["rigid"]:
            raise ValueError(f"No visible deformation in {feature}")
    kitchen = {key: require_frame(walk / f"Kitchen_{key}.png")
               for key in ("initial", "stir", "held", "quiet", "quietAgain")}
    if kitchen["initial"] == kitchen["stir"]:
        raise ValueError("No movement in the kitchen before the chapter starts")
    require_frame(walk / "Event_century_avenue_cycle.png")
    for name in CUES:
        verify_event(walk, name)
    print(f"Verified {3 * len(locations)} atlas, {sum(VIEWS.values())} walking, {len(details)} study, "
          f"{sum(map(len, replays))} replay, 7 handset, 5 search, 18 water, 3 drape, "
          f"6 consultation, 9 dialogue, 6 flight, 5 kitchen, "
          f"{sum(len(steps) for _,steps in mirrors)} mirror and {3 * len(CUES)+1} event captures")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    verify(root, Path(sys.argv[2]) if len(sys.argv) > 2 else root)
