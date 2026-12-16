"""Check the mask coordinates, normal filtering and skeleton contract independently of Blender."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np
from wanqing import stature
from wanqing.complexion import half_resolution_mask, pore_normals
from wanqing.occlusion import covered_rays, soften
from wanqing.validation import check_cornea, verify_walk_edit


class StandingHeightTests(unittest.TestCase):
    def test_pin_is_excluded_and_a_short_leg_cannot_hide_behind_the_other(self):
        heights = np.array([1.67313, 1.02, .008, .008, 1.743])
        indices = np.array([4, 1, 0, 2, 3])
        parts = [
            {"id": "Hairpin", "indexStart": 0, "indexCount": 1},
            {"id": "Qingran complexion_1", "indexStart": 1, "indexCount": 2},
            {"id": "Tailored shoe_L_5", "indexStart": 3, "indexCount": 1},
            {"id": "Tailored shoe_R_5", "indexStart": 4, "indexCount": 1},
        ]
        stature.verify(heights, indices, parts)
        heights[3] += .0001
        with self.assertRaisesRegex(ValueError, "R sole"):
            stature.verify(heights, indices, parts)
        with self.assertRaisesRegex(ValueError, "Missing stature"):
            stature.verify(heights, indices, parts[:-1])


class SkinFilterTests(unittest.TestCase):
    def test_transparent_hair_only_blocks_its_share_of_the_sky(self):
        samples = np.array([0, 0, 1, 3])
        fraction = np.array([0., 0., 0., .5])
        alpha = np.array([1., .25, 0., 1.])
        partial = covered_rays(samples, fraction, alpha, 4, 2)
        np.testing.assert_allclose(partial[:3], [.625, 0., 0.])
        self.assertGreater(partial[3], 0.)
        self.assertLess(partial[3], .5)
        # Misses remain in the denominator, even if every ray misses.
        np.testing.assert_array_equal(covered_rays(samples[:0], fraction[:0], alpha[:0], 4, 2), np.zeros(4))
        with self.assertRaisesRegex(ValueError, "Multiple hits"):
            covered_rays(samples, fraction, alpha, 4, 1)
        for invalid in (alpha * 2., fraction - 1., np.full(4, np.nan)):
            with self.assertRaisesRegex(ValueError, "coverage"):
                covered_rays(samples, fraction, invalid, 4, 2)

    def test_mask_centres_and_edges_match_clamped_linear_sampling(self):
        field = np.array([[0., .4], [.6, 1.]])
        expected = [[0., .1, .3, .4], [.15, .25, .45, .55], [.45, .55, .75, .85], [.6, .7, .9, 1.]]
        result = np.vstack([half_resolution_mask(field, 0, 1), half_resolution_mask(field, 1, 4)])
        np.testing.assert_allclose(result, expected, atol=1.e-7)
        with self.assertRaises(ValueError):
            half_resolution_mask(field, 1, 5)

    def test_half_repeat_is_anchored_at_the_bottom_left(self):
        tile = np.empty((4, 4, 3))
        tile[:] = [.5, .5, 1.]
        tile[2:, :2] = [.8, .5, .9]
        neutral = np.broadcast_to([.5, .5, 1], (2, 2, 3))
        expected = np.broadcast_to([.6, 0., .8], neutral.shape)
        np.testing.assert_allclose(pore_normals(neutral, tile, .5), expected, atol=1e-6)

    def test_subpixel_slopes_cancel_and_the_remaining_normal_is_unit_length(self):
        tile = np.empty((4, 4, 3))
        tile[:, 0::2] = [.8, .5, .9]
        tile[:, 1::2] = [.2, .5, .9]
        surface = np.broadcast_to([.5, .5, 1.], (12, 12, 3))
        filtered = pore_normals(surface, tile, 6)
        np.testing.assert_allclose(filtered[:, :, :2], 0, atol=1e-6)
        np.testing.assert_allclose(filtered[:, :, 2], 1, atol=1e-6)
        uneven = pore_normals(surface, tile, 3.37)
        np.testing.assert_allclose(np.linalg.norm(uneven, axis=2), 1, atol=1e-6)
        with self.assertRaises(ValueError):
            pore_normals(surface, tile, np.nan)


class CorneaLightingTests(unittest.TestCase):
    def test_lid_shadow_falls_off_over_multiple_triangles(self):
        shade = np.array([[.03, .10, .38], [.1, .38, .57], [.38, .57, .81]])
        check_cornea(shade, "globe")
        broken = shade.copy()
        broken[1, 2] = .90
        with self.assertRaisesRegex(ValueError, "Faceted lid shadow"):
            check_cornea(broken, "globe")
        with self.assertRaisesRegex(ValueError, "Missing lid shadow"):
            check_cornea(np.zeros_like(shade), "globe")
        for invalid in (shade[:, :2], shade[:0], shade + np.nan, shade - .2):
            with self.assertRaisesRegex(ValueError, "Invalid eye occlusion"):
                check_cornea(invalid, "globe")


class ClothLightingTests(unittest.TestCase):
    def test_nearby_unconnected_layers_do_not_share_a_shadow(self):
        points = np.array([[0, 0, 0], [0, .01, 0], [0, .02, 0], [0, .01, .0001], [0, .02, .0001]])
        edges = np.array([[0, 1], [1, 2], [3, 4]])
        dark = np.array([0., .97, .1, 0., 0.])
        result = soften(points, edges, dark)
        np.testing.assert_array_equal(result[3:], 0)
        self.assertLess(result[1], dark[1])
        self.assertTrue(np.all((result >= 0) & (result <= 1)))
        for value in (0., .75, 1.):
            np.testing.assert_array_equal(soften(points, edges, np.full(len(points), value)), value)
        with self.assertRaises(ValueError):
            soften(points, edges[:-1], dark)
        with self.assertRaises(ValueError):
            soften(points, edges, dark - .001)


class WalkContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[5]
        rig = root / "Sources/DivineFavoredCoupleApp/Resources/LiQingran3D/liqingran.rig.json"
        cls.original = json.loads(rig.read_bytes())

    def test_walk_is_bound_to_the_original_rest_pose_and_preserves_the_arms(self):
        verify_walk_edit(self.original, self.original)
        for name in ("head", "hand_R", "calf_L", "foot_R", "skirt_0"):
            with self.subTest(name=name):
                modified = deepcopy(self.original)
                bone = next(i for i, b in enumerate(modified["bones"]) if b["name"] == name)
                walk = next(c for c in modified["clips"] if c["name"] == "walking")
                walk["frames"][1][bone]["translation"][2] += .02
                with self.assertRaisesRegex(ValueError, "Unexpected motion|Joint stretched"):
                    verify_walk_edit(self.original, modified)
        modified = deepcopy(self.original)
        modified["bones"][0]["inverseBind"][0] += .1
        with self.assertRaisesRegex(ValueError, "Rest skeleton"):
            verify_walk_edit(self.original, modified)


if __name__ == "__main__":
    unittest.main()
