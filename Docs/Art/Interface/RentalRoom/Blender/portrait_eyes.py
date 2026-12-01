"""Anatomical iris registration, corneal optics and eyelid contact for the 520 portrait."""

from pathlib import Path

import bpy
import numpy as np

from illustration_paint import read_rgb, smooth

SOURCE = (
    Path(__file__).resolve().parents[5]
    / "LiQingran/Character3D/Authoring/Character/SourceAssets/eyes/materials/brown_eye.png"
)


def sample(rgb, x, y):
    x = np.clip(x, 0, rgb.shape[1] - 1.01)
    y = np.clip(y, 0, rgb.shape[0] - 1.01)
    a = x.astype(int)
    b = y.astype(int)
    tx = (x - a)[:, :, None]
    ty = (y - b)[:, :, None]
    return (1 - ty) * ((1 - tx) * rgb[b, a] + tx * rgb[b, a + 1]) + ty * (
        (1 - tx) * rgb[b + 1, a] + tx * rgb[b + 1, a + 1]
    )


def eye_texture(contours, output, name):
    source = bpy.data.images.load(str(SOURCE), check_existing=False)
    try:
        rgb = read_rgb(source)
    finally:
        bpy.data.images.remove(source)
    if rgb.shape != (1024, 1024, 3):
        raise ValueError("Unexpected iris source layout")
    n = 512
    y, x = (np.mgrid[:n, :n] + 0.5) / n * 4 - 2
    # One of the CC0 atlas's two irises, in source pixels. Its sclera and fine
    # radial structure are sampled separately; it contains no reflected catchlight.
    raw = sample(rgb, 721.36 + x * 119.5, 304.37 - y * 120.5)
    r = np.hypot(x, y)
    grain = np.clip((raw[:, :, 0] - 0.33) * 0.87 + (raw[:, :, 1] - 0.115) * 0.16, -0.20, 0.25)
    iris = np.array([0.312, 0.236, 0.198]) + grain[:, :, None] * np.array([0.72, 0.57, 0.48])
    limbus = smooth(0.78, 1.0, r)
    iris *= 1 - 0.32 * limbus[:, :, None]
    pupil = smooth(0.36, 0.53, r)[:, :, None]
    iris = iris * pupil + np.array([0.085, 0.066, 0.065]) * (1 - pupil)
    sclera = np.array([0.765, 0.703, 0.672]) + (raw - raw.mean(2)[:, :, None]) * 0.34
    sclera += 0.055 * (np.clip(raw.mean(2), 0.48, 0.87) - 0.70)[:, :, None]
    # A translucent limbus has a finite width. The radial colour transition
    # follows the optical dome and stays in place when an eyeball turns.
    edge = smooth(0.88, 1.19, r)[:, :, None]
    limbal_sclera = sclera * (0.66 + 0.34 * smooth(0.95, 1.42, r)[:, :, None])
    colors = iris * (1 - edge) + limbal_sclera * edge
    panels = []
    for side, (upper, lower) in enumerate(contours):
        borders = [path[np.argsort(path[:, 0])] for path in (upper, lower)]
        top, bottom = [np.interp(x[0], path[:, 0], path[:, 1]) for path in borders]
        lid_shade = 0.36 + 0.64 * smooth(-0.05, 0.93, top[None, :] - y)
        lid_shade *= 0.73 + 0.27 * smooth(-0.02, 0.45, y - bottom[None, :])
        medial = x if side == 0 else -x
        corner = smooth(1.00, 1.95, medial) * edge[:, :, 0]
        veil = 1 - corner[:, :, None] * np.array([0.05, 0.18, 0.21])
        panels.append(np.clip(colors * lid_shade[:, :, None] * veil, 0, 1))
    rgb_atlas = np.concatenate(panels, axis=1)
    image = bpy.data.images.new(name, 2 * n, n, alpha=False)
    image.pixels.foreach_set(np.dstack((rgb_atlas, np.ones(rgb_atlas.shape[:2]))).astype("f").ravel())
    image.filepath_raw = str(output / name)
    image.file_format = "PNG"
    image.save()
    image.pack()
    return image
