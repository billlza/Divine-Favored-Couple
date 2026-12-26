"""Distant silhouettes, pine ledges and a spring below the Pingxi lookout.

Blender units are metres. The spring runs towards negative Y. Height and
flight time share a single source for the profile and the flow coordinates.
"""

import math
import random

import bpy
import numpy as np
import pingxi_maple
from mathutils import Vector
from mathutils.bvhtree import BVHTree

LAYER = "Beyond the Pingxi parapet"
POOL = 12.35
LIP = 27.1
SPRING_X = 9.6
SPRING_Y = 204.4
GRAVITY = 9.81
SPEED = 2.5
SURFACES = {
    "cliff": ("Layered shale", (0.18, 0.17, 0.142), 0.86),
    "pine": ("Wind-shaped pines", (0.037, 0.089, 0.045), 0.76),
    "fall": ("Split mountain spring", (0.74, 0.829, 0.837), 0.24),
    "pool": ("Jade plunge pool", (0.055, 0.192, 0.176), 0.2),
}


def finish(key):
    name, rgb, roughness = SURFACES[key]
    if name in bpy.data.materials:
        raise ValueError(f"Duplicate valley material {name}")
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes["Principled BSDF"]
    material.diffuse_color = (*rgb, 1.0)
    shader.inputs["Base Color"].default_value = (*rgb, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    material["valley_surface"] = key
    return material


class Profile:
    """Profile rings with linear point colours and optional flow coordinates."""

    def __init__(self):
        self.points = []
        self.colours = []
        self.faces = []

    def point(self, x, y, z, colour):
        self.points.append((x, y, z))
        self.colours.append((*colour, 1.0))
        return len(self.points) - 1

    def strip(self, lower, upper, *, closed=True):
        for i in range(0 if closed else 1, len(lower)):
            self.faces.append((lower[i - 1], lower[i], upper[i], upper[i - 1]))

    def mesh(self, name, material, *, uv=None, smooth=True):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], self.faces)
        if mesh.validate(verbose=True):
            raise ValueError(f"Invalid profile on {name}")
        mesh.materials.append(material)
        dye = mesh.color_attributes.new(name="Mineral and foliage", type="FLOAT_COLOR", domain="POINT")
        dye.data.foreach_set("color", np.asarray(self.colours, np.float32).ravel())
        if uv is not None:
            layer = mesh.uv_layers.new(name="Flow coordinates")
            ids = np.empty(len(mesh.loops), np.int32)
            mesh.loops.foreach_get("vertex_index", ids)
            layer.uv.foreach_set("vector", np.asarray(uv, np.float32)[ids].ravel())
        if smooth:
            mesh.polygons.foreach_set("use_smooth", np.ones(len(self.faces), bool))
        mesh.update()
        return mesh


def outcrop(material, seed):
    rng = random.Random(seed)
    m = Profile()
    angles = [math.tau * (j + rng.uniform(-0.251, 0.251)) / 17 for j in range(17)]
    radii = [rng.uniform(0.68, 1.26) for _ in angles]
    prev = None
    # A talus foot, cleaved ledges, and a narrow cap. Consecutive contours
    # share the same cracks, so the rock reads as one tilted formation.
    for z, radius in (
        (-0.61, 1.16),
        (0.02, 1.12),
        (0.28, 0.938),
        (0.301, 0.816),
        (0.57, 0.834),
        (0.7, 0.76),
        (0.735, 0.81),
        (0.916, 0.694),
        (0.969, 0.574),
        (1.0, 0.31),
    ):
        ring = []
        for a, r in zip(angles, radii, strict=True):
            b = radius * r * rng.uniform(0.82, 1.14)
            x = b * math.copysign(abs(math.cos(a)) ** 0.65, math.cos(a))
            y = b * math.copysign(abs(math.sin(a)) ** 0.65, math.sin(a))
            level = z + 0.046 * x - 0.065 * y + 0.031 * math.cos(4 * a + 0.9 * z)
            ring.append(m.point(x + 0.18 * z, y + 0.095 * z, level, (0.16, 0.15, 0.127)))
        if prev is not None:
            m.strip(prev, ring)
        else:
            m.faces.append(tuple(reversed(ring)))
        prev = ring
    m.faces.append(tuple(prev))
    return m.mesh(f"Jointed outcrop {seed}", material, smooth=True)


def pine(material, seed):
    """Graduated whorls with independently swept needle fans."""
    rng = random.Random(seed)
    m = Profile()
    bark = (0.071, 0.044, 0.022)
    lean = rng.uniform(-0.18, 0.27)

    def stem(t):
        return lean * t * t + 0.047 * math.sin(t * 5), 0.094 * t * t, t

    previous = None
    for t in (-0.32, 0.0, 0.27, 0.52, 0.71, 0.87, 1.0):
        cx, cy, z = stem(t)
        r = 0.006 + 0.019 * (1 - t)
        ring = [
            m.point(cx + math.cos(a) * r, cy + math.sin(a) * r, z, bark) for a in (i * math.tau / 6 for i in range(6))
        ]
        if previous:
            m.strip(previous, ring)
        previous = ring
    for i in range(32):
        t = 0.249 + 0.73 * i / 31
        a = 2.4 * i + rng.uniform(-0.36, 0.36)
        u, v = math.cos(a), math.sin(a)
        reach = (0.29 - 0.177 * t) * rng.uniform(0.67, 1.34)
        x, y, z = stem(t)
        ex, ey = x + u * reach * 0.61, y + v * reach * 0.61
        ez = z + 0.031 + 0.043 * t
        # Triangular branch section runs from trunk into the foliage.
        base = [
            m.point(x - v * 0.011, y + u * 0.011, z, bark),
            m.point(x + v * 0.011, y - u * 0.011, z, bark),
            m.point(x, y, z - 0.024, bark),
        ]
        end = m.point(ex, ey, ez, bark)
        for j in range(3):
            m.faces.append((base[j - 1], base[j], end))
        shade = (0.028 + 0.043 * t) * rng.uniform(0.64, 1.31)
        crown = m.point(ex, ey, ez + 0.041, (0.83 * shade, 1.46 * shade, 0.62 * shade))
        keel = m.point(ex, ey, ez - 0.036, (0.012, 0.032, 0.021))
        edge = []
        for j in range(17):
            theta = j * math.tau / 17
            w = rng.uniform(0.32, 1.42)
            dx = 0.63 * reach * w * math.cos(theta)
            dy = 0.49 * reach * w * math.sin(theta)
            edge.append(
                m.point(
                    ex + dx * u - dy * v,
                    ey + dy * u + dx * v,
                    ez + rng.uniform(-0.036, 0.026),
                    (0.44 * shade, 0.986 * shade, 0.54 * shade),
                )
            )
        for j in range(len(edge)):
            m.faces.extend(((edge[j - 1], edge[j], crown), (edge[j], edge[j - 1], keel)))
    return m.mesh(f"Ridge pine {seed}", material)


def threshold(material):
    """An inset lip under the water, falling away behind the four streams."""
    m = Profile()
    previous = None
    for depth, z in (
        (1.92, 6.0),
        (1.7, 14.0),
        (1.03, 21.0),
        (0.46, 25.0),
        (0.09, LIP - 0.18),
        (2.9, LIP - 0.32),
        (12.0, LIP - 0.32),
    ):
        row = []
        for i in range(21):
            x = SPRING_X + (i - 10) * 0.526
            y = SPRING_Y + depth + 0.08 * math.cos(4.0 * x)
            row.append(m.point(x, y, z + 0.076 * math.sin(3.0 * x), (0.15, 0.14, 0.11)))
        if previous:
            m.strip(previous, row, closed=False)
        previous = row
    return m.mesh("Inset spring shelf", material)


def cataract(material):
    m = Profile()
    uv = []
    duration = math.sqrt(2 * (LIP - POOL + 0.2) / GRAVITY)
    # A shallow inlet rolls into four distinct fans. UV.y measures elapsed
    # seconds along a streamline. Increasing velocity stretches the ripples.
    for offset, width, speed in ((-1.98, 0.357, 2.04), (-0.64, 1.435, SPEED), (1.17, 0.772, 2.19), (1.84, 0.261, 1.46)):
        prev = None
        for row in (-61, -32, -12, *range(-3, 23)):
            t = duration * row / 22
            ring = []
            for j in range(10):
                s = j / 9 - 0.5
                local = offset + s * width
                w = local * (1.0 + 0.079 * max(t, 0.0) ** 2)
                x = SPRING_X + w + 0.037 * math.sin(4 * local) * t
                y = SPRING_Y - (speed + 0.143 * math.cos(7 * local)) * t
                z = LIP - 0.5 * GRAVITY * max(t, 0.0) ** 2 + 0.083 * math.cos(6 * local)
                ring.append(m.point(x, y, z, (1.0 - 2.0 * abs(s), 0.83, 0.86)))
                uv.append((local, 1.0 - t))
            if prev:
                m.strip(ring, prev, closed=False)
            prev = ring
    return m.mesh("Spring over the lip", material, uv=uv)


def basin(material):
    m = Profile()
    # Enclose the surface with a raised bank. World units in the flow map
    # keep the plunge ripples centred even when the camera turns.
    uv = []
    impact = SPRING_Y - SPEED * math.sqrt(2 * (LIP - POOL) / GRAVITY)
    previous = None
    for j in range(11):
        v = (j - 5) / 5
        row = []
        for i in range(15):
            x = 6 + (i - 7) * 1.82
            y = 196 + v * (7.82 + 0.54 * math.sin(x * 0.57))
            row.append(m.point(x, y, POOL, (0.041, 0.155, 0.134)))
            uv.append((x - SPRING_X, 1.0 - (y - impact)))
        if previous:
            m.strip(previous, row, closed=False)
        previous = row
    return m.mesh("Basin beneath the spring", material, uv=uv)


def build(street):
    group = bpy.data.collections.new(LAYER)
    materials = {k: finish(k) for k in SURFACES}
    rng = random.Random(582)
    dg = bpy.context.evaluated_depsgraph_get()
    slopes = [BVHTree.FromObject(street.objects[f"Terraced ridge {i}"], dg) for i in range(1, 5)]

    def ground(x, y):
        hits = [tree.ray_cast((x, y, 240.0), (0.0, 0.0, -1.0), 420.0)[0] for tree in slopes]
        positions = [p.z for p in hits if p is not None]
        if not positions:
            raise ValueError(f"No hillside beneath {(x, y)}")
        return max(positions)

    def place(mesh, x, y, z, scale, angle=0.0):
        obj = bpy.data.objects.new(mesh.name, mesh)
        group.objects.link(obj)
        obj.location = (x, y, z)
        obj.rotation_euler.z = angle
        obj.scale = scale

    rocks = [outcrop(materials["cliff"], i) for i in (808, 813, 827)]
    pines = [pine(materials["pine"], i) for i in (314, 619, 421)]

    def tree(x, y, z, h):
        place(rng.choice(pines), x, y, z, (h, h, h), rng.random() * math.tau)

    def bluff(x, y, width, depth, top, *, crown=False, rotation=None):
        floor = ground(x, y)
        height = max(top - floor, 1.0)
        angle = rng.uniform(-0.48, 0.48) if rotation is None else rotation
        mesh = rng.choice(rocks)
        place(mesh, x, y, top - height, (width, depth, height), angle)
        if crown:
            u, v = 0.18 * width, 0.095 * depth
            tree(
                x + u * math.cos(angle) - v * math.sin(angle),
                y + u * math.sin(angle) + v * math.cos(angle),
                top - 0.07 * height,
                rng.uniform(3.1, 6.1),
            )

    for mesh in (cataract(materials["fall"]), basin(materials["pool"])):
        place(mesh, 0, 0, 0, (1, 1, 1))

    # A broad ledge connects the spring to the upper slope. The two flanks
    # are staggered so that the cleft stays visible from both terrace paths.
    place(threshold(materials["cliff"]), 0.0, 0.0, 0.0, (1.0, 1.0, 1.0))
    for x, y, a, b, h, trees in (
        (2.55, 208.7, 4.06, 4.33, 30.3, True),
        (1.07, 203.0, 3.9, 4.1, 22.9, False),
        (16.4, 208.0, 3.78, 3.63, 29.4, True),
        (18.6, 205.0, 5.0, 5.0, 25.7, True),
        (23.0, 210.0, 6.4, 8.0, 36.5, True),
        (26.0, 218.0, 6.3, 8.3, 51.0, True),
        (-5.1, 205.0, 5.1, 5.37, 27.0, True),
        (-7.0, 214.0, 5.4, 7.0, 37.9, True),
        (-16.0, 207.0, 6.42, 5.96, 23.9, False),
        (-12.0, 212.0, 5.3, 6.0, 28.1, True),
        (-17.0, 219.0, 7.0, 6.0, 32.7, True),
        (-25.0, 219.0, 6.0, 7.0, 26.0, False),
    ):
        bluff(x, y, a, b, h, crown=trees)
    for x, side in [(-7.0, -1.0), (19.0, 1.0)]:
        for j in range(8):
            y = 187.8 + 2.29 * j
            bluff(x + 0.42 * math.sin(j), y, 2.7, 3.0, POOL + rng.uniform(0.98, 3.0), crown=j in (1, 4))
            bluff(x + side * 2.5, y, 3.0, 4.0, POOL + rng.uniform(2.0, 5.4))
    for j in range(13):
        x = -5.9 + 2.05 * j
        bluff(x, 187.6 + 0.35 * math.sin(x * 0.57), 2.31, 2.22, max(POOL + 0.53, ground(x, 188.0) + 0.08))
        if x < 6.0 or x > 13.0:
            bluff(x, 203.0, 2.45, 2.1, POOL + rng.uniform(2.3, 5.5))
    for j in range(24):
        x = rng.choice((rng.uniform(-4.9, 6.0), rng.uniform(13.0, 18.0)))
        y = rng.uniform(198.4, 201.9)
        bluff(x, y, rng.uniform(0.57, 1.56), rng.uniform(0.45, 1.37), POOL + rng.uniform(0.15, 1.23))

    # Plant in groups along the contour rather than repeating one row.
    for x, y, n, radius, h in (
        (-22, 187, 19, 8, 6.8),
        (-10, 194, 12, 5, 6.0),
        (23, 190, 21, 7, 6.0),
        (-34, 211, 32, 12, 8.6),
        (40, 221, 31, 11, 7.9),
        (-11, 233, 39, 12, 7.0),
        (-36, 106, 33, 16, 7.0),
        (-56, 123, 33, 17, 8.0),
        (28, 117, 23, 13, 7.5),
        (28, 87, 28, 11, 7.0),
        (-48, 80, 38, 15, 7.0),
        (13, 96, 12, 6, 4.0),
        (-28, 156, 24, 11, 8.0),
        (37, 167, 24, 13, 7.0),
    ):
        for _ in range(n):
            a = rng.uniform(0, math.tau)
            r = math.sqrt(rng.random()) * radius
            u, v = x + r * math.cos(a), y + r * math.sin(a)
            if -8.0 < u < 20.0 and 177 < v < 218:
                continue
            if abs(u) < 11.0:
                continue
            tree(u, v, ground(u, v) - 0.11, h * rng.uniform(0.59, 1.31))
    for x, y, spread, amount, rise in (
        (-47, 137, 22, 19, 13.0),
        (-75, 74, 29, 23, 23.0),
        (59, 74, 22, 16, 24.0),
        (-112, 22, 34, 26, 35.0),
        (75, 128, 26, 17, 35.0),
        (-47, 251, 21, 17, 14.0),
        (-65, -84, 48, 28, 29.0),
        (53, -98, 41, 22, 34.0),
        (-99, -251, 93, 32, 41.0),
        (68, -217, 87, 29, 34.0),
        (47, 309, 41, 24, 32.0),
    ):
        for _ in range(amount):
            a = rng.uniform(0, math.tau)
            r = math.sqrt(rng.random())
            u, v = x + r * spread * math.cos(a), y + r * spread * 0.71 * math.sin(a)
            width = rng.uniform(0.14, 0.407) * rise
            top = ground(u, v) + rise * rng.uniform(0.65, 1.45) * (1.2 - 0.68 * r)
            bluff(u, v, width, width * rng.uniform(0.68, 1.22), top, crown=rng.random() < 0.59)
    # Small debris gathers along the two flanks of the plunge pool.
    for i in range(46):
        x = rng.choice((rng.uniform(-6.0, 6.2), rng.uniform(12.99, 18.0)))
        y = rng.uniform(197.0, 203.7)
        radius = rng.uniform(0.48, 1.83)
        bluff(x, y, radius, 0.97 * radius, POOL + rng.uniform(0.22, 3.18), crown=i % 8 == 0)
    for x, y, z, width in (
        (4.1, 202.7, 23.0, 2.15),
        (5.37, 202.2, 16.0, 1.63),
        (13.63, 203.7, 21.0, 1.72),
        (14.5, 201.0, 16.4, 3.0),
        (12.36, 200.6, 14.0, 1.16),
        (7.68, 201.0, 13.8, 0.81),
        (8.1, 200.1, 12.96, 0.57),
        (10.3, 200.6, 13.82, 0.83),
    ):
        bluff(x, y, width, width * 0.904, z)
    # Pines frame the otherwise open shoulder beyond the gate.
    for x, y in [(-76, 57), (-58, 109), (-92, 128), (-82, 156), (60, -9)]:
        for _ in range(8):
            u = x + rng.uniform(-15.0, 15.0)
            v = y + rng.uniform(-8.0, 8.0)
            tree(u, v, ground(u, v) - 0.13, rng.uniform(5.0, 10.7))
    # The upper water course emerges between two smaller shoulders.
    for x, y, height, radius in [
        (5.2, 211.0, 30.8, 2.7),
        (13.8, 212.0, 31.9, 3.6),
        (4.0, 214.0, 31.3, 3.9),
        (15.0, 214.0, 32.7, 3.7),
    ]:
        bluff(x, y, radius, radius * 0.81, height, crown=True)
    # The banks are below the level of the parapet. Keep an open view
    # towards the spring and anchor each root in the higher ground mesh.
    maples = [pingxi_maple.grow(Profile(), materials["pine"], seed) for seed in (318, 751)]
    for i, (x, y, height, yaw) in enumerate(
        (
            (-5.38, 171.9, 1.02, 0.56),
            (8.82, 172.6, 0.93, 2.18),
            (-9.5, 178.2, 1.16, 2.47),
            (12.1, 178.9, 1.11, 0.57),
            (-15.7, 133.4, 1.42, 2.52),
            (15.46, 142.62, 1.34, 1.93),
            (-11.8, 90.9, 1.32, 1.25),
            (14.2, 102.8, 1.28, 0.41),
            (17.1, 84.5, 1.39, 2.17),
            (-14.3, 76.41, 1.29, -0.28),
        )
    ):
        place(maples[i % 2], x, y, ground(x, y) - 0.04, (height,) * 3, yaw)
    return group


def verify(layer, route):
    """Validate shared geometry, water placement and clearance before batching."""
    if layer.children:
        raise ValueError("Expected a single valley mesh collection")
    floor = route["stations"]
    limits = np.asarray([[s["distance"], s["left"], s["right"]] for s in floor]).T
    counts = dict.fromkeys(SURFACES, 0)
    for obj in layer.objects:
        if (
            obj.type != "MESH"
            or obj.hide_render
            or obj.modifiers
            or obj.parent
            or obj.data.shape_keys
            or len(obj.material_slots) != 1
            or obj.material_slots[0].link != "DATA"
            or obj.matrix_world.to_3x3().determinant() <= 0
        ):
            raise ValueError(f"Expected a finished, shared valley mesh at {obj.name}")
        key = obj.active_material.get("valley_surface")
        if key not in counts:
            raise ValueError(f"Unrecognised valley material at {obj.name}")
        counts[key] += 1
        bounds = np.asarray([tuple(obj.matrix_world @ Vector(p)) for p in obj.bound_box])
        if not np.isfinite(bounds).all():
            raise ValueError(f"Invalid valley bounds at {obj.name}")
        low, high = bounds.min(axis=0), bounds.max(axis=0)
        if low[1] > limits[0, -1] + 0.5 or high[1] < limits[0, 0] - 0.5:
            continue
        distances = np.clip(limits[0], low[1], high[1])
        left, right = (np.interp(distances, limits[0], column) for column in limits[1:])
        if low[0] < right.max() + 0.5 and high[0] > left.min() - 0.5:
            raise ValueError(f"Valley mesh in the walk corridor at {obj.name}")
    if counts["fall"] != 1 or counts["pool"] != 1 or not counts["pine"] or not counts["cliff"]:
        raise ValueError(f"Missing or duplicated valley elements {counts}")
    print("Valley placements", counts)
    return set(layer.objects)
