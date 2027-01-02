"""Pose-space corrections for the seated silk, leaving skin, hands, UVs,
weights, indices, occlusion and animations intact. Bake the fit into the
original bind space, so the same vertex inputs feed light and shadow.
"""

from base64 import b64encode
from hashlib import sha256

import numpy as np

from meditation import LIFT
from native_contact import NativeSkin
from native_performance import FOLDER

PANELS = ("skirt_0", "sheer_0", "tails_0", "Pendant_", "sleeve_L", "sleeve_R")


def sculpt(p, rest, n):
    """Follow the knees in front, preserve the joint seam under the sash.
    The open sleeves turn over the lap without flattening the cuff."""

    a, b, c = p.copy().T
    x, y, z = rest.astype(float).T

    def ramp(u):
        u = np.clip(u, 0, 1)
        return u * u * (3 - 2 * u)

    def curve(ys):
        return np.interp(
            y, [0.025, 0.091, 0.19, 0.29, 0.43, 0.55, 0.7, 0.817, 0.921, 1.0, 1.062, 1.11, 1.171, 1.211], ys
        )

    if n in PANELS[:4]:
        width = curve([1.99, 1.97, 1.95, 1.917, 1.991, 2.24, 2.43, 2.21, 1.537, 1.093, 1, 1, 1, 1])
        front = curve([0.371, 0.341, 0.331, 0.307, 0.287, 0.273, 0.221, 0.171, 0.119, 0.027, 0, 0, 0, 0])
        seat = curve(
            [0.008, 0.014, 0.024, 0.051, 0.103, 0.213, 0.267, 0.287, 0.306, 0.324, 0.351, 0.381, 0.442, 0.482]
        )
        fx = ramp((0.071 - z) / 0.21)
        far = 1 - ramp((y - 1.0) / 0.119)
        along = ramp((1.06 - y) / 0.48)
        a += x * (width - 1)
        a = np.where(abs(a) > 0.531, np.sign(a) * (0.531 + 0.291 * np.tanh((abs(a) - 0.531) / 0.291)), a)
        c += z * (0.427 + fx * 0.597) * along - front * fx
        b += seat - y + 1.03 - LIFT
        b += 0.009 * along * np.sin(33 * x + 19 * z + 13 * y) * ramp((y - 0.11) / 0.187)
        if n in ["sheer_0", "tails_0"]:
            b += 0.006 * far
        if n == "Pendant_":
            b += 0.017 * far
    elif n in PANELS[4:]:
        fall = ramp((1.21 - y) / 0.399)
        s = -1 if n == "sleeve_L" else 1
        a += s * fall * 0.117 * ramp((abs(x) - 0.379) / 0.113)
        lower = 0.337 + 0.011 * ramp((c + 0.37) / 0.231) + 0.011 * np.cos(c * 27 + a * 17)
        h = b - lower
        b += ramp((1.21 - y) / 0.147) * (lower + 0.5 * (h + np.sqrt(h * h + 0.00117)) - b)
    else:
        raise ValueError(f"Unexpected panel {n}")
    return np.stack((a, b, c), 1)


def unit(points):
    lengths = np.linalg.norm(points, axis=1)
    if not np.isfinite(points).all() or np.min(lengths) < 1e-7:
        raise ValueError("Collapsed textile frame")
    return points / lengths[:, None]


def mult(matrices, values):
    return np.einsum("nij,nj->ni", matrices, values)


def sewing_fit(p, rest, name):
    """Allow the wrist to draw up and away from the lap. The inside
    roll of the working sleeve settles behind the fingertips. Use
    bind coordinates so the turned and sheer edges stay together."""
    surface = sculpt(p, rest, name)
    if name == "sleeve_R":
        span = (rest - [.393, .970, -.193]) / [.073, .057, .058]
        ease = np.exp(-np.sum(span * span, axis=1))
        surface += ease[:, None] * [-.0057, -.0057, .019]
    return surface


def panel(actor, name, raw, drape):
    surface = actor.surface(name)
    indices = surface.indices
    rest = surface.rest.astype(float)
    skin = actor.skin[0]
    posed = surface.skin(skin)
    linear = np.einsum("ij,ijkm->ikm", surface.weighted[:, :, 3], skin[surface.bones, :3, :3])
    if np.min(np.linalg.det(linear)) < 0.2:
        raise ValueError(f"{name}: singular seated armature")
    inverse = np.linalg.inv(linear)
    adjusted = rest + mult(inverse, drape(posed, rest, name) - posed)

    # Evaluate the material differential on each side of a vertex, with
    # its original weights held fixed. Use its cofactor for the normal.
    def around(delta):
        return drape(posed + linear @ delta, rest + delta, name)

    step = 0.000041
    differential = np.stack(
        [(around(delta) - around(-delta)) / (2 * step) for delta in step * np.eye(3)], axis=2
    )
    local = inverse @ differential
    determinant = np.linalg.det(local)
    if np.min(determinant) < 0.0001:
        raise ValueError(
            f"{name}: fold turned inside out at {np.argmin(determinant)}, min {determinant.min()}"
        )
    normal = unit(mult(np.linalg.inv(local).transpose(0, 2, 1), raw[indices, 4:7]))
    tangent = mult(local, raw[indices, 8:11])
    tangent = unit(tangent - normal * (normal * tangent).sum(1)[:, None])
    records = np.empty((len(indices), 10), dtype="<f4")
    records[:, 0].view("<u4")[:] = indices
    records[:, 1:4] = adjusted
    records[:, 4:7] = normal
    records[:, 7:10] = tangent
    return records


def fit(actor, drape=sculpt):
    package = actor.package
    raw = (FOLDER / package["vertices"]["path"]).read_bytes()
    if (
        sha256(raw).hexdigest() != package["vertices"]["sha256"]
        or sha256(actor.indices.tobytes()).hexdigest() != package["indices"]["sha256"]
    ):
        raise ValueError("Changed native source mesh")
    values = np.frombuffer(raw, dtype="<f4").reshape(-1, 24)
    pieces = [panel(actor, name, values, drape) for name in PANELS]
    records = np.concatenate(pieces)
    ids = records[:, 0].view("<u4")
    if len(np.unique(ids)) != len(ids):
        raise ValueError("Ambiguous garment vertex")
    return records[ids.argsort()]


def costume(take, drape=sculpt):
    actor = NativeSkin(take)
    data = fit(actor, drape).tobytes()
    return {
        "vertexSHA256": actor.package["vertices"]["sha256"],
        "indexSHA256": actor.package["indices"]["sha256"],
        "sha256": sha256(data).hexdigest(),
        "correctives": b64encode(data).decode("ascii"),
    }
