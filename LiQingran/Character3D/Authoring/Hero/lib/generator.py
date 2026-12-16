"""Which body generator is installed, checked against its record before it runs.

The generator (MPFB 2.0.17, ``lib/mpfb.py``) runs from an isolated Blender profile under ``.build/tooling``. Its record,
``sources/generator_sources.json``, names the archive it came from and the digest of the folder it is installed in,
file for file. The body is made from the generator's assets (its base mesh, targets, rig and weights), so a generator
changed since, by an update, an edit or a damaged copy, would make another body under the same name: ``check`` refuses
to run on one whose files are not those the record names. Python's bytecode caches beside the code are left out of the
digest: Blender writes them as it runs the generator, and they follow from the code. Like the tree's digest, this is to
detect accidental change, not tampering.

Pure Python, so that the tests can check it without Blender.
"""
from . import document
from .paths import MPFB_PROFILE, REPO, SOURCES, require
from .products import digest

RECORD = SOURCES / "generator_sources.json"
INSTALLED = MPFB_PROFILE / "extensions" / "user_default" / "mpfb"
KIND = "hero.generator_sources"
VERSION = 1


def files(folder):
    """Every file of the generator installed at ``folder``, its bytecode caches left out. A link is refused: it could
    name a file outside the folder, which the digest would then take for the generator's own."""
    found = []
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder)
        if "__pycache__" in relative.parts:
            continue
        require(not path.is_symlink(), f"{path} is a link; the installed generator holds files and folders only")
        if path.is_file():
            found.append(path)
    return found


def check(record=RECORD, folder=INSTALLED):
    """Stops unless the generator installed at ``folder`` is the one ``record`` names: that folder, with as many files,
    with the digest the record gives. Returns the digest."""
    loaded = document.load(record, KIND, VERSION, required=("name", "use", "archive", "installed", "license"))
    installed = document.fields(record, "installed", loaded["installed"], ("path", "files", "sha256", "digest", "checked"))
    require((REPO / installed["path"]).resolve() == folder.resolve(),
            f"{record} names the generator installed at {installed['path']}, not {folder}")
    require(folder.is_dir(), f"The body generator is not installed at {folder}")
    found = files(folder)
    require(len(found) == installed["files"],
            f"The body generator at {folder} has {len(found)} files; its record ({record}) names {installed['files']}")
    now = digest(found, folder)
    require(now == installed["sha256"],
            f"The body generator at {folder} is not the one its record names (digest {now}, recorded {installed['sha256']}): "
            "a file has changed since it was installed")
    return now
