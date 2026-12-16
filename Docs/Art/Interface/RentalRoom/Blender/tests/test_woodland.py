"""Numerical regressions for the UV charts shared by the hand, woodland and room assets."""

import unittest

import numpy as np
from uv_fields import bleed, raster
from wanqing_fur import clumps, tufts
from wanqing_ink import PLACEMENT, inscription
from wanqing_lacquer import enamel, timber
from wanqing_pelage import coat, garnet
from wanqing_trail import BASINS, EXTENT, hollows, sampling


class ChartTests(unittest.TestCase):
    def test_adjacent_float32_panels_do_not_both_reject_a_pixel_on_their_seam(self):
        # A 64-pixel crop of the two triangles meeting at (909, 784)
        # on the right sleeve. Preserve their exact single-precision UVs.
        uv = np.array([[134152, 925125], [518334, 925125],
                       [481804, 515386], [790282, 515386]], dtype=np.float32) / (2.**20)
        faces = np.array([[0, 1, 2], [1, 3, 2]])
        expected = np.array([29.5, 32.5]) / 64
        for winding in (faces, faces[::-1], faces[:, ::-1]):
            field = raster(uv, winding, uv[winding], 64)
            np.testing.assert_allclose(field[32, 29], expected, atol=1.e-7)
            self.assertTrue(np.isnan(field[32, 5]).all())

    def test_pixel_centres_are_the_same_on_a_quad_and_its_triangles(self):
        values = np.array([(0., 0.), (1., 0.), (1., 1.), (0., 1.)])
        centre = (np.arange(8) + .5) / 8
        expected = np.stack(np.meshgrid(centre, centre), axis=2)
        for domain in (np.array([[0, 1, 2, 3]]), np.array([[2, 1, 0], [3, 2, 0]])):
            np.testing.assert_array_equal(raster(values, domain, values[domain], 8), expected)
        for order in ((-1, 1, 3), (0, 1, 4)):
            with self.assertRaises(ValueError):
                raster(values, np.array([order]), values[None, :3], 8)
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            raster(values, np.array([[0, 1, 2]]), values[None, [1, 1, 2]], 8)

    def test_gutter_never_borrows_the_opposite_edge(self):
        for origin in ((0, 0), (-1, -1), (0, -1), (-1, 0)):
            data = np.zeros((7, 6, 3))
            data[origin] = [1, .4, .89]
            covered = data[:, :, 0] > 0
            bleed(data, covered, 2)
            yy, xx = np.indices(covered.shape)
            expected = abs(yy - origin[0] % len(yy)) + abs(xx - origin[1] % yy.shape[1]) <= 2
            np.testing.assert_array_equal(data[:, :, 0] > 0, expected)
            self.assertEqual(covered.sum(), 1)
            self.assertTrue(np.all(data[expected] == data[origin]))


class WoodlandTests(unittest.TestCase):
    def test_hollows_end_inside_the_finite_mirror_and_stay_in_bounds(self):
        x, y, field = sampling()
        x0, x1, y0, y1 = EXTENT
        self.assertTrue((np.diff(x) > 0).all() and (np.diff(y) > 0).all())
        rows, columns = np.nonzero(field)
        self.assertTrue(np.all((x[columns] > x0) & (x[columns] < x1) & (y[rows] > y0) & (y[rows] < y1)))
        self.assertTrue(np.all((field >= 0) & (field <= 1)))
        self.assertGreater((field == 1).sum(), 30)
        for a, b, *_ in BASINS:
            self.assertGreater(float(hollows(a, b)), .91)

    def test_hair_follows_a_turned_face_without_changing_its_chart(self):
        rest = np.array([[.08, -.49, .661], [.18, -.49, .661], [.13, -.49, .797]])
        faces = np.array([[0, 1, 2]])
        chart = np.array([[[.1, .1], [.8, .1], [.1, .8]]])
        turn = np.array([[0., 1., 0.], [-1., 0., 0.], [0., 0., 1.]])
        move = [.31, -.18, .032]
        hair, pigment = clumps(rest, rest, faces, chart, 193, 78)
        altered, uv = clumps(rest, rest @ turn + move, faces, chart, 193, 78)
        np.testing.assert_allclose(hair @ turn + move, altered, atol=1.e-7)
        np.testing.assert_array_equal(pigment, uv)
        self.assertTrue(np.all(uv > .1) and np.all(uv.sum(axis=-1) < .9))
        roots = hair[:, :2].mean(axis=1)
        np.testing.assert_allclose(roots[:, 1] - rest[0, 1], .00074, atol=1.e-7)
        vertices, triangles, chart = tufts(hair, pigment)
        a, b, c = vertices[triangles].transpose(1, 0, 2)
        self.assertTrue(np.all(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1.e-9))
        self.assertEqual(chart.shape, (193 * 3, 3, 2))

    def test_noise_is_anchored_to_the_skin_not_its_texture_island(self):
        grid = np.random.default_rng(14).uniform(-1., 1., (9, 9, 9))
        points = np.array([[81., -633., 814.], [-41., -720., 778.], [51., -614., 783.]])
        normals = np.tile([0., -1., 0.], (len(points), 1))
        first = coat(grid, points, normals)
        np.testing.assert_array_equal(first[[2, 0, 2]], coat(grid, points[[2, 0, 2]], normals))
        self.assertTrue(np.all((first[:, 3] > .16) & (first[:, 3] < .82)))
        iris = garnet()
        self.assertLess(iris[128, 239].max(), .02)
        self.assertGreater(iris[128, 288:348, 0].mean(), .40)
        self.assertGreater(iris[128, 288:348, 0].mean(), 4 * iris[128, 288:348, 1].mean())


class HouseholdTests(unittest.TestCase):
    def test_handwriting_reads_downwards_and_leaves_a_margin(self):
        ink = inscription(512)
        self.assertEqual("".join(row[0] for row in sorted(PLACEMENT, key=lambda item: -item[2])), "陈怀安")
        self.assertTrue(np.all((ink >= 0) & (ink <= 1)))
        for _, cx, cy, _, _ in PLACEMENT:
            tile = ink[int((cy - .093) * 512):int((cy + .093) * 512), int((cx - .11) * 512):int((cx + .11) * 512)]
            self.assertGreater(tile.mean(), .12)
            self.assertLess(tile.mean(), .31)
        self.assertFalse(ink[:, :170].any() or ink[:, -170:].any())

    def test_aged_coatings_have_registered_pigment_roughness_and_relief(self):
        for procedure, direction in ((timber, 1), (enamel, -1)):
            colour, rough, relief = procedure(256)
            self.assertEqual(colour.shape, (*rough.shape, 3))
            self.assertEqual(rough.shape, relief.shape)
            self.assertTrue(np.all((rough > 0) & (rough < 1)))
            self.assertGreater(np.ptp(relief), .15)
            correlation = np.corrcoef(colour.mean(axis=-1).ravel(), rough.ravel())[0, 1]
            self.assertGreater(direction * correlation, .50)
