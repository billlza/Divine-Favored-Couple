"""Local packed textures must have portable extraction paths, including Blender's per-file record."""

from pathlib import PurePosixPath

import bpy

SUFFIXES = {"PNG": ".png", "JPEG": ".jpg", "HDR": ".hdr"}


def texture_path(image, label):
    suffix = SUFFIXES[image.file_format]
    name = image.name
    if PurePosixPath(name).name != name or "\\" in name or name in ("", ".", ".."):
        raise ValueError(f"Unsafe texture name {name}")
    # Importers may omit the suffix or place a .001 counter after it.
    if not name.lower().endswith(suffix):
        name += suffix
    return f"//textures/{label}/{name}"


def local_images():
    for image in bpy.data.images:
        if image.users and image.source == "FILE" and image.library is None:
            if image.is_missing or len(image.packed_files) != 1 or not image.packed_file or min(image.size) < 1:
                raise ValueError(f"Expected one intact embedded image for {image.name}")
            yield image


def index_textures(label):
    """Do this after packing, before saving. Do not unpack into the build directory."""
    seen = set()
    for image in local_images():
        relative = texture_path(image, label)
        if relative.casefold() in seen:
            raise ValueError(f"Duplicate extraction path {relative}")
        seen.add(relative.casefold())
        image.filepath_raw = relative
        image.packed_files[0].filepath = relative
    if not seen:
        raise ValueError(f"Missing images in {label}")


def verify_textures(label):
    seen = set()
    for image in local_images():
        relative = texture_path(image, label)
        if image.filepath_raw != relative or image.packed_files[0].filepath != relative or relative.casefold() in seen:
            raise ValueError(f"Stale or ambiguous extraction path {image.name} in {label}")
        seen.add(relative.casefold())
    if not seen:
        raise ValueError(f"Missing images in {label}")
