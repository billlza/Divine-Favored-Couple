"""Re-use packed image datablocks in the editable character and both stage performances.

Run after the three actors have been saved to a new build folder. No pixels
are recoded. The library links are relative to the parent scene, even when
the entire workshop is moved to a different checkout.
"""
import hashlib
import json
from pathlib import Path

from .actor_layers import MAX_LAYER

COLLECTION = "QingranSurfaces"
MASTER = "Qingran_Wanqing"
SHELTER = "Qingran_Shelter"
RIVER = "Qingran_Riverside"
LINKS = {
    MASTER: ("Portrait", "Silk"),
    SHELTER: ("Portrait", "Hands", "Rainwear"),
    RIVER: ("Portrait", "Silk", "Hands"),
}
FAMILIES = {
    "Portrait": (MASTER, SHELTER, RIVER),
    "Silk": (MASTER, RIVER),
    "Hands": (SHELTER, RIVER),
}
ROOMS = {"Wanqing": SHELTER, "Riverside": RIVER}


def fingerprint(path):
    if not path.is_file() or path.is_symlink() or not 0 < path.stat().st_size <= MAX_LAYER:
        raise ValueError(f"Invalid character library {path}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dependencies(stem):
    return {f"//{COLLECTION}/{name}.blend" for name in LINKS.get(ROOMS.get(stem, stem), ())}


def files(folder):
    return {name: fingerprint(folder / (name + ".blend")) for name in sorted(set(FAMILIES) | {"Rainwear"})}


def entry(image):
    if image.is_missing or image.is_dirty or len(image.packed_files) != 1 or not image.packed_file:
        raise ValueError(f"Missing or unsaved pixels in {image.name}")
    return (image.name, image.colorspace_settings.name, image.alpha_mode, tuple(image.size),
            hashlib.sha256(image.packed_file.data).hexdigest())


def inspect_links(stem):
    """Check each dependency's packed image contents, including indirect room links."""
    import bpy
    from blender_packing import texture_path

    expected = dependencies(stem)
    if not expected:
        return
    paths = set()
    found = set()
    for item in bpy.data.images:
        if not item.library or item.source != "FILE" or not item.users:
            continue
        path = item.library.filepath
        if path not in expected:
            # Rooms may also use textures that remain local to their actor.
            if stem in ROOMS and path == "//" + ROOMS[stem] + ".blend":
                continue
            raise ValueError(f"Unexpected origin of {item.name}: {path}")
        entry(item)
        canonical = texture_path(item, Path(path).stem)
        spelling = canonical.casefold()
        if item.filepath_raw != canonical or item.packed_files[0].filepath != canonical or spelling in paths:
            raise ValueError(f"Invalid embedded texture path for {item.name} in {path}")
        paths.add(spelling)
        found.add(path)
    if expected != found:
        raise ValueError(f"Missing linked images in {stem}: {expected - found}")


def _open(path):
    import bpy

    if bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False) != {"FINISHED"}:
        raise ValueError(f"Cannot reopen {path}")
    bpy.context.preferences.filepaths.save_version = 0


def _groups(actors):
    """Share a datablock only when its name, colour interpretation and bytes agree."""
    common = set.intersection(*(set(assets) for assets in actors.values()))
    groups = {}
    for name, owners in FAMILIES.items():
        matches = set.intersection(*(set(actors[owner]) for owner in owners))
        if name != "Portrait":
            matches -= common
        if not matches:
            raise ValueError(f"No common textures for {name}")
        groups[name] = sorted(matches)
    rainwear = [record for record in actors[SHELTER]
                if record[0].startswith(("RainHemp", "RainLining", "RainPatch"))]
    if len(rainwear) != 9 or any(set(rainwear) & set(rows) for rows in groups.values()):
        raise ValueError("Expected the three independent rain costume finishes")
    groups["Rainwear"] = sorted(rainwear)
    return groups


def _images():
    from blender_packing import local_images
    return {entry(image): image for image in local_images()}


def _write(library, records, current):
    import bpy
    from blender_packing import texture_path

    images = {current[key] for key in records}
    for image in images:
        relative = texture_path(image, library.stem)
        image.filepath_raw = relative
        image.packed_files[0].filepath = relative
    bpy.data.libraries.write(str(library), images, compress=True, fake_user=True, path_remap="NONE")
    fingerprint(library)


def _bind(library, records, current):
    import bpy

    with bpy.data.libraries.load(str(library), relative=True, link=True) as (available, target):
        names = [record[0] for record in records]
        if set(names) != set(available.images):
            raise ValueError(f"Incomplete image library {library}")
        target.images = names
    for key, image in zip(records, target.images, strict=True):
        if not image or entry(image) != key:
            raise ValueError(f"Staged image mismatch in {library}: {key[0]}")
        old = current[key]
        old.user_remap(image)
        bpy.data.images.remove(old)


def share_surfaces(art, native):
    """Replace only complete staging exports. Validate all links before repointing the manifest."""
    import bpy

    folder = art / COLLECTION
    folder.mkdir()
    originals = {}
    for stem in LINKS:
        _open(art / (stem + ".blend"))
        if bpy.data.libraries:
            raise ValueError(f"{stem} should be standalone before surface linking")
        originals[stem] = set(_images())
    groups = _groups(originals)
    for stem, families in LINKS.items():
        path = art / (stem + ".blend")
        _open(path)
        current = _images()
        if set(current) != originals[stem]:
            raise ValueError(f"Textures changed under {path}")
        for name in families:
            library = folder / (name + ".blend")
            if not library.exists():
                _write(library, groups[name], current)
            _bind(library, groups[name], current)
        if bpy.ops.wm.save_as_mainfile(filepath=str(path), relative_remap=False, compress=True,
                                       check_existing=False) != {"FINISHED"}:
            raise ValueError(f"Failed to save {path}")
        _open(path)
        inspect_links(stem)
        packed = {entry(image) for image in bpy.data.images if image.source == "FILE" and image.users}
        if packed != originals[stem]:
            raise ValueError(f"Surface change after reloading {path}")
        print(f"{stem} reopened with {len(packed)} identical texture records")
    manifest = native / "liqingran.native.json"
    data = json.loads(manifest.read_bytes())
    data["source"]["sha256"] = fingerprint(art / (MASTER + ".blend"))
    data["source"]["libraries"] = files(folder)
    manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
