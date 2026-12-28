"""Exercise the macOS copy-on-write boundary on the runner's actual volume."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from macos_ci import APP, BUNDLE, TESTS, archive_app, share_resources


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
