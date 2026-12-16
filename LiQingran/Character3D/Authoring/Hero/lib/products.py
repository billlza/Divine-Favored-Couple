"""What a stage makes for the stages after it (``paths.Product``), and how a stage that reads it knows that it is current.

A product is a folder under ``.build/hero`` named after the stage that makes it. tools/produce.py has the stage make its
files in a folder of its own beside that one (``staging``), and puts that folder in its place whole, only once Blender
has ended without a failure, its log reports no warning or error by the gate's rules, and the folder holds just what its
manifest names: a stage that reads a product finds the earlier one, the new one or none, never a mixture of two.

The manifest (``write_manifest``, the last thing the stage writes) names every file the stage made, with its sha256, and
the digest of what the product is made from (``made_from``): the stage script, every module under lib that it imports,
directly or through other modules there, the other files it reads (``Product.reads``), and the manifests of the products
it reads, which name theirs. A stage takes a product (``load``) only while what it is made from, as it is now, has the
digest the manifest records, and the folder holds just the files the manifest names, unchanged: a product made from
another tree, or changed since, is refused, and the message says how to make it again. tools/tree_digest.py takes in
every product's manifest, so the record of a render made from products names them too.

As with the tree's digest, the purpose is only to detect accidental mismatch between products and the tree, not
tampering: whoever can change a file here can change a manifest as easily.
"""
import ast
import hashlib
import re
from pathlib import Path

from . import document
from .paths import HERO, LOG, MANIFEST, PRODUCTS, REPO, require

KIND = "hero.product"
VERSION = 1
_DIGEST = re.compile(r"[0-9a-f]{64}")


def plain(name):
    """Whether ``name`` can name a file a stage makes in its product's folder: one in the folder itself, not hidden, and
    neither the manifest nor the log."""
    return bool(name) and name not in (MANIFEST, LOG) and "/" not in name and not name.startswith(".")


def sha256(path):
    """The sha256 of the file at ``path``, in hexadecimal."""
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _resolve(parts, lib):
    """The files Python runs to import the module named ``parts`` (``("lib", ...)``) from the folder ``lib``, the
    ``__init__.py`` of each package on the way that has one and the module's own file, and whether it is a package
    rather than a module of one file. None when no module or package of that name is there."""
    root = lib.parent
    files = [root.joinpath(*parts[:depth], "__init__.py") for depth in range(1, len(parts) + 1)]
    files = [path for path in files if path.is_file()]
    module = root.joinpath(*parts[:-1], f"{parts[-1]}.py")
    if module.is_file():
        return files + [module], False
    if root.joinpath(*parts).is_dir():
        return files, True
    return None


def _imported(node, source, lib):
    """The files under ``lib`` that the import statement ``node`` in the file ``source`` has Python run."""
    if isinstance(node, ast.Import):
        named = [tuple(alias.name.split(".")) for alias in node.names]
        wanted = [(parts, ()) for parts in named if parts[0] == "lib"]
    else:
        if node.level == 0:
            package = tuple((node.module or "").split("."))
        else:
            # A relative import counts from the package of the file it is in, which must lie under lib.
            require(source.is_relative_to(lib), f"{source} imports relatively, but is not a module under {lib}")
            within = source.relative_to(lib.parent).parent.parts
            require(node.level <= len(within), f"{source} imports from above {lib}")
            package = within[:len(within) - node.level + 1] + tuple(node.module.split(".") if node.module else ())
        if package[0] != "lib":
            return []
        wanted = [(package, tuple(alias.name for alias in node.names))]
    found = []
    for package, names in wanted:
        resolved = _resolve(package, lib)
        require(resolved is not None, f"{source} imports {'.'.join(package)}, which is not a module under {lib}")
        files, is_package = resolved
        found += files
        if not is_package:
            # What is imported from a module of one file is a name it gives.
            continue
        for name in names:
            # What is imported from a package is a module of it, or else a name its __init__.py gives.
            module = _resolve(package + (name,), lib)
            require(module is not None or lib.parent.joinpath(*package, "__init__.py").is_file(),
                    f"{source} imports {name} from {'.'.join(package)}, which is not a module under {lib}")
            found += module[0] if module else []
    return found


def modules(script, lib):
    """The files of the modules under the folder ``lib`` (the package ``lib``) that Python runs when it runs ``script``:
    those ``script`` imports, wherever in it the import is, and those they import in turn. ``script`` is not among them
    unless it is itself a module there that something imports. An import of a name under lib that is no module there,
    or one that climbs above lib, is refused."""
    found, pending = set(), [Path(script)]
    while pending:
        source = pending.pop()
        tree = ast.parse(source.read_bytes(), filename=str(source))
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for path in _imported(node, source, lib):
                    if path not in found:
                        found.add(path)
                        pending.append(path)
    return found


def digest(files, root):
    """The sha256 of one line per file, in order of path: the file's own sha256 and its path from ``root``, as
    tools/tree_digest.py writes them, so that the digest does not depend on where the repository lies."""
    named = {}
    for path in files:
        require(path.is_file(), f"{path} is missing or not a file")
        name = path.relative_to(root).as_posix()
        require("\n" not in name, f"{name!r} cannot be listed one file to a line")
        named[name] = path
    lines = "".join(f"{sha256(named[name])}  {name}\n" for name in sorted(named))
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def inputs(product):
    """Every file ``product`` is made from: its stage, the modules under lib that the stage runs, the files it reads, and
    the manifests of the products it reads."""
    require(product.script.is_file(), f"The stage of {product.stage} is missing: {product.script}")
    for name in product.products:
        require(name in PRODUCTS, f"{product.stage} reads {name}, which is no product")
    return {product.script, *modules(product.script, HERO / "lib"), *product.reads,
            *(PRODUCTS[name].manifest for name in product.products)}


def made_from(product):
    """The digest of what ``product`` is made from, as it is now."""
    return digest(inputs(product), REPO)


def staging(product, folder):
    """``folder``, resolved, once it is found to be one tools/produce.py made for the stage of ``product`` to make its
    files in: beside the product's own folder, named after it, and holding nothing yet but the log the runner writes.
    A stage run by hand into another folder is refused: no one would read its log for reports, or check what it made
    before a later stage took it."""
    folder = Path(folder).resolve()
    beside = product.folder.parent.resolve()
    require(folder.parent == beside and folder.name.startswith(f"{product.stage}.staging."),
            f"{folder} is not a folder that tools/produce.py made for {product.stage}: run the stage through it")
    require(folder.is_dir(), f"{folder} is not a folder")
    found = sorted(entry.name for entry in folder.iterdir())
    require(found == [LOG], f"{folder} should hold only the log tools/produce.py writes, and holds {found}")
    return folder


def write_manifest(product, folder, began):
    """Writes the manifest of ``product`` into ``folder``, where its stage has made its files: the sha256 of each, and
    ``began``, the digest of what the product is made from as the stage found it when it began. Refused when that has
    changed since, or when the folder holds anything but files and the log."""
    now = made_from(product)
    require(now == began, f"What {product.stage} is made from changed while it ran (digest {began} as it began, {now} now)")
    files = {}
    for entry in sorted(folder.iterdir()):
        if entry.name == LOG:
            continue
        require(entry.name != MANIFEST, f"{folder} already holds a manifest")
        require(plain(entry.name), f"{entry} is no file its stage could make")
        require(entry.is_file() and not entry.is_symlink(), f"{entry} is not a file")
        files[entry.name] = sha256(entry)
    require(files, f"{product.stage} made nothing in {folder}")
    document.write(folder / MANIFEST, {"format": KIND, "version": VERSION, "stage": product.stage, "inputs": began, "files": files})


def verify(product, folder, current):
    """The files of ``product`` in ``folder``, by name, once they are found to be what its manifest names: made by its
    stage from what has the digest ``current``, the folder holding just them, the manifest and the log, each file
    unchanged since it was made."""
    path = folder / MANIFEST
    manifest = document.load(path, KIND, VERSION, required=("stage", "inputs", "files"))
    require(manifest["stage"] == product.stage, f"{path} is the manifest of {manifest['stage']!r}, not of {product.stage}")
    require(manifest["inputs"] == current,
            f"{folder} was made from another tree (digest {manifest['inputs']!r}; it is {current} now): make it again with "
            f"tools/produce.py {product.stage}")
    files = manifest["files"]
    require(isinstance(files, dict) and files, f"{path}: files names no file")
    for name, value in files.items():
        require(isinstance(name, str) and plain(name), f"{path} names {name!r}, which is no file its stage could have made")
        require(isinstance(value, str) and _DIGEST.fullmatch(value), f"{path}: the sha256 of {name} is {value!r}")
    found = {entry.name for entry in folder.iterdir()}
    expected = set(files) | {MANIFEST, LOG}
    require(found == expected, f"{folder} should hold {sorted(expected)}: it also holds {sorted(found - expected)} and lacks "
                               f"{sorted(expected - found)}")
    for name, value in files.items():
        entry = folder / name
        require(entry.is_file() and not entry.is_symlink(), f"{entry} is not a file")
        require(sha256(entry) == value, f"{entry} has changed since {product.stage} made it: make it again with "
                                        f"tools/produce.py {product.stage}")
    return {name: folder / name for name in files}


def load(stage):
    """The files of the product of ``stage``, by name, once it is found current (``verify``), and every product it is
    made from before it, on to the first: one made from a product that is not current is not current either."""
    require(stage in PRODUCTS, f"No stage makes a product called {stage}")
    product = PRODUCTS[stage]
    for name in product.products:
        load(name)
    return verify(product, product.folder, made_from(product))


class Making:
    """The product of ``stage`` as its stage makes it, in ``output``, the folder tools/produce.py gave it (``staging``):
    the stage makes each file at ``path(name)``, and ``finish``, once they are all made, writes the manifest. What the
    product is made from is taken as the stage begins, and must not change before it finishes."""

    def __init__(self, stage, output):
        require(stage in PRODUCTS, f"No stage makes a product called {stage}")
        self.product = PRODUCTS[stage]
        self.folder = staging(self.product, output)
        self.began = made_from(self.product)

    def path(self, name):
        """Where the stage makes its file ``name``."""
        require(plain(name), f"{name!r} is no name for a file of a product")
        return self.folder / name

    def finish(self):
        """Writes the manifest of what the stage has made (``write_manifest``)."""
        write_manifest(self.product, self.folder, self.began)
