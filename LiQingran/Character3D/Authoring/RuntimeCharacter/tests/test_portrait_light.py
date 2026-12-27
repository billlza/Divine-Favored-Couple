"""Optical and sewing constraints for the portrait and the playing pose."""

import unittest

import numpy as np
from wanqing import damask, dermis, forelocks, iris, loom, planes


class PortraitLightTests(unittest.TestCase):
    def test_cartilage_roll_is_blunt_above_the_nostrils(self):
        x = np.linspace(-12., 12., 97)
        points = np.column_stack((x, np.full_like(x, -113.), np.full_like(x, -6.)))
        offset = 1000 * planes.alar_curve(points * .001)
        # The end of the bridge blends into a single rounded tip. Retain
        # the height of the rim and soften the change of depth on each side.
        self.assertGreater(offset[:, 1].min(), -1.)
        self.assertLess(offset[:, 1].min(), -.45)
        self.assertLess(abs(np.gradient(offset[:, 1], x)).max(), .13)
        np.testing.assert_allclose(offset[:, 1:], offset[::-1, 1:], atol=1.e-12)

    def test_tip_and_wings_keep_a_satin_highlight_above_a_matte_rim(self):
        field = dermis.response(np.array([
            [0., -113., -6., 10., .5], [5., -113., -6., 10., .5],
            [8., -110., -13., 10., .5], [0., -105., 14., 10., .5],
        ]))
        tip, wing, rim, bridge = field[:, 3]
        self.assertGreater(min(tip, wing), -.095)
        self.assertLess(abs(tip - wing), .05)
        self.assertLess(max(tip, wing), bridge)
        self.assertGreater(rim, bridge)

    def test_reflection_turns_across_the_wing_and_clears_the_nostril(self):
        # Follow the ridge as it drops away from the rounded tip. The
        # reflection narrows over the wing, then softens down the wall.
        x = np.array([0., 6.8, 11., 7.8])
        z = np.array([-6., -6.3, -7., -13.])
        points = np.column_stack((x, -111. + x * 0, z, 10. + x * 0, .5 + x * 0))
        tip, wing, wall, under = dermis.response(points)[:, 3]
        self.assertLess(wing, tip - .018)
        self.assertGreater(wall, wing + .08)
        self.assertGreater(under, wing + .24)
        points[:, 0] *= -1
        np.testing.assert_allclose(dermis.response(points)[:, 3], [tip, wing, wall, under], atol=1.e-5)

    def test_alar_rim_descends_at_the_corners_without_closing_the_arch(self):
        # A transverse slice through the front of the rolled margin, in millimetres.
        width = np.array([4.8, 7.6, 10.4])
        section = np.column_stack((width, np.full(3, -108.), np.full(3, -12.6)))
        fitted = section + 1000. * planes.alar_curve(.001 * section)
        self.assertGreater(fitted[1, 2] - max(fitted[[0, 2], 2]), .22)
        self.assertGreater(np.diff(fitted[:, 0]).min(), 1.25)
        self.assertLess(fitted[2, 0] - fitted[0, 0], 4.1)

    def test_nostril_return_does_not_pinch_the_septum(self):
        width = np.linspace(4., 12., 129)
        section = np.column_stack((width, np.full_like(width, -108.), np.full_like(width, -12.6)))
        bent = section + 1000 * planes.alar_curve(.001 * section)
        # Preserve at least half the original spacing through the tightest
        # part of the roll, including the two sides of the apex.
        self.assertGreater(np.gradient(bent[:, 0], width).min(), .50)
        self.assertTrue(6.8 < width[bent[:, 2].argmax()] < 8.4)
        green = dermis.response(np.array([[8., -110., -13., 10., .5]]))[0, 1]
        self.assertGreater(green, .65)

    def test_pigment_fades_gradually_into_the_alar_crease(self):
        depth = np.linspace(-99., -113., 57)
        samples = np.tile([8., 0., -13.5, 10., .5], (len(depth), 1))
        samples[:, 1] = depth
        tint = dermis.response(samples)
        self.assertGreater(tint[:, 1].min(), .56)
        self.assertGreater(tint[-1, 0] - tint[-1, 1], .15)
        self.assertLess(np.abs(np.gradient(tint[:, 1], depth)).max(), .09)
        self.assertGreater(tint[-1, 3], tint[0, 3] + .14)

    def test_brow_locks_divide_into_unequal_tapered_ends(self):
        # Use level guides to measure the cut independently of the scalp fitting.
        guides = np.zeros((1501, 15, 3))
        guides[..., 0] = np.linspace(-.075, .075, len(guides))[:, None]
        guides[..., 2] = np.linspace(.15, .04, guides.shape[1])
        ends = [(line[-1, 2], width[-1]) for line, width, _, _ in forelocks.cut(guides, 21)
                if abs(line[-1, 0]) < .021]
        height, radius = np.array(ends).T * 1000.
        self.assertGreaterEqual(len(ends), 7)
        self.assertGreater(np.ptp(height), 5.)
        self.assertLess(np.ptp(height), 9.)
        self.assertLess(radius[height.argmax()], .68 * radius[height.argmin()])
        self.assertGreater(np.abs(np.diff(height)).min(), .6)

    def test_meniscus_highlights_break_up_before_the_dry_lower_lid(self):
        x = np.linspace(27., 38., 65)

        def section(ring):
            sample = np.tile([0., -95., 22., ring, 0.], (len(x), 1))
            sample[:, 0] = x
            return dermis.response(sample)

        wet, dry = section(2.19), section(4.6)
        self.assertLess(wet[:, 3].max(), dry[:, 3].min())
        # The smoother wet patches coincide with a raised film. Random
        # changes in the dry skin should not generate the same response.
        self.assertGreater(np.ptp(wet[:, 3]), 3. * np.ptp(dry[:, 3]))
        self.assertLess(np.corrcoef(wet[:, 3], wet[:, 4])[0, 1], -.7)

    def test_limbal_penumbra_is_wider_along_the_upper_arc(self):
        diameter = .0138
        chart = iris.globe(diameter, .00428)
        middle = iris.SIZE // 2
        radius = .5 * diameter * iris.SIZE / iris.EYE_SPAN
        rows = np.arange(int(.94 * radius), int(1.34 * radius))

        def span(sign):
            green = chart[middle + sign * rows, middle - 10:middle + 10, 1].mean(axis=1)
            normalized = (green - green[0]) / (green[-1] - green[0])
            return np.count_nonzero((normalized > .20) & (normalized < .80))

        self.assertGreater(span(-1), span(1))

    def test_iris_under_the_lid_keeps_pigment_inside_the_shadow(self):
        chart = iris.globe(.0138, .00428)
        # Same radius on the two sides of the pupil, outside both the
        # pupillary frill and the limbal border. Compare in linear light.
        x = slice(iris.SIZE // 2 - 25, iris.SIZE // 2 + 25)
        top = chart[368:412, x, 1]
        bottom = chart[-412:-368, x, 1]
        self.assertGreater(top.mean(), .12 * bottom.mean())
        self.assertLess(top.mean(), .35 * bottom.mean())
        self.assertGreater(bottom.mean(), .05)
        self.assertLess(bottom.mean(), .095)


class SilkTests(unittest.TestCase):
    def test_cuff_return_is_continuous_and_stays_inside_the_brocade(self):
        u = np.linspace(0, 2 * np.pi, 129)[None, :]
        y = np.linspace(0, .5, 1025)[:, None]
        layers = damask.cuff_return(u, y)
        for field, repeat in zip(layers, damask.cuff_return(u, y + .5), strict=True):
            np.testing.assert_allclose(field, repeat, atol=1.e-11)
            np.testing.assert_allclose(field[:, 0], field[:, -1], atol=1.e-11)
            self.assertTrue(np.isfinite(field).all())
            self.assertGreaterEqual(field.min(), 0.)
            self.assertLessEqual(field.max(), 1.)
            self.assertGreater(field.max(axis=0).min(), .70)
            self.assertEqual(field[y[:, 0] < .32].max(), 0.)
            self.assertEqual(field[y[:, 0] > .41].max(), 0.)
        shadow, ridge, stitching = layers
        self.assertTrue(np.all(np.argmax(shadow, axis=0) < np.argmax(ridge, axis=0)))
        self.assertGreater(np.ptp(stitching, axis=1).max(), .75)

    def test_reed_binding_rolls_over_a_cooler_recess(self):
        surface, height, roughness = loom.yardage("Reed", 512)
        # Compare the two continuous courses along a 158 mm repeat.
        v = 1 - (np.arange(len(height)) + .5) / len(height)
        seam = np.abs(v - .896) < .002
        bead = np.abs(v - .905) < .002
        self.assertGreater(height[bead].mean() - height[seam].mean(), .85)
        self.assertGreater(roughness[seam].mean() - roughness[bead].mean(), .08)
        self.assertGreater(surface[bead].mean() - surface[seam].mean(), .08)
