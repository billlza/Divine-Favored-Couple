"""Negative controls for chapter presentation and swept walking volumes."""

from base64 import b64decode, b64encode
import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from verify_journeys import (
    WALK,
    LAYOUT,
    mesh_buffer,
    settled_rubble,
    check_sublayer,
    check_chapter_sources,
    game_readings,
    check_source_run,
    published_readers,
    check_motion,
    check_native_take,
    check_grade,
    check_furnace,
    check_omen,
    check_deck_party,
    check_wet_paving,
    check_mirror_chart,
    check_landing,
    check_soles,
    validate_lighting,
    validate_inspections,
    validate_replay,
    validate_extended_cast,
    validate_seams,
    replay_lengths,
    material_assignments,
    verify_coat,
    verify_charts,
    verify_unlettered,
    verify_cultivation,
    verify_star_chart,
    verify_sight_threads,
    verify_aperture,
    verify_lamp,
)
from conversation_frame import camera_path, check_dialogue, require_exchange, require_framing, require_subject
from evidence_checks import CHECKS
from occlusion_probes import cells
from hearing_checks import hearing, heirloom
from vision_checks import check_edge, check_flow
from arena_reflection import pyramid, validate_reflection
from arena_clearance import lock_layout, require_clear, wind_envelope
from clearance import check_blade_support, check_static, check_terrain, frames, intrusions, spans, sweep, translated_candidates
from filaments import pack_strips, quantize_strips, share_normals, strand_scale, verify_strips
from drape_checks import check_impact_fold, check_bows, check_flight, check_poses, check_rise, check_steps
from swatches import draw_ranges, palette, verify_drift
from sightlines import moving_foreground, visible_sample_count


def scene():
    track = dict(
        name="Wrist",
        pivot=[0.0, 1.0, -2.0],
        samples=[[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0], [4.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0]],
    )
    return dict(
        parts=[dict(track=0, anchor="sequence", firstIndex=0, indexCount=3)],
        motion=dict(fps=24, radius=4.0, focus=[0.0, 1.0, -2.0], still=0, tracks=[track]),
    )


class TestimonyTests(unittest.TestCase):
    """Start with the exported clips so that each negative control changes one fact."""

    @staticmethod
    def load(place):
        return json.loads((WALK / (place + ".runtime.json")).read_bytes())

    @staticmethod
    def motion(doc, role):
        return next(row for row in doc["motion"]["tracks"] if row["name"] == role)

    def test_deck_clock_checks_each_foot_and_the_moving_volume(self):
        doc = self.load("grey_omen")
        clip = doc["motion"]
        check_deck_party(clip)
        boot = self.motion(doc, "Wang Debiao | sole +1")["samples"]
        start = boot[323][1]
        boot[323][1] = boot[322][1]
        with self.assertRaisesRegex(ValueError, "nine sounds"):
            check_deck_party(clip)
        boot[323][1] = start
        sample = self.motion(doc, "Ren Xiaozhao | over the rail")["samples"][770]
        sample[0] += .001
        with self.assertRaisesRegex(ValueError, "clear the rail"):
            check_deck_party(clip)
        sample[0] -= .001
        check_deck_party(clip)
        vertices = mesh_buffer(doc, "vertex", doc["vertexCount"], LAYOUT)["shape"]
        indices = mesh_buffer(doc, "index", doc["indexCount"], "<u4")
        check_omen(doc, vertices, indices)
        box = next(p for p in doc["parts"] if doc["materials"][p["material"]]["journeySurface"] == "greyOmen")
        box["track"] = next(i for i, t in enumerate(clip["tracks"]) if t["name"] == "Ren Xiaozhao | upglance")
        with self.assertRaisesRegex(ValueError, "detached vapour"):
            check_omen(doc, vertices, indices)

    def test_forecourt_reflects_only_the_fixed_horizontal_banks(self):
        for name in ("rain_stag", "sword_praise"):
            with self.subTest(name=name):
                doc = self.load(name)
                panel = next(p for p in doc["parts"]
                             if doc["materials"][p["material"]]["journeySurface"] == "rainSlab")
                values = mesh_buffer(doc, "vertex", doc["vertexCount"], LAYOUT)["shape"]
                indices = mesh_buffer(doc, "index", doc["indexCount"], "<u4")
                check_wet_paving(name, doc, values, indices)
                start = panel["firstIndex"]
                points = values[indices[start:start + panel["indexCount"]]]
                slots = np.arange(len(points))
                panel["firstIndex"] = 0
                check_wet_paving(name, doc, points, slots)
                points[7, 1] += .001
                with self.assertRaisesRegex(ValueError, "raised"):
                    check_wet_paving(name, doc, points, slots)
                points[7, 1] = points[8, 1]
                slots[0:2] = [1, 0]
                with self.assertRaisesRegex(ValueError, "folded"):
                    check_wet_paving(name, doc, points, slots)
                panel["track"] = 0
                with self.assertRaisesRegex(ValueError, "stationary"):
                    check_wet_paving(name, doc, points, slots)

    def test_rain_stag_keeps_the_paired_landing_and_airborne_turn(self):
        doc = self.load("rain_stag")
        clip = doc["motion"]
        check_soles("rain_stag", clip)
        motion = self.motion(doc, "Li Buyi | sole -1")["samples"]
        first = motion[90].copy()
        motion[90] = motion[89].copy()
        with self.assertRaisesRegex(ValueError, "landing"):
            check_soles("rain_stag", clip)
        motion[90] = first
        motion[645][3:] = motion[648][3:]
        with self.assertRaisesRegex(ValueError, "rotation"):
            check_soles("rain_stag", clip)
        folds = np.array(doc["cloth"]["weights"])
        check_impact_fold(folds, 24)
        folds[657] = (0, 0)
        with self.assertRaisesRegex(ValueError, "cloth"):
            check_impact_fold(folds, 24)

    def test_furnace_shell_fits_the_mouth_and_cannot_count_a_ray_twice(self):
        for name in ("golden_flame", "black_smoke"):
            with self.subTest(scene=name):
                doc = self.load(name)
                values = mesh_buffer(doc, "vertex", doc["vertexCount"], LAYOUT)["shape"]
                indices = mesh_buffer(doc, "index", doc["indexCount"], "<u4")
                part, = [p for p in doc["parts"] if doc["materials"][p["material"]]["journeySurface"]
                         in {"furnaceSmoke", "medicineFire"}]
                check_furnace(name, doc, values, indices)
                p = part["firstIndex"]
                with self.assertRaisesRegex(ValueError, "face normals"):
                    reversed_face = indices.copy()
                    reversed_face[p:p+3] = indices[p:p+3][::-1]
                    check_furnace(name, doc, values, reversed_face)
                with self.assertRaisesRegex(ValueError, "shifted furnace"):
                    moved = values.copy()
                    moved[indices[p], 1] += .001
                    check_furnace(name, doc, moved, indices)
                doc["parts"].append(part)
                with self.assertRaisesRegex(ValueError, "one stationary"):
                    check_furnace(name, doc, values, indices)

    def test_yang_mirror_chart_moves_with_the_gripping_hand(self):
        doc = self.load("quiet_mirror")
        values = mesh_buffer(doc, "vertex", doc["vertexCount"], LAYOUT)["shape"]
        indices = mesh_buffer(doc, "index", doc["indexCount"], "<u4")
        check_mirror_chart(doc, values, indices)
        part, = [p for p in doc["parts"] if doc["materials"][p["material"]]["journeySurface"] == "soulMirror"]
        damaged = indices.copy()
        p = part["firstIndex"]
        damaged[p] = indices[p+1]
        with self.assertRaisesRegex(ValueError, "incomplete"):
            check_mirror_chart(doc, values, damaged)
        part.pop("track")
        with self.assertRaisesRegex(ValueError, "handle"):
            check_mirror_chart(doc, values, indices)

    def test_long_cast_has_two_bounded_takes_sharing_one_lens(self):
        doc = self.load("zhenwu_array")
        validate_extended_cast("zhenwu_array", doc, 865)
        with self.assertRaisesRegex(ValueError, "bounded takes"):
            validate_extended_cast("moon_rescue", doc, 865)
        with self.assertRaisesRegex(ValueError, "bounded takes"):
            validate_extended_cast("zhenwu_array", doc, 914)
        a, b = doc["replays"]
        self.assertEqual(len(a["samples"]), 433)
        self.assertEqual(len(b["samples"]), 433)
        # A focus change alone is still a camera cut.
        b["samples"][0][3] += .5
        with self.assertRaisesRegex(ValueError, "camera cut"):
            validate_extended_cast("zhenwu_array", doc, 865)
        b["samples"].pop(0)
        with self.assertRaisesRegex(ValueError, "camera cut"):
            validate_extended_cast("zhenwu_array", doc, 865)

    def test_the_formation_strikes_the_returning_elder_only_once(self):
        check = CHECKS["zhenwu_array"]
        doc = self.load("zhenwu_array")
        check(doc)
        self.motion(doc, "Ziping | returning")["samples"][225][2] += .13
        with self.assertRaisesRegex(ValueError, "strike must precede"):
            check(doc)
        doc = self.load("zhenwu_array")
        ring = self.motion(doc, "Zhenwu | outer circle")["samples"]
        ring[347] = ring[346]
        with self.assertRaisesRegex(ValueError, "cannot stop"):
            check(doc)

    def test_seven_individual_seeds_reach_the_mouth_in_view(self):
        check = CHECKS["zhenwu_array"]
        doc = self.load("zhenwu_array")
        seed = self.motion(doc, "Yaochi 6 | swallow")
        seed["appearance"] = self.motion(doc, "Qingzhu | swallow")["appearance"]
        with self.assertRaisesRegex(ValueError, "six companions"):
            check(doc)
        doc = self.load("zhenwu_array")
        self.motion(doc, "Yaochi 1 | swallow")["samples"][611][0] += .011
        with self.assertRaisesRegex(ValueError, "not in the hand"):
            check(doc)
        doc = self.load("zhenwu_array")
        doc["replays"][1]["samples"][205][3] += 75
        with self.assertRaisesRegex(ValueError, "companion out of frame"):
            check(doc)

    def test_sewn_sleeves_and_bound_cords_cannot_use_the_flag_shader(self):
        for name, label in (("moon_rescue", "Detail_tideWeave"), ("bare_scroll", "Detail_boundBraid")):
            doc = self.load(name)
            validate_seams(doc)
            garment = next(m for m in doc["materials"] if m["name"] == label)
            garment["journeySurface"] = "silk"
            with self.assertRaisesRegex(ValueError, "unbound wind"):
                validate_seams(doc)
        # Standards are allowed to move freely on the very same set.
        doc = self.load("zhenwu_array")
        self.assertTrue(any(m["journeySurface"] == "silk" for m in doc["materials"]))
        validate_seams(doc)

    def test_spring_keeps_the_root_fixed_and_the_answer_last(self):
        doc = self.load("spring_witness")
        check = CHECKS[doc["route"]]
        check(doc)
        self.motion(doc, "Long spring | 3")["samples"][3][0] += .01
        with self.assertRaisesRegex(ValueError, "root"):
            check(doc)
        doc = self.load("spring_witness")
        doc["expression"]["weights"][290][1] = .25
        with self.assertRaises(ValueError):
            check(doc)

    def test_the_two_swords_reach_one_point_before_they_twist(self):
        check = CHECKS["two_skies"]
        for name, tick in (("Milky Way | arm 3", 270), ("Tianlan | arm 2", 377),
                           ("Entwined | turn 5", 443)):
            with self.subTest(track=name):
                doc = self.load("two_skies")
                check(doc)
                self.motion(doc, name)["samples"][tick][2] += .001
                with self.assertRaises(ValueError):
                    check(doc)
        doc = self.load("two_skies")
        self.motion(doc, "Entwined | turn 0")["appearance"][0] -= .1
        with self.assertRaisesRegex(ValueError, "before interception"):
            check(doc)

    def test_yue_has_to_see_chen_before_her_hand_comes_up(self):
        doc = self.load("moon_rescue")
        check = CHECKS["moon_rescue"]
        check(doc)
        shoulder = self.motion(doc, "Yue | neck")["samples"]
        lid = self.motion(doc, "Yue | swing Upper eyelid")["samples"]
        lid[65:73] = shoulder[65:73]
        with self.assertRaisesRegex(ValueError, "must wake"):
            check(doc)
        doc = self.load("moon_rescue")
        doc["expression"]["weights"][305] = [.1, .31]
        with self.assertRaisesRegex(ValueError, "laughs"):
            check(doc)

    def test_su_holds_the_reply_but_returns_to_the_conversation(self):
        check = CHECKS["held_answer"]
        doc = self.load("held_answer")
        check(doc)
        doc["expression"]["weights"][179] = [.51, 0]
        with self.assertRaisesRegex(ValueError, "interrupts"):
            check(doc)
        doc = self.load("held_answer")
        doc["replays"][0]["samples"][191][3] += 7
        with self.assertRaisesRegex(ValueError, "face"):
            check(doc)

    def test_vow_stays_in_the_past_and_chen_yields_to_the_disciple(self):
        doc = self.load("bait_plan")
        check = CHECKS[doc["route"]]
        check(doc)
        self.motion(doc, "Vow | remembered 7")["samples"][380][2] += .002
        with self.assertRaisesRegex(ValueError, "memory screen"):
            check(doc)
        doc = self.load("bait_plan")
        doc["expression"]["weights"][181][0] = .31
        with self.assertRaisesRegex(ValueError, "interrupts"):
            check(doc)

    def test_shenjiang_stays_dark_and_the_hair_is_motionless(self):
        doc = self.load("river_pass")
        check = CHECKS[doc["route"]]
        check(doc)
        self.motion(doc,"Chen | temple fall")["samples"][-2][0] = .013
        with self.assertRaisesRegex(ValueError, "Stillness"):
            check(doc)
        doc = self.load("river_pass")
        steel = next(m for m in doc["materials"] if m["name"]=="Detail_blade")
        steel["emission"][0] = .31
        with self.assertRaisesRegex(ValueError, "emissive"):
            check(doc)

    def test_urgent_jade_does_not_slide_or_speak_during_the_walk(self):
        doc = self.load("muted_jade")
        check = CHECKS[doc["route"]]
        check(doc)
        self.motion(doc,"Ziping | sole -1")["samples"][271][2] += .073
        with self.assertRaisesRegex(ValueError,"Foot drift"):
            check(doc)
        doc = self.load("muted_jade")
        right = self.motion(doc,"Ziping | sole +1")["samples"]
        right[233:351] = [right[212]] * (351-233)
        with self.assertRaisesRegex(ValueError,"scuff"):
            check(doc)
        doc = self.load("muted_jade")
        doc["expression"]["weights"][133] = [.71,0]
        with self.assertRaisesRegex(ValueError,"Whisper"):
            check(doc)
        doc = self.load("muted_jade")
        part = next(p for p in doc["parts"] if doc["materials"][p["material"]]["journeySurface"]=="nephrite")
        part["track"] = 0
        with self.assertRaisesRegex(ValueError,"message slipped"):
            check(doc)

    def test_single_reflected_fist_has_a_target_and_late_shock(self):
        doc = self.load("returning_flame")
        check = CHECKS[doc["route"]]
        check(doc)
        for name, field, index, error in (
            ("Fenkong | feet", "pivot", 2, "misses its caster"),
            ("Liyuan | gust", "appearance", 0, "anticipate"),
            ("Liyuan | soil", "pivot", 0, "anticipate"),
            ("Fenkong | neck", "appearance", 2, "visible"),
        ):
            with self.subTest(track=name):
                bad = self.load("returning_flame")
                self.motion(bad,name)[field][index] -= .21
                with self.assertRaisesRegex(ValueError,error):
                    check(bad)
        self.motion(doc, "Fenkong | flame")["samples"][151][0] += .31
        with self.assertRaisesRegex(ValueError,"Broken turn"):
            check(doc)

    def test_departure_is_staggered_and_a_witness_stays(self):
        doc = self.load("parting_bank")
        check = CHECKS[doc["route"]]
        check(doc)
        self.motion(doc, "Fellow | stride")["samples"][187][2] += .1
        with self.assertRaisesRegex(ValueError, "timing"):
            check(doc)
        doc = self.load("parting_bank")
        self.motion(doc, "Watcher | feet")["samples"][-1][0] += .1
        with self.assertRaisesRegex(ValueError, "last witness"):
            check(doc)

    def test_only_the_sign_turns_in_the_water_below(self):
        doc = self.load("inverted_pool")
        check = CHECKS[doc["route"]]
        check(doc)
        self.motion(doc, "Keeper | feet")["pivot"][2] += .17
        with self.assertRaisesRegex(ValueError, "spacing"):
            check(doc)
        doc = self.load("inverted_pool")
        turn = self.motion(doc, "Two fish | turn")["samples"]
        turn[37] = turn[36]
        with self.assertRaisesRegex(ValueError, "stopped"):
            check(doc)
        doc = self.load("inverted_pool")
        next(m for m in doc["materials"] if m["journeySurface"]=="stillWater")["journeySurface"] = "water"
        with self.assertRaisesRegex(ValueError, "current"):
            check(doc)

    def test_the_lamp_is_a_memory_before_the_third_question(self):
        doc = self.load("soul_lamp")
        check = CHECKS[doc["route"]]
        check(doc)
        self.motion(doc, "Soul light | pulse 1")["appearance"][-1] = 17.3
        with self.assertRaisesRegex(ValueError, "pulses"):
            check(doc)
        doc = self.load("soul_lamp")
        self.motion(doc, "Ziping | stride")["samples"][413][0] += .031
        with self.assertRaisesRegex(ValueError, "pause"):
            check(doc)

    def test_no_letters_are_revealed_when_the_light_appears(self):
        doc = self.load("bare_scroll")
        check = CHECKS[doc["route"]]
        check(doc)
        self.motion(doc, "Fenye | neck")["samples"][233][3] = -.21
        with self.assertRaisesRegex(ValueError, "in turn"):
            check(doc)
        vertices = mesh_buffer(doc, "vertex", doc["vertexCount"], LAYOUT)
        indices = mesh_buffer(doc, "index", doc["indexCount"], "<u4")
        p, = [p for p in doc["parts"] if doc["materials"][p["material"]]["journeySurface"]=="nephrite"]
        corners = indices[p["firstIndex"]:p["firstIndex"] + p["indexCount"]]
        points = vertices["shape"][np.unique(corners)]
        verify_unlettered(points)
        peak = np.argmax(points[:, 1])
        points[peak, 1] += .0003
        with self.assertRaisesRegex(ValueError, "22 mm"):
            verify_unlettered(points)
        points[peak, 4] += .01
        with self.assertRaisesRegex(ValueError, "chart"):
            verify_unlettered(points)

    def test_crystal_uses_the_screen_and_the_same_palm_after_arrival(self):
        route = "crystal_crossing"
        doc = self.load(route)
        CHECKS[route](doc)
        for label, tick in (("Crystal | departure", 156), ("Crystal | return", 288),
                            ("Stillness | door", 350), ("Chen | arm +1 | wrist", 331),
                            ("Chen | stride", 382)):
            row = self.motion(doc, label)["samples"][tick]
            with self.subTest(track=label), self.assertRaises(ValueError):
                row[0] += .001
                CHECKS[route](doc)
            row[0] -= .001
        samples = doc["replays"][1]["samples"]
        samples[72][3] = -5
        with self.assertRaisesRegex(ValueError, "outside the lens"):
            CHECKS[route](doc)

    def test_wrist_shading_agrees_on_both_sides_of_a_rotating_seam(self):
        from hand_join import join_normals

        centre = np.array((.19, -.207, .873))
        delta = np.array([[.024, 0., 0.], [0., 0., .024], [.018, .016, 0.],
                          [0., .005, 0.], [0., 0., .063], [.022, 0., 0.]])
        original = np.array([[.8, .6, 0.], [0., -.6, .8], [.6, .8, 0.],
                             [0., -1., 0.], [0., .8, .6], [-1., 0., 0.]])
        expected = original.copy()
        expected[:3] = delta[:3] / np.linalg.norm(delta[:3], axis=1)[:,None]
        for angle in (0., .53, 1.71):
            cs,sn=np.cos(angle),np.sin(angle)
            axes = np.array([[cs,-sn,0.], [sn,cs,0.], [0.,0.,1.]])
            actual = join_normals(centre + delta @ axes, original @ axes, centre)
            np.testing.assert_allclose(actual,expected @ axes,atol=1.e-13)
        with self.assertRaisesRegex(ValueError, "Missing carpal"):
            join_normals(centre + delta, original, centre + 1.)
        with self.assertRaisesRegex(ValueError, "outwards"):
            join_normals(centre + delta[:3], -original[:3], centre)
        with self.assertRaisesRegex(ValueError, "Malformed"):
            join_normals(centre + delta,original[:-1],centre)
        with self.assertRaisesRegex(ValueError, "Malformed"):
            join_normals(centre + delta,original,centre * np.nan)

    def test_pulling_hand_never_opens_while_the_screen_is_moving(self):
        from drape_checks import check_grip, check_pull

        doc = self.load("crystal_crossing")
        fingers = np.array(doc["grip"]["weights"])
        fps = doc["motion"]["fps"]
        check_grip(fingers, fps)
        check_pull(fingers)
        # Both variations are valid generic hand motion. Neither is
        # synchronized with this particular sliding door.
        late = np.roll(fingers, 1, axis=0)
        loosen = fingers.copy()
        loosen[351] = [.11, .89]
        for invalid in (late, loosen, fingers[:-1]):
            check_grip(invalid, fps)
            with self.assertRaisesRegex(ValueError, "contact window"):
                check_pull(invalid)

    def test_crystal_cannot_reappear_early_or_lend_its_scaling_to_another_prop(self):
        route = "crystal_crossing"
        doc = self.load(route)
        check_motion(route,doc,True)
        returned = self.motion(doc,"Crystal | return")
        departure = self.motion(doc,"Crystal | departure")
        for field, wrong in (("appearance",[9,10,20,20]), ("name","Stillness | knob"),
                             ("uniformScale",returned["uniformScale"][:-1]),
                             ("uniformScale",departure["uniformScale"])):
            original = returned[field]
            returned[field] = wrong
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_motion(route,doc,True)
            returned[field] = original
        departure["uniformScale"][158] = .841
        with self.assertRaises(ValueError):
            check_motion(route,doc,True)

    def test_silk_cannot_patch_the_face_or_drift_out_of_phase(self):
        route = "crystal_crossing"
        doc = self.load(route)
        check_native_take(route,doc)
        take = doc["motion"]["heroine"]
        garment = take["costume"]
        data = bytearray(b64decode(garment["correctives"],validate=True))
        index = int.from_bytes(data[:4],"little")
        self.assertGreater(index,0)
        data[:4] = bytes(4)
        saved = garment.copy()
        garment.update(correctives=b64encode(data).decode("ascii"),sha256=hashlib.sha256(data).hexdigest())
        with self.assertRaisesRegex(ValueError,"leaks across"):
            check_native_take(route,doc)
        take["costume"] = saved
        frames = take["clip"]["frames"]
        frames[167] = frames[39]
        with self.assertRaisesRegex(ValueError,"breath"):
            check_native_take(route,doc)

    def test_the_water_setting_stays_vacant(self):
        data = self.load("soul_edge")
        check_edge(data["motion"])
        self.motion(data, "Roots | light 3")["pivot"][2] += 0.31
        with self.assertRaisesRegex(ValueError, "western setting"):
            check_edge(data["motion"])

    def test_a_warm_pulse_cannot_start_at_a_different_dantian(self):
        data = self.load("dragon_breath")
        check_flow(data["motion"])
        self.motion(data, "Pulse | release 2.1")["pivot"][0] += 0.01
        with self.assertRaisesRegex(ValueError, "missed the pearl"):
            check_flow(data["motion"])

    def test_a_reply_cannot_start_during_the_question(self):
        data = self.load("jade_report")
        hearing(data)
        data["companionExpression"]["weights"][47] = [0.97, 0]
        with self.assertRaisesRegex(ValueError, "carried across"):
            hearing(data)

    def test_the_witness_cannot_slide_while_kneeling(self):
        data = self.load("jade_report")
        hearing(data)
        self.motion(data, "Yuning | knees")["samples"][-1][2] += 0.004
        with self.assertRaisesRegex(ValueError, "slid"):
            hearing(data)

    def test_the_plate_does_not_break_before_the_second_take(self):
        data = self.load("ghost_disc")
        heirloom(data)
        self.motion(data, "Ward | shard 07")["samples"][60][1] += 0.071
        with self.assertRaisesRegex(ValueError, "outside its impact"):
            heirloom(data)

    def test_heirloom_requires_every_shard(self):
        data = self.load("ghost_disc")
        heirloom(data)
        self.motion(data, "Ward | shard 04")["name"] = "Ward | old"
        with self.assertRaisesRegex(ValueError, "Ward"):
            heirloom(data)



    def test_tear_cannot_lead_the_liquid_film_by_several_seconds(self):
        data = self.load("vacant_court")
        CHECKS["vacant_court"](data)
        self.motion(data, "Wang Rui | track -1.00")["appearance"][:2] = [0.1, 0.2]
        with self.assertRaisesRegex(ValueError, "cheek before"):
            CHECKS["vacant_court"](data)

    def test_a_piece_cannot_depart_before_the_knuckle_arrives(self):
        data = self.load("wall_strike")
        CHECKS["wall_strike"](data)
        self.motion(data, "Practice | blow 3")["samples"][74][0] += 0.11
        with self.assertRaisesRegex(ValueError, "Rubble"):
            CHECKS["wall_strike"](data)

    def test_the_hand_must_pass_through_the_curled_pose(self):
        data = self.load("wall_strike")
        CHECKS["wall_strike"](data)
        data["grip"]["weights"][256] = [0.25, 0.25]
        with self.assertRaisesRegex(ValueError, "closure"):
            CHECKS["wall_strike"](data)

    def test_the_pendant_cannot_drift_during_the_reading(self):
        data = self.load("yang_mirror")
        CHECKS["yang_mirror"](data)
        self.motion(data, "Search | nephrite")["samples"][303][1] += 0.01
        with self.assertRaisesRegex(ValueError, "not hanging"):
            CHECKS["yang_mirror"](data)

    def test_the_search_waits_for_the_second_location(self):
        data = self.load("hidden_sign")
        CHECKS["hidden_sign"](data)
        self.motion(data, "Veil | turn 2")["samples"][273][1] -= 0.03
        with self.assertRaisesRegex(ValueError, "during the exchange"):
            CHECKS["hidden_sign"](data)


    def test_all_three_registers_move_and_settle(self):
        data = self.load("immortal_array")
        CHECKS["immortal_array"](data)
        rows = self.motion(data, "Seal | register 1")["samples"]
        rows[:] = [rows[0]] * len(rows)
        with self.assertRaisesRegex(ValueError, "opposition"):
            CHECKS["immortal_array"](data)

    def test_each_visit_requires_a_supported_lateral_step(self):
        doc = self.load("four_patients")
        CHECKS["four_patients"](doc)
        self.motion(doc, "Dan Bai | sole +1")["samples"][38][2] += 0.002
        with self.assertRaisesRegex(ValueError, "planted shoe"):
            CHECKS["four_patients"](doc)

    def test_the_last_bead_cannot_appear_at_another_bed(self):
        doc = self.load("four_patients")
        self.motion(doc, "Remedy | second 1")["samples"][451][2] -= 1.173
        with self.assertRaisesRegex(ValueError, "assigned mouth"):
            CHECKS["four_patients"](doc)

    def test_patients_do_not_all_swallow_together(self):
        doc = self.load("four_patients")
        doc["responses"][2]["weights"][33] = [1, 0]
        with self.assertRaisesRegex(ValueError, "outside their own visits"):
            CHECKS["four_patients"](doc)

    def test_a_missing_patient_cannot_fall_back_to_a_rigid_face(self):
        doc = self.load("four_patients")
        doc["responses"].pop()
        with self.assertRaisesRegex(ValueError, "Incomplete response cast"):
            CHECKS["four_patients"](doc)

    def test_the_explanation_waits_for_the_final_medicine(self):
        doc = self.load("four_patients")
        doc["expression"]["weights"][263] = [0.1, 0]
        with self.assertRaisesRegex(ValueError, "follow both rounds"):
            CHECKS["four_patients"](doc)

    def test_one_late_slip_invalidates_a_paired_handoff(self):
        doc = self.load("twin_manuals")
        CHECKS["twin_manuals"](doc)
        self.motion(doc, "Manual | flight -1")["samples"][79][1] -= 0.003
        with self.assertRaisesRegex(ValueError, "land together"):
            CHECKS["twin_manuals"](doc)

    def test_an_early_release_is_detected_in_tablet_space(self):
        doc = self.load("twin_manuals")
        self.motion(doc, "Chen | sleeve +1 | wrist")["samples"][91][2] += 0.002
        with self.assertRaisesRegex(ValueError, "Chen lost contact"):
            CHECKS["twin_manuals"](doc)

    def test_the_teacher_must_answer_after_lin_looks_up(self):
        doc = self.load("twin_manuals")
        hand = self.motion(doc, "Chen | sleeve -1 | wrist")["samples"]
        hand[335] = hand[326]
        with self.assertRaisesRegex(ValueError, "wave"):
            CHECKS["twin_manuals"](doc)

    def test_a_shard_cannot_move_between_visits_to_the_practice_gallery(self):
        first = self.load("wall_strike")
        second = self.load("twin_manuals")
        prior = mesh_buffer(first, "vertex", first["vertexCount"], LAYOUT)["shape"]
        route = mesh_buffer(first, "index", first["indexCount"], "<u4")
        surface = mesh_buffer(second, "vertex", second["vertexCount"], LAYOUT)["shape"][:, :3]
        self.assertGreater(settled_rubble(first, prior, route, surface), 100)
        self.motion(first, "Practice | blow 8")["samples"][-1][0] += 0.001
        with self.assertRaisesRegex(ValueError, "displaced rubble"):
            settled_rubble(first, prior, route, surface)

    def test_exit_requires_an_eye_movement_relative_to_the_skull(self):
        doc = self.load("one_use")
        CHECKS["one_use"](doc)
        lid = self.motion(doc, "Chen | swing Upper eyelid")
        lid["samples"] = self.motion(doc, "Chen | looking")["samples"]
        with self.assertRaisesRegex(ValueError, "narrow"):
            CHECKS["one_use"](doc)

    def test_touch_does_not_follow_a_late_hand(self):
        doc = self.load("one_use")
        wrist = self.motion(doc, "Chen | sleeve +1 | wrist")
        wrist["samples"][157][1] += 0.009
        with self.assertRaisesRegex(ValueError, "exit clock"):
            CHECKS["one_use"](doc)

    def test_screen_must_fit_inside_all_three_inserts(self):
        doc = self.load("one_use")
        doc["replays"][0]["samples"][214][6] = 11
        with self.assertRaisesRegex(ValueError, "cropped phone"):
            CHECKS["one_use"](doc)

    def test_the_second_box_waits_for_the_first(self):
        doc = self.load("jade_boxes")
        CHECKS["jade_boxes"](doc)
        second = self.motion(doc, "Medicine chest | runner +1")
        second["samples"] = self.motion(doc, "Medicine chest | runner -1")["samples"]
        with self.assertRaisesRegex(ValueError, "runner"):
            CHECKS["jade_boxes"](doc)

    def test_the_inventory_camera_follows_the_demonstration(self):
        doc = self.load("jade_boxes")
        shot = doc["replays"][0]["samples"][86]
        shot[3] = shot[0] - 17.0
        shot[4] = shot[1] + 47.0
        shot[5] = shot[2]
        with self.assertRaisesRegex(ValueError, "medicine bench"):
            CHECKS["jade_boxes"](doc)

    def test_dan_bai_turns_the_sample_after_su_interrupts(self):
        doc = self.load("jade_boxes")
        wrist = self.motion(doc, "Dan Bai | arm +1 | wrist")["samples"]
        wrist[323][1] = wrist[0][1]
        with self.assertRaisesRegex(ValueError, "inspection"):
            CHECKS["jade_boxes"](doc)

    def test_dialogue_must_not_pan_onto_the_empty_wall(self):
        doc = self.load("two_lamps")
        CHECKS["two_lamps"](doc)
        for row in doc["replays"][0]["samples"][92:97]:
            row[3:6] = [8.5, 17.1, -17.1]
            row[6] = 24
        with self.assertRaisesRegex(ValueError, "Both faces"):
            CHECKS["two_lamps"](doc)

    def test_whole_aperture_is_framed_until_the_blade_strikes(self):
        doc = self.load("broken_illusion")
        CHECKS["broken_illusion"](doc)
        doc["replays"][0]["samples"][201][6] = 41
        with self.assertRaisesRegex(ValueError, "Disc leaves"):
            CHECKS["broken_illusion"](doc)

    def test_late_screen_may_not_crumble_early(self):
        doc = self.load("broken_illusion")
        CHECKS["broken_illusion"](doc)
        self.motion(doc,"Mirage | split 4")["samples"][199][1] += 0.03
        with self.assertRaisesRegex(ValueError, "follow the blade"):
            CHECKS["broken_illusion"](doc)

    def test_search_belongs_after_the_illusion(self):
        doc = self.load("broken_illusion")
        self.motion(doc,"Chen | cuff -1 | wrist")["samples"][217][1] -= 0.07
        with self.assertRaisesRegex(ValueError, "second court"):
            CHECKS["broken_illusion"](doc)

    def test_yuyao_cannot_rise_during_the_first_question(self):
        doc = self.load("two_lamps")
        CHECKS["two_lamps"](doc)
        self.motion(doc, "Yuyao | stride")["samples"][75][1] += 0.11
        with self.assertRaisesRegex(ValueError, "left the seat"):
            CHECKS["two_lamps"](doc)

    def test_answer_requires_the_kneeling_elders_voice_and_both_trembling_hands(self):
        doc = self.load("two_lamps")
        CHECKS["two_lamps"](doc)
        for field in ("expression", "companionExpression"):
            saved = doc[field]["weights"]
            doc[field]["weights"] = [[0, 0]] * len(saved)
            with self.assertRaisesRegex(ValueError, "out of order"):
                CHECKS["two_lamps"](doc)
            doc[field]["weights"] = saved
        rows = self.motion(doc, "Envoy | arm +1 | wrist")["samples"]
        rows[281:329] = [rows[281]] * 48
        with self.assertRaisesRegex(ValueError, "tremor"):
            CHECKS["two_lamps"](doc)

    def test_the_urgent_rise_cannot_borrow_the_litter_procession(self):
        doc = self.load("two_lamps")
        curve = np.asarray(doc["cloth"]["weights"])
        check_rise(curve, 24, urgent=True)
        with self.assertRaisesRegex(ValueError, "duration"):
            check_rise(curve, 24)
        for tick in (25, 170, 205, 320):
            changed = curve.copy()
            changed[tick] = [0.71, 0] if tick < 185 else [0, 0.19]
            with self.assertRaises(ValueError):
                check_rise(changed, 24, urgent=True)

    def test_a_moving_head_cannot_open_both_lids(self):
        data = self.load("silent_news")
        CHECKS["silent_news"](data)
        upper = self.motion(data, "Yuyao | swing Upper eyelid")
        upper["samples"] = self.motion(data, "Yuyao | neck")["samples"]
        with self.assertRaisesRegex(ValueError, "Upper eyelid"):
            CHECKS["silent_news"](data)


    def test_the_seal_cannot_arrive_while_drinking(self):
        data = self.load("closed_city")
        CHECKS["closed_city"](data)
        self.motion(data, "Boundary | wave 0")["appearance"][0] = 8
        with self.assertRaisesRegex(ValueError, "Sealing waves"):
            CHECKS["closed_city"](data)

    def test_the_passer_by_must_keep_moving_during_the_alarm(self):
        data = self.load("closed_city")
        CHECKS["closed_city"](data)
        samples = self.motion(data, "Seller | stride")["samples"]
        for row in samples[261:460]:
            row[2] = samples[261][2]
        with self.assertRaisesRegex(ValueError, "carrier stopped"):
            CHECKS["closed_city"](data)


class ScreenChartTests(unittest.TestCase):
    def check_chart(self, name, finish, points, indices):
        chart = np.zeros((len(points), 6))
        chart[:, [0,1,2,4,5]] = points
        manifest = {"parts": [{"material": 0, "firstIndex": 0, "indexCount": len(indices)}],
                    "materials": [{"journeySurface": finish}]}
        verify_charts(name, manifest, chart, np.asarray(indices))

    def test_phone_rejects_reversed_v_and_buried_triangles(self):
        points = np.array([[0, 1, 0, 0, 0], [0, 1, -.18, 0, 1], [-.09, 1, -.18, 1, 1], [-.09, 1, 0, 1, 0]])
        faces = [0, 1, 2, 0, 2, 3]
        self.check_chart("one_use", "phoneDisplay", points, faces)
        with self.assertRaisesRegex(ValueError, "folded"):
            self.check_chart("one_use", "phoneDisplay", points, [0, 1, 2, 0, 3, 2])
        points[:, 4] = 1.0 - points[:, 4]
        with self.assertRaisesRegex(ValueError, "flipped"):
            self.check_chart("one_use", "phoneDisplay", points, faces)

    def test_the_rail_must_not_be_the_fluttering_edge(self):
        points = np.array([[x, 3.7 - 3.5*v, 0, x/4, v]
                           for v in (0, .5, 1) for x in np.linspace(0, 4, 131)])
        self.check_chart("two_lamps", "gauze", points, np.arange(len(points)))
        points[:, 4] = 1.0 - points[:, 4]
        with self.assertRaisesRegex(ValueError, "pinned"):
            self.check_chart("two_lamps", "gauze", points, np.arange(len(points)))


class OcclusionTests(unittest.TestCase):
    def test_parallel_layers_do_not_share_light_through_a_rug(self):
        probes = np.array([
            [4., 16.473, -17., 0., 1., 0.],
            [4., 16.4655, -17., 0., 1., 0.],
            [4.012, 16.473, -17., 0., 1., 0.],
        ])
        keys = cells(probes)
        np.testing.assert_array_equal(keys[0, :6], keys[1, :6])
        self.assertNotEqual(keys[0, 6], keys[1, 6])
        np.testing.assert_array_equal(keys[0], keys[2])

    def test_two_angled_layers_retain_their_depth(self):
        probes = np.array([
            [4., 0., -17., .6, 0., .8],
            [4.006, 0., -16.992, .6, 0., .8],
        ])
        self.assertFalse(np.array_equal(*cells(probes)))
        probes[1, 3:] = 0
        with self.assertRaisesRegex(ValueError, "normal"):
            cells(probes)


class ReliefTests(unittest.TestCase):
    def test_sight_threads_keep_all_recipients_and_dim_at_the_tips(self):
        strands = np.zeros((3, 23, 49, 5, 6), dtype="f")
        for i, (x, z) in enumerate(((7.17, 2.317), (6.317, .077), (7.33, -2.133))):
            strands[i, ..., 0] = x
            strands[i, ..., 2] = z
        strands[..., 4] = np.linspace(0, 1, 5)
        strands[..., 5] = np.linspace(0, 1, 49)[:, None]
        strands[..., 1] = 20 + 2 * strands[..., 5]
        points = strands.reshape(-1, 6)
        verify_sight_threads("spirit_sight", points)
        with self.assertRaisesRegex(ValueError, "missing threads"):
            verify_sight_threads("spirit_sight", points[1:])
        strands[2, ..., 5] = 1 - strands[2, ..., 5]
        with self.assertRaisesRegex(ValueError, "reversed"):
            verify_sight_threads("spirit_sight", points)
        strands[1, ..., 4] = 0.5
        with self.assertRaisesRegex(ValueError, "cross section"):
            verify_sight_threads("spirit_sight", points)

    def test_water_stays_below_the_peaks(self):
        track = {"name": "Hologram | range", "pivot": [4., 25.7, -.1]}
        mesh = np.zeros((5, 8), dtype="f")
        mesh[:, 4] = [.017, .017, .1, .49, 1.03]
        mesh[:, 1] = mesh[:, 4] + track["pivot"][1]
        mesh[:, 5] = [1., .91, .39, .0, .0]
        verify_star_chart("star_chart", track, mesh)
        mesh[:, 5] = 1 - mesh[:, 5]
        with self.assertRaisesRegex(ValueError, "water coverage"):
            verify_star_chart("star_chart", track, mesh)
        mesh[:, 5] = 1 - mesh[:, 5]
        mesh[1, 4] += .03
        with self.assertRaisesRegex(ValueError, "relief heights"):
            verify_star_chart("star_chart", track, mesh)


class ArenaReflectionTests(unittest.TestCase):
    def setUp(self):
        self.surface = np.zeros((128, 256, 4))
        self.surface[53:] = [.31, .15, .08, 1.]
        self.surface[64:68, :12, 0] = 1.8

    def packet(self):
        levels = list(pyramid(self.surface))
        data = b"".join(v.tobytes() for v in levels)
        return {"center":[0., 2.725, -25.13], "radius":31., "radiance":b64encode(data).decode("ascii")}

    def test_filters_the_longitude_seam_without_tiling_the_sky_below_the_sand(self):
        validate_reflection(self.packet())
        mip = list(pyramid(self.surface))[1]
        self.assertGreater(mip[33, -1, 0], .31)
        np.testing.assert_array_equal(mip[0, :, 3], 0)
        np.testing.assert_array_equal(mip[-1, :, 3], 1)

    def test_rejects_reversed_poles_broken_levels_and_invalid_radiance(self):
        packet = self.packet()
        with self.assertRaisesRegex(ValueError, "size"):
            validate_reflection(dict(packet, radiance=packet["radiance"][:-12]))
        data = bytearray(b64decode(packet["radiance"]))
        data[-8:-6] = b"\0\0"
        with self.assertRaisesRegex(ValueError, "mip chain"):
            validate_reflection(dict(packet, radiance=b64encode(data)))
        self.surface = self.surface[::-1]
        with self.assertRaisesRegex(ValueError, "Inverted"):
            validate_reflection(self.packet())
        self.surface[0, 1, 2] = np.nan
        with self.assertRaisesRegex(ValueError, "pixel"):
            validate_reflection(self.packet())


class HeadFittingTests(unittest.TestCase):
    def setUp(self):
        self.rim = np.array([[[0., 0., 0.], [.006, 0., 0.], [0., .006, 0.]]])

    def test_coplanar_corners_do_not_contact_across_the_diagonal(self):
        other = .0061 - self.rim
        other[:, :, 2] = 0
        require_clear(self.rim, other, "gap")
        with self.assertRaisesRegex(ValueError, "Silver fitting: seam"):
            require_clear(self.rim, other - [.0001, .0001, 0.], "seam")

    def test_edge_piercing_the_rim_with_all_vertices_outside_is_blocked(self):
        hair = np.array([[[.002, .001, -.001], [.002, .001, .001], [.012, .001, 0.]]])
        with self.assertRaisesRegex(ValueError, "mask triangle 0"):
            require_clear(self.rim, hair, "strand")

    def test_a_clear_rest_pose_can_fail_inside_the_wind_range(self):
        hair = self.rim + [0., 0., .0006]
        require_clear(self.rim, hair, "still")
        travel = np.zeros_like(hair)
        travel[0, 0, 2] = .0007
        with self.assertRaisesRegex(ValueError, "Silver fitting: gust"):
            require_clear(self.rim, hair, "gust", travel)

    def test_mask_pressure_keeps_the_root_pinned_and_leaves_the_free_tip_outside(self):
        points = np.array([[0., 1.628, -.05], [.026, 1.558, -.10], [0., 1.47, -.1]])
        center, bounds = wind_envelope(points, np.array([1.54, 1.558, 1.47]), np.zeros(3))
        np.testing.assert_array_equal(center[0], points[0])
        np.testing.assert_array_equal(bounds[0], 0)
        self.assertGreater(bounds[1, 0], 0)
        self.assertLess(bounds[1, 0], .001)
        self.assertAlmostEqual(bounds[2, 0], .008)

    def test_each_lock_keeps_its_own_tip_and_the_inner_lining_has_no_guide(self):
        points = np.zeros((7, 24))
        points[:, 1] = [1.56, 1.58, 1.57, 1.56, 1.48, 1.53, 1.52]
        points[1, 13] = .99
        cells = np.array([[2, 1, 0], [4, 6, 5], [2, 0, 3]])
        tips, lining = lock_layout(points, cells, False)
        np.testing.assert_array_equal(lining, [False, True, False])
        np.testing.assert_array_equal(tips[:4], 1.56)
        self.assertTrue(np.isnan(tips[4:]).all())
        fine, veil = lock_layout(points, cells, True)
        np.testing.assert_array_equal(fine[4:], 1.48)
        self.assertFalse(veil.any())

    def test_short_temple_fan_is_not_part_of_the_inner_veil(self):
        points = np.zeros((6, 24))
        points[:, 1] = 1.56
        points[:, 2] = -0.09
        # The fan starts below the part. Neither component has a wind
        # guide, but only the cropped lane belongs to the lining.
        points[:, 13] = [0.72, 0.015, 0.007, 0.72, 0.015, 0.95]
        tips, lining = lock_layout(points, np.array([[5, 3, 4], [0, 2, 1]]), False)
        self.assertTrue(np.isnan(tips).all())
        np.testing.assert_array_equal(lining, [False, True])

    def test_uncovered_locks_need_the_whole_gust_clearance(self):
        points = self.rim[0] + [0., 1.56, -0.09]
        tips = np.full(3, 1.56)
        fixed = self.rim + [0.007, 1.56, -0.09]
        center, bounds = wind_envelope(points, tips, np.zeros(3))
        require_clear(fixed, center[None], "silver", bounds[None])
        center, bounds = wind_envelope(points, tips, np.zeros(3), silver=False)
        with self.assertRaisesRegex(ValueError, "Brow fitting: gust, lining triangle 0"):
            require_clear(fixed, center[None], "gust", bounds[None], surface="Brow fitting", obstacle="lining")


class WeatherTests(unittest.TestCase):
    def test_fitted_costumes_cannot_take_uv_wind_from_a_curtain(self):
        fabric = dict(journeySurface="fittedSilk")
        doc = dict(parts=[dict(material=0, anchor="sequence", track=4)], materials=[fabric],
                   instances=[dict(part=0, matrix=np.eye(4).ravel().tolist())])
        material_assignments("yaochi_elixir", doc)
        for finish in ("silk", "flags"):
            fabric["journeySurface"] = finish
            with self.subTest(finish=finish), self.assertRaisesRegex(ValueError, "ambient wind"):
                material_assignments("yaochi_elixir", doc)
            material_assignments("yaochi_elixir", dict(doc, parts=[dict(material=0)]))
        material_assignments("thunder_prison", doc)


    def test_independent_triangles_allow_different_seeds(self):
        uv = np.repeat([[[0.0, 1.0]], [[0.35, 0.51]]], 3, axis=1)
        verify_drift("ash", uv)
        for component in (0, 1):
            with self.subTest(component=component), self.assertRaisesRegex(ValueError, "triangle 1"):
                split = uv.copy()
                split[1, 2, component] += 0.001
                verify_drift("ash", split)

    def test_rejects_projected_or_missing_weather_coordinates(self):
        for value in (-0.1, 1.01, np.inf, np.nan):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "seeds"):
                verify_drift("ash", np.full((1, 3, 2), value))
        for shape in ((0, 3, 2), (1, 2, 2), (3, 2), (1, 3, 3)):
            with self.subTest(shape=shape), self.assertRaisesRegex(ValueError, "triangles"):
                verify_drift("ash", np.zeros(shape))


class FilamentTests(unittest.TestCase):
    def setUp(self):
        self.triangles = np.array([[0, 1, 3], [3, 2, 0]])
        self.guide = np.zeros((4, 13))
        self.guide[:, 4] = [-0.001, 0.001, -0.0003, 0.0003]
        self.guide[:, 0] = self.guide[:, 4]
        self.guide[:, 1] = [0, 0, .04, .04]
        self.guide[:, 5] = [0, 0, 1, 1]
        self.guide[:, 8] = 1
        self.guide[:, 12] = [0.9, 0.9, 0.37, 0.37]

    def test_distant_edges_round_together_without_changing_physical_radius(self):
        # At a 106 m station, one ULP is bigger than the width error budget.
        points = self.guide.copy()
        points[:, 4] = [-.0000263, .0000263, -.0000263, .0000263]
        points[:, 0] = 106 + points[:, 4]
        independent = points.astype("<f4")
        with self.assertRaisesRegex(ValueError, "authored hair width"):
            pack_strips(independent, self.triangles)
        wire = quantize_strips(points, self.triangles)
        packed = pack_strips(wire, self.triangles)
        verify_strips(packed[:, :8], packed[:, 9:].astype("<f2"), self.triangles)
        np.testing.assert_array_equal(wire[:, 3:], independent[:, 3:])
        np.testing.assert_array_equal(wire[:, 1:3], independent[:, 1:3])
        self.assertLess(np.max(abs(points[:, 0] - wire[:, 0])), .000005)
        np.testing.assert_array_equal(wire, quantize_strips(points, self.triangles[::-1]))
        # A physically wrong strip must fail before considering nearby cells.
        points[0, 0] -= .000007
        with self.assertRaisesRegex(ValueError, "authored hair width"):
            quantize_strips(points, self.triangles)

    def test_a_grid_coarser_than_the_strand_rejects_instead_of_collapsing(self):
        points = self.guide.copy()
        points[:, 4] = [-.000014, .000014, -.000014, .000014]
        points[:, 0] = 907 + points[:, 4]
        with self.assertRaisesRegex(ValueError, "World grid"):
            quantize_strips(points, self.triangles)

    def test_scaled_character_preserves_signed_radius_in_world_metres(self):
        rotation = np.array([[0.,-1.,0.], [1.,0.,0.], [0.,0.,1.]])
        self.assertEqual(strand_scale(rotation), 1)
        linear = .791 * rotation
        points = self.guide.copy()
        points[:, :3] = points[:, :3] @ linear.T
        points[:, 6:9] = points[:, 6:9] @ np.linalg.inv(linear)
        with self.assertRaisesRegex(ValueError, "authored hair width"):
            pack_strips(points, self.triangles)
        points[:, 4] *= strand_scale(linear)
        packed = pack_strips(points, self.triangles)
        centres = packed[:, :3] - packed[:, 4:5] * packed[:, 6:9]
        np.testing.assert_allclose(centres[::2], centres[1::2], atol=1e-8)
        np.testing.assert_allclose(packed[:, 4], .791 * self.guide[:, 4])
        np.testing.assert_array_equal(packed[:, 5], self.guide[:, 5])
        for bad in (np.diag([1, .8, 1]), np.diag([-1, 1, 1]), np.zeros((3, 3)),
                    np.array([[1., .04, 0.], [0.,1.,0.], [0.,0.,1.]])):
            with self.assertRaises(ValueError):
                strand_scale(bad)

    def test_export_keeps_atlas_and_each_center(self):
        original = self.guide.copy()
        packed = pack_strips(self.guide, self.triangles)
        np.testing.assert_array_equal(self.guide, original)
        np.testing.assert_array_equal(original[:, :6], packed[:, :6])
        axis = packed[:, 6:9]
        center = packed[:, :3] - packed[:, 4:5] * axis
        np.testing.assert_array_equal(center[::2], center[1::2])
        np.testing.assert_allclose(packed[:, 9:12], np.tile([.5, 1, .5], (4, 1)))
        pigment = packed[:, 9:].astype("<f2")
        verify_strips(packed[:, :8], pigment, self.triangles)
        pigment[1, 2] = .513
        with self.assertRaises(ValueError):
            verify_strips(packed[:, :8], pigment, self.triangles)

    def test_reversed_width_and_parallel_tangent_do_not_share_the_shader_centre(self):
        packed = pack_strips(self.guide, self.triangles)
        pigment = packed[:, 9:].astype("<f2")
        shape = packed[:, :8].copy()
        shape[:, 6] = -1
        with self.assertRaises(ValueError):
            verify_strips(shape, pigment, self.triangles)
        pigment[:, :3] = (1, .5, .5)
        with self.assertRaises(ValueError):
            verify_strips(packed[:, :8], pigment, self.triangles)

    def test_corner_roundoff_is_not_a_second_hair(self):
        edges = self.guide[self.triangles.ravel()].astype("<f4")
        edges[3, 7] += 6e-8
        self.assertFalse(np.array_equal(edges[2], edges[3]))
        share_normals(edges)
        np.testing.assert_array_equal(edges[2], edges[3])
        edges[3, 7] += .03
        with self.assertRaises(ValueError):
            share_normals(edges)

    def test_rejects_detached_edges_and_twisted_frames(self):
        for point, slot, value in [(1, 0, .0017), (2, 4, .0003), (3, 5, .9), (0, 8, -1)]:
            source = self.guide.copy()
            source[point, slot] = value
            with self.assertRaises(ValueError):
                pack_strips(source, self.triangles)


class ConversationFrameTests(unittest.TestCase):
    def test_shared_pause_once_and_projection_through_the_handoff(self):
        view = [0, 0, 0, 0, 0, -2, 41]
        doc = {
            "route": "meal",
            "replays": [{"samples": [view, view]}, {"samples": [view, view]}],
            "motion": {"tracks": []},
            "inspections": [{"note": "meal.tray", "target": [0, 0, -2]}],
        }
        self.assertEqual(camera_path(doc).shape, (5, 7))
        require_exchange(doc, (), (), ("tray",))
        with self.assertRaisesRegex(ValueError, "missing target"):
            require_exchange(doc, (), (), ("strip",))
        with self.assertRaisesRegex(ValueError, "missing subject"):
            require_exchange(doc, ("Chen",), (), ("tray",))
        doc["replays"][1]["samples"][0] = [0, 0, 0, 2, 0, -2, 41]
        with self.assertRaisesRegex(ValueError, "jumped at the hold"):
            camera_path(doc)

    def test_panning_above_the_cast_on_a_reverse_loses_every_subject(self):
        # Keep the original camera, character motion and timed props. Only
        # change the target of a single frame inside the reverse angle.
        for name, tick in (("elder_warning", 359), ("rain_stag", 341), ("street_supper", 255),
                           ("scarred_gate", 171), ("qingfeng_visit", 368)):
            with self.subTest(route=name):
                doc = json.loads((WALK / (name + ".runtime.json")).read_bytes())
                check_dialogue(doc, None, None)
                sample = doc["replays"][0]["samples"][tick]
                sample[3:6] = [sample[0] + 1, sample[1] + 31, sample[2]]
                with self.assertRaisesRegex(ValueError, "no subject"):
                    check_dialogue(doc, None, None)

    def test_checks_the_handoff_between_authored_frames(self):
        # Both end poses have an actor centred. A pan between them can
        # still point straight at the background on an interpolated tick.
        eyes = [{"name": name + " | swing Lower eyelid", "pivot": [x, 0, -2], "samples": [[0] * 3] * 2}
                for name, x in (("A", -1), ("B", 1))]
        take = {"note": "bridge", "samples": [[0, 0, 0, x, 0, -2, 23] for x in (-1, 1)]}
        doc = {"motion": {"tracks": eyes}, "replays": [take]}
        with self.assertRaisesRegex(ValueError, r"no subject at tick 0\.5"):
            require_subject(doc, ("A", "B"))
        for sample in take["samples"]:
            sample[-1] = 61
        require_subject(doc, ("A", "B"))
        with self.assertRaisesRegex(ValueError, "eye line"):
            require_subject(doc, ("A", "Guest"))

    def test_a_floor_masks_a_subject_whose_eyes_still_project_to_centre(self):
        face = {"name": "A | swing Lower eyelid", "pivot": [0, 0, -4], "samples": [[0] * 3] * 2}
        lens = {"note": "roof", "samples": [[0, 2, 0, 0, 0, -4, 40]] * 2}
        doc = {"motion": {"tracks": [face]}, "replays": [lens]}
        slab = np.array([[-2, 1, -3], [2, 1, -3], [2, 1, -1], [-2, 1, -1]], dtype=float)
        indices = np.array([[0, 1, 2], [0, 2, 3]])
        require_subject(doc, ("A",))
        with self.assertRaisesRegex(ValueError, "3 missing"):
            require_subject(doc, ("A",), geometry=(slab, indices))
        require_subject(doc, ("A",), geometry=(slab + [0, 0, -4], indices))

    def test_a_subject_behind_the_lens_cannot_cover_a_gap(self):
        face = {"name": "A | swing Lower eyelid", "pivot": [0, 0, 1], "samples": [[0] * 3] * 2}
        camera = {"note": "gate", "samples": [[0, 0, 0, 0, 0, -2, 48]] * 2}
        doc = {"motion": {"tracks": [face]}, "replays": [camera]}
        with self.assertRaisesRegex(ValueError, "3 missing"):
            require_subject(doc, ("A",))
        face["samples"] = [[0, 0, -2]] * 2
        require_subject(doc, ("A",))

    def test_margins_keep_the_gaze_inside_the_frame_and_require_a_full_track(self):
        camera = np.array([[0, 0, 0, 0, 0, -2, 90]] * 3)
        left = np.array([[0, 1.83, -2]] * 3)
        require_framing("deck", camera, [left], aspect=1.6)
        with self.assertRaisesRegex(ValueError, "no subject"):
            require_framing("deck", camera, [left], aspect=1.6, margin=0.1)
        with self.assertRaisesRegex(ValueError, "trajectory"):
            require_framing("deck", camera, [left[:-1]], aspect=1.6)
        with self.assertRaisesRegex(ValueError, "bounds"):
            require_framing("deck", camera, [left], aspect=1.6, margin=-0.1)


class ReplayTests(unittest.TestCase):
    def test_the_camera_and_cast_share_the_same_clock(self):
        a = [0, 1.3, 0, 1, 1.27, -5, 30]
        b = [0.01, 1.3, 0, 1, 1.27, -5, 31]
        note = "ruins.cells"
        item = dict(dialogue=note, radius=1.5, position=dict(x=0,y=1,z=0))
        doc = dict(motion=dict(tracks=[dict(samples=[[],[]])]))
        with self.assertRaisesRegex(ValueError, "camera"):
            validate_replay("ruins", doc, [item])
        doc["replays"] = [dict(note=note, samples=[a,b])]
        validate_replay("ruins", doc, [item])
        for bad in ([a], [a,a,b], [a, [*b[:6], 33]], [a,[.21,*b[1:]]], [a, [0, 1, 0, 0, 2, 0, 30]],
                    [a,[0, 1, 0, -1, 1, 4, 30]], [[0,0,0,0,50,.5,29],[0,0,0,0,50,-1.5,29]]):
            with self.subTest(samples=bad):
                with self.assertRaises(ValueError):
                    validate_replay("ruins", dict(doc, replays=[dict(note=note,samples=bad)]), [item])
        with self.assertRaisesRegex(ValueError, "prompt"):
            validate_replay("sect_standoff", doc, [item])
        with self.assertRaisesRegex(ValueError, "unbound"):
            validate_replay("blood_kiln", doc, [item])
        with self.assertRaisesRegex(ValueError, "station"):
            validate_replay("ruins", doc, [])


    def test_the_two_tomb_lenses_share_exactly_one_frame(self):
        notes = ("sword_tomb.request", "sword_tomb.startle")
        items = [dict(dialogue=n, radius=1.5, position=dict(x=x, y=1, z=0)) for n,x in zip(notes,(0,35),strict=True)]
        a = dict(note=notes[0], samples=[[0, 1.3, 0, 1, 1.27, -5, 30]] * 178)
        b = dict(note=notes[1], samples=[[35, 1.3, 0, 36, 1.27, -5, 30]] * 304)
        doc = dict(motion=dict(tracks=[dict(samples=[[]] * 481)]))
        validate_replay("sword_tomb", dict(doc, replays=[a,b]), items)
        for bad in ([a], [a,a], [a,b,b], [b,a], [a,dict(b,samples=b["samples"][1:])],
                    [dict(a, samples=a["samples"]+[a["samples"][0]]), dict(b, samples=b["samples"][1:])],
                    [a,dict(b, samples=[a["samples"][-1]] * 304)]):
            with self.assertRaises(ValueError):
                validate_replay("sword_tomb", dict(doc, replays=bad), items)


class MaterialTableTests(unittest.TestCase):
    def setUp(self):
        self.first = dict(name="jade", roughness=0.22, texture="jade.jpg")
        self.second = dict(self.first, roughness=0.47)

    def test_static_sprigs_share_a_draw_without_moving_animated_vertices(self):
        # Atlas and near foliage may be separated by a different material
        # or a moving joint. Their original indices must stay intact.
        fixed = SimpleNamespace(anchor=None, track=None)
        actor = SimpleNamespace(anchor="sequence", track=0)
        buffers = [np.arange(i, i + 3, dtype="<u4") for i in range(0, 12, 3)]
        sections = [fixed, actor, fixed, fixed]
        table, slots = palette([self.first, self.first, self.second, self.first])
        parts, slices = draw_ranges(sections, slots, buffers)
        np.testing.assert_array_equal(np.concatenate(slices), [0, 1, 2, 9, 10, 11, 3, 4, 5, 6, 7, 8])
        self.assertEqual([(p["firstIndex"], p["indexCount"]) for p in parts], [(0, 6), (6, 3), (9, 3)])
        self.assertEqual(parts[1]["track"], 0)
        self.assertNotIn("track", parts[0])
        instances = [{"part": i, "matrix": np.eye(4).ravel().tolist()} for i in range(len(parts))]
        doc = {"version": 3, "materialBinding": "indexed", "materials": table, "parts": parts, "instances": instances}
        self.assertEqual(material_assignments("grove", doc), [self.first, self.first, self.second])
        with self.assertRaisesRegex(ValueError, "Duplicate actor"):
            draw_ranges([actor, actor], slots[:2], buffers[:2])
        with self.assertRaisesRegex(ValueError, "complete indexed triangles"):
            draw_ranges([fixed], [0], [buffers[0][:-1]])
        with self.assertRaises(ValueError):
            draw_ranges([fixed], [0], buffers)

    def record(self, entries):
        table, indices = palette(material for _,material in entries)
        return dict(version=3, materialBinding="indexed", materials=table,
                    parts=[dict(material=index, track=track, anchor="sequence")
                           for index,(track,_) in zip(indices,entries,strict=True)],
                    instances=[dict(part=i,matrix=np.eye(4).ravel().tolist()) for i in range(len(indices))])

    def test_reuse_keeps_all_draws_and_separate_parameters(self):
        cases = [(j,dict(self.first, name=str(k))) for j in range(7) for k in range(50)]
        cases.append((7, dict(self.second, name="2")))
        record=self.record(cases)
        self.assertEqual(len(record["materials"]),51)
        self.assertEqual(material_assignments("crowd",record), [m for _,m in cases])
        with self.assertRaisesRegex(ValueError,"distinct"):
            palette(dict(self.first,name=str(k)) for k in range(257))
        with self.assertRaisesRegex(ValueError,"assignments"):
            palette(self.first for _ in range(12001))

    def test_cocoon_requires_a_unique_shell_and_paired_currents_on_their_own_joints(self):
        parts = [{"anchor": "sequence", "track": t} for t in (0, 1, 1)]
        joints = [{"name": "Cocoon | " + suffix} for suffix in ("rise", "tail to head")]
        doc = {"motion": {"tracks": joints}, "parts": parts}
        shell = {"journeySurface": "silkVeil", "emission": [0, 0, 0]}
        gold = {"journeySurface": "dragonThread", "emission": [2, .8, .2]}
        red = dict(gold, emission=[1, .1, .03])
        verify_cultivation("soul_bloom", doc, [shell, gold, red])
        with self.assertRaisesRegex(ValueError, "misplaced"):
            verify_cultivation("dragon_lake", doc, [shell, gold, red])
        with self.assertRaisesRegex(ValueError, "distinct"):
            verify_cultivation("soul_bloom", doc, [shell, gold, gold])
        for invalid in [dict(shell, texture="wood.png"), dict(shell, wind=1)]:
            with self.assertRaisesRegex(ValueError, "binding"):
                verify_cultivation("soul_bloom", doc, [invalid, gold, red])
        for wrong in (0, -1, 3, None):
            parts[2]["track"] = wrong
            with self.assertRaisesRegex(ValueError, "binding"):
                verify_cultivation("soul_bloom", doc, [shell, gold, red])

    def test_palette_rejects_missing_reordered_extra_and_duplicate_materials(self):
        entries=[(1,self.first),(1,self.second),(2,self.first),(2,self.second)]
        first=self.record(entries)
        for k,value in (("material",True),("material",-1),("material",2),("material",1),("track",2)):
            changed=copy.deepcopy(first)
            changed["parts"][0][k]=value
            with self.assertRaises(ValueError):
                material_assignments("bad",changed)
        for edit in (lambda d:d.pop("materialBinding"),
                     lambda d:d.update(materialBinding="unsupported"),
                     lambda d:d["materials"].append(dict(name="unused")),
                     lambda d:d["materials"].append(self.first),
                     lambda d:d["instances"][1].update(part=0)):
            changed=copy.deepcopy(first)
            edit(changed)
            with self.assertRaises(ValueError):
                material_assignments("bad",changed)

    def test_inline_contract_still_uses_one_material_per_part(self):
        record=self.record([(1,self.first),(1,self.second)])
        record.pop("materialBinding")
        self.assertEqual(material_assignments("old",record),[self.first,self.second])
        record["parts"][1]["material"]=0
        with self.assertRaisesRegex(ValueError,"inline"):
            material_assignments("old",record)


class ClearanceTests(unittest.TestCase):
    def test_islands_split_continuous_collision_volumes_at_stone_edges(self):
        from book import courtyard_islands
        from clearance import spans, standing_volumes, inside

        p = SimpleNamespace(d=np.array([0., 12., 24.]), z=np.ones(3),
                            left=np.full(3, -8.), right=np.full(3, 8.))
        a = dict(left=-5., right=-2., near=3., far=8.)
        b = dict(left=1., right=5., near=16., far=21.)
        p.islands = courtyard_islands(dict(version=4, islands=[a,b]),p)
        self.assertEqual(len(list(spans(p))),8)
        self.assertEqual(len(list(spans(p,footing=True))),8)
        self.assertEqual(len(list(standing_volumes(p))),16)

        def hit(volumes, x, d):
            xyz = np.asarray(((x,1.56,-d), (x,1.57,-d-.001), (x+.001,1.56,-d)))
            return any(inside(list(xyz),planes) for planes in volumes)
        probes = [list(spans(p)), [planes for _,k,planes in standing_volumes(p) if k=="torso"]]
        for volumes in probes:
            self.assertFalse(hit(volumes,-3.,5.))
            self.assertFalse(hit(volumes,3.,18.))
            for x,y in [(-5.5,5),(-1.5,5),(-3,2),(-3,9),(.55,18),(5.51,18),(3,14),(3,23)]:
                self.assertTrue(hit(volumes,x,y),(x,y))
        self.assertTrue(hit(probes[0],-4.931,5.))
        self.assertFalse(hit(probes[1],-5.06,5.))
        self.assertTrue(hit(probes[1],-5.131,5.))

    def test_blocked_or_unpaired_bypasses_fail_at_authoring_time(self):
        from book import courtyard_islands
        p = SimpleNamespace(d=np.array([0., 12., 24.]), z=np.ones(3),
                            left=np.full(3, -8.), right=np.full(3, 8.))
        a = dict(left=-5., right=-2., near=3., far=8.)
        self.assertEqual(courtyard_islands(dict(version=3),p),{})
        for bad in ([],[a,a],[dict(a,near=0.)],[dict(a,left=-7.21)], [dict(a, height=1)],
                    [dict(a,near=False)], [dict(a,right=float("nan"))], [dict(a,far=12.)]):
            with self.assertRaises(ValueError):
                courtyard_islands(dict(version=4,islands=bad),p)
        for item in (dict(version=4),dict(version=3,islands=[a]),dict(version=4,islands=[a],flight={})):
            with self.assertRaises(ValueError):
                courtyard_islands(item,p)
        p.z[1] = .96
        with self.assertRaisesRegex(ValueError, "continuous bypass"):
            courtyard_islands(dict(version=4,islands=[a]),p)

    def test_end_labels_and_curve_clearance_match_the_walk_motor(self):
        from book import checked_stations

        start = {"distance": -5., "left": -1., "right": 1., "height": 0.}
        end = dict(start, distance=10.)
        penultimate = dict(start, district="North bank", distance=9.61)
        length, *_ = checked_stations("walk", [start, penultimate, end])
        np.testing.assert_array_equal(length, [-5., 9.61, 10.])
        for middle in (
            dict(penultimate, distance=9.79),
            dict(penultimate, district="  "),
            dict(penultimate, height=.21),
            dict(penultimate, left=.13, right=2.13),
            dict(penultimate, distance=10.),
        ):
            with self.subTest(middle=middle), self.assertRaises(ValueError):
                checked_stations("walk", [start, middle, end])
        with self.assertRaisesRegex(ValueError, "unreachable district"):
            checked_stations("walk", [start, dict(end, district="Beyond the last step")])

    def setUp(self):
        self.profile = SimpleNamespace(name="walk", d=[0.0, 4.0], left=[-1.0, -1.0], right=[1.0, 1.0], z=[0.0, 0.0])
        self.triangle = np.array([[-2.1, 0.43, -2.0], [-1.9, 0.47, -2.0], [-2.0, 1.43, -2.0]])
        self.faces = np.arange(3)

    def test_a_guide_crossing_the_lens_between_ticks_is_detected(self):
        # The camera looks along -Z. The two end poses leave a clear view.
        # At the halfway point only the central ray intersects the sleeve.
        shirt = np.array([[1.87, -.13, -1], [2.13, -.13, -1], [2, .13, -1]])
        doc = scene()
        arm = doc["motion"]["tracks"][0]
        arm["name"] = "Guide | shoulder"
        arm["samples"][1][0] = -4
        angle = [0, 0, 0, 0, 0, -4, 60]
        doc["replays"] = [dict(note="one", samples=[angle, angle])]
        views = list(moving_foreground(doc, shirt, self.faces, ["Guide"]))
        self.assertEqual([int(mask.sum()) for _, _, mask in views], [0, 1, 0])
        self.assertTrue(views[1][2][7])
        with self.assertRaisesRegex(ValueError, "Missing members"):
            list(moving_foreground(doc, shirt, self.faces, ["Guide", "Missing"]))

    def test_the_two_takes_share_the_cast_tick_but_not_the_lens(self):
        shirt = np.array([[-.21, -.21, -1], [.21, -.21, -1], [0, .21, -1]])
        doc = scene()
        track = doc["motion"]["tracks"][0]
        track["name"] = "Guide | chest"
        track["samples"].append([4, 0, 0, 0, 0, 0, 1])
        a = [0, 0, 0, 0, 0, -4, 60]
        b = [4, 0, 0, 4, 0, -4, 60]
        doc["replays"] = [dict(note="one", samples=[a, a]), dict(note="two", samples=[b, b])]
        views = list(moving_foreground(doc, shirt, self.faces, ["Guide"]))
        self.assertEqual([name for name, _, _ in views], ["one"] * 3 + ["two"] * 3)
        self.assertEqual([bool(mask[7]) for _, _, mask in views], [True, False, False, True, True, True])

    def test_study_can_start_inside_a_rock_with_every_corner_outside_the_frustum(self):
        wall = np.array([[-30, -30, -1], [30, -30, -1], [0, 30, -1]])
        aim = ([0,0,0], [0,0,-5], 50)
        for faces in (self.faces, self.faces[::-1]):
            self.assertEqual(visible_sample_count(*aim, wall, faces.reshape(1,3)), 0)
            for move in ([0,0,2], [0,0,-3.7], [31,0,0]):
                self.assertEqual(visible_sample_count(*aim, wall + move, faces.reshape(1,3)), 15)

    def folded(self):
        record = scene()
        record["route"] = "arena_final"
        track = record["motion"]["tracks"][0]
        track["samples"] = [track["samples"][0]] * 3
        track["name"] = "Tang | stride"
        record["vertexCount"] = 3
        targets = np.zeros((3, 4, 4), dtype="<f4")
        targets[:, 1::2, 2] = 1
        targets[:, 0, 0] = 0.4
        targets[:, 2, 0] = 0.25
        record["cloth"] = dict(track=0, firstVertex=0, vertexCount=3, weights=[[0, 0], [1, 0], [0, 1]],
                               targets=b64encode(targets.tobytes()).decode("ascii"))
        return record, targets

    def test_monitor_uses_one_flat_wound_uv_chart_on_the_camera_mount(self):
        record = scene()
        joint = record["motion"]["tracks"][0]
        joint["name"] = "Broadcast | stabilizer"
        joint["pivot"] = [0, 0, 0.00623]
        record["parts"][0].update(material=0,indexCount=6)
        record["materials"] = [dict(journeySurface="handsetGlass")]
        points = np.array([[.072,-.0405,0,0,0,1],[-.072,-.0405,0,0,1,1],
                           [-.072,.0405,0,0,1,0],[.072,.0405,0,0,0,0]])
        ix = np.array([0,1,2,0,2,3])
        verify_aperture("blood_kiln", record, points, ix)
        for invalid in ([0,1,2,0,3,2], [0,1,2,1,2,3], [0,1,2,0,1,2]):
            with self.assertRaises(ValueError):
                verify_aperture("blood_kiln",record,points,np.array(invalid))
        for index,value in ((2,.001),(4,.1),(5,np.nan)):
            warped=points.copy()
            warped[0,index]=value
            with self.assertRaises(ValueError):
                verify_aperture("blood_kiln",record,warped,ix)
        for key,value in (("pivot",[0,0,0]),("name","Palm"),("appearance",[1,2,3,4])):
            broken=copy.deepcopy(record)
            broken["motion"]["tracks"][0][key]=value
            with self.assertRaises(ValueError):
                verify_aperture("blood_kiln",broken,points,ix)

    def test_airborne_folds_follow_two_distinct_actors_and_settle_after_the_stroke(self):
        clock = np.arange(481)
        for trailing, peaks in ((False, (378, 406, 424)), (True, (386, 413, 430))):
            a, b, c = peaks
            def pulse(at):
                return np.maximum(0, 1 - np.abs(clock - at) / 8)

            curve = np.stack((pulse(a) + .2 * pulse(c), pulse(b)), axis=1)
            check_flight(curve, 24, trailing=trailing)
            # Copy only the opponent's first impulse so the rest window
            # is still valid and cannot hide an exchanged pair of actors.
            wrong = curve.copy()
            wrong[:, 0] = pulse(378 if trailing else 386) + .2 * pulse(c)
            with self.assertRaisesRegex(ValueError, "advances"):
                check_flight(wrong, 24, trailing=trailing)
            for tick, value in ((c, [0, 0]), (a, [1, .15]), (b-2, [0, .08]), (479, [.04, 0])):
                broken = curve.copy()
                broken[tick] = value
                with self.assertRaises(ValueError):
                    check_flight(broken, 24, trailing=trailing)

    def test_departure_and_fee_use_disjoint_tracks_and_independent_weights(self):
        record, targets = self.folded()
        record.update(route="roving_healers", vertexCount=6)
        record["parts"].append({"firstIndex": 3, "indexCount": 3, "anchor": "sequence", "track": 1})
        one = np.array([0, .25, .5, .84, 1, 1, .75, .43, .16, 0])
        left = np.stack((one, np.zeros_like(one)), axis=1)
        walk = np.tile(np.concatenate((left, left[:, ::-1])), (6, 1))
        record["cloth"]["weights"] = walk.tolist()

        def assign(field, scale):
            vectors = targets.copy()
            vectors[:, ::2, 0] *= scale
            record[field]["targets"] = b64encode(vectors.tobytes()).decode("ascii")

        assign("cloth", .5)
        record["expression"] = dict(record["cloth"], track=1, firstVertex=3, weights=np.flipud(walk).tolist())
        assign("expression", .033)
        track = record["motion"]["tracks"][0]
        track.update(name="Messenger | stride", samples=[track["samples"][0]] * len(walk))
        record["motion"]["tracks"].append(dict(track, name="Healer | expression"))
        ids = np.arange(6)
        positions = np.column_stack((np.tile(self.triangle, (2, 1)), np.zeros((6, 5))))
        pairs = check_poses(record, ids, positions)
        self.assertEqual(set(pairs), {0, 1})
        np.testing.assert_allclose(pairs[0].weights[9], (1., 0.))
        np.testing.assert_allclose(pairs[1].weights[9], (0., 1.))
        np.testing.assert_allclose(pairs[0].apply(positions[:3, :3], 9)[:, 0], self.triangle[:, 0] + .2)
        np.testing.assert_allclose(pairs[1].apply(positions[3:, :3], 9)[:, 0], self.triangle[:, 0] + .00825)
        for missing in ("cloth", "expression"):
            incomplete = record.copy()
            del incomplete[missing]
            with self.assertRaisesRegex(ValueError, "Missing or unexpected"):
                check_poses(incomplete, ids, positions)
        for overrides in (
            {"firstVertex": 2}, {"track": 0},
            {"targets": record["cloth"]["targets"]}, {"weights": walk[1:].tolist()},
        ):
            with self.assertRaises(ValueError):
                check_poses(dict(record, expression={**record["expression"], **overrides}), ids, positions)
        for foreign in ("yaochi_elixir", "council"):
            with self.assertRaisesRegex(ValueError, "Missing or unexpected"):
                check_poses(dict(record, route=foreign), ids, positions)

    def test_speech_uses_face_scale_without_a_second_hem_transform(self):
        record, targets=self.folded()
        record["route"]="blood_kiln"
        record["expression"]=record.pop("cloth")
        record["motion"]["tracks"][0]["name"]="Broadcast | expression"
        with self.assertRaises(ValueError):
            check_poses(record, self.faces, np.zeros((3,8)))
        targets[:,::2,0]*=.033
        record["expression"]["targets"]=b64encode(targets.tobytes()).decode("ascii")
        pairs=check_poses(record, self.faces, np.column_stack((self.triangle,np.zeros((3,5)))))
        self.assertEqual(set(pairs), {0})
        self.assertLess(np.linalg.norm(pairs[0].gather[0]),.021)
        for foreign in ("sword_tomb", "sect_sendoff", "yaochi_cell", "ascendant_lodge"):
            with self.assertRaises(ValueError):
                check_poses(dict(record, route=foreign), self.faces, np.column_stack((self.triangle, np.zeros((3,8)))))
        with self.assertRaises(ValueError):
            check_poses(dict(record,cloth=record["expression"]), self.faces, np.zeros((3,8)))
        record["motion"]["tracks"][0]["name"]="Tang | stride"
        with self.assertRaises(ValueError):
            check_poses(record, self.faces, np.column_stack((self.triangle,np.zeros((3,5)))))

    def test_moving_fold_sweeps_through_the_gap_between_two_resting_poses(self):
        self.profile.left = [-0.03, -0.03]
        self.profile.right = [0.03, 0.03]
        record, _ = self.folded()
        vertices = np.zeros((3, 8))
        vertices[:, :3] = self.triangle + [1.8, 0, 0]
        self.assertEqual(sweep(self.profile, record, vertices - [0.8,0,0,0,0,0,0,0], self.faces), 5)
        with self.assertRaisesRegex(ValueError, "0.0208s"):
            sweep(self.profile, record, vertices, self.faces)

    def test_malformed_shape_data_and_shared_vertices(self):
        record, targets = self.folded()
        for key, value in [("vertexCount", 2), ("track", 4), ("firstVertex", -1),
                           ("targets", "AAAA"), ("weights", [[0,0],[1, 0.1],[0,1]])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_poses(dict(record, cloth=dict(record["cloth"], **{key: value})), self.faces, np.zeros((3,8)))
        vertices = np.zeros((3,8))
        vertices[:,:3] = self.triangle
        targets[2, 3, 2] = -1
        record["cloth"]["targets"] = b64encode(targets.tobytes()).decode("ascii")
        with self.assertRaisesRegex(ValueError, "normal reverses"):
            check_poses(record, self.faces, vertices)
        record["parts"].append(dict(firstIndex=0,indexCount=3))
        with self.assertRaisesRegex(ValueError, "shares vertices"):
            check_poses(record, self.faces, vertices)

    def test_walking_through_the_screen_requires_a_stop_after_weight_transfer(self):
        curve = np.zeros((409, 2))
        curve[:200, 0] = np.minimum(1, (200-np.arange(200))/32)
        for tick in (217, 227, 237, 247, 294, 304, 314, 324, 334, 344):
            curve[tick-4:tick+5, 1] = 1 - abs(np.arange(-4, 5))/4
        check_rise(curve, 24)
        for i in (178, 232, 264, 348, 379):
            bad = curve.copy()
            bad[i] = (0, 1)
            with self.assertRaises(ValueError):
                check_rise(bad, 24)
        bad = curve.copy()
        bad[213:222] = 0
        with self.assertRaisesRegex(ValueError, "rhythm"):
            check_rise(bad, 24)
        with self.assertRaises(ValueError):
            check_rise(curve[:-1], 24)

    def test_yard_and_stair_require_complete_alternating_fold_cycles(self):
        one = np.array([0, .25, .5, .84, 1, 1, .75, .43, .16, 0])
        left = np.stack((one, np.zeros_like(one)), axis=1)
        right = left[:, ::-1]
        pair = np.concatenate((left, right))
        for steps in (12, 18, 32):
            walk = np.tile(pair, (steps//2, 1))
            check_steps(walk, 24, steps)
            with self.assertRaises(ValueError):
                check_steps(walk, 24, steps-1)
        simultaneous = pair.copy()
        simultaneous[2, 1] = .13
        for bad in (np.vstack((left,left)),np.vstack((right,left)),np.delete(pair,2,axis=0),simultaneous):
            with self.assertRaises(ValueError):
                check_steps(bad,24,2)

    def test_bows_have_weight_on_the_knees_before_and_after_each_contact(self):
        def curve(count=3, hold=8, recover=True):
            low, high, start = (0., 1.), (1., 0.), (0., 0.)
            pose = [*np.linspace(start, high, 14)]
            for index in range(count):
                up = high if recover or index!=0 else (0.25, 0.75)
                pose.extend(np.linspace(pose[-1], low, 18))
                pose.extend([low] * hold)
                pose.extend(np.linspace(low, up, 16))
            return np.array([*pose,*np.linspace(high, start, 15)])
        check_bows(curve(), 24)
        check_bows(curve(1)[:-15], 24, offering=True)
        for invalid in (curve(1), curve(2)[:-15], curve(1, hold=1)[:-15], curve(1)[:-15:3]):
            with self.assertRaises(ValueError):
                check_bows(invalid, 24, offering=True)
        for bad in (curve(2), curve(4), curve(hold=1), curve(recover=False), curve()[:-4], curve()[::4]):
            with self.assertRaises(ValueError):
                check_bows(bad, 24)
        record,_=self.folded()
        record["route"]="dan_ruins"
        with self.assertRaisesRegex(ValueError, "Incompatible morph bone"):
            check_poses(record,self.faces,np.zeros((3,8)))

    def test_cloth_keeps_the_pin_and_rejects_mixed_transforms(self):
        record=scene()
        torso = copy.deepcopy(record["motion"]["tracks"][0])
        torso["name"] = "Torso"
        torso["samples"][1][:3] = [0, -.62, 0]
        record["motion"]["tracks"].append(torso)
        record["parts"].append(dict(track=1, anchor="sequence", firstIndex=3, indexCount=3))
        track=record["motion"]["tracks"][0]
        track["samples"][1]=track["samples"][0].copy()
        track["hemScale"]=[1,.38]
        check_motion("fold",record,True)
        linear,offset=frames(track)
        np.testing.assert_allclose((linear@np.array([.13,1,-1.8]))+offset,[[.13,1,-1.8]]*3)
        np.testing.assert_allclose((linear@np.array([.13,2,-1.8])+offset)[:,1],[2,1.69,1.38])
        for bad in ([.5,1],[1,0],[1],[1,1.6],[1,np.nan]):
            track["hemScale"]=bad
            with self.assertRaisesRegex(ValueError,"invalid hem contraction"):
                check_motion("fold",record,True)
        track["hemScale"]=[1,.38]
        track["samples"][1][2]=.036
        with self.assertRaisesRegex(ValueError,"invalid hem contraction"):
            check_motion("fold",record,True)

    def test_blade_support_is_independent_of_the_guide_sharing_the_frame(self):
        profile = SimpleNamespace(name="jiange", flight={"takeoff": 1})
        # Metal positions. The last plate is an opaque shoe five cm
        # over the guide's actual deck in the same draw coordinate system.
        def plate(x, h, z):
            return [[x+a, h, z+b] for a,b in ((-.2,-.3),(.2,-.3),(.2,.3),(-.2,.3))]

        points = np.array(plate(0, 0, 0) + plate(-.93, .12, -1.524) + plate(-.93, .17, -1.524))
        indices = np.array([4*j+i for j in range(3) for i in (0,1,2,2,3,0)])
        doc = dict(
            parts=[dict(material=j, anchor="flyingSword", firstIndex=6*j, indexCount=6) for j in range(3)],
            materials=[dict(name="Detail_"+m) for m in ("blade","blade","ink")],
        )
        check_blade_support(profile, doc, points, indices)
        # Boots cannot rescue a missing, low or tilted blade.
        points[8:,1] = .12
        for loss in (0.01, -0.01, -0.12):
            sample = points.copy()
            sample[4:8,1] += loss
            with self.assertRaisesRegex(ValueError, "blade support"):
                check_blade_support(profile, doc, sample, indices)
        points[4,1] += .06
        with self.assertRaisesRegex(ValueError, "blade support"):
            check_blade_support(profile, doc, points, indices)
        doc["parts"] = doc["parts"][2:]
        with self.assertRaisesRegex(ValueError, "missing blade"):
            check_blade_support(profile, doc, points, indices)

    def test_static_street_scene_sweeps_between_foot_samples(self):
        record = {
            "parts": [{"material": 0, "firstIndex": 0, "indexCount": 3}],
            "materials": [{"name": "Resident", "journeySurface": "matter"}],
        }
        # Millimetre-wide obstructions miss a grid of vertical body rays.
        # All three vertices sit outside the foot locus, x = [-.66, .66].
        sleeve = np.array([[.899, .78, -2.037], [.899, .84, -2.039], [.899, .82, -2.041]])
        with self.assertRaisesRegex(ValueError, "Resident blocks torso on span 0"):
            check_static(self.profile, record, sleeve, self.faces)
        sleeve[:, 0] = .901
        check_static(self.profile, record, sleeve, self.faces)
        # A low threshold is below the wider torso. Only the centre
        # reaches it. The support itself remains untouched.
        wall = np.array([[-4., .191, -2.], [4., .191, -2.], [0., .191, -5.]])
        with self.assertRaisesRegex(ValueError, "Resident blocks centre"):
            check_static(self.profile, record, wall, self.faces)
        wall[:, 1] = .189
        check_static(self.profile, record, wall, self.faces)

    def test_static_approach_checks_grade_and_keeps_local_tracks_separate(self):
        record = {
            "parts": [{"material": 0, "firstIndex": 3, "indexCount": 3}],
            "materials": [{"name": "Brass", "journeySurface": "metal"}],
        }
        self.profile.z = [0.0, 1.20]
        rail = np.array([[-.83, 2.25, -2.], [-.86, 2.33, -2.], [-.87, 2.24, -1.99]])
        indices = np.r_[self.faces, self.faces + 3]
        pieces = np.vstack((self.triangle, rail))
        with self.assertRaisesRegex(ValueError, "Brass blocks torso"):
            check_static(self.profile, record, pieces, indices)
        self.profile.z = [0., 0.]
        check_static(self.profile, record, pieces, indices)
        self.profile.z = [0., 1.20]
        record["parts"][0]["anchor"] = "sequence"
        check_static(self.profile, record, pieces, indices)
        del record["parts"][0]["anchor"]
        record["materials"][0]["journeySurface"] = "sparks"
        check_static(self.profile, record, pieces, indices)

    def test_plateau_over_a_climb_with_flagstones_still_present(self):
        self.profile.z = [0.0, 0.8]
        # The first triangle belongs to the path. A second, level sheet
        # cuts across it even though every corner lies outside the lane.
        record = dict(
            parts=[dict(material=0, firstIndex=0, indexCount=3),
                   dict(material=1, firstIndex=3, indexCount=3)],
            materials=[dict(journeySurface="matter"), dict(journeySurface="mountain")],
        )
        points = np.array([
            [-6.0, 0.32, -1.6], [6.0, 0.32, -1.6], [0.0, 0.82, -4.1],
            [-6.0, 0.49, -1.6], [6.0, 0.49, -1.6], [0.0, 0.49, -4.1],
        ])
        with self.assertRaisesRegex(ValueError, "terrain covers"):
            check_terrain(self.profile, record, points, np.arange(6))
        points[3:, 2] -= 0.96
        check_terrain(self.profile, record, points, np.arange(6))

    def test_translated_vault_keeps_every_crossing_triangle_on_a_bend(self):
        route = SimpleNamespace(d=[0., 3., 7.], left=[-1., 1., 0.], right=[1., 3., 2.], z=[0., 0.7, 0.1])
        corridor = np.stack(list(spans(route)))
        rng = np.random.default_rng(258)
        centres = rng.uniform([-10, -2, -11], [10, 4, 2], (160, 1, 3))
        triangles = centres + rng.uniform(-0.73, 0.73, (160, 3, 3))
        triangles[0] = [[-17., 1., -1.5], [15., 1., -1.5], [3., 5., -1.5]]
        points = triangles.reshape(-1, 3)
        ids = np.arange(len(points)).reshape(-1, 3)
        offsets = np.array([[0., 0., 0.], [-1.71, .37, .43], [1.07, -.17, -2.11]])
        reduced, faces = translated_candidates(points, ids, offsets, corridor)
        self.assertLess(len(faces), len(ids))
        self.assertGreater(len(faces), 0)
        for shift in offsets:
            for plane in corridor:
                before = list(intrusions(points + shift, ids, plane))
                after = list(intrusions(reduced + shift, faces, plane))
                np.testing.assert_array_equal(before, after)

    def test_only_the_halfway_frame_touches_the_lane(self):
        # Neither saved frame intersects. Removing interpolation must fail.
        with self.assertRaisesRegex(ValueError, r"0\.0208s"):
            sweep(self.profile, scene(), self.triangle, self.faces)
        self.assertEqual(sweep(self.profile, scene(), self.triangle + [0.0, 2.0, 0.0], self.faces), 3)
        self.assertEqual(sweep(self.profile, scene(), self.triangle + [0.0, 0.0, 6.0], self.faces), 3)

    def test_large_triangle_crosses_lane_with_all_corners_outside(self):
        place = np.array([[-4.0, 1.0, -2.0], [4.0, 1.0, -2.0], [2.0, 2.5, -1.0]])
        with self.assertRaisesRegex(ValueError, r"0\.0000s"):
            sweep(self.profile, scene(), place, self.faces)

    def test_corridor_follows_a_grade_and_a_bend(self):
        self.profile.z = [2.0, 6.0]
        self.profile.left = [-1.0, 3.0]
        self.profile.right = [1.0, 5.0]
        self.assertEqual(sweep(self.profile, scene(), self.triangle, self.faces), 3)
        with self.assertRaisesRegex(ValueError, "crosses walk volume"):
            sweep(self.profile, scene(), self.triangle + [0.0, 4.0, 0.0], self.faces)

    def test_quaternion_sign_never_spins_at_mid_frame(self):
        sample = scene()["motion"]["tracks"][0]
        sample["samples"][1][-1] = -1.0
        rotation, offset = frames(sample)
        np.testing.assert_allclose(rotation[1], np.eye(3))
        np.testing.assert_allclose(offset[1], [2.0, 0.0, 0.0])

    def test_pivot_stays_fixed_through_rotation(self):
        sample = scene()["motion"]["tracks"][0]
        sample["samples"][1] = [0.0, 0.0, 0.0, 0.0, 0.0, 0.6, 0.8]
        r, t = frames(sample)
        for mat, delta in zip(r, t, strict=True):
            np.testing.assert_allclose(mat @ sample["pivot"] + delta, sample["pivot"], atol=1e-6)


class PresentationTests(unittest.TestCase):
    def test_missing_and_tipped_shoe_frames_are_not_grounded(self):
        clip = scene()["motion"]
        mark = dict(track=0, centre=[0,0,0], forward=[.1,-.99])
        clip["soles"] = [mark]
        check_soles("sole", clip)
        for patch in (dict(track=-1), dict(track=1), dict(forward=[0,0]), dict(centre=[0,float("nan"),0])):
            with self.assertRaises(ValueError):
                check_soles("sole", clip | {"soles":[mark | patch]})
        with self.assertRaises(ValueError):
            check_soles("sole", clip | {"soles":[mark] * 25})
        clip["tracks"][0]["samples"][1][3:] = [1,0,0,0]
        with self.assertRaisesRegex(ValueError,"ungrounded shoe"):
            check_soles("sole", clip)


    def test_every_replay_waits_on_a_unique_shared_sample(self):
        self.assertEqual(replay_lengths(481, (108, 246, 372)), (109, 139, 127, 109))
        self.assertEqual(replay_lengths(19, ()), (19,))
        for pauses in ((0,), (480,), (481,), (-1,), (2, 2), (3, 2), (1.1,), (True,)):
            with self.subTest(pauses=pauses), self.assertRaises(ValueError):
                replay_lengths(481, pauses)

    def test_every_sole_is_down_across_the_intermission(self):
        profile = SimpleNamespace(d=np.array([-1, 2]), z=np.array([0, 0]))
        rest = [0., 0., 0., 0., 0., 0., 1.]
        centre = np.array([.107, .00042, -.037])
        shoe = dict(name="Guide | sole +1", pivot=[0., -.00558, 0.], samples=[list(rest) for _ in range(5)])
        check_landing(profile, shoe, centre, 2)
        for index, axis, movement in ((1, 0, .01), (2, 1, .069), (3, 2, .004)):
            lifted = copy.deepcopy(shoe)
            lifted["samples"][index][axis] = movement
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, "at player hold"):
                check_landing(profile, lifted, centre, 2)
        with self.assertRaisesRegex(ValueError, "landing frames"):
            check_landing(profile, shoe, centre, 4)

    def test_slope_requires_the_measured_grade_and_fitted_sole(self):
        profile = SimpleNamespace(d=np.array([-8, 0, 8]), z=np.array([0, 1.6, 1.6]))
        angle = np.arctan(.2) / 2
        shoe = dict(name="Zhang | sole +1", pivot=[0,1.5945,-1],
                    samples=[[0,-.52,3.6,np.sin(angle),0,0,np.cos(angle)],[0,0,0,0,0,0,1]])
        centre = np.array([-.107,1.6005,-1.037])
        forward = np.array([0.,-1.])
        check_grade(profile, shoe, centre, forward)
        for bad in ([0,0,0,1], [-np.sin(angle),0,0,np.cos(angle)]):
            wrong = copy.deepcopy(shoe)
            wrong["samples"][0][3:] = bad
            with self.assertRaisesRegex(ValueError, "tilted"):
                check_grade(profile, wrong, centre, forward)
        with self.assertRaisesRegex(ValueError,"fitting"):
            check_grade(profile, shoe, centre + [.051,0,0], forward)
        with self.assertRaisesRegex(ValueError,"two pairs"):
            check_soles("yaochi_garden",dict(tracks=[shoe],soles=[dict(track=0,centre=centre,forward=forward)]))

    def test_torch_rejects_an_unlit_cap_false_wrist_and_displaced_lens(self):
        doc = scene()
        doc["parts"][0]["material"] = 0
        doc["materials"] = [dict(name="Detail_searchLens", journeySurface="lantern", emission=[4, 6, 9])]
        doc["motion"]["tracks"][0]["name"] = "Chen | hold"
        p = np.array([[-.0328, .9672, -2.165], [.0328, 1.0328, -2.165], [0, 1, -2.161]])
        ids = np.array([0,1,2])
        verify_lamp("dead_site", doc, p, ids)
        for bad in (p + [0,0,.1], p * [2,1,1], p * [1,0,1]):
            with self.assertRaisesRegex(ValueError, "misplaced torch"):
                verify_lamp("dead_site", doc, bad, ids)
        with self.assertRaisesRegex(ValueError, "duplicate torch"):
            verify_lamp("linchuan", doc, p, ids)
        for patch in ({"appearance":[0,0,1,1]}, {"name":"Lin | hold"}):
            wrong = copy.deepcopy(doc)
            wrong["motion"]["tracks"][0].update(patch)
            with self.assertRaisesRegex(ValueError, "held by Chen"):
                verify_lamp("dead_site", wrong, p, ids)
        doc["materials"][0]["emission"] = [0,0,0]
        with self.assertRaisesRegex(ValueError, "invalid emitter"):
            verify_lamp("dead_site", doc, p, ids)


    def test_architecture_is_bound_to_the_same_root_stage(self):
        name = "century_avenue"
        path = "Layers/century_avenue.usdc"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / path
            file.parent.mkdir()
            stage = SimpleNamespace(subLayerPaths=[path], customLayerData={
                "architectureSHA256": hashlib.sha256(b"facade").hexdigest()
            })
            with self.assertRaisesRegex(ValueError, "missing or stale architecture"):
                check_sublayer(name, stage, root)
            file.write_bytes(b"facade")
            check_sublayer(name, stage, root)
            file.write_bytes(b"stale")
            with self.assertRaisesRegex(ValueError, "missing or stale architecture"):
                check_sublayer(name, stage, root)
            stage.subLayerPaths = []
            with self.assertRaisesRegex(ValueError, "unexpected sublayer"):
                check_sublayer(name, stage, root)
            stage.subLayerPaths = [path]
            with self.assertRaisesRegex(ValueError, "unexpected sublayer"):
                check_sublayer("lingxi", stage, root)

    def test_live_disk_rejects_other_routes_static_pictures_and_inverted_images(self):
        material = {"journeySurface": "livingGlass"}
        manifest = dict(materials=[material], parts=[dict(material=0, firstIndex=0, indexCount=12)])
        vertices = np.array(
            [[0, 3, 0, 0, 0.5, 0.5], [1, 3, 0, 0, 1, 0.5], [0, 4, 0, 0, 0.5, 0],
             [-1, 3, 0, 0, 0, 0.5], [0, 2, 0, 0, 0.5, 1]]
        )
        indices = np.array([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1])
        verify_aperture("gate_mirror", manifest, vertices, indices)
        with self.assertRaisesRegex(ValueError, "exactly one"):
            verify_aperture("soul_room", manifest, vertices, indices)
        material["texture"] = "still.png"
        with self.assertRaisesRegex(ValueError, "untextured"):
            verify_aperture("gate_mirror", manifest, vertices, indices)
        del material["texture"]
        vertices[:, 5] = 1 - vertices[:, 5]
        with self.assertRaisesRegex(ValueError, "coordinates"):
            verify_aperture("gate_mirror", manifest, vertices, indices)

    def test_dressing_mirror_rejects_moving_oversize_and_substitute_disks(self):
        disk = {"journeySurface": "bronzeGlass"}
        part = dict(material=0, firstIndex=0, indexCount=12)
        scene = dict(materials=[disk], parts=[part])
        points = np.array([[0, 3, 0, 0, .5, .5], [.41, 3, 0, 0, 1, .5], [0, 3.41, 0, 0, .5, 0],
                           [-.41, 3, 0, 0, 0, .5], [0, 2.59, 0, 0, .5, 1]])
        indices = np.array([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1])
        verify_aperture("yaochi_garden", scene, points, indices)
        for patch in ({"anchor": "sequence"}, {"track": 0}):
            with self.subTest(patch=patch), self.assertRaisesRegex(ValueError, "stand on the table"):
                verify_aperture("yaochi_garden", dict(scene, parts=[{**part, **patch}]), points, indices)
        with self.assertRaisesRegex(ValueError, "untextured"):
            painted = dict(scene, materials=[dict(disk, texture="still.png")])
            verify_aperture("yaochi_garden", painted, points, indices)
        with self.assertRaisesRegex(ValueError, "stand on the table"):
            portal = dict(scene, materials=[dict(disk, journeySurface="livingGlass")])
            verify_aperture("yaochi_garden", portal, points, indices)
        for ratio in (.63, 1.37):
            with self.subTest(ratio=ratio), self.assertRaisesRegex(ValueError, "invalid aperture plane"):
                verify_aperture("yaochi_garden", scene, points * [ratio, ratio, 1, 1, 1, 1], indices)

    def test_only_the_desk_allows_a_live_portrait_bound_to_one_rigid_wrist(self):
        disk = {"journeySurface": "portraitGlass"}
        part = dict(material=0, firstIndex=0, indexCount=12, anchor="sequence", track=0)
        wrist = {"name": "Yu Ci | wrist"}
        doc = dict(materials=[disk], parts=[part], motion={"tracks": [wrist]})
        points = np.array([[0, 3, 0, 0, .5, .5], [.137, 3, 0, 0, 1, .5], [0, 3.137, 0, 0, .5, 0],
                           [-.137, 3, 0, 0, 0, .5], [0, 2.863, 0, 0, .5, 1]])
        indices = np.array([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1])
        verify_aperture("ascension_desk", doc, points, indices)
        with self.assertRaisesRegex(ValueError, "stationary"):
            verify_aperture("gate_mirror", doc, points, indices)
        for field, value in (("name", "Yu Ci | neck"), ("appearance", [0, 1, 2, 3]), ("hemScale", [1.03])):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "rigid wrist"):
                copy = dict(doc, motion={"tracks": [{**wrist, field:value}]})
                verify_aperture("ascension_desk", copy, points, indices)
        for index in (-1, 1, None):
            with self.subTest(track=index), self.assertRaisesRegex(ValueError, "rigid wrist"):
                copy = dict(doc, parts=[dict(part, track=index)])
                verify_aperture("ascension_desk", copy, points, indices)

    def test_duplicate_chapter_numbers_still_require_the_right_page_in_order(self):
        rows = "## 可行走段落\n" + "".join(
            f"| [768](https://fanqienovel.com/reader/{n}) | room |\n" for n in ("5", "6")
        )
        directory = {"5": (1,"768"), "6": (2,"768"), "7": (3,"769")}
        self.assertEqual(check_chapter_sources([["5"], ["6"]], rows, directory), {"5", "6"})
        for invalid in (["6", "5"], ["5"], ["5", "3"]):
            with self.assertRaises(ValueError):
                check_chapter_sources([[page] for page in invalid], rows, directory)
        backwards = rows.replace("/5)", "/z)").replace("/6)", "/5)").replace("/z)", "/6)")
        with self.assertRaisesRegex(ValueError, "publication order"):
            check_chapter_sources([["6"], ["5"]], backwards, directory)
        more = rows.replace("/6)", "/6) · [769](https://fanqienovel.com/reader/7)")
        self.assertEqual(check_chapter_sources([["5"], ["6", "7"]], more, directory), set(directory))
        for mistake in (more.replace("[769]", "[768]"), more.replace("/7)", "/8)"),
                        more.replace("reader/7", "read/7"), more.replace("[769]", "[768]").replace("/7)", "/5)")):
            with self.subTest(mistake=mistake), self.assertRaises(ValueError):
                check_chapter_sources([["5"], ["6", "7"]], mistake, directory)

        for links in ([["5"], ["6"]], [["5", "7"], ["6"]], [["5"], ["6", "6", "7"]]):
            with self.subTest(links=links), self.assertRaisesRegex(ValueError, "Secondary chapter"):
                check_chapter_sources(links, more, directory)

    def test_game_citations_have_the_correct_duplicate_ordinal_and_printed_number(self):
        directory = {"5": (1, "768"), "6": (2, "768"), "7": (3, "769")}
        text = ('stop(.a, "room", "caption", .init(768, 6, part: 2), "story", "enter", '
                'also: [.init(768, 5, part: 1), .init(769, 7)]),')
        self.assertEqual(game_readings(text, directory), [["6", "5", "7"]])
        for old, new in (("part: 1", "part: 2"), (", part: 2", ""), ("769, 7", "768, 7"),
                         ("769, 7", "769, 9"), ("769, 7", "769, 7, part: 1"), ("769, 7", "broken")):
            with self.subTest(change=new), self.assertRaises(ValueError):
                game_readings(text.replace(old, new), directory)

    def test_reviewed_sequence_uses_the_reader_even_across_duplicate_or_skipped_numbers(self):
        directory = {"a": (1, "304"), "b": (2, "305"), "c": (3, "307"), "d": (4, "305")}
        self.assertEqual(check_source_run({"a", "b", "c"}, directory, "a", "c"), 3)
        # A later reader with the same number cannot plug a missing
        # source in the middle, nor can the two valid endpoints.
        with self.assertRaisesRegex(ValueError, "Missing chapter sources.*'b'"):
            check_source_run({"a", "c", "d"}, directory, "a", "c")
        for first, last in (("c", "a"), ("x", "b"), ("a", "x")):
            with self.subTest(first=first, last=last), self.assertRaises(ValueError):
                check_source_run(set(directory), directory, first, last)

    def test_index_keeps_reused_numbers_but_rejects_duplicate_pages(self):
        a, b = "7543642306637726233", "7543998023802552856"
        text = f"reader\tchapter\n{a}\t768\n{b}\t768\n"
        self.assertEqual(published_readers(text), {a: (1, "768"), b: (2, "768")})
        for bad in ("", "reader\tchapter", text.replace(a, b), text.replace("768", "0"),
                    text.replace("768", "768."), text.replace(a, a[:-1])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                published_readers(bad)

    def test_kitchen_and_walk_do_not_share_the_same_clock(self):
        doc = scene()
        doc["parts"].append({"track": 1, "anchor": "sequence", "firstIndex": 3, "indexCount": 3})
        clip = doc["motion"]
        clip["tracks"][0]["samples"].append(clip["tracks"][0]["samples"][1])
        utensil = copy.deepcopy(clip["tracks"][0])
        utensil["name"] = "Kitchen | ladle"
        utensil["samples"][2] = list(utensil["samples"][0])
        clip["tracks"].append(utensil)
        clip["ambientTracks"] = [1]
        check_motion("soul_visit", doc, True)
        for indices in (None, [], [0], [True], [1, 1], [0, 1], [2], [-1]):
            clip["ambientTracks"] = indices
            with self.subTest(indices=indices), self.assertRaises(ValueError):
                check_motion("soul_visit", doc, True)
        clip["ambientTracks"] = [1]
        with self.assertRaisesRegex(ValueError, "ambient cast"):
            check_motion("shelter", doc, True)
        utensil["samples"][2][1] = 0.001
        with self.assertRaisesRegex(ValueError, "does not close"):
            check_motion("soul_visit", doc, True)

    def test_keyframes_require_a_complete_real_animation(self):
        valid = scene()
        check_motion("valid", valid, True)
        for field, value in (("still", 1), ("fps", 30), ("radius", 151), ("focus", [0, 1])):
            doc = copy.deepcopy(valid)
            doc["motion"][field] = value
            with self.assertRaises(ValueError):
                check_motion("broken", doc, True)
        doc = scene()
        del doc["parts"][0]["track"]
        with self.assertRaisesRegex(ValueError, "bone binding"):
            check_motion("broken", doc, True)
        for broken in (
            [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0],
            [2.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
            [2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.02],
        ):
            doc = scene()
            doc["motion"]["tracks"][0]["samples"][1] = broken
            with self.assertRaises(ValueError):
                check_motion("broken", doc, True)

    def test_the_other_bout_must_not_leak_into_the_current_one(self):
        doc = scene()
        track = doc["motion"]["tracks"][0]
        track["appearance"] = [0, 0, 0.03, 1 / 24]
        check_motion("arena", doc, True)
        for invalid in (
            [-1, 0, 0.03, 0.04],
            [0.01, 0.01, 0.03, 0.04],
            [0, 0, 0.007, 0.007],
            [0, 0.022, 0.019, 0.031],
            [0, 0, 0.03, 1],
        ):
            track["appearance"] = invalid
            with self.assertRaisesRegex(ValueError, "invalid appearance"):
                check_motion("arena", doc, True)

    def test_fields_on_actors_cannot_bleach_their_coat(self):
        data = dict(
            parts=[dict(firstIndex=0, indexCount=1500, material=0)],
            materials=[dict(name="Detail_sable", color=[0.016, 0.021, 0.034, 1])],
        )
        tint = np.tile(np.array([0.011, 0.014, 0.026, 1.0]), (1500, 1))
        indices = np.arange(len(tint))
        verify_coat("demon_tower", data, tint, indices)
        tint[99, :3] = 1.0
        with self.assertRaisesRegex(ValueError, "bleaches"):
            verify_coat("demon_tower", data, tint, indices)
        data["materials"][0]["name"] = "Detail_iron"
        with self.assertRaisesRegex(ValueError, "iron texture"):
            verify_coat("demon_tower", data, tint, indices)

    def test_flight_lenses_require_their_own_rigid_carriers(self):
        names = ("ponder", "street", "pass", "wind", "signal", "listen", "sky")
        joints = ("Courier | bank", "Wang Shouyi | arm +1 | wrist", "Wang Shouyi | neck")
        mounts = dict(zip(("pass", "wind", "signal", "listen"), (joints[0], *joints), strict=True))
        views = [
            {"note": "night_dispatch." + name, "eye": [0, 1, -2], "target": [2, 0, 0], "fieldOfView": 36,
             **({"mount": mounts[name]} if name in mounts else {})}
            for name in names
        ]
        items = [{"dialogue": v["note"], "position": {"x": 0, "y": 0, "z": 0}, "radius": 4} for v in views]
        tracks = [{"name": j} for j in joints]
        validate_inspections("night_dispatch", views, items, {"tracks": tracks})
        for data in (
            None, {"tracks": tracks[:-1]}, {"tracks": tracks + tracks[:1]},
            {"tracks": tracks, "ambientTracks": [1]},
            {"tracks": [{**tracks[0], "uniformScale": [1.1]}] + tracks[1:]},
        ):
            with self.assertRaises(ValueError):
                validate_inspections("night_dispatch", views, items, data)
        for i, bad in ((0, joints[0]), (2, None), (4, joints[2])):
            changed = [v.copy() for v in views]
            changed[i]["mount"] = bad
            with self.assertRaises(ValueError):
                validate_inspections("night_dispatch", changed, items, {"tracks": tracks})

    def test_inspections_need_real_distinct_nearby_targets(self):
        names = ["hunter_house.basket", "hunter_house.meal"]
        items = [dict(dialogue=k, position=dict(x=0, y=0, z=0), radius=3.5) for k in names]
        views = [dict(note=k, eye=[0, 1, -2], target=[2, 0, 0], fieldOfView=36) for k in names]
        validate_inspections("hunter_house", views, items)
        for broken in (None, [], views[:1], [views[0]] * 2):
            with self.assertRaises(ValueError):
                validate_inspections("hunter_house", broken, items)
        for part in (
            dict(eye=[2, 2, 0]),
            dict(target=[2, 0, 0, 1]),
            dict(eye=[3, 64, 28]),
            dict(eye=[np.nan, 0, 0]),
            dict(fieldOfView=121),
            dict(note="wetland.phone"),
        ):
            with self.assertRaises(ValueError):
                validate_inspections("hunter_house", [views[0] | part, views[1]], items)
        with self.assertRaises(ValueError):
            validate_inspections("hunter_house", views, items[:1])

    def test_the_cut_through_the_clouds_requires_a_unit_plane_and_valid_age(self):
        valley = dict(lamps=[], mistBank=[-10, 3, 2, 0.09])
        validate_lighting("lingxi_storm", dict(valley, breach=[0.8, 0.6, 0, 8.625]))
        with self.assertRaises(ValueError):
            validate_lighting("lingxi_storm", valley)
        with self.assertRaises(ValueError):
            validate_lighting("lingxi", dict(valley, breach=[0, 1, 0, 8.625]))
        for v in ([0, 0, 0, 1], [1, 0, 1, 1], [1, 0, 0, np.inf], [1, 0, 0], [0, 1, 0, 0]):
            with self.assertRaises(ValueError):
                validate_lighting("lingxi_storm", dict(valley, breach=v))

    def test_barge_clouds_below_planks_cover_both_ends_of_the_crossing(self):
        bank = {"lamps": [], "mistBank": [-187, 187, 38, .052], "mistCeiling": [-12.71, 3.27]}
        for name in ("sky_barge", "grey_omen"):
            validate_lighting(name, bank)
            for invalid in (
                {"lamps": []},
                {"lamps": [], "mistBank": bank["mistBank"]},
                bank | {"mistCeiling": [-14, 3.6]},
                bank | {"mistCeiling": [-33, -26]},
                bank | {"mistBank": [-20, 131, 7, .05]},
                bank | {"mistBank": [-127, 36, 5, .05]},
            ):
                with self.subTest(route=name, rig=invalid), self.assertRaises(ValueError):
                    validate_lighting(name, invalid)

    def test_missing_extra_or_nonfinite_lighting_state_fails(self):
        validate_lighting("gale", dict(lamps=[], swell=0.933))
        for place in ("sword_mist", "pingxi_flight", "lingxi"):
            validate_lighting(place, dict(lamps=[], mistBank=[-10, 3, 2, 0.111]))
            with self.assertRaises(ValueError):
                validate_lighting(place, dict(lamps=[]))
        plain = dict(lamps=[[0, 2, 0, 3]], lampColors=[[0.2, 0.6, 0.4]], landmarkCount=1)
        validate_lighting("plain", plain)
        for invalid in (
            dict(swell=0.9),
            dict(mistBank=[-20, 10, 2, 0.3]),
            dict(lampColors=[]),
            dict(lamps=[[0, 0, 0, np.nan]]),
            dict(landmarkCount=2),
            dict(landmarkCount=True),
        ):
            with self.assertRaises(ValueError):
                validate_lighting("plain", plain | invalid)
        for invalid in ([2, 1, 1, 0.1], [0, 1, 3, 0.1], [-9, 9, 2, 0]):
            with self.assertRaises(ValueError):
                validate_lighting("sword_mist", dict(lamps=[], mistBank=invalid))
        with self.assertRaises(ValueError):
            validate_lighting("gale", dict(lamps=[]))


if __name__ == "__main__":
    unittest.main()
