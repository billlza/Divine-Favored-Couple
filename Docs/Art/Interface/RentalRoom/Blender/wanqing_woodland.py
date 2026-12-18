"""Storm-bent cedars and wet leaf litter for the view out from the thatch."""

import math
import random

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from surface_image import chart, glaze
from wanqing_trail import LEVEL
from workshop import MAT, material, mesh, metric_uv, tube_geometry

ALDER = "Wet alder"


def leaves():
    """Four pigments on one chart. Coordinates along each side follow its raised vein."""
    t = (np.arange(512)[:, None] + .5) / 512
    u = (np.arange(1024)[None] + .5) / 256
    x = 2 * (u % 1) - 1
    vein = np.exp(-(x / .028)**2)
    lattice = 37 * t - 2.67 * abs(x) - np.sin(2.1 * x + 4.3 * t)
    sides = np.exp(9.7 * (np.cos(lattice) - 1.)) * (1 - abs(x))
    relief = .72 * vein + .21 * sides
    drops = np.sin(u * 19.46 + t * 31.97) * np.sin(t * 67.81 - u * 20.03)
    ripple = .11 * np.sin(u * 7.9 + 13 * t + np.cos(11 * x))
    table = np.array([(.207, .244, .103), (.264, .186, .102), (.392, .219, .113), (.479, .345, .174)])
    pigment = table[u.astype(int)] * (.82 + .34 * t + ripple + .088 * drops)[:, :, None]
    pigment += (vein * .151 + sides * .065)[:, :, None] * (1., .73, .31)
    return glaze(ALDER, pigment, .376 + .088 * drops + .06 * relief, height=relief + drops * .173, repeat=False)


def litter(terrain, paws, obstacles):
    rng = random.Random(815)
    points, uv, faces = [], [], []
    leaves()
    stems = []
    rows = 8
    for _ in range(248):
        x, y = rng.uniform(2.27, 6.419), rng.uniform(.51, 4.242)
        if any((x - a)**2 + (y - b)**2 < .174**2 for a, b in paws):
            continue
        length = rng.uniform(.041, .108)
        if any((x - a)**2 + (y - b)**2 < (.33 * length)**2 for a, b in stems):
            continue
        lane = rng.choice((0, 0, 1, 1, 1, 2, 2, 3))
        angle = rng.uniform(-math.pi, math.pi)
        dx, dy = math.cos(angle), math.sin(angle)
        width = rng.uniform(.116, .264) * length
        twist = rng.uniform(-1.7, 1.7)
        coords, leaf, polygons = [], [], []
        for j in range(rows):
            t = j / (rows - 1)
            span = .021 + math.sin(math.pi * t)**.737
            for col in (-1, 0, 1):
                s = width * (span * col + .194 * math.sin(3 * t * twist))
                px = x + dx * length * (t - .5) - dy * s
                py = y + dy * length * (t - .5) + dx * s
                hit = terrain.ray_cast((px, py, 1.), (0, 0, -1), 1.3)[0]
                if hit is None:
                    raise ValueError("Fallen leaf misses the trail")
                lift = .00085 + .0017 * (1 - abs(col)) + .0034 * t**2 + .00036 * col * twist
                leaf.append((px, py, max(LEVEL, hit.z) + lift))
                coords.append(((lane + .5 + .455 * col) / 4, .038 + .924 * t))
            if j:
                k = (j - 1) * 3
                polygons.extend(((k, k + 3, k + 4), (k, k + 4, k + 1), (k + 1, k + 4, k + 5), (k + 1, k + 5, k + 2)))
        # Sampling the corners alone can miss a crest cutting across a leaf.
        blade = BVHTree.FromPolygons(leaf, polygons, all_triangles=True)
        if blade.overlap(terrain) or any(blade.overlap(tree) for tree in obstacles):
            continue
        stems.append((x, y))
        faces.extend(tuple(i + len(points) for i in face) for face in polygons)
        points.extend(leaf)
        uv.extend(coords)
    if len(stems) < 158:
        raise ValueError("Unexpected loss of forest litter")
    chart(mesh("Leaves on the path", points, faces, ALDER, smooth=True), uv, "Midrib")


class Cedars:
    """Forked branches and short drooping sprays share materials and draw calls across trees."""

    def __init__(self, terrain):
        self.rng = random.Random(5383)
        self.bark, self.branches = [], []
        self.needles, self.sprays, self.dyes = [], [], []
        self.ground = terrain

    def limb(self, axis, radii, sides=6):
        points, faces = tube_geometry(axis, radii, n=sides)
        self.branches.extend(tuple(len(self.bark) + i for i in face) for face in faces)
        self.bark.extend(points)

    def spray(self, base, tip, scale):
        rng = self.rng
        line = (tip - base).normalized()
        side = line.cross(Vector((0, 0, 1))).normalized()
        for sign in (-1, 1):
            for j in range(7):
                t = (j + rng.uniform(.12, .81)) / 7
                root = base.lerp(tip, t)
                axis = line * .68 + side * (sign * (.87 - .41 * t)) + Vector((0, 0, rng.uniform(-.84, .098)))
                leaf = root + axis * (scale * (1 - .45 * t) * rng.uniform(.064, .17))
                centre = root.lerp(leaf, .46)
                wide = axis.cross(Vector((0, -1, .47))).normalized() * rng.uniform(.0021, .0088)
                i = len(self.needles)
                self.needles.extend((root, centre - wide, leaf, centre + wide))
                self.sprays.append((i, i + 1, i + 2, i + 3))
                self.dyes.append(rng.choice((0, 0, 1, 1, 2)))

    def tree(self, x, y, height, lean, width):
        rng = self.rng

        def level(a, b):
            p = self.ground.ray_cast((a, b, 3), (0, 0, -1), 6)[0]
            if p is None:
                raise ValueError("Cedar has no footing")
            return p.z
        floor = level(x, y)
        phase = rng.uniform(-math.pi, math.pi)
        drift = rng.uniform(-.34, .37)

        def axis(z):
            t = z / height
            turn = .15 * math.sin(t * 6.33 + phase) * math.sin(math.pi * t)
            return Vector((x + t * lean + turn, y + drift * t - turn * .72, z + floor))
        levels = (-.21, .0, .178, .47, .78, 1.12, 1.58, 2.01, 2.47, height * .65, height)
        radii = (1.65, 1.38, 1.16, 1., .96, .89, .86, .818, .779, .61, .36)
        self.limb([axis(z) for z in levels], [width * value for value in radii], 11)
        for j in range(6):
            a = phase + j * math.tau / 6 + rng.uniform(-.187, .187)
            front = Vector((math.cos(a), math.sin(a), 0))
            side = Vector((-front.y, front.x, 0))
            roots = []
            reach = width * rng.uniform(3.1, 5.1)
            for distance, lift in ((.02, .336), (.31, .117), (.53, .052), (.84, .012), (1., -.035)):
                base = axis(0) + front * (reach * distance) + side * (width * .36 * math.sin(distance * 5.))
                base.z = level(base.x, base.y) + lift
                roots.append(base)
            self.limb(roots, [width * v for v in (.63, .53, .38, .19, .083)])
        for j in range(4):
            a = phase + j * 2.38
            front = Vector((math.cos(a), math.sin(a), 0))
            side = Vector((-front.y, front.x, 0))
            h = rng.uniform(1.21, 1.93) + j * .49
            length = rng.uniform(.66, 1.38)
            rise = rng.uniform(-.251, .37)
            curl = rng.uniform(-.24, .29)
            branch = []
            for k in range(6):
                t = k / 5
                point = axis(h) + front * (length * t) + side * (curl * t**2)
                point.z += .174 * math.sin(math.pi * t) + rise * t
                branch.append(point)
            self.limb(branch, [.31 * width * (1 - .95 * k / 5) for k in range(6)], 7)
            for k in range(1, 6):
                sign = 1 if k % 2 else -1
                start = branch[k]
                tip = start + front * rng.uniform(.11, .29) + side * (sign * rng.uniform(.187, .42))
                tip.z -= rng.uniform(.08, .33)
                self.limb([start, tip], [.009, .0016], 4)
                self.spray(start, tip, 1.1)

    def finish(self, parent=None, *, prefix="", timber="Bark"):
        for i, hue in enumerate(((.021, .062, .042), (.038, .087, .065), (.078, .127, .086))):
            material(f"Rain needles {i}", hue, .69)
        bark = mesh(prefix + "Rain cedar", self.bark, self.branches, timber, parent, smooth=True)
        metric_uv(bark)
        sprays = mesh(prefix + "Drooping cedar sprays", self.needles, self.sprays, "Rain needles 0", parent)
        for i in (1, 2):
            sprays.data.materials.append(MAT[f"Rain needles {i}"])
        sprays.data.polygons.foreach_set("material_index", self.dyes)


# At the edge of the clearing the smaller ferns sit in the lee of the taller clump.
# Keep a clear sight line over the wash and across the reflected silhouette.
FERNS = ((4.941, .482, .36), (5.152, .694, .49), (5.535, 1.124, .28), (5.743, .933, .39))
FRONDS = 7


def ferns(terrain):
    """Arch the rachis above the soil. Each pair of folded leaflets joins its real edges."""
    rng = random.Random(472)
    points, faces, chart_uv = [], [], []
    for x, y, height in FERNS:
        for i in range(FRONDS):
            a = i * 2.4 + rng.uniform(-.28, .28)
            out = Vector((math.cos(a), math.sin(a), 0.))
            across = Vector((-out.y, out.x, 0.))
            site = Vector((x, y, 1.)) + out * rng.uniform(.018, .062)
            root = terrain.ray_cast(site, (0, 0, -1), 2.)[0]
            if root is None or root.z < LEVEL:
                raise ValueError(f"Bracken outside the dry bank at {site}")
            root.z -= min(.006, (root.z - LEVEL) * .64)
            height_scale = height * rng.uniform(.65, 1.27)
            length = rng.uniform(.43, 1.32)
            start = len(points)
            for j in range(12):
                t = j / 11
                bend = .94 * t ** 1.43
                rise = 1.98 * t - 1.32 * t**2
                centre = root + height_scale * (out * (length * bend) + Vector((0., 0., rise)))
                half = .0031 * (1 - .88 * t)
                points.extend((centre - half * across, centre + half * across))
                chart_uv.extend(((.119, t), (.131, t)))
            for j in range(11):
                k = start + 2 * j
                faces.append((k, k + 1, k + 3, k + 2))
                if j < 2:
                    continue
                span = height_scale * (.21 - .13 * (j / 10)**2) * rng.uniform(.86, 1.12)
                for side in (0, 1):
                    a, b = k + side, k + side + 2
                    axis = (points[b] - points[a]).normalized()
                    origin = (points[a] + points[b]) * .5
                    vein = span * ((2 * side - 1) * across + .52 * axis)
                    centre = origin + .54 * vein + Vector((0, 0, .18 * span))
                    n = len(points)
                    points.extend((centre - .122 * span * axis, centre + Vector((0, 0, .069 * span)),
                                   centre + .122 * span * axis, origin + vein - Vector((0, 0, .12 * span))))
                    chart_uv.extend(((.024, .53), (.125, .54), (.226, .53), (.125, .982)))
                    quads = ((a, n, n + 1), (a, n + 1, b), (b, n + 1, n + 2), (n, n + 3, n + 1), (n + 1, n + 3, n + 2))
                    faces.extend(tuple(reversed(face)) if side else face for face in quads)
    chart(mesh("Rain ferns", points, faces, ALDER, smooth=True), chart_uv, "Midrib")
