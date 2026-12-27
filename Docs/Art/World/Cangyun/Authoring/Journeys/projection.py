"""Static light plates for USD previews of the game's procedural Metal finishes.

Each plate is synthesised from periodic, seeded noise in the object's UV frame.
The atlas has no time uniform and clips any constant linear emission above one.
"""

import numpy as np
from walk_surfaces import write_rgb

PLATES = {"flow", "halo", "magma", "eruption", "thunder", "redlamp", "lamp", "flame"}


def noise(x, y, frequency, seed):
    lattice = np.random.default_rng(seed).random((frequency, frequency), dtype="f")

    def fraction(v):
        p = v * frequency
        i = np.floor(p).astype("i")
        f = (p - i).astype("f")
        return i % frequency, (i + 1) % frequency, f * f * (3.0 - 2.0 * f)

    i, k, u = fraction(x)
    j, q, v = fraction(y)
    a = lattice[i, j] * (1.0 - u) + u * lattice[k, j]
    b = lattice[i, q] * (1.0 - u) + u * lattice[k, q]
    return a * (1.0 - v) + v * b


def weather(x, y, scale=4):
    return sum(noise(x, y, scale << octave, 531 + octave) * (0.512 ** (octave + 1)) for octave in range(6))


def spectral(key, u, v):
    x, y = u * 2.0 - 1.0, v * 2.0 - 1.0
    r = np.hypot(x, y)
    if key in {"flow", "halo"}:
        phase = 2.97 * np.log(0.124 + r)
        s, c = np.sin(phase), np.cos(phase)
        a = c * x - s * y + 0.41 * r
        b = s * x + c * y - 0.27 * r
        veil = weather(a, b, 5)
        thread = weather(a * 1.13, b + 0.19 * veil, 9)
        wave = np.sin(48.0 * r + 23.1 * veil + 4.17 * thread)
        rim = np.exp(-(((r - 0.928) * 39.0) ** 2))
        flame = np.maximum(0.0, 0.67 * thread + 0.38 * veil + 0.091 * wave - 0.183)
        flow = np.minimum(1.0, r * 3.0) ** 2
        level = (flame**2 * 2.07 + 0.23 * r**5) * flow
        core = (0.66 * rim + 0.91 * level**2)[:, :, None]
        deep, bright = (
            ((0.24, 0.079, 0.91), (0.64, 0.37, 0.93))
            if key == "flow"
            else ((1.19, 0.47, 0.047), (1.0, 0.72, 0.395))
        )
        return (0.006, 0.009, 0.039) + level[:, :, None] * deep + core * bright
    if key == "thunder":
        phase = np.arctan2(y, x)
        streak = noise(phase / np.pi, r * 0.111, 73, 19)
        swirl = weather(u, v, 8)
        grain = streak * 0.55 + 0.46 * swirl
        ring = np.exp(-(((r - 0.838) * 21.0) ** 2))
        return (
            (0.069, 0.013, 0.001)
            + grain[:, :, None] ** 2 * (1.73, 0.73, 0.015)
            + ring[:, :, None] * (0.53, 0.41, 0.144)
        )
    warp = weather(u, v)
    plume = weather(u + 0.184 * warp, v + 0.136 * warp, 8)
    if key == "magma":
        crack = np.exp(-abs(plume - 0.492) * 24.0) * (0.1 + 1.26 * warp)
        crust = (0.031 * warp + 0.077 * plume**2)[:, :, None]
        return (
            crust * (0.93, 0.081, 0.911)
            + crack[:, :, None] * (1.33, 0.032, 0.159)
            + crack[:, :, None] ** 2 * (0.46, 0.167, 0.017)
        )
    if key in {"lamp", "redlamp"}:
        weave = 0.68 + 0.21 * plume + 0.11 * np.cos(v * 50.265482)
        dye = (1.0, 0.282, 0.033) if key == "lamp" else (0.95, 0.032, 0.004)
        return weave[:, :, None] ** 2 * dye
    heat = np.clip((0.54 * warp + 0.64 * plume - 0.176) * 1.59, 0.0, 1.0)[:, :, None] ** 2
    glow = (0.551, 0.073, 0.004) if key == "flame" else (0.214, 0.007, 0.083)
    return glow + heat * (0.94, 0.071, 0.108) + heat**4 * (0.97, 0.516, 0.167)


def plate(folder, key, points):
    side = 256 if key in {"lamp", "redlamp"} else 768
    path = folder / f"Chapter_{key}.png"
    grid = (np.arange(side, dtype="f") + 0.5) / side
    linear = spectral(key, *np.meshgrid(grid, grid))
    srgb = np.where(linear < 0.0031308, 12.92 * linear, 1.055 * linear ** (1.0 / 2.4) - 0.055)
    folder.mkdir(exist_ok=True)
    write_rgb(path, srgb)
    p = points[:, :3]
    if key in {"flow", "halo"}:
        uv = points[:, 4:6] * 0.5 + 0.5
    elif key == "thunder":
        uv = (p[:, [0, 1]] - (0.0, 19.4)) / 11.431 + 0.5
    elif key == "magma":
        uv = p[:, [0, 2]] / 14.313
    elif key in {"lamp", "redlamp"}:
        uv = np.stack((p[:, 0] + p[:, 2] * 0.461, p[:, 1] * 1.86), axis=1)
    else:
        uv = np.stack((p[:, 0] * 0.372 - p[:, 2] * 0.293, p[:, 1] * 0.113), axis=1)
    return path.name, uv.astype("f")
