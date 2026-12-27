"""Negative controls for chapter presentation and swept walking volumes."""

import copy
from types import SimpleNamespace
import unittest

import numpy as np

from verify_journeys import check_chapter_sources, check_motion, validate_lighting, verify_coat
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

    def test_missing_extra_or_nonfinite_lighting_state_fails(self):
        validate_lighting("gale", dict(lamps=[], swell=0.933))
        validate_lighting("sword_mist", dict(lamps=[], mistBank=[-10, 3, 2, 0.111]))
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
