"""Optical chart and blink payload tests independent of a running DCC."""

import unittest

import numpy as np
from wanqing import comb, hair_frames, iris
from wanqing.validation import lid_offsets


class IrisTests(unittest.TestCase):
    def test_shared_polar_seam_even_at_the_collarette(self):
        angle = np.linspace(-.5, .5, 201)
        radius = np.linspace(.25, 1., len(angle))
        first = iris.stroma(angle, radius, .31)
        np.testing.assert_allclose(first, iris.stroma(angle + 1, radius, .31), rtol=0., atol=1.e-12)

    def test_radial_fibres_keep_a_dark_limbus_with_no_painted_highlights(self):
        globe = iris.globe(.0138, .00428)
        self.assertEqual(globe.shape, (1024, 1024, 3))
        self.assertTrue(np.isfinite(globe).all())
        self.assertGreater(globe.min(), 0.)
        self.assertLess(globe.max(), .5)
        axis = ((np.arange(iris.SIZE) + .5) / iris.SIZE - .5) * iris.EYE_SPAN
        radius = np.hypot(axis[:, None], axis[None, :]) / .0069
        self.assertLess(globe[radius < .28].max(), .003)
        self.assertGreater(globe[(radius > 1.16) & (radius < 1.34)].mean(), .18)
        body = globe[(radius > .37) & (radius < .71)]
        self.assertLess(globe[(radius > .91) & (radius < .95)].mean(), .36 * body.mean())
        red, green, blue = body.mean(axis=0)
        self.assertGreater(red, green)
        self.assertGreater(green, blue)
        self.assertLess(red, 1.65 * green)
        self.assertGreater(body[:, 0].std(), .012)
        # The iris should not become a bright concentric ring around the pupil.
        bands = [globe[(radius > r) & (radius < r + .055), 0].mean() for r in (.39, .46, .53, .6, .67)]
        self.assertLess(max(bands) / min(bands), 1.16)
        np.testing.assert_array_equal(globe, iris.globe(.0138, .00428))

    def test_impossible_pupil_fails_before_baking(self):
        for diameter in (0., .014, np.nan):
            with self.assertRaisesRegex(ValueError, "diameter"):
                iris.globe(.0138, diameter)


class LashTests(unittest.TestCase):
    def test_all_lash_rows_conserve_transverse_coverage(self):
        centres = (np.arange(64) + .5) / 64
        rows = centres[:, None]
        alpha = comb.lash_alpha(2 * centres[None] - 1, rows)
        self.assertTrue(((0 <= alpha) & (alpha <= 1)).all())
        np.testing.assert_allclose(alpha, alpha[:, ::-1], atol=1.e-7)
        np.testing.assert_allclose(alpha.mean(axis=1), centres, rtol=0, atol=.5 / 64)
        self.assertLess(alpha[0].max(), .05)

    def test_tip_variation_does_not_slide_the_root_during_a_blink(self):
        open_guide = np.zeros((8, 8, 3))
        open_guide[:, :, 1] = np.linspace(0, -.007, 8)
        closed = open_guide + [0., -.001, -.011]
        radius = np.broadcast_to(np.linspace(.000075, .000018, 8), open_guide.shape[:2])
        a, b, width = hair_frames.lashes(open_guide, closed, radius, upper=True)
        np.testing.assert_array_equal(a[:, 0], open_guide[:, 0])
        np.testing.assert_array_equal(b[:, 0], closed[:, 0])
        np.testing.assert_allclose(b - a, closed - open_guide, atol=1.e-12)
        self.assertTrue((np.diff(width, axis=1) < 0).all())
        self.assertGreater(width.min(), 0)
        self.assertLess(width[:, -1].max(), .01 * width[:, 0].min())
        self.assertGreater(np.ptp(a[:, -1, 1]), .0004)
        self.assertGreater(np.ptp(a[:, -1, 0]), .0004)
        self.assertTrue((a[:, -1, 2] > 0.).all())
        lower, closing, faint = hair_frames.lashes(open_guide, closed, radius, upper=False)
        np.testing.assert_allclose(closing - lower, closed - open_guide, atol=1.e-12)
        self.assertTrue((lower[:, -1, 2] < 0.).all())
        self.assertTrue((faint < width).all())

    def test_lid_offsets_are_signed_micrometres_with_a_checked_lift(self):
        vertices = np.zeros((2, 24), "<f4")
        packed = vertices[:, 14:16].view("<i2")
        packed[1] = (-1145, -12480, 1050, -2496)
        np.testing.assert_allclose(lid_offsets(vertices)[1], [-.001145, -.01248, .00105, -.002496])
        for bad in ((0, 0, 0, 0), (0, 12000, 0, -2100), (31000, 12480, 0, -2496)):
            packed[1] = bad
            with self.assertRaises(ValueError):
                lid_offsets(vertices)
