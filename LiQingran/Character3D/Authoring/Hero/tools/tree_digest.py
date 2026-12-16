"""The digest of the tree a gate's renders are made from: written beside every render, and checked before they are packed.

    python3.13 -I LiQingran/Character3D/Authoring/Hero/tools/tree_digest.py [--files]

with Blender's own Python, as tools/gate.sh runs it. The tree is the modules under ``lib``, the stage scripts, the
parameter files under ``params``, the generated head base that the look-development stage reads: the packed head base
(``paths.ICT_PACK``, which ``subject.Base.load`` reads through ``ict.IctModel.load``) and the anchors
(``paths.ANCHORS``, which ``identity.Space.load`` and ``identity.region`` read), and the manifest of every product
(``paths.PRODUCTS``), which names the product's files with their sha256 and is checked against them by every stage that
reads it (``lib/products.py``), so that the files themselves need not be read here. Two kinds of file beside them are
left out: AppleDouble files (``._name``), which macOS writes beside every file it copies to a volume without extended
attributes, and editors' lock links (``.#name``), which point nowhere while a buffer has unsaved changes. Neither is
Python or JSON, so no stage can read one. Every other file the patterns match counts, a hidden one included, since a
path given to a stage, or the identity a style names, may name it.

The digest is the sha256 of one line per file, in order of path: the file's own sha256 and its path from the repository
root, as ``shasum -a 256`` prints them. ``--files`` prints those lines instead; given to ``shasum -a 256 -c`` in the
repository root, they name every file that has changed since.

Its purpose is only to detect accidental mismatch between renders and the tree, not tampering: whoever can change a file
here can change a recorded digest as easily.
"""
import hashlib
import sys
import tempfile
from pathlib import Path

HERO = Path(__file__).resolve().parents[1]
SOURCES = ("lib/**/*.py", "stages/*.py", "params/**/*.json")
# The beginnings of the names of AppleDouble files and of editors' lock links, which are left out.
NEVER_READ = ("._", ".#")


def generated():
    """The repository root, and the generated files the stages read, where the pipeline itself puts them: the packed head
    base, the anchors, and the products' manifests."""
    # Nothing is compiled into lib/__pycache__ (render.sh stops while it exists), and no module compiled there earlier is
    # loaded in place of its source: compiled modules are looked for only in an empty folder of this run's own.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERO))
    with tempfile.TemporaryDirectory() as empty:
        sys.pycache_prefix = empty
        from lib import paths
    return paths.REPO, (paths.ICT_PACK, paths.ANCHORS, *(product.manifest for product in paths.PRODUCTS.values()))


def manifest():
    """One line per file of the tree: its sha256 and its path from the repository root, in order of path."""
    repo, base = generated()
    files = list(base)
    for pattern in SOURCES:
        found = [path for path in HERO.glob(pattern) if not path.name.startswith(NEVER_READ)]
        if not found:
            raise SystemExit(f"tree_digest: nothing matches {HERO / pattern}")
        files += found
    by_name = {}
    for path in files:
        if not path.is_file():
            raise SystemExit(f"tree_digest: {path} is missing or not a file")
        name = path.relative_to(repo).as_posix()
        if "\n" in name:
            raise SystemExit(f"tree_digest: {name!r} cannot be listed one file to a line")
        by_name[name] = path
    lines = []
    for name in sorted(by_name):
        with by_name[name].open("rb") as stream:
            lines.append(f"{hashlib.file_digest(stream, 'sha256').hexdigest()}  {name}\n")
    return "".join(lines)


def main(argv):
    if argv not in ([], ["--files"]):
        raise SystemExit(__doc__)
    lines = manifest()
    if argv:
        print(lines, end="")
    else:
        print(hashlib.sha256(lines.encode("utf-8")).hexdigest())


if __name__ == "__main__":
    main(sys.argv[1:])
