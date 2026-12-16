"""A shared skin atlas for close hand work, authored on the unposed palm in millimetres."""

import numpy as np
from hand_topology import unit
from uv_fields import bleed, raster

SIZE = 2048
# Encoded sRGB values on the back of the hand, under neutral illumination.
PIGMENT = {"ChenHand": (.782, .612, .546), "QingranHand": (.893, .769, .724)}


def layout(uv):
    """Rotate the small wrist island into the upper left. Keep the original seams and texel density."""
    if uv.ndim != 3 or uv.shape[1:] != (4, 2) or not np.isfinite(uv).all():
        raise ValueError("Expected four UV corners per hand quad")
    arm = uv[:, 0, 1] > .5
    if not arm.any() or arm.all() or np.any((uv[:, :, 1] > .5) != arm[:, None]):
        raise ValueError("Wrist and palm charts do not match the source hand")
    result = (uv - (.5665, .0062)) * 4.98
    result[arm, :, 0] = (uv[arm, :, 1] - .792) * 4.98 + .044
    result[arm, :, 1] = (.752 - uv[arm, :, 0]) * 4.98 + .757
    intrudes = (result[~arm, :, 0].min(axis=1) < .40) & (result[~arm, :, 1].max(axis=1) > .735)
    if intrudes.any() or result.min() < .01 or result.max() > .99:
        raise ValueError("Hand islands overlap or lack a bake margin")
    return result


def knuckles(points, fingers, grain):
    """Two narrow transverse creases at a flexing joint, broader colour below the cuticle."""
    fold, flush, bed, pad, ridges = (np.zeros_like(grain) for _ in range(5))
    for digit, chain in enumerate(fingers * 1000):
        dorsal = np.array([-.63, 0, -.78]) if digit == 0 else np.array([0., 0., -1.])
        for i in (0, 1, 2, 3):
            axis = unit(chain[min(3, i + 1)] - chain[max(0, i - 1)])
            width = unit(np.cross(axis, dorsal))
            radial = np.cross(width, axis)
            rel = points - chain[i]
            distance = np.einsum("ij,ij->i", rel, rel)
            mask = distance < 23 ** 2
            local = rel[mask]
            v, u, z = local @ axis, local @ width, local @ radial
            if i == 3:
                bed[mask] += np.exp(-((v + 4) / 11) ** 2 - (u / 8) ** 2 - ((z - 5) / 9) ** 2)
                # The volar surface catches a narrow highlight. Curved ridges fade before
                # the sides of the distal phalanx, with two to four texels per period.
                softness = np.exp(-((v + 5) / 9) ** 4 - (u / 6.6) ** 4) * np.clip((-z - 1.2) / 3.5, 0., 1.)
                pad[mask] += softness
                arc = np.sqrt((.84 * u) ** 2 + (v + 8.4 + .093 * u) ** 2 + 1.)
                ridges[mask] += softness * np.sin(np.pi * (3.46 * arc + .27 * grain[mask]))
                continue
            blush = np.exp(-distance[mask] / (140 if i == 0 else 96))
            flush[mask] += blush
            if digit == 0 and i == 0:
                continue
            phase = v + .017 * u * u + .24 * np.sin(u * .9 + digit) + .29 * grain[mask]
            depth = np.exp(-(phase / .51) ** 2) + .57 * np.exp(-((phase - 1.54 + .077 * u) / .37) ** 2)
            depth += .39 * np.exp(-((phase + 1.83 - .046 * u) / .32) ** 2)
            strength = (.31, .82, .93)[i]
            fold[mask] += strength * depth * np.exp(-(u / 6.4) ** 2) * np.clip((np.abs(z) - 1.3) / 4., 0, 1)
    return fold, flush, bed, pad, ridges


def variation(points, scale):
    """Non-periodic value noise in bind space. The same point shades identically at a UV seam."""
    p = points / scale
    corner = np.floor(p).astype(np.int32)
    fraction = p - corner
    blend = fraction ** 2 * (3 - 2 * fraction)
    value = np.zeros(len(points))
    coefficients = np.array((17.271, 41.511, 69.173))
    origin = corner @ coefficients
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                offset = (dx, dy, dz)
                phase = origin + np.dot(coefficients, offset)
                weight = np.where(offset, blend, 1 - blend).prod(axis=1)
                value += weight * (2 * np.mod(43758.5453 * np.sin(phase), 1.) - 1)
    return value


def pigment(points, fingers, dye):
    x, y, z = points.T
    grain = variation(points, .48)
    coarse = .63 * variation(points, 3.1) + .37 * variation(points, 6.9)
    folds, flush, bed, pad, ridges = knuckles(points, fingers, grain)
    face = np.clip((z + .17 * y - 4.3) / 9, 0, 1)
    palm = face * np.exp(-((y - 55) / 38) ** 4 - (x / 34) ** 8)
    # The three major flexion furrows taper before the edge of the hand. A short
    # parallel crease softens each dark line without darkening the whole palm.
    palm_lines = (
        (.61, y - 66 + .26 * x + .005 * x * x, (x - 8) / 24),
        (.54, y - 52 - .014 * x * x, (x + 7) / 21),
        (.65, x + .014 * (y - 41) ** 2 + 4, (y - 39) / 27),
        (.26, x - .15 * y - 8 + 1.3 * np.sin(.11 * y), (y - 32) / 18),
    )
    for depth, curve, extent in palm_lines:
        delta = curve + .62 * coarse + .27 * grain
        crease = np.exp(-(delta / .56) ** 2) + .24 * np.exp(-((delta - 1.22) / .39) ** 2)
        folds += depth * palm * np.exp(-extent ** 4) * crease
    folds += .47 * np.exp(-((y + 4 + .009 * x ** 2 + .47 * coarse) / .83) ** 2)
    vessels = np.zeros_like(grain)
    for origin, lean in ((-13, -.13), (10, -.057), (13, .151)):
        curve = x - origin - lean * y + 1.48 * np.sin(.086 * y + origin) + .37 * coarse
        vessels += np.exp(-(curve / 2.14) ** 2 - ((y - 32) / 47) ** 4) * (1 - face)
    rosy = np.minimum(1.12, .84 * flush + .85 * bed + .58 * pad)
    tone = dye + rosy[:, None] * (.059, -.036, -.044) + palm[:, None] * (.033, .005, .011)
    tone -= vessels[:, None] * (.042, .008, -.002)
    tone *= (1 + .019 * grain + .054 * coarse - .143 * folds)[:, None]
    # The millimetre-scale relief is independent of the size of the atlas.
    height = .012 * grain + .026 * coarse + .041 * vessels - .102 * folds + .009 * ridges
    roughness = .622 + .059 * coarse + .051 * grain + .104 * folds + .046 * palm
    roughness += .033 * ridges - .118 * pad - .073 * bed - .039 * flush
    return tone, height, np.clip(roughness, .38, .82)


def fields(source, dye, size, *, tint=None):
    """sRGB, relief in millimetres and linear roughness, in Blender's bottom-up order."""
    rest, faces, fingers, uv = source
    xyz = raster(rest * 1000, faces, layout(uv), size)
    covered = np.isfinite(xyz[:, :, 0])
    surface = np.empty((size, size, 5), np.float32)
    surface[:] = (*dye, 0., .622)
    row, col = np.nonzero(covered)
    if not size * size * .22 < len(row) < size * size * .85:
        raise ValueError(f"Invalid coverage on the hand atlas: {len(row)} of {size ** 2}")
    for start in range(0, len(row), 120_000):
        block = slice(start, start + 120_000)
        index = row[block], col[block]
        tone, height, roughness = pigment(xyz[index], fingers, dye)
        if tint is not None:
            tone = np.asarray(tint(xyz[index], tone))
            if tone.shape != (len(index[0]), 3) or not np.isfinite(tone).all() or tone.min() < 0. or tone.max() > 1.:
                raise ValueError("Invalid hand pigment")
        surface[index] = np.column_stack((tone, height, roughness))
    bleed(surface, covered, max(2, round(size / 170)))
    return surface


def bake(source, prefix, size=SIZE):
    """The two close-up actors carry a tangent normal map instead of a height field."""
    surface = fields(source, PIGMENT[prefix], size)
    dy, dx = np.gradient(surface[:, :, 3], 360 / size)
    normals = np.stack((-dx, -dy, np.ones_like(dx)), axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    return surface[:, :, :3], .5 + .5 * normals, surface[:, :, 4]


def keratin(prefix, size=512):
    """The pale lunula, nail bed and free edge under a lightly striated clear surface."""
    axis = (np.arange(size, dtype=np.float32) + .5) / size
    u, t = axis[None, :] * 2 - 1, axis[:, None]
    return nail_surface(prefix, u, t, size)


def nail_surface(prefix, u, t, size):
    """Sample the same plate in the close-up chart and on the travelling hands."""
    color = {"ChenHand": (.867, .647, .576), "QingranHand": (.932, .719, .679)}[prefix]
    fibre = .69 * np.sin(109 * u + 2 * t) + .43 * np.cos(186 * u - 3.5 * t)
    ridge = .009 * fibre + .004 * np.sin(37 * u + t)
    root = .19 - .276 * u ** 2
    crescent = np.clip((root - t + .041) / .081, 0, 1) * .39
    tip = np.clip((t + .063 * u ** 2 - .918 + ridge * .31) / .031, 0, 1) * .77
    tint = (crescent + tip)[..., None]
    rgb = (1 - tint) * color + tint * (.994, .877, .801)
    cuticle = np.exp(-((t - .033) / .021) ** 2)
    edge = 1 - .131 * np.abs(u) ** 5 - .195 * np.exp(-t / .029) - .072 * np.exp(-((t - .86) / .077) ** 2)
    data = rgb * (edge + ridge + .043 * cuticle)[..., None]
    roughness = .368 + .037 * fibre + .069 * np.abs(u) ** 3 + .117 * cuticle + .088 * tip
    relief = (.079 * fibre + .28 * cuticle + .17 * tip) * (size / 512.)
    return data, roughness, relief
