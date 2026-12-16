"""Framed openings in the earthen infill. Local Y points into the house from the street."""

import math
from dataclasses import dataclass

import numpy as np
from architecture import beam, box
from landscape import group, mesh_object
from pingxi_stems import Stems, rings
from youdu_layout import place

POSTS = 13
COURSES = 22


@dataclass(frozen=True)
class Windows:
    centres: tuple[float, ...]
    height_above_floor: float
    width: float
    height: float
    woven: bool


def pierced_wall(target, clay, bounds, thickness, windows):
    """Remove complete cells at the jambs and return the boundary into the reveal."""
    left, right, bottom, top = bounds
    x = [left]
    for centre in windows.centres:
        x.extend((centre - windows.width / 2, centre + windows.width / 2))
    x.append(right)
    z = [bottom, windows.height_above_floor - windows.height / 2, windows.height_above_floor + windows.height / 2, top]
    if min(np.diff(x)) <= 0 or min(np.diff(z)) <= 0 or thickness < .2:
        raise ValueError(f"Invalid window spacing on {target.name}")

    stride = len(x)
    back = stride * len(z)
    vertices = [(u, depth, v) for depth in (0., thickness) for v in z for u in x]
    faces, boundary = [], set()
    for row in range(len(z) - 1):
        for column in range(stride - 1):
            if row == 1 and column % 2:
                continue
            a = row * stride + column
            front = (a, a + 1, a + stride + 1, a + stride)
            faces.extend((front, tuple(i + back for i in reversed(front))))
            for start, end in zip(front, front[1:] + front[:1], strict=True):
                if (end, start) in boundary:
                    boundary.remove((end, start))
                else:
                    boundary.add((start, end))
    faces.extend((a, a + back, b + back, b) for a, b in sorted(boundary))
    obj = mesh_object("Clay returns at window reveals", vertices, faces, target, clay, "window_wall")
    edge = obj.modifiers.new("Worn edges of the reveal", "BEVEL")
    edge.width, edge.segments = .015, 2


def weave(target, material, width, height, seed):
    """Round uprights against the narrow side of each split, alternating above and below."""
    rng = np.random.default_rng(seed)
    uprights = Stems(seed + 45)
    x = np.linspace(-width / 2 + .102, width / 2 - .102, POSTS) + rng.uniform(-.004, .004, POSTS)
    depth = .015 + rng.uniform(-.0017, .0017, POSTS)
    radius = rng.uniform(.0077, .0094, POSTS)
    for u, y, r in zip(x, depth, radius, strict=True):
        z = height / 2 - .017
        post = rings([(u, y, -z), (u, y, 0.), (u, y, z)], (r, 0, 0), (0, r, 0))
        staining = np.array([.36, 1., .84])[:, None, None]
        uprights.add(post, staining * (.137, .086, .049) * rng.uniform(.54, 1.12))
    uprights.emit("Round willow uprights", target, material, "wattle_uprights")

    # Put a cross section exactly at every contact, with two in between.
    # Radius and depth come from the actual post at that crossing.
    strips = Stems(seed + 68)
    step = np.linspace(-1., POSTS, 3 * (POSTS + 1) + 1)
    end = width / 2 - .019
    along = np.interp(step, np.arange(-1, POSTS + 1), np.r_[-end, x, end])
    base = np.interp(step, np.arange(POSTS), depth)
    gauge = np.interp(step, np.arange(POSTS), radius)
    for row, h in enumerate(np.linspace(-height / 2 + .074, height / 2 - .074, COURSES)):
        half = rng.uniform(.0031, .0045)
        size = rng.uniform(.0092, .0122)
        y = base + (gauge + half + .00036) * np.cos(math.pi * (step + row))
        z = h + rng.uniform(-.002, .002) + rng.uniform(-.006, .006) * along
        z += .0023 * np.sin(9 * along + row * 2.42) + .0008 * np.cos(21 * along + row * .27)
        strip = rings(np.column_stack((along, y, z)), (0, half, 0), (0, 0, size))
        wear = .97 + .127 * np.sin(7.8 * along + row) - .56 * (along / end)**4
        strips.add(strip, wear[:, None, None] * (.216, .119, .049) * rng.uniform(.22, 1.27))
    strips.emit("Interlaced willow strips", target, material, "wattle_strips")


def fit(target, m, frame, seed):
    w, h = frame.width, frame.height
    # Face the inside of the recess with old wood. The light on the split willow
    # should not be shared with the darker boards behind it.
    box("Interior shutter", (0, .159, 0), (w + .014, .035, h + .014), target, m["oldwood"], .006)
    if frame.woven:
        weave(target, m["wicker"], w, h, seed)
    else:
        for i, u in enumerate(np.linspace(-w * .42, w * .42, 7)):
            part = box("Worn vertical shutter board", (u, .034, 0), (w * .134, .044, h - .027), target, m["wood"], .004)
            part.rotation_euler.y = .004 * math.sin(i * 13.1 + seed)
        for z in (-.245, .245):
            box("Crosspiece on the shutter", (0, -.003, z), (w - .094, .034, .058), target, m["oldwood"], .004)
            for u in (-w * .392, w * .392):
                beam("Oak pin", (u, -.026, z), (u, .027, z), .010, target, m["wood"], vertices=9)
    for side in (-1, 1):
        box("Window side rail", (side * w / 2, .012, 0), (.083, .144, h - .071), target, m["oldwood"], .007)
        box("Window horizontal rail", (0, -.008, side * h / 2), (w + .10, .139, .092), target, m["oldwood"], .009)
        for u in (-w / 2, w / 2):
            beam("Mortise pin", (u, -.086, side * h / 2), (u, -.039, side * h / 2), .012,
                 target, m["wood"], vertices=10)


def build_panel(house, m, clay, bounds, thickness, frame, origin, yaw, seed):
    panel = group(f"{house.name} window wall {seed}", house)
    pierced_wall(panel, clay, bounds, thickness, frame)
    for i, x in enumerate(frame.centres):
        opening = group(f"{panel.name} insert {i + 1}", panel)
        fit(opening, m, frame, seed * 37 + i)
        place(opening, (x, 0., frame.height_above_floor), 0.)
    place(panel, origin, yaw)
