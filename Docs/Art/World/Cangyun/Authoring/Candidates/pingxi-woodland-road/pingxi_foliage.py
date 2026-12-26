"""Rooted grass, petioles, folded laminae and litter on the slope of the Pingxi lane."""

import math
import random

import numpy as np
from landscape import ground_at, mesh_object
from mathutils import Vector
from pingxi_herb_maps import GUTTER, PIN, SPAN, UV
from pingxi_layout import RESIDENT_SITES, STATIONS, road


def clearance(x, y):
    """Leave the patch trampled by a pair of feet clear of curled leaves and new growth."""
    return min(math.hypot(x - a, y - b) for a, b, _ in RESIDENT_SITES.values()) - .305


class Leaves:
    """Build a midrib with two folded wings. Root to tip stays aligned with each texture tile."""
    def __init__(self):
        self.points = []
        self.faces = []
        self.uv = []
        self.pins = []

    def blade(self, tile, sections, *, crease=True):
        row, col = divmod(tile, 4)
        if row not in range(4) or len(sections) < 3:
            raise ValueError("Invalid foliage tile or missing root")
        sides = (-1, 0, 1) if crease else (-1, 1)
        count = len(sides)
        length = (sections[-1][1] - sections[0][1]).length
        flexibility = min(1., length / .245)
        for i, (t, centre, span, fold) in enumerate(sections):
            v = row + GUTTER + (1 - 2 * GUTTER) * t
            offset = len(self.points)
            for side in sides:
                u = col + .5 + side * (.5 - GUTTER)
                self.points.append(tuple(centre + span * side + fold * abs(side)))
                self.uv.append((u * SPAN[0] / 4, v * SPAN[1] / 4))
                self.pins.append(1 - flexibility * t * t)
            if i:
                for k in range(offset - count, offset - 1):
                    self.faces.append((k, k + count, k + count + 1, k + 1))

    def emit(self, name, collection, material, role):
        if not self.faces:
            raise ValueError(f"Empty herb layer {name}")
        obj = mesh_object(name, self.points, self.faces, collection, material, role)
        mesh = obj.data
        mesh.polygons.foreach_set("use_smooth", np.ones(len(self.faces), dtype=bool))
        loops = np.asarray(self.faces, dtype=np.int32).ravel()
        layer = mesh.uv_layers.new(name=UV)
        layer.uv.foreach_set("vector", np.asarray(self.uv, dtype=np.float32)[loops].ravel())
        attachment = mesh.attributes.new(name=PIN, type="FLOAT", domain="POINT")
        values = np.ones(len(self.points), dtype=np.float32) if role == "leaf_litter" else np.asarray(self.pins, dtype=np.float32)
        attachment.data.foreach_set("value", values)
        return obj


def standing(name, sites, collection, material, seed, *, broad):
    """The petiole and blade are a continuous surface extending into the soil."""
    rng = random.Random(seed)
    leaves = Leaves()
    for x, y, z, size in sites:
        left, right, _ = road(y)
        margin = max(left - x, x - right, STATIONS[0, 0] - y, y - STATIONS[-1, 0])
        near = margin <= .67
        room = clearance(x, y)
        rotation = rng.uniform(0, math.tau)
        pigment = rng.randrange(6)
        for j in range(rng.randint(7, 11) if broad else rng.randint(8, 14)):
            angle = j * 2.399963 + rotation + rng.uniform(-.28, .28)
            along = Vector((math.cos(angle), math.sin(angle), 0))
            across = Vector((-along.y, along.x, 0))
            reach = size * rng.uniform(.29, .76)
            rise = size * rng.uniform(.39, .94)
            twist = rng.uniform(-.47, .47)
            if broad:
                tile = rng.randrange(8, 12)
                width = reach * rng.uniform(.119, .203)
                rows = ((0., .046), (.18, .064), (.35, .58), (.53, 1.), (.718, .84), (.90, .46), (1., .014))
            else:
                tile = (pigment + rng.randrange(-1, 3)) % 8
                width = size * rng.uniform(.011, .029)
                rows = ((0., .77), (.255, .997), (.553, .81), (.804, .532), (1., .012))
            if room < reach + width:
                continue
            if not near:
                # Keep the same root, colour, bend and tip in the outer beds.
                # At that distance the normal map carries the narrowest ridges.
                rows = rows[::2]
            sections = []
            for t, breadth in rows:
                # The outer leaves bend out of the rosette. A raised spine catches
                # the light on one wing while the other turns toward the ground.
                height = rise * (t * (.713 - .363 * t) + .24 * math.sin(math.pi * t)) if broad else rise * (1.64 * t - .79 * t * t)
                centre = Vector((x, y, z + height)) + along * (reach * t**1.61)
                centre += across * (t * t * twist * reach * .44)
                angle = t * twist
                extent = width * breadth
                span = across * (extent * math.cos(angle)) + Vector((0, 0, extent * math.sin(angle)))
                fold = Vector((0, 0, -.338 * extent)) if broad else along * (-.31 * extent)
                sections.append((t, centre, span, fold))
            leaves.blade(tile, sections, crease=broad or near)
    role = "broadleaf_groundcover" if broad else "grass_tufts"
    leaves.emit(name, collection, material, role)


def fallen(collection, material, floor, rng):
    """Conform the lower side to the saved ground instead of balancing a flat sheet at its centre."""
    leaves = Leaves()
    for _ in range(1170):
        y = rng.uniform(-8.9, 32.0)
        left, right, _ = road(y)
        edge = rng.choice((-1, 1))
        x = (left if edge < 0 else right) + edge * rng.uniform(.064, 1.39)
        angle = rng.uniform(0, math.tau)
        along = Vector((math.cos(angle), math.sin(angle), 0))
        across = Vector((-along.y, along.x, 0))
        length = rng.uniform(.024, .077)
        bend, curl = rng.uniform(-.15, .27), rng.uniform(.023, .116)
        tile = rng.randrange(12, 16)
        if min(clearance(x, y), max(left - x, x - right)) < 1.31 * length:
            continue
        rows = ((0., .028), (.156, .36), (.368, .44), (.615, .408), (.826, .284), (1., .019))
        sections = []
        for t, breadth in rows:
            u = t * 2 - 1
            centre = Vector((x, y, 0.)) + along * (u * length) + across * (length * bend * (1 - u * u))
            centre.z = ground_at(floor, centre.x, centre.y) + .00066 + length * .112 * u * u
            span = across * (length * breadth)
            a, b = centre - span, centre + span
            za, zb = ground_at(floor, a.x, a.y), ground_at(floor, b.x, b.y)
            span.z = (zb - za) * .5
            fold = max(.5 * (za + zb) - centre.z + .00052, length * breadth * curl)
            sections.append((t, centre, span, Vector((0., 0., fold))))
        leaves.blade(tile, sections)
    leaves.emit("Curled fallen leaves", collection, material, "leaf_litter")
