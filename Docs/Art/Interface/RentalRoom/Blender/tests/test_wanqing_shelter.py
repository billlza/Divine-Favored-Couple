"""Pure geometry checks. Reopened meshes, posed collisions and USD readers have separate Blender checks."""

import unittest
from collections import Counter
from itertools import combinations

import numpy as np
import wanqing_daub as daub
import wanqing_mat as mat
import wanqing_rubble as rubble
import wanqing_seepage as pool


class CrumblingWall(unittest.TestCase):
    def test_both_openings_are_closed_and_can_be_split_on_either_diagonal(self):
        points, faces, _, _ = daub.shell(1.45)
        np.testing.assert_array_equal(np.unique(faces), np.arange(len(points)))
        edges = Counter(zip(faces.ravel(), np.roll(faces, -1, axis=1).ravel(), strict=True))
        self.assertTrue(all(count == 1 and edges[b, a] == 1 for (a, b), count in edges.items()))
        self.assertEqual(len(points) - len(edges) // 2 + len(faces), -2)
        for offset in (0, 1):
            a, b, c, d = points[np.roll(faces, offset, axis=1)].transpose(1, 0, 2)
            left, right = np.cross(b - a, c - a), np.cross(c - a, d - a)
            self.assertGreater(np.min(np.sum(left * right, axis=1)), 0)

    def test_each_lip_closes_after_whole_repeats_with_one_shared_seam(self):
        _, _, uv, start = daub.shell(1.45)
        steps = np.array([v for _, _, v in daub.PROFILE])
        for breach in daub.BREACHES:
            sides = len(daub.perimeter(*breach.frame))
            end = start + sides * (len(steps) - 1)
            bands = uv[start:end].reshape(-1, sides, 4, 2)
            np.testing.assert_array_equal(bands[:, 1:, 0], bands[:, :-1, 1])
            np.testing.assert_array_equal(bands[1:, :, 0], bands[:-1, :, 3])
            np.testing.assert_allclose(bands[:, 0, 0, 1], steps[:-1])
            self.assertTrue(np.all(bands[:, :, 1, 0] > bands[:, :, 0, 0]))
            np.testing.assert_array_equal(bands[:, 0, 0, 0], np.zeros(len(steps) - 1))
            turns = bands[:, -1, 1, 0]
            np.testing.assert_allclose(turns, np.rint(turns))
            start = end
        self.assertEqual(start, len(uv))

    def test_wet_core_is_darker_and_smoother_than_the_chalk_shoulder(self):
        colour, roughness, relief = daub.interior()
        self.assertEqual(colour.shape, (256, 512, 3))
        self.assertEqual(roughness.shape, relief.shape)
        self.assertTrue(np.isfinite(relief).all())
        for field in (colour, roughness):
            self.assertTrue(np.all((field >= 0) & (field <= 1)))
            self.assertLess(field[102:154].mean(), min(field[:10].mean(), field[-10:].mean()))


class ShelterFloor(unittest.TestCase):
    def test_wet_patch_is_bounded_and_falling_drops_land_inside_it(self):
        points, faces = pool.survey()
        x, y, z = points.T
        x0, x1, y0, y1 = pool.EXTENT
        outside = (x <= x0) | (x >= x1) | (y <= y0) | (y >= y1)
        self.assertTrue(np.all(z[outside] > pool.WATER))
        self.assertTrue(np.all(np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 3]] - points[faces[:, 0]])[:, 2] > 0))
        dx, dy = pool.DROP
        under_drop = (x - dx) ** 2 + (y - dy) ** 2 < .06 ** 2
        self.assertGreater(under_drop.sum(), 20)
        self.assertTrue(np.all(z[under_drop] < pool.WATER))
        colour, roughness, relief = pool.silt()
        self.assertEqual(colour.shape, (384, 768, 3))
        self.assertEqual(roughness.shape, relief.shape)
        self.assertTrue(np.isfinite(relief).all() and np.all((roughness > 0.) & (roughness < 1.)))

    def test_crumbs_have_dry_seats_and_leave_room_for_each_other(self):
        chips = rubble.scatter()
        self.assertEqual(len(chips), rubble.COUNT)
        for (x, y, r), (u, v, s) in combinations(chips, 2):
            self.assertGreater(np.hypot(x - u, y - v), r + s)
        for x, y, r in chips:
            angles = np.arange(64) * np.pi / 32
            self.assertTrue(np.all(pool.depth(x + r * np.cos(angles), y + r * np.sin(angles)) == 0.))

    def test_mat_sits_at_the_pose_mark_and_alternates_at_every_cord(self):
        level = .042
        centre = (.624, .97)
        rushes = list(mat.rushes(centre, level))
        self.assertEqual(len(rushes), 96)
        self.assertEqual(len(mat.CORDS), 8)
        signs = []
        for axis, widths, _, ratio in rushes:
            self.assertTrue(np.all(np.diff(axis[:, 0]) > 0))
            self.assertLess(2 * max(widths) * ratio, mat.PITCH)
            self.assertAlmostEqual(max(axis[:, 2] + widths), level)
            z = np.interp(mat.CORDS, axis[:, 0], axis[:, 2])
            dz = z - (level - mat.LIFT - mat.THICKNESS)
            self.assertGreater(min(abs(dz)), mat.CORD_RADIUS + max(widths))
            signs.append(np.sign(dz))
        i, j = np.indices((96, 8))
        np.testing.assert_array_equal(signs, (-1) ** (i + j))
