"""An editable object per landmark. Use Blender metres with Z up."""

import math
from itertools import pairwise

import bpy
import numpy as np
from harvest_mesh import Mesh
from mathutils import Vector

from surfaces import PALETTE, SCANS, shader

TAU = math.tau
OVERLAY = "Pigment overlay"


class Model(Mesh):
    """Box, pole and revolved profiles share the Pingxi modelling tools."""

    def __init__(self, name):
        super().__init__()
        self.name = name
        self.chart = {}
        self.paint = {}

    def mapped(self, pos, u, v):
        index = self.point(pos)
        self.chart[index] = (u, v)
        return index

    def top_origin(self, pos, u, v):
        """Store a Metal chart in the Blender layer with its native V origin.
        Packing flips V once for every authored mesh.
        """
        return self.mapped(pos, u, 1.0 - v)

    def band(self, key, a, b, *, smooth=False):
        if len(a) != len(b):
            raise ValueError("Both contours need the same sample count")
        for j in range(1, len(a)):
            if smooth:
                self.smooth.append(len(self.faces))
            self.face(key, a[j - 1], a[j], b[j], b[j - 1])

    def panel(self, key, centre, size, *, spacing):
        """A slab with a dense receiving face for small contact shadows."""
        x, y, z = centre
        w, d, h = size
        u = np.linspace(x - w / 2, x + w / 2, 1 + math.ceil(w / spacing))
        v = np.linspace(y - d / 2, y + d / 2, 1 + math.ceil(d / spacing))
        grid = [[self.point((a, b, z + h / 2)) for a in u] for b in v]
        for last, row in pairwise(grid):
            self.band(key, last, row)
        rim = grid[0][:-1] + [row[-1] for row in grid[:-1]] + grid[-1][:0:-1] + [row[0] for row in grid[:0:-1]]
        base = [self.point((*self.points[index][:2], z - h / 2)) for index in rim]
        self.join(key, base, rim)
        mid = self.point((x, y, z - h / 2))
        for j, b in enumerate(base):
            self.face(key, mid, b, base[j - 1])

    def slab(self, key, corners, bottom, *, bevel=0.025):
        """A convex slab with a chamfered upper arris and an uneven bed."""
        centre = np.mean(corners, axis=0)
        top, shoulder, base = [], [], []
        for pt in corners:
            v = np.asarray(pt, dtype="f") - centre
            inset = min(0.35, bevel / max(0.001, np.linalg.norm(v[:2])))
            top.append(self.point((pt[0] - inset * v[0], pt[1] - inset * v[1], pt[2])))
            shoulder.append(self.point((pt[0], pt[1], pt[2] - bevel)))
            base.append(self.point((pt[0], pt[1], bottom)))
        self.join(key, base, shoulder)
        self.join(key, shoulder, top)
        self.face(key, *top)
        self.face(key, *reversed(base))

    def cushion(self, key, xyz, radii, *, loops=6, sides=11, yaw=0.0):
        x, y, z = xyz
        a, b, h = radii
        ca, sa = math.cos(yaw), math.sin(yaw)
        prev = None
        for row in range(1, loops):
            phi = math.pi * (row / loops - 0.5)
            ring = []
            for j in range(sides):
                theta = TAU * j / sides
                u, v = a * math.cos(phi) * math.cos(theta), b * math.cos(phi) * math.sin(theta)
                ring.append(self.point((x + u * ca - v * sa, y + u * sa + v * ca, z + h * math.sin(phi))))
            if prev is None:
                low = self.point((x, y, z - h))
                for j in range(sides):
                    self.smooth.append(len(self.faces))
                    self.face(key, low, ring[j], ring[j - 1])
            else:
                self.smooth.extend(range(len(self.faces), len(self.faces) + sides))
                self.join(key, prev, ring)
            prev = ring
        high = self.point((x, y, z + h))
        for j in range(sides):
            self.smooth.append(len(self.faces))
            self.face(key, prev[j - 1], prev[j], high)

    def cable(self, key, path, radius, *, sides=6, end_radius=None, closed=False):
        """Parallel-transported tube. Avoid sudden rotations in hanging ropes."""
        path = [Vector(p) for p in path]
        rings = []
        for i, p in enumerate(path):
            prev = path[i - 1] if i or closed else path[0]
            nxt = path[(i + 1) % len(path)] if i + 1 < len(path) or closed else path[-1]
            axis = (nxt - prev).normalized()
            if not rings:
                side = axis.orthogonal().normalized()
            else:
                side = (side - axis * side.dot(axis)).normalized()
            up = axis.cross(side)
            rad = radius if end_radius is None else radius + (end_radius - radius) * i / (len(path) - 1)
            if up.length < 0.99 or rad <= 0:
                raise ValueError(f"Invalid frame on {self.name}")
            rings.append(
                [
                    self.point(p + (side * math.cos(j * TAU / sides) + up * math.sin(j * TAU / sides)) * rad)
                    for j in range(sides)
                ]
            )
        for a, b in pairwise([*rings, rings[0]] if closed else rings):
            self.smooth.extend(range(len(self.faces), len(self.faces) + sides))
            self.join(key, a, b)
        if not closed:
            self.face(key, *reversed(rings[0]))
            self.face(key, *rings[-1])

    def rim(self, key, xyz, radius, tube, *, vertical=True, angle=0.0, sides=32, width=1.0):
        x, y, z = xyz
        if not vertical:
            self.hoop(key, xyz, radius, tube, sides=sides, oval=width)
            return
        points = [
            (
                x + radius * math.cos(t) * math.cos(angle),
                y + radius * math.cos(t) * math.sin(angle),
                z + radius * math.sin(t) * width,
            )
            for t in (j * TAU / sides for j in range(sides))
        ]
        self.cable(key, points, tube, closed=True)

    def put(self, key, xyz, angles, radii, *, sides=10):
        """Rounded taper along a limb, an ornament, or a trunk."""
        axis = Vector(angles).normalized()
        x, y, z = xyz
        center = Vector((x, y, z))
        left = axis.orthogonal().normalized()
        up = axis.cross(left)
        prev = None
        for radius, height in radii:
            ring = [
                self.point(center + axis * height + radius * (left * math.cos(t) + up * math.sin(t)))
                for t in (j * TAU / sides for j in range(sides))
            ]
            if prev is not None:
                self.smooth.extend(range(len(self.faces), len(self.faces) + sides))
                self.join(key, prev, ring)
            else:
                self.face(key, *reversed(ring))
            prev = ring
        self.face(key, *prev)

    def build(self, parent=None):
        if not self.points or not self.faces:
            raise ValueError(f"No geometry for {self.name}")
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.points, [], self.faces)
        if mesh.validate(verbose=True):
            raise ValueError(f"Invalid polygons in {self.name}")
        for key in self.keys:
            mesh.materials.append(shader(key))
        mesh.polygons.foreach_set("material_index", self.slots)
        for i in self.smooth:
            mesh.polygons[i].use_smooth = True
        if self.paint:
            # RGB fully dyes a point. RGBA keeps part of the scanned surface
            # visible, e.g. in ruts where compacted dirt covers the leaves.
            tint = mesh.color_attributes.new(name=OVERLAY, domain="POINT", type="FLOAT_COLOR")
            colours = np.zeros((len(self.points), 4), dtype="f")
            for index, pigment in self.paint.items():
                if not 0 <= index < len(colours) or len(pigment) not in (3, 4):
                    raise ValueError(f"Invalid pigment on {self.name} point {index}")
                colours[index] = (*pigment, 1.0) if len(pigment) == 3 else pigment
            if not np.isfinite(colours).all() or np.any((colours[:, 3] < 0) | (colours[:, 3] > 1)):
                raise ValueError(f"Invalid pigment coverage on {self.name}")
            tint.data.foreach_set("color", colours.ravel())
            mesh.color_attributes.active_color = tint
        mesh.update()
        layer = mesh.uv_layers.new(name="Surface")
        xyz = np.asarray(self.points)
        indices = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", indices)
        coords = np.zeros((len(indices), 2), dtype="f")
        # All corners of a polygon use the same projection. This includes
        # plinths around a bend and the bevels on the sides of paving stones.
        face_normals = np.empty((len(mesh.polygons), 3), dtype="f")
        mesh.polygons.foreach_get("normal", face_normals.ravel())
        loops = np.asarray([len(f) for f in self.faces])
        normals = np.repeat(face_normals, loops, axis=0)
        axes = np.argmax(abs(normals), axis=1)
        pos = xyz[indices]
        scale = np.repeat(
            [SCANS[PALETTE[self.keys[m]].scan][2] if PALETTE[self.keys[m]].scan else 1.0 for m in self.slots], loops
        )
        coords[:, 0] = np.where(axes == 0, pos[:, 1], pos[:, 0]) / scale
        coords[:, 1] = np.where(axes == 2, pos[:, 1], pos[:, 2]) / scale
        if self.chart:
            pairs = np.full((len(self.points), 2), np.nan, dtype="f")
            pairs[list(self.chart.keys())] = list(self.chart.values())
            chart = pairs[indices]
            specified = np.isfinite(chart).all(axis=1)
            coords[specified] = chart[specified]
        layer.uv.foreach_set("vector", coords.ravel())
        result = bpy.data.objects.new(self.name, mesh)
        (parent or bpy.context.scene.collection).objects.link(result)
        return result


def light(name, xyz, power, *, color=None, landmark=False):
    bulb = bpy.data.lights.new(name, "POINT")
    bulb.color = color if color is not None else bpy.context.scene["lamp_color"]
    bulb.energy = power
    bulb.shadow_soft_size = 0.36
    obj = bpy.data.objects.new(name, bulb)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = xyz
    if landmark:
        obj["landmark"] = True
    return obj


def track(
    model,
    profile,
    a,
    b,
    *,
    keys=("pale", "shingle", "quartz", "quartz"),
    span=0.85,
    columns=3,
    apron=0.25,
    base=0.42,
    bevel=0.021,
    split=0.014,
    bed=None,
    rng,
):
    """Follow station edges exactly and carry every full width across bends."""
    for y0, y1 in profile.bands(a, b, span):
        if bed:
            corners = [
                (profile.edge(y, s) + s * (apron - 0.052), y, profile.elevation(y) - 0.057)
                for y, s in ((y0, -1), (y0, 1), (y1, 1), (y1, -1))
            ]
            model.slab(bed, corners, min(pt[2] for pt in corners) - base * 0.69, bevel=0.013)
        space = min(split * 0.5, (y1 - y0) * 0.14)
        for j in range(columns):
            polygon = []
            for y, index, gutter in (
                (y0 + space, j, 1),
                (y0 + space, j + 1, -1),
                (y1 - space, j + 1, -1),
                (y1 - space, j, 1),
            ):
                left, right = profile.edge(y, -1) - apron, profile.edge(y, 1) + apron
                x = left + (right - left) * index / columns + gutter * split * 0.5
                polygon.append((x, y, profile.elevation(y) - rng.uniform(0.0002, 0.0028)))
            model.slab(rng.choice(keys), polygon, min(p[2] for p in polygon) - base, bevel=bevel)


def weather(model, key, box, count, radius, rng):
    """Independent 3D flecks. UV holds one phase and velocity per fleck."""
    for _ in range(count):
        c = Vector(tuple(rng.uniform(a, b) for a, b in box))
        r = rng.uniform(0.29, 1.11) * radius
        u, v = rng.random(), rng.random()
        radial = Vector((math.cos(v * TAU), math.sin(v * TAU), rng.uniform(-1, 1))).normalized()
        tangent = radial.orthogonal().normalized()
        ids = [
            model.mapped(c + r * (x * radial + y * tangent), u, v)
            for x, y in ((-0.7, 0), (0, -0.44), (1, 0), (0.21, 0.44))
        ]
        model.face(key, *ids)
