"""Pose-shared contact, bend direction and the two independent texture charts."""

import unittest

import numpy as np
from wanqing import cloth_light, rain_folds


class LoomTests(unittest.TestCase):
    def test_pressure_keeps_the_armhole_wrist_and_hand_contacts_still(self):
        phase = np.arange(64) * (2 * np.pi / 64)
        panel = rain_folds.elbow(51, np.cos(phase), phase)
        np.testing.assert_array_equal(panel[:7], 0.)
        np.testing.assert_array_equal(panel[45:], 0.)
        self.assertGreater(np.ptp(panel[16:36]), .02)
        # A diagonal fold walks around the arm without a jump at the seam.
        wrapped = rain_folds.elbow(51, np.cos(phase), phase + 2 * np.pi)
        np.testing.assert_allclose(panel, wrapped, atol=1.e-12, rtol=0.)
        theta = np.arange(rain_folds.SKIRT_COLUMNS) * (2 * np.pi / rain_folds.SKIRT_COLUMNS)
        lap = rain_folds.knees(62, theta)
        np.testing.assert_array_equal(lap[:4], 0.)
        np.testing.assert_array_equal(lap[23:32], 0.)
        self.assertGreater(np.ptp(lap[6:21]), .006)
        self.assertGreater(np.ptp(lap[35:52]), .01)
        seam = rain_folds.hem(62, theta)
        np.testing.assert_array_equal(seam[:-7], 0.)
        np.testing.assert_array_equal(seam[-1], 0.)
        self.assertGreater(np.ptp(seam[-6:]), .002)

    def test_capillary_edge_uses_metres_along_the_cloth_independent_of_mesh_density(self):
        rows = np.linspace(.11, 0., 27)
        sections = np.linspace(-.05, .05, 21)
        x, y = np.meshgrid(sections, rows)
        cloth = np.stack((x, y, .7 * y), axis=2)
        wet = cloth_light.soaked_edge(cloth)
        self.assertTrue(np.all(np.diff(wet, axis=0) >= 0.))
        self.assertGreater(wet[-1].min(), .15)
        self.assertGreater(np.ptp(wet[-6]), .1)
        np.testing.assert_array_equal(wet[:12], 0.)
        np.testing.assert_allclose(wet[::2], cloth_light.soaked_edge(cloth[::2]), atol=1.e-7)
        with self.assertRaisesRegex(ValueError, "hem"):
            cloth_light.soaked_edge(cloth[:1])


class ContactTests(unittest.TestCase):
    def setUp(self):
        phase = np.arange(12) * (2. * np.pi / 12)
        self.normals = np.column_stack((np.cos(phase), np.sin(phase), np.zeros(12)))
        self.points = .025 * self.normals
        self.edges = np.column_stack((np.arange(12), np.roll(np.arange(12), 1)))

    def test_released_hand_leaves_most_of_the_sky_open(self):
        poses = np.stack((np.full(12, .80), np.full(12, .04)))
        outer = cloth_light.field(self.points, self.normals, self.edges, poses)
        inner = cloth_light.field(self.points, -self.normals, self.edges[:, ::-1], poses[::-1])
        np.testing.assert_array_equal(outer[:, 0], inner[:, 0])
        np.testing.assert_allclose(outer[:, 1], 1. - inner[:, 1], atol=2.e-6)
        self.assertTrue(np.all((outer[:, 0] > .04) & (outer[:, 0] < .12)))
        self.assertTrue(np.all(outer[:, 1] > .9))
        held = cloth_light.field(self.points, self.normals, self.edges, poses[:1])
        np.testing.assert_allclose(held[:, 0], .80, atol=1.e-6)

    def test_unlit_or_collapsed_samples_fail_before_export(self):
        shade = np.zeros((1, 12))
        with self.assertRaisesRegex(ValueError, "surface"):
            cloth_light.field(self.points, self.normals * 0., self.edges, shade)
        for samples in (shade - .2, shade + np.nan, shade[:, :10], shade[:0]):
            with self.assertRaisesRegex(ValueError, "occlusion"):
                cloth_light.field(self.points, self.normals, self.edges, samples)
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            cloth_light.field(self.points * 0., self.normals, self.edges, shade)

    def test_seam_cannot_split_the_shadow_or_flatten_either_channel(self):
        ids = np.array([0, 1, 2, 1, 2, 3])
        uv = np.array([[.21, .43], [.43, .61], [.67, .38], [.91, .82]])[ids]
        cloth_light.check_seams(uv, ids, 4, "lap")
        with self.assertRaisesRegex(ValueError, "Invalid"):
            cloth_light.check_seams(uv, ids, 5, "missing")
        for axis in (0, 1):
            broken = uv.copy()
            broken[3, axis] -= .1
            with self.assertRaisesRegex(ValueError, "Split"):
                cloth_light.check_seams(broken, ids, 4, "split")
            broken[:, axis] = .5
            with self.assertRaisesRegex(ValueError, "Missing"):
                cloth_light.check_seams(broken, ids, 4, "flat")
