"""Inspect representative free lengths independently of the scalp and the lighting."""

import unittest

import numpy as np
from wanqing import forelocks, hair_frames


class GroomFlowTests(unittest.TestCase):
    def test_brow_windows_open_at_different_rates_below_the_solid_root(self):
        guides = np.zeros((1501, 15, 3))
        guides[..., 0] = np.linspace(-.075, .075, len(guides))[:, None]
        guides[..., 2] = np.linspace(.15, .04, guides.shape[1])
        locks = {entry[0]: lock for entry, lock in
                 zip(forelocks.BROW_COMB, forelocks.cut(guides, 21), strict=True)}

        def edge(source, side, height):
            line, radius, _, _ = locks[source]
            return np.interp(height, line[::-1, 2], (line[:, 0] + side * radius)[::-1])

        # Measure the opening at a common height, not a common UV row:
        # neighbouring cuts have different lengths. The centre bundle
        # still overlaps, even after the brow windows have separated.
        for height in (.055, .060):
            left = edge(0, -1, height) - edge(-5, 1, height)
            right = edge(34, -1, height) - edge(27, 1, height)
            self.assertGreater(left, .004)
            self.assertGreater(right, left + .001)
            self.assertLess(edge(11, -1, height), edge(6, 1, height))
        for start, end in ((-5, 0), (27, 34)):
            self.assertLess(edge(end, -1, .082), edge(start, 1, .082))

    def test_windward_guards_distribute_their_short_sections_over_the_arch(self):
        guide = np.linspace([-.077, -.018, .048], [-.012, .027, .149], 14)
        source = np.tile(guide, (8, 1, 1))
        curved = hair_frames.crown_wisps(source, np.zeros(3))
        np.testing.assert_array_equal(curved[:, [0, -1]], source[:, [0, -1]])
        length = np.linalg.norm(np.diff(curved, axis=1), axis=2)
        self.assertTrue(np.all(length.max(axis=1) < 2. * length.min(axis=1)))

    @staticmethod
    def lengths(samples):
        t = np.linspace(0., 1., samples) ** 1.23
        return np.column_stack((-.04 - .05 * t, .086 + .01 * np.sin(4 * t), 1.635 - .68 * t))

    def test_backlit_strays_round_their_return_without_stretch(self):
        rest = self.lengths(14)
        bent = hair_frames.shoulder_sweep(rest)
        length = np.linalg.norm(np.diff(rest, axis=0), axis=1)
        for gust in (-1., 0., 1.):
            path = hair_frames.hanging_guide(rest, bent, gust, stray=True)
            segments = np.diff(path, axis=0)
            np.testing.assert_allclose(np.linalg.norm(segments, axis=1), length, atol=1.e-12)
            tangent = segments / length[:, None]
            turn = np.sum(tangent[1:] * tangent[:-1], axis=1)
            self.assertGreater(turn.min(), np.cos(np.deg2rad(43.)))

    def test_neighbours_part_at_different_lengths_and_keep_their_ends(self):
        guide = self.lengths(24)
        rest = guide[:, None] + np.array([[.003, 0., 0.], [0., 0., 0.], [-.003, 0., 0.]])
        widths = []
        for gust in (-1., 1.):
            moved = hair_frames.shoulder_sweep(rest.reshape(-1, 3)).reshape(rest.shape)
            hair_frames.loose_lock(rest, moved, np.ones(len(guide)), tip_width=.2, gust=gust)
            span = np.linalg.norm(moved[:, 0] - moved[:, 2], axis=1)
            np.testing.assert_allclose(span[[0, -1]], [.006, .0012], atol=1.e-12)
            self.assertTrue(np.all(np.diff(span) < 1.e-12))
            widths.append(span)
        self.assertGreater((widths[1] - widths[0]).max(), .001)
