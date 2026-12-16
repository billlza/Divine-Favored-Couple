"""Exercise the metric contact fields independently of Blender and the shader renderer."""

import unittest

import numpy as np
import wanqing_clasts as clasts
from wanqing_tide import Current, Grid, shallows, slate, sod


class ShoalTests(unittest.TestCase):
    def test_refined_shingle_is_closed_at_the_poles_and_along_the_seam(self):
        for rings, sides, steps in ((4, 9, 3), (9, 19, 4), (9, 24, 4)):
            angle = np.arange(sides) * (2 * np.pi / sides)
            height = np.linspace(-.5 * np.pi, .5 * np.pi, rings + 2)[1:-1]
            u, v = np.meshgrid(angle, height)
            part = .2 * np.stack((np.cos(v) * np.cos(u), np.cos(v) * np.sin(u), np.sin(v)), axis=2)
            sphere = np.concatenate((part.reshape(-1, 3), [[0., 0., -.2], [0., 0., .2]]))
            refined = clasts.worn(sphere, sides, steps)
            self.assertEqual(len(refined), sides * steps * ((rings + 1) * steps - 1) + 2)
            faces = clasts.topology(len(refined), sides * steps)
            edges = [(x, y) for face in faces for x, y in zip(face, face[1:] + face[:1], strict=True)]
            self.assertEqual(len(edges), len(set(edges)))
            self.assertEqual(set(edges), {(b, a) for a, b in edges})
            a, b, c = refined[[face[:3] for face in faces]].transpose(1, 0, 2)
            self.assertTrue((np.sum(np.cross(b - a, c - a) * a, axis=1) > 0).all())
            self.assertTrue(np.isfinite(refined).all())
            np.testing.assert_array_equal(clasts.worn(sphere, sides, steps), refined)

    def test_incomplete_or_implausible_rings_are_rejected(self):
        for count, sides in ((19, 0), (39, 8), (8, 2), (402, 10)):
            with self.assertRaisesRegex(ValueError, "profile"):
                clasts.dimensions(count, sides)
        with self.assertRaisesRegex(ValueError, "registered"):
            clasts.worn(np.full((34, 3), np.nan), 8, 3)


class TideTests(unittest.TestCase):
    def setUp(self):
        self.origin = np.array([2.47, -1.36])
        self.along = np.array([.8, -.6])
        u, t = np.meshgrid([-5., -1., 1., 1.75, 8.1], np.linspace(0., 1., 4))
        self.u, self.t = u.ravel(), t.ravel()

    def points(self, t):
        v = .18 * self.u + t * (2.4 + .129 * self.u)
        xy = self.origin + self.u[:, None] * self.along + v[:, None] * (.6, .8)
        return np.column_stack([xy, .036 * self.u + .018 * v])

    def water(self, points):
        return Current(points, self.origin, self.along)

    def test_uv_centres_invert_a_rotated_variable_width_canal(self):
        source = self.points(self.t)
        surveyed = self.water(source)
        np.testing.assert_allclose(surveyed.height_above(source), 0., atol=1.e-12)
        pixels = surveyed.sample(53, 29)
        self.assertEqual(pixels.shape, (29, 53, 3))
        np.testing.assert_allclose(surveyed.height_above(pixels.reshape(-1, 3) + [0., 0., .31]), .31, atol=1.e-12)
        uv = surveyed.texture_coordinates()
        np.testing.assert_allclose(uv[:5, 0], np.arange(5) / 4.)
        np.testing.assert_allclose(uv[:, 1], self.t)
        outside = source[:5] - (.24, .32, .11)
        np.testing.assert_allclose(surveyed.height_above(outside), .4, atol=1.e-12)

    def test_irregular_spacing_is_valid_only_for_the_soil(self):
        grid = self.points(self.t ** 2)
        self.assertEqual(Grid(grid, self.origin, self.along).sample(37, 5).shape, (5, 37, 3))
        with self.assertRaisesRegex(ValueError, "uniform"):
            self.water(grid)
        with self.assertRaisesRegex(ValueError, "cross sections"):
            self.water(self.points(1. - self.t))

    def test_corrupt_mesh_and_invalid_samples_are_rejected(self):
        source = self.points(self.t)
        with self.assertRaisesRegex(ValueError, "row"):
            self.water(source[:-1])
        with self.assertRaisesRegex(ValueError, "frame"):
            Current(source, self.origin, 2 * self.along)
        water = self.water(source)
        with self.assertRaisesRegex(ValueError, "outside"):
            water.height_above(source + (80., 0., 0.))
        with self.assertRaisesRegex(ValueError, "Empty"):
            water.sample(1, 64)
        source[-1, -1] = np.nan
        with self.assertRaisesRegex(ValueError, "frame"):
            self.water(source)

    def test_wet_slates_are_darker_smoother_and_less_abrasive(self):
        wet = slate(96, np.full((96, 96), -.12), 936)
        dry = slate(96, np.full((96, 96), .45), 936)
        self.assertLess(wet[0].mean(), dry[0].mean() * .48)
        self.assertLess(wet[1].mean(), dry[1].mean() - .31)
        self.assertLess(wet[2].std(), dry[2].std() * .72)
        for a, b in zip(wet, slate(96, np.full((96, 96), -.12), 936), strict=True):
            np.testing.assert_array_equal(a, b)

    def test_stone_foam_is_local_and_independent_of_the_depth_response(self):
        xy = self.water(self.points(self.t)).sample(127, 49)[:, :, :2]
        bed = np.full(xy.shape[:2], .32)
        water, roughness, _ = shallows(xy, bed, bed)
        closer = bed.copy()
        closer[:, :42] = .019
        foam, rough, _ = shallows(xy, bed, closer)
        self.assertGreater(foam[:, :42].mean(), water[:, :42].mean() + .14)
        self.assertGreater(rough[:, :42].mean(), roughness[:, :42].mean() + .09)
        np.testing.assert_array_equal(foam[:, 42:], water[:, 42:])
        shallow = shallows(xy, .29 * bed, bed)[0]
        self.assertGreater(shallow.mean(), water.mean())
        with self.assertRaisesRegex(ValueError, "Invalid depth"):
            shallows(xy, bed, -closer)

    def test_tree_shade_does_not_move_the_relief_or_wet_the_turf(self):
        xy = self.water(self.points(self.t)).sample(127, 49)[:, :, :2]
        dry = np.full(xy.shape[:2], .6)
        light = sod(xy, dry, dry * 0.)
        shade = sod(xy, dry, dry)
        mud = sod(xy, dry * .04, dry * 0.)
        for a, b in zip(light[1:], shade[1:], strict=True):
            np.testing.assert_array_equal(a, b)
        self.assertLess(shade[0].mean(), light[0].mean() * .45)
        self.assertLess(mud[1].mean(), light[1].mean() - .28)
