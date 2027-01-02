"""Separate the hosted Mac's render and signed-release disk peaks.

The uploaded ZIP has its own digest. SHA256SUMS checks individual captures
after download and binds this job's temporary files across the upload.
"""

import argparse
import hashlib
import os
import re
import stat
from pathlib import Path

MANIFEST = "SHA256SUMS"


def fingerprint(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not info.st_size:
        raise ValueError(f"Expected an independent, nonempty capture: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inventory(folder):
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError(f"Missing or redirected render directory: {folder}")
    files = []
    lines = []
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder)
        if path.is_symlink() or any(part.startswith(".") for part in name.parts):
            raise ValueError(f"Hidden or redirected capture: {name}")
        if path.is_dir() or path == folder / MANIFEST:
            continue
        if path.suffix not in (".png", ".jpg") or any(c in str(name) for c in "\r\n\\"):
            raise ValueError(f"Unexpected capture: {name}")
        files.append(path)
        lines.append(f"{fingerprint(path)}  {name}\n")
    if not files:
        raise ValueError("No rendered frames")
    return files, "".join(lines).encode("utf-8")


def seal(folder):
    files, data = inventory(folder)
    with (folder / MANIFEST).open("xb") as receipt:
        receipt.write(data)
    print(f"Indexed {len(files)} rendered files for upload")
    return hashlib.sha256(data).hexdigest()


def release_space(folder, expected, artifact_id, artifact_digest):
    if not re.fullmatch("[1-9][0-9]*", artifact_id) or not re.fullmatch("[0-9a-f]{64}", artifact_digest):
        raise ValueError("Missing artifact ID or ZIP digest from the upload step")
    if fingerprint(folder / MANIFEST) != expected:
        raise ValueError("Frame manifest changed after validation")
    files, data = inventory(folder)
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Rendered files changed during upload")
    # Never take deletion paths from a manifest. Keep the checksum list
    # until runner teardown and only unlink the verified images.
    for path in files:
        path.unlink()
    print(f"Released {len(files)} runner copies for artifact {artifact_id} (SHA256 {artifact_digest})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("seal", "release"))
    phase = parser.parse_args().phase
    env = os.environ
    if env.get("GITHUB_ACTIONS") != "true" or env.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise ValueError("Requires a GitHub-hosted job")
    folder = Path(env["RUNNER_TEMP"]).resolve(strict=True) / "scene-evidence"
    if phase == "seal":
        digest = seal(folder)
        with open(env["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"frame_manifest={digest}", file=output)
    else:
        release_space(folder, env["FRAME_MANIFEST"], env["VIEW_ID"], env["VIEW_DIGEST"])


if __name__ == "__main__":
    main()
