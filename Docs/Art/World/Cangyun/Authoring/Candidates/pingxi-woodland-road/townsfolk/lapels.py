"""Project the two crossed bindings onto the folded coat, from the neck to the sash."""

from dataclasses import dataclass

import numpy as np
from mathutils.bvhtree import BVHTree

from .forms import Cords, smooth


@dataclass(frozen=True)
class Front:
    """Draft in true widths across the chest, without widening the V at the shoulder seam."""

    tree: BVHTree
    top: float

    def lay(self, x, drop, thickness):
        """Return the front intersection on the actual triangles, in the figure's local frame."""
        xs, zs, lift = np.broadcast_arrays(x, self.top - drop, thickness)
        points = np.empty((xs.size, 3))
        for i, (u, z) in enumerate(zip(xs.ravel(), zs.ravel(), strict=True)):
            hit, normal, _, _ = self.tree.ray_cast((u, -.35, z), (0, 1, 0), .36)
            if hit is None or normal.y >= -.16:
                raise ValueError(f"Binding outside coat at {u}, {z} with normal {normal}")
            points[i] = hit
        points[:, 1] -= lift.ravel()
        return points.reshape(*xs.shape, 3)


def facing(drop):
    """Run down from the side of the neck, then pass over the heart and beneath the belt."""
    return .034 + .014 * smooth(.002, .046, drop) - .385 * drop - .008 * smooth(.105, .32, drop)


def underlayer(person, front):
    drop = np.linspace(.107, .0027, 56)[:, None]
    width = facing(drop)
    lining = front.lay(width * np.linspace(-1., 1., 31), drop, .00148)
    person.panel("Linen under-jacket", lining, "reed" if person.older else "flax")
    # Cap the two narrow welts inside the cut. They disappear under the upper binding.
    hem = Cords(6)
    for bias in (0., .005):
        run = drop[:, 0]
        x = .030 - .698 * run - bias
        valid = np.abs(x) < facing(run) - .0012
        hem.length(front.lay(x[valid], run[valid], .00183), .00055)
    hem.emit(person, "Under-jacket seam", person.pattern.under)


def strip(person, front, direction, reach):
    """The exposed flap continues down to the sash. Turn its selvedges in and tack along the fold."""
    rows = 1 + int(np.ceil(reach / .00265))
    drop = np.linspace(reach, .0027, rows)[:, None]
    across = np.linspace(-1, 1, 17)
    axis = direction * facing(drop)
    full = direction < 0
    under = smooth(.047, .079, drop) * smooth(.18, .128, drop)
    height = .00336 + .00184 * smooth(.14, .078, drop) + (.00448 if full else 0.) * under
    face = height + .00082 * np.cos(1.8 * across) - .00042 * across ** 8
    # Small, long folds in the turn of the cloth catch grazing light above the stitches.
    face += .00038 * np.sin(9.1 * across + 16 * drop) * (1. - across**4)
    strip = front.lay(axis + across * (.0128 + .004 * smooth(.009, .041, drop)), drop, face)
    panel = person.panel("Crossed lapel", strip, person.pattern.under)
    panel["front_flap"] = full
    seam = Cords(6)
    for j in (1, -2):
        seam.length(strip[:, j] - (0., .00015, 0.), .00071)
    binding = seam.emit(person, "Bound lapel", person.pattern.waist)
    binding["front_flap"] = full
    thread = Cords(4)
    for j in (3, -4):
        for k in range(1, rows - 2, 3):
            a, b, c = strip[k:k + 3, j]
            thread.length((a, b - (0., .00043, 0.), .32 * b + .68 * c), .00035)
    stitching = thread.emit(person, "Tacking thread", "flax" if person.older else "reed")
    stitching["front_flap"] = full


def bind(person, coat, top, belt):
    front = Front(coat, top)
    underlayer(person, front)
    strip(person, front, 1, .124)
    strip(person, front, -1, top - belt - .015)
