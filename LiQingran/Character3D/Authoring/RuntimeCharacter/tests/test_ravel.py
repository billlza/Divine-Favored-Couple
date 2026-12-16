"""Test the exposed knee and forearm in the old robe without a Blender process."""

import unittest

import numpy as np
from wanqing import folds, rain_folds, ravel


def skirt():
    # A round fold. The positive face normal points out of the cylinder.
    angle = np.arange(rain_folds.SKIRT_COLUMNS) * (-2 * np.pi / rain_folds.SKIRT_COLUMNS)
    t, h = np.meshgrid(angle, np.arange(62) * -.011)
    return np.stack((.118 * np.cos(t), .118 * np.sin(t), h), axis=-1)


class OpeningTests(unittest.TestCase):
    def test_tear_keeps_hem_and_gusset_fixed_and_uses_every_ring_vertex(self):
        cloth = skirt()
        opened = ravel.bend(cloth)
        folds.check_panels(opened, "open skirt")
        np.testing.assert_array_equal(cloth, skirt())
        np.testing.assert_array_equal(opened[[0, -1]], cloth[[0, -1]])
        np.testing.assert_array_equal(opened[:, [0, -1]], cloth[:, [0, -1]])
        j = (ravel.LEFT + ravel.RIGHT) // 2
        width = np.linalg.norm(opened[ravel.ROW, j] - opened[ravel.ROW + 1, j])
        self.assertGreater(width, .018)

        rows, cols = cloth.shape[:2]
        keep = np.ones((rows - 1, cols), dtype=bool)
        keep.ravel()[ravel.opening(rows, cols)] = False
        cut = np.argwhere(~keep)
        np.testing.assert_array_equal(cut[:, 0], ravel.ROW)
        np.testing.assert_array_equal(cut[:, 1], np.arange(ravel.LEFT, ravel.RIGHT))
        self.assertTrue(np.all(keep[:-1] | keep[1:]))

    def test_rim_closes_in_space_but_continues_the_yarn_across_the_seam(self):
        grid = ravel.bend(skirt())
        lip, uv, rows = ravel.raw_edge(grid)
        np.testing.assert_array_equal(lip[:, 0], lip[:, -1])
        self.assertEqual(rows[0], rows[-1])
        self.assertGreater(np.diff(uv[:, :, 0], axis=1).min(), 0)
        self.assertGreater(np.diff(uv[:, :, 1], axis=0).min(), 0)
        # Check both triangle normals across the cut including the two turns.
        along = np.diff(lip, axis=1)
        down = np.diff(lip, axis=0)
        first = np.cross(along[:-1], down[:, :-1])
        last = np.cross(along[1:], down[:, 1:])
        self.assertGreater((first * last).sum(axis=-1).min(), 0.)

    def test_skin_receives_less_light_under_the_hemp_without_baking_a_view_direction(self):
        cloth = skirt()
        knee, chart = ravel.backing(cloth)
        np.testing.assert_array_equal(chart[0, 0], [0., 0.])
        np.testing.assert_array_equal(chart[-1, -1], [1., 1.])
        self.assertTrue((np.linalg.norm(knee[:, :, :2], axis=-1) < .118).all())
        grid = ravel.bend(cloth)
        light = ravel.exposure(grid, knee)
        m = len(light) // 2
        self.assertGreater(light[m, m], .68)
        self.assertLess(light[0].max(), .12)
        self.assertLess(light[-1].max(), .12)
        # The garment and skin may turn and translate together on the rig.
        move = np.array([.16, -.058, 1.29])
        rotation = np.array([[0., 0., 1.], [0., 1., 0.], [-1., 0., 0.]])
        np.testing.assert_allclose(ravel.exposure(grid @ rotation + move, knee @ rotation + move), light, atol=1.e-11)
        dye, rough, height = ravel.knee_skin(light, 128)
        self.assertTrue(np.all((dye > 0) & (dye < 1)))
        self.assertTrue(np.all((rough >= 0) & (rough <= 1)))
        self.assertGreater(np.ptp(height), .2)

    def test_broken_grid_or_lost_illumination_fails_before_baking(self):
        grid = skirt()
        for bad in (grid[:-48], grid[:, :ravel.RIGHT], np.zeros_like(grid), np.full_like(grid, np.nan)):
            with self.assertRaises(ValueError):
                ravel.bend(bad)
            with self.assertRaises(ValueError):
                ravel.backing(bad)
        for bad in (np.ones((2, 1)), np.full((4, 4), np.nan), np.full((8, 8), 1.01)):
            with self.assertRaises(ValueError):
                ravel.knee_skin(bad, 64)

    def test_rolled_cuff_covers_the_cut_without_pulling_the_wrist_or_fingers(self):
        wrist, elbow = np.array([.11, .07, 1.]), np.array([-.12, .07, 1.])
        points = wrist + np.array([[-.035, 0., .020], [-.005, 0., .022], [.095, -.022, -.032]])
        new = ravel.reach_into_cuff(wrist, elbow)(points)
        np.testing.assert_array_equal(points[1:], new[1:])
        self.assertLess(new[0, 0] - wrist[0], -.060)
        np.testing.assert_array_equal(points[:, 1:], new[:, 1:])
        with self.assertRaises(ValueError):
            ravel.reach_into_cuff(wrist, wrist)

    def test_injury_is_restricted_to_the_back_of_the_right_wrist(self):
        points = np.array([[2.5, -15., -7.], [2.5, -15., 17.], [2.5, 32., -8.], [2.5, 116., -13.]])
        base = np.full_like(points, .84)
        tinted = ravel.wrist(points, base)
        np.testing.assert_array_equal(tinted[1:], base[1:])
        self.assertGreater(np.linalg.norm(tinted[0] - base[0]), .25)
        self.assertGreater(tinted.min(), 0.)
