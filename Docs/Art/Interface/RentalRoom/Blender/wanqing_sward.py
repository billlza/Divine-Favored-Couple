"""Colour the measured banks in world space and set low tussocks into the new turf."""

import math
import random

import numpy as np
from illustration_paint import srgb
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from surface_image import chart, glaze
from wanqing_mesh import points
from wanqing_reeds import FINISH, UP, WIND, coordinates
from wanqing_tide import Grid, sod
from workshop import MAT, mesh

EARTH = "Scoured banks and river bed"
TURF = "Silt and moss"
LEAVES = "Meadow on the banks"


def soil(stage, bank):
    ground = stage.objects[EARTH]
    data = ground.data
    if len(data.uv_layers) != 1 or data.materials[0].name != "Damp silt":
        raise ValueError("Unexpected river bed finish")
    survey = Grid(points(data), bank.river.origin, bank.river.across)
    sample = survey.sample(1536, 1536)
    xy = (sample[:, :, :2] - survey.origin) @ survey.axes.T
    elevation = bank.tide.height_above(sample.reshape(-1, 3)).reshape(sample.shape[:2])
    canopy = np.zeros_like(elevation)
    # Reduce skylight around the actual tree feet. Restrict each mark to a local patch.
    for obj in stage.objects:
        if not obj.name.startswith(("Bank willow", "Lower hillside pine")):
            continue
        u, v = (np.array(obj.location[:2]) - survey.origin) @ survey.axes.T
        radius = obj.scale.x * 1.89
        i, j = np.searchsorted(xy[0, :, 0], [u - 2 * radius, u + 2 * radius])
        k, end = np.searchsorted(xy[:, 0, 1], [v - 2 * radius, v + 2 * radius])
        distance = (xy[k:end, i:j] - (u, v)) / radius
        canopy[k:end, i:j] += .418 * np.maximum(0., 1. - .25 * np.sum(distance * distance, axis=2)) ** 4
    colour, roughness, relief = sod(xy, elevation, np.clip(canopy, 0, .75))
    glaze(TURF, srgb(colour), roughness, height=relief, repeat=False)
    data.materials[0] = MAT[TURF]
    data.uv_layers.remove(data.uv_layers.active)
    chart(ground, survey.texture_coordinates(), "Root shadows")


class Tussocks:
    """Build folded sprays. The spread varies by patch and every blade starts below the soil."""

    def __init__(self, bank, rocks):
        self.bank = bank
        self.rocks = rocks
        self.vertices, self.faces, self.uv = [], [], []
        self.rng = random.Random(1162)

    def blade(self, x, y, length, angle, lane):
        floor = self.bank.height(x, y)
        if floor < self.bank.river.water_z + .10:
            return
        stalk = Vector((x, y, floor - .013))
        ray = Vector((math.cos(angle), math.sin(angle), 0.))
        width = self.rng.uniform(.043, .086) * length
        wing = Vector((-ray.y, ray.x, 0.)) * width
        side = ray * self.rng.uniform(.29, .82)
        mid = stalk + length * (.59 * UP + .28 * side + .053 * WIND)
        tip = stalk + length * (self.rng.uniform(.58, 1.02) * UP + side + .237 * WIND)
        if tip.z < self.bank.height(tip.x, tip.y) + .015:
            return
        nodes = (stalk, mid - wing, mid + .47 * width * ray, mid + wing, tip)
        faces = ((0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3))
        piece = BVHTree.FromPolygons(nodes, faces, all_triangles=True)
        if piece.overlap(self.rocks) or not any(piece.overlap(land) for land in self.bank.soil):
            return
        start = len(self.vertices)
        self.vertices.extend(nodes)
        self.faces.extend(tuple(start + j for j in face) for face in faces)
        self.uv.extend(coordinates(lane, u, v) for u, v in ((.5, 0.), (0, .53), (.5, .53), (1., .53), (.5, 1.)))

    def patch(self, u, v, size):
        rng = self.rng
        x, y, _ = self.bank.river.point(u, v, 0.)
        if math.hypot(u, v) < .85:
            return
        lane = rng.choice((1, 2, 2, 3, 5, 6, 6, 7))
        phase = rng.uniform(0., math.tau)
        for i in range(rng.randint(5, 9)):
            angle = phase + 2.39996 * i
            length = size * rng.uniform(.48, 1.12)
            dx, dy = .022 * math.cos(angle), .022 * math.sin(angle)
            self.blade(x + dx, y + dy, length, angle, lane if i % 3 else rng.choice((1, 3, 5, 6)))

    def scatter(self):
        rng = self.rng
        for _ in range(142):
            u = rng.uniform(-8.91, 9.6)
            near, far = self.bank.river.margins(u)
            v = near - rng.uniform(.43, 1.68) if rng.random() < .17 else far + rng.uniform(.74, 4.16)
            width = rng.uniform(.174, .66)
            height = rng.uniform(.091, .244)
            for _ in range(rng.randint(12, 27)):
                self.patch(rng.gauss(u, width), rng.gauss(v, width * .56), height * rng.uniform(.71, 1.25))
        if len(self.vertices) < 40000:
            raise ValueError("Missing the low riverbank cover")
        chart(mesh(LEAVES, self.vertices, self.faces, FINISH, smooth=True), self.uv, "Midrib")
        print(f"Planted {len(self.vertices) // 5:,} folded blades on the banks", flush=True)


def meadow(stage, bank, rocks):
    soil(stage, bank)
    Tussocks(bank, rocks).scatter()
