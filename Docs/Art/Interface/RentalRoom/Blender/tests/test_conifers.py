"""The edge of the card is transparent. Its visible stem must actually meet the wooden twig."""

import unittest

import numpy as np
import wanqing_needles as needles


class Sprays(unittest.TestCase):
    def test_visible_stem_sits_on_its_own_shoot_at_both_detail_levels(self):
        shoots = np.array([((.83, .68, 4.39), (.55, -.5, 5.26)), ((-1., 2., 3.), (-1.5, 1.39, 3.4))])
        for near in (False, True):
            xyz, faces, uv = needles.sprays(shoots, near, np.random.default_rng(4))
            with self.subTest(near=near):
                fans = xyz.reshape(len(shoots), -1, 9, 3)
                anchor = fans[:, :, 1] + needles.BASE / needles.JOINT * (fans[:, :, 4] - fans[:, :, 1])
                delta = anchor - shoots[:, 0:1]
                length = (shoots[:, 1:2] - shoots[:, 0:1])
                along = np.sum(delta * length, axis=2) / np.sum(length ** 2, axis=2)
                self.assertGreater(along.min(), 0)
                self.assertLess(along.max(), 1)
                np.testing.assert_allclose(delta, along[:, :, None] * length, atol=1.e-12, rtol=0.)
                lanes = (uv * (needles.COLUMNS, needles.ROWS)).reshape(-1, 9, 2)
                np.testing.assert_array_equal(np.ptp(lanes, axis=1), np.ones((len(lanes), 2)))
                np.testing.assert_allclose(lanes[:, 1, 0] % 1, .5)
                np.testing.assert_allclose(lanes[:, 1, 1] % 1, 0.)
                a, b, c, d = xyz[faces].transpose(1, 0, 2)
                n, m = np.cross(b - a, c - a), np.cross(c - a, d - a)
                self.assertGreater(np.min(np.sum(n * m, axis=1)), 0.)

    def test_each_chart_has_a_connected_stem_and_clear_gutters(self):
        rgb, mask = needles.atlas()
        self.assertEqual(rgb.shape, (needles.ROWS * needles.SIZE, needles.COLUMNS * needles.SIZE, 3))
        self.assertEqual(rgb.shape[:2], mask.shape)
        for values in (rgb, mask):
            self.assertTrue(np.isfinite(values).all())
            self.assertGreaterEqual(values.min(), 0.)
            self.assertLessEqual(values.max(), 1.)
        rows = mask.reshape(needles.ROWS, needles.SIZE, needles.COLUMNS, needles.SIZE)
        for tile in rows.transpose(0, 2, 1, 3).reshape(-1, needles.SIZE, needles.SIZE):
            self.assertLess(tile.mean(), .32)
            self.assertGreater(tile.mean(), .15)
            self.assertFalse(tile[:6].any() or tile[-6:].any() or tile[:, :6].any() or tile[:, -6:].any())
            base = int(needles.BASE * needles.SIZE)
            self.assertTrue(np.all(tile[base - 1:base + 1, needles.SIZE // 2 - 1:needles.SIZE // 2 + 1] == 1.))
            seen = np.zeros_like(tile, dtype=bool)
            seen[base, needles.SIZE // 2] = True
            painted = tile > .08
            # A diagonal touch alone must not leave a half-opaque isolated tip.
            for _ in range(2 * needles.SIZE):
                expanded = seen.copy()
                expanded[1:] |= seen[:-1]
                expanded[:-1] |= seen[1:]
                expanded[:, 1:] |= seen[:, :-1]
                expanded[:, :-1] |= seen[:, 1:]
                expanded &= painted
                if np.array_equal(expanded, seen):
                    break
                seen = expanded
            self.assertFalse(np.any((tile > .5) & ~seen))
