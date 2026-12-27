"""Constraints on the shared rest surface, before the chapter and walk rigs diverge."""

import unittest

import numpy as np
from wanqing import likeness, planes


class LakeSculptTests(unittest.TestCase):
    def test_socket_moves_both_optical_surfaces_without_stretching_the_iris(self):
        # Rim, centre and corneal apex, in local metres.
        circle = np.linspace(0., 2. * np.pi, 48, endpoint=False)
        samples = np.column_stack((31.5 + 7. * np.cos(circle),
                                   np.full_like(circle, -96.),
                                   27. + 7. * np.sin(circle)))
        samples = np.vstack((samples, [31.5, -101., 27.], [42., -91., 28.]))
        sockets = .001 * np.stack((samples, samples * [-1., 1., 1.]))
        movement = planes.orbital_seat(sockets)
        self.assertTrue(.0003 < movement[0, 0, 0] < .0008)
        np.testing.assert_allclose(movement[0], -movement[1], atol=1.e-14)
        np.testing.assert_allclose(np.diff(sockets + movement, axis=1),
                                   np.diff(sockets, axis=1), atol=1.e-14)

    def test_falloff_stops_before_nose_brows_and_temples(self):
        fixed = np.array([[8., -94., 26.], [19., -104., -12.], [31., -91., 54.],
                          [64., -70., 23.], [32., 11., 24.]])
        np.testing.assert_array_equal(planes.orbital_seat(.001 * fixed), 0.)
        axis = np.linspace(0., .080, 801)
        path = np.column_stack((axis, np.full_like(axis, -.094), np.full_like(axis, .027)))
        fitted = path + planes.orbital_seat(path)
        self.assertGreater(np.diff(fitted[:, 0]).min(), .00009)

    def test_malar_volume_ends_before_the_lip_and_the_eyelids(self):
        points = .001 * np.array([[35., -93., -4.], [22., -104., -34.],
                                  [32., -101., 21.], [32., -93., 21.], [60., -72., -8.]])
        change = likeness.contour(points)
        self.assertGreater(-change[0, 1], .0009)
        np.testing.assert_array_equal(change[1:3], 0.)
        # The outer cheek already tapers laterally under the eye. Keep
        # that width correction independent of the new forward relief.
        np.testing.assert_array_equal(change[3:, 1:], 0.)
        self.assertTrue(np.all(change[3:, 0] < 0.))

    def test_lower_jaw_turns_without_a_ledge_or_a_pinched_tip(self):
        # Walk both ways through the lateral turn of the mandible.
        x = np.linspace(-58., 58., 465)
        for height in [-41., -53., -62., -69.]:
            line = .001 * np.column_stack((x, np.full_like(x, -78.), np.full_like(x, height)))
            offset = likeness.contour(line)
            np.testing.assert_allclose(offset, offset[::-1] * [-1., 1., 1.], atol=1.e-14)
            step = np.diff(line + offset, axis=0)
            self.assertGreater(step[:, 0].min(), .00018)
            self.assertLess(np.linalg.norm(np.diff(step, axis=0), axis=1).max(), .00002)
            if height == -53.:
                self.assertLess(offset[np.argmin(abs(x - 32.)), 1], -.001)
