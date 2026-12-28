"""The skin around the tear duct must stay a fold throughout a blink."""

import unittest

import numpy as np
from wanqing import dermis, lid_arc, planes


class MedialLidTests(unittest.TestCase):
    def test_tear_film_tracks_the_two_margins_and_stops_before_the_lash_roots(self):
        samples = np.array([
            [19.8, -96., 24., 1.4, .5],
            [31., -99., 21., 2.1, 0.],
            [31., -99., 31., 2.1, 1.],
            [31., -99., 20., 3., 0.],
            [31., -99., 18., 4., 0.],
            [31., -99., 11., 10., .5],
        ])
        wet = dermis.tear_film(samples)
        pool, lower, upper, roots, fold, cheek = wet
        self.assertGreater(pool, lower)
        self.assertGreater(lower, .8)
        self.assertTrue(roots < upper < .5)
        self.assertTrue(0 < roots < .25)
        self.assertEqual((fold, cheek), (0., 0.))
        samples[:, 0] *= -1
        np.testing.assert_allclose(dermis.tear_film(samples), wet)
        samples[0, 4] = 1.1
        with self.assertRaisesRegex(ValueError, "tear film"):
            dermis.tear_film(samples)

    def test_inner_fold_does_not_snap_during_closure(self):
        # Two adjacent rings of the H fit, in local millimetres before
        # the closure correction. The first triangle borders the lining
        # and the second joins the upper margin to the outside of the rim.
        rest = .001 * np.array([
            [20.237, -95.403, 25.512], [20.706, -96.078, 25.906], [20.753, -95.947, 25.263],
            [20.804, -96.271, 26.572], [20.629, -96.290, 26.430], [20.580, -96.127, 25.807],
        ])
        shut = .001 * np.array([
            [19.856, -94.978, 24.676], [20.174, -95.452, 24.397], [20.152, -95.571, 24.683],
            [20.200, -95.321, 24.051], [19.817, -95.301, 24.160], [19.930, -95.449, 24.402],
        ])
        end = planes.medial_turn(lid_arc.fit_closure(rest, shut))
        start = lid_arc.relaxed(planes.medial_turn(rest), end)
        sweep = lid_arc.sculpt(start, end) - start
        closure = np.linspace(0., 1., 1001)[:, None, None]
        poses = start + closure * (end - start) + lid_arc.weight(closure) * sweep
        a, b, c = np.moveaxis(poses.reshape(len(closure), 2, 3, 3) * 1000., 2, 0)
        normals = np.cross(b - a, c - a)
        area = np.linalg.norm(normals, axis=-1)
        self.assertGreater(area.min() / 2., .02)
        normals /= area[..., None]
        self.assertGreater((normals[1:] * normals[:-1]).sum(axis=-1).min(), np.cos(np.deg2rad(.3)))

    def test_turn_reaches_the_lash_paths_but_stops_before_the_pupil(self):
        path = .001 * np.array([[10., -96., 25.], [19., -96., 25.], [25., -96., 25.],
                                [31., -100., 27.], [18., -97., 41.], [18., -65., 25.]])
        mirror = np.array([-1., 1., 1.])
        paired = np.stack((path, path * mirror))
        turned = planes.medial_turn(paired)
        np.testing.assert_allclose(turned[1], turned[0] * mirror)
        np.testing.assert_array_equal(turned[0], planes.medial_turn(path))
        np.testing.assert_array_equal(turned[0, [0, 2, 3, 4, 5]], path[[0, 2, 3, 4, 5]])
        self.assertLess(turned[0, 1, 0], path[1, 0])
        self.assertLess(turned[0, 1, 2], path[1, 2])
        target = paired - [0., 0., .002]
        closed = lid_arc.fit_closure(paired, target)
        np.testing.assert_allclose(closed[1], closed[0] * mirror)
        np.testing.assert_array_equal(closed[:, 2:], target[:, 2:])
        np.testing.assert_array_equal(closed[0], lid_arc.fit_closure(path, target[0]))

    def test_warm_wet_duct_fades_into_the_drier_plate(self):
        wet, folded, dry, cheek = dermis.response(np.array([
            [19.3, -96., 24.4, 1.5, 0.], [19.3, -96., 24.4, 3., 0.],
            [31., -99., 19.4, 4., 0.], [31., -97., 12., 10., .5],
        ]))
        self.assertLess(wet[3], folded[3])
        self.assertGreater(wet[0] / wet[1], folded[0] / folded[1])
        self.assertTrue(np.all(wet[:3] < folded[:3]))
        self.assertTrue(np.all(folded[:3] < dry[:3]))
        self.assertLess(dry[0], dry[1])
        self.assertTrue(np.all(dry[:3] < .7 * cheek[:3]))

    def test_nasal_boundary_closes_on_the_same_diagonal_from_both_sides(self):
        # A common closed position must not inherit two different offsets
        # from the upper and lower lids. Sample the actual head frame.
        height = np.linspace(.0224, .0262, 31)
        strip = np.column_stack((np.full_like(height, .020), np.full_like(height, -.096), height))
        roll = planes.lacrimal_fold(strip)
        globe = planes.nasal_sclera(strip)
        self.assertGreater(roll[-1, 0] - roll[0, 0], .002)
        self.assertTrue(np.all(np.diff(globe[:, 0]) > 0.))
        self.assertLess(np.max(abs(roll[:, 0] - globe[:, 0])), .0011)
        self.assertTrue(np.all(globe[:, 1] < strip[:, 1]))
        for field in (planes.nasal_sclera, planes.lacrimal_fold):
            mirror = np.array([-1., 1., 1.])
            np.testing.assert_allclose(field(strip * mirror), field(strip) * mirror)
            unaffected = strip.copy()
            unaffected[:, 0] += .011
            np.testing.assert_array_equal(field(unaffected), unaffected)
