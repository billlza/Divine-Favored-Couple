"""The bias return uses the existing waistband and follows its skin weights."""

import unittest

import numpy as np
from wanqing import band, grain


class BandTests(unittest.TestCase):
    def setUp(self):
        self.columns = 192
        theta = np.linspace(-np.pi, np.pi, self.columns, endpoint=False)
        outer = np.linspace(.05, -.05, 8)
        height = np.r_[outer, [-.051, -.052, -.051], outer[::-1], [.051, .052, .051]]
        radius = np.r_[np.full(8, .15), [.149, .148, .147], np.full(8, .146), [.147, .148, .149]]
        x = radius[:, None] * np.sin(theta)
        y = -radius[:, None] * np.cos(theta)
        self.cloth = np.stack((x, y, np.broadcast_to(height[:, None], x.shape)), axis=-1).reshape(-1, 3)
        indices = np.arange(len(self.cloth)).reshape(band.ROWS, self.columns)
        share = .5 + self.cloth[:, 2] * 8
        self.skin = np.column_stack((share, 1. - share))
        self.rings = np.stack((indices, np.roll(indices, -1, axis=1)), axis=-1).reshape(-1, 2)
        self.warp = np.stack((indices, np.roll(indices, -1, axis=0)), axis=-1).reshape(-1, 2)

    def test_turn_stays_below_the_rim_and_interpolates_weights_along_the_course(self):
        cloth = self.cloth.copy()
        skin = self.skin.copy()
        folded, weights = band.turn(cloth, skin, self.columns)
        np.testing.assert_array_equal(self.cloth, cloth)
        np.testing.assert_array_equal(self.skin, skin)
        self.assertEqual(folded.shape, cloth.shape)
        self.assertEqual(weights.shape, skin.shape)
        np.testing.assert_allclose(weights.sum(axis=1), 1., atol=1.e-12)
        np.testing.assert_allclose(weights[:, 0], .5 + folded[:, 2] * 8, atol=1.e-12)
        self.assertTrue(np.all(weights >= 0.))
        new = folded.reshape(band.ROWS, -1, 3)
        old = cloth.reshape(new.shape)
        np.testing.assert_array_equal(new[[0, 9, 10, 11, 12, 19, 20, 21]], old[[0, 7, 8, 9, 10, 19, 20, 21]])
        self.assertLess(np.diff(new[:10, :, 2], axis=0).max(), -.001)
        self.assertGreater(np.ptp(new[2, :, 2]), .019)
        offset = np.linalg.norm(new[3, :, :2], axis=1) - .15
        self.assertGreater(offset.max(), .004)
        self.assertLess(offset.max(), .005)
        np.testing.assert_allclose(offset[old[0, :, 0] < 0.], 0., atol=1.e-12)

    def test_only_the_two_turns_over_the_pendant_get_pressed(self):
        def selected(edges):
            return band.pressed_edges(self.cloth, self.columns, edges)

        keep = selected(self.rings)
        np.testing.assert_array_equal(keep, selected(self.rings[:, ::-1]))
        self.assertFalse(selected(self.warp).any())
        np.testing.assert_array_equal(np.unique(self.rings[keep, 0] // self.columns), [2, 3, 4, 5])
        top = self.cloth[self.rings[keep, 0] % self.columns]
        self.assertTrue(np.all((top[:, 0] > 0) & (top[:, 1] < 0)))

    def test_the_turned_chart_closes_on_both_axes(self):
        folded, _ = band.turn(self.cloth, self.skin, self.columns)
        next_row = np.roll(self.rings.reshape(band.ROWS, -1, 2), -1, axis=0)
        faces = np.column_stack((self.warp, next_row.reshape(-1, 2)[:, 1], self.rings[:, 1]))
        uv = grain.courses(folded, faces.ravel(), self.columns, 3, loop=True).reshape(band.ROWS, self.columns, 4, 2)
        grain.check_winding(uv[:, :, [[0, 1, 2], [2, 3, 0]]].reshape(-1, 3, 2), "belt")
        np.testing.assert_allclose(uv[:, -1, 3, 0], 3.)
        np.testing.assert_allclose(uv[-1, :, 1, 0], uv[0, :, 0, 0])

    def test_pinched_courses_and_partial_or_invalid_bindings_fail(self):
        folded = self.cloth.copy().reshape(band.ROWS, -1, 3)
        folded[2, 0] = folded[1, 0]
        with self.assertRaisesRegex(ValueError, "Pinched"):
            band.turn(folded.reshape(-1, 3), self.skin, self.columns)
        for weights in (self.skin[:-1], -self.skin, self.skin * .9, self.skin * np.nan):
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                band.turn(self.cloth, weights, self.columns)
        for edges in (self.rings.astype(float), self.rings[:0], self.rings - 1, self.rings + 1):
            with self.assertRaisesRegex(ValueError, "edges"):
                band.pressed_edges(self.cloth, self.columns, edges)
