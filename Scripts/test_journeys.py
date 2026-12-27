"""Negative controls for chapter presentation and swept walking volumes."""

import copy
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from verify_journeys import (
    check_sublayer,
    check_chapter_sources,
    check_motion,
    validate_lighting,
    validate_inspections,
    verify_coat,
    verify_aperture,
)
from clearance import frames, sweep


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


class ClearanceTests(unittest.TestCase):
    def setUp(self):
        self.profile = SimpleNamespace(name="walk", d=[0.0, 4.0], left=[-1.0, -1.0], right=[1.0, 1.0], z=[0.0, 0.0])
        self.triangle = np.array([[-2.1, 0.43, -2.0], [-1.9, 0.47, -2.0], [-2.0, 1.43, -2.0]])
        self.faces = np.arange(3)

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
        check_chapter_sources(["5", "6"], rows)
        for invalid in (["6", "5"], ["5"], ["5", "3"]):
            with self.assertRaises(ValueError):
                check_chapter_sources(invalid, rows)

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
            parts=[dict(firstIndex=0, indexCount=1500)],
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
