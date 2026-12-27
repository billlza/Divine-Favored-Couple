"""Portable actor stages. Two USDC files reference a single immutable texture set.

Blender still exports self-contained USDZ packages. Install the *original*
crate and image bytes, with a receipt of the paths used by each actor.
SceneKit can then load them directly, without unpacking archives at launch.
"""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
import zipfile

ACTORS = ("Qingran", "QingranFlute")
INDEX = "PortraitLayers.json"
MAX_LAYER = 50 * 1024**2


def _texture(name):
    path = PurePosixPath(name)
    return (
        len(path.parts) == 2
        and path.parts[0] == "textures"
        and path.name == name.removeprefix("textures/")
        and "\\" not in name
        and ":" not in name
        and not path.name.startswith(".")
        and path.suffix == ".png"
    )


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def install_layers(rain):
    """Only operate on two completed exports in an otherwise fresh staging folder."""
    crates = {stem: stem + ".usdc" for stem in ACTORS}
    destinations = (*crates.values(), "textures", INDEX)
    for name in destinations:
        if (rain / name).exists() or (rain / name).is_symlink():
            raise FileExistsError(rain / name)
    with TemporaryDirectory(dir=rain, prefix="portrait-") as scratch:
        loose = Path(scratch)
        (loose / "textures").mkdir()
        receipts, spelling = {}, {}
        for actor, crate in crates.items():
            hashes = {}
            with zipfile.ZipFile(rain / (actor + ".usdz")) as source:
                entries = source.infolist()
                if not 2 <= len(entries) <= 256 or entries[0].filename != crate:
                    raise ValueError(f"Unexpected USD root for {actor}")
                for entry in entries:
                    name = entry.filename
                    if (name != crate and not _texture(name)) or name in hashes:
                        raise ValueError(f"Duplicate or invalid member in {actor}: {name}")
                    if spelling.setdefault(name.casefold(), name) != name:
                        raise ValueError(f"Ambiguous spelling: {name}")
                    if not 0 < entry.file_size <= MAX_LAYER or entry.compress_type != zipfile.ZIP_STORED:
                        raise ValueError(f"Unexpected storage of {name}")
                    data = source.read(entry)
                    path = loose / name
                    if path.is_file():
                        if path.read_bytes() != data:
                            raise ValueError(f"Different actor textures share the name {name}")
                    else:
                        path.write_bytes(data)
                    hashes[name] = _digest(data)
            receipts[actor] = hashes
        (loose / INDEX).write_text(json.dumps(receipts, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        validate_layers(loose)
        for name in destinations:
            (loose / name).rename(rain / name)
    # The package copies are disposable only after all their members have
    # been checked again at the final location.
    validate_layers(rain)
    for actor in ACTORS:
        (rain / (actor + ".usdz")).unlink()


def _unique(entries):
    value = dict(entries)
    if len(value) != len(entries):
        raise ValueError("Duplicate entry in the portrait layer receipt")
    return value


def validate_layers(rain):
    records = json.loads((rain / INDEX).read_text(encoding="utf-8"), object_pairs_hook=_unique)
    if not isinstance(records, dict) or set(records) != set(ACTORS):
        raise ValueError("Unexpected set of portrait scenes")
    seen = {}
    root = rain.resolve()
    for stem, record in records.items():
        crate = stem + ".usdc"
        if not isinstance(record, dict) or crate not in record or not 2 <= len(record) <= 256:
            raise ValueError(f"Missing crate or textures for {stem}")
        for name, digest in record.items():
            if name != crate and not _texture(name):
                raise ValueError(f"Invalid actor layer {name}")
            path = root / name
            if path.resolve() != path or not path.is_file() or not 0 < path.stat().st_size <= MAX_LAYER:
                raise ValueError(f"Missing or non-local actor layer {name}")
            if name not in seen:
                seen[name] = _digest(path.read_bytes())
            if digest != seen[name]:
                raise ValueError(f"Changed {name} in {stem}")
    listed = {name for name in seen if _texture(name)}
    actual = {"textures/" + p.name for p in (root / "textures").iterdir()}
    if listed != actual or len({name.casefold() for name in listed}) != len(listed):
        raise ValueError("Unlisted or ambiguous actor texture")
    return {name: set(record) - {name + ".usdc"} for name, record in records.items()}


@contextmanager
def material_folder(scene):
    """Present a common path to the Blender image checks, including the room archives."""
    if scene.suffix == ".usdc" and scene.stem in ACTORS:
        yield scene.parent / "textures"
    elif scene.suffix == ".usdz" and scene.stem not in ACTORS:
        with zipfile.ZipFile(scene) as archive:
            yield zipfile.Path(archive, "textures/")
    else:
        raise ValueError(f"Unrecognised scene package {scene}")
