"""Regression tests in the shared head frame used by all three exports."""

import unittest

import numpy as np

from wanqing import dermis, hair_frames, lid_arc


class LakeExpressionTests(unittest.TestCase):
    def test_relaxation_shapes_the_arch_without_pulling_both_corners(self):
        x = np.array([.018, .027, .031, .038, .044])
        opened = np.column_stack([x, np.full_like(x, -.098), np.full_like(x, .031)])
        shut = opened - [0., 0., .008]
        rest = lid_arc.relaxed(opened, shut)
        travel = opened[:, 2] - rest[:, 2]
        self.assertGreater(travel[2], travel[1])
        self.assertGreater(travel[2], travel[3])
        self.assertGreater(travel[1], travel[0])
        self.assertEqual(travel[4], 0.)
        mirror = [-1, 1, 1]
        np.testing.assert_allclose(lid_arc.relaxed(opened * mirror, shut * mirror), rest * mirror)

    def test_lid_roll_is_drier_and_less_saturated_than_the_lash_root(self):
        x = np.linspace(25., 39., 25)
        def sample(ring, height):
            return dermis.response(np.column_stack([x, *[np.full_like(x, v)
                                                         for v in (-98., height, ring, 0.)]]))
        root, roll, cheek = sample(2.2, 19.), sample(5., 19.), sample(10., 7.)
        self.assertTrue((roll[:, 3] > root[:, 3]).all())
        self.assertTrue((roll[:, 3] > cheek[:, 3]).all())
        self.assertTrue((roll[:, 0] / roll[:, 1] < root[:, 0] / root[:, 1]).all())
        self.assertTrue((roll[:, :3] < cheek[:, :3]).all())

    def test_a_gust_separates_the_outer_lengths_but_holds_the_neck(self):
        guide = np.linspace([-.034, .081, 1.56], [-.046, .124, .92], 41)
        early, late = (hair_frames.hanging_guide(guide, guide, g) for g in (-.92, .92))
        def lengths(path):
            return np.linalg.norm(np.diff(path, axis=0), axis=1)
        for curve in (early, late):
            np.testing.assert_allclose(curve[:7], guide[:7])
            np.testing.assert_allclose(lengths(curve), lengths(guide), atol=1.e-12)
        # The tip curls back under the lock. Test both the lateral
        # separation of the lengths and the tip distance in 3D.
        self.assertGreater(abs(early[:, 0] - late[:, 0]).max(), .03)
        self.assertGreater(np.linalg.norm(early[-1] - late[-1]), .03)
