"""The gravel terraces, shallow channel and distant ridges of the flute bank. Units are metres."""

import math

import numpy as np

from workshop import MAT, mesh, metric_uv, tube


class Riverbank:
    water_z = -0.115
    # Cross-stream axes are fixed in the landscape, independent of the live camera.
    across = np.array([0.905, -0.425]) / np.hypot(0.905, 0.425)
    inland = np.array([-across[1], across[0]])

    def __init__(self, mark):
        self.origin = np.array(mark[:2])
        self.sole = mark[2] + 0.008

    @staticmethod
    def ease(x):
        u = np.clip(x, 0, 1)
        return u * u * (3 - 2 * u)

    @staticmethod
    def margins(u):
        near = 0.86 + 0.43 * np.sin(0.76 * u + 0.4) + 0.18 * np.sin(1.62 * u - 0.7) - 0.12 * u
        far = near + 3.35 + 0.63 * np.cos(0.53 * u + 0.2) + 0.34 * np.sin(0.26 * u)
        return near, far

    def height(self, u, v):
        near, far = self.margins(u)
        field = 0.018 * np.sin(2.4 * u + 1.7 * v) + 0.012 * np.sin(4.5 * v - 2.7 * u)
        bed = self.water_z - 0.24 * self.ease((v - near) / 0.9) * self.ease((far - v) / 0.7)
        bed += 0.17 * self.ease((near - v) / 0.9)
        bed += (0.42 + 0.16 * np.sin(0.91 * u)) * self.ease((v - far) / 0.95)
        bed += 0.24 * self.ease((v - far - 0.8) / 2.2)
        bed += field + 0.035 * np.sin(0.53 * u + 0.44 * v)
        # A compact level patch meets the soles of the animated performer.
        return self.sole + (bed - self.sole) * self.ease((np.hypot(u, v) - 0.41) / 0.40)

    def locations(self, u, v, height):
        u, v, height = np.broadcast_arrays(u, v, height)
        xy = self.origin + u[..., None] * self.across + v[..., None] * self.inland
        return np.column_stack((xy.reshape(-1, 2), height.ravel()))

    def point(self, u, v, z):
        return self.locations(u, v, z)[0]

    @staticmethod
    def grid(rows, cols):
        return [
            (a, a + 1, a + cols + 1, a + cols)
            for j in range(rows - 1)
            for i in range(cols - 1)
            for a in [j * cols + i]
        ]

    def earth(self):
        u = np.unique(np.r_[np.linspace(-26, -6, 22), np.linspace(-6, 6, 101), np.linspace(6, 26, 22)])
        v = np.unique(np.r_[np.linspace(-10, -4, 8), np.linspace(-4, 11, 123), np.linspace(11, 25, 17)])
        u, v = np.meshgrid(u, v)
        z = self.height(u, v)
        ground = mesh(
            "Scoured banks and river bed",
            self.locations(u, v, z),
            self.grid(*u.shape),
            "Damp silt",
            smooth=True,
        )
        metric_uv(ground)

    def cutbanks(self):
        # Floodwater cuts below the tougher upper soil. The retreating toe and
        # projecting lip form real surfaces that remain visible from below.
        for index, (left, right, lift) in enumerate([(-5.4, -1.7, 0.13), (0.9, 3.8, 0.16), (5.1, 7.5, 0.12)]):
            vertices, faces = [], []
            us = np.linspace(left, right, int((right - left) * 16))
            for i, u in enumerate(us):
                t = i / (len(us) - 1)
                fade = np.sin(np.pi * t) ** 0.75
                _, far = self.margins(u)
                undulation = 0.042 * np.sin(6.2 * u) + 0.018 * np.sin(14.0 * u + index)
                notch = np.exp(-(((t - 0.32) / 0.095) ** 2)) + 0.80 * np.exp(-(((t - 0.77) / 0.073) ** 2))
                intact = fade * (1 - 0.76 * notch)
                front = far + 0.12 + undulation + 0.11 * np.sin(3.2 * u + index) + 0.085 * notch
                ground = self.height(u, front) - 0.055
                sill = ground + intact * (
                    self.height(u, far + 0.42)
                    + lift
                    - ground
                    + 0.042 * np.sin(6.3 * u)
                    + 0.018 * np.sin(15.8 * u)
                )
                if i % 11 in (3, 5) and intact > 0.5:
                    span = 0.11 + 0.056 * np.sin(3 * i)
                    root = tube(
                        "Alluvial rootlets",
                        [
                            self.point(u - 0.028, front + 0.05, sill - 0.009),
                            self.point(u, front - 0.070 * intact, sill - 0.042),
                            self.point(u + 0.021, front - 0.057 * intact, sill - 0.092),
                            self.point(u + 0.041, front - 0.071 * intact, sill - span - 0.042),
                        ],
                        [0.009, 0.0062, 0.0035, 0.0009],
                        "Willow bark",
                        n=6,
                    )
                    metric_uv(root)
                profile = [
                    (front - 0.02, self.water_z - 0.10),
                    (front + 0.13 * fade, sill - 0.14 * fade - 0.045),
                    (front - 0.10 * fade, sill - 0.045),
                    (front - 0.060 * fade, sill),
                    (far + 0.45, min(sill + 0.03 * intact, self.height(u, far + 0.45) + 0.06)),
                    (far + 0.83, self.height(u, far + 0.83) - 0.033),
                    (far + 0.78, self.water_z - 0.12),
                ]
                vertices.extend(self.point(u, v, z) for v, z in profile)
                if i:
                    for j in range(len(profile)):
                        a = (i - 1) * len(profile) + j
                        c = (i - 1) * len(profile) + (j + 1) % len(profile)
                        faces.append((a, a + len(profile), c + len(profile), c))
            count = len(profile)
            faces.extend([tuple(range(count)), tuple(reversed(range(len(vertices) - count, len(vertices))))])
            cut = mesh(
                "Undercut alluvial shelf %d" % (index + 1), vertices, faces, "Riverstone 1", smooth=True
            )
            cut.data.materials.append(MAT["Damp silt"])
            for f in cut.data.polygons:
                # The upper sod overhangs more compact, moisture-darkened stone.
                f.material_index = int(f.normal.z > 0.40)
            metric_uv(cut)

    def water(self, stones):
        columns = np.unique(np.r_[np.linspace(-26, -7, 75), np.linspace(-7, 7, 339), np.linspace(7, 26, 75)])
        u, t = np.meshgrid(columns, np.linspace(0, 1, 89))
        near, far = self.margins(u)
        v = near - 0.38 + t * (far - near + 0.80)
        z = self.water_z + 0.0043 * np.sin(8.1 * u + 2.4 * v + 0.75 * np.sin(2.0 * v))
        z += 0.0020 * np.sin(13.1 * u - 6.4 * v) + 0.0022 * np.sin(3.9 * v - 3.1 * u)
        for x, y, radius in stones:
            d = np.hypot((u - x) * 0.8, v - y)
            wake = np.maximum(d - radius * 0.62, 0)
            z += 0.011 * np.exp(-5.5 * wake) * np.sin(24 * wake) * self.ease((u - x) / radius + 0.7)
        return mesh(
            "Current around shoals",
            self.locations(u, v, z),
            self.grid(*u.shape),
            "Silt green water",
            smooth=True,
        )

    ridgeline = ((13, 2.6, 5.5), (23, 4.1, 7.5), (35, 7.4, 10))

    @staticmethod
    def ridge_axis(index, u):
        return (
            Riverbank.ridgeline[index][0] + 1.8 * np.sin(u * 0.15 + index) + 0.78 * np.sin(u * 0.42 - index)
        )

    @staticmethod
    def ridge_z(index, u, t):
        crest = 0.64 + 0.24 * np.sin(0.21 * u + 1.3 * index) + 0.10 * np.sin(0.55 * u - index)
        shoulder = np.clip(1 - abs(t + 0.14 * np.sin(u * 0.27 + 4 * t)) ** 1.35, 0, 1)
        return -0.38 + shoulder * (
            Riverbank.ridgeline[index][1] * crest
            + 0.18 * np.sin(u * 0.86 + 4 * t)
            + 0.09 * np.sin(1.75 * u - 11 * t)
        )

    def planting_height(self, u, v):
        heights = [self.height(u, v)]
        for i, (_, _, depth) in enumerate(self.ridgeline):
            t = (v - self.ridge_axis(i, u)) / depth
            if abs(t) <= 1:
                heights.append(self.ridge_z(i, u, t))
        return max(heights)

    def ridges(self):
        for n, (_, _, depth) in enumerate(self.ridgeline):
            u, t = np.meshgrid(np.linspace(-51, 51, 141), np.linspace(-1, 1, 23))
            v = self.ridge_axis(n, u) + t * depth
            mesh(
                "Wooded ridge %d" % (n + 1),
                self.locations(u, v, self.ridge_z(n, u, t)),
                self.grid(*u.shape),
                "Ridge %d" % n,
                smooth=True,
            )


def shingle(bank, rng):
    vertices, faces, slots = [], [], []
    anchors = [
        (-2.29, 2.12, 0.61),
        (-1.60, 2.29, 0.32),
        (1.75, 3.50, 0.55),
        (2.34, 3.23, 0.39),
        (3.35, 2.0, 0.43),
        (-4.7, 3.9, 0.75),
    ]

    def stone(u, v, size, shelf=False):
        aspect = rng.uniform(0.55, 0.93)
        height = size * rng.uniform(0.34, 0.66)
        rotation = rng.uniform(-math.pi, math.pi)
        no = len(vertices)
        count = rng.randrange(19, 25) if size > 0.19 else rng.randrange(8, 13)
        d = bank.height(u, v)
        if shelf:
            height = max(height, bank.water_z - d + size * 0.38)
        center = bank.point(u, v, d + 0.22 * height)
        palette = rng.randrange(4)
        angles = [(i + rng.uniform(-0.16, 0.16)) * math.tau / count for i in range(count)]
        profile = [rng.uniform(0.82, 1.14) for _ in angles]
        slope = rng.uniform(-0.27, 0.24)
        # Two shoulders and a tilted crown give each clast its own fracture faces.
        bands = [(-0.76, 0.61), (-0.20, 0.98), (0.42, 0.93), (0.80, 0.58)]
        if size > 0.19:
            bands = [
                (-0.90, 0.34),
                (-0.72, 0.68),
                (-0.39, 0.91),
                (-0.10, 1.0),
                (0.21, 0.98),
                (0.47, 0.90),
                (0.67, 0.76),
                (0.82, 0.58),
                (0.94, 0.30),
            ]
        for level, width in bands:
            for angle, scale in zip(angles, profile):
                x = size * width * scale * math.cos(angle)
                y = size * width * scale * aspect * math.sin(angle)
                world = bank.across * (x * math.cos(rotation) - y * math.sin(rotation))
                world += bank.inland * (x * math.sin(rotation) + y * math.cos(rotation))
                vertices.append(
                    center
                    + [
                        *world,
                        height
                        * (level + 0.052 * math.sin(3 * angle + 2.5 * level) + rng.uniform(-0.029, 0.029))
                        + slope * x,
                    ]
                )
        vertices.append(center + [0, 0, -height])
        vertices.append(center + [0, 0, height])
        bottom, top = no + len(bands) * count, no + len(bands) * count + 1
        for i in range(count):
            k = (i + 1) % count
            faces.extend(
                [
                    (bottom, no + k, no + i),
                    (no + (len(bands) - 1) * count + i, no + (len(bands) - 1) * count + k, top),
                ]
            )
            slots.extend([palette] * 2)
            for j in range(len(bands) - 1):
                a, b = no + j * count + i, no + j * count + k
                faces.append((a, b, b + count, a + count))
                slots.append(palette)

    for u, v, radius in anchors:
        stone(u, v, radius, True)
        for _ in range(5):
            a = rng.uniform(0, math.tau)
            distance = radius * rng.uniform(0.80, 1.22)
            stone(
                u + distance * math.cos(a), v + distance * math.sin(a), radius * rng.uniform(0.23, 0.48), True
            )
    for _ in range(825):
        u = rng.uniform(-10, 11)
        near, far = bank.margins(u)
        shore = near if rng.random() < 0.71 else far
        v = shore + rng.gauss(0, 0.38)
        size = 0.018 + 0.16 * rng.random() ** 3.1
        if np.hypot(u, v) > 0.42 + size:
            stone(u, v, size)
    obj = mesh("Graded shingle and emergent boulders", vertices, faces, "Riverstone 0", smooth=True)
    for idx in range(1, 4):
        obj.data.materials.append(MAT["Riverstone %d" % idx])
    obj.data.polygons.foreach_set("material_index", slots)
    metric_uv(obj)
    return anchors


def stranded_willow(bank):
    """A flood-stripped willow limb lies across the inner shingle lip, clear of the player's mark."""
    from workshop import material
    material("Waterworn sapwood", (.29, .205, .125), .80)
    stations = ((.88,-.32,.054), (1.06,-.23,.065), (1.34,-.16,.056),
                (1.59,-.09,.051), (1.85,-.03,.040), (2.06,.04,.028))
    centers = []
    for u, offset, radius in stations:
        v = bank.margins(u)[0] + offset
        centers.append(bank.point(u, v, bank.height(u,v) + radius*.76))
    wood = tube("Stranded willow bole", centers, [s[2] for s in stations], "Willow bark", n=14)
    metric_uv(wood)
    for base, du, dv, lift in ((1,-.11,.23,.14), (2,.18,.18,.10), (3,.10,-.15,.08)):
        u = stations[base][0]+du
        v = bank.margins(u)[0]+dv
        end = bank.point(u,v,bank.height(u,v)+lift)
        start = centers[base]
        knee = .42*start + .58*end + (0,0,.026)
        stub = tube("Flood-broken willow fork",[start,knee,end],[.032,.020,.013],"Willow bark",n=10)
        metric_uv(stub)
        tip = end+.021*(end-knee)/np.linalg.norm(end-knee)
        tube("Exposed split heartwood",[end,tip],[.012,.002],"Waterworn sapwood",n=7)
    # Three splinters emerge from the broken, thicker end of the limb.
    axis = centers[0]-centers[1]
    axis /= np.linalg.norm(axis)
    for j in range(3):
        offset = np.array((0,(j-1)*.021,.014*(j%2)))
        start = centers[0]+offset
        tube("Fractured sapwood fibre",[start,start+axis*(.049+.013*j)+(0,0,.012)],
             [.016,.002],"Waterworn sapwood",n=6)
