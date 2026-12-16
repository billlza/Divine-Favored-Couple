"""Retain Yueying's tree silhouette. Refit every hanging spray to a living parent bough."""

import math
from itertools import pairwise

import numpy as np
from illustration_strands import curve
from surface_image import glaze
from wanqing_lacquer import centre_grid, field, smooth
from wanqing_mesh import components, points
from workshop import GRAIN_UV, MAT, tube_geometry

BARK = "Willow bark"
LEAF = "Willow fronds"
LEAVES = (0.0, .26, .59, .81, 1.0)
UP = np.array((0., 0., 1.))


def finish():
    """Eight lanceolate leaves, each with a midrib, oblique veins and a lighter growing tip."""
    u, v = centre_grid(1024, 1024)
    rng = np.random.default_rng(711)
    tones = np.array(((.284, .403, .227), (.331, .478, .301), (.201, .392, .264), (.396, .513, .297),
                      (.507, .596, .357), (.491, .619, .423), (.356, .532, .372), (.614, .652, .389)))
    lane = np.floor(u * len(tones)).astype(int)
    x = (u * len(tones) - lane - .5) * 2
    mottling = field(rng, u, v, 82, 87)
    grain = field(rng, u, v, 263, 189)
    rib = np.exp(-np.square(x * 24))
    edge = smooth((np.abs(x) - .70) * 4.2)
    warp = v - .117 * np.abs(x) ** .86 - .009 * mottling
    veins = np.maximum(0., np.cos(math.tau * warp * 12 + .6 * np.sin(v * 18))) ** 9
    tint = .77 + .269 * smooth(v) + .075 * mottling + .043 * grain + .073 * edge
    colour = tones[lane] * tint[:, :, None]
    colour += (rib + .24 * veins)[:, :, None] * (.191, .177, .073)
    roughness = .576 + .069 * mottling + .032 * grain - .108 * rib
    relief = .229 * rib + .064 * veins + .037 * grain - .044 * edge + .142 * mottling
    glaze(LEAF, colour, roughness, height=relief, repeat=False)


def foot_of(p, line):
    """Closest point along a piecewise linear centreline."""
    delta = np.diff(line, axis=0)
    t = np.clip(np.sum((p - line[:-1]) * delta, axis=1) / np.sum(delta * delta, axis=1), 0., 1.)
    nearest = line[:-1] + delta * t[:, None]
    return nearest[np.argmin(np.linalg.norm(nearest - p, axis=1))]


class Crown:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.slots = []
        self.uv = []

    def add(self, vertices, faces, corners, slot):
        start = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(index + start for index in face) for face in faces)
        self.slots.extend([slot] * len(faces))
        self.uv.extend(corners)

    def wood(self, path, radii, sides, grain):
        """Cut the bark along one seam. The grain follows arc length through every fork."""
        delta = np.gradient(path, axis=0)
        tangent = delta / np.linalg.norm(delta, axis=1, keepdims=True)
        guide = np.eye(3)[np.argmin(np.max(np.abs(tangent), axis=0))]
        vertices, faces = tube_geometry(path, radii, sides, guide=guide)
        rings = np.array(vertices).reshape(len(path), sides, 3)
        arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        theta = np.arange(sides) * (math.tau / sides)
        # Longitudinal flutes swell into broad feet. Avoid stepping the rounded crown.
        angle = theta[None] + .074 * np.sin(arc[:, None] * 1.22 + .31 * theta[None])
        factor = 1 + .056 * np.sin(angle * 5) + .023 * np.cos(angle * 9)
        if sides == 32:
            factor += np.exp(-arc[:, None] * 2.42) * (.151 + .153 * np.cos(6 * angle))
        rings += (rings - path[:, None]) * (factor - 1)[:, :, None]
        uv = []
        loops = max(1, round(math.tau * max(radii) / grain))
        for a, b in pairwise(arc):
            for i in range(sides):
                x, y = (i / sides) * loops, ((i + 1) / sides) * loops
                uv.extend(((x, a / grain), (y, a / grain), (y, b / grain), (x, b / grain)))
        for face in faces[-2:]:
            uv.extend((.5 + .45 * math.cos(theta[j % sides]), .5 + .45 * math.sin(theta[j % sides])) for j in face)
        self.add(rings.reshape(-1, 3), faces, uv, 0)

    def leaf(self, original, root, lane):
        tip = original[2] - original[0]
        reach = np.linalg.norm(tip[:2])
        if reach < .01 or tip[2] >= 0:
            raise ValueError("Invalid willow leaf spine")
        direction = tip.copy()
        direction[2] = 0
        direction /= reach
        side = np.cross(UP, direction)
        length = -tip[2]
        vertices = [root]
        uv = [(.5, 0.)]
        for t in LEAVES[1:-1]:
            bend = math.sin(math.pi * t)
            mid = root + tip * t + (.209 * direction + .052 * UP) * (bend * length)
            width = (.086 - .021 * t) * length * bend ** .72
            wing = side + UP * (.36 * t - .192)
            vertices.extend((mid - width * wing, mid + direction * (.23 * width), mid + width * wing))
            uv.extend(((0., t), (.5, t), (1., t)))
        vertices.append(root + tip)
        uv.append((.5, 1.))
        faces = [(0, 1, 2), (0, 2, 3), (7, 10, 8), (8, 10, 9)]
        faces.extend((j, j + 3, j + 4, j + 1) for j in (1, 2, 4, 5))
        self.add(vertices, faces, [((lane + .06 + .88 * uv[i][0]) / 8, .03 + .94 * uv[i][1]) for f in faces for i in f], 1)

    def replace(self, data, *, bark=BARK, foliage=LEAF):
        data.clear_geometry()
        data.materials.clear()
        data.materials.append(MAT[bark])
        data.materials.append(MAT[foliage])
        data.from_pydata(self.vertices, [], self.faces, shade_flat=False)
        data.polygons.foreach_set("material_index", np.array(self.slots, np.int32))
        layer = data.uv_layers.new(name=GRAIN_UV)
        layer.uv.foreach_set("vector", np.asarray(self.uv, np.float32).ravel())
        data.update()
        if data.validate():
            raise ValueError(f"Invalid tree geometry on {data.name}")


def sprout(stage):
    trees = [obj for obj in stage.objects if obj.name.startswith("Bank willow ")]
    if len(trees) != 5 or len({obj.data for obj in trees}) != 1:
        raise ValueError("Expected five placements of the same willow")
    model = trees[0].data
    xyz = points(model).astype(float)
    bounds = components(model)
    parts = [xyz[i:j] for i, j in pairwise(bounds)]
    if len(parts[0]) != 96 or [len(p) for p in parts].count(21) != 24:
        raise ValueError("Unrecognised source willow")
    finish()
    crown = Crown()
    trunk = curve(parts[0].reshape(-1, 16, 3).mean(axis=1), 41)
    size = np.interp(np.linspace(0., 5., len(trunk)), np.arange(6), [.49, .43, .36, .28, .22, .069])
    crown.wood(trunk, size.tolist(), 32, 1.81)
    rng = np.random.default_rng(3102)
    offset, shoots = 1, 0
    while offset < len(parts):
        if len(parts[offset]) != 21:
            raise ValueError(f"Expected a bough at component {offset}")
        limb = curve(parts[offset].reshape(-1, 7, 3).mean(axis=1), 9)
        limb[0] = foot_of(limb[0], trunk)
        # A branch almost parallel to the leader can be swallowed by its rounded shoulder.
        # Open just the crowded forks while leaving the original root and tangent in place.
        radial = limb[-1] - foot_of(limb[-1], trunk)
        room = np.linalg.norm(radial)
        if room < .01:
            raise ValueError(f"Coincident fork at component {offset}")
        if room < .64:
            limb += np.linspace(0., 1., len(limb))[:, None] ** 1.75 * radial * (.64 / room - 1)
        crown.wood(limb, np.linspace(.098, .019, 9).tolist(), 12, .82)
        offset += 1
        while offset < len(parts) and len(parts[offset]) == 15:
            old = parts[offset].reshape(-1, 5, 3).mean(axis=1)
            line = curve(old, 11)
            start = foot_of(old[0], limb)
            bend = np.linspace(0., 1., 11)
            line += (1. - bend[:, None]) ** 4 * (start - old[0])
            line += np.sin(bend[:, None] * math.tau) * rng.uniform((-.078, -.063, 0), (.028, .074, 0))
            crown.wood(line, np.linspace(.014, .0023, 11).tolist(), 6, .47)
            leaves = parts[offset + 1:offset + 19]
            if len(leaves) != 18 or any(len(leaf) != 5 for leaf in leaves):
                raise ValueError(f"Missing leaves at component {offset}")
            for leaf in leaves:
                at = np.interp(leaf[0, 2], old[::-1, 2], [10, 5, 0])
                i = min(9, int(at))
                root = line[i] + (line[i + 1] - line[i]) * (at - i)
                crown.leaf(leaf, root, int(rng.integers(8)))
            offset += 19
            shoots += 1
    if shoots != 176:
        raise ValueError(f"Expected 176 willow sprays, found {shoots}")
    crown.replace(model)
    print(f"Willow, 24 limbs, {shoots} hanging stems, {18 * shoots} leaves on each of five bankside trees", flush=True)
