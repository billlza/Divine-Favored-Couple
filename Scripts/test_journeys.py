"""Negative controls for chapter presentation and swept walking volumes."""

from base64 import b64decode, b64encode
import copy
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from verify_journeys import (
    check_sublayer,
    check_chapter_sources,
    check_source_run,
    published_readers,
    check_motion,
    check_grade,
    check_landing,
    check_soles,
    validate_lighting,
    validate_inspections,
    validate_replay,
    replay_lengths,
    material_assignments,
    verify_coat,
    verify_cultivation,
    verify_star_chart,
    verify_sight_threads,
    verify_aperture,
    verify_lamp,
)
from arena_reflection import pyramid, validate_reflection
from arena_clearance import lock_layout, require_clear, wind_envelope
from clearance import check_blade_support, check_static, check_terrain, frames, sweep
from filaments import pack_strips, share_normals, strand_scale, verify_strips
from drape_checks import check_bows, check_flight, check_poses, check_rise, check_steps
from swatches import draw_ranges, palette, verify_drift
from sightlines import moving_foreground, visible_sample_count


def scene():
    track = dict(
        name="Wrist",
        pivot=[0.0, 1.0, -2.0],
        samples=[[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0], [4.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0]],
    )
    return dict(
        parts=[dict(track=0, anchor="sequence", firstIndex=0, indexCount=3)],
        motion=dict(fps=24, radius=4.0, focus=[0.0, 1.0, -2.0], still=0, tracks=[track]),
    )


class ReliefTests(unittest.TestCase):
    def test_sight_threads_keep_all_recipients_and_dim_at_the_tips(self):
        strands = np.zeros((3, 23, 49, 5, 6), dtype="f")
        for i, (x, z) in enumerate(((7.17, 2.317), (6.317, .077), (7.33, -2.133))):
            strands[i, ..., 0] = x
            strands[i, ..., 2] = z
        strands[..., 4] = np.linspace(0, 1, 5)
        strands[..., 5] = np.linspace(0, 1, 49)[:, None]
        strands[..., 1] = 20 + 2 * strands[..., 5]
        points = strands.reshape(-1, 6)
        verify_sight_threads("spirit_sight", points)
        with self.assertRaisesRegex(ValueError, "missing threads"):
            verify_sight_threads("spirit_sight", points[1:])
        strands[2, ..., 5] = 1 - strands[2, ..., 5]
        with self.assertRaisesRegex(ValueError, "reversed"):
            verify_sight_threads("spirit_sight", points)
        strands[1, ..., 4] = 0.5
        with self.assertRaisesRegex(ValueError, "cross section"):
            verify_sight_threads("spirit_sight", points)

    def test_water_stays_below_the_peaks(self):
        track = {"name": "Hologram | range", "pivot": [4., 25.7, -.1]}
        mesh = np.zeros((5, 8), dtype="f")
        mesh[:, 4] = [.017, .017, .1, .49, 1.03]
        mesh[:, 1] = mesh[:, 4] + track["pivot"][1]
        mesh[:, 5] = [1., .91, .39, .0, .0]
        verify_star_chart("star_chart", track, mesh)
        mesh[:, 5] = 1 - mesh[:, 5]
        with self.assertRaisesRegex(ValueError, "water coverage"):
            verify_star_chart("star_chart", track, mesh)
        mesh[:, 5] = 1 - mesh[:, 5]
        mesh[1, 4] += .03
        with self.assertRaisesRegex(ValueError, "relief heights"):
            verify_star_chart("star_chart", track, mesh)


class ArenaReflectionTests(unittest.TestCase):
    def setUp(self):
        self.surface = np.zeros((128, 256, 4))
        self.surface[53:] = [.31, .15, .08, 1.]
        self.surface[64:68, :12, 0] = 1.8

    def packet(self):
        levels = list(pyramid(self.surface))
        data = b"".join(v.tobytes() for v in levels)
        return {"center":[0., 2.725, -25.13], "radius":31., "radiance":b64encode(data).decode("ascii")}

    def test_filters_the_longitude_seam_without_tiling_the_sky_below_the_sand(self):
        validate_reflection(self.packet())
        mip = list(pyramid(self.surface))[1]
        self.assertGreater(mip[33, -1, 0], .31)
        np.testing.assert_array_equal(mip[0, :, 3], 0)
        np.testing.assert_array_equal(mip[-1, :, 3], 1)

    def test_rejects_reversed_poles_broken_levels_and_invalid_radiance(self):
        packet = self.packet()
        with self.assertRaisesRegex(ValueError, "size"):
            validate_reflection(dict(packet, radiance=packet["radiance"][:-12]))
        data = bytearray(b64decode(packet["radiance"]))
        data[-8:-6] = b"\0\0"
        with self.assertRaisesRegex(ValueError, "mip chain"):
            validate_reflection(dict(packet, radiance=b64encode(data)))
        self.surface = self.surface[::-1]
        with self.assertRaisesRegex(ValueError, "Inverted"):
            validate_reflection(self.packet())
        self.surface[0, 1, 2] = np.nan
        with self.assertRaisesRegex(ValueError, "pixel"):
            validate_reflection(self.packet())


class HeadFittingTests(unittest.TestCase):
    def setUp(self):
        self.rim = np.array([[[0., 0., 0.], [.006, 0., 0.], [0., .006, 0.]]])

    def test_coplanar_corners_do_not_contact_across_the_diagonal(self):
        other = .0061 - self.rim
        other[:, :, 2] = 0
        require_clear(self.rim, other, "gap")
        with self.assertRaisesRegex(ValueError, "Silver fitting: seam"):
            require_clear(self.rim, other - [.0001, .0001, 0.], "seam")

    def test_edge_piercing_the_rim_with_all_vertices_outside_is_blocked(self):
        hair = np.array([[[.002, .001, -.001], [.002, .001, .001], [.012, .001, 0.]]])
        with self.assertRaisesRegex(ValueError, "mask triangle 0"):
            require_clear(self.rim, hair, "strand")

    def test_a_clear_rest_pose_can_fail_inside_the_wind_range(self):
        hair = self.rim + [0., 0., .0006]
        require_clear(self.rim, hair, "still")
        travel = np.zeros_like(hair)
        travel[0, 0, 2] = .0007
        with self.assertRaisesRegex(ValueError, "Silver fitting: gust"):
            require_clear(self.rim, hair, "gust", travel)

    def test_mask_pressure_keeps_the_root_pinned_and_leaves_the_free_tip_outside(self):
        points = np.array([[0., 1.628, -.05], [.026, 1.558, -.10], [0., 1.47, -.1]])
        center, bounds = wind_envelope(points, np.array([1.54, 1.558, 1.47]), np.zeros(3))
        np.testing.assert_array_equal(center[0], points[0])
        np.testing.assert_array_equal(bounds[0], 0)
        self.assertGreater(bounds[1, 0], 0)
        self.assertLess(bounds[1, 0], .001)
        self.assertAlmostEqual(bounds[2, 0], .008)

    def test_each_lock_keeps_its_own_tip_and_the_inner_lining_has_no_guide(self):
        points = np.zeros((7, 24))
        points[:, 1] = [1.56, 1.58, 1.57, 1.56, 1.48, 1.53, 1.52]
        points[1, 13] = .99
        cells = np.array([[2, 1, 0], [4, 6, 5], [2, 0, 3]])
        tips, lining = lock_layout(points, cells, False)
        np.testing.assert_array_equal(lining, [False, True, False])
        np.testing.assert_array_equal(tips[:4], 1.56)
        self.assertTrue(np.isnan(tips[4:]).all())
        fine, veil = lock_layout(points, cells, True)
        np.testing.assert_array_equal(fine[4:], 1.48)
        self.assertFalse(veil.any())

    def test_short_temple_fan_is_not_part_of_the_inner_veil(self):
        points = np.zeros((6, 24))
        points[:, 1] = 1.56
        points[:, 2] = -0.09
        # The fan starts below the part. Neither component has a wind
        # guide, but only the cropped lane belongs to the lining.
        points[:, 13] = [0.72, 0.015, 0.007, 0.72, 0.015, 0.95]
        tips, lining = lock_layout(points, np.array([[5, 3, 4], [0, 2, 1]]), False)
        self.assertTrue(np.isnan(tips).all())
        np.testing.assert_array_equal(lining, [False, True])

    def test_uncovered_locks_need_the_whole_gust_clearance(self):
        points = self.rim[0] + [0., 1.56, -0.09]
        tips = np.full(3, 1.56)
        fixed = self.rim + [0.007, 1.56, -0.09]
        center, bounds = wind_envelope(points, tips, np.zeros(3))
        require_clear(fixed, center[None], "silver", bounds[None])
        center, bounds = wind_envelope(points, tips, np.zeros(3), silver=False)
        with self.assertRaisesRegex(ValueError, "Brow fitting: gust, lining triangle 0"):
            require_clear(fixed, center[None], "gust", bounds[None], surface="Brow fitting", obstacle="lining")


class WeatherTests(unittest.TestCase):
    def test_fitted_costumes_cannot_take_uv_wind_from_a_curtain(self):
        fabric = dict(journeySurface="fittedSilk")
        doc = dict(parts=[dict(material=0, anchor="sequence", track=4)], materials=[fabric],
                   instances=[dict(part=0, matrix=np.eye(4).ravel().tolist())])
        material_assignments("yaochi_elixir", doc)
        for finish in ("silk", "flags"):
            fabric["journeySurface"] = finish
            with self.subTest(finish=finish), self.assertRaisesRegex(ValueError, "ambient wind"):
                material_assignments("yaochi_elixir", doc)
            material_assignments("yaochi_elixir", dict(doc, parts=[dict(material=0)]))
        material_assignments("thunder_prison", doc)


    def test_independent_triangles_allow_different_seeds(self):
        uv = np.repeat([[[0.0, 1.0]], [[0.35, 0.51]]], 3, axis=1)
        verify_drift("ash", uv)
        for component in (0, 1):
            with self.subTest(component=component), self.assertRaisesRegex(ValueError, "triangle 1"):
                split = uv.copy()
                split[1, 2, component] += 0.001
                verify_drift("ash", split)

    def test_rejects_projected_or_missing_weather_coordinates(self):
        for value in (-0.1, 1.01, np.inf, np.nan):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "seeds"):
                verify_drift("ash", np.full((1, 3, 2), value))
        for shape in ((0, 3, 2), (1, 2, 2), (3, 2), (1, 3, 3)):
            with self.subTest(shape=shape), self.assertRaisesRegex(ValueError, "triangles"):
                verify_drift("ash", np.zeros(shape))


class FilamentTests(unittest.TestCase):
    def setUp(self):
        self.triangles = np.array([[0, 1, 3], [3, 2, 0]])
        self.guide = np.zeros((4, 13))
        self.guide[:, 4] = [-0.001, 0.001, -0.0003, 0.0003]
        self.guide[:, 0] = self.guide[:, 4]
        self.guide[:, 1] = [0, 0, .04, .04]
        self.guide[:, 5] = [0, 0, 1, 1]
        self.guide[:, 8] = 1
        self.guide[:, 12] = [0.9, 0.9, 0.37, 0.37]

    def test_scaled_character_preserves_signed_radius_in_world_metres(self):
        rotation = np.array([[0.,-1.,0.], [1.,0.,0.], [0.,0.,1.]])
        self.assertEqual(strand_scale(rotation), 1)
        linear = .791 * rotation
        points = self.guide.copy()
        points[:, :3] = points[:, :3] @ linear.T
        points[:, 6:9] = points[:, 6:9] @ np.linalg.inv(linear)
        with self.assertRaisesRegex(ValueError, "authored hair width"):
            pack_strips(points, self.triangles)
        points[:, 4] *= strand_scale(linear)
        packed = pack_strips(points, self.triangles)
        centres = packed[:, :3] - packed[:, 4:5] * packed[:, 6:9]
        np.testing.assert_allclose(centres[::2], centres[1::2], atol=1e-8)
        np.testing.assert_allclose(packed[:, 4], .791 * self.guide[:, 4])
        np.testing.assert_array_equal(packed[:, 5], self.guide[:, 5])
        for bad in (np.diag([1, .8, 1]), np.diag([-1, 1, 1]), np.zeros((3, 3)),
                    np.array([[1., .04, 0.], [0.,1.,0.], [0.,0.,1.]])):
            with self.assertRaises(ValueError):
                strand_scale(bad)

    def test_export_keeps_atlas_and_each_center(self):
        original = self.guide.copy()
        packed = pack_strips(self.guide, self.triangles)
        np.testing.assert_array_equal(self.guide, original)
        np.testing.assert_array_equal(original[:, :6], packed[:, :6])
        axis = packed[:, 6:9]
        center = packed[:, :3] - packed[:, 4:5] * axis
        np.testing.assert_array_equal(center[::2], center[1::2])
        np.testing.assert_allclose(packed[:, 9:12], np.tile([.5, 1, .5], (4, 1)))
        pigment = packed[:, 9:].astype("<f2")
        verify_strips(packed[:, :8], pigment, self.triangles)
        pigment[1, 2] = .513
        with self.assertRaises(ValueError):
            verify_strips(packed[:, :8], pigment, self.triangles)

    def test_reversed_width_and_parallel_tangent_do_not_share_the_shader_centre(self):
        packed = pack_strips(self.guide, self.triangles)
        pigment = packed[:, 9:].astype("<f2")
        shape = packed[:, :8].copy()
        shape[:, 6] = -1
        with self.assertRaises(ValueError):
            verify_strips(shape, pigment, self.triangles)
        pigment[:, :3] = (1, .5, .5)
        with self.assertRaises(ValueError):
            verify_strips(packed[:, :8], pigment, self.triangles)

    def test_corner_roundoff_is_not_a_second_hair(self):
        edges = self.guide[self.triangles.ravel()].astype("<f4")
        edges[3, 7] += 6e-8
        self.assertFalse(np.array_equal(edges[2], edges[3]))
        share_normals(edges)
        np.testing.assert_array_equal(edges[2], edges[3])
        edges[3, 7] += .03
        with self.assertRaises(ValueError):
            share_normals(edges)

    def test_rejects_detached_edges_and_twisted_frames(self):
        for point, slot, value in [(1, 0, .0017), (2, 4, .0003), (3, 5, .9), (0, 8, -1)]:
            source = self.guide.copy()
            source[point, slot] = value
            with self.assertRaises(ValueError):
                pack_strips(source, self.triangles)


class ReplayTests(unittest.TestCase):
    def test_the_camera_and_cast_share_the_same_clock(self):
        a = [0, 1.3, 0, 1, 1.27, -5, 30]
        b = [0.01, 1.3, 0, 1, 1.27, -5, 31]
        note = "ruins.cells"
        item = dict(dialogue=note, radius=1.5, position=dict(x=0,y=1,z=0))
        doc = dict(motion=dict(tracks=[dict(samples=[[],[]])]))
        with self.assertRaisesRegex(ValueError, "camera"):
            validate_replay("ruins", doc, [item])
        doc["replays"] = [dict(note=note, samples=[a,b])]
        validate_replay("ruins", doc, [item])
        for bad in ([a], [a,a,b], [a, [*b[:6], 33]], [a,[.21,*b[1:]]], [a, [0, 1, 0, 0, 2, 0, 30]],
                    [a,[0, 1, 0, -1, 1, 4, 30]], [[0,0,0,0,50,.5,29],[0,0,0,0,50,-1.5,29]]):
            with self.subTest(samples=bad):
                with self.assertRaises(ValueError):
                    validate_replay("ruins", dict(doc, replays=[dict(note=note,samples=bad)]), [item])
        with self.assertRaisesRegex(ValueError, "prompt"):
            validate_replay("sect_standoff", doc, [item])
        with self.assertRaisesRegex(ValueError, "unbound"):
            validate_replay("blood_kiln", doc, [item])
        with self.assertRaisesRegex(ValueError, "station"):
            validate_replay("ruins", doc, [])


    def test_the_two_tomb_lenses_share_exactly_one_frame(self):
        notes = ("sword_tomb.request", "sword_tomb.startle")
        items = [dict(dialogue=n, radius=1.5, position=dict(x=x, y=1, z=0)) for n,x in zip(notes,(0,35),strict=True)]
        a = dict(note=notes[0], samples=[[0, 1.3, 0, 1, 1.27, -5, 30]] * 178)
        b = dict(note=notes[1], samples=[[35, 1.3, 0, 36, 1.27, -5, 30]] * 304)
        doc = dict(motion=dict(tracks=[dict(samples=[[]] * 481)]))
        validate_replay("sword_tomb", dict(doc, replays=[a,b]), items)
        for bad in ([a], [a,a], [a,b,b], [b,a], [a,dict(b,samples=b["samples"][1:])],
                    [dict(a, samples=a["samples"]+[a["samples"][0]]), dict(b, samples=b["samples"][1:])],
                    [a,dict(b, samples=[a["samples"][-1]] * 304)]):
            with self.assertRaises(ValueError):
                validate_replay("sword_tomb", dict(doc, replays=bad), items)


class MaterialTableTests(unittest.TestCase):
    def setUp(self):
        self.first = dict(name="jade", roughness=0.22, texture="jade.jpg")
        self.second = dict(self.first, roughness=0.47)

    def test_static_sprigs_share_a_draw_without_moving_animated_vertices(self):
        # Atlas and near foliage may be separated by a different material
        # or a moving joint. Their original indices must stay intact.
        fixed = SimpleNamespace(anchor=None, track=None)
        actor = SimpleNamespace(anchor="sequence", track=0)
        buffers = [np.arange(i, i + 3, dtype="<u4") for i in range(0, 12, 3)]
        sections = [fixed, actor, fixed, fixed]
        table, slots = palette([self.first, self.first, self.second, self.first])
        parts, slices = draw_ranges(sections, slots, buffers)
        np.testing.assert_array_equal(np.concatenate(slices), [0, 1, 2, 9, 10, 11, 3, 4, 5, 6, 7, 8])
        self.assertEqual([(p["firstIndex"], p["indexCount"]) for p in parts], [(0, 6), (6, 3), (9, 3)])
        self.assertEqual(parts[1]["track"], 0)
        self.assertNotIn("track", parts[0])
        instances = [{"part": i, "matrix": np.eye(4).ravel().tolist()} for i in range(len(parts))]
        doc = {"version": 3, "materialBinding": "indexed", "materials": table, "parts": parts, "instances": instances}
        self.assertEqual(material_assignments("grove", doc), [self.first, self.first, self.second])
        with self.assertRaisesRegex(ValueError, "Duplicate actor"):
            draw_ranges([actor, actor], slots[:2], buffers[:2])
        with self.assertRaisesRegex(ValueError, "complete indexed triangles"):
            draw_ranges([fixed], [0], [buffers[0][:-1]])
        with self.assertRaises(ValueError):
            draw_ranges([fixed], [0], buffers)

    def record(self, entries):
        table, indices = palette(material for _,material in entries)
        return dict(version=3, materialBinding="indexed", materials=table,
                    parts=[dict(material=index, track=track, anchor="sequence")
                           for index,(track,_) in zip(indices,entries,strict=True)],
                    instances=[dict(part=i,matrix=np.eye(4).ravel().tolist()) for i in range(len(indices))])

    def test_reuse_keeps_all_draws_and_separate_parameters(self):
        cases = [(j,dict(self.first, name=str(k))) for j in range(7) for k in range(50)]
        cases.append((7, dict(self.second, name="2")))
        record=self.record(cases)
        self.assertEqual(len(record["materials"]),51)
        self.assertEqual(material_assignments("crowd",record), [m for _,m in cases])
        with self.assertRaisesRegex(ValueError,"distinct"):
            palette(dict(self.first,name=str(k)) for k in range(257))
        with self.assertRaisesRegex(ValueError,"assignments"):
            palette(self.first for _ in range(12001))

    def test_cocoon_requires_a_unique_shell_and_paired_currents_on_their_own_joints(self):
        parts = [{"anchor": "sequence", "track": t} for t in (0, 1, 1)]
        joints = [{"name": "Cocoon | " + suffix} for suffix in ("rise", "tail to head")]
        doc = {"motion": {"tracks": joints}, "parts": parts}
        shell = {"journeySurface": "silkVeil", "emission": [0, 0, 0]}
        gold = {"journeySurface": "dragonThread", "emission": [2, .8, .2]}
        red = dict(gold, emission=[1, .1, .03])
        verify_cultivation("soul_bloom", doc, [shell, gold, red])
        with self.assertRaisesRegex(ValueError, "misplaced"):
            verify_cultivation("dragon_lake", doc, [shell, gold, red])
        with self.assertRaisesRegex(ValueError, "distinct"):
            verify_cultivation("soul_bloom", doc, [shell, gold, gold])
        for invalid in [dict(shell, texture="wood.png"), dict(shell, wind=1)]:
            with self.assertRaisesRegex(ValueError, "binding"):
                verify_cultivation("soul_bloom", doc, [invalid, gold, red])
        for wrong in (0, -1, 3, None):
            parts[2]["track"] = wrong
            with self.assertRaisesRegex(ValueError, "binding"):
                verify_cultivation("soul_bloom", doc, [shell, gold, red])

    def test_palette_rejects_missing_reordered_extra_and_duplicate_materials(self):
        entries=[(1,self.first),(1,self.second),(2,self.first),(2,self.second)]
        first=self.record(entries)
        for k,value in (("material",True),("material",-1),("material",2),("material",1),("track",2)):
            changed=copy.deepcopy(first)
            changed["parts"][0][k]=value
            with self.assertRaises(ValueError):
                material_assignments("bad",changed)
        for edit in (lambda d:d.pop("materialBinding"),
                     lambda d:d.update(materialBinding="unsupported"),
                     lambda d:d["materials"].append(dict(name="unused")),
                     lambda d:d["materials"].append(self.first),
                     lambda d:d["instances"][1].update(part=0)):
            changed=copy.deepcopy(first)
            edit(changed)
            with self.assertRaises(ValueError):
                material_assignments("bad",changed)

    def test_inline_contract_still_uses_one_material_per_part(self):
        record=self.record([(1,self.first),(1,self.second)])
        record.pop("materialBinding")
        self.assertEqual(material_assignments("old",record),[self.first,self.second])
        record["parts"][1]["material"]=0
        with self.assertRaisesRegex(ValueError,"inline"):
            material_assignments("old",record)


class ClearanceTests(unittest.TestCase):
    def test_end_labels_and_curve_clearance_match_the_walk_motor(self):
        from book import checked_stations

        start = {"distance": -5., "left": -1., "right": 1., "height": 0.}
        end = dict(start, distance=10.)
        penultimate = dict(start, district="North bank", distance=9.61)
        length, *_ = checked_stations("walk", [start, penultimate, end])
        np.testing.assert_array_equal(length, [-5., 9.61, 10.])
        for middle in (
            dict(penultimate, distance=9.79),
            dict(penultimate, district="  "),
            dict(penultimate, height=.21),
            dict(penultimate, left=.13, right=2.13),
            dict(penultimate, distance=10.),
        ):
            with self.subTest(middle=middle), self.assertRaises(ValueError):
                checked_stations("walk", [start, middle, end])
        with self.assertRaisesRegex(ValueError, "unreachable district"):
            checked_stations("walk", [start, dict(end, district="Beyond the last step")])

    def setUp(self):
        self.profile = SimpleNamespace(name="walk", d=[0.0, 4.0], left=[-1.0, -1.0], right=[1.0, 1.0], z=[0.0, 0.0])
        self.triangle = np.array([[-2.1, 0.43, -2.0], [-1.9, 0.47, -2.0], [-2.0, 1.43, -2.0]])
        self.faces = np.arange(3)

    def test_a_guide_crossing_the_lens_between_ticks_is_detected(self):
        # The camera looks along -Z. The two end poses leave a clear view.
        # At the halfway point only the central ray intersects the sleeve.
        shirt = np.array([[1.87, -.13, -1], [2.13, -.13, -1], [2, .13, -1]])
        doc = scene()
        arm = doc["motion"]["tracks"][0]
        arm["name"] = "Guide | shoulder"
        arm["samples"][1][0] = -4
        angle = [0, 0, 0, 0, 0, -4, 60]
        doc["replays"] = [dict(note="one", samples=[angle, angle])]
        views = list(moving_foreground(doc, shirt, self.faces, ["Guide"]))
        self.assertEqual([int(mask.sum()) for _, _, mask in views], [0, 1, 0])
        self.assertTrue(views[1][2][7])
        with self.assertRaisesRegex(ValueError, "Missing members"):
            list(moving_foreground(doc, shirt, self.faces, ["Guide", "Missing"]))

    def test_the_two_takes_share_the_cast_tick_but_not_the_lens(self):
        shirt = np.array([[-.21, -.21, -1], [.21, -.21, -1], [0, .21, -1]])
        doc = scene()
        track = doc["motion"]["tracks"][0]
        track["name"] = "Guide | chest"
        track["samples"].append([4, 0, 0, 0, 0, 0, 1])
        a = [0, 0, 0, 0, 0, -4, 60]
        b = [4, 0, 0, 4, 0, -4, 60]
        doc["replays"] = [dict(note="one", samples=[a, a]), dict(note="two", samples=[b, b])]
        views = list(moving_foreground(doc, shirt, self.faces, ["Guide"]))
        self.assertEqual([name for name, _, _ in views], ["one"] * 3 + ["two"] * 3)
        self.assertEqual([bool(mask[7]) for _, _, mask in views], [True, False, False, True, True, True])

    def test_study_can_start_inside_a_rock_with_every_corner_outside_the_frustum(self):
        wall = np.array([[-30, -30, -1], [30, -30, -1], [0, 30, -1]])
        aim = ([0,0,0], [0,0,-5], 50)
        for faces in (self.faces, self.faces[::-1]):
            self.assertEqual(visible_sample_count(*aim, wall, faces.reshape(1,3)), 0)
            for move in ([0,0,2], [0,0,-3.7], [31,0,0]):
                self.assertEqual(visible_sample_count(*aim, wall + move, faces.reshape(1,3)), 15)

    def folded(self):
        record = scene()
        record["route"] = "arena_final"
        track = record["motion"]["tracks"][0]
        track["samples"] = [track["samples"][0]] * 3
        track["name"] = "Tang | stride"
        record["vertexCount"] = 3
        targets = np.zeros((3, 4, 4), dtype="<f4")
        targets[:, 1::2, 2] = 1
        targets[:, 0, 0] = 0.4
        targets[:, 2, 0] = 0.25
        record["cloth"] = dict(track=0, firstVertex=0, vertexCount=3, weights=[[0, 0], [1, 0], [0, 1]],
                               targets=b64encode(targets.tobytes()).decode("ascii"))
        return record, targets

    def test_monitor_uses_one_flat_wound_uv_chart_on_the_camera_mount(self):
        record = scene()
        joint = record["motion"]["tracks"][0]
        joint["name"] = "Broadcast | stabilizer"
        joint["pivot"] = [0, 0, 0.00623]
        record["parts"][0].update(material=0,indexCount=6)
        record["materials"] = [dict(journeySurface="handsetGlass")]
        points = np.array([[.072,-.0405,0,0,0,1],[-.072,-.0405,0,0,1,1],
                           [-.072,.0405,0,0,1,0],[.072,.0405,0,0,0,0]])
        ix = np.array([0,1,2,0,2,3])
        verify_aperture("blood_kiln", record, points, ix)
        for invalid in ([0,1,2,0,3,2], [0,1,2,1,2,3], [0,1,2,0,1,2]):
            with self.assertRaises(ValueError):
                verify_aperture("blood_kiln",record,points,np.array(invalid))
        for index,value in ((2,.001),(4,.1),(5,np.nan)):
            warped=points.copy()
            warped[0,index]=value
            with self.assertRaises(ValueError):
                verify_aperture("blood_kiln",record,warped,ix)
        for key,value in (("pivot",[0,0,0]),("name","Palm"),("appearance",[1,2,3,4])):
            broken=copy.deepcopy(record)
            broken["motion"]["tracks"][0][key]=value
            with self.assertRaises(ValueError):
                verify_aperture("blood_kiln",broken,points,ix)

    def test_airborne_folds_follow_two_distinct_actors_and_settle_after_the_stroke(self):
        clock = np.arange(481)
        for trailing, peaks in ((False, (378, 406, 424)), (True, (386, 413, 430))):
            a, b, c = peaks
            def pulse(at):
                return np.maximum(0, 1 - np.abs(clock - at) / 8)

            curve = np.stack((pulse(a) + .2 * pulse(c), pulse(b)), axis=1)
            check_flight(curve, 24, trailing=trailing)
            # Copy only the opponent's first impulse so the rest window
            # is still valid and cannot hide an exchanged pair of actors.
            wrong = curve.copy()
            wrong[:, 0] = pulse(378 if trailing else 386) + .2 * pulse(c)
            with self.assertRaisesRegex(ValueError, "advances"):
                check_flight(wrong, 24, trailing=trailing)
            for tick, value in ((c, [0, 0]), (a, [1, .15]), (b-2, [0, .08]), (479, [.04, 0])):
                broken = curve.copy()
                broken[tick] = value
                with self.assertRaises(ValueError):
                    check_flight(broken, 24, trailing=trailing)

    def test_departure_and_fee_use_disjoint_tracks_and_independent_weights(self):
        record, targets = self.folded()
        record.update(route="roving_healers", vertexCount=6)
        record["parts"].append({"firstIndex": 3, "indexCount": 3, "anchor": "sequence", "track": 1})
        one = np.array([0, .25, .5, .84, 1, 1, .75, .43, .16, 0])
        left = np.stack((one, np.zeros_like(one)), axis=1)
        walk = np.tile(np.concatenate((left, left[:, ::-1])), (6, 1))
        record["cloth"]["weights"] = walk.tolist()

        def assign(field, scale):
            vectors = targets.copy()
            vectors[:, ::2, 0] *= scale
            record[field]["targets"] = b64encode(vectors.tobytes()).decode("ascii")

        assign("cloth", .5)
        record["expression"] = dict(record["cloth"], track=1, firstVertex=3, weights=np.flipud(walk).tolist())
        assign("expression", .033)
        track = record["motion"]["tracks"][0]
        track.update(name="Messenger | stride", samples=[track["samples"][0]] * len(walk))
        record["motion"]["tracks"].append(dict(track, name="Healer | expression"))
        ids = np.arange(6)
        positions = np.column_stack((np.tile(self.triangle, (2, 1)), np.zeros((6, 5))))
        pairs = check_poses(record, ids, positions)
        self.assertEqual(set(pairs), {0, 1})
        np.testing.assert_allclose(pairs[0].weights[9], (1., 0.))
        np.testing.assert_allclose(pairs[1].weights[9], (0., 1.))
        np.testing.assert_allclose(pairs[0].apply(positions[:3, :3], 9)[:, 0], self.triangle[:, 0] + .2)
        np.testing.assert_allclose(pairs[1].apply(positions[3:, :3], 9)[:, 0], self.triangle[:, 0] + .00825)
        for missing in ("cloth", "expression"):
            incomplete = record.copy()
            del incomplete[missing]
            with self.assertRaisesRegex(ValueError, "Missing or unexpected"):
                check_poses(incomplete, ids, positions)
        for overrides in (
            {"firstVertex": 2}, {"track": 0},
            {"targets": record["cloth"]["targets"]}, {"weights": walk[1:].tolist()},
        ):
            with self.assertRaises(ValueError):
                check_poses(dict(record, expression={**record["expression"], **overrides}), ids, positions)
        for foreign in ("yaochi_elixir", "council"):
            with self.assertRaisesRegex(ValueError, "Missing or unexpected"):
                check_poses(dict(record, route=foreign), ids, positions)

    def test_speech_uses_face_scale_without_a_second_hem_transform(self):
        record, targets=self.folded()
        record["route"]="blood_kiln"
        record["expression"]=record.pop("cloth")
        record["motion"]["tracks"][0]["name"]="Broadcast | expression"
        with self.assertRaises(ValueError):
            check_poses(record, self.faces, np.zeros((3,8)))
        targets[:,::2,0]*=.033
        record["expression"]["targets"]=b64encode(targets.tobytes()).decode("ascii")
        pairs=check_poses(record, self.faces, np.column_stack((self.triangle,np.zeros((3,5)))))
        self.assertEqual(set(pairs), {0})
        self.assertLess(np.linalg.norm(pairs[0].gather[0]),.021)
        for foreign in ("sword_tomb", "sect_sendoff", "yaochi_cell", "ascendant_lodge"):
            with self.assertRaises(ValueError):
                check_poses(dict(record, route=foreign), self.faces, np.column_stack((self.triangle, np.zeros((3,8)))))
        with self.assertRaises(ValueError):
            check_poses(dict(record,cloth=record["expression"]), self.faces, np.zeros((3,8)))
        record["motion"]["tracks"][0]["name"]="Tang | stride"
        with self.assertRaises(ValueError):
            check_poses(record, self.faces, np.column_stack((self.triangle,np.zeros((3,5)))))

    def test_moving_fold_sweeps_through_the_gap_between_two_resting_poses(self):
        self.profile.left = [-0.03, -0.03]
        self.profile.right = [0.03, 0.03]
        record, _ = self.folded()
        vertices = np.zeros((3, 8))
        vertices[:, :3] = self.triangle + [1.8, 0, 0]
        self.assertEqual(sweep(self.profile, record, vertices - [0.8,0,0,0,0,0,0,0], self.faces), 5)
        with self.assertRaisesRegex(ValueError, "0.0208s"):
            sweep(self.profile, record, vertices, self.faces)

    def test_malformed_shape_data_and_shared_vertices(self):
        record, targets = self.folded()
        for key, value in [("vertexCount", 2), ("track", 4), ("firstVertex", -1),
                           ("targets", "AAAA"), ("weights", [[0,0],[1, 0.1],[0,1]])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_poses(dict(record, cloth=dict(record["cloth"], **{key: value})), self.faces, np.zeros((3,8)))
        vertices = np.zeros((3,8))
        vertices[:,:3] = self.triangle
        targets[2, 3, 2] = -1
        record["cloth"]["targets"] = b64encode(targets.tobytes()).decode("ascii")
        with self.assertRaisesRegex(ValueError, "normal reverses"):
            check_poses(record, self.faces, vertices)
        record["parts"].append(dict(firstIndex=0,indexCount=3))
        with self.assertRaisesRegex(ValueError, "shares vertices"):
            check_poses(record, self.faces, vertices)

    def test_walking_through_the_screen_requires_a_stop_after_weight_transfer(self):
        curve = np.zeros((409, 2))
        curve[:200, 0] = np.minimum(1, (200-np.arange(200))/32)
        for tick in (217, 227, 237, 247, 294, 304, 314, 324, 334, 344):
            curve[tick-4:tick+5, 1] = 1 - abs(np.arange(-4, 5))/4
        check_rise(curve, 24)
        for i in (178, 232, 264, 348, 379):
            bad = curve.copy()
            bad[i] = (0, 1)
            with self.assertRaises(ValueError):
                check_rise(bad, 24)
        bad = curve.copy()
        bad[213:222] = 0
        with self.assertRaisesRegex(ValueError, "rhythm"):
            check_rise(bad, 24)
        with self.assertRaises(ValueError):
            check_rise(curve[:-1], 24)

    def test_yard_and_stair_require_complete_alternating_fold_cycles(self):
        one = np.array([0, .25, .5, .84, 1, 1, .75, .43, .16, 0])
        left = np.stack((one, np.zeros_like(one)), axis=1)
        right = left[:, ::-1]
        pair = np.concatenate((left, right))
        for steps in (12, 18, 32):
            walk = np.tile(pair, (steps//2, 1))
            check_steps(walk, 24, steps)
            with self.assertRaises(ValueError):
                check_steps(walk, 24, steps-1)
        simultaneous = pair.copy()
        simultaneous[2, 1] = .13
        for bad in (np.vstack((left,left)),np.vstack((right,left)),np.delete(pair,2,axis=0),simultaneous):
            with self.assertRaises(ValueError):
                check_steps(bad,24,2)

    def test_bows_have_weight_on_the_knees_before_and_after_each_contact(self):
        def curve(count=3, hold=8, recover=True):
            low, high, start = (0., 1.), (1., 0.), (0., 0.)
            pose = [*np.linspace(start, high, 14)]
            for index in range(count):
                up = high if recover or index!=0 else (0.25, 0.75)
                pose.extend(np.linspace(pose[-1], low, 18))
                pose.extend([low] * hold)
                pose.extend(np.linspace(low, up, 16))
            return np.array([*pose,*np.linspace(high, start, 15)])
        check_bows(curve(), 24)
        check_bows(curve(1)[:-15], 24, offering=True)
        for invalid in (curve(1), curve(2)[:-15], curve(1, hold=1)[:-15], curve(1)[:-15:3]):
            with self.assertRaises(ValueError):
                check_bows(invalid, 24, offering=True)
        for bad in (curve(2), curve(4), curve(hold=1), curve(recover=False), curve()[:-4], curve()[::4]):
            with self.assertRaises(ValueError):
                check_bows(bad, 24)
        record,_=self.folded()
        record["route"]="dan_ruins"
        with self.assertRaisesRegex(ValueError, "Incompatible morph bone"):
            check_poses(record,self.faces,np.zeros((3,8)))

    def test_cloth_keeps_the_pin_and_rejects_mixed_transforms(self):
        record=scene()
        torso = copy.deepcopy(record["motion"]["tracks"][0])
        torso["name"] = "Torso"
        torso["samples"][1][:3] = [0, -.62, 0]
        record["motion"]["tracks"].append(torso)
        record["parts"].append(dict(track=1, anchor="sequence", firstIndex=3, indexCount=3))
        track=record["motion"]["tracks"][0]
        track["samples"][1]=track["samples"][0].copy()
        track["hemScale"]=[1,.38]
        check_motion("fold",record,True)
        linear,offset=frames(track)
        np.testing.assert_allclose((linear@np.array([.13,1,-1.8]))+offset,[[.13,1,-1.8]]*3)
        np.testing.assert_allclose((linear@np.array([.13,2,-1.8])+offset)[:,1],[2,1.69,1.38])
        for bad in ([.5,1],[1,0],[1],[1,1.6],[1,np.nan]):
            track["hemScale"]=bad
            with self.assertRaisesRegex(ValueError,"invalid hem contraction"):
                check_motion("fold",record,True)
        track["hemScale"]=[1,.38]
        track["samples"][1][2]=.036
        with self.assertRaisesRegex(ValueError,"invalid hem contraction"):
            check_motion("fold",record,True)

    def test_blade_support_is_independent_of_the_guide_sharing_the_frame(self):
        profile = SimpleNamespace(name="jiange", flight={"takeoff": 1})
        # Metal positions. The last plate is an opaque shoe five cm
        # over the guide's actual deck in the same draw coordinate system.
        def plate(x, h, z):
            return [[x+a, h, z+b] for a,b in ((-.2,-.3),(.2,-.3),(.2,.3),(-.2,.3))]

        points = np.array(plate(0, 0, 0) + plate(-.93, .12, -1.524) + plate(-.93, .17, -1.524))
        indices = np.array([4*j+i for j in range(3) for i in (0,1,2,2,3,0)])
        doc = dict(
            parts=[dict(material=j, anchor="flyingSword", firstIndex=6*j, indexCount=6) for j in range(3)],
            materials=[dict(name="Detail_"+m) for m in ("blade","blade","ink")],
        )
        check_blade_support(profile, doc, points, indices)
        # Boots cannot rescue a missing, low or tilted blade.
        points[8:,1] = .12
        for loss in (0.01, -0.01, -0.12):
            sample = points.copy()
            sample[4:8,1] += loss
            with self.assertRaisesRegex(ValueError, "blade support"):
                check_blade_support(profile, doc, sample, indices)
        points[4,1] += .06
        with self.assertRaisesRegex(ValueError, "blade support"):
            check_blade_support(profile, doc, points, indices)
        doc["parts"] = doc["parts"][2:]
        with self.assertRaisesRegex(ValueError, "missing blade"):
            check_blade_support(profile, doc, points, indices)

    def test_static_street_scene_sweeps_between_foot_samples(self):
        record = {
            "parts": [{"material": 0, "firstIndex": 0, "indexCount": 3}],
            "materials": [{"name": "Resident", "journeySurface": "matter"}],
        }
        # Millimetre-wide obstructions miss a grid of vertical body rays.
        # All three vertices sit outside the foot locus, x = [-.66, .66].
        sleeve = np.array([[.899, .78, -2.037], [.899, .84, -2.039], [.899, .82, -2.041]])
        with self.assertRaisesRegex(ValueError, "Resident blocks torso on span 0"):
            check_static(self.profile, record, sleeve, self.faces)
        sleeve[:, 0] = .901
        check_static(self.profile, record, sleeve, self.faces)
        # A low threshold is below the wider torso. Only the centre
        # reaches it. The support itself remains untouched.
        wall = np.array([[-4., .191, -2.], [4., .191, -2.], [0., .191, -5.]])
        with self.assertRaisesRegex(ValueError, "Resident blocks centre"):
            check_static(self.profile, record, wall, self.faces)
        wall[:, 1] = .189
        check_static(self.profile, record, wall, self.faces)

    def test_static_approach_checks_grade_and_keeps_local_tracks_separate(self):
        record = {
            "parts": [{"material": 0, "firstIndex": 3, "indexCount": 3}],
            "materials": [{"name": "Brass", "journeySurface": "metal"}],
        }
        self.profile.z = [0.0, 1.20]
        rail = np.array([[-.83, 2.25, -2.], [-.86, 2.33, -2.], [-.87, 2.24, -1.99]])
        indices = np.r_[self.faces, self.faces + 3]
        pieces = np.vstack((self.triangle, rail))
        with self.assertRaisesRegex(ValueError, "Brass blocks torso"):
            check_static(self.profile, record, pieces, indices)
        self.profile.z = [0., 0.]
        check_static(self.profile, record, pieces, indices)
        self.profile.z = [0., 1.20]
        record["parts"][0]["anchor"] = "sequence"
        check_static(self.profile, record, pieces, indices)
        del record["parts"][0]["anchor"]
        record["materials"][0]["journeySurface"] = "sparks"
        check_static(self.profile, record, pieces, indices)

    def test_plateau_over_a_climb_with_flagstones_still_present(self):
        self.profile.z = [0.0, 0.8]
        # The first triangle belongs to the path. A second, level sheet
        # cuts across it even though every corner lies outside the lane.
        record = dict(
            parts=[dict(material=0, firstIndex=0, indexCount=3),
                   dict(material=1, firstIndex=3, indexCount=3)],
            materials=[dict(journeySurface="matter"), dict(journeySurface="mountain")],
        )
        points = np.array([
            [-6.0, 0.32, -1.6], [6.0, 0.32, -1.6], [0.0, 0.82, -4.1],
            [-6.0, 0.49, -1.6], [6.0, 0.49, -1.6], [0.0, 0.49, -4.1],
        ])
        with self.assertRaisesRegex(ValueError, "terrain covers"):
            check_terrain(self.profile, record, points, np.arange(6))
        points[3:, 2] -= 0.96
        check_terrain(self.profile, record, points, np.arange(6))

    def test_only_the_halfway_frame_touches_the_lane(self):
        # Neither saved frame intersects. Removing interpolation must fail.
        with self.assertRaisesRegex(ValueError, r"0\.0208s"):
            sweep(self.profile, scene(), self.triangle, self.faces)
        self.assertEqual(sweep(self.profile, scene(), self.triangle + [0.0, 2.0, 0.0], self.faces), 3)
        self.assertEqual(sweep(self.profile, scene(), self.triangle + [0.0, 0.0, 6.0], self.faces), 3)

    def test_large_triangle_crosses_lane_with_all_corners_outside(self):
        place = np.array([[-4.0, 1.0, -2.0], [4.0, 1.0, -2.0], [2.0, 2.5, -1.0]])
        with self.assertRaisesRegex(ValueError, r"0\.0000s"):
            sweep(self.profile, scene(), place, self.faces)

    def test_corridor_follows_a_grade_and_a_bend(self):
        self.profile.z = [2.0, 6.0]
        self.profile.left = [-1.0, 3.0]
        self.profile.right = [1.0, 5.0]
        self.assertEqual(sweep(self.profile, scene(), self.triangle, self.faces), 3)
        with self.assertRaisesRegex(ValueError, "crosses walk volume"):
            sweep(self.profile, scene(), self.triangle + [0.0, 4.0, 0.0], self.faces)

    def test_quaternion_sign_never_spins_at_mid_frame(self):
        sample = scene()["motion"]["tracks"][0]
        sample["samples"][1][-1] = -1.0
        rotation, offset = frames(sample)
        np.testing.assert_allclose(rotation[1], np.eye(3))
        np.testing.assert_allclose(offset[1], [2.0, 0.0, 0.0])

    def test_pivot_stays_fixed_through_rotation(self):
        sample = scene()["motion"]["tracks"][0]
        sample["samples"][1] = [0.0, 0.0, 0.0, 0.0, 0.0, 0.6, 0.8]
        r, t = frames(sample)
        for mat, delta in zip(r, t, strict=True):
            np.testing.assert_allclose(mat @ sample["pivot"] + delta, sample["pivot"], atol=1e-6)


class PresentationTests(unittest.TestCase):
    def test_missing_and_tipped_shoe_frames_are_not_grounded(self):
        clip = scene()["motion"]
        mark = dict(track=0, centre=[0,0,0], forward=[.1,-.99])
        clip["soles"] = [mark]
        check_soles("sole", clip)
        for patch in (dict(track=-1), dict(track=1), dict(forward=[0,0]), dict(centre=[0,float("nan"),0])):
            with self.assertRaises(ValueError):
                check_soles("sole", clip | {"soles":[mark | patch]})
        with self.assertRaises(ValueError):
            check_soles("sole", clip | {"soles":[mark] * 25})
        clip["tracks"][0]["samples"][1][3:] = [1,0,0,0]
        with self.assertRaisesRegex(ValueError,"ungrounded shoe"):
            check_soles("sole", clip)


    def test_every_replay_waits_on_a_unique_shared_sample(self):
        self.assertEqual(replay_lengths(481, (108, 246, 372)), (109, 139, 127, 109))
        self.assertEqual(replay_lengths(19, ()), (19,))
        for pauses in ((0,), (480,), (481,), (-1,), (2, 2), (3, 2), (1.1,), (True,)):
            with self.subTest(pauses=pauses), self.assertRaises(ValueError):
                replay_lengths(481, pauses)

    def test_every_sole_is_down_across_the_intermission(self):
        profile = SimpleNamespace(d=np.array([-1, 2]), z=np.array([0, 0]))
        rest = [0., 0., 0., 0., 0., 0., 1.]
        centre = np.array([.107, .00042, -.037])
        shoe = dict(name="Guide | sole +1", pivot=[0., -.00558, 0.], samples=[list(rest) for _ in range(5)])
        check_landing(profile, shoe, centre, 2)
        for index, axis, movement in ((1, 0, .01), (2, 1, .069), (3, 2, .004)):
            lifted = copy.deepcopy(shoe)
            lifted["samples"][index][axis] = movement
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, "at player hold"):
                check_landing(profile, lifted, centre, 2)
        with self.assertRaisesRegex(ValueError, "landing frames"):
            check_landing(profile, shoe, centre, 4)

    def test_slope_requires_the_measured_grade_and_fitted_sole(self):
        profile = SimpleNamespace(d=np.array([-8, 0, 8]), z=np.array([0, 1.6, 1.6]))
        angle = np.arctan(.2) / 2
        shoe = dict(name="Zhang | sole +1", pivot=[0,1.5945,-1],
                    samples=[[0,-.52,3.6,np.sin(angle),0,0,np.cos(angle)],[0,0,0,0,0,0,1]])
        centre = np.array([-.107,1.6005,-1.037])
        forward = np.array([0.,-1.])
        check_grade(profile, shoe, centre, forward)
        for bad in ([0,0,0,1], [-np.sin(angle),0,0,np.cos(angle)]):
            wrong = copy.deepcopy(shoe)
            wrong["samples"][0][3:] = bad
            with self.assertRaisesRegex(ValueError, "tilted"):
                check_grade(profile, wrong, centre, forward)
        with self.assertRaisesRegex(ValueError,"fitting"):
            check_grade(profile, shoe, centre + [.051,0,0], forward)
        with self.assertRaisesRegex(ValueError,"two pairs"):
            check_soles("yaochi_garden",dict(tracks=[shoe],soles=[dict(track=0,centre=centre,forward=forward)]))

    def test_torch_rejects_an_unlit_cap_false_wrist_and_displaced_lens(self):
        doc = scene()
        doc["parts"][0]["material"] = 0
        doc["materials"] = [dict(name="Detail_searchLens", journeySurface="lantern", emission=[4, 6, 9])]
        doc["motion"]["tracks"][0]["name"] = "Chen | hold"
        p = np.array([[-.0328, .9672, -2.165], [.0328, 1.0328, -2.165], [0, 1, -2.161]])
        ids = np.array([0,1,2])
        verify_lamp("dead_site", doc, p, ids)
        for bad in (p + [0,0,.1], p * [2,1,1], p * [1,0,1]):
            with self.assertRaisesRegex(ValueError, "misplaced torch"):
                verify_lamp("dead_site", doc, bad, ids)
        with self.assertRaisesRegex(ValueError, "duplicate torch"):
            verify_lamp("linchuan", doc, p, ids)
        for patch in ({"appearance":[0,0,1,1]}, {"name":"Lin | hold"}):
            wrong = copy.deepcopy(doc)
            wrong["motion"]["tracks"][0].update(patch)
            with self.assertRaisesRegex(ValueError, "held by Chen"):
                verify_lamp("dead_site", wrong, p, ids)
        doc["materials"][0]["emission"] = [0,0,0]
        with self.assertRaisesRegex(ValueError, "invalid emitter"):
            verify_lamp("dead_site", doc, p, ids)


    def test_architecture_is_bound_to_the_same_root_stage(self):
        name = "century_avenue"
        path = "Layers/century_avenue.usdc"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / path
            file.parent.mkdir()
            stage = SimpleNamespace(subLayerPaths=[path], customLayerData={
                "architectureSHA256": hashlib.sha256(b"facade").hexdigest()
            })
            with self.assertRaisesRegex(ValueError, "missing or stale architecture"):
                check_sublayer(name, stage, root)
            file.write_bytes(b"facade")
            check_sublayer(name, stage, root)
            file.write_bytes(b"stale")
            with self.assertRaisesRegex(ValueError, "missing or stale architecture"):
                check_sublayer(name, stage, root)
            stage.subLayerPaths = []
            with self.assertRaisesRegex(ValueError, "unexpected sublayer"):
                check_sublayer(name, stage, root)
            stage.subLayerPaths = [path]
            with self.assertRaisesRegex(ValueError, "unexpected sublayer"):
                check_sublayer("lingxi", stage, root)

    def test_live_disk_rejects_other_routes_static_pictures_and_inverted_images(self):
        material = {"journeySurface": "livingGlass"}
        manifest = dict(materials=[material], parts=[dict(material=0, firstIndex=0, indexCount=12)])
        vertices = np.array(
            [[0, 3, 0, 0, 0.5, 0.5], [1, 3, 0, 0, 1, 0.5], [0, 4, 0, 0, 0.5, 0],
             [-1, 3, 0, 0, 0, 0.5], [0, 2, 0, 0, 0.5, 1]]
        )
        indices = np.array([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1])
        verify_aperture("gate_mirror", manifest, vertices, indices)
        with self.assertRaisesRegex(ValueError, "exactly one"):
            verify_aperture("soul_room", manifest, vertices, indices)
        material["texture"] = "still.png"
        with self.assertRaisesRegex(ValueError, "untextured"):
            verify_aperture("gate_mirror", manifest, vertices, indices)
        del material["texture"]
        vertices[:, 5] = 1 - vertices[:, 5]
        with self.assertRaisesRegex(ValueError, "coordinates"):
            verify_aperture("gate_mirror", manifest, vertices, indices)

    def test_dressing_mirror_rejects_moving_oversize_and_substitute_disks(self):
        disk = {"journeySurface": "bronzeGlass"}
        part = dict(material=0, firstIndex=0, indexCount=12)
        scene = dict(materials=[disk], parts=[part])
        points = np.array([[0, 3, 0, 0, .5, .5], [.41, 3, 0, 0, 1, .5], [0, 3.41, 0, 0, .5, 0],
                           [-.41, 3, 0, 0, 0, .5], [0, 2.59, 0, 0, .5, 1]])
        indices = np.array([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1])
        verify_aperture("yaochi_garden", scene, points, indices)
        for patch in ({"anchor": "sequence"}, {"track": 0}):
            with self.subTest(patch=patch), self.assertRaisesRegex(ValueError, "stand on the table"):
                verify_aperture("yaochi_garden", dict(scene, parts=[{**part, **patch}]), points, indices)
        with self.assertRaisesRegex(ValueError, "untextured"):
            painted = dict(scene, materials=[dict(disk, texture="still.png")])
            verify_aperture("yaochi_garden", painted, points, indices)
        with self.assertRaisesRegex(ValueError, "stand on the table"):
            portal = dict(scene, materials=[dict(disk, journeySurface="livingGlass")])
            verify_aperture("yaochi_garden", portal, points, indices)
        for ratio in (.63, 1.37):
            with self.subTest(ratio=ratio), self.assertRaisesRegex(ValueError, "invalid aperture plane"):
                verify_aperture("yaochi_garden", scene, points * [ratio, ratio, 1, 1, 1, 1], indices)

    def test_only_the_desk_allows_a_live_portrait_bound_to_one_rigid_wrist(self):
        disk = {"journeySurface": "portraitGlass"}
        part = dict(material=0, firstIndex=0, indexCount=12, anchor="sequence", track=0)
        wrist = {"name": "Yu Ci | wrist"}
        doc = dict(materials=[disk], parts=[part], motion={"tracks": [wrist]})
        points = np.array([[0, 3, 0, 0, .5, .5], [.137, 3, 0, 0, 1, .5], [0, 3.137, 0, 0, .5, 0],
                           [-.137, 3, 0, 0, 0, .5], [0, 2.863, 0, 0, .5, 1]])
        indices = np.array([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1])
        verify_aperture("ascension_desk", doc, points, indices)
        with self.assertRaisesRegex(ValueError, "stationary"):
            verify_aperture("gate_mirror", doc, points, indices)
        for field, value in (("name", "Yu Ci | neck"), ("appearance", [0, 1, 2, 3]), ("hemScale", [1.03])):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "rigid wrist"):
                copy = dict(doc, motion={"tracks": [{**wrist, field:value}]})
                verify_aperture("ascension_desk", copy, points, indices)
        for index in (-1, 1, None):
            with self.subTest(track=index), self.assertRaisesRegex(ValueError, "rigid wrist"):
                copy = dict(doc, parts=[dict(part, track=index)])
                verify_aperture("ascension_desk", copy, points, indices)

    def test_duplicate_chapter_numbers_still_require_the_right_page_in_order(self):
        rows = "## 可行走段落\n" + "".join(
            f"| [768](https://fanqienovel.com/reader/{n}) | room |\n" for n in ("5", "6")
        )
        directory = {"5": (1,"768"), "6": (2,"768"), "7": (3,"769")}
        self.assertEqual(check_chapter_sources(["5", "6"], rows, directory), {"5", "6"})
        for invalid in (["6", "5"], ["5"], ["5", "3"]):
            with self.assertRaises(ValueError):
                check_chapter_sources(invalid, rows, directory)
        backwards = rows.replace("/5)", "/z)").replace("/6)", "/5)").replace("/z)", "/6)")
        with self.assertRaisesRegex(ValueError, "publication order"):
            check_chapter_sources(["6", "5"], backwards, directory)
        more = rows.replace("/6)", "/6) · [769](https://fanqienovel.com/reader/7)")
        self.assertEqual(check_chapter_sources(["5", "6"], more, directory), set(directory))
        for mistake in (more.replace("[769]", "[768]"), more.replace("/7)", "/8)"),
                        more.replace("reader/7", "read/7"), more.replace("[769]", "[768]").replace("/7)", "/5)")):
            with self.subTest(mistake=mistake), self.assertRaises(ValueError):
                check_chapter_sources(["5", "6"], mistake, directory)

    def test_reviewed_sequence_uses_the_reader_even_across_duplicate_or_skipped_numbers(self):
        directory = {"a": (1, "304"), "b": (2, "305"), "c": (3, "307"), "d": (4, "305")}
        self.assertEqual(check_source_run({"a", "b", "c"}, directory, "a", "c"), 3)
        # A later reader with the same number cannot plug a missing
        # source in the middle, nor can the two valid endpoints.
        with self.assertRaisesRegex(ValueError, "Missing chapter sources.*'b'"):
            check_source_run({"a", "c", "d"}, directory, "a", "c")
        for first, last in (("c", "a"), ("x", "b"), ("a", "x")):
            with self.subTest(first=first, last=last), self.assertRaises(ValueError):
                check_source_run(set(directory), directory, first, last)

    def test_index_keeps_reused_numbers_but_rejects_duplicate_pages(self):
        a, b = "7543642306637726233", "7543998023802552856"
        text = f"reader\tchapter\n{a}\t768\n{b}\t768\n"
        self.assertEqual(published_readers(text), {a: (1, "768"), b: (2, "768")})
        for bad in ("", "reader\tchapter", text.replace(a, b), text.replace("768", "0"),
                    text.replace("768", "768."), text.replace(a, a[:-1])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                published_readers(bad)

    def test_kitchen_and_walk_do_not_share_the_same_clock(self):
        doc = scene()
        doc["parts"].append({"track": 1, "anchor": "sequence", "firstIndex": 3, "indexCount": 3})
        clip = doc["motion"]
        clip["tracks"][0]["samples"].append(clip["tracks"][0]["samples"][1])
        utensil = copy.deepcopy(clip["tracks"][0])
        utensil["name"] = "Kitchen | ladle"
        utensil["samples"][2] = list(utensil["samples"][0])
        clip["tracks"].append(utensil)
        clip["ambientTracks"] = [1]
        check_motion("soul_visit", doc, True)
        for indices in (None, [], [0], [True], [1, 1], [0, 1], [2], [-1]):
            clip["ambientTracks"] = indices
            with self.subTest(indices=indices), self.assertRaises(ValueError):
                check_motion("soul_visit", doc, True)
        clip["ambientTracks"] = [1]
        with self.assertRaisesRegex(ValueError, "ambient cast"):
            check_motion("shelter", doc, True)
        utensil["samples"][2][1] = 0.001
        with self.assertRaisesRegex(ValueError, "does not close"):
            check_motion("soul_visit", doc, True)

    def test_keyframes_require_a_complete_real_animation(self):
        valid = scene()
        check_motion("valid", valid, True)
        for field, value in (("still", 1), ("fps", 30), ("radius", 151), ("focus", [0, 1])):
            doc = copy.deepcopy(valid)
            doc["motion"][field] = value
            with self.assertRaises(ValueError):
                check_motion("broken", doc, True)
        doc = scene()
        del doc["parts"][0]["track"]
        with self.assertRaisesRegex(ValueError, "bone binding"):
            check_motion("broken", doc, True)
        for broken in (
            [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0],
            [2.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
            [2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.02],
        ):
            doc = scene()
            doc["motion"]["tracks"][0]["samples"][1] = broken
            with self.assertRaises(ValueError):
                check_motion("broken", doc, True)

    def test_the_other_bout_must_not_leak_into_the_current_one(self):
        doc = scene()
        track = doc["motion"]["tracks"][0]
        track["appearance"] = [0, 0, 0.03, 1 / 24]
        check_motion("arena", doc, True)
        for invalid in (
            [-1, 0, 0.03, 0.04],
            [0.01, 0.01, 0.03, 0.04],
            [0, 0, 0.007, 0.007],
            [0, 0.022, 0.019, 0.031],
            [0, 0, 0.03, 1],
        ):
            track["appearance"] = invalid
            with self.assertRaisesRegex(ValueError, "invalid appearance"):
                check_motion("arena", doc, True)

    def test_fields_on_actors_cannot_bleach_their_coat(self):
        data = dict(
            parts=[dict(firstIndex=0, indexCount=1500, material=0)],
            materials=[dict(name="Detail_sable", color=[0.016, 0.021, 0.034, 1])],
        )
        tint = np.tile(np.array([0.011, 0.014, 0.026, 1.0]), (1500, 1))
        indices = np.arange(len(tint))
        verify_coat("demon_tower", data, tint, indices)
        tint[99, :3] = 1.0
        with self.assertRaisesRegex(ValueError, "bleaches"):
            verify_coat("demon_tower", data, tint, indices)
        data["materials"][0]["name"] = "Detail_iron"
        with self.assertRaisesRegex(ValueError, "iron texture"):
            verify_coat("demon_tower", data, tint, indices)

    def test_inspections_need_real_distinct_nearby_targets(self):
        names = ["hunter_house.basket", "hunter_house.meal"]
        items = [dict(dialogue=k, position=dict(x=0, y=0, z=0), radius=3.5) for k in names]
        views = [dict(note=k, eye=[0, 1, -2], target=[2, 0, 0], fieldOfView=36) for k in names]
        validate_inspections("hunter_house", views, items)
        for broken in (None, [], views[:1], [views[0]] * 2):
            with self.assertRaises(ValueError):
                validate_inspections("hunter_house", broken, items)
        for part in (
            dict(eye=[2, 2, 0]),
            dict(target=[2, 0, 0, 1]),
            dict(eye=[3, 64, 28]),
            dict(eye=[np.nan, 0, 0]),
            dict(fieldOfView=121),
            dict(note="wetland.phone"),
        ):
            with self.assertRaises(ValueError):
                validate_inspections("hunter_house", [views[0] | part, views[1]], items)
        with self.assertRaises(ValueError):
            validate_inspections("hunter_house", views, items[:1])

    def test_the_cut_through_the_clouds_requires_a_unit_plane_and_valid_age(self):
        valley = dict(lamps=[], mistBank=[-10, 3, 2, 0.09])
        validate_lighting("lingxi_storm", dict(valley, breach=[0.8, 0.6, 0, 8.625]))
        with self.assertRaises(ValueError):
            validate_lighting("lingxi_storm", valley)
        with self.assertRaises(ValueError):
            validate_lighting("lingxi", dict(valley, breach=[0, 1, 0, 8.625]))
        for v in ([0, 0, 0, 1], [1, 0, 1, 1], [1, 0, 0, np.inf], [1, 0, 0], [0, 1, 0, 0]):
            with self.assertRaises(ValueError):
                validate_lighting("lingxi_storm", dict(valley, breach=v))

    def test_missing_extra_or_nonfinite_lighting_state_fails(self):
        validate_lighting("gale", dict(lamps=[], swell=0.933))
        for place in ("sword_mist", "pingxi_flight", "lingxi"):
            validate_lighting(place, dict(lamps=[], mistBank=[-10, 3, 2, 0.111]))
            with self.assertRaises(ValueError):
                validate_lighting(place, dict(lamps=[]))
        plain = dict(lamps=[[0, 2, 0, 3]], lampColors=[[0.2, 0.6, 0.4]], landmarkCount=1)
        validate_lighting("plain", plain)
        for invalid in (
            dict(swell=0.9),
            dict(mistBank=[-20, 10, 2, 0.3]),
            dict(lampColors=[]),
            dict(lamps=[[0, 0, 0, np.nan]]),
            dict(landmarkCount=2),
            dict(landmarkCount=True),
        ):
            with self.assertRaises(ValueError):
                validate_lighting("plain", plain | invalid)
        for invalid in ([2, 1, 1, 0.1], [0, 1, 3, 0.1], [-9, 9, 2, 0]):
            with self.assertRaises(ValueError):
                validate_lighting("sword_mist", dict(lamps=[], mistBank=invalid))
        with self.assertRaises(ValueError):
            validate_lighting("gale", dict(lamps=[]))


if __name__ == "__main__":
    unittest.main()
