"""Fetch the head base at its pinned revision, check it against the recorded hashes, and pack it.

Run with Blender's bundled Python so that numpy is available:

    /Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 -I \
        LiQingran/Character3D/Authoring/Hero/stages/s00_fetch.py [--record]

Without ``--record`` every file must match ``sources/asset_sources.json``.
``--record`` writes that file from a fresh checkout and is only for the first
import or a deliberate change of the pinned revision. It will not replace a
record of the pinned revision that the checkout does not match, and it writes
the record only after the checkout has been packed.

The first import clones into a folder beside the checkout and moves it into
place once the pinned revision is checked out, so an import that stops part-way
leaves no checkout behind. git runs without the caller's git environment and
configuration, never prompts, and has a time limit.
"""
import argparse
import atexit
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Bytecode is neither written nor read. Blender's Python ignores PYTHONDONTWRITEBYTECODE and has no -B, and a cache
# beside the sources can outlive an edit made within the same second (journal, 2026-11-20, sixth round); under a cache
# prefix Python looks for bytecode only there, and this one stays empty and is removed at exit.
sys.dont_write_bytecode = True
sys.pycache_prefix = tempfile.mkdtemp(prefix="hero-no-bytecode-")
atexit.register(os.rmdir, sys.pycache_prefix)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import halt  # noqa: E402

# Run as a stage, every warning stops it, as it fails a test; lib/halt.py says what is caught and what is not. Imported by
# a test, the stage leaves warnings as the test run has them, which is with -W error.
if __name__ == "__main__":
    halt.on_warnings()

import numpy as np  # noqa: E402

from lib import document, ict  # noqa: E402
from lib.paths import ICT_CHECKOUT, ICT_PACK, SOURCES, require  # noqa: E402

REPOSITORY = "https://github.com/USC-ICT/ICT-FaceKit"
COMMIT = "da5f95a607f5e6b37755b38d3385d7f2853732e5"
LICENSE_SPDX = "MIT"
LICENSE_SHA256 = "b20a78d8fc51657e14f3e00c8abb538d786ad00aa63210328c22565e583167e1"
RECORD = SOURCES / "asset_sources.json"
STORED_LICENSE = SOURCES / "licenses" / "ICT-FaceKit-LICENSE.txt"
MODEL_DIRECTORY = "FaceXModel"
NEUTRAL = "generic_neutral_mesh"
# Shapes the head base ships without listing them among its expressions. They are packed after the listed ones.
UNLISTED_SHAPES = ("PupilDilate_L", "PupilDilate_R", "cheekRaiser_L", "cheekRaiser_R")
# Longest any one git command may run, in seconds. The first clone fetches the model's 160 files.
GIT_TIMEOUT = 1800


def git_environment(environment, folder):
    """``environment`` without its git settings, git's askpass helpers and the user's and system's git configuration.

    git also may not look for a repository above the folder that holds ``folder``: a checkout without its
    ``.git`` must fail rather than be taken for the repository around it.
    """
    kept = {name: value for name, value in environment.items() if not name.startswith("GIT_") and name != "SSH_ASKPASS"}
    return {**kept, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
            "GIT_CEILING_DIRECTORIES": str(Path(folder).resolve().parent)}


def run(command, folder, environment, timeout):
    """What ``command`` printed when run in ``folder``. A failure, or a run longer than ``timeout`` seconds, stops the stage."""
    shown = " ".join(command)
    try:
        result = subprocess.run(command, cwd=folder, env=environment, capture_output=True, text=True, check=False, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"{shown} did not finish in {timeout} s") from error
    require(result.returncode == 0, f"{shown} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def git(*arguments, cwd):
    """Run git in ``cwd`` without credentials or prompts; the repository is public."""
    return run(["git", "-c", "credential.helper=", *arguments], cwd, git_environment(os.environ, cwd), GIT_TIMEOUT)


def ensure_checkout(checkout, git=git):
    """Make sure ``checkout`` is a clean checkout of the pinned revision, cloning it first if there is none.

    ``git(*arguments, cwd=folder)`` runs one git command and returns what it printed.
    """
    if not checkout.exists():
        partial = checkout.with_name(f"{checkout.name}.partial")
        if partial.exists():
            print(f"Removing {partial}, left behind by an import that stopped part-way")
            shutil.rmtree(partial)
        partial.parent.mkdir(parents=True, exist_ok=True)
        git("clone", "--filter=blob:none", "--sparse", "--no-checkout", f"{REPOSITORY}.git", str(partial), cwd=partial.parent)
        git("sparse-checkout", "set", MODEL_DIRECTORY, cwd=partial)
        git("checkout", "--detach", COMMIT, cwd=partial)
        partial.rename(checkout)
    require((checkout / ".git").exists(), f"{checkout} is not a git checkout. Move it away and run this stage again.")
    head = git("rev-parse", "HEAD", cwd=checkout)
    require(head == COMMIT, f"Head base is at {head}, the pinned revision is {COMMIT}")
    # Ignored and untracked files count too: they are what a changed checkout would add.
    changed = git("status", "--porcelain", "--ignored", "--untracked-files=all", "--", MODEL_DIRECTORY, "LICENSE", cwd=checkout)
    require(changed == "", f"Head base checkout has local changes:\n{changed}")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def check_licences(checkout, stored):
    """The licence of the checkout is the reviewed one, and so is the copy kept in the repository at ``stored``."""
    for path in (checkout / "LICENSE", stored):
        require(path.is_file(), f"{path} is missing")
    require(sha256(checkout / "LICENSE") == LICENSE_SHA256, "The upstream licence text changed; review it before use")
    require(sha256(stored) == LICENSE_SHA256, "The stored licence copy differs from upstream")


def inventory(checkout):
    """Path, origin, licence, size and hash of the licence and of every model file, licence first, then by name."""
    files = [checkout / "LICENSE", *sorted((checkout / MODEL_DIRECTORY).iterdir())]
    entries = []
    for path in files:
        require(path.is_file() and not path.is_symlink(), f"Unexpected entry in the head base: {path}")
        relative = path.relative_to(checkout).as_posix()
        entries.append({
            "path": relative,
            "source_url": f"{REPOSITORY}/blob/{COMMIT}/{relative}",
            "license": LICENSE_SPDX,
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        })
    return entries


def record_document(entries):
    return {
        "scope": "Head base for the hero character. Files are fetched into .build/hero/sources and packed; "
                 "only this record and the licence text are kept in the repository.",
        "sources": [{
            "name": "ICT-FaceKit (ICT Face Model Light)",
            "repository": REPOSITORY,
            "commit": COMMIT,
            "license": LICENSE_SPDX,
            "license_text": "sources/licenses/ICT-FaceKit-LICENSE.txt",
            "copyright": "Copyright (c) 2020 USC Institute for Creative Technologies",
            "obligation": "The copyright and permission notice must accompany copies and derived files.",
            "files": entries,
        }],
    }


def recorded_source(path):
    """The one source the record at ``path`` lists: its revision and its files."""
    record = document.parse(path)
    sources = record.get("sources") if isinstance(record, dict) else None
    require(isinstance(sources, list) and len(sources) == 1 and isinstance(sources[0], dict), f"{path} does not list exactly one source")
    source = sources[0]
    files = source.get("files")
    require(isinstance(source.get("commit"), str) and isinstance(files, list), f"{path}: the source needs a commit and a list of files")
    for entry in files:
        require(isinstance(entry, dict) and {"path", "bytes", "sha256"} <= set(entry),
                f"{path}: every file needs a path, a size and a hash")
    paths = [entry["path"] for entry in files]
    require(len(set(paths)) == len(paths), f"{path} lists a file twice")
    return source


def check_record(entries, path):
    """The checkout holds exactly the files the record at ``path`` lists for the pinned revision, each with its recorded size and hash."""
    require(path.is_file(), f"{path} is missing. The first import must be run with --record.")
    recorded = recorded_source(path)
    require(recorded["commit"] == COMMIT, "Recorded revision differs from the pinned revision")
    expected = {entry["path"]: entry for entry in recorded["files"]}
    actual = {entry["path"]: entry for entry in entries}
    require(set(expected) == set(actual), f"Head base file list changed: {sorted(set(expected) ^ set(actual))}")
    for name, entry in actual.items():
        require(
            entry["sha256"] == expected[name]["sha256"] and entry["bytes"] == expected[name]["bytes"],
            f"Head base file does not match its recorded hash: {name}",
        )


def check_new_record(entries, path):
    """``--record`` may write a record at ``path``: there is none, it is of another revision, or it lists these very files.

    A record of the pinned revision is the reference a changed checkout is caught against, so it is never rewritten
    to match one.
    """
    if not path.is_file():
        return
    recorded = recorded_source(path)
    if recorded["commit"] != COMMIT:
        return
    require(recorded["files"] == entries,
            f"{path} already records revision {COMMIT} and this checkout differs from it. "
            "Fetch the head base again instead of recording it.")


def listed_expressions(path):
    """The expression names the head base lists in ``vertex_indices.json``."""
    listed = document.parse(path)
    names = listed.get("expressions") if isinstance(listed, dict) else None
    require(isinstance(names, list) and all(isinstance(name, str) for name in names), f"{path} does not list the expressions by name")
    require(len(set(names)) == len(names), f"{path} lists an expression twice")
    return names


def check_landmarks(path):
    """The 68 landmark vertices the head base lists in ``vertex_indices.json`` are the ones the measurements use."""
    listed = document.parse(path)
    landmarks = listed.get("idx_to_landmark_verts") if isinstance(listed, dict) else None
    require(landmarks == list(ict.LANDMARKS_68), f"{path} lists other landmark vertices than ict.LANDMARKS_68")


def pack(model, destination, before_writing):
    """Pack the head base in ``model`` into ``destination``: the neutral head in metres, and every shape as a difference from it.
    ``before_writing`` is called once the pack is made, before anything is written."""
    names = listed_expressions(model / "vertex_indices.json")
    check_landmarks(model / "vertex_indices.json")
    available = {path.stem for path in model.glob("*.obj")}
    identities = [f"identity{index:03d}" for index in range(ict.IDENTITY_COUNT)]
    require(NEUTRAL in available, f"The head base has no {NEUTRAL}.obj")
    require(set(names) <= available, f"Listed expressions without a mesh: {sorted(set(names) - available)}")
    require(not set(names) & ({NEUTRAL} | set(identities)), "The head base lists the neutral head or an identity mode as an expression")
    require(set(identities) <= available, "Identity meshes are incomplete")
    unlisted = available - set(names) - set(identities) - {NEUTRAL}
    require(unlisted == set(UNLISTED_SHAPES), f"Unexpected meshes in the head base: {sorted(unlisted ^ set(UNLISTED_SHAPES))}")
    expressions = [*names, *sorted(UNLISTED_SHAPES)]

    neutral = ict.read_obj_vertices(model / f"{NEUTRAL}.obj")
    topology = ict.read_obj_topology(model / f"{NEUTRAL}.obj")
    require(len(topology["uv"]) == ict.UV_COUNT, "Neutral mesh UV count changed")
    require(len(topology["poly_offsets"]) == ict.POLYGON_COUNT + 1, "Neutral mesh polygon count changed")

    def deltas(stems):
        return np.stack([
            ict.to_blender(ict.read_obj_vertices(model / f"{stem}.obj") - neutral) for stem in stems
        ]).astype(np.float32)

    packed = io.BytesIO()
    np.savez(
        packed,
        neutral=ict.to_blender(neutral).astype(np.float32),
        identity=deltas(identities),
        expression=deltas(expressions),
        expression_names=np.array(expressions),
        **topology,
    )
    before_writing()
    destination.parent.mkdir(parents=True, exist_ok=True)
    document.replace(destination, packed.getvalue())
    return {"expressions": len(expressions), "bytes": destination.stat().st_size, "sha256": sha256(destination)}


def main(before_writing):
    """The stage. ``before_writing`` is called once everything is checked and the pack is made, before the pack is
    written, and again before the record is."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--record", action="store_true", help="write the provenance record instead of checking it")
    arguments = parser.parse_args()
    ensure_checkout(ICT_CHECKOUT)
    check_licences(ICT_CHECKOUT, STORED_LICENSE)
    entries = inventory(ICT_CHECKOUT)
    if arguments.record:
        check_new_record(entries, RECORD)
    else:
        check_record(entries, RECORD)
    summary = pack(ICT_CHECKOUT / MODEL_DIRECTORY, ICT_PACK, before_writing)
    if arguments.record:
        before_writing()
        document.write(RECORD, record_document(entries))
    print("HEAD_BASE", json.dumps({"commit": COMMIT, "files": len(entries), **summary}))


if __name__ == "__main__":
    # A warning the stage went on past stops it before it writes the pack or the record, and once its work is done.
    main(halt.if_warned)
    halt.if_warned()
