"""Chen's turned wool cuffs for the two grips and the reach at the door."""

import math

import numpy as np
from hand_topology import unit
from surface_image import chart, glaze
from wanqing_lacquer import centre_grid, field
from workshop import mesh


def knit():
    """Two legs of a loop lean towards each other. Keep the worn fibres rougher than the rows below."""
    u, v = centre_grid(1024, 1024)
    rng = np.random.default_rng(7783)
    twist = field(rng, u, v, 23, 13)
    wale = math.tau * (55 * u + .145 * twist)
    yarn = math.tau * (67 * v + .091 * field(rng, u, v, 11, 21))
    loops = np.cos(yarn + 2.4 * np.cos(wale))
    pairs = .52 * np.sin(wale) ** 2 + .29 * np.cos(wale) + .30 * loops
    nap = field(rng, u, v, 365, 445)
    wear = field(rng, u, v, 112, 18)
    raised = pairs - .26 + .31 * nap + .17 * wear
    rgb = np.array((.219, .225, .242)) * (1 + .39 * raised + .088 * twist)[:, :, None]
    glaze("Chen cuff", rgb, .782 - .085 * pairs + .081 * nap, height=.62 * raised)


def cuff(parent, direction, *, name="Ribbed cuff"):
    """Turn the ribbed cuff back inside. Carry the opening past the actual cut edge of the hand."""
    rows = ((.041, .018), (.046, .012), (.051, .007), (.054, .008), (.055, .013), (.056, .024),
            (.057, .053), (.058, .057), (.054, .062), (.066, .069), (.069, .094), (.066, .13),
            (.077, .16), (.078, .207), (.082, .251), (.073, .27), (.0001, .288))
    count = 144
    axis = unit(direction)
    across = unit(np.cross(axis, (0, 0, 1)))
    normal = np.cross(across, axis)
    points, faces, uv = [], [], []
    for j, (radius, along) in enumerate(rows):
        for i in range(count + 1):
            a = math.tau * i / count
            folds = .012 * math.cos(14 * a) + .053 * math.sin(8 * a - along * 19) + .038 * math.sin(3 * a + along * 32)
            if along <= .062:
                folds += .019 * math.cos(32 * a - along * 4)
            drift = axis * (along + .0036 * math.cos(a * 2 + 16 * along))
            offset = radius * (1 + folds) * (across * math.cos(a) + .839 * normal * math.sin(a))
            points.append(tuple(drift + offset))
            uv.append((2 * i / count, along / .191))
            if j and i:
                k = len(points) - 1
                faces.append((k - count - 2, k - 1, k, k - count - 1))
    return chart(mesh(name, points, faces, "Chen cuff", parent, smooth=True), uv)
