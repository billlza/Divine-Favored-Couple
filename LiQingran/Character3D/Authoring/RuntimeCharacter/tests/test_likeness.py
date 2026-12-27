"""Local dimensions of the portrait and its protected animation surfaces."""
import unittest

import numpy as np
from wanqing import dermis, likeness


class PortraitContourTests(unittest.TestCase):
    def test_sculpt_preserves_lip_contact_lids_temple_and_neck(self):
        points = np.array([[0., -106., -33.], [15., -98., -35.], [31., -103., 27.],
                           [12., -93., 29.], [59., -51., 39.], [6., -44., -91.]])
        np.testing.assert_array_equal(likeness.contour(points * .001), 0.)

    def test_cheek_tapers_into_a_rounder_chin_and_cartilage_projects(self):
        points = np.array([[0., -118., -5.], [58., -55., -24.], [13., -87., -66.]]) * .001
        shift = likeness.contour(points)
        self.assertTrue(np.all(np.isfinite(shift)))
        self.assertLess(shift[0, 1], -.003)
        self.assertLess(shift[1, 0], -.003)
        self.assertGreater(shift[2, 0], .001)
        mirror = np.array([-1., 1., 1.])
        np.testing.assert_allclose(likeness.contour(points * mirror), shift * mirror)
        with self.assertRaises(ValueError):
            likeness.contour(points[:, :2])
        with self.assertRaises(ValueError):
            likeness.contour(np.array([[0., np.inf, 0.]]))

    def test_colour_recovers_below_the_waterline(self):
        samples = np.array([[31., -95., 18., ring, 0.] for ring in (1.6, 4.6, 5.35, 10.)])
        wet, lower, below, cheek = dermis.response(samples)
        self.assertLess(wet[3], lower[3])
        self.assertGreater(wet[4], below[4])
        self.assertTrue(np.all(lower[:3] > .75 * cheek[:3]))
        self.assertTrue(np.all(below[:3] > .82 * cheek[:3]))
        self.assertTrue(np.all(cheek[:3] > below[:3]))
