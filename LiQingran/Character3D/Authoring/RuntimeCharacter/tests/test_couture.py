"""Construction tests for the cut edges. Blender verifies contacts on the moving actor."""

import unittest
from types import SimpleNamespace

import numpy as np
from wanqing import damask, folds, grain, neckline, side_ribbon, tassels, waist
from wanqing.loom import (
    gauze,
    pleated_edge,
    press_lines,
    ribbon,
    ripples,
    turned_edge,
    wrapped_satin,
)


class CollarTests(unittest.TestCase):
    def test_facing_ends_just_below_the_turn_at_the_throat(self):
        line = neckline.facing_line(np.array([-.057, 0., .057]))
        crown = line[1] + .001 * max(height for height, _ in neckline.SECTION)
        # Lowest measured point of the standing shirt. Let the piping
        # clear the facing without a wide strip of exposed lining.
        gap = 1.33461 - crown
        self.assertGreater(gap, .0012)
        self.assertLess(gap, .004)
        self.assertGreater(line[1], line[0])
        self.assertAlmostEqual(line[0], line[2])

    def test_only_the_two_return_courses_may_enter_the_shirt(self):
        columns = neckline.COLUMNS - 1
        base = 71
        faces = base + columns * (len(neckline.SECTION) - 1)
        joined = {(1, i + j) for i in (base, faces - columns) for j in range(columns)}
        neckline.check_facing(faces, joined)
        for wrong in (joined - {(1, base)}, joined | {(3, base + columns)}, joined | {(base, faces - 1)},
                      joined | {(0, 14)}, joined | {(0, faces)}):
            with self.assertRaises(ValueError):
                neckline.check_facing(faces, wrong)

    def test_front_of_shirt_keeps_its_weft_level_and_back_seam_is_local(self):
        angle = np.array([-.01, -.01, .01, .01, 3.13, 3.13, -3.13, -3.13])
        z = np.tile([-.184, -.211, -.211, -.184], 2)
        points = np.column_stack((.119 * np.sin(angle), -.119 * np.cos(angle) - .021, z))
        uv = neckline.grain(points, np.arange(8))
        np.testing.assert_array_equal(uv[[0, 3, 4, 7], 1], uv[0, 1])
        self.assertTrue(np.all(np.ptp(uv.reshape(-1, 4, 2), axis=1)[:, 0] < .02))


class WeaveTests(unittest.TestCase):
    def test_courses_close_at_each_seam_even_when_the_rings_are_different_sizes(self):
        phase = np.linspace(0., 2 * np.pi, 16, endpoint=False)
        height = np.array([0., .01, .04, .05, .03, .01])[:, None]
        radius = 1 + .4 * np.cos(phase + 19 * height)
        points = np.stack((radius * np.cos(phase), radius * np.sin(phase), np.broadcast_to(height, radius.shape)), axis=2)
        ids = np.arange(radius.size).reshape(radius.shape)
        down = np.roll(ids, -1, axis=0)
        faces = np.stack((ids, down, np.roll(down, -1, 1), np.roll(ids, -1, 1)), axis=2)
        uv = grain.courses(points.reshape(-1, 3), faces.ravel(), 16, 6, loop=True)
        quads = uv.reshape(*radius.shape, 4, 2)
        np.testing.assert_allclose(quads[:, -1, 3, 0], 6.)
        np.testing.assert_array_equal(quads[-1, :, 1, 0], quads[0, :, 0, 0])
        self.assertTrue(np.all(quads[:, :, 1, 1] > quads[:, :, 0, 1]))
        self.assertTrue(np.all(quads[:, :, 0, 1] == quads[:, :, 3, 1]))
        triangles = quads[:, :, [[0, 1, 2], [2, 3, 0]]].reshape(-1, 3, 2)
        grain.check_winding(triangles, "cloth")
        grain.check_winding(triangles[:, ::-1], "mirror")
        triangles[1] = triangles[1, ::-1]
        with self.assertRaisesRegex(ValueError, "Folded"):
            grain.check_winding(triangles, "patch")

    def test_missing_yarns_and_nonlocal_indices_fail_at_the_pattern(self):
        ring = np.asarray([[1., 0., 0.], [0., -1., 0.], [-1., 0., 0.], [0., 1., 0.]])
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            grain.courses(np.vstack((ring, ring)), np.array([0, 4, 5, 1]), 4, 2)
        points = np.vstack((ring, ring + (0., 0., .2)))
        with self.assertRaisesRegex(ValueError, "Non-adjacent"):
            grain.courses(points, np.array([0, 4, 6, 2]), 4, 2)
        with self.assertRaisesRegex(ValueError, "Invalid"):
            grain.courses(points, np.array([0, 4, -1, 2]), 4, 2)


class SilkTests(unittest.TestCase):
    def test_side_end_is_pinned_and_turns_out_over_the_pleats(self):
        angle = np.linspace(-np.pi, np.pi, 192, endpoint=False)
        belt = np.column_stack((.121 * np.sin(angle), -.03 - .121 * np.cos(angle), np.zeros_like(angle)))
        seam = belt[side_ribbon.mounting(belt, 7)]
        height = np.linspace(.05, -.76, 42)
        radius = .096 + .149 * np.maximum(-height, 0.)
        skirt = np.stack((radius[:, None] * np.sin(angle), -.03 - radius[:, None] * np.cos(angle),
                          np.broadcast_to(height[:, None], (len(height), len(angle)))), axis=-1)
        silk = side_ribbon.drape(seam, skirt, side_ribbon.PANELS + 1)
        np.testing.assert_allclose(np.linalg.norm(silk[0] - seam, axis=1), side_ribbon.HEM_CLEARANCE)
        support = np.interp(silk[:, :, 2], height[::-1], radius[::-1])
        clearance = np.linalg.norm(silk[:, :, :2] + [0., .03], axis=-1) - support
        self.assertGreater(clearance.min(), 0.)
        self.assertTrue(np.all(np.diff(silk[:, :, 2], axis=0) < 0.))
        self.assertGreater(np.ptp(silk[-1, :, 2]), .01)
        folds.check_panels(silk, "silk end", closed=False)
        with self.assertRaisesRegex(ValueError, "skirt"):
            side_ribbon.drape(seam, skirt[::-1], 60)
        with self.assertRaisesRegex(ValueError, "belt"):
            side_ribbon.mounting(belt * .5, 7)

    def test_cut_preserves_the_three_front_tips_and_total_panel_count(self):
        rows = side_ribbon.retain_rows(96, 3, side_ribbon.PANELS)
        np.testing.assert_array_equal(rows[:24], np.arange(24))
        self.assertTrue(np.all(np.diff(rows) > 0))
        self.assertEqual(rows[-1], 95)
        self.assertEqual(3 * (len(rows) - 1) + side_ribbon.PANELS, 3 * 95)
        with self.assertRaisesRegex(ValueError, "samples"):
            side_ribbon.retain_rows(96, 3, 59)

    def test_gauze_fades_below_the_knee_and_closes_at_both_edges(self):
        for size in (128, 512):
            coverage = gauze(size)
            self.assertEqual(coverage.shape, (size, size))
            self.assertGreater(coverage.min(), .70)
            self.assertLessEqual(coverage.max(), 1.)
            self.assertGreater(coverage[0].min(), .98)
            np.testing.assert_array_equal(coverage[size * 3 // 5:], 1.)
            # Across the loose outer hem each thread has a distinct opacity.
            opening = coverage[size // 10]
            self.assertGreater(np.ptp(opening), .065)
            self.assertLess(opening.mean(), .86)
            self.assertTrue(np.all(opening < .94))

    def test_lifted_hem_keeps_the_front_low_and_the_two_skirts_in_order(self):
        x = np.linspace(-.396, .33, 71)
        base = np.column_stack((x, -.211 * np.ones_like(x), -1.435 * np.ones_like(x)))
        lower = base.copy()
        upper = base.copy()
        upper[:, 2] += .014
        waist.sweep(lower)
        waist.sweep(upper)
        self.assertLess(lower[0, 0] - base[0, 0], -.104)
        self.assertGreater(lower[0, 2] - base[0, 2], .113)
        self.assertLess(abs(lower[-1, 2] - base[-1, 2]), .043)
        self.assertTrue(np.all(upper[:, 2] > lower[:, 2]))
        self.assertTrue(np.all(np.diff(lower[:, 0]) > 0.))
        # A sleeve seam and the sewn-in tails at the waist are pinned.
        top = base.copy()
        top[:, 2] = -.396
        fixed = top.copy()
        waist.sweep(top)
        np.testing.assert_array_equal(top, fixed)

    def test_gathers_keep_the_hip_and_clasp_clear_and_the_skirt_layers_in_order(self):
        angle, z = np.meshgrid(np.linspace(-np.pi, np.pi, 513), np.linspace(-1.48, -.41, 96))
        radii = np.array((.182, .188))[:, None, None]
        panels = np.stack(np.broadcast_arrays(radii * np.sin(angle), -.017 - radii * np.cos(angle), z), axis=-1)
        original = panels.copy()
        waist.release(panels.reshape(-1, 3))
        x, y, height = np.moveaxis(panels, -1, 0)
        radius = np.hypot(x, y + .017)
        azimuth = np.unwrap(np.arctan2(x, -.017 - y), axis=-1)
        # Let the pleats move past the centre front but never reverse a
        # strip, narrow the gap between panels, or crowd the lifted knee.
        self.assertGreater(np.diff(azimuth, axis=-1).min(), 0.)
        np.testing.assert_allclose(azimuth[0], azimuth[1], atol=1.e-12)
        np.testing.assert_allclose(radius[1] - radius[0], .006, atol=1.e-12)
        self.assertGreaterEqual((radius - radii).min(), -1.e-12)
        self.assertGreater((radius - radii).max(), .012)
        np.testing.assert_allclose(panels[:, :, 0], panels[:, :, -1], atol=1.e-12)
        np.testing.assert_array_equal(height, original[..., 2])
        hem = (z < -1.444) | (z > -.443)
        hip = (np.abs(np.sin(angle)) > .969) & (z > -.704)
        clasp = (np.abs(angle - .35) < .137) & (z > -.587)
        fixed = hem | hip | clasp
        np.testing.assert_array_equal(panels[:, fixed], original[:, fixed])

    def test_travelling_folds_move_opposite_arms_symmetrically_and_leave_the_turns_fixed(self):
        around = np.arange(64) * (np.pi / 32.)
        z = np.linspace(-.22, -.78, 56)[:, None]
        ring = np.stack(np.broadcast_arrays(.236 + .075 * np.cos(around), .095 * np.sin(around), z), axis=-1)
        direction = np.array([-1., 1., 1.])
        left = ring.copy()
        right = ring * direction
        for panel in (left, right):
            folds.pull_seams(panel)
            folds.check_panels(panel, "travelling folds")
        np.testing.assert_allclose(left * direction, right, atol=1.e-12)
        np.testing.assert_array_equal(left[:6], ring[:6])
        np.testing.assert_array_equal(left[-1], ring[-1])
        np.testing.assert_array_equal(left[:, :8], ring[:, :8])
        self.assertGreater(np.linalg.norm(left - ring, axis=2).max(), .01)
        with self.assertRaisesRegex(ValueError, "Pinched"):
            folds.pull_seams(np.zeros_like(ring))

    def test_hanging_sleeves_open_symmetrically_without_pulling_the_armhole(self):
        turn = np.linspace(0., 2 * np.pi, 64, endpoint=False)
        drop = np.linspace(0., 1., 56)[:, None]
        x = .215 + .071 * drop + .058 * np.cos(turn)
        y = -.029 - .082 * drop + .091 * np.sin(turn)
        z = -.213 - .46 * drop + .051 * np.cos(turn)
        pattern = np.stack((x, y, z), axis=-1)
        mirror = np.array((-1., 1., 1.))
        left, right = pattern.copy(), pattern * mirror
        for panel in (left, right):
            folds.open_bell(panel, 25)
            folds.check_panels(panel[25:], "cuff")
        np.testing.assert_array_equal(left[:25], pattern[:25])
        np.testing.assert_allclose(right, left * mirror, atol=1.e-12)
        self.assertGreater(np.ptp(left[-1, :, 0]), 1.3 * np.ptp(pattern[-1, :, 0]))
        with self.assertRaisesRegex(ValueError, "fitted sleeve"):
            folds.open_bell(pattern[:30], 25)

    def test_returning_ribbons_stay_tied_and_taper_to_different_lengths(self):
        silk = np.zeros((3, 96, 7, 3))
        silk[:, :, :, 0] = np.linspace(-.075, -.04, 7)
        silk[:, :, :, 1] = -.146
        silk[:, :, :, 2] = np.linspace(-.41, -1.07, 96)[:, None]
        pattern = silk.copy()
        waist.loose_ends(silk)
        np.testing.assert_array_equal(silk[:, :14], pattern[:, :14])
        np.testing.assert_array_equal(silk[-1], pattern[-1])
        self.assertTrue((np.diff(silk[:, :, :, 2], axis=1) < 0).all())
        self.assertTrue((np.diff(silk[:, -1, :, 2], axis=0) < -.02).all())
        with self.assertRaisesRegex(ValueError, "three lengths"):
            waist.loose_ends(silk[1:])

    def test_hip_pleats_do_not_stretch_or_reverse_the_front_ribbons(self):
        width = .025
        silk = np.zeros((3, 76, 7, 3))
        u = np.linspace(-.5, .5, silk.shape[2])
        fall = np.linspace(0., .62, silk.shape[1])[:, None]
        # A double-width ridge on the skirt under three bias-cut strips.
        silk[:, :, :, 0] = -.053 + width * u * (1. + np.sin(5. * fall))
        silk[:, :, :, 1] = -.133 - .12 * fall
        silk[:, :, :, 2] = -.41 - fall + np.array([.015, .006, -.013])[:, None, None] * u
        original = silk.copy()
        waist.drape_front(silk, width)
        np.testing.assert_allclose(silk[:, :2], original[:, :2], atol=1.e-12)
        for strip in silk:
            folds.check_panels(strip, "ribbon", closed=False)

        # Measure in the plane perpendicular to the length. The edges
        # of a diagonal cut must retain their different heights.
        path = silk.mean(axis=2)
        tangent = np.gradient(path, axis=1)
        tangent /= np.linalg.norm(tangent, axis=2, keepdims=True)
        edge = silk[:, :, -1] - silk[:, :, 0]
        across = np.linalg.norm(np.cross(tangent, edge), axis=2)
        np.testing.assert_allclose(across[:, 14:], width, atol=1.e-10)
        along = (edge * tangent).sum(axis=2)
        cut = original[:, :, 0, 2] - original[:, :, -1, 2]
        np.testing.assert_allclose(along[:, 14:], cut[:, 14:], atol=1.e-10)
        with self.assertRaisesRegex(ValueError, "width"):
            waist.drape_front(original, 0.)
        with self.assertRaisesRegex(ValueError, "collapsed"):
            waist.drape_front(original[:, ::-1], width)

    def test_brocade_troughs_follow_the_raise_and_leave_the_seams_clear(self):
        small, shade = damask.creases(256)
        wide, _ = damask.creases(768)
        self.assertLess(small.min(), -.4)
        self.assertGreater(small.max(), 1.)
        self.assertGreater(shade.max(), .7)
        self.assertTrue(np.all((shade >= 0) & (shade <= 1)))
        self.assertLess(shade[small > .15].mean(), shade[small < -.35].mean())
        np.testing.assert_allclose(wide[1::3, 1::3], 3 * small, rtol=0., atol=.0003)
        np.testing.assert_array_equal(small[[0, 1, 126, 127, 128, 129, 254, 255]], 0.)
        np.testing.assert_array_equal(small[:, [0, 1, 254, 255]], 0.)
        with self.assertRaises(ValueError):
            damask.creases(257)

    def test_sleeve_edging_uses_metres_and_never_mirrors_the_fold(self):
        grid = np.zeros((8, 5, 3))
        grid[:, :, 2] = np.arange(8)[:, None] * .079
        grid[:, :, 0] = [-.018, -.012, -.004, .007, .015]
        sample = damask.selvedge(grid)
        np.testing.assert_allclose(np.diff(sample[:, :, 0], axis=0), .5)
        np.testing.assert_array_equal(np.ptp(sample[:, :, 0], axis=1), 0.)
        self.assertTrue(np.all(np.diff(sample[:, :, 1], axis=1) < 0.))
        np.testing.assert_allclose(sample[:, 0, 1], .986)
        np.testing.assert_allclose(sample[:, -1, 1], .744)
        grid[3, 2] = grid[3, 3]
        with self.assertRaisesRegex(ValueError, "Pinched"):
            damask.selvedge(grid)

    def test_river_cuffs_follow_each_opening_and_clear_the_seam(self):
        turns = np.linspace(0., 2 * np.pi, 200)[None]
        height = np.linspace(0., .5, 500, endpoint=False)[:, None]
        panel, edge, weave = damask.cuff(turns, height)
        for layer, other in zip((panel, edge, weave), damask.cuff(turns, height + .5), strict=True):
            np.testing.assert_allclose(layer, other, atol=1.e-9)
            np.testing.assert_allclose(layer[:, 0], layer[:, -1], atol=1.e-9)
            self.assertLess(layer[:370].max(), 1.e-10)
            self.assertLess(layer[485:].max(), 1.e-6)
        self.assertTrue(np.all(panel[410:455] == 1.))
        self.assertTrue(np.all(np.sum(edge > .5, axis=0) >= 4))
        self.assertGreater(np.ptp(weave[410:455]), .5)

    def test_crease_fields_repeat_in_both_directions(self):
        arc = np.linspace(0., 2 * np.pi, 123)
        raised, hollow = press_lines(arc[None], arc[:, None])
        for field in (raised, hollow):
            np.testing.assert_allclose(field[0], field[-1], atol=1.e-6)
            np.testing.assert_allclose(field[:, 0], field[:, -1], atol=1.e-6)
            self.assertGreater(field.std(), .1)
        self.assertGreater((raised - hollow).std(), .1)

    def test_bias_ripples_have_distinct_crests_and_troughs_across_the_cut(self):
        u = np.linspace(0., 2 * np.pi, 156)[None, :]
        v = np.linspace(0., 2 * np.pi, 232)[:, None]
        raised, pressed = ripples(u, v)
        for field in (raised, pressed):
            self.assertEqual(field.shape, (232, 156))
            self.assertGreaterEqual(field.min(), 0.)
            np.testing.assert_allclose(field[0], field[-1], atol=1.e-6)
            np.testing.assert_allclose(field[:, 0], field[:, -1], atol=1.e-6)
        self.assertGreater(np.std(raised - pressed), .22)

    def test_the_silk_binding_turns_before_the_stitches_and_clears_the_centre(self):
        along = np.linspace(0., 2. * np.pi, 507)[None, :]
        across = np.array([.030, .066, .5, .934, .970])[:, None] * 2. * np.pi
        roll, seam = turned_edge(along, across)
        for field in (roll, seam):
            np.testing.assert_allclose(field[:, 0], field[:, -1], atol=1.e-10)
            self.assertLess(field[2].max(), 1.e-10)
        for edge, stitch in ((0, 1), (-1, -2)):
            self.assertGreater(roll[edge].min(), .7)
            self.assertLess(roll[stitch].max(), .03)
            self.assertGreater(seam[stitch].min(), .3)
            self.assertGreater(np.ptp(seam[stitch]), .5)
            self.assertLess(seam[edge].max(), .001)

    def test_satin_fold_and_ribbon_return_meet_at_their_repeat_boundaries(self):
        u = np.linspace(0., 2 * np.pi, 137)[None, :]
        v = np.linspace(0., 2 * np.pi, 131)[:, None]
        for field in (*wrapped_satin(u, v), *pleated_edge(u, v)):
            self.assertGreater(field.std(), .1)
            self.assertGreaterEqual(field.min(), 0.)
            self.assertLessEqual(field.max(), 1.)
            np.testing.assert_allclose(field[[0, -1]], np.repeat(field[:1], 2, axis=0), atol=1.e-10)
            np.testing.assert_allclose(field[:, 0], field[:, -1], atol=1.e-10)
        for fold in pleated_edge(u, v):
            np.testing.assert_allclose(fold[[0, -1]], 0., atol=1.e-10)

    def test_sash_and_pleats_preserve_the_order_of_the_layers(self):
        z = np.linspace(-.72, -.188, 200)
        front = np.column_stack((np.full_like(z, .065), np.full_like(z, -.14), z))
        back = front * [-1., 1., 1.]
        ends = front.copy()
        for panel in (front, back):
            waist.pleat(panel)
            waist.fit_sash(panel)
        np.testing.assert_allclose(front[:, 0], -back[:, 0])
        np.testing.assert_array_equal(front[[0, -1]], ends[[0, -1]])
        np.testing.assert_array_equal(front[:, 2], z)
        self.assertTrue(np.all(front[:, 1] <= ends[:, 1]))
        self.assertGreater(np.ptp(front[:, 0]), .009)
        self.assertGreater(np.ptp(front[:, 1]), .002)

    def test_bias_folds_leave_the_collar_and_the_turned_armhole_in_place(self):
        height = np.linspace(-.208, -.182, 33)
        # Full facing width plus the turned lapel. Outer rows follow
        # the existing 1.22 mm clearance of the moving sleeve cap.
        for x in (-.13, -.071, .071, .13):
            edge = np.column_stack((np.full_like(height, x), np.full_like(height, -.072), height))
            original = edge.copy()
            waist.pleat(edge)
            np.testing.assert_array_equal(edge, original)
        free = np.column_stack((np.full_like(height, -.096), np.full_like(height, -.086), height))
        before = free.copy()
        waist.pleat(free)
        np.testing.assert_array_equal(free[:, (0, 2)], before[:, (0, 2)])
        self.assertGreater(np.max(before[:, 1] - free[:, 1]), .001)
        self.assertTrue((free[:, 1] <= before[:, 1]).all())

    def test_bias_folds_end_above_the_sash_and_before_the_underarm(self):
        # In pattern metres, the surface turns back towards the seam
        # near 130 mm, and the supporting band begins at -337 mm.
        x, z = np.meshgrid(np.linspace(-.151, .151, 75), np.linspace(-.353, -.193, 67))
        cloth = np.column_stack((x.ravel(), np.full(x.size, -.13), z.ravel()))
        prior = cloth.copy()
        waist.tuck(cloth)
        fixed = (np.abs(cloth[:, 0]) >= .133) | (cloth[:, 2] >= -.21) | (cloth[:, 2] <= -.334)
        np.testing.assert_array_equal(cloth[fixed], prior[fixed])
        np.testing.assert_array_equal(cloth[:, (0, 2)], prior[:, (0, 2)])
        travel = prior[:, 1] - cloth[:, 1]
        self.assertTrue(np.all(travel >= 0))
        self.assertLess(travel.max(), .015)
        for side in (-1., 1.):
            self.assertGreater(travel[cloth[:, 0] * side > .051].max(), .004)

    def test_folded_ribbon_keeps_the_open_and_the_pressed_returns_distinct(self):
        turns = np.arange(64) * 2. * np.pi / 64
        row = np.linspace(-1., 1., 7)[:, None]

        def strip(x, y, z):
            return np.stack(np.broadcast_arrays(x, y, z), axis=-1)

        knot = strip(row * .012, .009 * np.sin(turns), .010 * np.cos(turns))
        loop = strip(.029 * (1. - np.cos(turns)), -.013 * np.sin(turns), .0125 * row)
        pattern = np.stack((knot, loop * [-1., 1., 1.], loop))
        size = (.01, .009, .024)

        def tie(points):
            result = points.copy()
            waist.draw_loops(result, size, (-1, 1))
            return result

        tied = tie(pattern)
        # The two faces of the left return open at mid-span. The
        # opposite loop lies flatter, with a closed crease at its end.
        gap = np.linalg.norm(tied[1:, 3, 16] - tied[1:, 3, 48], axis=1)
        self.assertGreater(gap[0], 2.6 * gap[1])
        self.assertGreater(gap[1], .004)
        self.assertTrue(np.all(tied[1:, 3, 32, 2] < -.014))
        # The free faces run smoothly between the two tight folds.
        # Check all courses including the inside selvedge at the gather.
        for piece in tied:
            folds.check_panels(piece, "sash")
        steps = tied[1:] - np.roll(tied[1:], 1, axis=2)
        steps /= np.linalg.norm(steps, axis=3, keepdims=True)
        turning = (steps * np.roll(steps, -1, axis=2)).sum(axis=3)
        faces = np.r_[7:26, 38:57]
        self.assertGreater(turning[:, :, faces].min(), np.cos(np.radians(27.)))
        # Turn the sash in horizontal space, preserving winding and handedness.
        turn = np.array([[0., 1., 0.], [-1., 0., 0.], [0., 0., 1.]])
        origin = np.array([-.15, .06, -.409])
        np.testing.assert_allclose(tie(pattern @ turn + origin), tied @ turn + origin, atol=1.e-12)
        collapsed = pattern.copy()
        collapsed[2, :, :, 0] = 0
        with self.assertRaisesRegex(ValueError, "shorter"):
            tie(collapsed)
        with self.assertRaisesRegex(ValueError, "dimensions"):
            tie(pattern * np.nan)

    def test_bias_moves_all_three_tied_ends_together_but_leaves_the_skirt_free(self):
        top = np.array([-.050, -.136, -.4096])
        cords = np.broadcast_to(top, (3, 2, 3)).copy()
        cords[:, 1, 2] -= [.34, .43, .52]
        original = cords.copy()
        waist.bias_knot(cords.reshape(-1, 3))
        np.testing.assert_array_equal(cords[:, 1], original[:, 1])
        np.testing.assert_array_equal(cords[:, 0], np.tile(cords[0, 0], (3, 1)))
        self.assertLess(cords[0, 0, 0], top[0] - .014)
        self.assertEqual(cords[0, 0, 2], top[2])

    def test_selvedges_follow_each_ribbon_and_close_at_the_waist(self):
        u = np.linspace(0., 2 * np.pi, 71)
        v = np.linspace(0., 2 * np.pi, 101)
        thread, fold, twist = ribbon(u[None, :], v[:, None])
        for field in (thread, fold, twist):
            np.testing.assert_allclose(field[:, 0], field[:, -1], atol=1.e-10)
        self.assertGreater(thread[:10].mean(), .1)
        self.assertGreater(thread[-10:].mean(), .1)
        self.assertLess(thread[20:80].max(), 1.e-10)
        pattern = SimpleNamespace(DRAWN=SimpleNamespace(band_columns=4), BOW_ACROSS=2, LOOP_GRID=4, TAIL_ACROSS=2)
        strip = SimpleNamespace(name="bow", uv=np.column_stack(([0., 0., .6, .8, 1.2, 1.5], np.zeros(6))),
                                corners=np.array([0, 4, 5, 1, 4, 0]), points=np.zeros((8, 3)))
        uv = waist.ribbon_uv(strip, pattern)
        np.testing.assert_array_equal(uv[:, 1], [0, 1, 1, 0, 1, 0])
        np.testing.assert_array_equal(uv[[0, 1, 4, 5], 0], [0, 0, 1, 1])
        strip.uv[:, 0] = 0.
        with self.assertRaises(ValueError):
            waist.ribbon_uv(strip, pattern)

    def test_tapered_loops_leave_opposite_ends_of_the_keeper(self):
        turn = np.linspace(0., 2 * np.pi, 32, endpoint=False)[None, :]
        w = np.linspace(-1., 1., 7)[:, None]

        def grid(x, y, z):
            return np.stack(np.broadcast_arrays(x, y, z), axis=-1)

        knot = grid(w * .012, .009 * np.sin(turn), .01 * np.cos(turn))
        right = grid(.03 * (1 - np.cos(turn)) - .002, -.014 * np.sin(turn), .011 * w)
        points = np.stack((knot, right * [-1, 1, 1], right))
        waist.draw_loops(points, (.01, .009, .024), (-1, 1))
        self.assertTrue((points[1, :, :, 0] < 0).all())
        self.assertTrue((points[2, :, :, 0] > 0).all())
        for loop in points[1:]:
            inner = loop[np.abs(loop[:, :, 0]) <= .012]
            self.assertGreater(len(inner), 8)
            self.assertLess(np.max(np.hypot((inner[:, 1] + .0011) / .009, inner[:, 2] / .010)), .8)
        with self.assertRaises(ValueError):
            waist.draw_loops(points, (.01, .009, .024), (1, 1))

    def test_earring_drop_flares_below_the_hoop_and_keeps_the_silk_attached(self):
        frame = np.asarray([[0., 0., 0.], [-.006, 0., -.011], [.006, 0., -.016], [0., 0., -.033]])
        axis = tassels.hook(frame)
        fitted = tassels.drop(frame, axis)
        np.testing.assert_array_equal(fitted[0], frame[0])
        self.assertGreater(fitted[2, 0], abs(fitted[1, 0]))
        silk = np.array([[0., 0., -.033], [.0025, .0001, -.058]])
        ends = tassels.drop(silk, axis)
        np.testing.assert_array_equal(ends[0], fitted[-1])
        self.assertGreater(ends[1, 0], silk[1, 0])
        self.assertLess(ends[1, 2], silk[1, 2])
        offset = np.array([.09, .07, .102])
        np.testing.assert_allclose(tassels.drop(frame + offset, tassels.hook(frame + offset)), fitted + offset)
        with self.assertRaisesRegex(ValueError, "medallion"):
            tassels.hook(frame * 1000)

    def test_wind_moves_the_loose_threads_without_stretching_their_centres_or_edges(self):
        centres = np.zeros((8, tassels.SECTIONS, 3))
        centres[:, :, 2] = np.linspace(-.015, -.061, tassels.SECTIONS)
        centres[:, :, 1] = np.linspace(-.001, .001, 8)[:, None]
        ribbons = centres[:, :, None] + np.array([[.0002, .0, .0], [-.0002, .0, .0]])
        bent = tassels.stream(ribbons, np.zeros(3), 0.)
        np.testing.assert_array_equal(bent[:, 0], ribbons[:, 0])
        self.assertLess(bent[:, -1, :, 0].max(), -.012)

        def lengths(points):
            return np.linalg.norm(np.diff(points, axis=1), axis=-1)

        np.testing.assert_allclose(lengths(bent.mean(axis=2)), lengths(centres), atol=1.e-10)
        np.testing.assert_allclose(np.linalg.norm(np.diff(bent, axis=2), axis=-1), .0004)
        with self.assertRaisesRegex(ValueError, "turns back"):
            tassels.stream(ribbons[:, ::-1], np.zeros(3), 0.)

    def test_hairpin_suspension_changes_scroll_without_moving_the_shaft(self):
        # The post, bead and cap must turn as a unit around the lower link.
        bounds = np.arange(0, 31, 3)
        raw = np.zeros((30, 3))
        raw[:6, 0] = [-.095, -.087, -.079, -.079, -.077, -.075]
        raw[6:12, 0] = -raw[:6, 0]
        raw[12:15, 0] = [-.077, 0., .077]
        raw[15:, 0] = .087
        raw[15:, 2] = np.repeat([0., -.003, -.005, -.008, -.016], 3)
        raw[15:21, 1] = np.tile([-.002, 0., .002], 2)
        raw[[16, 19], 0] -= .001
        raw[[17, 20], 0] += .001
        pin = tassels.pin_height(raw, "Hairpin", bounds)
        np.testing.assert_allclose(np.ptp(pin[15:18, 2]), 0.)
        # Carry the knobs, scrolls and both links out past the crown
        # without stretching the fine wire or moving the central eyelets.
        np.testing.assert_allclose(pin[:6, 0] - raw[:6, 0], -.015)
        np.testing.assert_allclose(pin[6:12, 0] - raw[6:12, 0], .015)
        np.testing.assert_allclose(pin[12:15, 0], [-.092, 0., .092])
        np.testing.assert_allclose(pin[:15, 2], .003 + tassels.PIN_SLOPE * pin[:15, 0])
        np.testing.assert_allclose(pin[15:, 0] - raw[15:, 0], .015)
        bead = tassels.pin_height(np.array([[.087, 0., -.012]]), "Hairpin_Bead")
        ends = np.zeros((2, tassels.SECTIONS, 2, 3))
        root = tassels.pin_height(np.array([[.087, 0., -.016]]), "Hairpin_Tassel")
        np.testing.assert_allclose(root[0], pin[-1])
        np.testing.assert_allclose(bead[0, :2], root[0, :2])
        ends[..., 0] = root[0, 0]
        ends[..., 2] = pin[-1, 2] - np.linspace(.001, .047, tassels.SECTIONS)[:, None]
        shifted, stone, silk = tassels.change_hook(pin, bounds, bead, ends)
        np.testing.assert_array_equal(shifted[:15], pin[:15])
        self.assertLess(stone[0, 0], -.087)
        self.assertLess(silk[:, -1, :, 0].max(), -.113)
        np.testing.assert_allclose(np.linalg.norm(shifted[21:] - stone, axis=1), np.linalg.norm(pin[21:] - bead, axis=1))
        with self.assertRaisesRegex(ValueError, "high scroll"):
            tassels.change_hook(shifted, bounds, stone, silk)
        with self.assertRaisesRegex(ValueError, "components"):
            tassels.pin_height(raw, "Hairpin", bounds[:-1])
        raw[12:15, 0] = 0.
        with self.assertRaisesRegex(ValueError, "shaft"):
            tassels.pin_height(raw, "Hairpin", bounds)

    def test_both_tassel_dyes_keep_the_same_subpixel_area(self):
        blue, first = tassels.profile(tassels.THREADS["Blue tassel"][1])
        grey, second = tassels.profile(tassels.THREADS["Silver tassel"][1])
        self.assertEqual(blue.shape, (64, 64, 3))
        self.assertGreater(np.mean(grey), np.mean(blue))
        self.assertGreater(np.std(blue[:, :, 2]), .01)
        np.testing.assert_array_equal(first, second)
        np.testing.assert_allclose(first, first[:, ::-1], atol=1.e-6)
        np.testing.assert_allclose(first.mean(axis=1), 1 - (np.arange(64) + .5) / 64, atol=3.e-7, rtol=0.)
        for invalid in ((0., -.1, .6), (np.nan, .2, .1), (.6, .3)):
            with self.assertRaises(ValueError):
                tassels.profile(invalid)

    def test_tassel_support_keeps_the_silver_cap_and_curve_order(self):
        t = np.linspace(0., 1., 16)
        arc = np.arange(260)[:, None] * 2.39
        radius = (.0006 + .0004 * np.sin(arc * 3.26)) * (1. + t)
        guides = np.stack(np.broadcast_arrays(radius * np.cos(arc), radius * np.sin(arc), -.025 * t), axis=-1)
        widths = np.full((260, 16), .00008)
        locks, size, transverse = tassels.arrange(guides, widths)
        self.assertTrue(np.all(np.diff(locks[:, :, 2], axis=1) < 0.))
        self.assertTrue(np.all(size[:, -1] < size[:, 2]))
        np.testing.assert_allclose(np.linalg.norm(transverse, axis=-1), 1.)
        for tip in locks[:, 0]:
            self.assertTrue(np.any(np.all(guides[:, 0] == tip, axis=1)))
        with self.assertRaises(ValueError):
            tassels.arrange(guides, -widths)
