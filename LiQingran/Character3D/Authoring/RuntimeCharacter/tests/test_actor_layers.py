"""Regression tests for the unpacked Blender exports and shared, lossless texture tables."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from wanqing.actor_layers import ACTORS, INDEX, install_layers, validate_layers
from wanqing.portrait_library import MASTER, RIVER, SHELTER, _groups, dependencies


class ActorLayerTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name)
        self.common = b"first row\0second row"

    def pack(self, conflicting=None, extra=None):
        for actor in ACTORS:
            with zipfile.ZipFile(self.path / (actor + ".usdz"), "x") as archive:
                archive.writestr(actor + ".usdc", b"scene:" + actor.encode())
                payload = self.common if actor == ACTORS[0] or conflicting is None else conflicting
                archive.writestr("textures/Nape.png", payload)
                archive.writestr(f"textures/{actor}.png", actor.encode())
                if extra and actor == ACTORS[1]:
                    archive.writestr(extra, b"reject")

    def test_extracts_the_exact_member_bytes_once_and_preserves_scene_membership(self):
        self.pack()
        install_layers(self.path)
        self.assertEqual((self.path / "textures/Nape.png").read_bytes(), self.common)
        self.assertEqual(len(list((self.path / "textures").iterdir())), 3)
        members = validate_layers(self.path)
        for actor in ACTORS:
            self.assertEqual((self.path / (actor + ".usdc")).read_bytes(), b"scene:" + actor.encode())
            self.assertFalse((self.path / (actor + ".usdz")).exists())
            self.assertEqual(members[actor], {"textures/Nape.png", f"textures/{actor}.png"})

    def test_collision_keeps_both_archives_and_leaves_no_ready_layer(self):
        self.pack(conflicting=b"second performance")
        with self.assertRaisesRegex(ValueError, "Different actor textures"):
            install_layers(self.path)
        self.assertEqual({p.name for p in self.path.iterdir()}, {name + ".usdz" for name in ACTORS})

    def test_refuses_to_overwrite_a_previous_export(self):
        self.pack()
        target = self.path / INDEX
        target.write_bytes(b"prior")
        with self.assertRaises(FileExistsError):
            install_layers(self.path)
        self.assertEqual(target.read_bytes(), b"prior")

    def test_case_aliases_are_rejected_before_installation(self):
        self.pack(extra="textures/nape.png")
        with self.assertRaisesRegex(ValueError, "Ambiguous spelling"):
            install_layers(self.path)
        self.assertFalse((self.path / "textures").exists())

    def test_no_subdirectories_or_external_members(self):
        self.pack(extra="textures/../Nape.png")
        with self.assertRaisesRegex(ValueError, "invalid member"):
            install_layers(self.path)
        self.assertFalse((self.path / "Nape.png").exists())

    def test_rejects_a_truncated_shared_map_and_a_swapped_crate(self):
        self.pack()
        install_layers(self.path)
        for name in ("textures/Nape.png", "QingranFlute.usdc"):
            path = self.path / name
            original = path.read_bytes()
            path.write_bytes(original[:-1])
            with self.assertRaisesRegex(ValueError, "Changed"):
                validate_layers(self.path)
            path.write_bytes(original)

    def test_a_second_stage_cannot_redefine_its_view_of_a_shared_file(self):
        self.pack()
        install_layers(self.path)
        path = self.path / INDEX
        records = json.loads(path.read_bytes())
        records[ACTORS[-1]]["textures/Nape.png"] = hashlib.sha256(b"different").hexdigest()
        path.write_text(json.dumps(records))
        with self.assertRaisesRegex(ValueError, "Changed"):
            validate_layers(self.path)

    def test_a_nearby_file_cannot_impersonate_the_named_texture(self):
        self.pack()
        install_layers(self.path)
        target = self.path / "textures/Nape.png"
        other = self.path / "other.png"
        target.rename(other)
        target.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "non-local"):
            validate_layers(self.path)

    def test_faces_and_costumes_keep_their_own_colour_domains(self):
        common = ("Hair.png", "sRGB", "STRAIGHT", (64, 64), "unchanged")
        raw = ("Tone.png", "Non-Color", "STRAIGHT", (64, 64), "shared")
        dye = ("Tone.png", "sRGB", "STRAIGHT", (64, 64), "shared")
        hands = ("Hands.png", "sRGB", "STRAIGHT", (64, 64), "palms")
        hemp = {(f"RainHemp{n}.png", "sRGB", "STRAIGHT", (32, 32), str(n)) for n in range(9)}
        actors = {MASTER: {common, raw}, RIVER: {common, raw, hands}, SHELTER: {common, dye, hands, *hemp}}
        groups = _groups(actors)
        self.assertEqual(groups["Portrait"], [common])
        self.assertEqual(groups["Hands"], [hands])
        self.assertEqual(groups["Silk"], [raw])
        self.assertEqual(dependencies("Wanqing"), dependencies(SHELTER))
        self.assertNotEqual(dependencies(SHELTER), dependencies(RIVER))
        self.assertFalse(dependencies("Handheld"))
