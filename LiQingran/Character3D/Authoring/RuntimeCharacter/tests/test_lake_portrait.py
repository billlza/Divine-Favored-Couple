"""Registration constraints for the lake portrait, in the fitted head frame."""
import unittest

import numpy as np
from wanqing import dermis, hair_frames, lid_arc, likeness, lips, planes


class LakePortraitTests(unittest.TestCase):
    def test_temporal_sweep_tapers_into_brow_and_preserves_socket_radius(self):
        axis = np.linspace(.016, .06, 225)
        points = np.column_stack((axis, np.full_like(axis, -.093), np.full_like(axis, .025)))
        both = np.stack((points, points * [-1, 1, 1]))
        delta = planes.orbital_sweep(both)
        np.testing.assert_allclose(delta[0], delta[1] * [-1, 1, 1])
        self.assertLess(delta[0, 140, 2], -.001)
        np.testing.assert_array_equal(delta[:, :30], 0.)
        np.testing.assert_array_equal(planes.orbital_sweep(points + [0, 0, .025]), 0.)
        centre = [.0315, -.093, .027]
        radii = np.linalg.norm(points - centre, axis=1)
        np.testing.assert_allclose(np.linalg.norm(points + delta[0] - centre, axis=1), radii,
                                   rtol=0., atol=1.e-15)
        self.assertGreater(np.diff(points[:, 0] + delta[0, :, 0]).min(), .00016)

    def test_lower_lash_pigment_does_not_continue_into_the_cheek(self):
        # Sample a complete spoke across the lower tarsal plate. The
        # warm root, wet edge and cheek need to stay optically distinct.
        samples = np.array([[32., -95., 18., ring, 0.] for ring in (2.2, 2.9, 4.8, 6., 8., 10.)])
        rim, root, fold, lower, outer, cheek = dermis.response(samples)
        self.assertLess(rim[3], root[3])
        self.assertGreater(rim[4], fold[4])
        self.assertLess(root[1], .79 * cheek[1])
        self.assertGreater(root[0], root[1])
        for band in (fold, lower, outer):
            self.assertTrue(np.all(abs(band[:3] - cheek[:3]) < .10))

    def test_relaxed_lids_stay_on_the_same_arc_with_their_lashes(self):
        # A pair of upper and lower lash paths, with very different travel.
        base = np.array([[[.031, -.101, .032], [.032, -.102, .033]],
                         [[.029, -.100, .023], [.03, -.101, .022]]])
        shut = base + np.array([[[0., -.0004, -.009]], [[0., -.0002, .0019]]])
        shaped = lid_arc.relaxed(base, shut)
        start = (shaped[0, 0, 2] - base[0, 0, 2]) / (shut[0, 0, 2] - base[0, 0, 2])
        self.assertTrue(.05 < start < .16)

        def pose(opened, t):
            origin = opened.reshape(-1, 3)
            bend = lid_arc.sculpt(origin, shut.reshape(-1, 3)) - origin
            return opened + t * (shut - opened) + lid_arc.weight(t) * bend.reshape(opened.shape)

        for t in np.linspace(0., 1., 41):
            np.testing.assert_allclose(pose(shaped, t), pose(base, start + t * (1. - start)), atol=1.e-12)

    def test_outer_corner_remains_covered_during_eye_relaxation(self):
        # The return of the socket is held fixed; only the middle of the lid moves.
        base = np.array([[.031, -.10, .033], [.047, -.087, .029], [-.047, -.087, .029]])
        closed = base - [0., 0., .006]
        relaxed = lid_arc.relaxed(base, closed)
        np.testing.assert_array_equal(relaxed[1:], base[1:])
        self.assertLess(relaxed[0, 2], base[0, 2])
        self.assertLess(relaxed[0, 1], base[0, 1])

    def test_fine_pore_relief_is_independent_of_pigment(self):
        sample = np.array([[-12.43, -104.793, -36.859, 10., .5], [38.416, -99.978, 32.793, 2.173, 1.]])
        pale, dark = (dermis.response(sample) for _ in range(2))
        for detail, sign in ((pale, 1.), (dark, -1.)):
            def texture(points, pitch, value=sign):
                return np.full(len(points), value if pitch < .5 else .5)
            dermis.microrelief(sample, detail, texture)
            self.assertTrue(np.all(abs(detail[:, :3] - 1.) <= 1.))
        np.testing.assert_array_equal(pale[:, :3], dark[:, :3])
        self.assertTrue(np.all(pale[:, 3:] > dark[:, 3:]))

    def test_wind_lifts_temporal_hairs_and_keeps_both_ends_attached(self):
        guide = np.linspace([-.077, -.018, .048], [-.012, .027, .149], 14)
        reflection = np.array([-1., 1., 1.])
        source = np.tile(guide, (8, 1, 1))
        left = hair_frames.crown_wisps(source, np.zeros(3))
        right = hair_frames.crown_wisps(source * reflection, np.zeros(3))
        np.testing.assert_array_equal(left[:, [0, -1]], source[:, [0, -1]])
        self.assertGreater((right * reflection - left)[:, :, 0].max(), .015)
        self.assertGreater(np.linalg.norm(np.diff(left, axis=1), axis=-1).min(), .001)

    def test_smile_keeps_the_fold_together_and_does_not_pull_the_chin_or_nose(self):
        mouth = np.array([[-20., 8., 2.], [-10., 3., 1.], [0., 0., .45], [10., 3., 1.],
                          [20., 8., 2.], [10., 3., 0.], [0., 0., -.45], [-10., 3., 0.],
                          [0., -10., 24.], [0., 4., -28.], [0., 23., 0.]]) * .001
        marks = np.arange(8)
        shifted = lips.repose(mouth, marks)
        np.testing.assert_array_equal(shifted[8:], 0.)
        np.testing.assert_array_equal(shifted[[1, 2, 3]], shifted[[7, 6, 5]])
        spoken = mouth.copy()
        spoken[5:8, 2] -= .009
        rest = lips.smile(mouth, spoken, marks) + shifted
        self.assertTrue(.044 < rest[4, 0] - rest[0, 0] < .049)
        self.assertTrue(.0008 < rest[2, 2] - rest[6, 2] < .0014)
        self.assertGreater(rest[4, 2] - rest[2, 2], .002)

    def test_chin_descends_before_the_neck_and_retains_positive_spacing(self):
        h = np.linspace(-115., -36., 180)
        points = np.column_stack((np.full_like(h, 11.), np.full_like(h, -83.), h))
        delta = 1000. * likeness.contour(points * .001)
        self.assertTrue(np.all(delta[h < -90.] == 0.))
        self.assertLess(delta[:, 2].min(), -4.)
        self.assertGreater(np.gradient(h + delta[:, 2], h).min(), .5)

    def test_cheek_pigment_changes_no_normal_or_roughness(self):
        sample = np.array([[-28., -97., -16., 10., .5], [28., -97., -16., 10., .5]])
        fleck, clear = dermis.response(sample)
        self.assertTrue(np.all(fleck[:3] < clear[:3] * .85))
        np.testing.assert_array_equal(fleck[3:], clear[3:])
