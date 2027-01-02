"""Build on one macOS runner without keeping two SwiftPM graphs at once.

Only the archive and the scene receipts live across steps. Resource sharing
is limited to the fresh, private test build. Never write into the checkout's
assets, a developer's build cache, or an already signed release.
"""

import argparse
import ctypes
import filecmp
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "Sources" / "DivineFavoredCoupleApp" / "Resources"
BUNDLE = "DivineFavoredCouple_DivineFavoredCoupleApp.bundle"
KERNEL = "DivineFavoredCouple_GameKernel.bundle"
TESTS = "DivineFavoredCoupleTests.xctest"
APP = "Divine Favored Couple.app"
MIB = 1024 * 1024


def capacity(label, directory):
    free = shutil.disk_usage(directory).free
    print(f"{label} · {free / (1024 * MIB):.2f} GiB available", flush=True)


def archive_app(app, archive):
    # The compressed game crosses the 32-bit offset boundary on both
    # runners. Write explicit ZIP64 directory records, including the Unix
    # executable bits needed after extraction. There are no framework
    # symlinks in this SwiftPM app; never silently follow a future one.
    with tempfile.TemporaryDirectory(dir=archive.parent) as scratch:
        pending = Path(scratch) / archive.name
        with zipfile.ZipFile(pending, "x", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as package:
            for path in (app, *sorted(app.rglob("*"))):
                if path.is_symlink() or not (path.is_file() or path.is_dir()):
                    raise ValueError(f"Unsupported signed app entry: {path}")
                package.write(path, path.relative_to(app.parent))
        subprocess.run(["unzip", "-tq", pending], check=True)
        # Publish a complete file without replacing an earlier delivery.
        os.link(pending, archive)


def verify_delivery(archive, work):
    subprocess.run(["unzip", "-q", archive, "-d", work], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", work / APP], check=True)
    capacity("Verified extracted application", work)


def release(work, destination):
    output = work / "app"
    env = dict(os.environ, DFC_SWIFT_SCRATCH_PATH=str(work / "build"), DFC_APP_OUTPUT_DIR=str(output))
    subprocess.run(["Scripts/build_macos_app.sh", "release"], env=env, check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", output / APP], check=True)
    capacity("Signed application", work)
    archive = destination / "Divine-Favored-Couple-macOS.zip"
    archive_app(output / APP, archive)
    capacity("Verified archive", work)
    return archive


def clone_resource(source, target, staging):
    # clonefile fails explicitly on an incompatible filesystem. A silent
    # copy fallback would consume the space reserved for the Metal captures.
    clone = ctypes.CDLL(None, use_errno=True).clonefile
    clone.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint)
    clone.restype = ctypes.c_int
    temporary = staging / "asset"
    if clone(os.fsencode(source), os.fsencode(temporary), 0) != 0:
        number = ctypes.get_errno()
        raise OSError(number, os.strerror(number), str(source))
    try:
        # Compare the clone against the actual build product. Never replace
        # a processed resource with its input, even at identical byte size.
        filecmp.clear_cache()
        if not filecmp.cmp(temporary, target, shallow=False):
            raise ValueError(f"Bundle differs from shipped asset: {target.name}")
        shutil.copystat(target, temporary)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def share_resources(work, products, assets):
    if work not in products.resolve(strict=True).parents:
        raise ValueError("The build products must belong to this job")
    # SwiftBuild copies both the app bundle and a nested XCTest bundle.
    # The large .copy and .process inputs are byte-for-byte game assets.
    inputs = {}
    for path in assets.rglob("*"):
        if path.is_file() and path.stat().st_size >= MIB // 2:
            inputs.setdefault(path.name, []).append(path)
    saved = 0
    for directory in (products, products / TESTS / "Contents/Resources"):
        root = directory / BUNDLE / "Contents/Resources"
        if not root.is_dir() or root.resolve() != root:
            raise ValueError(f"Missing or redirected SwiftBuild resources at {root}")
        count = 0
        for target in sorted(root.rglob("*")):
            candidates = inputs.get(target.name, [])
            if not candidates or not target.is_file():
                continue
            # Copied directories retain their path, including same-name
            # USD layers. Only flattened resources need a unique basename.
            source = assets / target.relative_to(root)
            if source not in candidates:
                if len(candidates) != 1:
                    continue
                source = candidates[0]
            if target.resolve() != target or source.resolve() != source or target.stat().st_nlink != 1:
                raise ValueError(f"Unexpected resource link: {target.name}")
            clone_resource(source, target, work)
            count += 1
            saved += target.stat().st_size
        if not count:
            raise ValueError(f"No large game assets found at {root}")
        print(f"{root}: {count} byte-verified clones", flush=True)
    print(f"Shared resource data · {saved / (1024 * MIB):.2f} GiB logical", flush=True)


def verify_configs(products, config):
    """Check what XCTest opens, including short files excluded from cloning.

    SwiftBuild may update the product bundle without refreshing the nested
    copy. An embedded file of the same name may also belong to an older run.
    """
    source = {p.name: p for p in config.glob("*.json")}
    if not source:
        raise ValueError(f"No game configurations at {config}")
    for directory in (products, products / TESTS / "Contents/Resources"):
        root = directory / KERNEL / "Contents/Resources"
        if not root.is_dir():
            raise ValueError(f"Missing kernel resources at {root}")
        packed = {p.name: p for p in root.glob("*.json")}
        missing = sorted(source.keys() - packed.keys())
        stale = sorted(packed.keys() - source.keys())
        if missing or stale:
            raise ValueError(f"{root}: missing {missing}, obsolete {stale}")
        for name, path in source.items():
            if packed[name].read_bytes() != path.read_bytes():
                raise ValueError(f"Different game configuration: {packed[name]}")
    print(f"Verified {len(source)} configurations in both SwiftBuild bundles", flush=True)


def game_tests(work, backend):
    options = ["--build-system", backend, "--scratch-path", str(work / "build"), "--jobs", "3"]
    if backend == "swiftbuild":
        subprocess.run(["swift", "build", "--build-tests", *options], check=True)
        capacity("Built tests", work)
        output = subprocess.check_output(["swift", "build", "--show-bin-path", *options], text=True)
        products = Path(output.strip())
        verify_configs(products, ROOT / "Sources/GameKernel/Config")
        share_resources(work, products, ASSETS)
        capacity("Before Metal captures", work)
        # Run the entire test graph built above, without a second copy phase.
        subprocess.run(["swift", "test", *options, "--skip-build"], check=True)
    else:
        subprocess.run(["swift", "test", *options], check=True)
    capacity("Completed tests", work)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("release", "test"))
    phase = parser.parse_args().phase
    backend = os.environ["DFC_SWIFT_BUILD_SYSTEM"]
    if backend not in {"native", "swiftbuild"}:
        raise ValueError(f"Unknown SwiftPM backend: {backend}")
    os.chdir(ROOT)
    cache = ROOT / ".build"
    cache.mkdir(exist_ok=True)
    capacity(f"Before {phase}", cache)
    with tempfile.TemporaryDirectory(prefix=f"mac-{phase}-", dir=cache) as scratch:
        work = Path(scratch)
        if phase == "release":
            archive = release(work, Path(os.environ["RUNNER_TEMP"]))
        else:
            game_tests(work, backend)
    capacity(f"After {phase} scratch cleanup", cache)
    if phase == "release":
        # Release the compiler graph and original bundle before expanding
        # the archive to test exactly what players will receive.
        with tempfile.TemporaryDirectory(prefix="mac-check-", dir=cache) as scratch:
            verify_delivery(archive, Path(scratch))


if __name__ == "__main__":
    main()
