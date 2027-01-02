"""Exercise the macOS copy-on-write boundary on the runner's actual volume."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from ci_captures import MANIFEST, release_space, seal
from macos_ci import (
    APP,
    BUNDLE,
    KERNEL,
    TESTS,
    archive_app,
    share_resources,
    verify_configs,
)


class KernelResourcesTests(unittest.TestCase):
    def setUp(self):
        stage = tempfile.TemporaryDirectory()
        self.addCleanup(stage.cleanup)
        self.products = Path(stage.name) / "Products"
        self.config = Path(stage.name) / "Config"
        self.config.mkdir()
        self.app = self.products / KERNEL / "Contents/Resources"
        self.nested = self.products / TESTS / "Contents/Resources" / KERNEL / "Contents/Resources"
        for folder in (self.app, self.nested):
            folder.mkdir(parents=True)
        self.name = "cangyun_walk_roof_watch.json"
        for folder in (self.app, self.nested, self.config):
            (folder / self.name).write_bytes(b'{"id": 1}')

    def test_each_bundle_must_match_the_source(self):
        verify_configs(self.products, self.config)
        for folder in (self.app, self.nested):
            with self.subTest(folder=folder):
                path = folder / self.name
                path.write_bytes(b'{"id": 2}')
                with self.assertRaisesRegex(ValueError, "Different game configuration"):
                    verify_configs(self.products, self.config)
                path.write_bytes((self.config / self.name).read_bytes())

    def test_nested_graph_cannot_mix_new_and_retired_routes(self):
        (self.nested / self.name).rename(self.nested / "retired.json")
        with self.assertRaisesRegex(ValueError, r"missing .*roof_watch\.json.*obsolete .*retired\.json"):
            verify_configs(self.products, self.config)


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        staging = tempfile.TemporaryDirectory()
        self.addCleanup(staging.cleanup)
        self.root = Path(staging.name)
        self.app = self.root / APP
        self.archive = self.root / "Game.zip"
        contents = self.app / "Contents"
        (contents / "MacOS").mkdir(parents=True)
        (contents / "Resources").mkdir()
        self.binary = contents / "MacOS" / "Game"
        self.binary.write_bytes(b"test")
        self.binary.chmod(0o755)

    def test_player_can_extract_the_complete_bundle_and_run_its_binary(self):
        asset = self.app / "Contents/Resources/lake.usdc"
        asset.write_bytes(b"scene data")
        archive_app(self.app, self.archive)
        delivery = self.root / "unpacked"
        subprocess.run(["unzip", "-q", self.archive, "-d", delivery], check=True)
        executable = delivery / self.binary.relative_to(self.root)
        self.assertEqual(executable.read_bytes(), self.binary.read_bytes())
        self.assertEqual(executable.stat().st_mode, self.binary.stat().st_mode)
        self.assertEqual((delivery / asset.relative_to(self.root)).read_bytes(), asset.read_bytes())
        self.assertEqual(list(delivery.iterdir()), [delivery / APP])

    def test_existing_delivery_cannot_be_replaced(self):
        self.archive.write_bytes(b"previous")
        with self.assertRaises(FileExistsError):
            archive_app(self.app, self.archive)
        self.assertEqual(self.archive.read_bytes(), b"previous")

    def test_packaging_never_follows_links(self):
        (self.app / "Contents/Resources/link").symlink_to(self.binary)
        with self.assertRaisesRegex(ValueError, "Unsupported signed app entry"):
            archive_app(self.app, self.archive)
        self.assertFalse(self.archive.exists())


class GameBundleTests(unittest.TestCase):
    def setUp(self):
        staging = tempfile.TemporaryDirectory()
        self.addCleanup(staging.cleanup)
        root = Path(staging.name).resolve()
        self.assets = root / "checkout"
        self.work = root / "scratch"
        self.products = self.work / "Products" / "Debug"
        self.folders = [
            base / BUNDLE / "Contents" / "Resources"
            for base in (self.products, self.products / TESTS / "Contents" / "Resources")
        ]
        for base in [self.assets, *self.folders]:
            for name, code in (("CangyunAtlas/hall.usdc", b"a"), ("CangyunAtlas/Layers/hall.usdc", b"b")):
                path = base / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(code * 524288)
            path = base / ("CangyunWalk/hall.vertices" if base == self.assets else "hall.vertices")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x" * 524288)

    def test_packaged_assets_remain_independent_of_one_another_and_the_checkout(self):
        share_resources(self.work, self.products, self.assets)
        for name in ("CangyunAtlas/hall.usdc", "CangyunAtlas/Layers/hall.usdc", "hall.vertices"):
            source = self.assets / (name if "/" in name else "CangyunWalk/" + name)
            left, right = (p / name for p in self.folders)
            self.assertEqual(len({p.stat().st_ino for p in (source, left, right)}), 3)
            self.assertEqual(left.read_bytes(), source.read_bytes())
            left.write_bytes(b"changed")
            self.assertEqual(source.read_bytes(), right.read_bytes())
            self.assertEqual(source.stat().st_size, 524288)

    def test_a_changed_or_redirected_output_cannot_be_replaced_with_the_input(self):
        path = self.folders[0] / "hall.vertices"
        path.write_bytes(b"y" * 524288)
        with self.assertRaisesRegex(ValueError, "differs"):
            share_resources(self.work, self.products, self.assets)
        self.assertEqual(path.read_bytes(), b"y" * 524288)
        self.assertFalse((self.work / "asset").exists())
        path.unlink()
        path.symlink_to(self.assets / "CangyunWalk/hall.vertices")
        with self.assertRaisesRegex(ValueError, "resource link"):
            share_resources(self.work, self.products, self.assets)
        self.assertTrue(path.is_symlink())

    def test_an_unrelated_build_directory_is_out_of_scope(self):
        with self.assertRaisesRegex(ValueError, "belong to this job"):
            share_resources(self.assets, self.products, self.assets)


class FrameUploadTests(unittest.TestCase):
    def setUp(self):
        stage = tempfile.TemporaryDirectory()
        self.addCleanup(stage.cleanup)
        self.root = Path(stage.name)
        self.folder = self.root / "scene-evidence"
        self.shot = self.folder / "character" / "LakeHead.png"
        self.shot.parent.mkdir(parents=True)
        self.shot.write_bytes(b"close-up")
        self.cast = self.folder / "Gate.jpg"
        self.cast.write_bytes(b"gate")
        self.key = seal(self.folder)
        self.artifact = ("437", "c" * 64)

    def test_download_receipt_verifies_both_flat_and_nested_frames(self):
        subprocess.run(["shasum", "-a", "256", "-c", MANIFEST], check=True, cwd=self.folder)
        keep = self.root / "Gate.jpg"
        keep.write_bytes(b"another job")
        release_space(self.folder, self.key, *self.artifact)
        self.assertTrue((self.folder / MANIFEST).is_file())
        self.assertFalse(self.shot.exists())
        self.assertFalse(self.cast.exists())
        self.assertEqual(keep.read_bytes(), b"another job")

    def test_failed_upload_or_reused_folder_keeps_all_images(self):
        with self.assertRaises(FileExistsError):
            seal(self.folder)
        for receipt in [("", ""), ("0", "c" * 64), ("413", ""), ("413", "a" * 63)]:
            with self.assertRaisesRegex(ValueError, "artifact ID"):
                release_space(self.folder, self.key, *receipt)
        (self.folder / MANIFEST).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "manifest"):
            release_space(self.folder, self.key, *self.artifact)
        self.assertTrue(self.shot.exists() and self.cast.exists())

    def test_entire_set_is_checked_before_the_first_unlink(self):
        self.shot.write_bytes(b"mismatch")
        with self.assertRaisesRegex(ValueError, "changed during upload"):
            release_space(self.folder, self.key, *self.artifact)
        self.assertTrue(self.shot.exists() and self.cast.exists())

    def test_a_link_cannot_substitute_an_equal_frame(self):
        other = self.root / "original.png"
        self.shot.rename(other)
        self.shot.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "redirected"):
            release_space(self.folder, self.key, *self.artifact)
        self.assertTrue(other.exists() and self.shot.is_symlink() and self.cast.exists())

    def test_late_arrival_or_hidden_file_is_not_discarded(self):
        late = self.folder / "Study.jpg"
        late.write_bytes(b"more")
        with self.assertRaisesRegex(ValueError, "changed during upload"):
            release_space(self.folder, self.key, *self.artifact)
        late.rename(self.folder / ".Study.jpg")
        with self.assertRaisesRegex(ValueError, "Hidden"):
            release_space(self.folder, self.key, *self.artifact)
        self.assertTrue(self.shot.exists() and self.cast.exists())
