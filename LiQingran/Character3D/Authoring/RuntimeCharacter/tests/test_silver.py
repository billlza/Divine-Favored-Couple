"""Analytic die and registration checks. The on-disk tests use the fitted pendant and both game packages."""

import unittest

import numpy as np
from wanqing import silver
from wanqing.validation import check_medallion


def ring(radius, height):
    angle = 2 * np.pi * np.arange(32) / 32
    return np.column_stack((radius * np.cos(angle), radius * np.sin(angle), np.full(32, height)))


def turning():
    """A disc, two bails and four short sweeps, in the local frame of the die."""
    parts = [np.zeros((1, 3)) for _ in range(20)]
    parts[6], parts[7] = np.array([[0., 19., 0.]]), np.array([[0., -19., 0.]])
    parts[8] = np.vstack([*(ring(16.7125, z) for z in np.linspace(-2.25, 2.25, 7)),
                          [0., 0., -2.25], [0., 0., 2.25]])
    parts[9] = np.vstack([ring(16.3, 1.95), ring(16.3, 2.65), ring(16., 2.95),
                          ring(14.6, 2.95), ring(14.3, 2.65), ring(14.3, 1.95)])
    parts[10] = np.array([[0., 0., 3.]])
    path = np.array([[2., 2., 2.45], [5., 3., 2.45], [7., 4., 2.45], [8., 2., 2.45]])
    for i in range(11, 15):
        parts[i] = np.vstack([np.repeat(path, 6, axis=0), path[[0, -1]]])
        path[:, :2] = path[:, [1, 0]] * [-1., 1.]
    return np.vstack(parts) * .001, np.cumsum([0, *map(len, parts)])


class OpenworkTests(unittest.TestCase):
    @staticmethod
    def strip():
        turn = np.linspace(0., 2. * np.pi, 85)[:-1]
        phase = np.arange(6) * np.pi / 3
        centre = np.column_stack((.101 - .008 * np.cos(turn), np.zeros_like(turn), 1.70 + .008 * np.sin(turn)))
        width = np.column_stack((np.cos(turn), np.zeros_like(turn), -np.sin(turn)))
        rings = centre[:, None] + width[:, None] * (.0012 * np.cos(phase)[None, :, None])
        rings[:, :, 1] += .0006 * np.asarray([0., 1., 1., 0., -1., -1.])
        return np.vstack((rings.reshape(-1, 3), centre[[0, -1]]))

    def test_finials_keep_their_seats_in_both_orientations(self):
        original = self.strip()
        flare = original.copy()
        silver.finial(flare, .121)
        np.testing.assert_array_equal(flare[[0, -1, -2]], original[[0, -1, -2]])
        np.testing.assert_array_equal(flare[36 * 6:51 * 6], original[36 * 6:51 * 6])
        np.testing.assert_array_equal(flare[:, 1], original[:, 1])
        self.assertGreater(np.ptp(flare[:, 2]), np.ptp(original[:, 2]) + .001)
        mirror = original * [-1., 1., 1.]
        silver.finial(mirror, -.121)
        np.testing.assert_allclose(mirror, flare * [-1., 1., 1.])

    def test_curl_widens_near_the_foot_and_leaves_the_tip_alone(self):
        strip = self.strip() - [.101, 0., .01]
        before = strip.copy()
        silver.openwork(strip, 2, .121)
        self.assertTrue(np.isfinite(strip).all())

        def width(p):
            return np.linalg.norm(p[:-2:6] - p[3:-2:6], axis=1)

        self.assertGreater(width(strip)[0], 1.4 * width(before)[0])
        self.assertAlmostEqual(width(strip)[-1], width(before)[-1], delta=.0001)

    def test_collapsed_strip_cannot_be_shaped(self):
        for broken in (self.strip()[:-1], np.zeros((26, 3)), self.strip() * np.nan):
            with self.assertRaisesRegex(ValueError, "silver"):
                silver.finial(broken, .121)


class ChasingTests(unittest.TestCase):
    def test_the_die_rotates_with_the_hanging_piece(self):
        points, starts = turning()
        uv, active, curves = silver.impression(points, starts)
        self.assertEqual(active.sum(), 97)
        np.testing.assert_allclose(uv[starts[9] - 1], [.5, .5])
        matrix, _ = np.linalg.qr(np.random.default_rng(14).normal(size=(3, 3)))
        moved = points @ matrix + [.56, -.9, .41]
        mapped, mask, after = silver.impression(moved, starts)
        np.testing.assert_array_equal(active, mask)
        np.testing.assert_allclose(uv, mapped, atol=2.e-10)
        np.testing.assert_allclose(curves, after, atol=2.e-10)

    def test_empty_or_broken_turnings_are_rejected(self):
        points, starts = turning()
        for index in (starts[9] - 1, starts[7], starts[10], starts[12] - 1):
            broken = points.copy()
            broken[index] = 0.
            with self.assertRaises(ValueError):
                silver.impression(broken, starts)
        with self.assertRaises(ValueError):
            silver.impression(points, starts[:-1])
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            silver.finish(np.zeros((4, 5, 2)))

    def test_punched_areas_are_darker_and_rougher_than_the_polished_face(self):
        _, _, curves = silver.impression(*turning())
        dye, relief, roughness = silver.finish(curves)
        self.assertEqual(dye.shape, (silver.SIZE, silver.SIZE, 3))
        self.assertEqual(relief.shape, roughness.shape)
        for field in (dye, roughness):
            self.assertTrue(((field > 0.) & (field < 1.)).all())
        self.assertTrue(np.isfinite(relief).all())
        high = relief > -.07
        low = relief < -.87
        self.assertGreater(min(high.sum(), low.sum()), 3000)
        self.assertLess(dye[low].mean(), .65 * dye[high].mean())
        self.assertGreater(roughness[low].mean(), roughness[high].mean())

    def test_a_folded_shifted_or_incomplete_rim_cannot_use_the_die(self):
        disc, inner, outer = (ring(r, 0.)[:, :2] for r in (16.7125, 14.6, 16.))
        face = np.stack([np.zeros_like(disc), disc, np.roll(disc, -1, axis=0)], 1)
        edge = np.stack([inner, outer, np.roll(outer, -1, axis=0), np.roll(inner, -1, axis=0)], 1)
        chart = .5 + np.vstack([face, edge[:, [0, 1, 2]], edge[:, [0, 2, 3]]]) / silver.SPAN
        check_medallion(chart)
        reversed_face = chart.copy()
        reversed_face[33] = chart[33, ::-1]
        for bad in (reversed_face, chart[:-1], chart + [.06, 0.], chart * np.nan):
            with self.assertRaises(ValueError):
                check_medallion(bad)
