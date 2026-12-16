"""Geometry checks for the playable bamboo close-up, independent of Blender and SceneKit."""

import unittest

import numpy as np
import wanqing_bore as bore


class PipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pipe = bore.tube()
        cls.points = cls.pipe.vertices.astype(np.float32)

    def test_manifold_pipe_and_six_round_rolled_edges(self):
        vertices, quads, slots, uv = self.pipe
        bore.verify_shell(self.points, quads, openings=6)
        self.assertEqual(set(slots.tolist()), {0, 1})
        self.assertEqual(len(slots), len(quads))
        self.assertEqual(uv.shape, (len(quads), 4, 2))
        self.assertAlmostEqual(float(np.ptp(vertices[:, 2])), .505)
        rings = bore.contact_rims(self.points)
        self.assertEqual(len(rings), 6)
        for stop, ids in enumerate(rings):
            self.assertGreaterEqual(len(ids), 48)
            x, y, z = self.points[ids].T
            height = (.137, .158, .179, .233, .254, .275)[stop]
            radius = .0034 if stop < 3 else .003
            self.assertGreater(float(x.min()), .0071)
            np.testing.assert_allclose(np.hypot(y, z - height), radius + bore.BEVEL, atol=2e-7)
            np.testing.assert_allclose(np.hypot(x, y), np.interp(z, [.065, .34], [.0091, .00865]), atol=2e-7)
            top = vertices[(vertices[:, 0] > 0) & (abs(vertices[:, 2] - height) < .005)]
            throat = np.hypot(top[:, 1], top[:, 2] - height)
            np.testing.assert_allclose(throat.min(), radius, atol=1e-7)
            wall = top[np.abs(throat - radius) < 1e-7]
            self.assertGreater(np.ptp(wall[:, 0]), .002)
            # The drill axis is X. The wall recedes along it, oblique to the inner cylinder.
            boundary = np.sqrt(.0064 ** 2 - wall[:, 1] ** 2)
            np.testing.assert_allclose((wall[:, 0] - boundary).min(), bore.BEVEL, atol=2e-7)

    def test_both_triangulations_preserve_the_chart(self):
        # A quad split along the other diagonal must keep the same tangent orientation.
        uv = self.pipe.uv.astype(np.float32)
        self.assertTrue(np.isfinite(uv).all())
        delta = np.roll(uv, -1, axis=1) - uv
        area = np.linalg.det(np.stack((delta, np.roll(delta, -1, axis=1)), axis=-1))
        self.assertGreater(np.abs(area).min(), 1.e-8)
        np.testing.assert_array_equal(np.sign(area), np.broadcast_to(np.sign(area[:, :1]), area.shape))

    def test_a_lost_contact_arc_fails_even_if_the_hole_is_open(self):
        altered = self.points.copy()
        ids = bore.contact_rims(altered)[0]
        altered[ids[0], 2] += .00035
        with self.assertRaisesRegex(ValueError, "Incomplete finger hole"):
            bore.contact_rims(altered)

    def test_a_collar_has_no_split_seam_and_refuses_bad_winding(self):
        profile = [(.010, 0.), (.010, .006), (.009, .006), (.009, 0.)]
        ring = bore.collar(profile, 48)
        bore.verify_shell(ring.vertices, ring.faces, openings=0)
        for broken in (ring.faces[1:], ring.faces[:, ::-1]):
            with self.assertRaises(ValueError):
                bore.verify_shell(ring.vertices, broken, openings=0)
        split = bore.collar([*profile, profile[0]], 48)
        with self.assertRaisesRegex(ValueError, "coincident"):
            bore.verify_shell(split.vertices, split.faces, openings=0)
        narrow = bore.collar([(.010, 0.), (.010, .2), (.009, .2), (.009, 0.)], 48)
        with self.assertRaisesRegex(ValueError, "Sliver"):
            bore.verify_shell(narrow.vertices, narrow.faces, openings=0)
