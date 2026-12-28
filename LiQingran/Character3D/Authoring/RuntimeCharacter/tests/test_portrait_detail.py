"""Numerical limits for the sculpt, two skin islands and the moving fringe."""

import unittest

import numpy as np
from wanqing import (
    auricle,
    comb,
    dermis,
    forelocks,
    hair_frames,
    iris,
    lid_arc,
    lips,
    planes,
    weather,
)
from wanqing.validation import check_forelocks


class HeadTests(unittest.TestCase):
    def test_ear_ridges_preserve_the_lobe_and_mirror_across_the_head(self):
        # Rim, antihelix, inner hollow, tragus and attachment of the silver ring.
        p = np.array([[84., -2., 16.], [81., -8., 12.], [67., -11., 11.], [68., -22., 8.], [72., -18., -12.]])
        mirror = np.array([-1., 1., 1.])
        delta = auricle.relief(.001 * p)
        np.testing.assert_allclose(auricle.relief(.001 * p * mirror), delta * mirror, atol=1.e-12)
        self.assertLess(delta[0, 0], -.0001)
        self.assertGreater(delta[1, 0], .00043)
        self.assertLess(delta[2, 0], -.00008)
        self.assertGreater(delta[3, 0], .0003)
        np.testing.assert_array_equal(delta[-1], 0.)
        np.testing.assert_array_equal(delta[:, 2], 0.)
        self.assertLess(np.max(np.linalg.norm(delta, axis=1)), .001)

    def test_ear_colour_tracks_the_recess_on_both_charts(self):
        p = np.array([[81., -8., 12.], [67., -11., 11.], [68., -22., 8.], [72., -18., -12.],
                      [0., -111., 11.], [66., -51., 8.], [100., -11., 11.]])
        pigment = np.zeros((len(p), 5), dtype=np.float32)
        auricle.shade(p, pigment)
        self.assertLess(pigment[1, 1], pigment[0, 1] - .3)
        self.assertGreater(pigment[1, 3], pigment[0, 3])
        np.testing.assert_array_equal(pigment[3:], 0.)
        np.testing.assert_array_equal(pigment[:, 4], 0.)
        other = np.zeros_like(pigment)
        auricle.shade(p[::-1] * [-1., 1., 1.], other)
        np.testing.assert_array_equal(pigment, other[::-1])
        for invalid in (p[:, 1:], p.ravel(), p + np.nan):
            with self.assertRaisesRegex(ValueError, "ear coordinates"):
                auricle.relief(invalid)

    def test_bow_lifts_without_moving_the_corners_or_chin(self):
        x = np.array([-20., -10., 0., 10., 20., 10., 0., -10., 0.])
        depth = np.array([8., 2., 0., 2., 8., 2., 0., 2., 4.])
        z = np.array([2., 1., .5, 1., 2., .2, -.5, .2, -24.])
        rest = np.column_stack((x, depth, z)) * .001
        motion = rest.copy()
        motion[5:, 2] -= .011
        marks = np.arange(8)
        raised = lips.smile(rest, motion, marks)
        np.testing.assert_array_equal(raised[:, :2], rest[:, :2])
        np.testing.assert_array_equal(raised[[0, 4, 8]], rest[[0, 4, 8]])
        self.assertLess(raised[6, 2], rest[6, 2])
        self.assertGreater(raised[2, 2], rest[2, 2])
        self.assertLess(raised[2, 2] - raised[6, 2], .0026)
        self.assertLess(raised[1, 2] - raised[7, 2], raised[2, 2] - raised[6, 2])
        offset = np.asarray([-.6, .21, 1.3])
        np.testing.assert_allclose(lips.smile(rest + offset, motion + offset, marks), raised + offset)
        with self.assertRaisesRegex(ValueError, "jaw motion"):
            lips.smile(rest, rest, marks)

    def test_lower_roll_extends_the_smile_below_the_inner_margin_only(self):
        arc = np.array([[-20., 7., 2.], [-11., 1., 1.], [0., 0., .45], [11., 1., 1.],
                        [20., 7., 2.], [11., 1., -.2], [0., 0., -.45], [-11., 1., -.2]])
        sample = np.array([[0., -1., -6.], [0., 10., -6.], [0., -.8, -20.], [4.6, -1.6, 4.], [-4.6, -1.6, 4.]])
        rest = np.vstack((arc, sample)) * .001
        speaking = rest.copy()
        speaking[5:11, 2] -= .012
        raised = lips.smile(rest, speaking, np.arange(8))
        delta = raised - rest
        np.testing.assert_array_equal(delta[:, :2], 0.)
        np.testing.assert_array_equal(delta[[0, 4, 9, 10]], 0.)
        self.assertLess(delta[8, 2], -.0007)
        self.assertGreater(delta[8, 2], -.0012)
        self.assertGreater(delta[11, 2], delta[2, 2])
        np.testing.assert_allclose(delta[11], delta[12], rtol=0., atol=1.e-12)
        self.assertLess(raised[2, 2] - raised[6, 2], .0026)

    def test_rolled_lip_pigment_has_room_for_microrelief(self):
        # Samples on the bow and the margin of the two nostrils, in head mm.
        samples = np.array([[.23, -111.7, -33.1, 10., .5], [1.72, -111.7, -32.54, 10., .5],
                            [5., -112., -33., 10., .5], [8., -107., -13.5, 10., .5]])
        field = dermis.response(samples)
        self.assertTrue(np.all(field[:, :3] < 1.89))
        self.assertTrue(np.all(field[:, :3] > .1))
        self.assertGreater(field[3, 3], field[0, 3])
        self.assertGreater(field[0, 0], field[0, 2])

    def test_upper_lip_keeps_colour_headroom_between_the_two_peaks(self):
        x, y, z = np.meshgrid(np.linspace(-12., 12., 49), np.linspace(-114., -100., 15),
                              np.linspace(-36., -28., 33))
        points = np.column_stack((x.ravel(), y.ravel(), z.ravel(), np.full(x.size, 10.), np.full(x.size, .5)))
        gain = dermis.response(points)[:, :3]
        self.assertLess(gain.max(), 1.89)

    def test_smiling_cheek_carries_both_edges_without_pulling_the_chin(self):
        # Both rims, the chin, the back of the mouth and one unaffected cheek point.
        rest = np.array([[-20, 8, 2], [-10, 2, 1], [0, 0, 1], [10, 2, 1],
                         [20, 8, 2], [10, 2, -1], [0, 0, -1], [-10, 2, -1],
                         [15, 0, -24], [20, 16, 2], [39, 3, 6]], dtype=float) * .001
        lift = lips.corner_lift(rest, np.arange(8))
        np.testing.assert_array_equal(lift[:, 0], 0.)
        np.testing.assert_array_equal(lift[[2, 6, 8, 9, 10]], 0.)
        self.assertGreater(lift[0, 2], 0.)
        self.assertGreater(lift[4, 2], lift[0, 2])
        self.assertLess(lift[4, 2], .002)
        self.assertTrue((lift[[1, 3, 5, 7], 2] > 0.).all())
        np.testing.assert_allclose(lips.corner_lift(rest + [.03, .12, .69], np.arange(8)), lift, atol=1.e-12)

    def test_lashes_and_lids_use_the_same_local_displacement(self):
        path = np.array([[.021, -.092, .025], [.032, -.101, .021], [.042, -.095, .023]])
        lower = planes.eyelid(path)
        self.assertGreater(lower[-1, 2], lower[1, 2])
        self.assertTrue(np.all(lower[:, 1] < 0))
        np.testing.assert_array_equal(planes.eyelid(path[None, :, :])[0], lower)
        np.testing.assert_array_equal(planes.eyelid(path * [-1, 1, 1]), lower)
        np.testing.assert_array_equal(planes.eyelid(path + (0., 0., .05)), 0.)

    def test_temporal_return_preserves_the_iris_and_inner_corner(self):
        rest = .001 * np.array([[19., -91., 28.], [31., -101., 28.], [38., -99., 29.],
                                [44., -92., 28.], [46., -86., 28.], [47., -86., 41.]])
        mirror = np.array([-1., 1., 1.])
        reference = rest.copy()
        fitted = lid_arc.sclera(rest)
        np.testing.assert_array_equal(rest, reference)
        np.testing.assert_array_equal(fitted[[0, 1, 2, 5]], rest[[0, 1, 2, 5]])
        np.testing.assert_array_equal(fitted[:, 2], rest[:, 2])
        np.testing.assert_allclose(lid_arc.sclera(rest * mirror), fitted * mirror)
        extension = fitted[3:5] - rest[3:5]
        self.assertTrue(np.all(extension[:, :2] > 0))
        self.assertLess(extension[0, 0], extension[1, 0])
        self.assertLess(np.max(np.linalg.norm(extension, axis=1)), .0015)

    def test_corner_hold_only_corrects_lateral_motion_on_the_lid_and_lash_paths(self):
        rest = .001 * np.array([[17., -91., 28.], [31., -99., 32.], [46., -89., 28.],
                                [46., -67., 28.], [46., -89., 44.], [57., -92., 28.]])
        blink = rest + [-.00034, -.001, -.006]
        result = lid_arc.hold_corner(rest, blink)
        np.testing.assert_array_equal(result[:, 1:], blink[:, 1:])
        np.testing.assert_array_equal(result[[0, 1, 3, 4, 5]], blink[[0, 1, 3, 4, 5]])
        self.assertEqual(result[2, 0], rest[2, 0])
        mirror = np.array([-1., 1., 1.])
        paths = np.stack([rest, rest * mirror])
        closed = np.stack([blink, blink * mirror])
        np.testing.assert_array_equal(lid_arc.hold_corner(paths, closed), np.stack([result, result * mirror]))

    def test_front_teeth_and_gums_move_together_without_inverting_the_dental_arch(self):
        y = np.linspace(-.102, -.056, 120)
        arch = np.column_stack((np.full_like(y, .005), y, np.full_like(y, -.033)))
        seated = lips.seat(arch)
        self.assertTrue(np.all(np.diff(seated[:, 1]) > 0))
        self.assertTrue(np.all(np.diff(seated[:, 1] - y) < 1.e-12))
        self.assertGreater(seated[0, 1] - y[0], .003)
        self.assertGreater(seated[0, 2], arch[0, 2])
        np.testing.assert_array_equal(seated[y > -.071], arch[y > -.071])
        np.testing.assert_array_equal(seated[:, 0], arch[:, 0])
        mirror = np.array([-1., 1., 1.])
        np.testing.assert_allclose(lips.seat(arch * mirror), seated * mirror)
        molars = arch + [.024, 0., 0.]
        np.testing.assert_array_equal(lips.seat(molars), molars)

    def test_contour_keeps_the_hand_contact_mouth_and_collar_fixed(self):
        points = np.array([[-60., -72., -8.], [22., -108., -36.], [49., -36., -152.],
                           [0., -112., -65.], [49., -9., -73.], [52., -68., -36.]]) * .001
        offset = planes.jaw_to_neck(points)
        np.testing.assert_array_equal(offset[:3], 0.)
        self.assertGreater(offset[3, 2], .001)
        self.assertLess(offset[4, 0], -.005)
        self.assertLess(offset[5, 0], -.002)
        mirror = np.array([-1., 1., 1.])
        np.testing.assert_allclose(planes.jaw_to_neck(points * mirror), offset * mirror)

    def test_chin_turn_lifts_the_sides_but_keeps_the_centre_and_the_lip_clear(self):
        # Cross the front of the jaw just above its floor, then repeat
        # at the mouth. Points are in head space before the smile opens.
        x = np.linspace(0., 45., 91)
        arc = np.column_stack((x, np.full_like(x, -101.), np.full_like(x, -65.)))
        shift = 1000. * planes.jaw_to_neck(.001 * arc)
        centre, turn = shift[0], shift[34]
        self.assertEqual(centre[0], 0.)
        self.assertLess(centre[1], turn[1])
        self.assertGreater(turn[2] - centre[2], .45)
        self.assertLess(turn[0], -1.)
        self.assertGreater(np.diff(x + shift[:, 0]).min(), .39)
        arc[:, 2] = -36.
        np.testing.assert_array_equal(planes.jaw_to_neck(.001 * arc[x <= 24.]), 0.)

    def test_lower_lip_hollow_has_a_soft_matte_return(self):
        samples = np.array([[x, -105., -49.2, 10., .5] for x in (-19., -8., 0., 8., 19.)])
        result = dermis.response(samples)
        self.assertTrue(np.all(np.diff(result[2:, 1]) > 0.))
        self.assertGreater(result[2, 3] - result[-1, 3], .04)
        np.testing.assert_allclose(result[:, :4], result[::-1, :4], atol=1.e-6)

    def test_profile_keeps_the_midline_and_the_neck(self):
        samples = np.array([[.013, -.106, -.008], [.055, -.068, -.007], [.0, -.120, -.005], [.025, -.045, -.155]])
        mirror = np.array([-1., 1., 1.])
        offset = planes.profile(samples)
        np.testing.assert_allclose(planes.profile(samples * mirror), offset * mirror, atol=1.e-12)
        self.assertLess(offset[0, 0], 0.)
        self.assertGreater(offset[1, 0], 0.)
        self.assertEqual(offset[2, 0], 0.)
        np.testing.assert_allclose(offset[3], 0., rtol=0., atol=1.e-12)

    def test_surface_relaxation_keeps_the_surrounding_skin_and_chart_anchor_fixed(self):
        # A small raised point over four triangles. The relaxation can
        # move it towards the plane but never slide it along the surface.
        points = np.array([[0., 0., .002], [.003, 0., 0.], [0., .002, 0.],
                           [-.004, 0., 0.], [0., -.006, 0.]])
        triangles = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]])
        strength = np.array([.15, 0., 0., 0., 0.])
        offset = planes.normal_offset(points, triangles, strength, steps=2)
        np.testing.assert_allclose(offset[1:], 0., atol=1.e-12)
        np.testing.assert_allclose(offset[0, :2], 0., atol=1.e-12)
        self.assertAlmostEqual(offset[0, 2], .002 * (.85 ** 2 - 1))
        with self.assertRaisesRegex(ValueError, "surface"):
            planes.normal_offset(points * 0., triangles, strength, steps=2)

    def test_rolled_nostril_keeps_its_opening_and_does_not_move_the_lips(self):
        # The upper edge of each opening descends towards its rear edge.
        points = np.array([[.007, -.112, -.010], [.007, -.104, -.013],
                           [.004, -.111, -.011], [.010, -.110, -.010],
                           [.001, -.104, -.026], [0., -.109, .023]])
        offset = planes.alar_curve(points)
        bent = points + offset
        self.assertLess(offset[0, 2], -.0005)
        self.assertLess(bent[3, 0] - bent[2, 0], points[3, 0] - points[2, 0])
        self.assertGreater(bent[0, 2] - bent[1, 2], .002)
        np.testing.assert_array_equal(offset[-2:], 0.)
        mirror = np.array([-1., 1., 1.])
        np.testing.assert_allclose(planes.alar_curve(points * mirror), offset * mirror)

    def test_lid_and_lip_fields_have_different_optical_responses(self):
        top = [31., -95., 32., 1.6, 1.]
        lower = [31., -95., 21., 1.6, 0.]
        below = [31., -95., 18., 4.6, 0.]
        corner = [18., -99., -35., 10., .5]
        rear = [31., 45., 21., 10., .5]
        result = dermis.response(np.asarray([top, lower, below, corner, rear]))
        self.assertLess(result[0, 1], result[1, 1])
        self.assertLess(result[1, 3], result[2, 3])
        self.assertGreater(result[1, 4], result[2, 4])
        np.testing.assert_array_equal(result[-1], [1., 1., 1., 0., 0.])
        for bad in ([*top[:3], -1., 0.], [*top[:3], 2., 1.01], [*top[:4], np.nan]):
            with self.assertRaises(ValueError):
                dermis.response(np.asarray([bad]))

    def test_the_neck_and_ear_meet_at_the_same_roughness_on_both_tiles(self):
        samples = np.array([[3., -34., -121., 10., .5], [-29., 2., -152., 10., .5],
                            [74., -18., -8., 10., .5], [-75., -6., -11., 10., .5]])
        face = np.array([.324, .334, .321, .349])
        body = np.full(4, .43)
        head = dermis.skin_detail(samples, face, .33)
        neck = dermis.skin_detail(samples, body, .33)
        np.testing.assert_allclose(head[:, [0, 1, 2, 4]], neck[:, [0, 1, 2, 4]])
        np.testing.assert_allclose(face + head[:, 3], body + neck[:, 3], atol=1.e-7)
        self.assertGreater(np.ptp(body + neck[:, 3]), .01)
        self.assertTrue(np.all(neck[2:, 0] > neck[2:, 1]))
        untouched = np.array([[31., -95., 32., 1.6, 1.], [26., -88., -284., 10., .5]])
        np.testing.assert_array_equal(dermis.skin_detail(untouched, body[:2], .33), dermis.response(untouched))
        with self.assertRaisesRegex(ValueError, "roughness"):
            dermis.skin_detail(samples, face[:2], .33)

    def test_scalar_maps_match_the_skin_shoulder_at_both_ends_and_the_middle(self):
        raw = np.array([0., .27, .30, .41, .52, .82, 1.])
        mapped = dermis.exposed_roughness(raw)
        np.testing.assert_allclose(mapped, [.333, .333, .363, .494, .625, .92, .92], atol=1.e-7)
        for bad in (-.001, 1.001, np.nan):
            with self.assertRaisesRegex(ValueError, "roughness"):
                dermis.exposed_roughness(np.array([bad]))

    def test_filtered_skin_reads_v_up_at_texel_centres_and_rejects_a_lost_gutter(self):
        atlas = np.arange(12).reshape(3, 4)
        uv = np.array([[.125, 5 / 6], [.25, 2 / 3], [.625, .5], [.875, 1 / 6]])
        np.testing.assert_allclose(dermis.filtered(atlas, uv), [0., 2.5, 6., 11.], atol=1.e-8)
        for point in ([0., .5], [.5, 1.], [.5, np.nan]):
            with self.assertRaises(ValueError):
                dermis.filtered(atlas, np.array([point]))

    def test_pigment_conserves_white_and_black_and_validates_the_domain(self):
        base = np.asarray([[0., .61, 1.], [0., .61, 1.]])
        moved = dermis.tint(base, np.asarray([[.5, .5, .5], [-.5, -.5, -.5]]))
        np.testing.assert_allclose(moved[0], [0., .61 * (1 + .5 * .39), 1.])
        np.testing.assert_allclose(moved[1], base[1] / 2.)
        for value in (1.01, -1.01, np.nan):
            with self.assertRaises(ValueError):
                dermis.tint(base, np.full_like(base, value))

    def test_crease_does_not_wrap_to_an_unrelated_skin_island(self):
        relief = np.zeros((12, 12))
        relief[0, 2] = 1.
        normal = np.zeros((12, 12, 3))
        normal[:, :, 2] = 1.
        folded = dermis.emboss(normal, relief)
        np.testing.assert_allclose(np.linalg.norm(folded, axis=-1), 1.)
        self.assertLess(folded[0, 1, 0], 0.)
        self.assertLess(folded[1, 2, 1], 0.)
        np.testing.assert_array_equal(folded[-1], normal[-1])
        with self.assertRaises(ValueError):
            dermis.emboss(np.zeros_like(normal), relief)

    def test_cold_lips_keep_the_seam_and_do_not_bleach_nearby_skin(self):
        sample = np.array([[.44, .092, .081], [.81, .48, .34], [.01, .001, .002], [.44, .092, .081]])
        source = sample.copy()
        pale = weather.cold_lips(sample, np.array([0., .5, .3, 1.2]))
        self.assertGreater(pale[0, 1], sample[0, 1] * 2)
        self.assertTrue(pale[0, 0] > pale[0, 1] > pale[0, 2])
        np.testing.assert_array_equal(pale[1:], sample[1:])
        np.testing.assert_array_equal(sample, source)
        with self.assertRaises(ValueError):
            weather.cold_lips(sample, np.array([0., .5, np.inf, 1.2]))


class FringeTests(unittest.TestCase):
    def test_lining_hides_the_roots_without_mirroring_the_part(self):
        for stations, strips in ((6, 24), (3, 7)):
            panels = comb.lining_uv(stations, strips)
            self.assertEqual(panels.shape, ((stations - 1) * strips, 4, 2))
            check_forelocks(panels[:, [0, 1, 2, 0, 2, 3]].astype(np.float32).reshape(-1, 3, 2))
            panels = panels.reshape(stations - 1, strips, 4, 2)
            # Each strip runs straight down, with a positive U direction.
            np.testing.assert_array_equal(panels[:-1, :, [1, 2]], panels[1:, :, [0, 3]])
            self.assertTrue(np.all(panels[:, :, 0, 0] < panels[:, :, 3, 0]))
            self.assertTrue(np.all(panels[:, :, 0, 1] > panels[:, :, 1, 1]))
            lanes = np.floor(panels[0, :, 0, 0] * comb.LANES)
            self.assertTrue(np.all(np.diff(lanes) != 0))
            self.assertGreater(np.ptp(panels[-1, :, 1, 1]), .012)
        with self.assertRaisesRegex(ValueError, "lining"):
            comb.lining_uv(1, 24)

    def test_temple_fans_return_to_the_comb_as_a_whole_section(self):
        angle = np.linspace(.1, 1.31, 16)
        centre = comb.CRANIUM + np.column_stack((.093 * np.cos(angle), np.zeros(16), .097 * np.sin(angle)))
        fan = centre[:, None] + np.asarray([[0., -.004, 0.], [0., 0., 0.], [0., .004, 0.]])
        mirror = np.array([-1., 1., 1.])
        source = np.stack((fan, fan * mirror))
        seated = comb.settle_temples(source)
        np.testing.assert_array_equal(seated[:, :6], source[:, :6])
        np.testing.assert_array_equal(seated[:, -1], source[:, -1])
        np.testing.assert_allclose(seated[1], seated[0] * mirror)
        np.testing.assert_allclose(np.diff(seated, axis=2), np.diff(source, axis=2), atol=1.e-12)
        travel = np.linalg.norm(seated - source, axis=-1)
        self.assertGreater(travel[:, 10].min(), .002)
        self.assertLess(travel.max(), .0025)
        for bad in (source[:0], source[:, :4], source[:, :, :2], source + np.nan):
            with self.assertRaisesRegex(ValueError, "Invalid return"):
                comb.settle_temples(bad)

    def test_forelock_lining_releases_after_the_last_dense_course(self):
        uv = comb.lining_uv(6, 24).reshape(5, 24, 4, 2)
        self.assertGreater(uv[-1, :, 0, 1].min(), .34)
        self.assertLess(uv[-1, :, 1, 1].max(), .035)

    def test_temple_fan_keeps_its_endpoints_and_comb_direction(self):
        t = np.linspace(0., 1., 21)
        for side in (-1, 1):
            angle = .468 + .327 * t
            top = .91 * (1. - t)
            axis = np.column_stack((side * np.sin(angle) * np.cos(top), -np.cos(angle) * np.cos(top), np.sin(top)))
            line = comb.CRANIUM + axis * comb.RADII
            # Width is transverse to the curl, not a shift towards the skin.
            transverse = np.cross(axis, np.gradient(line, axis=0))
            transverse /= np.linalg.norm(transverse, axis=1, keepdims=True)
            grid = line[:, None] + transverse[:, None] * np.array([-.003, 0., .003])[None, :, None]
            original = grid.copy()
            field = comb.CrownEnvelope([(line, np.full(len(line), .003))])
            for layer in range(4):
                card, along = comb.temple_fan(field, grid, layer)
                np.testing.assert_array_equal(grid, original)
                self.assertGreater(np.linalg.norm(np.diff(card[:, 1], axis=0), axis=1).min(), .001)
                self.assertTrue(np.all(np.diff(along) > 0.))
                self.assertEqual(along[-1], 1.)
                if layer < 2:
                    np.testing.assert_allclose(card[[0, -1]], original[[0, -1]], atol=1.e-12)
                    self.assertEqual(along[0], 0.)
                    self.assertLess(along[6], .05)
                    # Both arcs emerge underneath another card here. Keep
                    # them on its transparent texels until the last crossing.
                    self.assertLess(along[7], .005)
                    self.assertGreater(along[10], .085)
                    self.assertGreater(np.linalg.norm(card[9, -1] - card[9, 0]), .008)
                else:
                    self.assertGreater(along[0], .95)
                    self.assertGreater(card[-1, 1, 1], 0.)
                for lane in range(comb.LANES):
                    uv = comb.lock_uv(lane, along, np.array([-1., 0., 1.])).astype(np.float32)
                    self.assertLess(np.diff(uv[..., 1], axis=0).max(), -1. / comb.SIZE)
                    if layer < 2:
                        # The next row is exposed against the sky. All the
                        # fibres must have passed the longest root fade.
                        self.assertGreater(1. - uv[8, 1, 1], comb.ROOT_FADE_END)
                    quads = np.stack((uv[:-1, :-1], uv[:-1, 1:], uv[1:, 1:], uv[1:, :-1]), axis=2)
                    check_forelocks(quads[:, :, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 2))

    def test_wide_temple_curl_preserves_the_middle_and_keeps_its_edges_ordered(self):
        t = np.linspace(0., 1., 21)
        yaw = .468 + .327 * t
        pitch = .91 * (1. - t)
        normal = np.column_stack((np.sin(yaw) * np.cos(pitch), -np.cos(yaw) * np.cos(pitch), np.sin(pitch)))
        line = comb.CRANIUM + normal * comb.RADII
        tangent = hair_frames.direction(np.cross(normal, np.gradient(line, axis=0)))
        field = comb.CrownEnvelope([(line, np.full(len(line), .003))])
        arc = line[:, None] + tangent[:, None] * np.linspace(-.004, .004, 5)[None, :, None]
        wide, v = comb.temple_fan(field, arc, 1)
        narrow, along = comb.temple_fan(field, arc[:, ::2], 1)
        np.testing.assert_allclose(wide[:, ::2], narrow, atol=1.e-12)
        np.testing.assert_array_equal(v, along)
        segments = np.diff(wide, axis=1)
        self.assertTrue(np.all(np.sum(segments[:, 1:] * segments[:, :-1], axis=2) > 0.))
        with self.assertRaisesRegex(ValueError, "temple sections"):
            comb.temple_roll(arc[:, :4], 1)

    def test_temple_roll_leaves_the_hairline_and_rises_behind_each_ear(self):
        t = np.linspace(0., 1., 21)
        for sign in (-1, 1):
            angle = .468 + .327 * t
            top = .91 * (1. - t)
            axis = np.column_stack((sign * np.sin(angle) * np.cos(top),
                                    -np.cos(angle) * np.cos(top), np.sin(top)))
            grid = np.repeat((comb.CRANIUM + axis * comb.RADII)[:, None], 3, axis=1)
            grid[:, :, 1] += [-.003, 0, .003]
            anchor = grid.copy()
            np.testing.assert_array_equal(comb.temple_roll(grid, 0), anchor)
            cover = comb.temple_roll(grid, 1)
            np.testing.assert_allclose(cover[[0, -1]], anchor[[0, -1]], atol=1.e-12)
            for layer in (2, 3):
                rolled = comb.temple_roll(grid, layer)
                line = (rolled[:, 0] + rolled[:, -1]) * .5
                np.testing.assert_allclose(line[0], anchor[0, 1], atol=1.e-12)
                self.assertTrue((sign * line[:, 0] > 0).all())
                self.assertGreater(line[-1, 1], 0.)
                self.assertGreater(line[-1, 2] - line[:, 2].min(), .025)
                self.assertTrue((np.linalg.norm(rolled[:, 0] - rolled[:, -1], axis=1) > .003).all())
            np.testing.assert_array_equal(grid, anchor)
            with self.assertRaisesRegex(ValueError, "Invalid temple"):
                comb.temple_roll(grid[:, :2], 2)
            with self.assertRaisesRegex(ValueError, "Invalid temple"):
                comb.temple_roll(grid, 4)

    def test_crown_rings_turn_back_without_moving_the_hairline_or_crossing(self):
        rows = 18
        phase = np.arange(88) * (2 * np.pi / 88)
        x, z = np.meshgrid(phase, np.arange(rows), indexing="ij")
        crown = np.stack((np.sin(x), -np.cos(x), z), axis=-1)
        bent = comb.sweep_rings(crown)
        np.testing.assert_array_equal(bent[:, :2], crown[:, :2])
        np.testing.assert_allclose(bent[:, :, 2], z, rtol=0., atol=1.e-12)
        self.assertGreater(np.min(np.linalg.norm(bent[:, :, :2], axis=-1)), .999)
        for sign in (-1, 1):
            self.assertGreater(bent[sign * 22, 10, 1], .4)
        turns = np.unwrap(np.arctan2(bent[:, :, 0], -bent[:, :, 1]), axis=0)
        self.assertTrue((np.diff(turns, axis=0, append=turns[:1] + 2 * np.pi) > 0).all())
        with self.assertRaisesRegex(ValueError, "Invalid crown"):
            comb.sweep_rings(crown[:, :2])

    def test_two_tiers_follow_the_same_arc_and_release_at_the_tips(self):
        theta = np.linspace(.17, 1.37, 21)
        axis = np.column_stack((np.zeros_like(theta), -np.sin(theta), np.cos(theta)))
        crown = axis * comb.RADII + comb.CRANIUM
        field = comb.CrownEnvelope([(crown, np.ones(len(crown)))])
        card = np.repeat(crown[:, None], 3, axis=1)
        card[4:12] += np.array([0., -.002, .003])
        reach = np.ones((len(crown), 1))
        reach[[0, -1]] = 0.
        low, high = (field.dress(card, level, reach) for level in (-.01, .01))
        np.testing.assert_array_equal(low[[0, -1]], card[[0, -1]])
        direction, radii = field.decompose(high)
        np.testing.assert_allclose(direction, field.decompose(low)[0], atol=1.e-12)
        np.testing.assert_allclose(radii[1:-1], 1.01, atol=1.e-12)
        np.testing.assert_allclose(field.decompose(low)[1][1:-1], .99, atol=1.e-12)
        with self.assertRaisesRegex(ValueError, "Invalid forelock"):
            field.dress(np.full_like(card, np.nan), 0., reach)
        with self.assertRaisesRegex(ValueError, "Missing support"):
            field.dress(2 * np.asarray(comb.CRANIUM) - card, 0., reach)

    def test_long_hair_leaves_the_nape_at_rest_and_keeps_the_same_layer_order(self):
        height = np.linspace(1.63, .887, 144)
        guide = np.column_stack((.041 * np.ones_like(height), .108 * np.ones_like(height), height))
        moved = hair_frames.shoulder_sweep(guide)
        pinned = height >= 1.498
        np.testing.assert_array_equal(moved[pinned], guide[pinned])
        self.assertTrue(np.all(np.diff(moved[:, 2]) < 0))
        self.assertLess(moved[-1, 0], -.26)
        self.assertGreater(moved[-1, 1], guide[-1, 1])
        adjacent = hair_frames.shoulder_sweep(guide + (.001, 0., 0.))
        self.assertTrue(np.all(adjacent[:, 0] > moved[:, 0]))
        step = np.linalg.norm(np.diff(moved, axis=0), axis=1)
        self.assertLess(step.max() / step.min(), 1.6)
        with self.assertRaises(ValueError):
            hair_frames.shoulder_sweep(guide[:, :2])

    def test_whites_have_no_seam_at_the_negative_axis(self):
        angle = np.linspace(-.5, .5, 181)
        r = np.linspace(1., 1.83, len(angle))
        field = iris.sclera(angle, r)
        np.testing.assert_allclose(iris.sclera(angle + 1., r), field, rtol=0., atol=1.e-12)
        self.assertGreater(field[-1, 0] - field[-1, 1], field[0, 0] - field[0, 1])

    def test_opaque_forelocks_stay_in_order_through_the_turn(self):
        # Every fifth lock returns to the same tier. Consecutive visits
        # should pass above and below one another without overtaking
        # either adjacent tier. Both ends must still meet the fitted pose.
        t = np.linspace(0., 1., 21)
        tiers = np.array([forelocks.depth_tier(i) for i in range(len(forelocks.BROW_COMB))])
        # Sample both sides of the part and include an arc that crosses
        # the full transition as the temple locks fan out from the crown.
        for x in (0., -.012, .038, .065, .064 * t, -.064 * t):
            offset = np.stack([forelocks.tier_offset(i, t, x) for i in range(len(tiers))])
            for tier in np.unique(tiers):
                group = offset[tiers == tier]
                np.testing.assert_allclose(group[:, [0, -1]], .0068 * tier, atol=1.e-12)
                self.assertGreater(np.abs(np.diff(group[:, 6:12], axis=0)).min(), .006)
                if tier < max(tiers):
                    gap = offset[tiers == tier + 1].min(axis=0) - group.max(axis=0)
                    self.assertGreater(gap.min(), .005)

    def test_fringe_roots_emerge_in_order_without_moving_the_brow(self):
        grid = np.zeros((21, 5, 3))
        grid[:, :, 0] = np.linspace(-.01, .01, 5)
        grid[:, :, 1] = np.linspace(-.03, -.11, 21)[:, None]
        grid[:, :, 2] = np.linspace(.15, .032, 21)[:, None]
        uncut = grid.copy()
        for lane in range(comb.LANES):
            lofts = [comb.lift_roots(grid, lane, tier) for tier in range(-2, 3)]
            radius = np.linalg.norm(np.stack(lofts) - comb.CRANIUM, axis=-1)
            self.assertTrue((np.diff(radius[:, :8], axis=0) > 0.).all())
            for layer in lofts:
                np.testing.assert_allclose(layer[9:], grid[9:], atol=1.e-12, rtol=0.)
                self.assertTrue(np.all(layer[0, :, 1] > grid[0, :, 1]))
        np.testing.assert_array_equal(grid, uncut)
        for lane, tier in [(-1, 0), (comb.LANES, 2), (0, -3), (0, 3)]:
            with self.assertRaises(ValueError):
                comb.lift_roots(grid, lane, tier)

    def test_outer_fringe_turns_below_the_eyelashes_and_tapers_at_each_tip(self):
        for count in (21, 41):
            curves = list(forelocks.cheek_guards(count, np.random.default_rng(421)))
            self.assertEqual(len(curves), 24)
            points, radius, seat = map(np.array, zip(*curves, strict=True))
            self.assertEqual(points.shape, (24, count, 3))
            self.assertTrue(np.all(np.diff(points[:, :, 2], axis=1) < 0))
            self.assertTrue(np.all((radius > 0.) & (radius < .00024)))
            self.assertLess(radius[:, -1].max(), .000004)
            self.assertTrue(np.all((seat > .002) & (seat < .006)))
            distance = abs(points[:, :, 0])
            closest = distance[(points[:, :, 2] < .027) & (points[:, :, 2] > .014)]
            self.assertGreater(closest.min(), .046)
            turn = distance.max(axis=1) - distance[:, -1]
            left = points[:, 0, 0] < 0
            self.assertEqual(left.sum(), 12)
            self.assertGreater(turn[~left].mean(), turn[left].mean() + .006)
        for count in (4, -1, 21.5):
            with self.assertRaisesRegex(ValueError, "cheek guard"):
                list(forelocks.cheek_guards(count, np.random.default_rng(421)))

    def test_the_brow_fringe_divides_between_fuller_locks(self):
        # A single sheer wisp reveals the brow between the two denser
        # locks. The end of each card must still reach the atlas tip.
        t = np.linspace(0., 1., 21)
        left, gap, right = (forelocks.progress(t, x) for x in (-.012, .002, .014))
        for path in (left, gap, right):
            self.assertTrue(np.all(np.diff(path) > 0.))
            self.assertEqual((path[0], path[-1]), (0., 1.))
        self.assertGreater(gap[16], max(left[16], right[16]) + .1)
        self.assertLess(gap[16], .9)

    def test_fitted_fringe_keeps_the_brow_part_and_a_nonzero_last_section(self):
        guides = np.zeros((1501, 15, 3))
        guides[..., 0] = np.linspace(-.075, .075, len(guides))[:, None]
        guides[..., 2] = np.linspace(.15, .04, guides.shape[1])
        locks = list(forelocks.cut(guides, 21))
        self.assertEqual(len(locks), 28)
        self.assertEqual({layer for _, _, _, layer in locks}, set(range(-2, 3)))
        for (line, half, direction, layer), (end, x, z, _) in zip(locks, forelocks.BROW_COMB, strict=True):
            self.assertEqual(direction, end / 67.)
            self.assertAlmostEqual(line[-1, 2], z * .001)
            self.assertLess(abs(line[-1, 0] - x * .001), .0015)
            if 11 <= end <= 27:
                # The four central locks cross the brow as a group, then
                # turn towards the nose over the last three sections.
                tip = -np.diff(line[-4:, 0])
                self.assertTrue(np.all(tip > 0.))
                self.assertGreater(tip.sum(), .005)
            self.assertGreater(np.linalg.norm(np.diff(line, axis=0), axis=1).min(), .002)
            self.assertTrue(np.all((half > 0.) & (half < .012)))
            along = forelocks.progress(np.linspace(0., 1., len(line)), line[-1, 0])
            self.assertEqual((along[0], along[-1]), (0., 1.))
            self.assertTrue((np.diff(along) > 0.).all())
        for short in (guides[:1], guides[:, :3], guides * np.nan):
            with self.assertRaises(ValueError):
                list(forelocks.cut(short, 21))

    def test_sidelocks_are_sorted_as_whole_ribbons_over_the_opaque_lining(self):
        quads = np.arange(48).reshape(6, 2, 4)
        points = np.zeros((48, 3))
        uv = np.zeros((48, 2))
        # The near edge changes sides in the second section. The average
        # depth must decide the order for both sections on the same lock.
        points[:, 0] = np.repeat([.061, .069, .063, -.061, -.063, -.069], 8)
        points[quads[2, 1], 0] = .070
        uv[:, 1] = np.tile(np.repeat([.41, .092], 4), 6)
        panels, free = hair_frames.falling_quads(points, quads, uv)
        np.testing.assert_array_equal(panels[~free], quads[[0, 3]].reshape(-1, 4))
        np.testing.assert_array_equal(panels[free], quads[[2, 1, 4, 5]].reshape(-1, 4))
        with self.assertRaisesRegex(ValueError, "pair"):
            hair_frames.falling_quads(points, quads[:-1], uv)
        with self.assertRaisesRegex(ValueError, "Untapered"):
            hair_frames.falling_quads(points, quads, uv * 0)

    def test_every_forelock_stays_in_its_lane_from_root_to_tip(self):
        for lane in range(comb.LANES):
            panel = comb.lock_uv(lane, np.linspace(0., 1., 21), np.linspace(-1., 1., 5))
            self.assertTrue(np.all(np.diff(panel[..., 1], axis=0) < 0))
            self.assertTrue(np.all(np.diff(panel[..., 0], axis=1) > 0))
            check_forelocks(np.stack((panel[:-1, :-1], panel[:-1, 1:], panel[1:, :-1]), axis=2).reshape(-1, 3, 2))

    def test_temple_chart_reaches_the_crown_without_repeating_the_faded_root(self):
        panel = comb.temple_uv(30, 16).astype(np.float32)
        self.assertEqual(panel.shape, (30, 16, 3, 2))
        # Even the last short interval covers more than a mip footprint.
        self.assertGreater(np.diff(panel[..., 1], axis=1).min() * comb.SIZE, 16.)
        self.assertGreater(panel[:, 1, :, 1].min(), .19)
        np.testing.assert_array_equal(np.unique(np.floor(panel[..., 0] * comb.LANES)), np.arange(comb.LANES))
        corners = np.stack((panel[:, :-1, :-1], panel[:, 1:, :-1], panel[:, 1:, 1:]), axis=-2)
        check_forelocks(corners.reshape(-1, 3, 2))
        for count, rows in ((0, 16), (30, 1), (1, 4.2)):
            with self.assertRaisesRegex(ValueError, "temple chart"):
                comb.temple_uv(count, rows)

    def test_temple_strips_feather_individually_before_they_enter_the_crown(self):
        panel = comb.temple_uv(30, 16)
        progress = panel[:, :, 1, 1]
        # One outer section at the ear, one within the comb. A shared
        # opaque row at the latter station reads as a cut across the hair.
        self.assertGreater(np.ptp(progress[:, 9]), .08)
        self.assertGreater(progress[:, 12].min(), .96)
        self.assertLess(np.diff(progress, axis=1).max(), .25)

    def test_collapsed_seam_above_the_temple_fails_even_inside_the_gutter(self):
        # Adjacent rows at the same V collapse both triangles, even though
        # the corresponding 3D faces above the ear have positive area.
        sample = np.array([[[.002, .998], [.0625, .998], [.002, .998]]], dtype=np.float32)
        with self.assertRaisesRegex(ValueError, "Collapsed forelock"):
            check_forelocks(sample)

    def test_wrapped_tip_and_cross_lane_interpolation_fail(self):
        triangle = np.array([[[.015, .17], [.095, .16], [.075, .12]]])
        for vertex in ((.015, -.002), (.015, .0001), (.015, .99999), (.154, .17), (np.nan, .2)):
            sample = triangle.copy()
            sample[0, 0] = vertex
            with self.assertRaises(ValueError):
                check_forelocks(sample)
        with self.assertRaises(ValueError):
            comb.lock_uv(3, np.array([.1, .4, .3]), np.array([-1., 1.]))

    def test_strand_radius_follows_distance_along_the_bent_guide(self):
        # The last segment is ten times shorter. Radius alone must
        # neither bias the sample sites nor slide off the bend.
        guide = np.array([[0., 0., 0., .45], [3., 4., 0., .35], [3., 4., 4.5, .08], [3., 4., 5., .05]])
        samples = hair_frames.by_length(guide, 5)
        np.testing.assert_array_equal(samples[[0, 2, 4]], guide[[0, 1, 3]])
        np.testing.assert_allclose(samples[1], [1.5, 2., 0., .40])
        np.testing.assert_allclose(samples[3], [3., 4., 2.5, .20])
        np.testing.assert_allclose(hair_frames.by_length(guide[:, :3], 5), samples[:, :3])
        for invalid in (guide[:1], guide[:, :2], guide * np.nan, guide[[0, 1, 1]]):
            with self.assertRaises(ValueError):
                hair_frames.by_length(invalid, 5)
        with self.assertRaises(ValueError):
            hair_frames.by_length(guide, 1)

    def test_irregular_spacing_does_not_reverse_the_last_guard_hair(self):
        points = np.zeros((2, 8, 3))
        points[:, :, 0] = np.array([-.061, .061])[:, None]
        points[:, :, 2] = [.103, .076, .02, -.015, -.047, -.077, -.079, -.0793]
        radii = np.full((2, 8), .000073)
        shaped, widths = hair_frames.loose_sides(points, radii)
        self.assertEqual(shaped.shape, (2, 14, 3))
        self.assertEqual(widths.shape, (2, 14))
        distance = np.linalg.norm(np.diff(shaped, axis=1), axis=2)
        self.assertLess(distance.max(), 1.25 * distance.min())
        np.testing.assert_array_equal(shaped[:, 0], points[:, 0])
        self.assertTrue(np.all(np.diff(shaped[..., 2], axis=1) < 0.))
        self.assertTrue(np.all(widths[:, -1] < .3 * widths[:, 0]))
        for bad in (points[:, ::-1], points[..., :2], points[:, :1]):
            with self.assertRaises(ValueError):
                hair_frames.loose_sides(bad, radii)
