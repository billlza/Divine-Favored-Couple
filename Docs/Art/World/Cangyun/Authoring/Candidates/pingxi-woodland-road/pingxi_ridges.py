"""Scree on the steeper flanks, meadow benches and trees planted on the actual slope."""

import math
import random

import numpy as np
from landscape import grid, ground_at, noise, smooth
from pingxi_materials import STONE, SURFACE_UV, paint, scanned

LAYER = "Fields and windbreaks"


def shale():
    rock = scanned("Grass and exposed shale", STONE, (.119, .136, .08), (.62, .684, .525),
                   (14.6, 17.3, 11.), .217, warm=.26)
    paint(rock, LAYER, .51)
    return rock


def ridge(index, x, y, z, rows, seed, collection, material):
    hill = grid(f"Terraced ridge {index + 1}", x, y, z, collection, material, "field_ridge")
    dy, dx = np.gradient(z, y[:, 0], x[0])
    slope = np.hypot(dx, dy)
    patches = noise(x, y, 8.2, seed + 2)
    plots = smooth(.22, .80, .5 + .34 * np.sin((z + .9 * noise(x, y, 15, seed + 4)) * 2.83)
                   + .30 * noise(x, y, 10, seed + 3))
    grass = (.042, .061, .026) + rows[..., None] * (.071, .068, .033)
    grass *= (.46 + .72 * plots + .31 * patches)[..., None]
    bare = smooth(.32, 1.02, slope + .19 * patches)
    earth = (.84 + .21 * patches)[..., None] * (.144, .123, .099)
    pigment = grass + bare[..., None] * (earth - grass)
    exposure = .59 + .31 * bare + .084 * patches
    layer = hill.data.color_attributes.new(name=LAYER, type="BYTE_COLOR", domain="POINT")
    layer.data.foreach_set("color", np.dstack((pigment, exposure)).astype(np.float32).ravel())
    # Run the grain up the slope as well as across the flatter field ledges.
    uv = np.stack((x + .173 * z, y + .53 * z), axis=-1).astype(np.float32).reshape(-1, 2)
    corners = np.empty(len(hill.data.loops), np.int32)
    hill.data.loops.foreach_get("vertex_index", corners)
    hill.data.uv_layers.new(name=SURFACE_UV).uv.foreach_set("vector", uv[corners].ravel())
    return hill


def windbreak(hill, records):
    """Broken lines of coppice between the last roofs and the two cultivated benches."""
    rng = random.Random(8283)
    for i, depth in enumerate((74., 87., 103., 138.)):
        for j in range(65):
            x = (j - 32) * 1.76 + rng.uniform(-.73, .73)
            y = depth + 4.1 * math.sin(.138 * x + 2.3 * i) + rng.uniform(-2.1, 2.1)
            cover = float(noise(x, y, 8.83, 274))
            if cover < -.29 and rng.random() < .71:
                continue
            scale = rng.uniform(.392, .78) + .163 * cover
            records.append({"position": (x, y, ground_at(hill, x, y) - .117), "scale": scale,
                            "rotation": rng.uniform(0, math.tau), "variant": rng.randrange(3)})


def sink_roots(records, library, surface):
    """A centre sample alone can leave the downhill side of a trunk open to the sky."""
    bases = []
    for tree in library.objects:
        points = np.empty((len(tree.data.vertices), 3), np.float32)
        tree.data.vertices.foreach_get("co", points.ravel())
        ring = points[points[:, 2] < points[:, 2].min() + .145]
        if len(ring) not in (6, 9):
            raise ValueError(f"Invalid root ring on {tree.name}")
        bases.append(ring)
    for plant in records:
        x, y, z = plant["position"]
        angle = plant["rotation"]
        c, s = math.cos(angle), math.sin(angle)
        ring = bases[plant["variant"]] * plant["scale"]
        floor = min(ground_at(surface, x + c * u - s * v, y + s * u + c * v) - w for u, v, w in ring.tolist())
        plant["position"] = (x, y, min(z, floor - .055))
