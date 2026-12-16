"""Small repairs on the old garments. Work in coordinates of the actual draped cloth.

One grid step follows a ring or a meridian. A patch, its stitching and the hanging
ends form a single mesh. Store their longitudinal position to reproduce the same
chest/forearm weighting as the sleeve underneath the repair.
"""

import numpy as np
from lib import scene
from lib.paths import require

from .geometry import unit


class Needlework:
    def __init__(self, fabric):
        self.fabric = fabric
        self.positions = []
        self.corners = []
        self.uv = []
        self.rows = []
        self.slots = []

    def surface(self, row, column):
        i, j = np.floor(row).astype(int), np.floor(column).astype(int)
        require(i.min() >= 0 and i.max() + 1 < len(self.fabric), "Stitch beyond the cut edge")
        v = (row - i)[..., None]
        u = (column - j)[..., None]
        j %= self.fabric.shape[1]
        following = (j + 1) % self.fabric.shape[1]
        a, b = self.fabric[i, j], self.fabric[i, following]
        c, d = self.fabric[i + 1, j], self.fabric[i + 1, following]
        top = a + u * (b - a)
        bottom = c + u * (d - c)
        tangent = (1 - v) * (b - a) + v * (d - c)
        return top + v * (bottom - top), unit(np.cross(tangent, bottom - top))

    def grid(self, points, uv, rows, slot):
        h, w, _ = points.shape
        offset = len(self.rows)
        self.positions.extend(points.reshape(-1, 3))
        self.uv.extend(uv.reshape(-1, 2))
        self.rows.extend(rows.ravel())
        first = np.arange(h * w).reshape(h, w)[:-1, :-1].ravel() + offset
        self.corners.extend((first[:, None] + [0, 1, w + 1, w]).ravel())
        self.slots.extend([slot] * len(first))

    def patch(self, row, column, height, width):
        """A remnant on a slight bias. Turn in the four sides and pierce both fabrics."""
        def place(u, v):
            r = row + height * (v + .021 * np.sin(9 * u) + .076 * u)
            c = column + width * (u - .035 * v + .014 * np.sin(16 * v))
            return r, c

        u, v = np.meshgrid(np.linspace(-.5, .5, 29), np.linspace(-.5, .5, 21))
        r, c = place(u, v)
        p, n = self.surface(r, c)
        edge = np.maximum(np.abs(u), np.abs(v))
        fold = .0014 + .00074 * np.exp(-((edge - .443) / .037) ** 2) - .0025 * (edge > .49)
        self.grid(p + n * fold[..., None], np.stack((u * .19 + .42, v * .204 + .36), axis=-1), r, 0)

        for side in (-1, 1):
            for upright in (True, False):
                count = 11 if upright else 13
                for i in range(count):
                    if side == 1 and i == 4 and not upright:
                        continue  # A missing stitch in the upper row.
                    along = (i + np.array([.09, .50, .78])) / count * .941 - .47
                    across = side * (.435 + .018 * np.cos(4 * i + along * 12))
                    stitch_r, stitch_c = place(across, along) if upright else place(along, across)
                    self.stitch(stitch_r, stitch_c, np.array([.0009, .00274, .0009]), .0006)

    def stitch(self, rows, columns, lift, radius, *, slot=1):
        pos, normal = self.surface(rows, columns)
        guide = pos + lift[:, None] * normal
        width = unit(np.cross(np.gradient(guide, axis=0), normal))
        # An arch, embedded at both ends. Its underside is covered by the fabric.
        t = np.linspace(0, np.pi, 4)
        points = guide[:, None, :] + np.asarray(radius)[..., None, None] * (
            normal[:, None, :] * np.sin(t)[None, :, None] + width[:, None, :] * np.cos(t)[None, :, None])
        self.grid(points, np.zeros((*points.shape[:2], 2)), np.repeat(rows[:, None], len(t), axis=1), slot)

    def running(self, row, pitch, phase):
        """Follow the binding at a physical pitch, including where the bag opens out below the wrist."""
        start = int(row)
        ring = self.fabric[start] + (row - start) * (self.fabric[start + 1] - self.fabric[start])
        run = np.linalg.norm(np.roll(ring, -1, axis=0) - ring, axis=1)
        distance = np.r_[0., np.cumsum(run)]
        count = round(distance[-1] / pitch)
        require(count > 1 and run.min() > 1.e-6, "Collapsed seam on a turned cuff")
        for i in range(count):
            pull = .058 * np.sin(i * 1.67 + phase)
            t = np.array([.08, .23, .50, .68]) + pull
            columns = np.interp((i + t) * distance[-1] / count, distance, np.arange(len(distance)))
            line = row + .064 * np.sin(i * .73 + phase + t)
            self.stitch(line, columns, np.array([-.00052, .00043, .00046, -.00052]), .00031)

    def frayed_edge(self, hem, column, seed):
        """Sparse surviving weft and broken ends just beyond the turned hem."""
        rng = np.random.default_rng(seed)
        for angle in np.arange(-6, 7):
            col = column + angle + rng.uniform(-.22, .23)
            end = rng.uniform(.0016, .0062)
            self.stitch(hem + np.array([-1.36, -.08, .12, .28]),
                        np.array([col, col + .023, col - .11, col + rng.uniform(-.37, .42)]),
                        np.array([-.0005, .00061, .00265, end]), np.array([.00039, .00052, .00032, .00009]))

    def piece(self, name, collection, materials):
        corners = np.asarray(self.corners)
        obj = scene.mesh_object(name, self.positions, corners, np.arange(0, len(corners), 4),
                                collection, uv=np.asarray(self.uv)[corners])
        for material in materials:
            obj.data.materials.append(material)
        obj.data.polygons.foreach_set("material_index", np.asarray(self.slots, np.int32))
        return obj, np.asarray(self.rows)
