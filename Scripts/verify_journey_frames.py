"""Require the saved views from a fresh full game test run on each Mac."""

import hashlib
from pathlib import Path
import struct
import sys

# Lower bounds per location, including the spawn. Adding a frame never
# masks a missing close-up: the numbered sequence has to be contiguous.
VIEWS = {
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
    river = {pose: require_frame(walk / f"River_{pose}.png") for pose in ("sky", "bridge", "current", "return")}
    if len({river[k] for k in ("sky", "bridge", "current")}) != 3:
        raise ValueError("Missing river reflection or surface movement")
    fall = {pose: require_frame(walk / f"Fall_{pose}.png") for pose in ("rigid", "settled", "repeat")}
    if fall["rigid"] == fall["settled"]:
        raise ValueError("No change between the armature and the draped garment")
    for feature in ("Departure", "Diagnosis"):
        poses = {key: require_frame(walk / f"{feature}_{key}.png") for key in ("rigid", "active", "repeat")}
        if poses["active"] == poses["rigid"]:
            raise ValueError(f"No visible deformation in {feature}")
    kitchen = {key: require_frame(walk / f"Kitchen_{key}.png")
               for key in ("initial", "stir", "held", "quiet", "quietAgain")}
    if kitchen["initial"] == kitchen["stir"]:
        raise ValueError("No movement in the kitchen before the chapter starts")
    require_frame(walk / "Event_century_avenue_cycle.png")
    for name in CUES:
        start, _, played = [
            require_frame(walk / f"Event_{name}_{pose}.png") for pose in ("start", "repeat", "played")
        ]
        if start == played:
            raise ValueError(f"No visible change in the {name} event")
    print(f"Verified {3 * len(locations)} atlas, {sum(VIEWS.values())} walking, {len(details)} study, "
          f"{sum(map(len, replays))} replay, 7 handset, 5 search, 4 river, 3 drape, "
          f"6 consultation, 5 kitchen, "
          f"{sum(len(steps) for _,steps in mirrors)} mirror and {3 * len(CUES)+1} event captures")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    verify(root, Path(sys.argv[2]) if len(sys.argv) > 2 else root)
