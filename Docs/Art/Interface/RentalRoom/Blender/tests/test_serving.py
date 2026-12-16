"""Check the plan and surface fields independently of the Blender mesh and material nodes."""

import unittest

import numpy as np
import wanqing_braise as braise
import wanqing_kernels as rice
import wanqing_starch as starch


class RiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grains = rice.layout()

    def test_segment_contact_handles_crossing_parallel_and_end_on_pairs(self):
        a = np.array([[1., 0.]] * 5)
        b = np.array([[0., 2.], [1., 0.], [1., 0.], [-1., 0.], [0., 1.]])
        offsets = np.array([[.2, -.4], [1., 2.], [5., 4.], [2., 0.], [4., 5.]])
        gap, normal = rice.separation(offsets, a, b)
        np.testing.assert_allclose(gap, [-.8, 2., 5., 0., 5.], atol=1.e-12)
        np.testing.assert_allclose(np.linalg.norm(normal, axis=1), 1.)
        self.assertTrue(np.all(rice.dot(normal, offsets) >= 0))

    def test_every_kernel_clears_its_neighbours_and_the_rim(self):
        centre, axis, half, radius = self.grains
        self.assertEqual(len(centre), 1178)
        np.testing.assert_allclose(np.linalg.norm(axis, axis=1), 1.)
        ends = centre[:, None] + (half - radius)[:, None, None] * axis[:, None] * np.array([[-1.], [1.]])
        reach = np.linalg.norm(ends, axis=2) + radius[:, None]
        self.assertLess(reach.max(), rice.RADIUS + rice.TOLERANCE)

        # Independent witness for every neighbouring pair. A valid separation
        # axis must separate both endpoints of the two thickened segments.
        i, j = np.triu_indices(len(centre), 1)
        nearby = np.linalg.norm(centre[i] - centre[j], axis=1) < half[i] + half[j] + rice.CLEARANCE
        i, j = i[nearby], j[nearby]
        self.assertGreater(len(i), len(centre))
        rod = (half - radius)[:, None] * axis
        _, normal = rice.separation(centre[j] - centre[i], rod[i], rod[j])
        upper = rice.dot(ends[i], normal[:, None]).max(axis=1) + radius[i]
        lower = rice.dot(ends[j], normal[:, None]).min(axis=1) - radius[j]
        self.assertGreater((lower - upper).min(), .025)

    def test_first_grain_stays_at_the_lift_and_layout_repeats(self):
        np.testing.assert_array_equal(self.grains.centre[0], rice.PICKUP)
        for actual, repeated in zip(self.grains, rice.layout(), strict=True):
            np.testing.assert_array_equal(actual, repeated)

    def test_lower_layer_and_all_eight_material_strips(self):
        colour, rough, height = starch.maps(self.grains)
        self.assertEqual(colour.shape, (512, 512, 3))
        self.assertEqual(rough.shape, height.shape)
        self.assertTrue(np.isfinite(colour).all() and np.isfinite(height).all())
        self.assertTrue(0 < rough.min() < rough.max() < 1)
        self.assertGreater(height[:440].std(), .17)
        strips = np.split(colour[-56:], 8, axis=1)
        self.assertEqual(len({strip.tobytes() for strip in strips}), 8)
        for strip in strips:
            self.assertGreater(np.ptp(strip[:, :, 0]), .12)


class SupperSurfacesTests(unittest.TestCase):
    def test_scoring_does_not_open_the_underside(self):
        x = np.linspace(-50., 56., 4096)
        cut, _ = braise.scoring(x, np.zeros_like(x), np.ones_like(x))
        self.assertEqual(np.count_nonzero(np.diff((cut > .7).astype(int)) == 1), 6)
        closed, _ = braise.scoring(x, np.zeros_like(x), -np.ones_like(x))
        np.testing.assert_array_equal(closed, 0.)

    def test_rays_branch_towards_the_margin(self):
        across = (3 + np.array([0., .25, -.25])) / 16
        root = braise.rays(.08, across)
        tip = braise.rays(.97, across)
        self.assertGreater(root[0], max(root[1:]))
        self.assertLess(tip[0], min(tip[1:]))

    def test_serving_channels_share_their_chart(self):
        for bake in (braise.fin, braise.slivers):
            with self.subTest(bake=bake.__name__):
                rgb, rough, height = bake()
                self.assertEqual(rgb.shape, (256, 256, 3))
                for values in (rgb, rough, height):
                    self.assertEqual(values.shape[:2], rgb.shape[:2])
                    self.assertTrue(np.isfinite(values).all())
                    self.assertGreater(np.ptp(values), .05)
                self.assertTrue(0 < rough.min() < rough.max() < 1)
                self.assertTrue(0 <= rgb.min() < rgb.max() <= 1)
