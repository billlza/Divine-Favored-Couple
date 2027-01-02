"""Reopen the checked-in models without scripts and validate their relative assets."""

import sys
import json
import numpy as np
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "Atlas"),
    str(HERE.parent / "Candidates/pingxi-woodland-road"),
    str(HERE.parents[5] / "Scripts"),
]
from book import MODELS, SITES, WALK, route_file
from hashlib import sha256
from movement import rig
from action_contact import verify_action
from drape_checks import COMPANION_DRAPES, DRAPES, GRIPS, RESPONDENTS, SPEAKERS, responses
from board_contact import verify_hand
from inspections import inspections
from replay_camera import takes


def verify(name):
    source = MODELS / (name + ".blend")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    if scene["district"] != name or scene["route"] != sha256(route_file(name).read_bytes()).hexdigest():
        raise ValueError(f"Wrong ground profile in {source}")
    if not scene.camera or not any(ob.type == "MESH" for ob in scene.objects):
        raise ValueError(f"Missing authoring camera or geometry in {source}")
    manifest = json.loads((WALK / (name + ".runtime.json")).read_bytes())
    for authored, stored in (("mist_bank","mistBank"), ("mist_ceiling","mistCeiling")):
        if (authored in scene) != (stored in manifest["lighting"]) or (
            authored in scene and not np.allclose(scene[authored],manifest["lighting"][stored],rtol=0,atol=1e-5)
        ):
            raise ValueError(f"{name}: changed {stored} since export")
    for a, b in zip(manifest.get("inspections", []), inspections(scene), strict=True):
        if a["note"] != b["note"] or a.get("mount") != b.get("mount") or any(
            not np.allclose(a[k], b[k], atol=1.0e-5, rtol=1.0e-6) for k in ("eye", "target", "fieldOfView")
        ):
            raise ValueError(f"{name}: stale close view of {a['note']}")
    for camera, stored in zip(takes(scene), manifest.get("replays", []), strict=True):
        if camera["note"] != stored["note"] or not np.allclose(
            camera["samples"], stored["samples"], rtol=1e-6, atol=1e-5
        ):
            raise ValueError(f"{name}: stale replay camera for {camera['note']}")
    baked = manifest.get("motion")
    clip = rig(scene)
    if (baked is None) != (clip is None):
        raise ValueError(f"{name}: animation data missing from one side of the export")
    if clip:

        def compare(a, b):
            return np.allclose(a, b, rtol=1e-6, atol=1e-5)

        if not all(baked[k] == clip[k] for k in ("fps", "still", "radius", "focus")):
            raise ValueError(f"{name}: different action landmark")
        for a, b in zip(baked.get("soles", []), clip.get("soles", []), strict=True):
            if (
                a.get("track") != b.get("track")
                or not compare(a["centre"], b["centre"])
                or not compare(a["forward"], b["forward"])
            ):
                raise ValueError(f"{name}: detached foot shadow")
        if baked.get("regrowth") != clip.get("regrowth"):
            raise ValueError(f"{name}: stale regrowth chain")
        if baked.get("ambientTracks") != clip.get("ambientTracks"):
            raise ValueError(f"{name}: changed ambient animation set")
        for a, b in zip(baked["tracks"], clip["tracks"], strict=True):
            if (
                a["name"] != b["name"]
                or a.get("appearance") != b.get("appearance")
                or a.get("hemScale") != b.get("hemScale")
                or a.get("uniformScale") != b.get("uniformScale")
                or not compare(a["pivot"], b["pivot"])
                or not compare(a["samples"], b["samples"])
            ):
                raise ValueError(f"{name}: stale joint poses in {a['name']}")
    if name in {"tianquan", "quiet_reply", "array_edge", "silent_peak", "spirit_sight", "crystal_crossing", "bait_plan", "held_answer", "needle_light", "stitched_turtle", "sword_praise", "grey_omen"}:
        from native_performance import native_take
        from native_contact import NativeSkin, recovery, supports

        take = native_take(scene)
        saved = manifest["motion"]["heroine"]
        if (
            take is None
            or not compare(take["origin"], saved["origin"])
            or any(take[key] != saved[key] for key in ("facing", "rigSHA256"))
        ):
            raise ValueError("Changed native actor mark")
        a, b = take["clip"], saved["clip"]
        if (a["name"], a["fps"]) != (b["name"], b["fps"]):
            raise ValueError("Changed native clip")
        for sample, encoded in zip(a["frames"], b["frames"], strict=True):
            for joint, other in zip(sample, encoded, strict=True):
                if (
                    not compare(joint["translation"], other["translation"])
                    or abs(np.dot(joint["rotation"], other["rotation"])) < 0.999999
                ):
                    raise ValueError("Changed native bone pose")
        actor = NativeSkin(saved)
        if name in {"stitched_turtle", "sword_praise"}:
            from conversation_frame import check_lead_exchange

            check_lead_exchange(manifest, actor)
        if name == "crystal_crossing":
            from seated_checks import verify_seat
            verify_seat(scene, actor, saved["costume"])
        elif name == "needle_light":
            from stitch_checks import verify_sewing

            verify_sewing(scene, actor, saved["costume"])
        elif name == "bait_plan":
            from apology_checks import question
            question(scene, actor, clip)
        elif name == "grey_omen":
            from deck_checks import inspection

            inspection(scene, actor, clip, manifest)
        elif name == "sword_praise":
            from praise_checks import check_sway

            check_sway(scene, actor, clip)
        elif name == "stitched_turtle":
            from embroidery_checks import check_reply
            check_reply(scene, actor, clip)
        elif name == "held_answer":
            from apology_checks import reply
            reply(scene, actor, clip)
        elif name == "tianquan":
            recovery(actor)
            supports(scene, actor)
        elif name == "spirit_sight":
            from sight_checks import check_sight
            check_sight(scene, actor, clip)
        elif name == "silent_peak":
            from moon_checks import check_peak
            check_peak(scene,actor,clip,manifest["lighting"]["sun"])
        elif name == "array_edge":
            from array_checks import check_edge
            if not compare(take["marks"],saved["marks"]):
                raise ValueError("Changed exit from the cliff")
            check_edge(scene,actor,take)
        else:
            from quiet_checks import check_reply
            check_reply(scene, actor)
    if ("cloth" in manifest) != (name in DRAPES):
        raise ValueError(f"{name}: unexpected or missing cloth data")
    if ("companionCloth" in manifest) != (name in COMPANION_DRAPES):
        raise ValueError(f"{name}: unexpected or missing companion garment")
    if ("companionExpression" in manifest) != (name in RESPONDENTS):
        raise ValueError(f"{name}: unexpected or missing second speaker")
    if ("expression" in manifest) != (name in SPEAKERS):
        raise ValueError(f"{name}: unexpected or missing expression data")
    if ("grip" in manifest) != (name in GRIPS):
        raise ValueError(f"{name}: unexpected or missing hand closure")
    if name in DRAPES or name in SPEAKERS or name in GRIPS:
        from packing import attachments
        from garment import packet

        tracks = {v["name"]: i for i, v in enumerate(clip["tracks"])}
        # These districts are generated entirely from the chapter mesh.
        import base64

        def vectors(fabric):
            return np.frombuffer(base64.b64decode(fabric["targets"], validate=True), dtype="<f4")

        def check_binding(field, expected, actual):
            if any(expected[k] != actual[k] for k in ("track", "firstVertex", "vertexCount", "weights")):
                raise ValueError(f"{name}: stale {field} binding or curve")
            if not compare(vectors(actual), vectors(expected)):
                raise ValueError(f"{name}: exported {field} shapes differ from Blender")

        compiled = packet(scene, list(attachments(scene, tracks)), tracks)
        for (joint, actual), expected in zip(responses(manifest), compiled.pop("responses", ()), strict=True):
            check_binding(joint, expected, actual)
        for field, expected in compiled.items():
            check_binding(field, expected, manifest[field])
    if name in ("ember_arm","osaka_height"):
        from oni_checks import check_visitor

        check_visitor(scene, clip)
    if name in {"soul_edge", "dragon_breath"}:
        import stand_checks

        if name == "soul_edge":
            stand_checks.check_blade(scene, clip)
        else:
            stand_checks.check_cabinet(scene, clip)
            stand_checks.eye_line(scene,clip,manifest["replays"][-1])
    if name == "river_pass":
        from pass_checks import sword

        sword(scene,clip,manifest)
    if name == "inverted_pool":
        from case_checks import pressing

        pressing(scene,clip)
    if name == "rain_stag":
        from rain_checks import landings

        landings(scene, clip, manifest)
    if name == "unraised_hand":
        from watch_checks import pacing

        pacing(scene, clip, manifest)
    if name == "closed_week":
        from week_checks import closing

        closing(scene, clip, manifest)
    if name == "elder_warning":
        from cat_checks import listening
        from elder_warning import CAT

        listening(scene, clip, CAT[2], elder=True)
    if name == "chorus":
        from cat_checks import listening
        from shadow_choir import AT

        listening(scene, clip, AT[2], elder=False)
    if name in ("golden_flame", "black_smoke"):
        from furnace_checks import at_the_stove

        at_the_stove(scene, clip)
    if name == "quiet_mirror":
        from relief_checks import contemplate

        contemplate(scene, clip, manifest)
    if name == "street_supper":
        from supper_checks import meal

        meal(scene, clip, manifest)
    if name == "night_dispatch":
        from dispatch_checks import transmission

        transmission(scene, clip, manifest)
    if name == "unfamiliar_jade":
        from scent_checks import discovery

        discovery(scene, clip, manifest)
    if name == "qingfeng_visit":
        from qingfeng_checks import offering

        offering(scene, clip)
    if name == "scarred_gate":
        from return_checks import return_walk

        return_walk(scene, clip)
    if name == "black_saber":
        from saber_checks import inspect_draw

        inspect_draw(scene, clip)
    if name == "roof_watch":
        from roof_checks import inspect_roof

        inspect_roof(scene, clip)
    if name == "black_tide":
        from tide_checks import verify_tide

        verify_tide(scene, clip)
    if name == "zhenwu_array":
        from court_contact import court

        court(scene, clip)
    if name == "moon_rescue":
        from dream_checks import inspect_dream

        inspect_dream(scene, clip, manifest)
    if name == "spring_witness":
        from spring_checks import inspect_support

        inspect_support(scene, clip)
    if name == "crystal_crossing":
        from pull_checks import inspect_transfer

        inspect_transfer(scene, clip, manifest)
    if name == "four_patients":
        from ward_checks import bedside_checks

        bedside_checks(scene, clip)
    if name == "twin_manuals":
        from manual_checks import transfer, watch_reply

        transfer(scene, clip)
        watch_reply(scene, clip, manifest["replays"][0])
    if name == "one_use":
        from desk_checks import inspect_exit

        inspect_exit(scene,manifest,clip)
    if name == "jade_boxes":
        from chest_checks import fittings
        from lens_checks import near_field

        fittings(scene, clip, manifest["replays"][0])
        for fixed in ("Pharmacy | cabinets and eaves", "Pharmacy | herbs", "Medicine chest | bench",
                      "Pharmacy | scales and dried bundles"):
            near_field(scene, fixed, manifest["replays"][0])
    if name == "broken_illusion":
        import mirage_checks

        mirage_checks.verify(scene,manifest,clip)
    if name == "closed_city":
        from market_checks import inspect_market

        inspect_market(scene, manifest, clip)
    if name in {"silent_news","two_lamps"}:
        from lens_checks import near_field
        from recovery_checks import seated_visit

        near_field(scene, "Inner court | screens and medicine shelves", manifest["replays"][0])
        if name == "two_lamps":
            near_field(scene, "Inner court | veil supports", manifest["replays"][0])
        seated_visit(scene, clip)
    if name == "immortal_array":
        from lens_checks import near_field

        for element in ("Cloud gap | ridge", "Cloud gap | lateral ranges"):
            near_field(scene, element, manifest["replays"][0])
    if name == "hidden_sign":
        from lens_checks import near_field, verify_bow

        near_field(scene,"Lower court | bamboo and flowering branches",manifest["replays"][1])
        verify_bow(scene,clip)
    if name == "yang_mirror":
        from mirror_checks import check_exchange

        check_exchange(scene,clip)
    if name == "wall_strike":
        from practice_checks import check_impact

        check_impact(scene,clip)
    if name == "jade_report":
        from stand_checks import check_train

        check_train(scene, clip, "Yuning")
    if name == "ghost_disc":
        from stand_checks import check_shards, check_table

        check_shards(scene, clip)
        check_table(scene, clip)
    if name == "reversed_rite":
        from rite_checks import check_rite

        check_rite(scene, clip)
    if name == "auction":
        from auction_checks import verify_auction

        verify_auction(scene, clip)
    if name == "star_chart":
        from star_checks import check_chart

        check_chart(scene, clip)
    if name == "returned_gift":
        from gift_checks import verify_gift

        verify_gift(scene, clip, manifest['replays'][-1])
    if name == "intercept":
        from intercept_checks import check_report

        check_report(scene, clip)
    if name == "arena_final":
        from silver_mask import check

        check(scene, manifest)
    verify_hand(scene, name)
    verify_action(scene, name)
    images = set()
    for material in bpy.data.materials:
        if material.get("scan"):
            tiles = [node.image for node in material.node_tree.nodes if node.type == "TEX_IMAGE"]
            if not tiles:
                raise ValueError(f"Unlinked scan on {name}/{material.name}")
            for image in tiles:
                path = Path(bpy.path.abspath(image.filepath)).resolve()
                if not image.filepath.startswith("//") or path.parent != WALK or not path.is_file():
                    raise ValueError(f"Broken scan on {name}/{material.name}: {path}")
                if min(image.size) < 512:
                    raise ValueError(f"Undecodable scan: {path}")
                images.add(path.name)
    triangles = sum(len(p.data.loop_triangles) for p in scene.objects if p.type == "MESH" and not p.hide_render)
    if not triangles:
        raise ValueError(f"No source triangles in {source}")
    print(f"{name}: {triangles:,} model triangles and {len(images)} relative images", flush=True)


if __name__ == "__main__":
    if not bpy.app.background:
        raise RuntimeError("Run in a separate background Blender process")
    for key in SITES:
        verify(key)
