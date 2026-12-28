"""Rig-space, correspondence and packing regressions for the closing eyelid."""

import unittest

import numpy as np

from wanqing import lid_contact, stage_face


class ClosingTests(unittest.TestCase):
    def test_tearduct_and_outer_fold_conserve_the_bind_midline_and_rest_pose(self):
        rest = .001 * np.array([
            [18.5, -94., 1552.6], [18.5, -94., 1556.9],
            [32., -98., 1561.], [46., -92., 1560.],
            [31., -98., 1581.], [28., -96., 1528.], [31., -48., 1551.], [0., -99., 1550.],
        ])
        closed = rest + np.array([0., 0., -.005])
        before, after = rest.copy(), closed.copy()
        delta = lid_contact.closing_offset(rest, closed)
        np.testing.assert_array_equal(rest, before)
        np.testing.assert_array_equal(closed, after)
        mirror = np.array([-1., 1., 1.])
        np.testing.assert_allclose(lid_contact.closing_offset(rest * mirror, closed * mirror), delta * mirror)
        self.assertLess(delta[1, 0], -.001)
        self.assertLess(delta[2, 1], -.0015)
        self.assertGreater(delta[3, 0], .0005)
        np.testing.assert_array_equal(delta[4:], 0)

    def test_each_tapered_lash_follows_its_own_root_without_stretch(self):
        roots = np.array([[.022, -.098, 1.56], [.031, -.099, 1.561]])
        strands = np.broadcast_to(roots[:, None, None, :], (2, 8, 2, 3)).copy()
        strands[:, :, :, 1] -= np.linspace(0, .009, 8)[:, None]
        strands[:, :, :, 0] += np.array([-.0004, .0004])
        start = strands.reshape(-1, 3)
        end = start + [0., 0., -.007]
        offset = lid_contact.lash_offset(start, end, 8).reshape(2, 16, 3)
        np.testing.assert_array_equal(np.diff(offset, axis=1), 0)
        self.assertGreater(np.linalg.norm(offset[0, 0] - offset[1, 0]), .0005)
        with self.assertRaisesRegex(ValueError, "lash correspondence"):
            lid_contact.lash_offset(start[:-1], end[:-1], 8)
        with self.assertRaisesRegex(ValueError, "blink correspondence"):
            lid_contact.closing_offset(start, end[1:])

    def test_closure_roll_has_a_mirrored_shelf_and_preserves_remote_skin(self):
        closed = .001 * np.array([
            [28., -102., 1551.31], [28., -100., 1551.31],
            [48., -94., 1556.61], [48., -92., 1556.61],
            [17., -95.327, 1552.31], [9., -102., 1548.], [38., -107., 1571.],
        ])
        initial = closed.copy()
        delta = lid_contact.margin_roll(closed)
        np.testing.assert_array_equal(initial, closed)
        np.testing.assert_allclose(delta, lid_contact.margin_roll(closed * [-1., 1., 1.]))
        np.testing.assert_array_less(delta[[0, 2]], 0)
        np.testing.assert_array_less(0, delta[[1, 3, 4]])
        np.testing.assert_array_equal(delta[5:], 0)
        self.assertLess(delta[4], .0001)

    def test_upper_lashes_rotate_as_rigid_strips_about_each_root(self):
        # One near the tear duct and another at the outer corner, with a curl.
        roots = np.array([[.022, -.098, 1.56], [.042, -.099, 1.561]])
        t = np.linspace(0., 1., 8)[:, None]
        strips = np.broadcast_to(roots[:, None, None, :], (2, len(t), 2, 3)).copy()
        strips[:, :, :, 0] += (.0004 - .0003 * t) * np.array([-1., 1.])
        strips[:, :, :, 1] -= .009 * t
        strips[:, :, :, 2] += .003 * t * t
        start = strips.reshape(-1, 3)
        shut = start - [0., 0., .007]
        turned = lid_contact.turn_lashes(start, shut, len(t))
        mirror = [-1., 1., 1.]
        opposite = lid_contact.turn_lashes(start * mirror, shut * mirror, len(t))
        np.testing.assert_allclose(opposite, turned * mirror, atol=1.e-15)
        before = shut.reshape(2, -1, 3)
        after = turned.reshape(before.shape)
        self.assertLess(after[0, -1, 2], before[0, -1, 2] - .0009)
        self.assertGreater(after[1, -1, 0], before[1, -1, 0] + .003)
        np.testing.assert_allclose(after[:, :2].mean(axis=1), roots - [0., 0., .007], atol=1.e-15)

        def distances(points):
            return np.linalg.norm(points[:, :, None] - points[:, None], axis=3)

        np.testing.assert_allclose(distances(after), distances(before), rtol=0., atol=5.e-16)

    def test_short_range_occlusion_cannot_erase_a_distant_shadow(self):
        field = np.linspace(0, 1, 21)
        base, opened, moved = np.meshgrid(field, field, field)
        change = stage_face.local_shadow(base, opened, moved)
        closed = base + change
        self.assertTrue(np.all(closed >= -1.e-14) and np.all(closed <= 1. + 1.e-14))
        self.assertTrue(np.all((moved - opened) * change >= 0.))
        np.testing.assert_array_equal(stage_face.local_shadow(base, opened, opened), 0)
        # Half the light is already blocked by the hair above the eye.
        # Opening a previously half-closed crease can only return one quarter.
        self.assertAlmostEqual(float(stage_face.local_shadow(.75, .5, 0)), -.25)
        self.assertAlmostEqual(float(stage_face.local_shadow(.75, .5, 1)), .25)
        with self.assertRaisesRegex(ValueError, "occlusion"):
            stage_face.local_shadow(.5, 0., np.nan)

    def test_rotation_is_shortest_and_preserves_a_seam(self):
        source = np.array([[1., 0., 0.], [0., 1., 0.]])
        target = np.array([[0., 1., 0.], [0., 1., 0.]])
        np.testing.assert_allclose(stage_face.swing_between(source, target), [[0, 0, np.pi / 2], [0, 0, 0]])
        with self.assertRaisesRegex(ValueError, "rotation"):
            stage_face.swing_between(source, -source)

    def test_signed_frames_are_independently_bounded_in_both_skin_charts(self):
        part = {"id": stage_face.FACE + "_0"}
        with self.assertRaisesRegex(ValueError, "Missing"):
            stage_face.verify_closure(part, 100)
        frames = np.full((100, 2, 4), 500, dtype="<i2")
        part["closure"] = stage_face.packet(frames)
        stage_face.verify_closure(part, 100)
        with self.assertRaisesRegex(ValueError, "Damaged"):
            stage_face.verify_closure(part, 101)
        part["closure"]["sha256"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "Damaged"):
            stage_face.verify_closure(part, 100)
        for value in (-32_768, 10_001, 0):
            frames[:, 1, 3] = value
            part["closure"] = stage_face.packet(frames)
            with self.assertRaisesRegex(ValueError, "Invalid"):
                stage_face.verify_closure(part, 100)
        frames[:, 1, :] = 30000, 30000, 0, -500
        part["closure"] = stage_face.packet(frames)
        with self.assertRaisesRegex(ValueError, "Invalid"):
            stage_face.verify_closure(part, 100)
        part["id"] = "Teeth_0"
        with self.assertRaisesRegex(ValueError, "Stray"):
            stage_face.verify_closure(part, 100)
