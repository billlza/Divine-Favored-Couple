"""Numerical and corruption checks for the production loom and its on-disk contract.

Run with NumPy from Authoring/RuntimeCharacter via python -B -W error -m unittest discover -s tests.
The independent Blender check covers the actual installed meshes, motion and images.
"""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from wanqing import comb, damask, expression, fingertips, folds, lid_arc, mouth_light
from wanqing.loom import FABRICS, TRAVEL_DYES, Needle, linen, slope, smooth, yardage
from wanqing.validation import (
    check_enamel,
    check_groom_slots,
    check_hair_faces,
    check_strand_edges,
    normal_domain,
    sha256,
    verify_file,
)
from wanqing.weather import sediment, water_normal, weather


class InteriorTests(unittest.TestCase):
    def test_enamel_follows_both_seated_arch_halves_and_the_opening(self):
        depth = np.linspace(.0025, .044, 4000)
        left = np.column_stack((np.full_like(depth, -.008), depth, np.zeros_like(depth)))
        corners = np.vstack([left, left * (-1., 1., 1.)])
        front = corners[:, 1] < .007
        for channel, near, far, error in (("Albedo", .59, .16, "Unshaded"), ("Roughness", .57, .85, "Glossy")):
            red = np.where(front, near, far)
            check_enamel(corners, red, channel)
            for region in (corners[:, 1] < .0045, corners[:, 1] >= .0045):
                wrong = red.copy()
                wrong[front & region & (corners[:, 0] > 0)] = far
                with self.assertRaisesRegex(ValueError, error):
                    check_enamel(corners, wrong, channel)
        # Exercise geometric failures independently from the two pigment tests.
        channel = "Albedo"
        red = np.where(front, .59, .16)
        for offset in (-.003, .004):
            with self.assertRaisesRegex(ValueError, "Misplaced"):
                check_enamel(corners + [0., offset, 0.], red, channel)
        with self.assertRaisesRegex(ValueError, "shortened"):
            check_enamel(left, red[:len(left)], channel)
        sparse = (corners[:, 0] < 0) | ~front | (np.arange(len(corners)) % 2 == 0)
        with self.assertRaisesRegex(ValueError, "Truncated"):
            check_enamel(corners[sparse], red[sparse], channel)

    def test_direct_light_reaches_the_incisors_and_decays_behind_the_cheek(self):
        daylight = np.linspace(0., 1., 161)
        edge = mouth_light.light_ramp(daylight, np.zeros_like(daylight), enamel=True)
        back = mouth_light.light_ramp(daylight, np.full_like(daylight, .031), enamel=True)
        gum = mouth_light.light_ramp(daylight, np.zeros_like(daylight), enamel=False)
        for field in (edge, back, gum):
            self.assertEqual(field.shape, (161, 4))
            self.assertTrue(np.all((field > 0) & (field < 1)))
            self.assertTrue((np.diff(field[:, :3], axis=0) >= 0).all())
            self.assertTrue((np.diff(field[:, 3]) <= 0).all())
        self.assertGreater(edge[-1, 0], back[-1, 0] * 2)
        self.assertGreater(edge[-1, 0], gum[-1, 0] * 3)
        self.assertLess(edge[-1, 3], back[-1, 3])
        np.testing.assert_array_equal(edge[0], back[0])

    def test_invalid_oral_samples_stop_the_bake(self):
        for values in ([-.1, .5], [np.nan, .5], [.3, 1.1], [.2]):
            with self.assertRaises(ValueError):
                mouth_light.light_ramp(np.array(values), np.zeros(2), enamel=True)
        with self.assertRaises(ValueError):
            mouth_light.light_ramp(np.ones(2), np.array((.002, np.inf)), enamel=False)


class EyelidTests(unittest.TestCase):
    def test_arc_keeps_the_endpoints_and_only_moves_along_the_head_depth_axis(self):
        rest = np.array([[.033, -.092, 1.56], [.027, -.09, 1.564], [.022, -.086, 1.564]])
        closed = rest + np.array([[.001, .002, -.012], [.001, .002, -.006], [0., 0., 0.]])
        relief = lid_arc.sculpt(rest, closed) - rest
        np.testing.assert_array_equal(relief[:, [0, 2]], 0.)
        np.testing.assert_array_equal(relief[2], 0.)
        self.assertAlmostEqual(relief[0, 1], 4 * relief[1, 1])
        self.assertLess(relief[0, 1], -.002)
        self.assertGreater(relief[0, 1], -.003)
        for t in (0., 1.):
            self.assertEqual(lid_arc.weight(t), 0.)
        self.assertEqual(lid_arc.weight(.5), 1.)
        with self.assertRaises(ValueError):
            lid_arc.sculpt(rest, closed - .02)

    def test_interframe_samples_track_the_dome_in_both_directions(self):
        for start, end in ((0., .5), (1., .74), (.74, .26), (.31, .31), (1., 0.)):
            count = lid_arc.segments(start, end)
            keys = np.linspace(0., 1., count + 1)
            samples = lid_arc.weight(start + (end - start) * keys)
            t = np.linspace(0., 1., 961)
            error = lid_arc.weight(start + (end - start) * t) - np.interp(t, keys, samples)
            self.assertLessEqual(abs(error).max(), .004)
        with self.assertRaises(ValueError):
            lid_arc.segments(-.01, .75)

    def test_import_order_keeps_full_expression_vectors_and_never_drops_an_active_slot(self):
        tokens = ["Embouchure", "LidArc", "Blink", "Composed"]
        values = np.array([[1, .84, .3, 0], [1, 0, 1, 0], [1, .84, .3, 0]])
        for permutation in ([0, 1, 2, 3], [1, 0, 3, 2], [2, 3, 1, 0]):
            names = [tokens[i] for i in permutation]
            incoming = values[:, permutation]
            order = lid_arc.channel_order(names, incoming)
            self.assertEqual(names[order[0]], "Composed")
            np.testing.assert_array_equal(incoming[:, order][:, np.argsort(order)], incoming)
        with self.assertRaisesRegex(ValueError, "inactive"):
            lid_arc.channel_order(tokens[:-1], values[:, :-1])
        with self.assertRaises(ValueError):
            lid_arc.channel_order(tokens, values[:, :-1])


class PadTests(unittest.TestCase):
    stops = (.137, .158, .179, .233, .254, .275)

    def test_both_rows_follow_the_taper_and_keep_clear_of_the_bore(self):
        points = np.column_stack((np.full(6, .0104), np.zeros(6), self.stops))
        posed = fingertips.support(np.eye(4), self.stops)(points)
        radius = np.linalg.norm(posed[:, :2], axis=1)
        bamboo = np.interp(self.stops, [.065, .34], [.0091, .00865])
        self.assertTrue(((radius > bamboo) & (radius < bamboo + .00025)).all())
        self.assertTrue((np.diff(radius) < 0).all())
        np.testing.assert_allclose(posed[:, 2], points[:, 2])

    def test_pads_roll_towards_the_bore_from_opposite_sides(self):
        fingers = np.column_stack((np.full(6, .0104), np.zeros(6), self.stops))
        thumbs = [[-.00936, 0., self.stops[i] - .036] for i in (1, 4)]
        contact = fingertips.support(np.eye(4), self.stops)(np.vstack((fingers, thumbs)))
        # The index finger of each hand is nearest the mouthpiece in its group.
        angle = np.rad2deg(np.arctan2(contact[:6, 1], contact[:6, 0]))
        np.testing.assert_allclose(angle, [-6.] * 3 + [6.] * 3, atol=1.e-7)
        # The nearer thumb presses less as the bore widens. Both support the tube.
        self.assertLess(contact[6, 0], contact[7, 0])
        self.assertGreater(contact[6, 0], thumbs[0][0])
        self.assertLess(contact[7, 0], -.00865)

    def test_contact_is_instrument_relative_and_preserves_remote_skin(self):
        frame = np.array([[0., -1., 0., .144], [0., 0., -1., -.03], [1., 0., 0., 1.4], [0., 0., 0., 1.]])
        local = np.array([[.0105, .0012, .179], [-.00936, .001, .194], [.022, .047, .204]])

        def place(points):
            return points @ frame[:3, :3].T + frame[:3, 3]

        hand = fingertips.support(np.eye(4), self.stops)(local)
        self.assertGreater(hand[1, 0], local[1, 0])
        np.testing.assert_allclose(hand[-1], local[-1], atol=1.e-12)
        np.testing.assert_allclose(fingertips.support(frame, self.stops)(place(local)), place(hand), atol=1.e-12)
        with self.assertRaisesRegex(ValueError, "contact"):
            fingertips.support(frame, self.stops[:4])
        with self.assertRaisesRegex(ValueError, "bore"):
            fingertips.support(np.eye(4), self.stops)(np.array([[0., .002, .137]]))
        with self.assertRaisesRegex(ValueError, "unscaled"):
            fingertips.support(frame * 1.01, self.stops)


class StrandFrameTests(unittest.TestCase):
    def test_two_layers_must_match_both_ranges_and_their_own_materials(self):
        paint = [{"id": "a", "name": "Satin forelocks"}, {"id": "b", "name": "Tapered sidelocks"}]
        inner = {"group": "hair", "id": "Falling sidelocks_0", "material": "a", "indexCount": 12}
        outer = {"group": "hair", "id": "Falling sidelocks_1", "material": "b", "indexCount": 24}
        slots = {inner["id"]: ("Satin forelocks", 12), outer["id"]: ("Tapered sidelocks", 24)}
        check_groom_slots({"materials": paint, "parts": [inner, outer]}, slots)
        for parts in ([inner], [inner, outer, outer], [inner, dict(outer, group="face")],
                      [inner, dict(outer, indexCount=0)], [inner, dict(outer, material="a")],
                      [dict(inner, indexCount=18), dict(outer, indexCount=18)]):
            with self.subTest(parts=parts), self.assertRaises(ValueError):
                check_groom_slots({"materials": paint, "parts": parts}, slots)

    @staticmethod
    def ribbon():
        # Constant radius: the diagonal and the true transverse edge have
        # identical lookup rows and must be distinguished geometrically.
        vertices = np.zeros((4, 24), dtype=np.float32)
        radius = np.hypot(.000123, .00052)
        vertices[:, 0] = [-radius, radius, radius, -radius]
        vertices[:, 1] = [0, 0, .002, .002]
        vertices[:, 6] = 1
        vertices[:, 9] = 1
        vertices[:, 7] = vertices[:, 0]
        vertices[:, 12] = [.008, .992, .992, .008]
        vertices[:, 13] = .008 + .984 * .000123 / radius
        return vertices, np.array([[0, 1, 2], [0, 2, 3]])

    def test_transverse_edge_follows_the_exported_frame_even_at_a_reversal(self):
        vertices, faces = self.ribbon()
        check_strand_edges(vertices, faces, "straight")
        vertices[2:, 6:8] *= -1
        check_strand_edges(vertices, faces, "turned")
        vertices[2, 7] *= -1
        with self.assertRaisesRegex(ValueError, "offset"):
            check_strand_edges(vertices, faces, "wrong handedness")

    def test_changed_width_or_lookup_row_and_non_finite_offsets_are_rejected(self):
        for channel, value in ((0, .001), (7, 0.), (7, np.nan), (12, .5), (13, .011)):
            with self.subTest(channel=channel, value=value):
                vertices, faces = self.ribbon()
                vertices[0, channel] = value
                with self.assertRaises(ValueError):
                    check_strand_edges(vertices, faces, "damaged")


class ForelockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.atlas = comb.atlas()

    def test_registered_fibre_colour_relief_and_roughness(self):
        self.assertTrue(np.isfinite(self.atlas).all())
        self.assertGreater(self.atlas.lightness.min(), 0)
        self.assertGreater(self.atlas.roughness.min(), 0)
        self.assertLess(self.atlas.roughness.max(), 1)
        for i in range(comb.LANES):
            with self.subTest(lane=i):
                # Sample the body of the lock, clear of the tapered ends and the UV gutters.
                core = np.s_[550:1480, i * comb.WIDTH + 48:(i + 1) * comb.WIDTH - 48]
                channels = [field[core] for field in (self.atlas.lightness, self.atlas.relief, self.atlas.roughness)]
                steps = [np.diff(channel, axis=1) for channel in channels]
                for channel, across in zip(channels, steps, strict=True):
                    self.assertGreater(across.std(), max(.02, 16 * np.diff(channel, axis=0).std()))
                # Raised fibres catch a brighter, narrower reflection in the same pixels.
                correlation = np.corrcoef([gradient.ravel() for gradient in steps])
                self.assertGreater(correlation[0, 1], .82)
                self.assertLess(correlation[0, 2], -.82)

    def test_a_single_reversed_corner_cannot_hide_in_the_face_average(self):
        triangles = np.array([[[0., 0., 0.], [.002, 0., 0.], [0., .002, 0.]]])
        shading = np.zeros_like(triangles)
        shading[:, :, 2] = 1.
        check_hair_faces(triangles, shading, "test")
        with self.assertRaisesRegex(ValueError, "collapsed"):
            check_hair_faces(triangles * 0., shading, "test")
        shading[0, 0, 2] = -1.
        with self.assertRaisesRegex(ValueError, "1 collapsed or reversed"):
            check_hair_faces(triangles, shading, "test")

    def test_covered_roots_and_separated_tips_on_every_lock(self):
        opacity = self.atlas.coverage
        self.assertEqual(opacity.shape, (comb.SIZE, comb.SIZE))
        self.assertTrue(np.isfinite(opacity).all())
        self.assertGreaterEqual(opacity.min(), 0)
        self.assertLessEqual(opacity.max(), 1)
        # UVs run from the crown down to the brows. The small gutter and two
        # faded ends prevent a neighbour's hair leaking through filtered texels.
        cores = set()
        for i, lock in enumerate(np.hsplit(opacity, comb.LANES)):
            with self.subTest(lane=i):
                self.assertLess(lock[:, [0, -1]].max(), .02)
                centre = lock[:, comb.WIDTH // 4:-comb.WIDTH // 4]
                start, middle, tips, end = np.split(centre, [int(t * comb.SIZE) for t in (.10, .89, .98)])
                self.assertLess(start[0].max(), .01)
                self.assertGreater(middle[comb.SIZE // 3:comb.SIZE // 2].min(), .95)
                self.assertGreater(tips.mean(), .18)
                self.assertLess(tips.mean(), .68)
                self.assertGreater(tips.std(axis=1).mean(), .14)
                self.assertLess(end[-1].max(), .01)
                cores.add(tips.tobytes())
        self.assertEqual(len(cores), comb.LANES)


class SleeveTests(unittest.TestCase):
    @staticmethod
    def sleeve():
        along = np.linspace(0., .58, 68)[:, None]
        angle = np.arange(64) * (np.pi / 32)
        radius = .13 + .04 * np.sin(6 * along)
        return np.stack(np.broadcast_arrays(radius * np.sin(angle), -radius * np.cos(angle), along), axis=2)

    def test_crease_leaves_the_armhole_and_turned_edge_pinned(self):
        cut = self.sleeve()
        for side in "RL":
            with self.subTest(side=side):
                held = cut.copy()
                folds.gather(held, side)
                np.testing.assert_array_equal(held[:5], cut[:5])
                np.testing.assert_array_equal(held[60:], cut[60:])
                np.testing.assert_array_equal(held[:, 16:49], cut[:, 16:49])
                self.assertGreater(np.linalg.norm(held - cut, axis=2).max(), .01)
                for axis in (0, 1):
                    before = np.linalg.norm(np.diff(cut, axis=axis), axis=2)
                    after = np.linalg.norm(np.diff(held, axis=axis), axis=2)
                    self.assertGreater((after / before).min(), .70)
                    self.assertLess((after / before).max(), 1.72)

    def test_an_overturned_corner_cannot_hide_behind_the_other_diagonal(self):
        cut = self.sleeve()
        folded = cut.copy()
        folded[17, 10] = 2 * cut[16, 10] - cut[17, 10]
        with self.assertRaisesRegex(ValueError, "Overturned"):
            folds.check_facing(cut, folded)
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            folds.check_facing(cut, np.zeros_like(cut))

    def test_wind_opens_the_free_corner_but_keeps_the_sewn_and_held_ends(self):
        t = np.linspace(0., np.pi, 68)[:, None]
        angle = np.arange(64) * (np.pi / 32.)
        x = -.019 - .35 * np.sin(t) + .032 * np.sin(angle)
        y = -.34 - .032 * np.cos(angle)
        z = 1.391 - .48 * np.sin(t) + .03 * np.cos(t)
        cut = np.stack(np.broadcast_arrays(x, y, z), axis=2)
        original = cut.copy()
        opened = folds.fan(cut)
        np.testing.assert_array_equal(cut, original)
        np.testing.assert_array_equal(opened[[0, -1]], original[[0, -1]])
        self.assertLess(opened[35, :, 0].min(), original[35, :, 0].min() - .04)
        folds.check_panels(opened, "free sleeve")
        folds.check_facing(original, opened)

        # Even when the underarm is low enough for the wind field to be
        # nonzero there, neither the stitched cap nor the cuff may move.
        low = cut - (.235, 0., .217)
        wing = folds.fan(low)
        np.testing.assert_array_equal(wing[0], low[0])
        np.testing.assert_array_equal(wing[-4:], low[-4:])
        self.assertGreater(np.linalg.norm(wing - low, axis=2).max(), .08)
        with self.assertRaisesRegex(ValueError, "Collapsed"):
            folds.fan(np.zeros_like(low))

    def test_panel_winding_includes_the_closing_seam_without_a_reference_pose(self):
        rings = self.sleeve()
        folds.check_panels(rings, "hem")
        rings[7, 0] = rings[7, -1] + .25 * (rings[7, -1] - rings[7, 0])
        with self.assertRaisesRegex(ValueError, "Twisted panel in hem"):
            folds.check_panels(rings, "hem")

    def test_left_and_right_brocade_grow_with_the_cut_and_leave_a_gutter(self):
        cut = self.sleeve()[:56, :53]
        charts = [damask.coordinates(cut, i) for i in range(2)]
        for i, chart in enumerate(charts):
            self.assertTrue((np.diff(chart[:, :, 0], axis=1) > 0).all())
            self.assertTrue((np.diff(chart[:, :, 1], axis=0) > 0).all())
            np.testing.assert_allclose(chart[0, 0], [damask.MARGIN, .5 * i + damask.MARGIN])
        self.assertGreater((charts[1][..., 1].min() - charts[0][..., 1].max()) * damask.SIZE, 32)
        cut[31, 2] = cut[31, 3]
        with self.assertRaisesRegex(ValueError, "Pinched"):
            damask.coordinates(cut, 1)


class LoomTests(unittest.TestCase):
    def test_all_dyes_and_embroidery_are_distinct_and_encodable(self):
        self.assertEqual(FABRICS.keys(), TRAVEL_DYES.keys())
        self.assertEqual(len(set(TRAVEL_DYES.values())), 6)
        pigments = set()
        for name in FABRICS:
            with self.subTest(name=name):
                base, height, rough = yardage(name, 256)
                pigments.add(base.tobytes())
                self.assertEqual(base.shape, (256, 256, 3))
                self.assertEqual(height.shape, (256, 256))
                self.assertEqual(rough.shape, height.shape)
                for field in (base, rough):
                    self.assertTrue(np.isfinite(field).all())
                    self.assertGreaterEqual(field.min(), 0)
                    self.assertLessEqual(field.max(), 1)
                self.assertGreater(np.ptp(rough), .06)
                self.assertGreater(np.ptp(height), .5)
                np.testing.assert_allclose(np.linalg.norm(slope(height), axis=-1), 1, atol=1.e-6)
        self.assertEqual(len(pigments), len(FABRICS))

    def test_thread_wraps_over_both_seams(self):
        first = Needle(128)
        second = Needle(128)
        crossing = np.array([[-53., -17.], [-21., 12.], [82., -9.]])
        first.sew(crossing, 5.2)
        second.sew(crossing + 1000, 5.2)
        np.testing.assert_allclose(first.relief, second.relief, atol=1.e-6)
        upper, lower = first.relief[0], first.relief[-1]
        left, right = first.relief[:, 0], first.relief[:, -1]
        self.assertTrue(all(edge.max() > 0 for edge in (left, right, upper, lower)))

    def test_normal_map_increases_v_upward_and_wraps(self):
        a = np.zeros((7, 9))
        a[0, -1] = 1.
        n = slope(a)
        self.assertGreater(n[0, 0, 0], 0)
        self.assertGreater(n[-1, -1, 1], 0)
        self.assertLess(n[1, -1, 1], 0)
        np.testing.assert_array_equal(n[2, 2], [0, 0, 1])
        np.testing.assert_array_equal(slope(np.roll(a, 2, axis=0)), np.roll(n, 2, axis=0))

    def test_travel_linen_has_no_silk_border(self):
        base, height, rough = linen(256)
        self.assertTrue((rough > .62).all())
        self.assertLess(np.ptp(base.mean(axis=(1, 2))), .049)
        self.assertGreater(np.std(height), .04)
        self.assertLess(np.mean(np.ptp(base, axis=-1)), .03)

    def test_taper_can_be_reversed_exactly(self):
        positions = np.linspace(-1, 2, 100)
        fade = smooth(.2, .9, positions)
        self.assertEqual((fade[0], fade[-1]), (0, 1))
        np.testing.assert_allclose(1 - fade, smooth(.9, .2, positions), atol=1.e-14)


class RainTests(unittest.TestCase):
    def test_wet_silt_does_not_depend_on_atlas_order_or_chart_size(self):
        x, z = np.meshgrid(np.linspace(-63, 63, 113), np.linspace(-81, 47, 137))
        x, z = x.ravel(), z.ravel()
        colour, depth = weather(x, z)
        indices = np.random.default_rng(14).permutation(len(x))[:331]
        small_colour, small_depth = weather(x[indices], z[indices])
        np.testing.assert_array_equal(colour[indices], small_colour)
        np.testing.assert_array_equal(depth[indices], small_depth)
        self.assertTrue(np.isfinite(depth).all())
        self.assertGreater(depth.max(), .4)
        self.assertEqual(depth[(np.abs(x) < 17) & (z < -35)].max(), 0.)
        self.assertTrue(np.isfinite(colour).all())
        self.assertTrue(np.all((colour > 0) & (colour <= 1)))
        self.assertLess(colour[(x < -27) & (z < -18)].min(), .55)
        self.assertLess(colour[(x > 28) & (z < -18)].min(), .65)
        np.testing.assert_allclose(colour[(np.abs(x) < 4) & (np.abs(z) < 4)], 1, atol=.0008)

    def test_droplets_keep_their_slope_on_a_skew_chart_and_never_wrap_over_a_seam(self):
        y, x = np.mgrid[-4:5, -4:5]
        for skew in (0., .121, -.077):
            points = np.stack((.11 * x - skew * y, -.31 * y, np.zeros_like(x)), axis=2)
            depth = .4 + .14 * points[:, :, 0] - .045 * points[:, :, 1]
            depth[[0, -1]] = 0
            depth[:, [0, -1]] = 0
            field = water_normal(depth, points)
            expected = np.array([-.14, .045, 1.])
            np.testing.assert_allclose(field[4, 4], expected / np.linalg.norm(expected), atol=1.e-7)
            points[4, 5] = np.nan
            np.testing.assert_array_equal(water_normal(depth, points)[4, 4], [0., 0., 1.])
            depth[0, 4] = 1.
            with self.assertRaises(ValueError):
                water_normal(depth, points)

    def test_sediment_is_continuous_across_integer_and_wrap_boundaries(self):
        cells = np.random.default_rng(71).uniform(-1, 1, size=(8, 8))
        x = np.arange(-9, 10)
        y = np.linspace(-5, 5, len(x))
        field = sediment(x, y, cells, 1)
        np.testing.assert_allclose(field, sediment(x - 1.e-7, y, cells, 1), atol=1.e-12)
        np.testing.assert_allclose(field, sediment(x + 8, y - 8, cells, 1), atol=1.e-12)


class PackedDataTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.directory = Path(scratch.name)

    def test_rejects_modified_bytes_at_the_same_length(self):
        path = self.directory / "layer"
        path.write_bytes(b"weft")
        info = {"path": path.name, "sizeBytes": 4, "sha256": sha256(path)}
        verify_file(self.directory, info)
        path.write_bytes(b"warp")
        with self.assertRaisesRegex(ValueError, "Stale"):
            verify_file(self.directory, info)

    def test_rejects_outside_references(self):
        for path in ("../layer", "/outside", "folder/layer"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "local file"):
                verify_file(self.directory, {"path": path})

    def test_frown_requires_both_brow_bases_and_individual_hairs(self):
        index = self.directory / "expression_normals.json"
        data = self.directory / "expression_normals.bin"
        count = 0
        table = {}
        for name, channels in expression.CHANNELS.items():
            offsets = {channel: 12 * (count + i) for i, channel in enumerate(("Basis", *channels))}
            table[name.replace(" ", "_")] = {"points": 1, "offsets": offsets}
            count += len(offsets)
        data.write_bytes(np.tile(np.array([0., 0., 1.], dtype="<f4"), (count, 1)).tobytes())
        index.write_text(json.dumps(table))
        checked, _ = normal_domain(self.directory, "expression")
        self.assertEqual(checked, table)
        for name in ("Brush_brow_R", "Brush_brow_L", "Sable_eyebrows"):
            altered = json.loads(json.dumps(table))
            offsets = altered[name]["offsets"]
            offsets["Speak"] = offsets.pop("Pain")
            index.write_text(json.dumps(altered))
            with self.assertRaisesRegex(ValueError, "portrait normal channels"):
                normal_domain(self.directory, "expression")

    def test_rejects_overlaps_gaps_and_incomplete_normals(self):
        table = {f"coat{i}": {"points": 1, "offsets": {"Basis": i * 24, "Inhale": i * 24 + 12}} for i in range(5)}
        index = self.directory / "forest_normals.json"
        data = self.directory / "forest_normals.bin"
        basis = np.tile(np.asarray([0, 0, 1], dtype="<f4"), (10, 1))
        data.write_bytes(basis.tobytes())
        index.write_text(json.dumps(table))
        checked, normals = normal_domain(self.directory, "forest")
        self.assertEqual(checked, table)
        np.testing.assert_array_equal(normals, basis)
        for wrong in (12, 36):
            table["coat1"]["offsets"]["Basis"] = wrong
            index.write_text(json.dumps(table))
            with self.assertRaisesRegex(ValueError, "Gap or overlap"):
                normal_domain(self.directory, "forest")
        index.write_text(json.dumps(checked))
        data.write_bytes(basis.tobytes()[:-1])
        with self.assertRaisesRegex(ValueError, "Truncated"):
            normal_domain(self.directory, "forest")
        basis[3, 1] = np.nan
        data.write_bytes(basis.tobytes())
        with self.assertRaisesRegex(ValueError, "Invalid morph normals"):
            normal_domain(self.directory, "forest")


if __name__ == "__main__":
    unittest.main()
