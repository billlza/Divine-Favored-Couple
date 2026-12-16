"""Numerical checks for the contacts, cuts and material fields of the supper scene."""

import math
import unittest

import numpy as np
import wanqing_jus as jus
import wanqing_napkin as napkin
import wanqing_pottery as pottery
from wanqing_stack import landing, settle


class ServingTests(unittest.TestCase):
    def test_crossing_edges_determine_a_contact_without_any_vertex_in_the_other_triangle(self):
        # The triangles span the short side of the other one. At their rightmost
        # crossing, y=0 and x=.5, the supporting wedge rises to z=1.5.
        floor = np.array([[[-2., 0., -1.], [2., 0., 3.], [0., 1., 1.]]])
        strip = np.array([[[-1., -2., .25], [1., -2., .25], [0., 2., .25]]])
        for a, b in ((floor, strip), (floor[:, ::-1], strip[:, ::-1])):
            self.assertAlmostEqual(landing(a, b, np.array([0]))[0], 1.25)

    def test_an_enclosed_vertex_and_the_reversed_contact_give_opposite_offsets(self):
        floor = np.array([[[0, 0, 4], [10, 0, 4], [0, 10, 4]]], float)
        piece = np.array([[[1, 1, 7], [1, 2, 7], [2, 1, 7]]], float)
        self.assertAlmostEqual(landing(floor, piece, np.array([0]))[0], -3)
        self.assertAlmostEqual(landing(piece, floor, np.array([0]))[0], 3)
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            landing(floor, piece + 12, np.array([0]))
        with self.assertRaisesRegex(ValueError, "span"):
            landing(floor, piece, np.array([-1]))
        with self.assertRaisesRegex(ValueError, "span"):
            landing(floor, piece, np.array([9]))
        with self.assertRaisesRegex(ValueError, "contact height"):
            settle(np.array([.1, np.nan]))

    def test_bend_respects_every_span_and_preserves_actual_contact(self):
        gaps = np.array([-.3, -.1, .2, .08, -.3, .05, -.25])
        curve = settle(gaps)
        self.assertTrue(np.all(curve[:-1] >= gaps) and np.all(curve[1:] >= gaps))
        self.assertEqual(tuple(curve[2:4]), (.2, .2))
        self.assertLess(curve[-1], curve[-2])
        self.assertGreater(curve[4], .08)

    def test_dish_uses_the_same_interior_at_the_midpoint_of_a_facet(self):
        angle = math.pi / pottery.SEGMENTS
        for radius, z, _ in pottery.INSIDE[1:]:
            reach = radius * math.cos(angle)
            actual = pottery.base(reach * math.cos(angle), reach * math.sin(angle))
            self.assertAlmostEqual(actual, z * pottery.FLAT, places=10)
        with self.assertRaisesRegex(ValueError, "beyond"):
            pottery.base(.081, .0)

    def test_each_spray_meets_the_same_colour_and_normal_field_at_the_seam(self):
        v = np.linspace(.021, .954, 317)[:, None]
        u = np.linspace(-.009, .011, 11)[None, :]
        for left, right in zip(pottery.pigment(u, v), pottery.pigment(u + 1, v), strict=True):
            np.testing.assert_allclose(left, right, atol=1.e-10, rtol=0)
            self.assertTrue(np.isfinite(left).all())
            self.assertGreater(np.std(left), .02)

    def test_sauce_occlusion_preserves_the_height_and_roughness_of_the_oil(self):
        patterned = []
        for recipe in jus.POTS:
            bright, wet, gloss = jus.surface(recipe, 0.)
            dark, height, roughness = jus.surface(recipe, .91)
            self.assertTrue((0 < dark).all() and (dark < bright).all() and (bright < 1.).all())
            self.assertTrue((roughness > 0).all() and (roughness < 1).all())
            np.testing.assert_array_equal(wet, height)
            np.testing.assert_array_equal(gloss, roughness)
            patterned.append(height)
        self.assertGreater(np.std(patterned, axis=0).mean(), .016)

    def test_single_square_turns_back_twice_with_unbroken_grain(self):
        vertices, chart = napkin.fold()
        sheet, underside = vertices.reshape(2, *chart.shape[:2], 3)
        self.assertTrue((np.diff(chart[..., 0], axis=1) > 0).all())
        self.assertTrue((np.diff(chart[..., 1], axis=0) > 0).all())
        self.assertAlmostEqual(np.min(vertices[:, 2]), .000135)
        self.assertLess(np.max(vertices[:, 2]), .019)
        self.assertGreater(np.linalg.norm(sheet - underside, axis=2).min(), .0007)
        layers = sorted(float(sheet[row, col, 2]) for row in (9, -9) for col in (9, -9))
        self.assertGreater(np.diff(layers).min(), .00035)
