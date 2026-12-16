"""Root the two beds of bent grasses between actual stones. Work in the bank's Z-up metre space."""

import math
import random

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from surface_image import chart, glaze
from wanqing_lacquer import centre_grid, field, smooth
from wanqing_mesh import points
from workshop import MAT, mesh

GRASS = "Silver grass"
SEDGE = "Folded sedge and rush blades"
FINISH = "Reed beds"
WIND = Vector((-.67, .14, 0))
UP = Vector((0, 0, 1))
LANES = 8
PAD = .046875
RING = (0., .5, 1., .5)
# The old near sedges occupy the last three lanes.
DYE = np.array(((.167, .284, .19), (.27, .422, .28), (.431, .507, .347), (.608, .518, .319),
                (.978, .917, .695), (.213, .317, .141), (.372, .48, .229), (.545, .47, .282)))


def fibres():
    u, v = centre_grid(1024, 1024)
    rng = np.random.default_rng(6821)
    lane = np.floor(u * LANES).astype(int)
    x = (u * LANES - lane - .5) * 2
    plume = lane == 4
    streak = field(rng, u, v, 173, 9)
    bars = field(rng, u, v, 97, 55)
    groove = np.cos(32 * x + .76 * np.cos(6 * v + 13 * x))
    spine = np.exp(-np.square(x * 13))
    tip = smooth(4 * (v - .74) + .128 * bars)
    satin = .94 + .116 * streak + .058 * bars + .052 * groove + .129 * spine
    light = .36 + .66 * smooth(v * 1.52) + .08 * tip
    colour = DYE[lane] * (satin * np.where(plume, 1.05, light))[:, :, None]
    colour += (tip * ~plume)[:, :, None] * (.101, .056, .024)
    rough = np.clip(.61 + .072 * bars + .096 * tip - .123 * spine, .22, .90)
    relief = .177 * streak + .049 * groove + .055 * bars + .496 * spine
    glaze(FINISH, np.clip(colour, .011, 1.), rough, height=relief, repeat=False)


def coordinates(lane, u, t):
    return ((lane + PAD + (1 - 2 * PAD) * u) / LANES, PAD + (1 - 2 * PAD) * t)


class Footing:
    """Try the original location first, then a bounded spiral into the same patch of soil."""

    def __init__(self, bank, rocks):
        self.bank = bank
        self.rocks = rocks
        self.count = 0
        self.shifted = 0
        self.max_shift = 0.

    def plant(self, position, piece, faces, tip):
        for i in range(192):
            step = .049 * math.sqrt(i)
            phase = 2.399963 * i + 1.211 * self.count
            x = position[0] + step * math.cos(phase)
            y = position[1] + step * math.sin(phase)
            if math.hypot(x - self.bank.river.origin[0], y - self.bank.river.origin[1]) < .49:
                continue
            z = self.bank.height(x, y)
            if z < self.bank.river.water_z - .054:
                continue
            hit = self.rocks.ray_cast((x, y, 2.8), (0., 0., -1.), 5)[0]
            if hit is not None and hit.z >= z - .023:
                continue
            root = np.array((x, y, z - .021))
            end = piece[tip] + root
            if end[2] < self.bank.height(*end[:2]) + .009:
                continue
            placed = root + piece
            sample = BVHTree.FromPolygons(placed.tolist(), faces)
            if sample.overlap(self.rocks) or not any(sample.overlap(soil) for soil in self.bank.soil):
                continue
            self.max_shift = max(self.max_shift, step)
            self.count += 1
            self.shifted += int(i > 0)
            return placed
        raise ValueError(f"No clear soil near {position} for blade {self.count}")


def seat_sedge(stage, footing):
    obj = stage.objects[SEDGE]
    data = obj.data
    blades = points(data).reshape(-1, 13, 3)
    if not len(blades) or len(data.polygons) != len(blades) * 13:
        raise ValueError("Incomplete near-bank sedge")
    pattern = [p.vertices[:] for p in data.polygons[:13]]
    uv = []
    for i, blade in enumerate(blades):
        start = (blade[0] + blade[2]) * .5
        blade[:] = footing.plant(start, blade - start, pattern, -1)
        lane = 5 + data.polygons[i * 13].material_index
        uv.extend(coordinates(lane, v, h) for h in (0., .32, .7) for v in RING)
        uv.append(coordinates(lane, .5, 1.))
    data.vertices.foreach_set("co", blades.ravel())
    data.materials.clear()
    data.materials.append(MAT[FINISH])
    chart(obj, uv, "Sedge midrib")
    data.update()


class Meadow:
    def __init__(self, footing):
        self.footing = footing
        self.vertices, self.faces, self.uv = [], [], []

    def blade(self, location, length, angle, width, lane, *, culm=False):
        out = Vector((math.cos(angle), math.sin(angle), 0.))
        across = Vector((-out.y, out.x, 0.))
        steps = 6 if culm else 4
        vertices, faces, centres = [], [], []
        for i in range(steps + 1):
            t = i / steps
            if culm:
                mid = length * (UP * t + (WIND * .376 + out * .147) * t ** 2)
                w = width * (1 - .47 * t)
            else:
                mid = length * (UP * (t - .442 * t ** 2) + out * (.611 * t ** 1.57) + .258 * WIND * t ** 2)
                w = width * (1 - .99 * t ** 1.6)
            centres.append(mid)
            vertices.extend((mid - w * across, mid + .47 * w * out, mid + w * across, mid - .22 * w * out))
            self.uv.extend(coordinates(lane, u, t * .991 if culm else t) for u in RING)
            if i:
                for j in range(4):
                    a = len(vertices) - 8 + j
                    b = len(vertices) - 8 + (j + 1) % 4
                    faces.append((a, b, b + 4, a + 4))
        last = len(vertices) - 4
        if culm:
            tangent = (centres[-1] - centres[-2]).normalized()
            vertices.append(centres[-1] + .004 * tangent)
            faces.extend((last + i, last + (i + 1) % 4, last + 4) for i in range(4))
            self.uv.append(coordinates(lane, .5, 1.))
            self.plume(vertices, faces, np.asarray(centres), out, across)
        offset = len(self.vertices)
        self.vertices.extend(self.footing.plant(location, np.array(vertices), faces, last))
        self.faces.extend(tuple(offset + j for j in face) for face in faces)

    def plume(self, vertices, faces, line, out, across):
        """Each floret starts inside the bent stem. Follow the actual six chords rather than the final tangent."""
        arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        for j in range(9):
            # Leave 18 mm of stem above the last root so that it emerges through a side wall.
            distance = arc[-1] - .098 + .010 * j
            k = np.searchsorted(arc, distance) - 1
            chord = line[k + 1] - line[k]
            stem = Vector(chord).normalized()
            start = Vector(line[k]) + stem * (distance - arc[k])
            tip = start + stem * (.047 - .0016 * j) + out * (.019 * math.sin(2.4 * j))
            side = across * (.0049 * (1 - .39 * j / 9))
            vertices.extend((start, start.lerp(tip, .47) + side, tip, start.lerp(tip, .54) - side))
            faces.append(tuple(range(len(vertices) - 4, len(vertices))))
            self.uv.extend(coordinates(4, u, v) for u, v in ((.5, 0.), (1., .47), (.5, 1.), (0., .54)))

    def plant(self, bank, rng):
        for u0, v0, size, count in ((-2.82, .39, .67, 19), (-1.74, .44, .39, 23), (-1.14, .51, .41, 21),
                                    (.27, .34, .28, 19), (1.24, .067, .48, 21), (2.41, .52, .72, 25),
                                    (3.36, .11, .42, 12), (2.07, 1.18, .55, 16), (-2.32, 1.57, .64, 20)):
            for i in range(count):
                u, v = u0 + rng.gauss(0, .338), v0 + rng.gauss(0, .192)
                base = bank.at(u, v)
                height = size * rng.uniform(.43, 1.18)
                for _ in range(13):
                    self.blade(base, height * rng.uniform(.44, 1.), rng.uniform(0, math.tau),
                               rng.uniform(.005, .013), rng.choice((0, 1, 1, 2, 3)))
                if height >= .31 and i % 2:
                    for _ in range(3):
                        self.blade(base, height * rng.uniform(.72, 1.13), rng.random() * math.tau, .0032, 3, culm=True)
        chart(mesh(GRASS, self.vertices, self.faces, FINISH, smooth=True), self.uv, "Rush midrib")


def plant(stage, bank, rocks):
    fibres()
    footing = Footing(bank, rocks)
    seat_sedge(stage, footing)
    Meadow(footing).plant(bank, random.Random(216))
    print(f"Reeds planted {footing.count}, shifted {footing.shifted}, maximum shift {footing.max_shift:.3f} m", flush=True)
