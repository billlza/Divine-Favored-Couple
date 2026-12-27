"""Negative controls for chapter presentation and swept walking volumes."""

from base64 import b64encode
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
    check_motion,
    check_soles,
    validate_lighting,
    validate_inspections,
    validate_replay,
    material_assignments,
    verify_coat,
    verify_aperture,
    verify_lamp,
)
from clearance import check_blade_support, check_terrain, frames, sweep
from filaments import pack_strips, share_normals, verify_strips
from drape_checks import check_poses
from swatches import palette
from sightlines import visible_sample_count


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
    def setUp(self):
        self.profile = SimpleNamespace(name="walk", d=[0.0, 4.0], left=[-1.0, -1.0], right=[1.0, 1.0], z=[0.0, 0.0])
        self.triangle = np.array([[-2.1, 0.43, -2.0], [-1.9, 0.47, -2.0], [-2.0, 1.43, -2.0]])
        self.faces = np.arange(3)

    def test_study_can_start_inside_a_rock_with_every_corner_outside_the_frustum(self):
        wall = np.array([[-30, -30, -1], [30, -30, -1], [0, 30, -1]])
        aim = ([0,0,0], [0,0,-5], 50)
        for faces in (self.faces, self.faces[::-1]):
            self.assertEqual(visible_sample_count(*aim, wall, faces.reshape(1,3)), 0)
            for move in ([0,0,2], [0,0,-3.7], [31,0,0]):
                self.assertEqual(visible_sample_count(*aim, wall + move, faces.reshape(1,3)), 15)

    def folded(self):
        record = scene()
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

    def test_speech_uses_face_scale_without_a_second_hem_transform(self):
        record, targets=self.folded()
        record["route"]="blood_kiln"
        record["expression"]=record.pop("cloth")
        record["motion"]["tracks"][0]["name"]="Broadcast | expression"
        with self.assertRaises(ValueError):
            check_poses(record, self.faces, np.zeros((3,8)))
        targets[:,::2,0]*=.033
        record["expression"]["targets"]=b64encode(targets.tobytes()).decode("ascii")
        pair=check_poses(record, self.faces, np.column_stack((self.triangle,np.zeros((3,5)))))
        self.assertLess(np.linalg.norm(pair.gather[0]),.021)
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
        check_chapter_sources(["5", "6"], rows)
        for invalid in (["6", "5"], ["5"], ["5", "3"]):
            with self.assertRaises(ValueError):
                check_chapter_sources(invalid, rows)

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
