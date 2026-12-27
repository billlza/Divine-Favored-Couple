"""Test the brow cut and its fine hairs independently of Blender lighting."""
import unittest

import numpy as np
from wanqing import forelocks, hair_frames


class ForelockDrapeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        guides = np.zeros((1501, 15, 3))
        guides[..., 0] = np.linspace(-.075, .075, len(guides))[:, None]
        guides[..., 2] = np.linspace(.15, .04, guides.shape[1])
        cls.locks = list(forelocks.cut(guides, 21))

    def test_central_fans_carry_weight_past_the_brow(self):
        # Two primary locks reach below the centre of the brows, separated by
        # a fine, shorter break. Neither long lock ends in a needle point.
        centre = [(line, width) for line, width, _, _ in self.locks if abs(line[-1, 0]) < .01]
        heavy = [width for line, width in centre if line[-1, 2] < .030]
        self.assertGreaterEqual(len(heavy), 2)
        self.assertTrue(all(width[-3:].min() > .0035 for width in heavy))
        self.assertTrue(any(line[-1, 2] > .035 and width[-1] < .002 for line, width in centre))

    def test_projected_guards_turn_without_kinks_or_a_common_cut(self):
        rng = np.random.default_rng(220)
        for index, (line, width, _, _) in enumerate(self.locks):
            sampling = hair_frames.fringe_samples(len(line))
            tips = []
            for curve, radius in forelocks.trailing_hairs(line, width, index, 5, rng):
                self.assertTrue(np.all(np.diff(radius) < 0.))
                self.assertGreater(radius[-1], 0.)
                self.assertLess(radius[-1], .02 * radius[0])
                steps = np.diff(curve[sampling], axis=0)
                length = np.linalg.norm(steps, axis=1)
                self.assertGreater(length.min(), .002)
                direction = steps / length[:, None]
                turn = np.sum(direction[:-1] * direction[1:], axis=1)
                self.assertGreater(turn.min(), np.cos(np.deg2rad(30.)))
                tips.append(curve[-1, 2])
            self.assertEqual(len(tips), 5)
            self.assertGreater(np.ptp(tips), .001)

    def test_lengthwise_uvs_do_not_double_back_between_sections(self):
        # A dense pass catches a fold between the sampled cross sections.
        # Check both sides of the long locks, including the soft break
        # between neighbouring guides, where the time warp is strongest.
        tips = np.asarray([entry[1] for entry in forelocks.BROW_COMB])
        offsets = np.unique(np.r_[tips, np.arange(tips.min(), tips.max(), .5)])
        for rows in (21, 41, 257):
            t = np.linspace(0., 1., rows)
            for x in offsets:
                path = forelocks.progress(t, .001 * x)
                self.assertEqual((path[0], path[-1]), (0., 1.))
                self.assertTrue(np.all(np.diff(path) > 0.), (rows, x))

    def test_primary_tips_have_different_exit_directions(self):
        ends = {entry[0]: curve[-1] - curve[-2] for entry, (curve, *_) in
                zip(forelocks.BROW_COMB, self.locks, strict=True)}
        # The outer lock hooks out, the lock on the bridge hangs nearly
        # straight and its neighbour sweeps inwards over the brow.
        slope = {key: delta[0] / -delta[2] for key, delta in ends.items()}
        self.assertGreater(slope[-25], 0.)
        self.assertLess(abs(slope[6]), .16)
        self.assertLess(slope[22], slope[6] - .1)
