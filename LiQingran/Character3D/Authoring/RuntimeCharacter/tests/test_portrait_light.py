"""Optical and sewing constraints for the portrait and the playing pose."""

import unittest

import numpy as np
from wanqing import damask, dermis, iris, loom, planes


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
