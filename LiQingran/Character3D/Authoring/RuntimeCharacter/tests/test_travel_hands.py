"""Topology at the wrist must survive the fitted body's remapping and UV split."""

import unittest
from types import SimpleNamespace

import numpy as np
from wanqing.travel_hands import _chart


class WristChartTests(unittest.TestCase):
    def setUp(self):
        # Three points of the next quad are also on the hand. Keeping its
        # first triangle would transfer finger colour to an unrelated UV.
        body = np.array([5, 1, 0, 2, 3, 4, -1])
        corners = np.array([2, 1, 3, 4, 4, 3, 5, 2, 0, 5, 3, 6])
        triangles = np.array([[0, 1, 2], [0, 2, 3], [4, 5, 7], [5, 6, 7], [9, 10, 11], [11, 8, 9]])
        self.mesh = SimpleNamespace(points=np.zeros((7, 3)), corners=corners, starts=np.arange(0, 13, 4),
                                    triangles=triangles, texture_set=np.array([1, 1, 0]),
                                    uv=np.linspace(.1, .7, 24).reshape(-1, 2))
        self.source = SimpleNamespace(figure=SimpleNamespace(body_vertex=body), bake=self.mesh)
        xyz = np.arange(12).reshape(-1, 3) / 1000.
        self.hand = np.arange(4), (xyz, [[0, 1, 2, 3]], np.zeros((5, 4, 3)), None)

    def test_preserves_complete_faces_and_baked_uv_corner_order(self):
        rest, _, triangles, uv = _chart(self.source, "L", self.hand, 1)
        np.testing.assert_allclose(rest, np.arange(12).reshape(-1, 3))
        np.testing.assert_array_equal(triangles, [[0, 1, 2], [0, 2, 3]])
        np.testing.assert_array_equal(uv, self.mesh.uv[self.mesh.triangles[:2]])

    def test_misplaced_and_duplicated_body_vertices_are_rejected(self):
        self.mesh.texture_set[0] = 0
        with self.assertRaisesRegex(ValueError, "hand chart"):
            _chart(self.source, "R", self.hand, 1)
        self.mesh.texture_set[0] = 1
        for invalid in [-1, 2, 5]:
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "hand points"):
                self.source.figure.body_vertex[2] = invalid
                _chart(self.source, "R", self.hand, 1)
