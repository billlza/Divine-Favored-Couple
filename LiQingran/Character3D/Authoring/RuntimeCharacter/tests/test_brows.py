"""The fitted brow atlas and the independent eyebrow strands stay in register."""

import unittest

import numpy as np
from wanqing import sable
from wanqing.validation import check_brow


class BrowTests(unittest.TestCase):
    @staticmethod
    def guides():
        # Mirrored skin with the same arched centre line on each side.
        row = np.arange(600)
        s = row[:, None] / (len(row) - 1)
        t = np.linspace(0., 1., sable.SAMPLES)
        x = .015 + .039 * s + .005 * t
        z = .045 + .003 * np.sin(np.pi * s) + .0017 * np.cos(2.45 * row[:, None]) + .002 * t
        points = np.stack((x, np.full_like(x, -.105), z), axis=-1)
        both = np.concatenate([points * (-1, 1, 1), points])
        radius = np.broadcast_to(np.linspace(.000033, .000010, len(t)), both.shape[:2]).copy()
        return both, radius

    def test_strokes_and_depth_share_the_fitted_face(self):
        points, radius = self.guides()
        original = points.copy()
        ridges, (raised, widths), fields = sable.bake(points, radius)
        np.testing.assert_array_equal(points, original)
        self.assertEqual(raised.shape, (240, 7, 3))
        self.assertTrue(np.all(widths > 0))
        self.assertTrue(np.all(widths[:, -1] < .1 * widths[:, 2]))
        luminance, opacity, relief, roughness = fields
        self.assertEqual(fields.shape, (4, 1024, 256))
        self.assertTrue(np.isfinite(fields).all())
        self.assertTrue(np.all((opacity >= 0) & (opacity <= 1)))
        self.assertTrue(np.all((roughness > 0) & (roughness < 1)))
        self.assertGreater(np.ptp(relief), .08)
        self.assertLess(luminance[opacity > .75].mean(), luminance[opacity < .05].mean())
        np.testing.assert_allclose(fields[..., :128], fields[..., 128:], rtol=0., atol=1.e-10)
        for strip in np.split(opacity, 2, axis=1):
            self.assertTrue(np.all(strip[:, :6] == 0))
            self.assertTrue(np.all(strip[:, -6:] == 0))
        for lane, ridge in enumerate(ridges):
            uv = ridge.coordinates(ridge.x, ridge.z).astype(np.float32).reshape(sable.COLUMNS, sable.ROWS, 2)
            quad = np.stack((uv[:-1, :-1], uv[1:, :-1], uv[1:, 1:], uv[:-1, 1:]), axis=2)
            corners = quad[:, :, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 2)
            check_brow(corners, lane)
            with self.assertRaisesRegex(ValueError, "lanes"):
                check_brow(corners, 1 - lane)
            corners[1] = corners[1, ::-1]
            with self.assertRaisesRegex(ValueError, "Folded"):
                check_brow(corners, lane)

    def test_painted_and_raised_hairs_do_not_double_count(self):
        points, radius = self.guides()
        _, (_, widths), original = sable.bake(points, radius)
        radius[::sable.STRIDE] *= .5
        _, (_, thinner), painted = sable.bake(points, radius)
        np.testing.assert_array_equal(painted, original)
        np.testing.assert_allclose(thinner, .5 * widths)
        radius[601:, :] *= .5
        _, _, lighter = sable.bake(points, radius)
        np.testing.assert_array_equal(painted[..., :128], lighter[..., :128])
        self.assertLess(lighter[1, :, 128:].mean(), painted[1, :, 128:].mean())

    def test_combing_changes_root_position_without_changing_height_above_the_skin(self):
        class SlopingRidge:
            @staticmethod
            def from_front(x, z):
                return np.column_stack((x, -.112 + .4 * x + .83 * z, z))

        # Reusing the old depth would put the lowering half of this brow under the skin.
        ridge = SlopingRidge()
        curves, _ = self.guides()
        x, _, z = np.moveaxis(curves, -1, 0)
        ground = ridge.from_front(x.ravel(), z.ravel()).reshape(curves.shape)
        paths = ground.copy()
        paths[:, :, 1] -= np.linspace(0., .001, paths.shape[1])
        new = paths.copy()
        new[..., 2] += np.linspace(-.002, .002, len(paths))[:, None]

        def clearance(points):
            projected = ridge.from_front(points[..., 0].ravel(), points[..., 2].ravel())
            return (projected.reshape(points.shape) - points)[..., 1]

        self.assertLess(clearance(new)[:, 0].min(), -.001)
        reseated = sable.seat(ridge, paths, new)
        np.testing.assert_array_equal(reseated[..., [0, 2]], new[..., [0, 2]])
        distance = clearance(reseated)
        np.testing.assert_allclose(distance, clearance(sable.seat(ridge, paths, paths)), atol=1.e-15, rtol=0.)
        self.assertGreater(distance[:, 0].min(), .00005)
        self.assertLess(distance[:, 0].max(), .0008)
        self.assertTrue(np.all(np.diff(distance, axis=1) > 0))
        with self.assertRaisesRegex(ValueError, "Missing brow guide"):
            sable.seat(ridge, paths[:-1], new)

    def test_damaged_guides_stop_the_bake(self):
        points, radius = self.guides()
        for broken, widths in ((points[:600], radius[:600]), (points, radius[:, :-1]), (points, radius * np.nan),
                               (points[:, :-1], radius[:, :-1]), (points * (0., 1., 1.), radius)):
            with self.assertRaises(ValueError):
                sable.bake(broken, widths)
