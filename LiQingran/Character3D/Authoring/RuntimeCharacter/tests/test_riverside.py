"""The river wardrobe and its moving guides, independent of Blender's scene state."""

import unittest

import numpy as np
from wanqing import comb, folds, loom, side_ribbon, temple_fall
from wanqing.validation import check_forelocks


def rings(rows, columns, radius, step):
    angle = np.arange(columns) * (2 * np.pi / columns)
    height = step * np.arange(rows)[:, None]
    return np.stack(np.broadcast_arrays(radius * np.cos(angle), radius * np.sin(angle), height), axis=-1)


class RiverWardrobeTests(unittest.TestCase):
    def test_folded_hemp_tapers_between_the_sewn_waist_and_the_ground(self):
        rings, weights = folds.kneeling_hem(80)
        np.testing.assert_allclose(weights.sum(axis=2), 1.)
        self.assertTrue((weights >= 0.).all())
        self.assertTrue((weights[0, :, 0] == 1).all())
        self.assertTrue((weights[-1, :, 2] == 1).all())
        self.assertTrue(np.all(np.diff(rings[:, :, 2], axis=0) < 0))
        # Board tops are 19 mm above the origin. The damp hem hangs
        # clear even with the lowest point of the last ripple.
        floor = rings[-1, :, 2] - .95 + .456 - .019
        self.assertTrue(((floor > .003) & (floor < .011)).all())
        self.assertGreater(np.ptp(rings[-1, :, 1]), .70)
        with self.assertRaisesRegex(ValueError, "pleats"):
            folds.kneeling_hem(32)

    def test_side_returns_split_the_hem_without_moving_the_sewn_waist(self):
        grid, weights = folds.kneeling_hem(80)
        edge = weights[..., 2]
        centre, left, right = folds.skirt_returns(grid, edge)
        np.testing.assert_allclose(centre + left + right, edge)
        self.assertTrue((np.stack((centre, left, right)) >= 0).all())
        self.assertTrue((left * right == 0).all())
        self.assertEqual(centre[-1, 0], 1)
        self.assertEqual(centre[-1, 40], 1)
        self.assertEqual(left[-1, 60], 1)
        self.assertEqual(right[-1, 20], 1)
        self.assertLessEqual(np.count_nonzero(np.stack((*np.moveaxis(weights[..., :2], 2, 0),
                                                         centre, left, right)), axis=0).max(), 4)

    def test_knee_tuck_is_continuous_and_leaves_the_floor_and_waist_fixed(self):
        rings, weights = folds.kneeling_hem(80)
        panels = folds.kneeling_panels(rings, weights)
        tuck = panels["Kneel_tuck"]
        np.testing.assert_allclose(sum(panels.values()), 1., atol=1.e-12)
        self.assertTrue((np.stack(list(panels.values())) >= 0).all())
        self.assertLessEqual(np.count_nonzero(list(panels.values()), axis=0).max(), 4)
        np.testing.assert_array_equal(tuck[[0, -1]], 0.)
        np.testing.assert_array_equal(tuck[:, 40], 0.)
        np.testing.assert_allclose(tuck[:, 1:40], tuck[:, :40:-1], atol=1.e-12)
        self.assertGreater(tuck[30, 0], .80)
        self.assertLess(np.max(abs(np.diff(tuck, axis=0))), .16)
        with self.assertRaisesRegex(ValueError, "matching skirt"):
            folds.kneeling_panels(rings, weights[:-1])

    def test_loose_sleeve_surrounds_the_elbow_but_holds_both_seams(self):
        stations = np.linspace(0., 1.12, 561)
        weights = np.stack(folds.hanging_sleeve(stations))
        np.testing.assert_allclose(weights.sum(axis=0), 1.)
        self.assertTrue((weights >= 0.).all())
        self.assertTrue((weights[0, stations < .07] == 1).all())
        self.assertTrue((weights[2, stations >= .96] == 1).all())
        self.assertEqual(weights[3].max(), 1)
        self.assertLess(np.max(abs(np.diff(weights[3]))), .015)
        # The repair is sewn onto intermediate, fractional courses.
        patch = folds.hanging_sleeve(np.array([.697, .749, .80, .932]))[3]
        self.assertTrue(np.all(np.diff(patch) < 0))

    def test_silk_opens_below_the_elbow_and_turns_up_at_the_corner(self):
        z = np.array([1.34, 1.03, .91, .60])
        spread, lift = folds.billow(z, -.26)
        self.assertEqual(spread[0], 0.)
        self.assertGreater(spread[2], spread[1])
        self.assertGreater(spread[2], spread[3])
        self.assertGreater(lift[3], .035)
        np.testing.assert_array_equal(folds.billow(z, .16), np.zeros((2, len(z))))

    def test_river_dyes_keep_the_loom_and_microsurface_of_the_white_robe(self):
        self.assertEqual(set(loom.RIVER_SILK), {"Mist", "Reed", "Peacock"})
        for name, dyes in loom.RIVER_SILK.items():
            with self.subTest(panel=name):
                white, height, roughness = loom.yardage(name, 256)
                blue, relief, response = loom.yardage(name, 256, dyes=dyes)
                np.testing.assert_array_equal(height, relief)
                np.testing.assert_array_equal(roughness, response)
                self.assertTrue(np.all((blue >= 0.) & (blue <= 1.)))
                self.assertGreater((blue[:, :, 2] - blue[:, :, 0]).mean(), .15)
                self.assertGreater(np.mean(abs(blue - white)), .045)
                np.testing.assert_array_equal(white, loom.yardage(name, 256)[0])

    def test_bias_folds_are_opposed_and_keep_the_sewn_wrist_and_elbow_fixed(self):
        grid = rings(52, 72, .026, .004)
        near, far = [folds.arm_wrap(grid, side) for side in ("R", "L")]
        for arm in (near, far):
            np.testing.assert_array_equal(arm[:14], grid[:14])
            np.testing.assert_array_equal(arm[47:], grid[47:])
            np.testing.assert_array_equal(arm[:, :, 2], grid[:, :, 2])
            shift = np.linalg.norm(arm - grid, axis=2)
            self.assertGreater(shift.max(), .002)
            self.assertLess(shift.max(), .006)
        self.assertGreater(np.max(abs(near - far)), .002)
        with self.assertRaises(ValueError):
            folds.arm_wrap(grid, "?")
        with self.assertRaisesRegex(ValueError, "Collapsed wrist"):
            folds.arm_wrap(grid * [0., 0., 1.], "R")

    def test_wind_reaches_the_free_edge_after_the_elbow_and_loops_smoothly(self):
        from wanqing import silk_motion

        # Sample one full 24-second cycle at the same rate as the game.
        phase = np.linspace(0., 2. * np.pi, 577)
        bend, yaw = silk_motion.gust(phase)
        end, twist = silk_motion.gust(phase - silk_motion.LAG)
        for curve in (bend, yaw, end, twist):
            self.assertAlmostEqual(curve[0], curve[-1])
            self.assertLess(abs(curve[-2] - 2. * curve[0] + curve[1]), .002)
            self.assertLess(np.abs(np.diff(curve)).max(), .015)
        # The outer corner trails the body by several frames, without
        # making the band turn against the main gust.
        peak = np.argmax(bend[:-1])
        delay = (np.argmax(end[:-1]) - peak) % 576
        self.assertGreaterEqual(delay, 4)
        self.assertLessEqual(delay, 8)
        self.assertLess(np.max(abs(end - bend)), .076)
        self.assertGreater(np.ptp(twist - yaw), .02)

    def test_only_the_free_panel_can_transfer_its_weight_to_the_corner(self):
        from wanqing import silk_motion

        distance = np.linspace(-.12, .72, 128)
        freedom = loom.smooth(.078, .483, distance)
        main, corner = silk_motion.split(freedom, distance)
        np.testing.assert_allclose(main + corner, freedom, atol=1.e-14)
        self.assertTrue((main >= 0.).all() and (corner >= 0.).all())
        self.assertTrue((np.diff(corner) >= 0.).all())
        self.assertLess(np.max(np.diff(corner)), .045)
        self.assertTrue((corner[distance < .18] == 0.).all())
        self.assertTrue((main[distance > .59] == 0.).all())

    def test_piping_takes_up_spare_width_without_moving_the_mouth_of_the_cuff(self):
        grid = rings(68, 64, .059, .012)
        # A flared hem has more room for the strip on the outside of the bend.
        grid[:, :, 2] *= 1. + grid[:, :, 0] * 5.
        result = folds.bound_edge(grid)
        np.testing.assert_array_equal(result[:56], grid[:56])
        np.testing.assert_array_equal(result[[64, 65, 67]], grid[[64, 65, 67]])
        widths = np.linalg.norm(np.diff(result, axis=0), axis=2)
        self.assertEqual([64 + k for k, _ in folds.PIPING], [56, 63, 65])
        self.assertLess(widths[[56, 63, 65]].max(), .0035)
        self.assertTrue(np.all(np.diff(result[:, :, 2], axis=0) > 0.))
        thin = rings(68, 64, .046, .002)
        np.testing.assert_array_equal(folds.bound_edge(thin), thin)
        thin[64] = thin[63]
        with self.assertRaisesRegex(ValueError, "Collapsed piping"):
            folds.bound_edge(thin)

    def test_swept_belt_preserves_each_section_and_its_arclength_below_the_seam(self):
        t = np.linspace(0., 1., 76)**1.18
        cross = np.linspace(-.013, .013, 7)
        strip = np.stack(np.broadcast_arrays(.065 + cross, -.136 - .14 * t[:, None], 1.12 - .53 * t[:, None]), axis=2)
        original = strip.copy()
        result, wind = side_ribbon.in_wind(strip, .36, .16)
        np.testing.assert_array_equal(strip, original)
        np.testing.assert_allclose(result[wind == 0.], strip[wind == 0.], atol=1.e-12)
        self.assertEqual(wind[0], 0.)
        self.assertEqual(wind[-1], 1.)
        self.assertGreater(strip[-1, 3, 0] - result[-1, 3, 0], .08)
        for before, after in ((strip.mean(axis=1), result.mean(axis=1)), (strip.transpose(1, 0, 2), result.transpose(1, 0, 2))):
            np.testing.assert_allclose(np.linalg.norm(np.diff(before, axis=0), axis=-1),
                                       np.linalg.norm(np.diff(after, axis=0), axis=-1), atol=1.e-12)
        strip[12] = strip[11]
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            side_ribbon.in_wind(strip, .36, .16)

    def test_each_curl_tracks_its_own_guide_and_stays_on_one_atlas_lane(self):
        count = sum(n for n, _ in temple_fall.LOCKS)
        t = np.linspace(0., 1., temple_fall.ROWS)
        guides = np.zeros((count, len(t), 3))
        guides[:, :, 0] = np.linspace(-.06, .06, count)[:, None]
        guides[:, :, 2] = 1.6 - .225 * t
        share = np.broadcast_to(np.stack((1. - t, t), axis=1), (count, len(t), 2))
        patches, uv, weights = temple_fall.bank_curls(guides, share)
        self.assertEqual(len(patches), 7)
        width = np.linalg.norm(patches[:, :, -1] - patches[:, :, 0], axis=-1)
        self.assertTrue(np.all(width[:, -1] < .3 * width.max(axis=1)))
        self.assertEqual(len(np.unique(np.floor(uv[:, 0, 0, 0] * comb.LANES))), len(patches))
        lanes = np.floor(uv[:, :, :, 0] * comb.LANES)
        self.assertTrue(np.all(lanes == lanes[:, :1, :1]))
        groups = weights.reshape(*patches.shape[:3], -1)
        for i, (_, _, _, fraction) in enumerate(temple_fall.CURLS):
            np.testing.assert_allclose(groups[i, :, :, 1], np.broadcast_to(t[:, None] * fraction, groups[i, :, :, 1].shape))
            for indices in ((0, 1, 2), (0, 2, 3)):
                grid = uv[i]
                panels = np.stack((grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]), axis=2)
                check_forelocks(panels[:, :, indices].reshape(-1, 3, 2).astype(np.float32))
        for bad in (share[:-1], share * .99, share + np.nan):
            with self.assertRaises(ValueError):
                temple_fall.bank_curls(guides, bad)
