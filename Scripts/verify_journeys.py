"""Validate the authored chapters against the geometry both Mac renderers consume."""

import json
from itertools import pairwise
from pathlib import Path
import re
import sys

import numpy as np
from pxr import Usd, UsdGeom, UsdShade

from verify_walk_assets import ART, ROOT, WALK, digest, mesh_buffer

sys.path[:0] = [str(ART / "Journeys"), str(ART / "Atlas")]
from arena_clearance import check_fitting
from arena_reflection import validate_reflection
from book import ATLAS, MODELS, SITES, route_file, PathProfile
from clearance import check_blade_support, check_static, check_terrain, frames, sweep
from drape_checks import COMPANION_DRAPES, DRAPES, GRIPS, RESPONDENTS, SPEAKERS
from filaments import verify_strips
from swatches import DRIFTING, PLACEMENTS, SLOTS, signature, verify_drift, verify_fitted_cloth
from sightlines import check_procession_views, check_studies
from conversation_frame import check_dialogue
from orbit import atlas_shot
from evidence_checks import CHECKS
from occlusion_probes import verify_rug
from hearing_checks import hearing, heirloom
from vision_checks import check_edge, check_flow
from journey_layers import FACADES, layer_file
from transfer_checks import validate_breath, validate_shells, validate_silk, validate_size
from verify_atlas import SHOTS, check_mesh

APP = ROOT / "Sources/DivineFavoredCoupleApp"
KERNEL = ROOT / "Sources/GameKernel"
LAYOUT = np.dtype([("shape", "<f4", 8), ("tint", "<f2", 4)])
INSPECTIONS = {
    "soul_bloom": {"soul_bloom.roots", "soul_bloom.aside", "soul_bloom.soul", "soul_bloom.cocoon"},
    "hunt_briefing": {"hunt_briefing.seats", "hunt_briefing.delegate", "hunt_briefing.chart"},
    "summit_post": {"summit_post.flight", "summit_post.colour", "summit_post.entrance", "summit_post.nothing"},
    "quiet_reply": {"quiet_reply.vine", "quiet_reply.reply", "quiet_reply.palm", "quiet_reply.pool"},
    "array_edge": {"array_edge.path", "array_edge.hilt", "array_edge.stubble", "array_edge.pursuit", "array_edge.siege", "array_edge.valley"},
    "silent_peak": {"silent_peak.needles", "silent_peak.eyelash", "silent_peak.pause", "silent_peak.stillness", "silent_peak.moon", "silent_peak.lookout"},
    "intercept": {"intercept.letterpress", "intercept.news", "intercept.smile", "intercept.map", "intercept.roof"},
    "dragon_lake": {"dragon_lake.chain", "dragon_lake.seal", "dragon_lake.order", "dragon_lake.eddy"},
    "returned_gift": {"returned_gift.bridge", "returned_gift.breath", "returned_gift.consider", "returned_gift.porcelain", "returned_gift.farewell", "returned_gift.overlook"},
    "star_chart": {"star_chart.relief", "star_chart.vault", "star_chart.taishan", "star_chart.palm", "star_chart.ridge"},
    "auction": {"auction.case", "auction.cost", "auction.decision", "auction.bidder", "auction.trail"},
    "spirit_sight": {"spirit_sight.ribbon", "spirit_sight.fist", "spirit_sight.threads", "spirit_sight.nose", "spirit_sight.below", "spirit_sight.out"},
    "reversed_rite": {"reversed_rite.drain", "reversed_rite.seal", "reversed_rite.offer", "reversed_rite.bow", "reversed_rite.watch"},
    "ember_arm": {"ember_arm.track", "ember_arm.ashes", "ember_arm.scars", "ember_arm.blow", "ember_arm.dust"},
    "osaka_height": {"osaka_height.duct", "osaka_height.cracks", "osaka_height.outlook", "osaka_height.spire", "osaka_height.bridge"},
    "soul_visit": {"soul_visit.kitchen", "soul_visit.walk", "soul_visit.parting"},
    "pepper_memory": {"pepper_memory.taste", "pepper_memory.hearth", "pepper_memory.table"},
    "roving_healers": {"roving_healers.journey", "roving_healers.venom", "roving_healers.fee"},
    "hidden_errand": {"hidden_errand.order", "hidden_errand.question", "hidden_errand.flavours"},
    "strange_ingredient": {"strange_ingredient.stores", "strange_ingredient.parcel", "strange_ingredient.doubt"},
    "jiange_assembly": {"jiange_assembly.guests", "jiange_assembly.welcome", "jiange_assembly.lesson"},
    "lost_disciple": {"lost_disciple.valley", "lost_disciple.choice", "lost_disciple.silence"},
    "sky_trace": {"sky_trace.wind", "sky_trace.restraint", "sky_trace.echo"},
    "phoenix_litter": {"phoenix_litter.mirror", "phoenix_litter.report", "phoenix_litter.curtain"},
    "yaochi_elixir": {"yaochi_elixir.silk", "yaochi_elixir.procession", "yaochi_elixir.scent"},
    "yaochi_garden": {"yaochi_garden.visit", "yaochi_garden.garden", "yaochi_garden.room"},
    "council": {"council.elders", "council.bottle", "council.awakening"},
    "lingxi_storm": {"lingxi_storm.buds", "lingxi_storm.flute", "lingxi_storm.breach"},
    "dan_ruins": {"dan_ruins.trail", "dan_ruins.ashes", "dan_ruins.thanks"},
    "sword_tomb": {"sword_tomb.request", "sword_tomb.promise", "sword_tomb.startle"},
    "yaochi_furnace": {"yaochi_furnace.again", "yaochi_furnace.kiln", "yaochi_furnace.dust"},
    "soul_edge": {"soul_edge.recoil", "soul_edge.knot", "soul_edge.missing"},
    "dragon_breath": {"dragon_breath.tablet", "dragon_breath.spirit", "dragon_breath.meridian"},
    "jade_report": {"jade_report.question", "jade_report.answer"},
    "ghost_disc": {"ghost_disc.request", "ghost_disc.refusal", "ghost_disc.disc", "ghost_disc.heir"},
    "vacant_court": {"vacant_court.owner", "vacant_court.marks"},
    "wall_strike": {"wall_strike.strike", "wall_strike.breach", "wall_strike.fingers"},
    "yang_mirror": {"yang_mirror.guard", "yang_mirror.give", "yang_mirror.mirror", "yang_mirror.returning"},
    "hidden_sign": {"hidden_sign.listen", "hidden_sign.offer", "hidden_sign.rebuke", "hidden_sign.conceal"},
    "immortal_array": {"immortal_array.smile", "immortal_array.below", "immortal_array.seal"},
    "silent_news": {"silent_news.tidings", "silent_news.awake", "silent_news.fear"},
    "closed_city": {"closed_city.tale", "closed_city.listener", "closed_city.cry", "closed_city.vault"},
    "broken_illusion": {"broken_illusion.name", "broken_illusion.stand", "broken_illusion.cut", "broken_illusion.look", "broken_illusion.search"},
    "two_lamps": {"two_lamps.kneel", "two_lamps.lamps", "two_lamps.rise", "two_lamps.answer"},
    "jade_boxes": {"jade_boxes.open", "jade_boxes.reply", "jade_boxes.retort", "jade_boxes.herbs"},
    "one_use": {"one_use.reward", "one_use.think", "one_use.exit", "one_use.offer"},
    "twin_manuals": {"twin_manuals.pass", "twin_manuals.arts", "twin_manuals.accept", "twin_manuals.wave"},
    "four_patients": {"four_patients.first", "four_patients.last", "four_patients.returning", "four_patients.explain"},
    "crystal_crossing": {"crystal_crossing.orb", "crystal_crossing.glass", "crystal_crossing.pocket", "crystal_crossing.again", "crystal_crossing.quiet", "crystal_crossing.shut", "crystal_crossing.waiting"},
    "spring_witness": {"spring_witness.lean", "spring_witness.look", "spring_witness.quiet", "spring_witness.reply"},
    "two_skies": {"two_skies.awe", "two_skies.above", "two_skies.stars", "two_skies.cross"},
    "moon_rescue": {"moon_rescue.lids", "moon_rescue.moon", "moon_rescue.silver", "moon_rescue.palm", "moon_rescue.laugh"},
    "held_answer": {"held_answer.ask", "held_answer.lift", "held_answer.reply", "held_answer.news", "held_answer.wait", "held_answer.sigh"},
    "bait_plan": {"bait_plan.boast", "bait_plan.pride", "bait_plan.bait", "bait_plan.rescue", "bait_plan.remember", "bait_plan.answer"},
    "bare_scroll": {"bare_scroll.tablet", "bare_scroll.surface", "bare_scroll.first", "bare_scroll.second", "bare_scroll.light"},
    "soul_lamp": {"soul_lamp.trial", "soul_lamp.blade", "soul_lamp.signal", "soul_lamp.footsteps", "soul_lamp.pair", "soul_lamp.third"},
    "inverted_pool": {"inverted_pool.floor", "inverted_pool.waves", "inverted_pool.fish", "inverted_pool.back", "inverted_pool.box", "inverted_pool.voice", "inverted_pool.again"},
    "parting_bank": {"parting_bank.vanish", "parting_bank.quiet", "parting_bank.earlier", "parting_bank.follow", "parting_bank.watch"},
    "river_pass": {"river_pass.sword", "river_pass.draw", "river_pass.level", "river_pass.hair", "river_pass.pass", "river_pass.river", "river_pass.horizon"},
    "returning_flame": {"returning_flame.fist", "returning_flame.borrow", "returning_flame.answer", "returning_flame.fall", "returning_flame.crest", "returning_flame.wall", "returning_flame.sand", "returning_flame.report"},
    "muted_jade": {"muted_jade.aside", "muted_jade.step", "muted_jade.seal", "muted_jade.slip", "muted_jade.ask", "muted_jade.sole", "muted_jade.call", "muted_jade.return"},
    "zhenwu_array": {"zhenwu_array.order", "zhenwu_array.rank", "zhenwu_array.leave", "zhenwu_array.blade", "zhenwu_array.error", "zhenwu_array.recognise", "zhenwu_array.spent", "zhenwu_array.elders", "zhenwu_array.lotus", "zhenwu_array.seed", "zhenwu_array.first", "zhenwu_array.others", "zhenwu_array.roots", "zhenwu_array.fade"},
    "needle_light": {"needle_light.clock", "needle_light.fold", "needle_light.draw", "needle_light.loop", "needle_light.pause", "needle_light.resume", "needle_light.log"},
    "black_tide": {"black_tide.tide", "black_tide.home", "black_tide.kin", "black_tide.king", "black_tide.alone", "black_tide.why", "black_tide.silent"},
    "roof_watch": {"roof_watch.earlier", "roof_watch.eye", "roof_watch.drink", "roof_watch.sect", "roof_watch.advance", "roof_watch.sweep", "roof_watch.returning"},
    "black_saber": {"black_saber.scar", "black_saber.look", "black_saber.root", "black_saber.edge", "black_saber.rise", "black_saber.invite", "black_saber.response"},
    "scarred_gate": {"scarred_gate.return", "scarred_gate.pile", "scarred_gate.scorch", "scarred_gate.scar", "scarred_gate.doubt", "scarred_gate.sword", "scarred_gate.gate"},
    "qingfeng_visit": {"qingfeng_visit.welcome", "qingfeng_visit.praise", "qingfeng_visit.guests", "qingfeng_visit.leave", "qingfeng_visit.medicine", "qingfeng_visit.gifts"},
    "unfamiliar_jade": {"unfamiliar_jade.look", "unfamiliar_jade.slips", "unfamiliar_jade.question", "unfamiliar_jade.closer", "unfamiliar_jade.breath", "unfamiliar_jade.hand", "unfamiliar_jade.second"},
    "night_dispatch": {"night_dispatch.ponder", "night_dispatch.street", "night_dispatch.pass", "night_dispatch.wind", "night_dispatch.signal", "night_dispatch.listen", "night_dispatch.sky"},
    "street_supper": {"street_supper.talk", "street_supper.priority", "street_supper.handful", "street_supper.tower", "street_supper.strip", "street_supper.take", "street_supper.answer"},
    "quiet_mirror": {"quiet_mirror.hear", "quiet_mirror.relief", "quiet_mirror.bank", "quiet_mirror.lift", "quiet_mirror.mirror", "quiet_mirror.wait"},
    "golden_flame": {"golden_flame.learn", "golden_flame.request", "golden_flame.urgent", "golden_flame.flame", "golden_flame.gold", "golden_flame.sight", "golden_flame.marvel", "golden_flame.years"},
    "black_smoke": {"black_smoke.steam", "black_smoke.stare", "black_smoke.smoke", "black_smoke.catch", "black_smoke.bend", "black_smoke.jest", "black_smoke.dregs"},
    "chorus": {"chorus.sound", "chorus.turn", "chorus.press", "chorus.master", "chorus.tower", "chorus.who", "chorus.figure"},
    "elder_warning": {"elder_warning.elder", "elder_warning.look", "elder_warning.ancestor", "elder_warning.tail", "elder_warning.soft", "elder_warning.scare"},
    "closed_week": {"closed_week.week", "closed_week.narrow", "closed_week.barrier", "closed_week.close", "closed_week.grip", "closed_week.decision"},
    "stitched_turtle": {"stitched_turtle.ask", "stitched_turtle.green", "stitched_turtle.lower", "stitched_turtle.reply", "stitched_turtle.shell", "stitched_turtle.agree", "stitched_turtle.red", "stitched_turtle.glance"},
    "unraised_hand": {"unraised_hand.wait", "unraised_hand.pace", "unraised_hand.tray", "unraised_hand.door", "unraised_hand.again", "unraised_hand.tide"},
    "rain_stag": {"rain_stag.high", "rain_stag.land", "rain_stag.four", "rain_stag.hair", "rain_stag.shells", "rain_stag.junior", "rain_stag.choose", "rain_stag.turn", "rain_stag.master", "rain_stag.ready", "rain_stag.bow", "rain_stag.hoof", "rain_stag.stop"},
    "sword_praise": {"sword_praise.pair", "sword_praise.sway", "sword_praise.explain", "sword_praise.wait", "sword_praise.ask", "sword_praise.still"},
    "grey_omen": {"grey_omen.pause", "grey_omen.face", "grey_omen.omen", "grey_omen.eyes", "grey_omen.travellers", "grey_omen.come", "grey_omen.wang", "grey_omen.bow", "grey_omen.ask", "grey_omen.shake", "grey_omen.no", "grey_omen.hand", "grey_omen.rail", "grey_omen.expel"},
    "yaochi_cell": {"yaochi_cell.voice", "yaochi_cell.bars", "yaochi_cell.look"},
    "rosy_cliff": {"rosy_cliff.guard", "rosy_cliff.found", "rosy_cliff.wounded"},
    "ruins": {"ruins.cells"},
    "sect_standoff": {"sect_standoff.exit", "sect_standoff.circle", "sect_standoff.return"},
    "sect_sendoff": {"sect_sendoff.cloud", "sect_sendoff.pupils", "sect_sendoff.words"},
    "blood_kiln": {"blood_kiln.approach", "blood_kiln.camera", "blood_kiln.mouth"},
    "linchuan": {"linchuan.task", "linchuan.claw", "linchuan.bronze"},
    "dead_site": {"dead_site.four", "dead_site.search", "dead_site.mist"},
    "ascendant_lodge": {"ascendant_lodge.pier", "ascendant_lodge.guard", "ascendant_lodge.pouch"},
    "tianquan": {"tianquan.gate", "tianquan.iron"},
    "qingyun_duel": {"qingyun_duel.blade", "qingyun_duel.hat"},
    "mountain_patrol": {"mountain_patrol.company", "mountain_patrol.stream"},
    "century_avenue": {"century_avenue.traffic", "century_avenue.city", "century_avenue.lions"},
    "ascension_desk": {"ascension_desk.wait", "ascension_desk.bell", "ascension_desk.portrait"},
    "lotus_sea": {"lotus_sea.blaze", "lotus_sea.blade"},
    "night_camp": {"night_camp.signal", "night_camp.report"},
    "arena_final": {"arena_final.doors", "arena_final.last"},
    "execution_dais": {"execution_dais.answer", "execution_dais.breath"},
    "gate_mirror": {"gate_mirror.watch", "gate_mirror.silent"},
    "soul_room": {"soul_room.ring", "soul_room.room"},
    "spirit_mine": {"spirit_mine.sky"},
    "clear_pool": {"clear_pool.bow"},
    "longteng": {"longteng.dim", "longteng.blade"},
    "lingxi": {"lingxi.plants", "lingxi.falls"},
    "hunter_house": {"hunter_house.basket", "hunter_house.meal"},
}

ANCHORS = {
    "soul_bloom": {"sequence"},
    "hunt_briefing": {"sequence"},
    "summit_post": {"sequence"},
    "quiet_reply": {"sequence"},
    "array_edge": {"sequence"},
    "silent_peak": {"sequence"},
    "intercept": {"sequence"},
    "dragon_lake": {"sequence"},
    "returned_gift": {"sequence"},
    "star_chart": {"sequence"},
    "auction": {"sequence"},
    "spirit_sight": {"sequence"},
    "reversed_rite": {"sequence"},
    "ember_arm": {"sequence"},
    "osaka_height": {"sequence"},
    "soul_visit": {"sequence"},
    "pepper_memory": {"sequence"},
    "roving_healers": {"sequence"},
    "hidden_errand": {"sequence"},
    "strange_ingredient": {"sequence"},
    "jiange_assembly": {"sequence"},
    "lost_disciple": {"sequence"},
    "sky_trace": {"sequence"},
    "phoenix_litter": {"sequence"},
    "yaochi_elixir": {"sequence"},
    "yaochi_garden": {"sequence"},
    "council": {"sequence"},
    "lingxi_storm": {"sequence"},
    "dan_ruins": {"sequence"},
    "sword_tomb": {"sequence"},
    "yaochi_furnace": {"sequence"},
    "soul_edge": {"sequence"},
    "dragon_breath": {"sequence"},
    "jade_report": {"sequence"},
    "ghost_disc": {"sequence"},
    "vacant_court": {"sequence"},
    "wall_strike": {"sequence"},
    "yang_mirror": {"sequence"},
    "hidden_sign": {"sequence"},
    "immortal_array": {"sequence"},
    "silent_news": {"sequence"},
    "closed_city": {"sequence"},
    "broken_illusion": {"sequence"},
    "two_lamps": {"sequence"},
    "jade_boxes": {"sequence"},
    "one_use": {"sequence"},
    "twin_manuals": {"sequence"},
    "four_patients": {"sequence"},
    "crystal_crossing": {"sequence"},
    "yaochi_cell": {"sequence"},
    "rosy_cliff": {"sequence"},
    "ruins": {"sequence"},
    "sect_standoff": {"sequence"},
    "sect_sendoff": {"sequence"},
    "blood_kiln": {"sequence"},
    "linchuan": {"sequence"},
    "dead_site": {"sequence"},
    "ascendant_lodge": {"sequence"},
    "tianquan": {"sequence"},
    "qingyun_duel": {"sequence"},
    "mountain_patrol": {"sequence"},
    "century_avenue": {"sequence"},
    "ascension_desk": {"sequence"},
    "lotus_sea": {"sequence"},
    "night_camp": {"sequence"},
    "arena_final": {"sequence"},
    "execution_dais": {"sequence"},
    "gate_mirror": {"sequence"},
    "soul_room": {"sequence"},
    "spirit_mine": {"sequence"},
    "spring_witness": {"sequence"},
    "two_skies": {"sequence"},
    "moon_rescue": {"sequence"},
    "held_answer": {"sequence"},
    "bait_plan": {"sequence"},
    "bare_scroll": {"sequence"},
    "clear_pool": {"sequence"},
    "longteng": {"sequence"},
    "lingxi": {"sequence"},
    "hunter_house": {"sequence"},
    "coliseum": {"sequence"},
    "heaven_gate": {"sequence"},
    "kunlun_peak": {"sequence"},
    "farewell": {"sequence"},
    "thunder_prison": {"sequence"},
    "undercourt": {"sequence"},
    "thunder_basin": {"sequence"},
    "demon_tower": {"sequence"},
    "tiger_spire": {"sequence"},
    "gale": {"sequence"},
    "needle_light": {"sequence"},
    "black_tide": {"sequence"},
    "roof_watch": {"sequence"},
    "black_saber": {"sequence"},
    "scarred_gate": {"sequence"},
    "qingfeng_visit": {"sequence"},
    "unfamiliar_jade": {"sequence"},
    "night_dispatch": {"sequence"},
    "street_supper": {"sequence"},
    "quiet_mirror": {"sequence"},
    "golden_flame": {"sequence"},
    "black_smoke": {"sequence"},
    "chorus": {"sequence"},
    "elder_warning": {"sequence"},
    "closed_week": {"sequence"},
    "stitched_turtle": {"sequence"},
    "unraised_hand": {"sequence"},
    "rain_stag": {"sequence"},
    "sword_praise": {"sequence"},
    "grey_omen": {"sequence"},
    "sky_barge": {"sequence"},
    "sword_mist": {"sequence"},
    "cloud_kiosk": {"sequence"},
    "peach_isle": {"sequence"},
    "tiger_sword": {"sequence"},
    "vault": {"sequence"},
    "soul_lamp": {"sequence"},
    "inverted_pool": {"sequence"},
    "parting_bank": {"sequence"},
    "river_pass": {"sequence"},
    "returning_flame": {"sequence"},
    "muted_jade": {"sequence"},
    "zhenwu_array": {"sequence"},
    "zhenwu": {"sequence"},
    "jiange": {"flyingSword"},
    "pingxi_flight": {"flyingSword", "escort"},
    "zhongzhou": {"westernPeak", "easternPeak"},
    "wedding": {"escort"},
    "canglan": {"speaker"},
}
REQUIRED = {
    "soul_bloom": {"alloy", "foliage", "irisGlaze", "silkVeil", "dragonThread"},
    "hunt_briefing": {"alloy", "irisGlaze", "fineHair", "polished"},
    "summit_post": {"alloy", "irisGlaze", "fineHair", "mountain", "foliage", "flags", "ridgeGrass", "rotorSweep"},
    "quiet_reply": {"alloy", "irisGlaze", "fineHair", "mountain", "foliage", "shallowPond", "submerged"},
    "array_edge": {"alloy", "irisGlaze", "fineHair", "mountain", "foliage"},
    "silent_peak": {"alloy", "fineHair", "irisGlaze", "mountain", "foliage"},
    "intercept": {"alloy", "irisGlaze", "fineHair", "foliage", "lantern", "polished"},
    "dragon_lake": {"alloy", "mountain", "fineHair", "lakeDepth", "sealGold", "ascentRay"},
    "returned_gift": {"alloy", "irisGlaze", "polished", "foliage", "soulLight", "fineHair"},
    "star_chart": {"alloy", "irisGlaze", "mountain", "foliage", "fineHair", "soulLight", "celestialMap", "starCloud"},
    "auction": {"alloy", "irisGlaze", "mountain", "polished", "fineHair", "soulLight"},
    "spirit_sight": {"alloy", "irisGlaze", "mountain", "fineHair", "soulLight", "spiritSight", "foliage", "water"},
    "reversed_rite": {"mountain", "foliage", "alloy", "fineHair", "irisGlaze", "riteCrack", "riteSmoke"},
    "ember_arm": {"mountain", "foliage", "alloy", "cinderFire", "swordScar", "splinter", "cinderCore", "forgedPlate", "carvedBone"},
    "osaka_height": {"alloy", "echoCrack", "cityPane", "lantern", "forgedPlate", "carvedBone", "canal", "roofFan", "cityTraffic", "beacon"},
    "soul_visit": {"alloy", "fineHair", "lantern"},
    "pepper_memory": {"alloy", "fineHair", "lantern", "mountain", "foliage"},
    "roving_healers": {"fineHair", "lantern", "mountain", "water", "foliage"},
    "hidden_errand": {"alloy", "fineHair", "irisGlaze", "lantern", "foliage", "mountain"},
    "strange_ingredient": {"alloy", "fineHair", "lantern", "polished"},
    "jiange_assembly": {"alloy", "fineHair", "mountain", "foliage"},
    "lost_disciple": {"alloy", "fineHair", "mountain", "foliage", "water"},
    "sky_trace": {"alloy", "fineHair", "mountain", "water"},
    "phoenix_litter": {"alloy", "fineHair", "mountain", "lantern", "oracleGlass"},
    "yaochi_elixir": {"fittedSilk", "irisGlaze", "fineHair", "mountain", "water", "lantern", "cascade", "alloy", "foliage", "polished", "silk"},
    "yaochi_garden": {"rune", "fineHair", "bronzeGlass", "mountain", "water", "lantern", "cascade", "petals", "foliage", "alloy"},
    "council": {"alloy", "fineHair", "mountain", "foliage", "water", "petals", "rune", "lantern"},
    "lingxi_storm": {"ghostHem", "swordTrace", "mountain", "cascade", "petals", "water", "fineHair", "alloy", "lantern", "rune", "spindrift"},
    "dan_ruins": {"mountain", "sparks", "fineHair", "lantern", "cinnabar", "alloy"},
    "sword_tomb": {"alloy", "fineHair", "cloudSteel", "mountain", "flags", "foliage", "petals"},
    "yaochi_furnace": {"alloy", "fineHair", "lantern", "polished", "foliage", "flame"},
    "soul_edge": {"alloy", "rune", "mountain", "foliage", "lantern"},
    "dragon_breath": {"alloy", "rune", "mountain", "foliage", "lantern", "polished"},
    "jade_report": {"fineHair", "alloy", "foliage", "mountain", "lantern"},
    "ghost_disc": {"fineHair", "alloy", "lantern", "cityPane", "polished"},
    "vacant_court": {"fineHair", "alloy", "foliage", "polished"},
    "wall_strike": {"fineHair", "alloy", "polished", "cityPane"},
    "yang_mirror": {"alloy", "polished", "fineHair", "mountain", "foliage"},
    "hidden_sign": {"fineHair", "alloy", "mountain", "foliage", "lantern"},
    "immortal_array": {"fineHair", "rune", "mountain", "cloudDeck", "foliage", "alloy"},
    "silent_news": {"fineHair", "lantern", "mountain", "foliage", "alloy"},
    "closed_city": {"fineHair", "rune", "mountain", "alloy", "lantern", "foliage"},
    "broken_illusion": {"fineHair", "alloy", "rune", "mountain", "lantern", "foliage"},
    "two_lamps": {"gauze", "fineHair", "lantern", "mountain", "foliage", "alloy"},
    "jade_boxes": {"alloy", "mountain", "irisGlaze", "lantern", "foliage"},
    "one_use": {"alloy", "lantern", "phoneDisplay", "irisGlaze"},
    "twin_manuals": {"fineHair", "alloy", "polished", "cityPane"},
    "four_patients": {"alloy", "mountain", "irisGlaze", "lantern", "foliage"},
    "crystal_crossing": {"phoneDisplay", "alloy", "irisGlaze", "lantern", "quartz"},
    "spring_witness": {"fineHair", "alloy", "foliage", "mountain", "lantern"},
    "two_skies": {"starCurrent", "foliage", "mountain", "fineHair", "alloy"},
    "moon_rescue": {"fineHair", "mountain", "foliage", "irisGlaze", "lantern"},
    "held_answer": {"fittedSilk", "fineHair", "mountain", "foliage", "lantern", "alloy"},
    "bait_plan": {"fineHair", "fittedSilk", "foliage", "mountain", "lantern", "alloy", "water"},
    "bare_scroll": {"fineHair", "fittedSilk", "irisGlaze", "lantern", "alloy", "polished", "mountain", "nephrite"},
    "soul_lamp": {"fineHair", "mountain", "foliage", "water", "lantern", "alloy", "fittedSilk", "irisGlaze"},
    "inverted_pool": {"fineHair", "fittedSilk", "irisGlaze", "alloy", "polished", "stillWater"},
    "parting_bank": {"fineHair", "mountain", "foliage", "water", "lantern", "alloy", "fittedSilk", "irisGlaze"},
    "river_pass": {"fineHair", "fittedSilk", "irisGlaze", "alloy", "mountain", "water", "lantern"},
    "returning_flame": {"fineHair", "fittedSilk", "irisGlaze", "alloy", "mountain", "water", "firePalm", "cinderWake", "flyingEarth", "swordWall"},
    "muted_jade": {"fineHair", "fittedSilk", "irisGlaze", "alloy", "mountain", "water", "nephrite", "hush"},
    "zhenwu_array": {"fineHair", "fittedSilk", "irisGlaze", "mountain", "foliage", "alloy", "lantern", "leechRoot", "formationEdge"},
    "needle_light": {"mountain", "foliage", "lantern", "alloy", "fittedSilk"},
    "black_tide": {"fineHair", "alloy", "irisGlaze", "lantern", "polished"},
    "roof_watch": {"fineHair", "alloy", "irisGlaze", "lantern", "polished", "fittedSilk"},
    "black_saber": {"fineHair", "alloy", "irisGlaze", "polished", "fittedSilk"},
    "scarred_gate": {"fineHair", "alloy", "irisGlaze", "polished", "lantern"},
    "qingfeng_visit": {"irisGlaze", "fineHair", "nephrite", "fittedSilk", "alloy", "polished"},
    "unfamiliar_jade": {"fineHair", "irisGlaze", "nephrite", "alloy", "polished"},
    "night_dispatch": {"fineHair", "irisGlaze", "nephrite", "alloy", "fittedSilk", "lantern", "movingGlass", "cityPane", "cloudSteel"},
    "street_supper": {"fineHair", "irisGlaze", "cityPane", "alloy", "fittedSilk", "polished", "lantern"},
    "quiet_mirror": {"fineHair", "irisGlaze", "polished", "soulMirror", "mountain", "foliage", "alloy", "water"},
    "golden_flame": {"fineHair", "irisGlaze", "medicineFire", "alloy", "mountain", "foliage"},
    "black_smoke": {"fineHair", "irisGlaze", "furnaceSmoke", "medicineDregs", "alloy", "cityPane"},
    "chorus": {"pelt", "inkEcho", "calledShade", "polished"},
    "elder_warning": {"fineHair", "irisGlaze", "pelt", "mountain", "foliage", "lantern", "alloy"},
    "closed_week": {"fineHair", "irisGlaze", "alloy", "lantern"},
    "stitched_turtle": {"fittedSilk", "fineHair", "irisGlaze", "mountain", "foliage", "lantern", "alloy"},
    "unraised_hand": {"fineHair", "irisGlaze", "alloy", "lantern", "foliage"},
    "rain_stag": {"fineHair", "squall", "alloy", "irisGlaze", "lantern", "polished", "fittedSilk", "rainSlab", "rainCourt", "foliage"},
    "sword_praise": {"fineHair", "squall", "alloy", "irisGlaze", "lantern", "polished", "fittedSilk", "rainSlab", "rainCourt", "foliage"},
    "grey_omen": {"fineHair", "greyOmen", "fittedSilk", "alloy", "irisGlaze", "lantern", "mountain", "foliage", "cloudDeck", "windSail"},
    "yaochi_cell": {"fineHair", "alloy", "lantern", "mountain", "polished", "foliage"},
    "rosy_cliff": {"fineHair", "cloudDeck", "mountain", "foliage", "petals", "alloy"},
    "sect_standoff": {"fineHair", "flags", "alloy", "foliage", "mountain", "vortex"},
    "sect_sendoff": {"fineHair", "flags", "lantern", "alloy", "foliage", "mountain", "polished"},
    "blood_kiln": {"alloy", "handsetGlass", "foliage", "lantern", "polished", "mountain"},
    "linchuan": {"mountain", "alloy", "lantern", "foliage", "polished", "rune"},
    "dead_site": {"alloy", "polished", "lantern", "foliage"},
    "ascendant_lodge": {"alloy", "lantern", "mountain", "flags"},
    "tianquan": {"alloy", "flags", "lantern", "petals", "mountain"},
    "qingyun_duel": {"alloy", "rune", "flags", "mountain"},
    "mountain_patrol": {"mountain", "water", "foliage", "petals"},
    "lotus_sea": {"carminePetal", "karmaSea", "karmaFlame", "alloy", "sparks", "oath", "flame"},
    "night_camp": {"vortex", "watchWard", "alloy", "flame", "lantern", "foliage"},
    "arena_final": {"cheer", "fingerLight", "rune", "alloy", "lantern"},
    "execution_dais": {"cinnabar", "oath", "alloy", "sparks", "cloudDeck"},
    "century_avenue": {"movingGlass","alloy","cloudSteel","riverMist","polished","lantern","foliage"},
    "ascension_desk": {"portraitGlass", "alloy", "lantern", "cloudDeck", "silk"},
    "gate_mirror": {"livingGlass","snow","flakes","drift"},
    "soul_room": {"polished", "lantern", "stars"},
    "spirit_mine": {"pelt", "divination", "stars"},
    "clear_pool": {"water", "foliage", "petals"},
    "longteng": {"polished", "lantern"},
    "lingxi": {"cascade", "petals", "water", "spindrift"},
    "hunter_house": {"flame", "polished"},
    "pingxi_flight": {"cloudDeck", "glider", "foliage", "petals"},
    "cloud_kiosk": {"alpine"},
    "coliseum": {"worldRing", "flags"},
    "demon_tower": {"pelt", "swallowed"},
    "farewell": {"petals", "ribbons", "silk"},
    "gale": {"bulwark", "polished", "sprayFoam", "squall", "stormSea"},
    "heaven_gate": {"cascade", "cloudTrace", "cloudDeck", "water"},
    "kunlun_peak": {"cascade", "drift", "alpine", "cloudDeck"},
    "nightclub": {"polished"},
    "peach_isle": {"petals", "water"},
    "shelter": {"rune"},
    "sky_barge": {"windSail", "cloudDeck"},
    "sword_mist": {"flakes", "petals", "snow"},
    "thunder_basin": {"condense", "polished", "petals"},
    "thunder_prison": {"discharge", "flags"},
    "tiger_spire": {"pelt", "windSail"},
    "tiger_sword": {"water", "flags"},
    "undercourt": {"divination", "stars", "polished"},
    "vault": {"rune"},
    "zhenwu": {"flags"},
    "wanqing": {"water"},
    "qingyun": {"burst"},
    "zhongzhou": {"vortex"},
    "wilds": {"shard", "rune"},
    "cangbo": {"stillFall", "shard"},
    "youdu": {"water", "lantern"},
    "north_gate": {"seal", "trace", "rebuild", "flakes"},
    "wedding": {"silk", "ribbons", "petals"},
    "canglan": {"flame"},
    "fire_bridge": {"lava", "eruption", "spray"},
    "sea_palace": {"claw", "canopy", "collapse", "water"},
    "abyss": {"iris", "lightning"},
    "daluo": {"assay", "petals"},
}


def require(truth, message):
    if not truth:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def published_readers(text):
    """Keep publication order. Neither display numbers nor numeric URL order is monotonic."""
    lines = text.splitlines()
    require(lines and lines[0] == "reader\tchapter", "Missing chapter index header")
    readers = {}
    for position, line in enumerate(lines[1:], 1):
        item = re.fullmatch(r"([1-9][0-9]{18})\t([1-9][0-9]*)", line)
        require(item is not None, f"Invalid chapter index row {position}")
        reader, number = item.groups()
        require(reader not in readers, f"Repeated reading address {reader}")
        readers[reader] = (position, number)
    require(readers, "Empty chapter index")
    return readers


def game_readings(source, directory):
    """Match the printed chapter and duplicate ordinal to the exact page.
    Each stop puts its primary page first, then other citations in book order.
    """
    editions = {}
    for page, (_, number) in directory.items():
        editions.setdefault(number, []).append(page)

    results = []
    reading = re.compile(r"\.init\((\d+),\s*(\d+)(?:,\s*part:\s*(\d+))?\)")
    for block in re.split(r'\bstop\(\.\w+,\s*"[^"]+",\s*"[^"]+",\s*', source)[1:]:
        fields = reading.findall(block)
        require(reading.match(block) and len(fields) == block.count(".init("),
                f"Unreadable chapter citations at stop {len(results) + 1}")
        pages = []
        for number, page, ordinal in fields:
            require(page in directory and directory[page][1] == number, f"Unknown chapter {number} at {page}")
            variants = editions[number]
            expected = str(variants.index(page) + 1) if len(variants) > 1 else ""
            require(ordinal == expected, f"Wrong chapter edition at {page}")
            pages.append(page)
        results.append(pages)
    return results


def check_chapter_sources(references, guide, directory):
    """Verify all citations, including secondary chapters and duplicate numbers."""
    table = guide.split("## 可行走段落", 1)[-1].split("\n## ", 1)[0]
    rows = [row for row in table.splitlines() if row.startswith("| [")]
    require(len(rows) == len(references), "Catalogue and journey guide length differ")
    previous = 0
    covered = set()
    for row, (guide_row, citations) in enumerate(zip(rows, references, strict=True), 1):
        require(citations, f"Missing primary chapter at stop {row}")
        reader = citations[0]
        links = []
        for piece in guide_row.split("|")[1].split("·"):
            link = re.fullmatch(r"\[(\d+)\]\(https://fanqienovel\.com/reader/(\d+)\)", piece.strip())
            require(link is not None, f"Malformed source in catalogue row {row}")
            number, page = link.groups()
            require(page in directory, f"Unknown reading address {page}")
            position, expected = directory[page]
            require(expected == number, f"Wrong chapter number for {page}: {number}, expected {expected}")
            require(not links or position > directory[links[-1]][0], f"Out-of-order citations at row {row}")
            links.append(page)
        require(reader in links, f"Missing reader {reader} at catalogue row {row}")
        require(directory[reader][0] > previous, f"Stop out of publication order at row {row}")
        require(citations[1:] == [page for page in links if page != reader],
                f"Secondary chapter links differ at row {row}")
        previous = directory[reader][0]
        covered.update(links)
    return covered


def check_source_run(covered, directory, first, last):
    """Require a cited scene or note for each publication in a reviewed sequence."""
    require(first in directory and last in directory, "Missing reading range endpoint")
    begin, end = directory[first][0], directory[last][0]
    require(begin <= end, "Reversed reading range")
    missing = [
        (number, page)
        for page, (index, number) in directory.items()
        if begin <= index <= end and page not in covered
    ]
    require(not missing, f"Missing chapter sources in sequence: {missing}")
    return end - begin + 1


def catalog():
    """Every footprint has a model, a ground profile, a published source and a view."""
    expected = set(SITES) | {"pingxi"}
    ids = {p.stem.removeprefix("cangyun_walk_") for p in (KERNEL / "Config").glob("cangyun_walk_*.json")}
    require(ids == expected, f"Missing or unknown profiles: {ids ^ expected}")
    require({p.stem for p in MODELS.glob("*.blend")} == set(SITES), "Unpaired Blender project")
    require({p.stem for p in ATLAS.glob("*.usdc")} == expected, "Unpaired USD stage")
    require({p.stem for p in (ATLAS / "Layers").glob("*.usdc")} == set(FACADES), "Unpaired geometry layer")
    require(
        {p.stem for p in (KERNEL / "Config").glob("interactables_*.json")}
        == {"interactables_" + name for name in ids},
        "Interaction file mismatch",
    )
    require(
        {p.stem for p in (KERNEL / "Config").glob("dialogue_*.json")} == {"dialogue_" + name for name in ids},
        "Dialogue file mismatch",
    )
    narrative = ROOT / "Docs/Narrative"
    directory = published_readers((narrative / "chapter_readers.tsv").read_text(encoding="utf-8"))
    require(len(directory) == 1156 and directory.get("7673231558626509336") == (1156, "1111"),
            "Incomplete published chapter index")
    references = game_readings((KERNEL / "World/CangyunJourney.swift").read_text(), directory)
    require(len(references) == len({r[0] for r in references}) == len(ids), "Missing or repeated novel reader ID")
    covered = check_chapter_sources(references, (narrative / "CANGYUN_JOURNEY.md").read_text(), directory)
    print(f"{len(ids)} routes cite {len(covered)} of {len(directory)} published reading addresses")
    # Read in publication order. The other 305 and 306 follow chapter
    # 404. They cannot substitute for the first 305 before the trial.
    count = check_source_run(covered, directory, "7473409974354330174", "7490858127588344382")
    print(f"From the blockade through the tiger watch: {count} consecutive chapter sources")

    # Swift and Metal must agree on the integer sent to the shader for every finish.
    shader = (APP / "Rendering/JourneyLighting.metalh").read_text().split("enum class JourneySurface", 1)[1]
    kinds = [key.strip() for key in shader.split("{", 1)[1].split("}", 1)[0].split(",")]
    fields = (APP / "Rendering/World3D/JourneyLighting.swift").read_text()
    indices = {name: int(i) for name, i in re.findall(r"case \.(\w+): (\d+)\s", fields)}
    require(indices == {key: i for i, key in enumerate(kinds)}, "Surface IDs diverge between Swift and Metal")
    return set(kinds)


def tile(folder, name):
    require(name and Path(name).name == name and ".." not in name and "\\" not in name, f"Invalid tile {name}")
    path = folder / name
    require(path.is_file() and path.stat().st_size > 64, f"Missing tile {path}")


def check_sublayer(name, layer, directory):
    wanted = [layer_file(name)] if name in FACADES else []
    require(list(layer.subLayerPaths) == wanted, f"{name}: unexpected sublayer composition")
    if wanted:
        data = directory / wanted[0]
        require(data.is_file() and layer.customLayerData.get("architectureSHA256") == digest(data),
                f"{name}: missing or stale architecture")


def vista(name, source, triangles, lighting):
    stage = Usd.Stage.Open(str(ATLAS / (name + ".usdc")))
    check_sublayer(name, stage.GetRootLayer(), ATLAS)
    require(stage and stage.GetRootLayer().customLayerData.get("sourceSHA256") == source, f"{name}: stale vista")
    require(
        UsdGeom.GetStageUpAxis(stage) == "Y" and UsdGeom.GetStageMetersPerUnit(stage) == 1,
        f"{name}: vista/walk metric mismatch",
    )
    used = set()
    count = 0
    for prim in stage.Traverse():
        if prim.IsA(UsdGeom.Mesh):
            model = UsdGeom.Mesh(prim)
            count += check_mesh(model)
            material, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()
            require(material and material.GetSurfaceOutput().HasConnectedSource(), f"{name}: unbound {prim}")
            if any(child.GetAttribute("inputs:file") for child in material.GetPrim().GetChildren()):
                uv = UsdGeom.PrimvarsAPI(model).GetPrimvar("st")
                require(
                    uv
                    and uv.GetInterpolation() == "vertex"
                    and len(uv.Get()) == len(model.GetPointsAttr().Get())
                    and np.isfinite(np.asarray(uv.Get())).all(),
                    f"{name}: invalid UVs on {prim}",
                )
        image = prim.GetAttribute("inputs:file")
        if image and image.Get():
            path = Path(image.Get().path)
            require(path.parent == Path("Surfaces"), f"{name}: misplaced tile {path}")
            tile(ATLAS / "Surfaces", path.name)
            used.add(path.name)
    require(count == triangles, f"{name}: atlas has {count} triangles, expected {triangles}")
    shot = read(ATLAS / (name + ".json"))
    require(shot["sky"] == name + ".sky.png" and used == set(shot["tiles"]), f"{name}: incomplete atlas plate")
    require(
        np.linalg.norm(np.subtract(shot["aim"], shot["eye"])) > 0.1 and 10 <= shot["lens"] <= 145,
        f"{name}: invalid first view",
    )
    expected = atlas_shot(name, lighting, used)
    require(shot.keys() == expected.keys(), f"{name}: unmatched camera metadata")
    for field, value in expected.items():
        require(shot[field] == value, f"{name}: stale orbit {field}")
    return used


def material_assignments(name, doc):
    """A draw has one placement and one swatch. Older v3 walks wrote
    each swatch inline, in part order. Indexed walks intern identical
    surface definitions in order of first use, independent of pose.
    """
    parts, materials, instances = doc["parts"], doc["materials"], doc["instances"]
    require(1 <= len(materials) <= SLOTS and len(instances) == len(parts), f"{name}: part mismatch")
    indexed = "materialBinding" in doc
    if indexed:
        require(doc["materialBinding"] == "indexed" and doc["version"] == 3
                and len(materials) < len(parts) <= PLACEMENTS, f"{name}: invalid indexed palette")
        require(len(set(map(signature,materials))) == len(materials), f"{name}: duplicate swatch")
    else:
        require(len(parts) == len(materials), f"{name}: missing material slots")
    assigned = []
    used = set()
    draws = set()
    for i, (part, placement) in enumerate(zip(parts, instances, strict=True)):
        slot = part["material"]
        require(type(slot) is int and 0 <= slot < len(materials), f"{name}: invalid material at {i}")
        require(type(placement["part"]) is int and placement["part"] == i
                and placement["matrix"] == np.eye(4).ravel().tolist(), f"{name}: unbaked placement {i}")
        if indexed:
            identity = (part.get("anchor"),part.get("track"),slot)
            require(identity not in draws, f"{name}: duplicated draw {identity}")
            draws.add(identity)
            if slot not in used:
                require(slot == len(used), f"{name}: reordered swatches")
                used.add(slot)
        else:
            require(slot == i, f"{name}: shifted inline material")
        if part.get("anchor") == "sequence" and name in DRAPES:
            verify_fitted_cloth(f"{name} part {i}", materials[slot]["journeySurface"])
        assigned.append(materials[slot])
    if indexed:
        require(len(used) == len(materials), f"{name}: unused swatch")
    return assigned


def verify_cultivation(name, doc, assigned):
    """Never sort an opaque substitute into the transparent shell layer."""
    layers = [(part, mat) for part, mat in zip(doc["parts"], assigned, strict=True)
              if mat["journeySurface"] in {"silkVeil", "dragonThread"}]
    if name != "soul_bloom":
        require(not layers, f"{name}: misplaced cultivation effect")
        return
    expected = {"silkVeil": "Cocoon | rise", "dragonThread": "Cocoon | tail to head"}
    seen = {key: [] for key in expected}
    tracks = doc["motion"]["tracks"]
    for part, surface in layers:
        slot = part.get("track")
        key = surface["journeySurface"]
        require(part.get("anchor") == "sequence" and type(slot) is int and 0 <= slot < len(tracks)
                and tracks[slot]["name"] == expected[key]
                and not {"texture", "surfaceMap", "reflection", "wind"} & surface.keys(),
                f"{name}: invalid {key} binding")
        seen[key].append(tuple(surface["emission"]))
    require(seen["silkVeil"] == [(0, 0, 0)] and len(seen["dragonThread"]) == 2
            and len(set(seen["dragonThread"])) == 2 and all(min(x) > 0 for x in seen["dragonThread"]),
            f"{name}: expected a single shell and two distinct currents")


def verify_coat(name, manifest, tint, indices):
    """Partial guard-hair colours must not bleach all of the parent's materials."""
    fur = {"tiger_spire": "Detail_ochreFur", "demon_tower": "Detail_sable", "spirit_mine": "Detail_ivoryFur",
           "chorus": "Detail_sable", "elder_warning": "Detail_sable"}
    if name not in fur:
        return
    required = fur[name]
    total = 0
    for part in manifest["parts"]:
        material = manifest["materials"][part["material"]]
        if material["name"] == "Detail_iron":
            start = part["firstIndex"]
            weight = tint[indices[start : start + part["indexCount"]], 3]
            require(not np.any(weight), f"{name}: paint overrides iron texture")
        if material["name"] != required:
            continue
        start = part["firstIndex"]
        colour = tint[indices[start : start + part["indexCount"]]]
        dye = colour[colour[:, 3] > 0.8, :3].astype(np.float32)
        if not len(dye):
            continue
        ceiling = np.array(material["color"][:3])
        require(np.all(dye <= ceiling + 0.002), f"{name}: paint bleaches {required}")
        total += np.count_nonzero(dye[:, 0] < 0.83 * ceiling[0])
    require(total > 1200, f"{name}: missing dyed guard hairs on {required}")


def face_guard(data):
    points, normals, indices = (np.asarray(data[k]) for k in ("points","normals","indices"))
    require(
        points.ndim==2 and normals.shape==points.shape and 500<=len(points)<=8192 and points.shape[1]==3
        and np.isfinite(points).all() and np.isfinite(normals).all()
        and np.allclose(np.linalg.norm(normals,axis=1),1,atol=0.0001)
        and np.all(points>=[-.095,1.425,-.155]) and np.all(points<=[.095,1.64,-.03]),
        "Arena face guard is outside its bind space",
    )
    require(
        indices.ndim==1 and indices.dtype.kind in "iu" and 1500<=indices.size<=50000 and indices.size%3==0
        and indices.min()>=0 and indices.max()<len(points),
        "Arena face guard has invalid indices",
    )
    a,b,c=points[indices.reshape(-1,3)].transpose(1,0,2)
    require(np.all(np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-10),"Collapsed mask triangles")


def verify_lamp(name, manifest, vertices, indices):
    """Reconstruct the same point and lever arm as the live spotlight."""
    optics = [i for i, item in enumerate(manifest["materials"]) if item["name"] == "Detail_searchLens"]
    require(len(optics) == int(name == "dead_site"), f"{name}: missing or duplicate torch")
    if not optics:
        return
    cap = manifest["materials"][optics[0]]
    pieces = [p for p in manifest["parts"] if p["material"] == optics[0]]
    require(
        len(pieces) == 1 and cap["journeySurface"] == "lantern"
        and not {"texture", "surfaceMap", "reflection"}.intersection(cap) and min(cap["emission"]) > 0,
        f"{name}: invalid emitter",
    )
    part = pieces[0]
    slot = part.get("track")
    tracks = manifest["motion"]["tracks"]
    require(
        part.get("anchor") == "sequence" and type(slot) is int and 0 <= slot < len(tracks)
        and tracks[slot]["name"] == "Chen | hold" and not {"appearance", "hemScale"}.intersection(tracks[slot]),
        f"{name}: lamp is not held by Chen",
    )
    first = part["firstIndex"]
    points = vertices[indices[first:first + part["indexCount"]], :3]
    span = np.ptp(points, axis=0)
    centre = points.min(axis=0) + span * .5
    require(
        .159 <= np.linalg.norm(centre - tracks[slot]["pivot"]) <= .167
        and 0 < span.min() and span.max() < .069 and .085 <= np.linalg.norm(span) <= .102,
        f"{name}: misplaced torch lens",
    )


def verify_handset(name, manifest, part, material, vertices, indices):
    track = part.get("track")
    joints = manifest.get("motion",{}).get("tracks",[])
    require(material["journeySurface"] == "handsetGlass" and part.get("anchor") == "sequence"
            and type(track) is int and 0 <= track < len(joints)
            and joints[track]["name"] == "Broadcast | stabilizer"
            and not {"hemScale","appearance"} & joints[track].keys(),
            f"{name}: detached phone mount")
    start = part["firstIndex"]
    shape = vertices[indices[start:start+part["indexCount"]]]
    require(len(shape)==6 and np.all(np.isin(shape[:,4:6], [0,1])), f"{name}: invalid screen chart")
    points = {}
    counts = np.zeros(4, dtype=int)
    for row in shape:
        k = int(row[4]+2*row[5])
        counts[k] += 1
        if k in points:
            require(np.linalg.norm(points[k]-row[:3]) <= 1e-5, f"{name}: split corner")
        points[k] = row[:3]
    require(len(points)==4 and counts[0]==counts[3] and counts[1]==counts[2], f"{name}: broken diagonal")
    tl, tr, bl, br = (points[i] for i in range(4))
    x,y = tr-tl, tl-bl
    require(abs(np.linalg.norm(x)-.144)<.0001 and abs(np.linalg.norm(y)-.081)<.0001
            and np.linalg.norm(x-(br-bl))<.0001, f"{name}: screen dimensions or warp")
    x,y = x/np.linalg.norm(x), y/np.linalg.norm(y)
    require(abs(x@y)<.0001 and y[1]>.94, f"{name}: invalid screen axes")
    normal = np.cross(x,y)
    for a,b,c in shape[:,:3].reshape(-1,3,3):
        require(abs(np.cross(b-a,c-a)@normal - .144*.081)<.00001, f"{name}: monitor wound inside out")
    offset = (tl+br)*.5 - joints[track]["pivot"]
    require(np.linalg.norm(offset-.00623*normal)<.0001, f"{name}: screen not on bezel")


def verify_aperture(name, manifest, vertices, indices):
    disks = [
        (p, manifest["materials"][p["material"]])
        for p in manifest["parts"]
        if manifest["materials"][p["material"]]["journeySurface"] in {"livingGlass","portraitGlass","handsetGlass","bronzeGlass","soulMirror"}
    ]
    require(len(disks) == int(name in {"gate_mirror","ascension_desk","blood_kiln","yaochi_garden","quiet_mirror"}), f"{name}: expected exactly one live view at a camera or mirror, and none elsewhere")
    if not disks:
        return
    part, material = disks[0]
    require(not ({"texture", "surfaceMap", "reflection"} & material.keys()), f"{name}: live disk must be untextured")
    if name == "quiet_mirror":
        check_mirror_chart(manifest, vertices, indices)
        return
    if name == "blood_kiln":
        verify_handset(name, manifest, part, material, vertices, indices)
        return
    if name == "yaochi_garden":
        require(material["journeySurface"] == "bronzeGlass" and "anchor" not in part and "track" not in part,
                f"{name}: the dressing mirror must stand on the table")
        diameter = (.62, 1.)
    elif name == "gate_mirror":
        require(material["journeySurface"] == "livingGlass" and "anchor" not in part and "track" not in part,
                f"{name}: live disk must be stationary")
        diameter = (2., 4.)
    else:
        track = part.get("track")
        joints = manifest.get("motion",{}).get("tracks",[])
        require(material["journeySurface"] == "portraitGlass" and part.get("anchor") == "sequence"
                and type(track) is int and 0 <= track < len(joints)
                and joints[track]["name"] == "Yu Ci | wrist"
                and not {"hemScale","appearance"} & joints[track].keys(),
                f"{name}: glass must follow the rigid wrist")
        diameter = (.21, .35)
    start = part["firstIndex"]
    shape = vertices[indices[start : start + part["indexCount"]]]
    span = np.ptp(shape[:, :3], axis=0)
    require(
        diameter[0] <= span[0] <= diameter[1] and abs(span[1] - span[0]) < 0.001 and span[2] < 0.001,
        f"{name}: invalid aperture plane",
    )
    centre = (shape[:, :2].max(axis=0) + shape[:, :2].min(axis=0)) * 0.5
    mapped = (shape[:, :2] - centre) / [span[0], -span[1]]
    require(
        np.sum(mapped**2, axis=1).max() <= 0.25001
        and np.linalg.norm(mapped + 0.5 - shape[:, 4:6], axis=1).max() < 0.0001,
        f"{name}: wrong live image coordinates",
    )


def verify_roof(doc, values, indices, tint):
    """A fan turns about one fixed hub and a car moves as a whole.
    Check the actual transformed positions after Blender's UV conversion."""
    hubs = set()
    slots = set()
    for part in doc["parts"]:
        finish = doc["materials"][part["material"]]["journeySurface"]
        if finish not in {"cityTraffic","roofFan","canal","cityPane"}:
            continue
        require("track" not in part, f"osaka_height: unexpected rig on {finish}")
        start = part["firstIndex"]
        use = indices[start:start + part["indexCount"]]
        pts, chart = values[use, :3], values[use, 4:6]
        if finish == "cityTraffic":
            require(np.all(np.abs(chart[:,1]) == 1) and np.max(np.abs(pts[:,0] - chart[:,0])) < 2.47
                    and np.all(np.ptp(chart.reshape(-1,3,2), axis=1)==0)
                    and np.all(tint[use,3] == 1), "osaka_height: traffic split across a wrap")
            for mark in np.unique(chart,axis=0):
                group = use[np.all(chart == mark,axis=1)]
                lamps = tint[group,:3].astype("f")
                require(np.any(lamps[:,2]>.93) and np.any((lamps[:,0]>.95)&(lamps[:,1]<.13)),
                        "osaka_height: missing headlight or tail light")
                slots.add(tuple(mark))
        elif finish == "roofFan":
            centres = pts[:,(0,2)]-chart
            require(np.max(np.ptp(centres.reshape(-1,3,2),axis=1)) < .00003
                    and np.max(np.linalg.norm(chart,axis=1)) < .617,
                    "osaka_height: detached fan or broken spindle")
            hubs.update(map(tuple, np.unique(centres.round(3),axis=0)))
        elif finish == "canal":
            require(np.max(np.abs(chart-pts[:,(0,2)]*[1,-1]))<.0001 and
                    np.min(chart[:,1]) == 33 and np.max(chart[:,1]) == 53,
                    "osaka_height: broken quay reflection coordinates")
        else:
            require(np.ptp(chart[:,0]) > 37 and np.ptp(chart[:,1]) > 71,
                    "osaka_height: skyline lost its occupied bays")
    require(len(hubs) == 16 and len(slots) > 35, "osaka_height: missing fans or road assembly")
    require(all("appearance" not in track for track in doc["motion"]["tracks"]),
            "osaka_height: the rooftop body was broken up")


def verify_regrowth(doc, values, indices, tint):
    """Verify the distance field on the actual corners used by both draws.
    The first channel is invisible pigment. Preserve the texture chart."""
    clip = doc["motion"]
    tracks = clip["tracks"]
    route = ["upper -1", "lower -1", "palm -1", "digit -1 1.0", "digit -1 1.1", "digit -1 1.2"]
    expected = {f"Oni | digit -1 {finger}.{k}" for finger in range(5)
                for k in range(2 if finger == 4 else 3)}
    expected.update("Oni | " + label for label in route[:3])
    chain = clip.get("regrowth")
    require(isinstance(chain, list) and len(chain) == len(route) and
            all(type(i) is int and 0 <= i < len(tracks) for i in chain) and
            [tracks[i]["name"] for i in chain] == ["Oni | " + s for s in route],
            "ember_arm: invalid heat source")
    clocks = [tracks[i]["appearance"] for i in chain]
    require(all(a[0] < b[0] <= a[1] < b[1] for a,b in pairwise(clocks)),
            "ember_arm: detached front")
    charts = {}
    for part in doc["parts"]:
        first = part["firstIndex"]
        uv = values[indices[first:first + part["indexCount"]],4:6]
        finish = doc["materials"][part["material"]]["journeySurface"]
        if finish == "splinter":
            require("track" not in part and np.min(uv) >= 0 and np.max(uv) <= 1 and
                    np.ptp(uv.reshape(-1,3,2), axis=1).max() == 0 and len(np.unique(uv, axis=0)) >= 700,
                    "ember_arm: a shard tears or is missing")
        if "track" not in part:
            continue
        track = tracks[part["track"]]
        key = track["name"]
        if finish == "cinderCore":
            segment = {"Heat front | 0": (.791,2.341), "Heat front | 1": (2.121,3.791),
                       "Heat front | 2": (3.533,5.713)}
            require(key in segment and np.allclose(uv,segment[key],atol=.00001,rtol=0),
                    f"ember_arm: wrong cross-section clock for {key}")
        if finish == "cinderFire":
            require(key.startswith("Heat | ") and np.ptp(uv[:,0]) > 1 and np.min(uv[:,1]) == 0 and
                    np.max(uv[:,1]) == 1 and np.ptp(uv[:,0].reshape(-1,3),axis=1).max() < .00001,
                    "ember_arm: inconsistent flame chart")
        interval = track.get("appearance")
        if interval and 0 < interval[0] < 6:
            colours = tint[indices[first:first + part["indexCount"]]]
            require(interval[1] <= 6 and interval[2:] == [16.431,17.11] and
                    np.all(colours[:,1:] == 0) and np.min(colours[:,0]) > 0 and np.max(colours[:,0]) < 1,
                    f"ember_arm: unbounded reveal of {key}")
            charts.setdefault(key,[]).append(colours[:,0])
    require(set(charts) == expected and all(np.ptp(np.concatenate(data)) > .97 for data in charts.values()),
            "ember_arm: incomplete hand or disconnected plate")
    require(sum(track["name"].startswith("Heat front | ") for track in tracks) == 3,
            "ember_arm: open end on moving arm")
    require(sum(track["name"].startswith("Heat | ") for track in tracks) == 3,
            "ember_arm: missing emission roots")


def verify_slate(name, material, positions, pigment):
    """A pressure plate is a rigid cell with a separate surveyed stone chart.
    Its half-float pivot is shared by *all* corners of a triangle. An alpha
    channel would paint that geometric data on the floor as visible colour.
    """
    require(name == "reversed_rite" and material.get("texture") and material.get("surfaceMap"),
            f"{name}: a pressure plate needs both stone maps")
    source = pigment.astype("f").reshape(-1, 3, 4)
    require(len(source) and not np.any(source[:, :, 2:]) and not np.any(np.ptp(source, axis=1)),
            f"{name}: fractured or visible pressure pivot")
    points = positions.reshape(-1, 3, 8)
    pivots = (source[:, 0, :2] - .5) * 8 + [5.213, -.771]
    reach = np.linalg.norm(points[:, :, (0, 2)] - pivots[:, None], axis=2)
    cells, sizes = np.unique(pivots, axis=0, return_counts=True)
    require(len(cells) > 180 and np.min(sizes) >= 12 and np.max(reach) < .347,
            f"{name}: detached pressure plate")
    # A UV collapsed to the per-cell pivot loses the scanned grain.
    require(np.max(np.ptp(points[:, :, 4:6], axis=1)) > .077, f"{name}: missing stone grain")


def verify_sight_threads(name, points):
    """V starts near the chest. A reversed chart would dim the roots first.

    Keep all three people distinguishable even if the exporter merges the
    static lights by material. The group labels are spatial, not vertex IDs.
    """
    require(name == "spirit_sight" and len(points) > 0, f"{name}: unexpected revelation")
    xy = points[:, (0, 2)]
    centres = np.array(((7.17, 2.317), (6.317, .077), (7.33, -2.133)))
    distances = np.linalg.norm(xy[:, None, :] - centres, axis=2)
    require(distances.min(axis=1).max() < .81, f"{name}: light is detached from a recipient")
    for i in range(len(centres)):
        group = points[np.argmin(distances, axis=1) == i]
        require(len(group) == 23 * 49 * 5, f"{name}: missing threads at recipient {i}")
        u, v = group[:, 4:6].T
        rows = np.rint(v * 48).astype(int)
        columns = np.rint(u * 4).astype(int)
        require(np.all((0 <= u) & (u <= 1) & (0 <= v) & (v <= 1))
                and np.allclose(u, columns / 4) and np.allclose(v, rows / 48)
                and np.all(np.bincount(5 * rows + columns, minlength=245) == 23),
                f"{name}: damaged thread cross section")
        require(np.max(group[rows == 0, 1]) < 20.34 and np.min(group[rows == 48, 1]) > 21.19,
                f"{name}: reversed or misplaced revelation")


def verify_star_chart(name, track, points):
    """The second coordinate is water coverage in Metal, not Blender V.
    The plate is rigid and only rotates about its own vertical axis.
    """
    require(name == "star_chart" and track["name"] == "Hologram | range",
            f"{name}: misplaced relief")
    altitude, water = points[:, 4:6].T
    require(np.allclose(points[:, 1] - track["pivot"][1], altitude, rtol=0, atol=.00001)
            and .01 < altitude.min() < .03 and .9 < altitude.max() < 1.2,
            f"{name}: relief heights disagree with the projected mesh")
    hills, shore = altitude > .3, altitude < .023
    require(0 <= water.min() and water.max() <= 1 and water[hills].max() < .01
            and np.mean(water[shore]) > .58, f"{name}: inverted relief water coverage")


def settled_rubble(old, positions, indices, current):
    """Match the fallen shards vertex by vertex in the second visit.
    Use the last shipped pose of the original encounter, not its rig script.
    """
    tracks = old["motion"]["tracks"]
    pieces = {t["name"]: i for i, t in enumerate(tracks) if t["name"].startswith("Practice | blow ")}
    require(set(pieces) == {f"Practice | blow {i}" for i in range(9)}, "Missing broken wall")
    checked = 0
    for key, i in pieces.items():
        sections = [p for p in old["parts"] if p.get("track") == i]
        require(bool(sections), f"{key}: missing original piece")
        spans = [indices[p["firstIndex"]:p["firstIndex"] + p["indexCount"]] for p in sections]
        original = np.unique(positions[np.unique(np.concatenate(spans)), :3], axis=0)
        rotation, offset = frames(tracks[i])
        final = original @ rotation[-1].T + offset[-1]
        lo, hi = final.min(0) - .0001, final.max(0) + .0001
        subset = current[(current[:, 1] >= lo[1]) & (current[:, 1] <= hi[1])]
        subset = subset[(subset[:, 0] >= lo[0]) & (subset[:, 0] <= hi[0])
                        & (subset[:, 2] >= lo[2]) & (subset[:, 2] <= hi[2])]
        require(len(final) >= 6 and all(np.any(np.linalg.norm(subset - point, axis=1) < .0001)
                                        for point in final), f"{key}: displaced rubble")
        checked += len(final)
    return checked


def verify_wall_return(doc, values, indices):
    old = read(WALK / "wall_strike.runtime.json")
    prior = mesh_buffer(old, "vertex", old["vertexCount"], LAYOUT)["shape"]
    route = mesh_buffer(old, "index", old["indexCount"], "<u4")
    stationary = [indices[p["firstIndex"]:p["firstIndex"] + p["indexCount"]]
                  for p in doc["parts"] if "anchor" not in p]
    count = settled_rubble(old, prior, route, values[np.unique(np.concatenate(stationary)), :3])
    print(f"Practice | {count} terminal fracture vertices present on the return")


def verify_charts(name, doc, values, indices):
    """Check the finished GPU chart, after the Blender-to-game V flip.
    Each region has one static surface. Never accept a second one behind it.
    """
    expected = {"gauze": {"two_lamps"}, "phoneDisplay": {"one_use", "crystal_crossing"}}
    records = {key: [] for key in expected}
    for part in doc["parts"]:
        material=doc["materials"][part["material"]]
        finish = material["journeySurface"]
        if finish in records:
            require("track" not in part and "anchor" not in part
                    and not {"texture", "surfaceMap", "cutout", "atlasTile"} & material.keys(),
                    f"{name}: unexpected rig or replacement texture for {finish}")
            start = part["firstIndex"]
            records[finish].append(indices[start:start+part["indexCount"]])
    for key, routes in expected.items():
        require(len(records[key]) == int(name in routes), f"{name}: wrong number of {key} surfaces")
    if records["gauze"]:
        cloth = values[np.unique(records["gauze"][0])]
        uv = cloth[:,4:6]
        low, high = cloth[:,1].min(), cloth[:,1].max()
        header, hem = uv[:,1] == 0, uv[:,1] == 1
        require(uv.min() >= 0 and uv.max() <= 1 and high-low > 3.11
                and header.sum() == hem.sum() >= 129
                and np.min(cloth[header,1]) > high-.0001
                and np.max(cloth[hem,1]) < low+.213
                and np.max(abs(uv[:,1]-(high-cloth[:,1])/(high-low)))<.061,
                f"{name}: the pinned curtain edge must be the top rail")
    if records["phoneDisplay"]:
        use=records["phoneDisplay"][0]
        phone=values[np.unique(use)]
        uv=phone[:,4:6]
        require(len(use)==6 and len(phone)==4 and set(map(tuple,uv))=={(0,0),(0,1),(1,0),(1,1)},
                f"{name}: a phone needs a complete screen")
        corner=phone[np.lexsort((uv[:,0],uv[:,1])),:3]
        offset = np.array([[0,0,0],[-.09,0,0],[0,0,-.18],[-.09,0,-.18]])
        area=np.cross(values[use[1::3],:3]-values[use[::3],:3],values[use[2::3],:3]-values[use[::3],:3])
        require(np.allclose(corner-corner[0],offset,rtol=0,atol=.0001)
                and np.all(area[:,1]>.0159) and np.ptp(phone[:,1])<.0001,
                f"{name}: mirrored, flipped or folded touchscreen")


def check_wet_paving(name, doc, vertices, indices):
    """The level on both sides of the sword cut is the reflection plane."""
    receivers = [p for p in doc["parts"] if doc["materials"][p["material"]]["journeySurface"] == "rainSlab"]
    require(len(receivers) == 1 and not {"track", "anchor"}.intersection(receivers[0]),
            f"{name}: expected one stationary reflecting slab")
    panel = receivers[0]
    material = doc["materials"][panel["material"]]
    require(not {"texture", "reflection", "surfaceMap"}.intersection(material),
            f"{name}: the live reflection needs its own binding")
    start, length = panel["firstIndex"], panel["indexCount"]
    require(length == 4 * 85 * 3 and 0 <= start <= len(indices) - length,
            f"{name}: incomplete banks around the sword cut")
    surface = vertices[indices[start:start + length], :3]
    require(np.allclose(surface.min(0), [1.72, 5.243, 38.718], rtol=0, atol=.0002)
            and np.allclose(surface.max(0), [6.563, 5.243, 53.705], rtol=0, atol=.0002),
            f"{name}: raised or misplaced reflecting surface")
    a, b, c = surface.reshape(-1, 3, 3).transpose(1, 0, 2)
    area = np.cross(b - a, c - a)[:, 1] * .5
    require(np.all(area > .16) and 72.1 < area.sum() < 72.3,
            f"{name}: folded or interrupted reflecting surface")


FURNACES = {
    "golden_flame": ("medicineFire", (4.837, 10.487, -6.113), .567, .831),
    "black_smoke": ("furnaceSmoke", (4.37, 6.227, -10.13), .777, 1.317),
}


def check_furnace(name, doc, vertices, indices):
    """The fragment shader integrates to the opposite side of the box.
    A second shell, a reversed plane or a translated proxy counts a ray
    twice or starts it in front of the mouth. Inspect the shipped corners.
    """
    finish, origin, width, height = FURNACES[name]
    columns = [p for p in doc["parts"] if doc["materials"][p["material"]]["journeySurface"]
               in {"medicineFire", "furnaceSmoke"}]
    require(len(columns) == 1 and "track" not in columns[0] and columns[0]["indexCount"] == 36
            and doc["materials"][columns[0]["material"]]["journeySurface"] == finish,
            f"{name}: expected one stationary furnace column")
    check_volume(name, "furnace", vertices, indices, columns[0]["firstIndex"],
                 np.array(origin) + [0., height/2, 0.], [width, height, width])


def check_omen(doc, vertices, indices):
    tracks = doc["motion"]["tracks"]
    boxes = [p for p in doc["parts"] if doc["materials"][p["material"]]["journeySurface"] == "greyOmen"]
    require(len(boxes) == 1 and boxes[0]["indexCount"] == 36, "grey_omen: expected one volume")
    slot = boxes[0].get("track")
    require(type(slot) is int and 0 <= slot < len(tracks)
            and tracks[slot]["name"] == "Ren Xiaozhao | over the rail",
            "grey_omen: detached vapour")
    check_volume("grey_omen", "vapour", vertices, indices, boxes[0]["firstIndex"],
                 [-4.797, 5.481, -.113], [.883,.471,.883])


def check_deck_party(clip):
    tracks = {t["name"]: t for t in clip["tracks"]}
    require(all(type(p.get("track")) is int and 0 <= p["track"] < len(clip["tracks"])
                for p in clip["soles"]), "grey_omen: unbound shoe")
    require("Ren Xiaozhao | over the rail" in tracks and len(tracks) == len(clip["tracks"]),
            "grey_omen: missing carrier or repeated track")
    labels = [clip["tracks"][p["track"]]["name"] for p in clip["soles"]]
    require(sorted(labels) == sorted(["Chen | stance", "Wang Shouyi | feet"] * 2
                                    + [f"{actor} | sole {s:+}" for actor in ("Wang Debiao", "Ren Xiaozhao")
                                       for s in (-1, 1)]), "grey_omen: lost a pair of feet")
    t = np.arange(913) / 24
    a = np.clip(t-31.25, 0., 3.5)
    expected = np.column_stack((-2.47*a, 6.61*a-4.905*a*a, -.411*a))
    cloud = tracks["Ren Xiaozhao | over the rail"]
    motion = np.asarray(cloud["samples"])
    require(motion.shape == (913, 7)
            and np.max(np.abs(motion[:, :3] - expected)) < .00004
            and np.abs(motion[:, 3:6]).max() < .000001
            and not {"appearance", "uniformScale", "hemScale"}.intersection(cloud),
            "grey_omen: departure must clear the rail and continue below the clouds")
    for side in (-1, 1):
        step = np.asarray(tracks[f"Wang Debiao | sole {side:+}"]["samples"])[:, :3]
        require(step.shape == (913, 3), "grey_omen: incomplete deck walk")
        arrive = np.flatnonzero((step[1:, 1] < .0001) & (step[:-1, 1] > .001)) + 1
        require(np.array_equal(arrive, np.arange(323 if side == 1 else 334, 412, 22))
                and np.max(abs(step[:313])) < .00001 and np.max(abs(step[411:] - [0, 0, 3.117])) < .0001,
                "grey_omen: footfalls do not match the nine sounds on the planks")
        boot = np.asarray(tracks[f"Ren Xiaozhao | sole {side:+}"]["samples"])[:, :3]
        require(boot.shape == (913, 3) and np.max(abs(boot[:751])) < .0001 and np.min(boot[751:771, 1]) > .1
                and np.max(abs(boot[800:] - expected[800:])) < .0001,
                "grey_omen: early launch or a missing leg on the flight")


def check_volume(name, kind, vertices, indices, start, centre, size):
    require(0 <= start <= len(indices)-36, f"{name}: missing {kind} faces")
    corners = vertices[indices[start:start + 36]].reshape(12, 3, -1)
    half = .5 * np.array(size)
    local = (corners[:, :, :3] - centre) / half
    require(np.max(np.abs(np.abs(local) - 1)) < .00002, f"{name}: shifted {kind} rim")
    # Use the same octahedral fold as walkNormal. Interpolation across a
    # smoothed seam would discard the wrong side even on an outward face.
    xy = corners[:, :, 6:8]
    z = 1 - np.abs(xy).sum(axis=2, keepdims=True)
    folded = (1 - np.abs(xy[:, :, ::-1])) * np.where(xy >= 0, 1, -1)
    normal = np.concatenate((np.where(z < 0, folded, xy), z), axis=2)
    a, b, c = np.sign(local).transpose(1, 0, 2)
    direction = np.cross(b - a, c - a) * .25
    axes = np.concatenate([np.eye(3), -np.eye(3)])
    require(np.allclose(normal, direction[:, None, :], atol=.00001, rtol=0)
            and np.all((a * direction).sum(axis=1) == 1)
            and all(np.sum(np.all(direction == axis, axis=1)) == 2 for axis in axes),
            f"{name}: wrong {kind} face normals")
    for axis in axes:
        cover = local[np.all(direction == axis, axis=1)]
        centre = np.sign(cover).mean(axis=(0, 1))
        require(np.array_equal(centre, axis), f"{name}: duplicated half of a {kind} face")


def check_mirror_chart(doc, vertices, indices):
    panels = [p for p in doc["parts"] if doc["materials"][p["material"]]["journeySurface"] == "soulMirror"]
    require(len(panels) == 1 and "track" in panels[0]
            and doc["motion"]["tracks"][panels[0]["track"]]["name"] == "Baiyu | arm -1 | wrist",
            "Yang mirror left its handle")
    part = panels[0]
    first = part["firstIndex"]
    chart = 2 * vertices[indices[first:first+part["indexCount"]], 4:6] - 1
    radius = np.linalg.norm(chart, axis=1)
    a, b, c = chart.reshape(-1, 3, 2).transpose(1, 0, 2)
    u, v = b - a, c - a
    area = u[:, 1]*v[:, 0] - u[:, 0]*v[:, 1]
    require(radius.min() < .00001 and radius.max() <= 1.00001 and np.all(area > 0)
            and abs(.5 * area.sum() - np.pi) < .002, "Folded or incomplete Yang mirror chart")


def verify_unlettered(points):
    """The obverse and reverse use the same object chart. No other
    plane (ornament, inscription or emissive decal) is part of the slip."""
    uv = points[:, 4:6]
    chart = (points[:, (0, 2)] - [5.117, -12.137]) / [.0866, -.1783]
    require(np.max(np.abs(uv-chart)) < .00002 and np.allclose(np.ptp(uv, axis=0), 2, atol=.00001),
            "Jade slip: the material chart leaves the bevel")
    height = points[:, 1]
    require(np.min(height) >= 9.241 - .00001 and np.max(height) <= 9.263 + .00001,
            "Jade slip: expected a 22 mm bevel on the velvet")
    inside = np.max(np.abs(uv), axis=1) < .93
    require(inside.any() and set(np.rint(1000 * height[inside])) == {9241, 9263},
            "Jade slip: expected a plain face on both sides")


def verify_current(name, manifest, points, part):
    uv = points[:,4:6]
    require(name == "two_skies" and uv.min() >= 0 and uv.max() <= 1
            and set(np.unique(uv[:,1])) == {0,.5,1} and uv[:,0].min()==0 and uv[:,0].max()==1,
            f"{name}: incomplete tail, core or edge on sword current")
    if "track" not in part:
        return
    track = manifest["motion"]["tracks"][part["track"]]
    if track["name"].startswith(("Milky Way | arm ", "Tianlan | arm ")):
        tip = points[(uv[:,0]==1) & (uv[:,1]==.5),:3]
        require(len(tip)>0 and np.linalg.norm(tip-track["pivot"],axis=1).max()<.00002,
                f"{name}: current tip detached from its pivot")


def buffers(name, manifest):
    require(
        manifest["bufferEncoding"] == "zlib" and manifest["vertexStride"] == LAYOUT.itemsize,
        f"{name}: expected little-endian 40-byte v3 vertices",
    )
    count = manifest["vertexCount"]
    length = manifest["indexCount"]
    require(3 <= count <= 4_000_000 and 3 <= length <= 12_000_000 and length % 3 == 0, f"{name}: invalid counts")
    require(
        manifest["vertexFile"] == name + ".vertices" and manifest["indexFile"] == name + ".indices",
        f"{name}: swapped buffer names",
    )
    vertices = mesh_buffer(manifest, "vertex", count, LAYOUT)
    indices = mesh_buffer(manifest, "index", length, "<u4")
    values, tint = vertices["shape"], vertices["tint"]
    require(
        np.isfinite(values).all()
        and np.isfinite(tint).all()
        and not np.signbit(tint).any()
        and tint.max() <= 1
        and indices.max() < count,
        f"{name}: invalid vertex or index",
    )
    verify_charts(name, manifest, values, indices)
    if name in {"rain_stag", "sword_praise"}:
        check_wet_paving(name, manifest, values, indices)
    if name == "grey_omen":
        check_omen(manifest, values, indices)
    if name in FURNACES:
        check_furnace(name, manifest, values, indices)
    validate_shells(name, manifest, values, indices)
    if name == 'twin_manuals':
        verify_wall_return(manifest, values, indices)
    if name == "osaka_height":
        verify_roof(manifest, values, indices, tint)
    if name == "ember_arm":
        verify_regrowth(manifest, values, indices, tint)
    else:
        require("regrowth" not in manifest.get("motion", {}), f"{name}: unexpected limb chart")
    require(np.max(np.abs(values[:, 6:8])) <= 1.00001, f"{name}: invalid octahedral normal")
    for part in manifest["parts"]:
        material = manifest["materials"][part["material"]]
        start = part["firstIndex"]
        corners = indices[start:start + part["indexCount"]]
        if material["journeySurface"] in DRIFTING:
            verify_drift(f"{name}/{material['name']}", values[corners.reshape(-1, 3), 4:6])
        elif material["journeySurface"] == "riteCrack":
            require("anchor" not in part, f"{name}: the fracture pivots are in world space")
            verify_slate(name, material, values[corners], tint[corners])
        elif material["journeySurface"] == "spiritSight":
            require("anchor" not in part and not {"texture", "surfaceMap", "cutout"} & material.keys(),
                    f"{name}: talent threads need a stationary untextured chart")
            verify_sight_threads(name, values[np.unique(corners)])
        elif material["journeySurface"] == "nephrite" and name == "bare_scroll":
            require("track" not in part, "Jade slip: detached from its support")
            verify_unlettered(values[np.unique(corners)])
        elif material["journeySurface"] == "starCurrent":
            verify_current(name, manifest, values[np.unique(corners)], part)
        elif material["journeySurface"] == "leechRoot":
            slot=part.get("track")
            tracks=manifest["motion"]["tracks"]
            require(name=="zhenwu_array" and type(slot) is int and 0<=slot<len(tracks),
                    f"{name}: unbound seed roots")
            actor=tracks[slot]["name"].split(" | ")[0]
            seed=next((row for row in tracks if row["name"]==actor+" | swallow"),None)
            uv=values[corners,4:6]
            require(seed is not None and np.max(np.abs(uv[:,1]-seed["appearance"][2]-.01))<.0001
                    and 0<uv[:,0].min()<.017 and .96<uv[:,0].max()<1,
                    f"{name}: root growth and ingestion do not agree for {actor}")
        elif material["journeySurface"] in ("cinderWake","flyingEarth"):
            kind = material["journeySurface"]
            slot = part.get("track")
            tracks = manifest.get("motion", {}).get("tracks", [])
            expected = "Liyuan | gust" if kind=="cinderWake" else "Liyuan | soil"
            require(name=="returning_flame" and type(slot) is int and 0 <= slot < len(tracks)
                    and tracks[slot]["name"]==expected, f"{name}: unbound blast surface")
            positions=values[corners,:3]
            edge=tracks[slot]["pivot"]
            require(positions[:,0].min() > 7.29, f"{name}: front extends behind sword wall")
            if kind=="cinderWake":
                require(abs(positions[:,1].max()-edge[1]-1000/3)<.002,
                        f"{name}: pressure crest must be one hundred zhang")
            else:
                uv=values[corners,4:6].reshape(-1,3,2)
                require(uv.min()>=0 and uv.max()<=1 and np.ptp(uv,axis=1).max()<1e-7,
                        f"{name}: nonuniform debris phase")
        elif material["journeySurface"] == "celestialMap":
            slot = part.get("track")
            tracks = manifest.get("motion", {}).get("tracks", [])
            require(type(slot) is int and 0 <= slot < len(tracks), f"{name}: unbound relief")
            verify_star_chart(name, tracks[slot], values[np.unique(corners)])
        elif material["journeySurface"] == "rotorSweep":
            slot = part.get("track")
            tracks = manifest.get("motion", {}).get("tracks", [])
            uv = values[corners,4:6]
            require(name == "summit_post" and type(slot) is int and 0 <= slot < len(tracks)
                    and tracks[slot]["name"] in {"Lift rotor | shaft", "Tail rotor | shaft"}
                    and np.min(uv) >= 0 and np.max(uv) <= 1
                    and np.max(uv[:,0]) == 1 and np.min(uv[:,0]) == 0,
                    f"{name}: unbound rotor trail or invalid exposure")
        elif material["journeySurface"] == "ridgeGrass":
            blade = values[corners, 4:6].reshape(-1, 3, 2)
            require(name == "summit_post" and "anchor" not in part
                    and not {"texture", "surfaceMap", "cutout"} & material.keys()
                    and 0 == blade[:, :, 0].min() < .11 < blade[:, :, 0].max() < .37
                    and np.ptp(blade[:, :, 0], axis=1).min() > 0
                    and np.ptp(blade[:, :, 1], axis=1).max() == 0,
                    f"{name}: unrooted grass or crossed wind phases")
        elif material["journeySurface"] == "fineHair":
            require(part.get("anchor") == "sequence" and type(part.get("track")) is int
                    and not {"texture", "surfaceMap", "cutout"} & material.keys(),
                    f"{name}: a hair guide needs an untextured joint")
            verify_strips(values, tint, corners)
    if name in {"silent_news", "two_lamps"}:
        pile = [p for p in manifest["parts"] if not p.get("anchor")
                and manifest["materials"][p["material"]]["name"] == "Detail_lotusPile"]
        require(len(pile)==1, f"{name}: missing carpet surface")
        start = pile[0]["firstIndex"]
        ends = start + pile[0]["indexCount"]
        verify_rug(values[np.unique(indices[start:ends])])
    verify_coat(name, manifest, tint, indices)
    verify_aperture(name, manifest, values, indices)
    verify_lamp(name, manifest, values, indices)
    check_studies(manifest, values, indices)
    check_dialogue(manifest, values, indices)
    ao = values[:, 3]
    require(
        0 <= ao.min() and 0.1 < ao.max() <= 1 and np.count_nonzero(ao > 0.01) > 1000,
        f"{name}: missing contact bake",
    )
    for start in range(0, length, 300_000):
        faces = indices[start : start + 300_000].reshape(-1, 3)
        a, b, c = (values[idx, :3] for idx in faces.T)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        require(np.all(area > 1e-11), f"{name}: collapsed face near index {start}")
    profile = PathProfile(name)
    check_blade_support(profile, manifest, values, indices)
    check_terrain(profile, manifest, values, indices)
    check_static(profile, manifest, values, indices)
    if name == "yaochi_elixir":
        check_procession_views(manifest, values, indices)
    if "motion" in manifest:
        steps = sweep(profile, manifest, values, indices)
        print(f"{name}: {steps:,} joint poses checked at 48 Hz")
    return length


def check_native_take(name, doc):
    """The take is a pose on the published body. A shifted bind, an
    unrelated clip or a truncated row cannot silently become a static actor.
    """
    motion = doc.get("motion", {})
    require(("heroine" in motion) == (name in {"tianquan", "quiet_reply", "array_edge", "silent_peak", "spirit_sight", "crystal_crossing", "bait_plan", "held_answer", "needle_light", "stitched_turtle", "sword_praise", "grey_omen"}), f"{name}: misplaced staged character")
    if "heroine" not in motion:
        return
    source = APP / "Resources/LiQingran3D/liqingran.rig.json"
    entry = motion["heroine"]
    clip = entry["clip"]
    require(entry["rigSHA256"] == digest(source), f"{name}: changed skeleton")
    gate = name == "tianquan"
    title, count = {
        "tianquan": ("gate_recovery", 163), "quiet_reply": ("quiet_reply", 241), "array_edge": ("array_edge", 481),
        "silent_peak": ("silent_peak", 481), "spirit_sight": ("spirit_sight", 481),
        "crystal_crossing": ("crystal_crossing", 481), "held_answer": ("held_answer", 481),
        "stitched_turtle": ("stitched_turtle", 481),
        "sword_praise": ("sword_praise", 481),
        "grey_omen": ("grey_omen", 913),
        "needle_light": ("needle_light", 481),
        "bait_plan": ("bait_plan", 481)
    }[name]
    require(("marks" in entry) == (name=="array_edge"), f"{name}: missing or unexpected path")
    require(clip["name"] == title and clip["fps"] == 24 and len(clip["frames"]) == count,
            f"{name}: missing or truncated armature clip")
    sewing = name == "needle_light"
    seated = name == "crystal_crossing" or sewing
    require(("costume" in entry) == seated, f"{name}: missing or unexpected seated garment")
    x,y,z = entry["origin"]
    if seated:
        validate_silk(source.parent, entry["costume"])
    if sewing:
        placed = np.linalg.norm(np.array([x,y,z]) - [4.417,1.998,-13.417]) < .0002 and abs(entry["facing"]) < .0002
    elif seated:
        placed = np.linalg.norm(np.array([x,y,z]) - [6.017,18.998,-106.117]) < .0002 and abs(entry["facing"]+np.pi/2)<.0002
    elif gate:
        placed = -7 <= x <= -4 and -5 <= z <= -3 and abs(y - 2.731) < .003 and 2.1 <= entry["facing"] <= 2.5
    elif name == "bait_plan":
        placed = np.linalg.norm(np.array([x,y,z]) - [4.217, 17.241, -12.417]) < .0002 and abs(entry["facing"]) < .0002
    elif name == "grey_omen":
        placed = np.linalg.norm(np.array([x,y,z]) - [-4.831,3.41,2.511]) < .0002 and abs(entry["facing"]-.241)<.0002
    elif name == "sword_praise":
        placed = np.linalg.norm(np.array([x,y,z]) - [3.971,5.243,41.313]) < .0002 and abs(entry["facing"]-np.pi)<.0002
    elif name == "stitched_turtle":
        placed = np.linalg.norm(np.array([x,y,z]) - [4.108,1.917,-13.171]) < .0002 and abs(entry["facing"]) < .0002
    elif name == "held_answer":
        placed = np.linalg.norm(np.array([x,y,z]) - [3.73,9.855,-13.417]) < .0002 and abs(entry["facing"]) < .0002
    elif name == "spirit_sight":
        placed = np.linalg.norm(np.array([x,y,z]) - [4.257,19.21,-1.437]) < .0002 and abs(entry["facing"]-np.pi)<.0002
    elif name == "silent_peak":
        placed = np.linalg.norm(np.array([x,y,z]) - [4.037,23.671,-1.513]) < .0002 and abs(entry["facing"]-np.pi)<.0002
    elif name == "array_edge":
        placed = np.linalg.norm(np.array([x,y,z]) - [3.871,18.67,-.433]) < .0002 and abs(entry["facing"]-np.pi)<.0002
        path = np.asarray(entry["marks"])
        require(path.shape==(count,3) and np.isfinite(path).all(), f"{name}: incomplete marks")
        run = path[:,2]-z
        step = np.diff(run)
        require(np.max(np.abs(path[:,:2]-[x,y])) < .0002 and np.max(np.abs(run[:132]))<.0002
                and np.max(np.abs(run[292:]-8*1.064))<.0002 and step.min()>=-.00001 and step.max()<=.061
                and step[141:282].min()>.048, f"{name}: discontinuous exit")
    else:
        placed = np.linalg.norm(np.array([x,y,z]) - [3.73,6.37,-6.131]) < .0002 and abs(entry["facing"]) < .0002
    require(placed, f"{name}: wrong actor mark")
    bones = read(source)["bones"]
    rest = np.asarray([bone["rest"]["translation"] for bone in bones])
    offset = np.asarray([[q["translation"] for q in frame] for frame in clip["frames"]])
    rot = np.asarray([[q["rotation"] for q in frame] for frame in clip["frames"]])
    require(offset.shape == (count,len(bones),3) and rot.shape == (count,len(bones),4)
            and np.isfinite(offset).all() and np.isfinite(rot).all()
            and np.max(np.abs(np.linalg.norm(rot,axis=2)-1)) <= .0001
            and np.min(np.abs((rot[1:]*rot[:-1]).sum(axis=2))) > .92
            and np.max(np.linalg.norm(np.diff(offset,axis=0),axis=2)) < .12,
            f"{name}: broken take or discontinuous joint")
    if name == "spirit_sight" or sewing:
        from hand_pivots import pivot_locations
        expected = pivot_locations(source.parents[1], bones, rot, sewing=sewing)
    else:
        expected = np.broadcast_to(rest, offset.shape)
    require(np.linalg.norm(offset[:,1:] - expected[:,1:],axis=2).max() < .0002
            and np.linalg.norm(offset[-1,0] - ([0,.301,0] if seated else rest[0])) < .0002
            and np.max(np.abs(offset[:,0,0])) < .08
            and np.max(np.abs(offset[:,0,2])) < .51,
            f"{name}: changed bone lengths or displaced root")
    if sewing:
        require(np.max(np.linalg.norm(offset[:,0] - [0,.301,0], axis=1)) < .0002,
                f"{name}: lifted from seat")
    elif seated:
        validate_breath(rot, offset)
    elif gate:
        require(.52 <= offset[:,0,1].min() < .55 and offset[:,0,1].max() <= 1.04, f"{name}: missing fall")
    elif name == "sword_praise":
        sway = offset[:, 0] - rest[0]
        reach = np.linalg.norm(sway, axis=1)
        require(reach.max() < .063 and max(reach[:71].max(), reach[437:].max()) < .0002
                and np.linalg.norm(np.diff(sway, axis=0), axis=1).max() * clip['fps'] < .1
                and sway[114, 0] > .055 and sway[177, 0] < -.047
                and sway[249, 0] > .04 and sway[321, 0] < -.034
                and sway[321, 2] < -.029, f"{name}: lost a weight transfer or the lean into the question")
    elif name == "array_edge":
        distance = np.linalg.norm(offset[:,0]-rest[0],axis=1)
        require(np.max(distance) < .063 and max(np.max(distance[:132]),np.max(distance[292:])) < .0002,
                f"{name}: unsupported gait")
    else:
        require(np.linalg.norm(offset[:,0]-rest[0],axis=1).max() < .0002, f"{name}: moving root")


def check_grade(profile, joint, centre, axis):
    direction = -1 if joint["name"].startswith("Zhang |") else 1
    side = 1 if joint["name"].endswith("+1") else -1
    pivot = np.asarray(joint["pivot"])
    fit = [.107 * side * direction, .006, .037 * direction]
    require(np.linalg.norm(axis - [0, direction]) < .0001 and np.linalg.norm(centre - pivot - fit) < .0001,
            "yaochi_garden: invalid shoe fitting")
    rot, shift = frames(joint)
    run = -(pivot[2] + np.asarray(joint["samples"])[:, 2])
    sole = rot[::2] @ centre + shift[::2]
    distance = -sole[:, 2]
    def level(y):
        require(np.min(y) >= profile.d[0] + .34 and np.max(y) <= profile.d[-1] - .34,
                "yaochi_garden: sole outside the scene")
        return np.interp(y, profile.d, profile.z)
    grade = (level(run + .167) - level(run - .091)) / .258
    normal = np.stack((np.zeros_like(run), np.ones_like(run), grade), axis=1)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    gap = sole[:, 1] - level(distance)
    require(np.max(np.linalg.norm(rot[::2, :, 1] - normal, axis=1)) < .0001
            and np.max(np.linalg.norm(rot[::2, :, 0] - [1, 0, 0], axis=1)) < .0001
            and np.min(gap) >= -.0001 and np.max(gap) <= .078,
            "yaochi_garden: tilted or displaced shoe")


PAUSE_FRAMES = {
    "dragon_lake": (108, 246, 372,),
    "soul_bloom": (222,),
    "summit_post": (192,),
    "array_edge": (300,),
    "silent_peak": (198,),
    "intercept": (180,),
    "returned_gift": (132, 228,),
    "star_chart": (312,),
    "auction": (180,),
    "spirit_sight": (174, 330,),
    "reversed_rite": (204,),
    "ember_arm": (168, 330,),
    "osaka_height": (228,),
    "soul_edge": (216,),
    "dragon_breath": (168,),
    "ghost_disc": (228,),
    "hidden_sign": (288,),
    "closed_city": (240,),
    "broken_illusion": (240,),
    "crystal_crossing": (228,),
    "zhenwu_array": (432,),
    "golden_flame": (312,),
    "rain_stag": (360,),
    "grey_omen": (432,),
    "soul_visit": (192,), "roving_healers": (174,), "sword_tomb": (177,),
    "council": (198,), "yaochi_elixir": (180,),
}


def check_landing(profile, joint, centre, tick):
    """Both feet settle before the player-controlled hold. Sample through
    the adjacent half ticks, independent of the scene author's keyframes."""
    rotations,shift=frames(joint)
    require(0<tick<len(joint["samples"])-1,"Missing landing frames")
    window=slice(2*tick-2,2*tick+3)
    soles=rotations[window]@centre+shift[window]
    d=-soles[:,2]
    floor=np.interp(d,profile.d,profile.z)
    require(d.min()>=profile.d[0] and d.max()<=profile.d[-1] and
            np.max(np.abs(soles[:,1]-floor))<.0013 and
            np.max(np.linalg.norm(soles-soles[2],axis=1))<.0001,
            f"{joint['name']}: moving or lifted sole at player hold")


def check_arrivals(clip):
    """A level foot hits first. Its partner follows four ticks later.
    Only the leading visitor rolls, and only with the sword's impact.
    """
    marks = clip["soles"]
    require(len(marks) == 10, "rain_stag: expected five pairs of soles")
    visitors = (("Li Buyi", 90, 1), ("Kunlun West", 96, -1),
                ("Kunlun East", 103, 1), ("Kunlun Rear", 111, -1))
    pairs = {
        f"{who} | sole {side:+}": (when + (4 if side == last else 0), who == "Li Buyi")
        for who, when, last in visitors for side in (-1, 1)
    }
    tick = np.arange(841)
    phase = np.clip((tick - 636) / 22, 0, 1)
    pitch = 1.377 * phase**2 * (3 - 2*phase) + .071 * np.sin(np.pi * np.clip((tick - 658) / 7, 0, 1))
    for mark in marks:
        index = mark.get("track")
        require(type(index) is int and 0 <= index < len(clip["tracks"]), "rain_stag: unbound sole")
        joint = clip["tracks"][index]
        name = joint["name"]
        if name == "Wang Shouyi | feet":
            continue
        require(name in pairs and len(joint["samples"]) == len(tick), f"rain_stag: unexpected foot {name}")
        contact, swept = pairs.pop(name)
        angle = pitch if swept else np.zeros_like(pitch)
        target = np.column_stack((np.sin(angle/2), np.zeros((len(angle), 2)), np.cos(angle/2)))
        data = np.asarray(joint["samples"])[:, 3:]
        require(np.all(abs(np.sum(target * data, axis=1)) > .999999), f"rain_stag: incorrect rotation of {name}")
        r, t = frames(joint)
        p = r[::2] @ np.array(mark["centre"]) + t[::2]
        grounded = (tick >= contact) & (tick <= (636 if swept else 840))
        require(abs(p[contact, 1] - 5.24351) < .00017 and p[:, 1].min() >= 5.24323
                and np.max(np.linalg.norm(p[grounded] - p[contact], axis=1)) < .00017
                and np.all(p[~grounded, 1] > p[contact, 1] + .001), f"rain_stag: lost landing of {name}")
    require(not pairs, "rain_stag: missing an arrival")


def check_soles(name, clip):
    marks = clip["soles"]
    require(isinstance(marks, list) and 1 <= len(marks) <= 24, f"{name}: invalid number of sole marks")
    if name == "rain_stag":
        check_arrivals(clip)
    if name == "grey_omen":
        check_deck_party(clip)
    sloped = PathProfile(name) if name == "yaochi_garden" else None
    stopped = PathProfile(name) if name == "yaochi_elixir" else None
    if stopped:
        require(len(marks) == 10 and all("track" in m for m in marks),
                "yaochi_elixir: expected five pairs of shoes")
    required = {f"{a} | sole {s:+}" for a in ("Zhang", "Yuyao") for s in (-1, 1)}
    if sloped:
        require(len(marks) == len(required), f"{name}: expected two pairs of shoes")
    for item in marks:
        centre = np.asarray(item["centre"], dtype=float)
        axis = np.asarray(item["forward"], dtype=float)
        require(centre.shape == (3,) and axis.shape == (2,)
                and np.linalg.norm(centre) < 1000 and .77 < np.linalg.norm(axis) < 1.3,
                f"{name}: invalid shoe frame")
        if "track" in item:
            i = item["track"]
            require(type(i) is int and 0 <= i < len(clip["tracks"]), f"{name}: missing shoe track")
            joint = clip["tracks"][i]
            fading = (name == "ember_arm" and joint["name"] == "Oni | station"
                      and joint.get("appearance") == [0, 0, 16.431, 17.11])
            require("hemScale" not in joint and ("appearance" not in joint or fading), f"{name}: invalid shoe track")
            if stopped:
                for tick in PAUSE_FRAMES[name]:
                    check_landing(stopped, joint, centre, tick)
            if sloped:
                require(joint["name"] in required, f"{name}: missing or duplicate shoe")
                required.remove(joint["name"])
                check_grade(sloped, joint, centre, axis)
            elif name == "rain_stag" and joint["name"].startswith("Li Buyi | sole "):
                # The full rotation is fixed by the calibrated airborne arc above.
                require(abs(axis[1]) > .99, "rain_stag: boot chart rotated away from landing")
            else:
                require((np.sum(np.square(np.asarray(joint["samples"])[:, [3,5]]), axis=1) < .0005).all(),
                        f"{name}: ungrounded shoe")
    if sloped:
        require(not required, f"{name}: missing shoe")
    if stopped:
        pairs = {(m["track"], tuple(m["centre"])) for m in marks}
        require(len(pairs) == len(marks), f"{name}: repeated sole at player hold")


def validate_seams(doc):
    """A prop may swing freely. A fitted part is already driven by its
    joint; wind based on each UV island tears the seam on that joint."""
    garment_joints = {"upper", "lower", "wrist", "chest", "waist", "feet", "stance", "seat", "flight"}
    for part in doc["parts"]:
        if "track" not in part:
            continue
        material = doc["materials"][part["material"]]
        if material["journeySurface"] not in {"silk", "flags"}:
            continue
        track = doc["motion"]["tracks"][part["track"]]["name"]
        require(track.rsplit(" | ", 1)[-1] not in garment_joints,
                f"{doc['route']}: unbound wind on fitted joint {track} / {material['name']}")


def check_motion(name, doc, expected):
    require(("motion" in doc) == expected, f"{name}: missing or unexpected keyframes")
    for part in doc["parts"]:
        require(("track" in part) == (part.get("anchor") == "sequence"), f"{name}: invalid bone binding")
    if not expected:
        return
    clip = doc["motion"]
    focus = np.asarray(clip["focus"])
    tracks = clip["tracks"]
    require(
        clip["fps"] == 24 and 0.1 <= clip["radius"] <= 150 and focus.shape == (3,) and np.linalg.norm(focus) < 1000,
        f"{name}: invalid animation clock or shadow projection",
    )
    require(
        1 <= len(tracks) <= 64
        and len({track["name"] for track in tracks}) == len(tracks)
        and {part["track"] for part in doc["parts"] if "track" in part} == set(range(len(tracks))),
        f"{name}: unused or missing motion tracks",
    )
    data = np.asarray([track["samples"] for track in tracks], dtype=float)
    pivot = np.asarray([track["pivot"] for track in tracks], dtype=float)
    require(
        pivot.shape == (len(tracks), 3) and (np.linalg.norm(pivot, axis=1) < 1000).all(),
        f"{name}: invalid joint centres",
    )
    require(
        data.ndim == 3
        and data.shape[2] == 7
        and 2 <= data.shape[1] <= 961
        and 0 <= clip["still"] < data.shape[1]
        and np.isfinite(data).all(),
        f"{name}: bad motion channels",
    )
    if data.shape[1] > 481:
        validate_extended_cast(name, doc, data.shape[1])
    validate_size(name, clip)
    ambient = []
    for location, prefix in (("soul_visit", "Kitchen | "), ("quiet_reply", "Carp | ")):
        group = [i for i, track in enumerate(tracks) if track["name"].startswith(prefix)]
        require((name == location) == bool(group), f"{name}: wrong ambient cast for {prefix}")
        ambient.extend(group)
    if ambient:
        indices = clip.get("ambientTracks")
        require(isinstance(indices, list) and all(type(i) is int for i in indices)
                and indices == ambient and len(indices) < len(tracks), f"{name}: invalid ambient set")
        for i in indices:
            require(not {"appearance", "hemScale"}.intersection(tracks[i]), f"{name}: nonrigid cycle")
            first, last = data[i, 0], data[i, -1]
            require(np.linalg.norm(first[:3] - last[:3]) < .0001
                    and min(np.linalg.norm(first[3:] - last[3:]), np.linalg.norm(first[3:] + last[3:])) < .0001,
                    f"{name}: cycle does not close on {tracks[i]['name']}")
    else:
        require("ambientTracks" not in clip, f"{name}: unexpected background animation")
    for track in tracks:
        require(1 <= len(track["name"].encode("utf-8")) <= 128, f"{name}: invalid track label")
        if "hemScale" in track:
            folds=np.asarray(track["hemScale"],dtype=float)
            require(folds.shape==(data.shape[1],) and np.isfinite(folds).all()
                    and folds.min()>=.22 and folds.max()<=1.18 and abs(folds[clip["still"]]-1)<.0001
                    and np.allclose(track["samples"],[0,0,0,0,0,0,1],atol=1e-5,rtol=0),
                    f"{name}: invalid hem contraction")
        if "appearance" in track:
            a, b, c, d = track["appearance"]
            end = (data.shape[1] - 1) / clip["fps"]
            require(
                0 <= a <= b < c <= d <= end and (a < b or a == 0) and (c < d or d == end),
                f"{name}: invalid appearance",
            )
    q = data[:, :, 3:]
    require(
        np.allclose(np.linalg.norm(q, axis=2), 1, atol=0.0001)
        and (np.linalg.norm(data[:, :, :3], axis=2) <= 300).all(),
        f"{name}: nonrigid animation",
    )
    if name == "lingxi_storm":
        strike = doc["lighting"]["breach"][3]
        require(strike < (data.shape[1] - 1) / clip["fps"], "The wave never reaches the cloud bank")
    if name in {"yaochi_garden","yaochi_elixir","soul_lamp","parting_bank","returning_flame","muted_jade","rain_stag","grey_omen"}:
        require("soles" in clip, f"{name}: missing shoes")
    if "soles" in clip:
        check_soles(name, clip)
    if name == "dead_site":
        require(len(clip.get("soles", [])) == 14, "The two agents, puppet and four bystanders need shoe contacts")
    reference = data[:, clip["still"], :]
    require(np.allclose(reference[:, :6], 0, atol=0.0001), f"{name}: atlas frame is not the reference pose")
    require(np.any(abs(data[:, :, :6]) > 0.001), f"{name}: no joint moves")
    # Discontinuities larger than 90 degrees between two film frames are
    # either a flipped interpolation or a prop teleport, both visible in play.
    delta = abs((q[:, 1:] * q[:, :-1]).sum(axis=2))
    require((delta > np.sqrt(0.5)).all(), f"{name}: discontinuous angular motion")


REPLAY_NOTES = {
    "soul_bloom": ("soul_bloom.roots", "soul_bloom.cocoon",),
    "hunt_briefing": ("hunt_briefing.chart",),
    "summit_post": ("summit_post.flight", "summit_post.entrance",),
    "quiet_reply": ("quiet_reply.reply",),
    "array_edge": ("array_edge.hilt", "array_edge.siege",),
    "silent_peak": ("silent_peak.eyelash", "silent_peak.stillness",),
    "intercept": ("intercept.news", "intercept.smile",),
    "dragon_lake": ("dragon_lake.chain", "dragon_lake.seal", "dragon_lake.order", "dragon_lake.eddy",),
    "returned_gift": ("returned_gift.breath", "returned_gift.consider", "returned_gift.porcelain",),
    "star_chart": ("star_chart.vault", "star_chart.palm",),
    "auction": ("auction.cost", "auction.decision",),
    "spirit_sight": ("spirit_sight.fist", "spirit_sight.threads", "spirit_sight.nose",),
    "reversed_rite": ("reversed_rite.seal", "reversed_rite.offer",),
    "ember_arm": ("ember_arm.ashes", "ember_arm.scars", "ember_arm.blow",),
    "osaka_height": ("osaka_height.cracks", "osaka_height.outlook",),
    "soul_visit": ("soul_visit.walk", "soul_visit.parting",),
    "pepper_memory": ("pepper_memory.taste",),
    "roving_healers": ("roving_healers.journey", "roving_healers.fee",),
    "hidden_errand": ("hidden_errand.question",),
    "strange_ingredient": ("strange_ingredient.parcel",),
    "jiange_assembly": ("jiange_assembly.welcome",),
    "lost_disciple": ("lost_disciple.choice",),
    "sky_trace": ("sky_trace.restraint",),
    "phoenix_litter": ("phoenix_litter.curtain",),
    "yaochi_elixir": ("yaochi_elixir.procession", "yaochi_elixir.scent"),
    "council": ("council.bottle", "council.awakening"),
    "sword_tomb": ("sword_tomb.request", "sword_tomb.startle"),
    "sect_standoff": ("sect_standoff.return",),
    "ruins": ("ruins.cells",),
    "soul_edge": ("soul_edge.recoil", "soul_edge.missing",),
    "dragon_breath": ("dragon_breath.tablet", "dragon_breath.spirit",),
    "jade_report": ("jade_report.question",),
    "ghost_disc": ("ghost_disc.request", "ghost_disc.disc",),
    "vacant_court": ("vacant_court.owner",),
    "wall_strike": ("wall_strike.strike",),
    "yang_mirror": ("yang_mirror.mirror",),
    "hidden_sign": ("hidden_sign.offer", "hidden_sign.conceal",),
    "immortal_array": ("immortal_array.below",),
    "silent_news": ("silent_news.awake",),
    "closed_city": ("closed_city.tale", "closed_city.cry",),
    "broken_illusion": ("broken_illusion.cut", "broken_illusion.search",),
    "two_lamps": ("two_lamps.rise",),
    "jade_boxes": ("jade_boxes.open",),
    "one_use": ("one_use.exit",),
    "twin_manuals": ("twin_manuals.pass",),
    "four_patients": ("four_patients.first",),
    "crystal_crossing": ("crystal_crossing.glass", "crystal_crossing.again",),
    "spring_witness": ("spring_witness.lean",),
    "two_skies": ("two_skies.awe",),
    "moon_rescue": ("moon_rescue.lids",),
    "held_answer": ("held_answer.ask",),
    "bait_plan": ("bait_plan.boast",),
    "bare_scroll": ("bare_scroll.tablet",),
    "soul_lamp": ("soul_lamp.trial",),
    "inverted_pool": ("inverted_pool.floor",),
    "parting_bank": ("parting_bank.vanish",),
    "river_pass": ("river_pass.sword",),
    "returning_flame": ("returning_flame.fist",),
    "muted_jade": ("muted_jade.aside",),
    "zhenwu_array": ("zhenwu_array.order", "zhenwu_array.elders",),
    "needle_light": ("needle_light.fold",),
    "black_tide": ("black_tide.tide",),
    "roof_watch": ("roof_watch.earlier",),
    "black_saber": ("black_saber.scar",),
    "scarred_gate": ("scarred_gate.return",),
    "qingfeng_visit": ("qingfeng_visit.welcome",),
    "unfamiliar_jade": ("unfamiliar_jade.look",),
    "night_dispatch": ("night_dispatch.pass",),
    "street_supper": ("street_supper.talk",),
    "quiet_mirror": ("quiet_mirror.hear",),
    "golden_flame": ("golden_flame.learn", "golden_flame.flame",),
    "black_smoke": ("black_smoke.steam",),
    "chorus": ("chorus.sound",),
    "elder_warning": ("elder_warning.elder",),
    "closed_week": ("closed_week.week",),
    "stitched_turtle": ("stitched_turtle.ask",),
    "unraised_hand": ("unraised_hand.wait",),
    "rain_stag": ("rain_stag.high", "rain_stag.junior",),
    "sword_praise": ("sword_praise.pair",),
    "grey_omen": ("grey_omen.pause", "grey_omen.wang",),
    "yaochi_cell": ("yaochi_cell.look",),
    "yaochi_furnace": ("yaochi_furnace.dust",),
    "dan_ruins": ("dan_ruins.thanks",),
    "lingxi_storm": ("lingxi_storm.flute",),
    "yaochi_garden": ("yaochi_garden.visit",),
    "rosy_cliff": ("rosy_cliff.wounded",),
}


def validate_extended_cast(name,doc,count):
    """The full cast can continue into a second bounded take. The last
    sample of the first camera is also the first of the second camera."""
    parts=replay_lengths(count,PAUSE_FRAMES.get(name,()))
    lenses=doc.get("replays",[])
    require(len(parts)==len(lenses)==2 and max(parts)<=481
            and len(REPLAY_NOTES.get(name,()))==2,
            f"{name}: an extended performance needs two bounded takes")
    require(all(isinstance(m,dict) and isinstance(m.get("samples"),list)
                and len(m["samples"])==limit for m,limit in zip(lenses,parts,strict=True))
            and lenses[0]["samples"][-1]==lenses[1]["samples"][0],
            f"{name}: camera cut across the shared hold")


def replay_lengths(frames, pauses):
    """Count the shared pose in both cameras, never bridge a discarded frame."""
    boundaries = (0, *pauses, frames - 1)
    require(all(type(v) is int for v in boundaries), "Nonintegral replay tick")
    counts = tuple(stop - start + 1 for start, stop in pairwise(boundaries))
    require(all(n >= 2 for n in counts), "Non-increasing replay boundary")
    return counts


def validate_replay(name, doc, items):
    """Each moving inspection covers its own interval of the cast clock.
    Only the held boundary frame is shared between successive notes.
    """
    notes = REPLAY_NOTES.get(name, ())
    require(("replays" in doc) == bool(notes) and "replay" not in doc, f"{name}: missing or unbound playback camera")
    if not notes:
        return
    cameras = doc["replays"]
    require(isinstance(cameras, list) and len(cameras) == len(notes), f"{name}: missing or repeated camera")
    frames = len(doc["motion"]["tracks"][0]["samples"])
    counts = replay_lengths(frames, PAUSE_FRAMES.get(name, ()))
    require(len(counts) == len(notes), f"{name}: mismatched replay intervals")
    for data, note, count in zip(cameras, notes, counts, strict=True):
        require(isinstance(data, dict) and data.get("note") == note, f"{name}: wrong replay prompt")
        validate_take(name, data, note, count, items)


def validate_take(name, data, note, frames, items):
    """Use wire precision and include the closest approach to vertical
    between consecutive samples.
    """
    source = next((item for item in items if item["dialogue"] == note), None)
    require(source is not None, f"{name}: no station for camera")
    station = np.array([source["position"][a] for a in "xyz"], dtype="f")
    values = np.asarray(data["samples"], dtype="f")
    require(values.shape == (frames, 7) and 2 <= frames <= 481 and np.isfinite(values).all(),
            f"{name}: invalid camera clock or sample")
    eye, target, fov = values[:, :3], values[:, 3:6], values[:, 6]
    require(np.linalg.norm(eye - station, axis=1).max() <= source["radius"] + 6
            and np.linalg.norm(eye, axis=1).max() < 1000 and np.linalg.norm(target, axis=1).max() < 1000
            and fov.min() >= 10 and fov.max() <= 120, f"{name}: invalid replay eye or zoom")
    sight = target - eye
    flat = sight[:, [0, 2]]
    delta = np.diff(flat, axis=0)
    square = np.sum(delta * delta, axis=1)
    u = np.divide(-np.sum(flat[:-1]*delta, axis=1), square, out=np.zeros_like(square), where=square > 0)
    nearest = flat[:-1] + np.clip(u, 0, 1)[:, None] * delta
    lengths = np.linalg.norm(sight, axis=1)
    require(np.linalg.norm(nearest,axis=1).min() > .42 and lengths.max() < 98 and lengths.min() > .42,
            f"{name}: invalid replay direction")
    forward = sight/lengths[:, None]
    require(np.linalg.norm(np.diff(eye,axis=0),axis=1).max() < .14 and abs(np.diff(fov)).max() < 2
            and (forward[1:] * forward[:-1]).sum(axis=1).min() > .988, f"{name}: cut in replay camera")


MOVING_LENSES = {
    **{f"unraised_hand.{note}": "Wang Shouyi | stride" for note in ("wait", "pace", "again", "tide")},
    "night_dispatch.pass": "Courier | bank",
    "night_dispatch.wind": "Courier | bank",
    "night_dispatch.signal": "Wang Shouyi | arm +1 | wrist",
    "night_dispatch.listen": "Wang Shouyi | neck",
}


def validate_inspections(name, shots, items, motion=None):
    required = INSPECTIONS.get(name, set())
    if shots is None:
        require(not required, f"{name}: missing study cameras")
        return
    require(isinstance(shots, list) and len(shots) == len(required) > 0, f"{name}: wrong study camera count")
    require({row["note"] for row in shots} == required, f"{name}: unknown or duplicate camera")
    for row in shots:
        item = next((x for x in items if x["dialogue"] == row["note"]), None)
        require(item is not None, f"{name}: view without a note")
        carrier = MOVING_LENSES.get(row["note"])
        require(row.get("mount") == carrier, f"{name}: inspection on the wrong joint")
        if carrier:
            tracks = motion["tracks"] if motion else []
            match = [i for i, track in enumerate(tracks) if track["name"] == carrier]
            require(len(match) == 1, f"{name}: missing or repeated inspection mount")
            index = match[0]
            require(not any(k in tracks[index] for k in ("appearance", "hemScale", "uniformScale"))
                    and index not in motion.get("ambientTracks", ()),
                    f"{name}: inspection needs a rigid chapter track")
        origin = np.array([item["position"][a] for a in "xyz"])
        lens = row["fieldOfView"]
        require(10 <= lens <= 120, f"{name}: invalid lens")
        eye, target = (np.array(row[k], dtype="f") for k in ("eye", "target"))
        for p in (eye, target):
            require(
                p.shape == (3,) and np.linalg.norm(p - origin) <= item["radius"] + 6, f"{name}: misplaced study"
            )
        axis = target - eye
        require(np.hypot(axis[0], axis[2]) > 1.0e-4 * np.linalg.norm(axis), f"{name}: degenerate study camera")


def validate_lighting(name, rig):
    """Mirror the specialisation and physical ranges the Metal pass reads."""
    sources = rig["lamps"]
    require(len(sources) <= 192, f"{name}: too many lights")
    if sources:
        values = np.asarray(sources, dtype=float)
        require(
            values.shape == (len(sources), 4)
            and np.isfinite(values).all()
            and (abs(values[:, :3]) <= 1000).all()
            and (0.01 <= values[:, 3]).all()
            and (values[:, 3] <= 180).all(),
            f"{name}: invalid lamps",
        )
    require(("breach" in rig) == (name == "lingxi_storm"), f"{name}: misplaced cloud fracture")
    if "breach" in rig:
        plane = np.asarray(rig["breach"], dtype=float)
        require(
            plane.shape == (4,) and np.isfinite(plane).all()
            and abs(np.linalg.norm(plane[:3]) - 1) < .0001 and .1 <= plane[3] <= 20,
            f"{name}: invalid cut plane or time",
        )
    require(("swell" in rig) == (name == "gale"), f"{name}: inconsistent sea state")
    if "swell" in rig:
        require(0.01 <= rig["swell"] <= 1.0, f"{name}: invalid swell")
    above_clouds = name in {"grey_omen", "sky_barge"}
    capped = above_clouds or name == "immortal_array"
    needs_bank = capped or name in {
        "sword_mist", "pingxi_flight", "lingxi", "dan_ruins",
        "yaochi_garden", "lingxi_storm", "yaochi_elixir", "silent_peak",
    }
    require(
        ("mistBank" in rig) == needs_bank,
        f"{name}: inconsistent mist volume",
    )
    require(("mistCeiling" in rig) == capped, f"{name}: inconsistent mist ceiling")
    if "mistCeiling" in rig:
        low, high = rig["mistCeiling"]
        require("mistBank" in rig and -1000 <= low < high <= 1000 and high - low >= 0.1,
                f"{name}: invalid height ramp")
    if "mistBank" in rig:
        near, far, edge, extinction = rig["mistBank"]
        require(
            -1000 <= near < far <= 1000
            and 0.1 <= edge <= 100
            and far - near >= 2 * edge
            and 0.001 <= extinction <= 2,
            f"{name}: invalid bank",
        )
        if above_clouds:
            require(near + edge < -32 and far - edge > 33 and low < 0 and -11 < high < 3.41,
                    f"{name}: cloud bank misses the crossing or covers the deck")
    if "landmarkCount" in rig:
        count = rig["landmarkCount"]
        require(
            type(count) is int and 1 <= count <= min(4, len(rig["lamps"])), f"{name}: invalid fixed lamp budget"
        )
    if "lampColors" in rig:
        colors = np.asarray(rig["lampColors"], dtype=float)
        require(
            colors.shape == (len(rig["lamps"]), 3)
            and np.isfinite(colors).all()
            and ((colors >= 0) & (colors <= 4)).all(),
            f"{name}: invalid local light palette",
        )


def check(name, kinds):
    doc = read(WALK / (name + ".runtime.json"))
    project = MODELS / (name + ".blend")
    require(
        doc["version"] == 3 and doc["route"] == name and doc.get("shaded") is True,
        f"{name}: preview or wrong stage",
    )
    require(doc["sourceRouteSHA256"] == digest(route_file(name)), f"{name}: refit stations")
    require(doc["sourceBlendSHA256"] == digest(project), f"{name}: stale .blend export")
    require(doc["sourceAtlasSHA256"] == digest(ATLAS / (name + ".usdc")), f"{name}: wrong USD stage")
    require(doc["sky"] == name + ".sky.png", f"{name}: wrong panorama")
    tile(ATLAS, doc["sky"])
    check_motion(name, doc, "sequence" in ANCHORS.get(name, set()))
    if name == "soul_edge":
        check_edge(doc["motion"])
    elif name == "dragon_breath":
        check_flow(doc["motion"])
    elif name == "jade_report":
        hearing(doc)
    elif name == "ghost_disc":
        heirloom(doc)
    elif name in CHECKS:
        CHECKS[name](doc)
    rig = doc["lighting"]
    validate_lighting(name, rig)
    if "inspections" in doc or name in INSPECTIONS or "replays" in doc or "replay" in doc or name in REPLAY_NOTES:
        items = read(route_file(name).parent / f"interactables_{name}.json")["interactables"]
        validate_inspections(name, doc.get("inspections"), items, doc.get("motion"))
        validate_replay(name, doc, items)
    check_native_take(name, doc)
    require(("grip" in doc) == (name in GRIPS), f"{name}: missing or unexpected hand closure")
    require(("cloth" in doc) == (name in DRAPES), f"{name}: missing or unexpected drape")
    require(("companionCloth" in doc) == (name in COMPANION_DRAPES), f"{name}: wrong companion garment")
    require(("companionExpression" in doc) == (name in RESPONDENTS), f"{name}: missing or unexpected second speaker")
    require(("expression" in doc) == (name in SPEAKERS), f"{name}: missing or unexpected expression")
    require(("faceGuard" in doc) == (name == "arena_final"), f"{name}: wrong head attachment")
    if "faceGuard" in doc:
        face_guard(doc["faceGuard"])
        validate_reflection(doc["faceGuard"]["reflection"])
        check_fitting(doc["faceGuard"], APP / "Resources/LiQingran3D")
    lengths = len(doc["parts"])
    assigned = material_assignments(name, doc)
    verify_cultivation(name, doc, assigned)
    validate_seams(doc)
    cursor = 0
    used = set()
    anchors = set()
    for i, (part, material) in enumerate(zip(doc["parts"], assigned, strict=True)):
        require(
            part["firstIndex"] == cursor and part["indexCount"] > 0 and part["indexCount"] % 3 == 0,
            f"{name}: gap or overlap in {i}",
        )
        cursor += part["indexCount"]
        if "anchor" in part:
            anchors.add(part["anchor"])
        used.add(material["journeySurface"])
        for channel in ("texture", "surfaceMap"):
            if channel in material:
                tile(ATLAS / "Surfaces" if material.get("atlasTile") else WALK, material[channel])
    require(anchors == ANCHORS.get(name, set()), f"{name}: wrong moving groups {anchors}")
    require(REQUIRED.get(name, set()) <= used <= kinds, f"{name}: unexpected or missing shader {used}")
    require(cursor == buffers(name, doc), f"{name}: unrendered indices")
    rendered = set()
    if name not in SHOTS:
        rendered = vista(name, doc["sourceBlendSHA256"], cursor // 3, rig)
    print(f"{name}: {cursor // 3:,} triangles, {lengths} batches, {len(anchors)} moving groups", flush=True)
    return rendered


if __name__ == "__main__":
    finishes = catalog()
    textures = set()
    for location in SITES:
        textures.update(check(location, finishes))
    generated = {p.name for p in (ATLAS / "Surfaces").glob("Chapter_*.png")}
    require(generated <= textures, f"Unused plates: {generated - textures}")
