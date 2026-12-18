"""Shared rain-soil registration in the real Blender scene and the exported USDZ.

Run with blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P <this-file>.
All USD mutations are confined to a disposable session layer. The scene is never saved.
"""

import argparse
import sys
import unittest
from pathlib import Path

import bpy
import numpy as np
from pxr import Usd, UsdGeom, UsdShade


def uv_reader(material):
    reader, = (node.GetAttribute("inputs:varname") for node in material.GetPrim().GetChildren()
               if node.GetAttribute("info:id").Get() == "UsdPrimvarReader_float2")
    return reader


class GroundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not bpy.app.background:
            raise RuntimeError("Run in a fresh background Blender process")
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from build_wanqing import RESOURCES, WORKSHOP
        sys.path.insert(0, str(WORKSHOP))
        from wanqing import packages, uv_check

        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--stage", type=Path)
        folder = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []).stage
        scene_file = (folder / "blender" if folder else WORKSHOP) / "Wanqing.blend"
        cls.archive = (folder / "rain" if folder else RESOURCES.parent / "RainStage") / "Hut.usdz"
        cls.charts = uv_check
        cls.packages = packages
        if bpy.ops.wm.open_mainfile(filepath=str(scene_file.resolve()), load_ui=False, use_scripts=False) != {"FINISHED"}:
            raise RuntimeError(f"Failed to open {scene_file}")
        # A broken fixture could make the negative tests pass for the wrong reason.
        uv_check.source_charts(bpy.context.scene)
        uv_check.runtime_charts(Usd.Stage.Open(str(cls.archive.resolve())))

    def setUp(self):
        self.stage = Usd.Stage.Open(str(self.archive.resolve()))
        self.stage.SetEditTarget(self.stage.GetSessionLayer())
        self.time = Usd.TimeCode(self.stage.GetStartTimeCode())
        self.ground = {}
        for name in ("Saturated trail", "Damp earth"):
            prim, = (p for p in self.stage.Traverse() if p.IsA(UsdGeom.Mesh) and p.GetName() == name.replace(" ", "_"))
            material, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()
            self.assertEqual(material.GetPrim().GetName(), "Rain_soil")
            self.ground[name] = prim, uv_reader(material)

    def tearDown(self):
        self.assertFalse(self.stage.GetRootLayer().dirty, "A mutation escaped the USD session layer")

    def test_seats_and_lens_marks_survive_the_conversion_to_y_up(self):
        self.packages.check_wash_set(self.stage)
        cache = UsdGeom.XformCache(self.time)
        for name in ("WashMark", "RefugeMark", "WolvesEye", "RinseEye", "ShelterEye", "RinseAim"):
            with self.subTest(name=name):
                mark = self.stage.GetDefaultPrim().GetChild(name)
                actual = np.asarray(cache.GetLocalToWorldTransform(mark))
                source = np.asarray(bpy.context.scene.objects[name].matrix_world)
                expected = source[[0, 2, 1], :] * np.array([[1.], [1.], [-1.]])
                np.testing.assert_allclose(actual.T[:3] * UsdGeom.GetStageMetersPerUnit(self.stage),
                                           expected, rtol=0, atol=1.e-6)

    def test_missing_wash_position_or_empty_door_bolt_fails_the_scene_check(self):
        self.packages.check_wash_set(self.stage)
        seat = self.stage.GetDefaultPrim().GetChild("WashMark")
        seat.SetActive(False)
        with self.assertRaisesRegex(ValueError, "Missing stage mark WashMark"):
            self.packages.check_wash_set(self.stage)
        seat.SetActive(True)
        self.packages.check_wash_set(self.stage)
        bolt = self.stage.GetDefaultPrim().GetChild("Mended").GetChild("DoorLatch")
        for child in list(bolt.GetChildren()):
            child.SetActive(False)
        with self.assertRaisesRegex(ValueError, "Empty prop Mended/DoorLatch"):
            self.packages.check_wash_set(self.stage)

    def test_door_cannot_lose_the_seal_and_still_open(self):
        self.packages.check_wash_set(self.stage)
        pivot = self.stage.GetDefaultPrim().GetChild("Mended").GetChild("DoorPivot")
        pivot.GetChild("DoorSeal").SetActive(False)
        with self.assertRaisesRegex(ValueError, "Missing prop Mended/DoorPivot/DoorSeal"):
            self.packages.check_wash_set(self.stage)

    def test_bound_shoe_cannot_follow_the_wrong_leg(self):
        from pxr import UsdSkel

        body = Usd.Stage.Open(str(self.archive.with_name("Qingran.usdz").resolve()))
        body.SetEditTarget(body.GetSessionLayer())
        self.packages.check_wash_arms(body)
        shoe = body.GetDefaultPrim().GetChild("LiQingran_Rig").GetChild("Flight_shoe_L").GetChild("Flight_shoe_L")
        binding = UsdSkel.BindingAPI(shoe)
        joints = binding.GetInheritedSkeleton().GetJointsAttr().Get()
        swapped = [name.replace("_L", "_R") if name.startswith("root/thigh_L") else name for name in joints]
        binding.CreateJointsAttr().Set(swapped)
        with self.assertRaisesRegex(ValueError, "Incorrect moving joints on Flight_shoe_L"):
            self.packages.check_wash_arms(body)
        self.assertFalse(body.GetRootLayer().dirty)

    def test_unbound_rinsing_hand_cannot_ship(self):
        from pxr import UsdSkel

        body = Usd.Stage.Open(str(self.archive.with_name("Qingran.usdz").resolve()))
        body.SetEditTarget(body.GetSessionLayer())
        self.packages.check_wash_arms(body)
        hand = body.GetDefaultPrim().GetChild("LiQingran_Rig").GetChild("Rinse_hand_L").GetChild("Rinse_hand_L")
        UsdSkel.BindingAPI(hand).GetJointWeightsPrimvar().GetAttr().Block()
        with self.assertRaisesRegex(ValueError, "Missing armature or weights on Rinse_hand_L"):
            self.packages.check_wash_arms(body)
        self.assertFalse(body.GetRootLayer().dirty)

    def test_shared_shader_coordinates_continue_across_the_sill(self):
        self.assertEqual(UsdGeom.GetStageUpAxis(self.stage), UsdGeom.Tokens.y)
        cache = UsdGeom.XformCache(self.time)
        for name, (prim, reader) in self.ground.items():
            with self.subTest(mesh=name):
                soil = bpy.context.scene.objects[name].active_material
                self.assertEqual(soil.name, "Rain soil")
                self.assertAlmostEqual(soil["uv_meters"], 1.63)
                uv = UsdGeom.PrimvarsAPI(prim).GetPrimvar(reader.Get())
                mesh = UsdGeom.Mesh(prim)
                points = np.asarray(mesh.GetPointsAttr().Get(self.time))
                # USD maps Blender XY to X,-Z in a right-handed Y-up scene.
                transform = np.asarray(cache.GetLocalToWorldTransform(prim))
                world = (points @ transform[:3, :3] + transform[3, :3]) * UsdGeom.GetStageMetersPerUnit(self.stage)
                expected = world[:, (0, 2)] * (1, -1) / soil["uv_meters"] + (.11, .23)
                if uv.GetInterpolation() == UsdGeom.Tokens.faceVarying:
                    expected = expected[np.asarray(mesh.GetFaceVertexIndicesAttr().Get(self.time))]
                np.testing.assert_allclose(uv.ComputeFlattened(self.time), expected, rtol=0, atol=1.e-6)

    def test_one_source_mesh_cannot_rename_the_shared_uv_layer(self):
        scene = bpy.context.scene
        layer = scene.objects["Saturated trail"].data.uv_layers.active
        original = layer.name
        try:
            layer.name = "Unregistered"
            with self.assertRaisesRegex(ValueError, "Saturated trail/Rain soil needs UV layer"):
                self.charts.source_charts(scene)
        finally:
            layer.name = original
        self.charts.source_charts(scene)

    def test_missing_exported_coordinate_is_not_replaced_with_the_active_uv(self):
        _, reader = self.ground["Damp earth"]
        self.assertTrue(reader.Set("Unregistered"))
        with self.assertRaisesRegex(ValueError, "Rain_soil needs primvars:Unregistered"):
            self.charts.runtime_charts(self.stage)

    def test_one_nonfinite_uv_breaks_the_export(self):
        prim, reader = self.ground["Saturated trail"]
        values = UsdGeom.PrimvarsAPI(prim).GetPrimvar(reader.Get())
        uv = values.Get(self.time)
        corner = values.GetIndices(self.time)[0] if values.IsIndexed() else 0
        uv[corner] = (float("nan"), 0.)
        self.assertTrue(values.Set(uv, self.time))
        with self.assertRaisesRegex(ValueError, "Saturated_trail/Rain_soil needs primvars:"):
            self.charts.runtime_charts(self.stage)

    def test_needles_use_the_uv_reader_of_their_subset_instead_of_the_bark(self):
        sprays = [s for p in self.stage.Traverse() if p.IsA(UsdGeom.Mesh)
                  for s in UsdShade.MaterialBindingAPI(p).GetMaterialBindSubsets() if s.GetPrim().GetName() == "Pine_spray"]
        self.assertTrue(sprays, "Expected a pine with separate bark and needle material slots")
        spray = sprays[0]
        needles, _ = UsdShade.MaterialBindingAPI(spray.GetPrim()).ComputeBoundMaterial()
        trunk, _ = UsdShade.MaterialBindingAPI(spray.GetPrim().GetParent()).ComputeBoundMaterial()
        self.assertEqual(trunk.GetPrim().GetName(), "Bark")
        self.assertEqual(needles.GetPrim().GetName(), "Pine_spray")
        self.assertTrue(uv_reader(needles).Set("WrongSprayUV"))
        with self.assertRaisesRegex(ValueError, "/Pine_spray/Pine_spray needs primvars:WrongSprayUV"):
            self.charts.runtime_charts(self.stage)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(GroundTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise RuntimeError("Rain-soil registration failed")
