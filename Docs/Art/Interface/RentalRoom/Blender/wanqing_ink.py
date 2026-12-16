"""Three uneven handwritten characters on the front of the sachet. No typeface or floating glyph meshes."""

import math

import numpy as np
from wanqing_lacquer import centre_grid, field, smooth
from wanqing_landing_maps import silk

# Individual pen lifts in a ten-unit square, left to right and top to bottom.
BRUSH = {
    "陈": (
        ((.8, 1.5), (2.9, 1.36), (2.0, 4), (2.77, 4.94), (2.85, 6.5), (2.22, 7.15), (1.67, 6.74)),
        ((.92, 1.3), (1.06, 4.1), (.97, 8.3), (1.17, 9.36)),
        ((3.57, 2.72), (6.26, 2.28), (9.55, 2.43)),
        ((6.31, .51), (5.61, 2.76), (3.97, 5.14), (6.18, 4.98), (8.92, 4.61)),
        ((6.56, 3.58), (6.71, 6.63), (6.76, 9.08), (5.47, 8.51)),
        ((4.91, 6.39), (4.23, 7.34), (3.22, 8.22)),
        ((7.92, 6.2), (9.01, 7.46), (9.31, 8.23)),
    ),
    "怀": (
        ((1.06, 3.08), (.88, 4.21), (.32, 5.32)),
        ((2.86, 2.57), (3.34, 3.29), (3.57, 3.91)),
        ((2.16, .54), (2.28, 3.77), (2.04, 7.92), (2.24, 9.48)),
        ((3.56, 1.87), (6.17, 1.46), (9.64, 1.05)),
        ((7.31, 1.73), (6.69, 3.08), (5.53, 4.84), (3.63, 6.47)),
        ((6.41, 3.37), (6.26, 7.58), (6.42, 9.3)),
        ((7.23, 4.33), (8.67, 5.74), (9.54, 6.88)),
    ),
    "安": (
        ((4.59, .21), (5.41, 1.44)),
        ((1.62, 2.21), (1.34, 3.17), (.69, 3.71)),
        ((1.55, 2.45), (4.43, 2.07), (8.78, 1.95), (8.17, 3.53)),
        ((4.54, 3.18), (3.97, 4.69), (3.0, 6.67), (5.84, 7.32), (8.51, 8.68), (9.13, 9.27)),
        ((7.15, 4.84), (6.78, 6.07), (5.11, 7.93), (3.45, 8.73), (.9, 9.49)),
        ((.56, 5.17), (4.09, 4.86), (8.66, 4.49), (9.69, 4.77)),
    ),
}
# Baseline, character height, wobble and pen width are deliberately different on every row.
PLACEMENT = (("陈", .489, .634, .171, .094), ("怀", .518, .435, .179, -.188), ("安", .482, .228, .173, .076))


def inscription(size):
    u, v = centre_grid(size, size)
    ink = np.zeros((size, size))
    rng = np.random.default_rng(1512)
    for key, cx, cy, extent, angle in PLACEMENT:
        sx = slice(int((cx - .12) * size), int((cx + .12) * size))
        sy = slice(int((cy - .12) * size), int((cy + .12) * size))
        dx = (u[:, sx] - cx) * 10 / extent
        dy = (cy - v[sy]) * 10 / extent
        x = dx * math.cos(angle) - dy * math.sin(angle) + 5 + .046 * np.cos(3.83 * dy)
        y = dy * math.cos(angle) + dx * math.sin(angle) + 5 + .046 * np.sin(5.11 * dx)
        region = ink[sy, sx]
        for marks in BRUSH[key]:
            force = rng.uniform(.29, .397)
            for j in range(1, len(marks)):
                x0, y0 = marks[j - 1]
                a, b = marks[j][0] - x0, marks[j][1] - y0
                t = np.clip(((x - x0) * a + (y - y0) * b) / (a * a + b * b), 0, 1)
                d = np.hypot(x - x0 - a * t, y - y0 - b * t)
                f = (j - 1 + t) / (len(marks) - 1)
                pressure = force * (.59 + .55 * np.sin(f * 3.68))
                stroke = .827 * smooth((pressure - d + .046) * 11.4) + .173 * np.exp(-((d / (pressure + .087)) ** 2))
                np.maximum(region, stroke, out=region)
    return ink


def pennant(size=1024):
    """The ink soaks into individual fibres. The relief stays continuous across the writing."""
    from wanqing.loom import Needle

    colour, roughness, height = silk(size)
    u, v = centre_grid(size, size)
    rng = np.random.default_rng(27829)
    fibre = field(rng, u, v, 312, 231)
    ink = inscription(size)
    opacity = np.clip(ink * (1 + .197 * fibre), 0, 1)
    woven = Needle(size)
    woven.spray(205, 547, .61)
    woven.spray(804, 494, .592, -1)
    woven.scroll(361, 247, .31)
    woven.scroll(744, 301, .279)
    woven.scroll(581, 112, .367)
    # The loom uses top-down rows, whereas the ink and UVs start at the foot of the pouch.
    yarn = woven.relief[::-1] * (.965 + .216 * fibre)
    warp = np.clip(yarn, 0, 1)
    silk_front = colour + (np.array((.296, .389, .328)) - colour) * warp[:, :, None]
    highlights = (warp ** 3)[:, :, None] * (.437, .281, .127)
    cloth = np.minimum(1, silk_front + highlights)
    pigment = np.array((.518, .103, .071)) * (1. + .199 * height + .18 * fibre)[:, :, None]
    face = cloth + (pigment - cloth) * opacity[:, :, None]
    front = face, roughness + .047 * ink - .131 * warp, height + .273 * warp
    back = colour, roughness, height
    return tuple(np.concatenate((a, b), axis=1) for a, b in zip(front, back, strict=True))
