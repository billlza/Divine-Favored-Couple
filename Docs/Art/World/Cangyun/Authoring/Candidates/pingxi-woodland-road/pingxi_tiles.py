"""Write a new set of metre-calibrated colour, roughness and height maps for the street."""

import hashlib
import json

import bpy
import numpy as np

SIZE = 1024


def periodic(u, v, cells, rng):
    """Interpolated value noise with exactly one repeat across the texture sheet."""
    x, y = u * cells, v * cells
    i, j = x.astype(np.int32), y.astype(np.int32)
    fx, fy = x - i.astype(np.float32), y - j.astype(np.float32)
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    field = np.pad(2 * rng.random((cells, cells), dtype=np.float32) - 1, ((0, 1), (0, 1)), mode="wrap")
    a = (1 - fx) * field[j, i] + fx * field[j, i + 1]
    b = (1 - fx) * field[j + 1, i] + fx * field[j + 1, i + 1]
    return a * (1 - fy) + b * fy


def bake(folder, label, atlas, source, *, color_k=1):
    from surface_scans import Scan

    width = color_k * SIZE
    if color_k not in (1, 2) or atlas.shape != (width, width, 5):
        raise ValueError(f"Unexpected texture dimensions for {label}")
    if not np.isfinite(atlas).all() or atlas.min() < 0 or atlas.max() > 1:
        raise ValueError(f"Invalid colour, roughness or height in {label}")
    linear = atlas[:, :, :3]
    colour = np.where(linear < .0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - .055)
    scan = Scan(label, color_k=color_k, root=folder)
    output = folder / scan.name
    output.mkdir(parents=True)
    records = []
    for (name, size, space), values in zip(scan.files(), (colour, atlas[:, :, 3:4], atlas[:, :, 4:5]), strict=True):
        path = output / name
        if size != width:
            # The walking renderer packs roughness and both relief slopes
            # together. Filter the linear fields before differencing height.
            if size * 2 != width or space != "Non-Color":
                raise ValueError(f"Unexpected data channel in {name}")
            values = values.reshape(size, 2, size, 2, 1).mean(axis=(1, 3))
        rgba = np.ones((size, size, 4), np.float32)
        rgba[:, :, :3] = values
        image = bpy.data.images.new(name, size, size, alpha=False, is_data=True)
        try:
            image.pixels.foreach_set(rgba.ravel())
            image.file_format = "PNG" if path.suffix == ".png" else "JPEG"
            image.save(filepath=str(path), quality=97)
        finally:
            bpy.data.images.remove(image)
        records.append({"path": str(path.relative_to(folder)), "size": [size, size], "color_space": space,
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    print(json.dumps({"id": label, "source": f"../{source}", "maps": records}, indent=2))
