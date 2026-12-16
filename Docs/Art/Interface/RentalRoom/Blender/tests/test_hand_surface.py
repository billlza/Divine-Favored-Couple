"""Exercise the licensed hand's actual UVs without importing Blender."""

import unittest

import numpy as np
from hand_surface import PIGMENT, bake, fields, keratin, layout, variation
from hand_topology import (
    hand_source,
    indexed_hand,
    nail_axes,
    nail_coordinates,
    nail_limits,
    nail_section,
)
from hand_weights import webbing


class HandSurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = hand_source()

    def test_street_and_closeup_hands_share_the_same_wrist_cut_and_surface(self):
        ids, source = indexed_hand()
        self.assertEqual(len(ids), len(self.source[0]))
        self.assertTrue(np.all(np.diff(ids) > 0))
        for actual, original in zip(source, self.source, strict=True):
            np.testing.assert_array_equal(actual, original)
        samples = fields(source, PIGMENT["ChenHand"], 256)
        colour, normals, roughness = bake(source, "ChenHand", 256)
        np.testing.assert_array_equal(samples[:, :, :3], colour)
        np.testing.assert_array_equal(samples[:, :, 4], roughness)
        self.assertGreater(np.ptp(samples[:, :, 3]), .08)
        dy, dx = np.gradient(samples[:, :, 3], 360 / 256)
        slopes = (1 - 2 * normals[:, :, :2]) / (2 * normals[:, :, 2:] - 1)
        np.testing.assert_allclose(slopes, np.stack((dx, dy), axis=2), atol=1.e-6)

    def test_local_colour_changes_preserve_shared_palm_relief_and_validate_every_channel(self):
        def half_red(points, tone):
            self.assertEqual(points.shape, tone.shape)
            return tone * (.5, 1., 1.)

        dye = PIGMENT["QingranHand"]
        plain = fields(self.source, dye, 256)
        marked = fields(self.source, dye, 256, tint=half_red)
        np.testing.assert_array_equal(plain[:, :, 1:], marked[:, :, 1:])
        self.assertGreater(np.max(plain[:, :, 0] - marked[:, :, 0]), .3)
        for tint in (lambda p, t: t[:, 0], lambda p, t: t * np.nan, lambda p, t: t * 2):
            with self.assertRaisesRegex(ValueError, "Invalid hand pigment"):
                fields(self.source, dye, 256, tint=tint)

    def test_wrist_island_is_rotated_with_zero_stretch(self):
        uv = self.source[-1]
        arm = uv[:, 0, 1] > .5
        mapped = layout(uv)
        self.assertGreater(mapped[arm, :, 1].min(), .73)
        self.assertLess(mapped[arm, :, 0].max(), .4)
        for loop in (1, 2, 3):
            old = np.linalg.norm(uv[:, loop] - uv[:, 0], axis=-1)
            new = np.linalg.norm(mapped[:, loop] - mapped[:, 0], axis=-1)
            np.testing.assert_allclose(new, 4.98 * old, atol=1.e-12)

    def test_crossing_a_chart_and_collapsing_a_face_both_fail(self):
        rest, faces, fingers, uv = self.source
        broken = uv.copy()
        broken[0, 0, 1] = 1 - broken[0, 0, 1]
        with self.assertRaisesRegex(ValueError, "charts"):
            layout(broken)
        collapsed = uv.copy()
        collapsed[0] = uv[0, 0]
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            bake((rest, faces, fingers, collapsed), "ChenHand", 256)

    def test_both_wrist_cuts_have_their_own_uvs_and_share_the_plate_chart(self):
        left, (rest, faces, fingers, uv) = indexed_hand("L")
        right, (other, mirrored, reflected, uv_right) = indexed_hand("R")
        self.assertFalse(np.intersect1d(left, right).size)
        self.assertEqual(len(faces), len(mirrored))
        self.assertLess(uv_right[..., 0].max(), uv[..., 0].min())
        np.testing.assert_allclose(other.mean(axis=0), rest.mean(axis=0), atol=1.e-12)
        np.testing.assert_allclose(reflected, fingers, atol=1.e-12)
        with self.assertRaisesRegex(ValueError, "side"):
            indexed_hand("leftover")

        # Chart each plate on the same 18 by 21 cells as the raised mesh.
        # Resolve the free edge to within a tenth of a body texel.
        x, t = np.meshgrid(np.linspace(-1, 1, 19), np.linspace(0, 1, 22))
        x, t = x.ravel(), t.ravel()
        for finger, chain in enumerate(fingers * 1000):
            lo, hi = nail_limits(finger, x)
            centre, radius = nail_section(finger, t)
            local = np.column_stack((lo + t * (hi - lo), centre + x * radius, np.full_like(x, 3.)))
            points = chain[-1] + local @ np.asarray(nail_axes(chain, finger))
            u, v, height = nail_coordinates(chain, finger, points)
            self.assertLess(np.max(abs(u - x) * radius), .05)
            self.assertLess(np.max(abs(v - t) * (hi - lo)), .05)
            np.testing.assert_allclose(height, 3., atol=1.e-10)

    def test_pigments_are_distinct_but_anatomical_creases_match(self):
        first, first_n, first_r = bake(self.source, "ChenHand", 384)
        second, second_n, second_r = bake(self.source, "QingranHand", 384)
        self.assertGreater(np.mean(second - first), .09)
        for color, prefix in ((first, "ChenHand"), (second, "QingranHand")):
            self.assertGreater(color.min(), .1)
            self.assertLessEqual(color.max(), 1.)
            self.assertGreater(np.mean(np.abs(color - PIGMENT[prefix]) > .01), .08)
        np.testing.assert_array_equal(first_n, second_n)
        np.testing.assert_array_equal(first_r, second_r)
        self.assertGreater(np.ptp(first_r), .26)
        self.assertGreater(first_r.min(), .35)
        self.assertLess(first_r.max(), .85)
        np.testing.assert_allclose(np.linalg.norm(first_n * 2 - 1, axis=2), 1, atol=1.e-6)
        self.assertLess(first_n.min(), .49)
        self.assertGreater(first_n[:, :, 2].min(), .9)

    def test_colour_variation_in_bind_space_is_stable_at_a_uv_seam(self):
        points = self.source[0] * 1000
        whole = variation(points, .48)
        order = np.random.default_rng(4423).permutation(len(points))
        np.testing.assert_allclose(whole[order], variation(points[order], .48), atol=1.e-8)
        self.assertGreater(np.std(whole), .2)

    def test_nail_surface_has_a_clear_bed_and_a_rougher_free_edge(self):
        for prefix in PIGMENT:
            colour, coat, height = keratin(prefix)
            self.assertEqual(colour.shape, (512, 512, 3))
            self.assertEqual(coat.shape, height.shape)
            self.assertTrue((colour >= 0).all() and (colour <= 1).all())
            self.assertGreater(np.std(height), .03)
            self.assertGreater(colour[-8:].mean(), colour[210:280].mean())
            self.assertGreater(coat[-8:].mean(), coat[210:280].mean() + .05)
            self.assertGreater(coat.min(), .27)
            self.assertLess(coat.max(), .69)

    def test_web_weights_respect_skin_connectivity_and_hold_the_nail_beds(self):
        original = np.zeros((8, 6))
        original[[0, 4], 0] = 1.
        original[3, 1] = original[7, 2] = 1.
        original[[1, 2, 5, 6], 0] = .35
        original[[1, 2], 1] = original[[5, 6], 2] = .65
        edges = np.array([[0, 1], [1, 2], [2, 3], [4, 5], [5, 6], [6, 7]])
        points = np.array([[0., 0., 0.], [.4, 0., 0.], [1.1, 0., 0.], [2., 0., 0.],
                           [0., .1, 0.], [.4, .1, 0.], [1.1, .1, 0.], [2., .1, 0.]])
        result = webbing(original, edges, points)
        np.testing.assert_allclose(result.sum(axis=1), 1., atol=1.e-8)
        np.testing.assert_array_equal(result[[0, 3, 4, 7]], original[[0, 3, 4, 7]])
        self.assertTrue((result[:4, 2] == 0).all() and (result[4:, 1] == 0).all())
        self.assertGreater(result[2, 1], result[1, 1])
        with self.assertRaisesRegex(ValueError, "Isolated"):
            webbing(original, edges[1:], points)
        with self.assertRaisesRegex(ValueError, "weights"):
            webbing(original * .7, edges, points)

    def test_web_weights_resolve_short_and_long_edges_in_the_pose(self):
        # The centre lies three times nearer the rigid palm than the pad.
        # Its two connections therefore have conductances in the ratio 9:1.
        points = np.array([[0., 0., 0.], [.001, 0., 0.], [.001, 0., .003]])
        edges = np.array([[0, 1], [1, 2]])
        seed = np.zeros((3, 6))
        seed[0, 0] = seed[2, 4] = 1.
        seed[1, [0, 4]] = .5
        expected = seed.copy()
        expected[1, [0, 4]] = .9, .1
        before = seed.copy()
        result = webbing(seed, edges, points)
        np.testing.assert_array_equal(seed, before)
        np.testing.assert_allclose(result, expected, atol=1.e-9)
        np.testing.assert_allclose(webbing(seed, edges[:, ::-1], points[:, ::-1] * 1.15 + .073), result, atol=1.e-9)
        for bad in (points[:2], points[:, 1:], points + np.nan, points * 0.):
            with self.assertRaises(ValueError):
                webbing(seed, edges, bad)

    def test_web_weights_keep_four_influences_and_preserve_the_total(self):
        points = np.eye(7, 3)
        points[3:, 2] = np.arange(2., 6.)
        edges = np.column_stack((np.arange(6), np.full(6, 6)))
        seed = np.vstack((np.eye(6), np.full((1, 6), 1. / 6.)))
        result = webbing(seed, edges, points)
        np.testing.assert_array_equal(result[:6], seed[:6])
        self.assertEqual(np.count_nonzero(result[6]), 4)
        self.assertAlmostEqual(result[6].sum(), 1.)
        self.assertTrue(np.all(result[6] >= 0.))
