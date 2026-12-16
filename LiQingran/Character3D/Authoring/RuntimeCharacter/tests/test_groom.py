"""Pure geometry checks for the master groom, the flattened hair and the windblown lengths."""

import unittest

import numpy as np
from wanqing import comb, hair_frames, hairline, rain_locks, temple_fall, winding
from wanqing.validation import (
    check_coil,
    check_hair_faces,
    check_tip_weights,
    hair_triangles,
)


class TempleTests(unittest.TestCase):
    def test_turning_locks_leave_the_ear_before_following_the_neck(self):
        height = np.vstack([np.linspace(.064, tip, temple_fall.ROWS) for tip in (-.19, -.085)])
        weights = temple_fall.along_lock(height).reshape(*height.shape, 3)
        np.testing.assert_allclose(weights.sum(axis=2), 1., atol=1.e-12)
        self.assertGreaterEqual(weights.min(), 0.)
        self.assertTrue(np.all(np.diff(weights[:, :, 0], axis=1) <= 0))
        self.assertTrue(np.all(weights[height >= .014, 0] == 1.))
        self.assertGreater(weights[0, -1, 1], .77)
        self.assertGreater(weights[1, -1, 0], weights[0, -1, 0])
        self.assertLess(np.abs(np.diff(weights, axis=1)).max(), .066)
        for bad in (height[:, :-1], height[::-1, ::-1], height + np.nan):
            with self.assertRaisesRegex(ValueError, "temple lock"):
                temple_fall.along_lock(bad)

    def test_roots_descend_towards_the_ear_without_moving_the_low_or_forward_guides(self):
        roots = .001 * np.array([[61., -68., 72.], [68., -40., 23.], [76., -10., 54.], [76., 7., 71.]])
        targets, drop = hairline.root_targets(roots)
        mirror = np.array([-1., 1., 1.])
        other, distances = hairline.root_targets(roots * mirror)
        np.testing.assert_array_equal(targets[:2], roots[:2])
        np.testing.assert_array_equal(targets[:, 1], roots[:, 1])
        np.testing.assert_allclose(targets * mirror, other)
        np.testing.assert_allclose(drop, distances)
        np.testing.assert_allclose(drop, roots[:, 2] - targets[:, 2])
        self.assertTrue((drop[2:] > .015).all())
        self.assertTrue((targets[2:, 0] < roots[2:, 0]).all())
        for invalid in (roots[:, :2], roots[:0], roots + np.nan, np.zeros_like(roots)):
            with self.assertRaisesRegex(ValueError, "temple roots"):
                hairline.root_targets(invalid)

    def test_temple_sweep_separates_the_turn_without_moving_the_root_or_knot(self):
        rows = hairline.SWEEP_ROWS
        width = len(hairline.STATIONS)
        t = np.linspace(0., 1., rows)
        yaw = np.linspace(.74, 1.78, width)[:, None] + .56 * t
        height = .57 + .78 * t
        axes = np.stack(np.broadcast_arrays(np.sin(yaw) * np.cos(height), -np.cos(yaw) * np.cos(height),
                                            np.sin(height)), axis=-1)
        lateral = np.stack((np.cos(yaw), np.sin(yaw), np.zeros_like(yaw)), axis=-1)
        centres = comb.CRANIUM + axes * comb.RADII
        half = centres[:, :, None] + lateral[:, :, None] * np.array([-.004, 0., .004])[:, None]
        mirror = np.array([-1., 1., 1.])
        source = np.concatenate((half * mirror, half))
        before = source.copy()
        sweep = hairline.comb_sweep(source)
        np.testing.assert_array_equal(before, source)
        np.testing.assert_allclose(sweep[:width] * mirror, sweep[width:], atol=1.e-12)
        np.testing.assert_array_equal(sweep[:, 0], before[:, 0])
        np.testing.assert_array_equal(sweep[:, -1, 1], before[:, -1, 1])
        span = np.linalg.norm(sweep[:, :, -1] - sweep[:, :, 0], axis=-1)
        self.assertGreater(span.min(), .0001)
        self.assertLess(span[-4:, 3].max(), .001)
        self.assertGreater(span[-4:, 8].min(), .005)
        for bad in (source[:-1], source[:, :-1], source[:, :, :2], source + np.nan):
            with self.assertRaisesRegex(ValueError, "Invalid temple sweep"):
                hairline.comb_sweep(bad)

    def test_undercoat_follows_the_head_across_tiles_without_staining_the_cheek(self):
        z = np.linspace(32., 67., 141)
        roots = np.stack([np.full_like(z, 73.), np.full_like(z, -11.), z], axis=1)
        skin = np.array([[68., -44., 3.], [80., 0., 12.], [61., -86., 38.], [36., -107., 25.]])
        points = np.vstack((skin, roots))
        detail = np.ones((len(points), 5))
        hairline.shade_roots(points, detail)
        np.testing.assert_array_equal(detail[:len(skin)], 1.)
        np.testing.assert_array_equal(detail[:, 3], 1.)
        self.assertTrue((detail[:, :3] > 0.).all())
        self.assertGreater(np.ptp(detail[:, 0]), .25)
        self.assertGreater(np.ptp(detail[:, 4]), .14)
        # The two UV islands encounter the same vertices in a different order.
        tile = np.ones_like(detail[::3])
        hairline.shade_roots(points[::3][::-1], tile)
        np.testing.assert_allclose(detail[::3], tile[::-1])


class GuideTests(unittest.TestCase):
    def test_forelock_budget_favours_the_free_tips_without_coincident_rows(self):
        for rows in (5, 12, 21, 48, 123, 224):
            indices = hair_frames.fringe_samples(rows)
            self.assertEqual(len(indices), (rows + 1) // 2)
            self.assertEqual((indices[0], indices[-1]), (0, rows - 1))
            spans = np.diff(indices)
            self.assertGreater(spans.min(), 0)
            self.assertLess(spans[-1], spans[0])
        for rows in (4, -5, 21.5):
            with self.assertRaisesRegex(ValueError, "forelock"):
                hair_frames.fringe_samples(rows)

    def test_rain_clumps_follow_the_inner_wisps_and_stay_in_their_texture_strips(self):
        t = np.linspace(0., 1., 49)
        # The last four length groups hang freely beside the ear.
        fibres = np.zeros((2, 6, 4, 4, 49, 3))
        side = np.array([-1., 1.])[:, None, None, None, None]
        fibres[..., 0] = side * (.02 + .037 * t + np.arange(4)[:, None] * .0005)
        fibres[..., 1] = -.086 - .024 * np.sin(2.7 * t)
        fibres[..., 2] = 1.65 - .260 * t
        wet, atlas = rain_locks.fallen(fibres)
        self.assertEqual(wet.shape, (16, 49, 3, 3))
        self.assertEqual(atlas.shape, (16, 49, 3, 2))
        np.testing.assert_allclose(wet[:, 0, 1], fibres[:, :2, :, 1, 0].reshape(-1, 3), atol=.000011)
        width = np.linalg.norm(wet[:, :, 0] - wet[:, :, -1], axis=-1)
        self.assertGreater(width.min(), .00005)
        self.assertLess(width[:, [0, -1]].max(), .0002)
        self.assertGreater(width[:, 24].min(), .003)
        self.assertLess(width.max(), .014)
        lanes = np.floor(atlas[:, :, :, 0] * 8)
        self.assertTrue(np.all(lanes == lanes[:, :1, :1]))
        self.assertTrue(np.all(np.diff(atlas[:, :, :, 1], axis=1) < 0))
        fibres[:, 2:, :, :, :, 1] -= .03
        np.testing.assert_array_equal(rain_locks.fallen(fibres)[0], wet)

    def test_wet_fringe_refuses_lost_guides_and_collapsed_spines(self):
        guides = np.zeros((2, 6, 4, 4, 49, 3))
        for bad in (guides[:, :1], guides[0], guides[:, :, :-1], guides, guides + np.nan):
            with self.assertRaises(ValueError):
                rain_locks.fallen(bad)

    def test_damp_bundles_clear_the_crown_gradually_and_keep_their_broken_ends(self):
        radii = np.tile([.08, .265, .272, .13], 3)
        lengths = np.full(len(radii), 264.)
        width = hair_frames.wet_radii(radii, lengths, 49, 4)
        self.assertTrue(np.all((width > 0.) & (width <= radii[:, None])))
        coverage = width / radii[:, None]
        self.assertLess(coverage[:, 0].max(), .025)
        self.assertGreater(coverage[:, 24].min(), .5)
        self.assertLess(coverage[:, -1].max(), .06)
        np.testing.assert_allclose(coverage[0], coverage[3])
        self.assertGreater(np.ptp(coverage[::4, 15]), .18)
        # A change of tessellation must not move the parting.
        denser = hair_frames.wet_radii(radii, lengths, 97, 4)
        np.testing.assert_allclose(denser[:, ::2], width)
        for bad in (lengths[:-1], lengths * .001, lengths * np.nan):
            with self.assertRaisesRegex(ValueError, "wet bundle"):
                hair_frames.wet_radii(radii, bad, 49, 4)

    def test_only_the_low_outer_back_locks_turn_behind_the_ear(self):
        spine = np.array([[.067, -.013, 1.575], [.086, -.002, 1.563], [.09, .01, 1.549],
                          [.086, .024, 1.534], [.081, .046, 1.503], [.08, .061, 1.413]])
        guide = spine[:, None, :] + np.array([[-.003, .004, 0.], [0., 0., 0.], [.003, -.004, 0.]])
        untouched = guide + [0., 0., .055]
        low = guide.copy()
        high = untouched.copy()
        mirrored = guide * [-1., 1., 1.]
        for lock in [low, high, mirrored]:
            hair_frames.tuck_behind_ear(lock)
        np.testing.assert_array_equal(high, untouched)
        np.testing.assert_array_equal(low[[0, -1]], guide[[0, -1]])
        np.testing.assert_allclose(mirrored, low * [-1., 1., 1.], rtol=0., atol=1.e-12)
        self.assertGreater(low[2, :, 1].min(), .02)
        self.assertLess(low[2, 1, 0], spine[2, 0])
        self.assertTrue((np.diff(low[:, :, 2], axis=0) < 0).all())
        with self.assertRaisesRegex(ValueError, "back lock"):
            hair_frames.tuck_behind_ear(guide[:, 1:])

    def test_crown_guards_arc_towards_the_light_without_sliding_either_endpoint(self):
        guide = np.linspace([.09, -.019, .012], [.009, .022, .088], 14)
        originals = np.array([guide, guide, guide * .21])
        bent = hair_frames.crown_wisps(originals, np.zeros(3))
        np.testing.assert_array_equal(bent[:, [0, -1]], originals[:, [0, -1]])
        np.testing.assert_allclose(bent[-1], originals[-1], rtol=0., atol=1.e-12)
        self.assertGreater(np.linalg.norm(bent[0, 7]) - np.linalg.norm(guide[7]), .002)
        self.assertGreater(np.linalg.norm(bent[1, 7] - bent[0, 7]), .001)
        bad = originals.copy()
        bad[0, 3] = bad[0, 2]
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            hair_frames.crown_wisps(bad, np.zeros(3))

    def test_smoothed_crown_keeps_parting_knot_and_straight_guide(self):
        smooth = np.linspace([0., .1, .2], [.06, .12, .21], 6)
        folded = smooth.copy()
        folded[:, 0] = [0., .01, .022, .061, .068, .06]
        original = np.stack([folded, smooth])
        result = hair_frames.loose_crown(original)
        np.testing.assert_array_equal(result[:, [0, -1]], original[:, [0, -1]])
        np.testing.assert_array_equal(result[1], smooth)
        self.assertLess(np.linalg.norm(np.diff(result[0], axis=0), axis=1).sum(),
                        np.linalg.norm(np.diff(folded, axis=0), axis=1).sum())

    def test_wind_rotates_sections_without_flattening_or_shifting_the_guide(self):
        t = np.linspace(0., .8, 9)
        profile = np.array([[-.03, .002, 0.], [0., 0., 0.], [.02, .001, 0.]])
        rest = np.tile(profile, (1, len(t), 1, 1))
        rest[0, :, :, 2] += 1.6 - t[:, None]
        moved = rest.copy()
        moved[0, :, :, 0] += t[:, None]
        moved[0, :, :, 2] = 1.6
        pinned = moved[:, 0].copy()
        centres = moved[:, :, 1].copy()
        hair_frames.follow_guide(rest, moved, np.minimum(1., t * 5)[None])
        np.testing.assert_array_equal(moved[:, 0], pinned)
        np.testing.assert_array_equal(moved[:, :, 1], centres)
        turned = moved[0, 2:] - centres[0, 2:, None]
        expected = profile[:, [2, 1, 0]]
        np.testing.assert_allclose(turned, np.broadcast_to(expected, turned.shape), atol=1.e-12)

    def test_curled_tip_transports_both_edges_through_a_half_turn(self):
        # First four steps vertical, last six describing a hook. The
        # final tangent is antiparallel to the one it had at rest.
        turn = np.array([0., 0., 0., 0., 0., 30., 75., 113., 158., 180.]) * np.pi / 180.
        steps = np.stack((np.sin(turn), np.zeros_like(turn), -np.cos(turn)), axis=1) * .016
        hook = np.vstack((np.zeros(3), np.cumsum(steps, axis=0)))
        straight = np.arange(len(hook))[:, None] * np.array([0., 0., -.016])
        section = np.array([[-.003, .0006, 0.], [0., 0., 0.], [.002, .0004, 0.]])
        rest = (straight[:, None] + section)[None]
        moved = (hook[:, None] + section)[None]
        hair_frames.follow_guide(rest, moved, np.ones(rest.shape[:2]), curl=True)
        np.testing.assert_array_equal(moved[0, :, 1], hook)
        np.testing.assert_allclose(moved[0, :4], rest[0, :4], atol=1.e-12)
        relative = moved[0] - hook[:, None]
        np.testing.assert_allclose(relative[-1], section * [-1., 1., -1.], atol=1.e-12)
        width = relative[:, 2] - relative[:, 0]
        np.testing.assert_allclose(np.linalg.norm(width, axis=1), np.linalg.norm(width[0]), atol=1.e-12)
        self.assertTrue(np.all(np.sum(width[1:] * width[:-1], axis=1) > 0.))
        # A reversal inside one individual segment still has no turning axis.
        broken = rest.copy()
        broken[:, -1, :, 2] = .01
        with self.assertRaisesRegex(ValueError, "reverses"):
            hair_frames.follow_guide(rest, broken, np.ones(rest.shape[:2]), curl=True)

    def test_collapsed_and_opposite_tangents_fail(self):
        guide = np.zeros((1, 6, 3, 3))
        guide[0, :, :, 2] = np.arange(6)[:, None]
        with self.assertRaisesRegex(ValueError, "reverses"):
            hair_frames.follow_guide(guide, guide[:, ::-1].copy(), np.ones((1, 6)))
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            hair_frames.follow_guide(guide, np.zeros_like(guide), np.ones((1, 6)))
        with self.assertRaisesRegex(ValueError, "weight"):
            hair_frames.follow_guide(guide, guide.copy(), np.full((1, 6), np.nan))

    def test_free_end_can_uncurl_without_displacing_either_attachment(self):
        lock = np.zeros((4, 3, 3))
        lock[:, :, 0] = [-.002, 0., .002]
        lock[:, :, 2] = np.array([.071, .049, .013, .018])[:, None]
        original = lock.copy()
        hair_frames.ease_tip(lock)
        np.testing.assert_array_equal(lock[[0, 1, 3]], original[[0, 1, 3]])
        self.assertTrue((np.diff(lock[:, :, 2], axis=0) < 0).all())

    def test_gust_rounds_short_bends_and_tapers_by_rest_length(self):
        heights = np.r_[1.6, 1.55, 1.47, np.linspace(1.42, .97, 21)]
        rest = np.zeros((len(heights), 3, 3))
        rest[:, :, 2] = heights[:, None]
        rest[:, :, 0] = [-.006, 0., .006]
        moved = rest.copy()
        moved[-10::2, :, 0] -= .024
        turn = np.linspace(0., 1., len(rest))
        hair_frames.comb_lengths(rest, moved, turn, tip_width=.2, gust=.4)
        np.testing.assert_array_equal(moved[:2], rest[:2])
        np.testing.assert_array_equal(rest[:, 1, 0], 0.)
        direction = hair_frames.direction(np.diff(moved[:, 1], axis=0))
        cosines = np.sum(direction[1:] * direction[:-1], axis=1)
        self.assertGreater(cosines[-9:].min(), np.cos(np.deg2rad(30)))
        self.assertLess(moved[-1, 1, 2], rest[-1, 1, 2])
        widths = np.linalg.norm(moved[:, 2] - moved[:, 0], axis=1)
        self.assertAlmostEqual(widths[-1], .2 * widths[0], places=10)
        self.assertTrue(np.all(np.diff(widths[-8:]) < 0.))

    def test_crosswind_follows_the_collar_then_bends_without_stretching(self):
        t = np.linspace(0., 1., 28) ** 1.28
        points = np.column_stack((-.38 * t, .064 + .158 * t, 1.575 - .758 * t))
        before = points.copy()
        for gust in (-1., 0., 1.):
            blown = hair_frames.flow_turn(points, t, gust)
            np.testing.assert_allclose(blown[points[:, 2] > 1.385], points[points[:, 2] > 1.385], atol=1.e-12)
            lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
            np.testing.assert_allclose(np.linalg.norm(np.diff(blown, axis=0), axis=1), lengths, atol=1.e-12)
            self.assertGreater(np.max(np.abs(blown[-6:] - points[-6:])), .01)
        np.testing.assert_array_equal(before, points)
        with self.assertRaisesRegex(ValueError, "Invalid wind"):
            hair_frames.flow_turn(points, t[::-1], 1.)
        with self.assertRaisesRegex(ValueError, "Invalid wind"):
            hair_frames.flow_turn(points, t, np.nan)

    def test_crosswind_keeps_the_hanging_cut_even_when_the_absolute_push_would_stretch_it(self):
        # A long outer card leaving a sharp turn over the collar. The
        # imposed wind is a field of directions, not a new cut length.
        t = np.linspace(0., 1., 34) ** 1.18
        centre = np.column_stack((-.105 + .009 * np.cos(27 * t), .094 + .017 * t, 1.623 - .71 * t))
        width = np.column_stack((.008 + .002 * t, -.003 * t, .001 * t))
        rest = np.stack((centre - width, centre, centre + width), axis=1)
        wind = np.maximum(1.501 - centre[:, 2], 0.)
        gust = rest + (wind[:, None, None] * np.array([-.919, .337, .064]))
        lengths = np.linalg.norm(np.diff(centre, axis=0), axis=1)
        self.assertGreater(np.linalg.norm(np.diff(gust[:, 1], axis=0), axis=1).sum(), 1.21 * lengths.sum())
        for strength in (-1., 0., 1.):
            moved = gust.copy()
            hair_frames.comb_lengths(rest, moved, np.clip((wind - .06) * 4, 0., 1.),
                                     tip_width=.139, gust=strength, riverside=True)
            np.testing.assert_allclose(moved[:3], rest[:3], atol=1.e-12, rtol=0.)
            result = np.linalg.norm(np.diff(moved[:, 1], axis=0), axis=1)
            np.testing.assert_allclose(result, lengths, atol=1.e-12, rtol=0.)
            self.assertLess(moved[-1, 1, 0], centre[-1, 0] - .177)

    def test_wind_direction_requires_matching_uncollapsed_sections(self):
        cut = np.linspace([-.02, .09, 1.55], [-.04, .12, .872], 15)
        collapsed = cut.copy()
        collapsed[6] = collapsed[5]
        for a, b in ((cut, cut[:-1]), (collapsed, cut), (cut, collapsed), (cut + np.nan, cut)):
            with self.assertRaises(ValueError):
                hair_frames.wind_guide(a, b, .7)

    def test_dense_lining_follows_the_nape_without_extending_its_hem(self):
        h = np.linspace(1.52, 1.04, 18)
        x = np.linspace(-.1, .1, 21)
        veil = np.stack(np.broadcast_arrays(x, .078, h[:, None]), axis=2).reshape(-1, 3)
        wind = veil.copy()
        wind[:, 0] -= np.maximum(1.47 - wind[:, 2], 0.) * .797
        swept = hair_frames.gather_lining(veil, len(x), wind=wind).reshape(len(h), len(x), 3)
        np.testing.assert_allclose(swept[0], veil[:len(x)], rtol=0., atol=1.e-12)
        self.assertLess(swept[-1, :, 0].mean(), -.235)
        self.assertLess(np.ptp(swept[-1, :, 0]), .114)
        self.assertGreater(swept[-1, :, 2].min(), h[-1] + .063)
        self.assertTrue(np.all(np.diff(swept[:, :, 2], axis=0) < 0))
        with self.assertRaisesRegex(ValueError, "lining"):
            hair_frames.gather_lining(veil, len(x), wind=wind[1:])
        with self.assertRaisesRegex(ValueError, "lining"):
            hair_frames.gather_lining(veil + np.nan, len(x), wind=wind)

    def test_tip_joint_progress_slows_monotonically_without_crossing_the_shaft(self):
        t = np.linspace(0., 1., hair_frames.TIP_ROWS)
        weights = np.stack((np.column_stack((1 - t, t)), np.column_stack((t, 1 - t))))
        old = weights.copy()
        path = np.zeros((*weights.shape[:2], 3))
        path[:, :, 0] = t
        fitted = hair_frames.tip_weights(weights, path)
        np.testing.assert_array_equal(old, weights)
        np.testing.assert_allclose(fitted.sum(axis=2), 1., atol=1.e-12)
        np.testing.assert_array_equal(fitted[:, 0], weights[:, 0])
        np.testing.assert_allclose(fitted[:, -1], .5, atol=1.e-12)
        progress = np.diff(fitted[0, :, 1])
        self.assertTrue((progress > 0.).all() and (np.diff(progress) < 0.).all())
        weights[1, 0] = [1.25, -.25]
        with self.assertRaisesRegex(ValueError, "Invalid terminal"):
            hair_frames.tip_weights(weights, path)

    def test_trimmed_ends_do_not_advance_one_full_row_of_joint_travel(self):
        distances = np.array([[0., .25, .49, .73, .98, 1.], [0., .22, .63, .86, .92, 1.]])
        path = np.zeros((*distances.shape, 3))
        path[:, :, 2] = .11 * distances
        path[1, 2:, 0] = path[1, 2:, 2] - path[1, 1, 2]
        path[1, 2:, 2] = path[1, 1, 2]
        weights = np.stack((1. - distances, distances), axis=-1)
        fitted = hair_frames.tip_weights(weights, path)
        np.testing.assert_allclose(fitted[:, :, 1], distances - .5 * distances**2, atol=1.e-12)
        self.assertLess(fitted[0, -1, 1] - fitted[0, -2, 1], .00021)
        for bad in (path[:1], path + np.nan, path * 0.):
            with self.assertRaisesRegex(ValueError, "terminal guide"):
                hair_frames.tip_weights(weights, bad)

    def test_broad_windblown_tips_move_past_the_last_row_without_shifting_the_curl(self):
        lock = np.zeros((4, 3, 3))
        lock[:, :, 0] = (-.002, 0., .002)
        lock[:, :, 2] = np.array([.052, .026, .00235, 0.])[:, None]
        lock[-1, 0, 2] = .00228
        initial = lock.copy()
        hair_frames.advance_tip(lock)
        np.testing.assert_array_equal(lock[:-1], initial[:-1])
        np.testing.assert_array_equal(lock[:, 1], initial[:, 1])
        np.testing.assert_allclose(lock[-2] - lock[-1], np.tile([0., 0., .00235], (3, 1)))
        intact = lock.copy()
        hair_frames.advance_tip(lock)
        np.testing.assert_array_equal(lock, intact)

    def test_bad_lock_inputs_fail_before_the_gust_is_applied(self):
        rest = np.zeros((6, 3, 3))
        rest[:, :, 0] = [-.007, 0., .007]
        rest[:, :, 2] = np.linspace(1.6, 1., len(rest))[:, None]
        collapsed = rest.copy()
        collapsed[-2] = collapsed[-1]
        for source, tip, wind in ((collapsed, .2, 0.), (rest, 0., 0.), (rest, .1, np.nan)):
            moved = source.copy()
            with self.assertRaises(ValueError):
                hair_frames.comb_lengths(source, moved, np.ones(len(rest)), tip_width=tip, gust=wind)
            np.testing.assert_array_equal(moved, source)

    def test_turning_an_edge_through_the_tip_keeps_the_sculpted_centreline(self):
        lock = np.zeros((5, 3, 3))
        lock[:, :, 0] = [-.002, 0., .002]
        lock[:, :, 2] = np.linspace(.2, 0., 5)[:, None]
        lock[-1, 0, 2] = .061
        centres = lock[:, 1].copy()
        hair_frames.untwist(lock)
        np.testing.assert_array_equal(lock[:, 1], centres)
        self.assertTrue((np.diff(lock[:, :, 2], axis=0) < 0).all())


class HangingHairTests(unittest.TestCase):
    @staticmethod
    def strand(samples):
        t = np.linspace(0., 1., samples) ** 1.23
        return np.column_stack((-.04 - .05 * t, .086 + .01 * np.sin(4 * t), 1.635 - .68 * t))

    def test_free_locks_retain_their_cut_through_the_wave(self):
        for count in (14, 24, 39):
            path = self.strand(count)
            bent = hair_frames.shoulder_sweep(path)
            source = path.copy()
            widths = np.linalg.norm(np.diff(path, axis=0), axis=1)
            for force in (-1., .4, 1.):
                main, loose = [hair_frames.hanging_guide(path, bent, force, stray=free) for free in (False, True)]
                for turn in (main, loose):
                    np.testing.assert_allclose(np.linalg.norm(np.diff(turn, axis=0), axis=1), widths, atol=1.e-12)
                    np.testing.assert_allclose(turn[path[:, 2] > 1.55], path[path[:, 2] > 1.55], atol=1.e-12)
                    self.assertGreater(turn[-1, 1], path[-1, 1])
                self.assertLess(main[-1, 0], -.29)
                self.assertGreater(np.linalg.norm(loose[-1] - main[-1]), .035)
            np.testing.assert_array_equal(path, source)

    def test_cross_sections_keep_their_width_on_the_bias(self):
        path = self.strand(26)
        cross = np.array([.00042, -.00018, .00023])
        for columns in (2, 3):
            edges = path[:, None] + cross * np.linspace(-1., 1., columns)[None, :, None]
            before = edges.copy()
            hair_frames.waist_cut(edges.reshape(-1, 3), columns)
            np.testing.assert_array_equal(edges[:4], before[:4])
            np.testing.assert_allclose(np.diff(edges, axis=1), np.diff(before, axis=1), atol=1.e-12)
            self.assertGreater(path[-1, 2] - edges[-1, 0, 2], .08)

    def test_invalid_guide_rejected_before_transport(self):
        strand = self.strand(30)
        for broken in (strand[:1], strand * 0., strand * np.nan):
            with self.assertRaisesRegex(ValueError, "hanging"):
                hair_frames.hanging_guide(broken, broken, 0.)
        with self.assertRaisesRegex(ValueError, "cross section"):
            hair_frames.waist_cut(strand[:29], 2)
        with self.assertRaisesRegex(ValueError, "hair lining"):
            hair_frames.gather_lining(strand, 7)


class WindingTests(unittest.TestCase):
    def test_tipped_coil_opens_both_poles_and_never_crosses_the_seam(self):
        rings, sections = 47, 64
        cross, turn = winding.directions(rings, sections)
        self.assertEqual(cross.shape, (rings + 1, sections + 1))
        self.assertEqual(np.count_nonzero(cross[:, :-1] < 1.e-8), 1)
        self.assertEqual(np.count_nonzero(cross[:, :-1] > 2. * np.pi - 1.e-8), 1)
        np.testing.assert_allclose(winding.relief(cross[:, 0], turn[:, 0]),
                                   winding.relief(cross[:, -1], turn[:, -1]), atol=1.e-9)
        # Include both ways of splitting a quad. The engine and USD are
        # free to choose different diagonals on the rotated UV grid.
        triangles = []
        for i in range(rings):
            for j in range(sections):
                row = [i, i + 1, i + 1, i]
                column = [j, j, j + 1, j + 1]
                if i in (0, rings - 1):
                    pole = 3 if i == 0 else 2
                    row.pop(pole)
                    column.pop(pole)
                uv = winding.chart(cross[row, column], turn[row, column], front=j < sections // 2)
                if len(uv) == 4:
                    triangles.extend(uv[[[0, 1, 2], [0, 2, 3], [1, 2, 3], [1, 3, 0]]])
                else:
                    triangles.append(uv)
        check_coil(np.array(triangles, dtype=np.float32))
        with self.assertRaisesRegex(ValueError, "seam"):
            check_coil(np.array([[[.9, .98], [.94, .21], [.97, .26]]]))
        with self.assertRaisesRegex(ValueError, "Folded"):
            check_coil(np.array([triangles[0], triangles[1][::-1]]))
        with self.assertRaisesRegex(ValueError, "meridians"):
            winding.directions(47, 63)

    def test_comb_runs_in_order_and_closes_at_the_poles_and_seam(self):
        u = np.linspace(0., np.pi * 2, 513)
        v = np.linspace(-np.pi, np.pi, 129)[:, None]
        comb = winding.wrap(u, v)
        self.assertTrue(np.all(np.diff(comb, axis=1) > 0.))
        surface = winding.relief(u, v)
        self.assertLess(surface[0, 0], -.002)
        self.assertGreater(np.ptp(surface[:, 100]), .001)
        for field in (surface, *winding.dye(u, v)):
            self.assertTrue(np.isfinite(field).all())
            np.testing.assert_allclose(field[0], field[-1], rtol=0., atol=1.e-11)
            self.assertLess(np.ptp(field[:, [0, -1]], axis=0).max(), 1.e-12)

    def test_polish_follows_fibres_across_the_same_turns_as_the_sculpt(self):
        u = np.linspace(.5, 5.8, 1024)
        v = np.linspace(-np.pi, np.pi, 63)[:, None]
        colour, relief, roughness = winding.dye(u, v)
        self.assertTrue(np.all((colour > 0.) & (colour < 1.)))
        self.assertTrue(np.all((roughness > 0.) & (roughness < 1.)))
        grain = np.diff(colour[..., 1], axis=1)
        self.assertGreater(grain.std(), .0004)
        self.assertGreater(np.corrcoef(grain.ravel(), np.diff(relief, axis=1).ravel())[0, 1], .74)
        self.assertLess(np.corrcoef(grain.ravel(), np.diff(roughness, axis=1).ravel())[0, 1], -.61)


class SectionLightingTests(unittest.TestCase):
    def test_end_weights_follow_each_guide_despite_reordered_slots(self):
        bounds = np.array([0, 9, 21])
        joint = np.tile([6, 7, 0], (21, 1))
        weight = np.tile([.45, .55, 0.], (21, 1))
        weight[-3:] = [.14, .86, 0.]
        joint[-1] = [7, 5, 6]
        weight[-1] = [.86, 0., .14]
        check_tip_weights(bounds, joint, weight, "test")
        for vertex in (3, 8, 17, 18):
            moved = weight.copy()
            moved[vertex] += [.04, -.04, 0.]
            with self.assertRaisesRegex(ValueError, "Transverse weight drift"):
                check_tip_weights(bounds, joint, moved, "test")

    def test_projected_normals_face_all_neighbours_at_an_unbalanced_corner(self):
        # Four coplanar faces and a single tilted one. A plain mean points behind the fifth.
        points = [[0., 0., 0.]]
        triangles = []
        for theta in np.deg2rad([0., 0., 0., 0., 138.]):
            start = len(points)
            points.extend(([1., 0., 0.], [0., np.cos(theta), np.sin(theta)]))
            triangles.append([0, start, start + 1])
        xyz, faces = np.array(points), np.array(triangles)
        n = hair_frames.fit_normals(xyz, faces)
        np.testing.assert_allclose(np.linalg.norm(n, axis=1), 1.)
        check_hair_faces(xyz[faces], n[faces], "tilted")
        # Preserve a valid source normal exactly, even when it differs from the geometric mean.
        source = n.copy()
        source[1] = [.6, 0., .8]
        np.testing.assert_allclose(hair_frames.fit_normals(xyz, faces, source), source)

    def test_a_reversed_face_cannot_be_hidden_by_new_normals(self):
        points = np.eye(3)
        with self.assertRaises(ValueError):
            hair_frames.fit_normals(points, np.array([[0, 1, 2], [0, 2, 1]]))

    def test_split_normals_follow_the_correct_usd_face_corners(self):
        actual = hair_triangles(np.array([4, 3, 4]))
        np.testing.assert_array_equal(actual, [[0, 1, 2], [4, 5, 6], [7, 8, 9], [0, 2, 3], [7, 9, 10]])
        for counts in ([], [2], [3, 5]):
            with self.assertRaisesRegex(ValueError, "polygon"):
                hair_triangles(np.array(counts))
