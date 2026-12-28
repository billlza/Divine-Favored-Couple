"""Exercise the macOS copy-on-write boundary on the runner's actual volume."""

import tempfile
import unittest
from pathlib import Path

from macos_ci import BUNDLE, TESTS, share_resources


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
