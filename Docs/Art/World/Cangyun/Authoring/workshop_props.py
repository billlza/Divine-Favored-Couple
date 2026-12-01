"""Editable village cart, fishing creels and practice post. Units are metres."""

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from architecture import beam, box
from landscape import ground_at, group, mesh_object, surface, terrain_tree
from surface_scans import TIMBER_UV

TAU = math.tau


def clay(role):
    name = "Workshop clay - " + role
    material = bpy.data.materials.get(name)
    if material is None:
        material = surface(name, (0.48, 0.48, 0.48), 0.85)
        material["workshop_finish"] = role
        if role in ("wood", "darkwood"):
            material["scan_uv"] = TIMBER_UV
    return material


def tubes(name, paths, radius, destination, role, sides=7):
    """Sweep closed-section mesh strands. A parallel-transport frame keeps bends untwisted."""
    verts, faces = [], []
    for path in paths:
        points = [Vector(p) for p in path]
        first = len(verts)
        for i, p in enumerate(points):
            tangent = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
            if i == 0:
                normal = tangent.orthogonal().normalized()
            else:
                normal = previous.rotation_difference(tangent) @ normal
            across = tangent.cross(normal).normalized()
            for j in range(sides):
                a = TAU * j / sides
                verts.append(tuple(p + radius * (math.cos(a) * normal + math.sin(a) * across)))
            if i:
                start = first + (i - 1) * sides
                for j in range(sides):
                    k = (j + 1) % sides
                    faces.append((start + j, start + k, start + k + sides, start + j + sides))
            previous = tangent
        faces.extend(
            (tuple(reversed(range(first, first + sides))), tuple(range(len(verts) - sides, len(verts))))
        )
    obj = mesh_object(name, verts, faces, destination, clay(role), "workshop_strands")
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def assembly(name, destination, origin, yaw=0):
    members = list(destination.objects)
    root = bpy.data.objects.new(name, None)
    destination.objects.link(root)
    root.location = origin
    root.rotation_euler.z = yaw
    root.empty_display_size = 0.22
    for obj in members:
        obj.parent = root
    return root


def wheel(collection, x):
    # The felloes form eight keyed wooden segments inside a continuous iron tyre.
    z, radius = 0.515, 0.515
    for segment in range(8):
        a = TAU * segment / 8
        angles = np.linspace(a + 0.004, a + TAU / 8 - 0.004, 6)
        verts = [
            (x + dx, r * math.cos(t), z + r * math.sin(t))
            for t in angles
            for dx, r in ((-0.041, 0.440), (0.041, 0.440), (0.041, 0.502), (-0.041, 0.502))
        ]
        faces = [
            (i + j, i + 4 + j, i + 4 + (j + 1) % 4, i + (j + 1) % 4)
            for i in range(0, len(verts) - 4, 4)
            for j in range(4)
        ]
        faces.extend(((0, 1, 2, 3), tuple(reversed(range(len(verts) - 4, len(verts))))))
        obj = mesh_object(
            "Keyed elm felloe",
            verts,
            [tuple(reversed(face)) for face in faces],
            collection,
            clay("wood"),
            "wheel_rim",
        )
        uv = obj.data.uv_layers.new(name=TIMBER_UV).uv
        for loop in obj.data.loops:
            index = loop.vertex_index
            uv[loop.index].vector = ((index % 4) * 0.059, (angles[index // 4] - a) * radius)
    # Rolled band has a rectangular section, including the two exposed sidewalls.
    ring = []
    for i in range(64):
        a = TAU * i / 64
        ring.extend(
            (x + dx, r * math.cos(a), z + r * math.sin(a))
            for dx, r in ((-0.046, 0.500), (0.046, 0.500), (0.046, radius), (-0.046, radius))
        )
    faces = [
        (4 * i + j, 4 * i + (j + 1) % 4, 4 * ((i + 1) % 64) + (j + 1) % 4, 4 * ((i + 1) % 64) + j)
        for i in range(64)
        for j in range(4)
    ]
    mesh_object("Rolled iron tyre", ring, faces, collection, clay("iron"), "wheel_tyre")
    for i in range(12):
        a = TAU * (i + 0.25) / 12
        beam(
            "Drawn spoke",
            (x, 0.077 * math.cos(a), z + 0.077 * math.sin(a)),
            (x, 0.451 * math.cos(a), z + 0.451 * math.sin(a)),
            0.023,
            collection,
            clay("wood"),
            vertices=8,
        )
    beam(
        "Turned wheel hub",
        (x - 0.108, 0, z),
        (x + 0.108, 0, z),
        0.102,
        collection,
        clay("darkwood"),
        vertices=20,
    )
    tip = x + math.copysign(0.128, x)
    beam("Axle pin", (x, 0, z), (tip, 0, z), 0.044, collection, clay("iron"))
    beam(
        "Retaining cotter",
        (tip, -0.039, z - 0.029),
        (tip, 0.039, z + 0.029),
        0.011,
        collection,
        clay("iron"),
        vertices=8,
    )


def sack_uv(obj, sides=32):
    mesh = obj.data
    ring = [v.co for v in mesh.vertices[2 * sides : 3 * sides]]
    perimeter = sum((ring[(j + 1) % sides] - p).length for j, p in enumerate(ring))
    uv = mesh.uv_layers.new(name="Sack weave").uv
    for face in mesh.polygons:
        seam = face.loop_total == 4 and face.index % sides == sides - 1
        for loop in face.loop_indices:
            index = mesh.loops[loop].vertex_index
            v = mesh.vertices[index].co
            j = index % sides
            if face.loop_total == 4:
                uv[loop].vector = (perimeter * (sides if seam and j == 0 else j) / sides, v.z)
            else:
                uv[loop].vector = (v.x, v.y)


def grain_sack(collection, center, size, turn):
    profile = ((0, 0.43), (0.09, 0.83), (0.28, 1), (0.56, 0.95), (0.81, 0.69), (0.93, 0.19), (1, 0.25))
    count = 32
    verts = []
    for level, radius in profile:
        for j in range(count):
            a = TAU * j / count
            puckers = (
                1 + (0.025 + 0.093 * level**3) * math.sin(9 * a + level) + 0.033 * math.sin(3 * a - 0.5)
            )
            verts.append(
                (
                    size[0] * radius * puckers * math.cos(a),
                    size[1] * radius * puckers * math.sin(a),
                    size[2] * (level + 0.027 * level * math.sin(3 * a)),
                )
            )
    faces = [
        (
            j * count + i,
            j * count + (i + 1) % count,
            (j + 1) * count + (i + 1) % count,
            (j + 1) * count + i,
        )
        for j in range(len(profile) - 1)
        for i in range(count)
    ]
    faces += [tuple(reversed(range(count))), tuple(range(len(verts) - count, len(verts)))]
    sack = mesh_object("Gathered grain sack", verts, faces, collection, clay("canvas"), "grain_sack")
    sack_uv(sack, count)
    sack.location, sack.rotation_euler.z = center, turn
    for p in sack.data.polygons:
        p.use_smooth = True
    seams = []
    for j in (0, count // 2):
        line = [Vector(verts[k * count + j]) for k in range(len(profile) - 1)]
        seams.append(line)
        for a, b in zip(line, line[1:]):
            for f in (0.14, 0.43, 0.72):
                q = a.lerp(b, f)
                seams.append([q + Vector((0.002, -0.008, -0.003)), q + Vector((0.002, 0.009, 0.005))])
    seam = tubes("Stitched sack selvedges", seams, 0.0035, collection, "rope", 5)
    seam.location, seam.rotation_euler.z = center, turn
    knots = [
        [
            (size[0] * 0.205 * math.cos(a), size[1] * 0.205 * math.sin(a), size[2] * 0.929 + 0.002 * a)
            for a in np.linspace(0, TAU * 1.85, 55)
        ],
        [
            (size[0] * 0.20, 0, size[2] * 0.93),
            (size[0] * 0.34, 0.016, size[2] * 0.91),
            (size[0] * 0.47, 0.032, size[2] * 0.82),
        ],
    ]
    binding = tubes("Twine at the gathered mouth", knots, 0.008, collection, "rope")
    binding.location, binding.rotation_euler.z = center, turn


def village_cart(land):
    collection = group("Field cart with grain at the lane entrance")
    for x in (-0.60, 0.60):
        wheel(collection, x)
    beam("Hardwood axle", (-0.69, 0, 0.515), (0.69, 0, 0.515), 0.069, collection, clay("darkwood"))
    for x in (-0.39, 0.39):
        box(
            "Underfloor bearer",
            (x, 0.14, 0.588),
            (0.084, 1.69, 0.116),
            collection,
            clay("darkwood"),
            0.009,
        )
        beam(
            "Shaped cart shaft",
            (x, -0.38, 0.61),
            (x * 1.22, -1.75, 0.77),
            0.043,
            collection,
            clay("wood"),
        )
        beam(
            "Handle grip",
            (x * 1.22, -1.74, 0.77),
            (x * 1.25, -1.99, 0.80),
            0.039,
            collection,
            clay("darkwood"),
        )
    beam("Parking leg", (0, -0.65, 0.64), (0, -0.91, 0.017), 0.037, collection, clay("darkwood"))
    box("Parking shoe", (0, -0.91, 0.027), (0.21, 0.14, 0.052), collection, clay("darkwood"), 0.012)
    for i in range(7):
        box(
            "Bed plank",
            ((i - 3) * 0.133, 0.10, 0.665),
            (0.129, 1.66, 0.068),
            collection,
            clay("wood"),
            0.006,
        )
    for x in (-0.468, 0.468):
        for y in (-0.64, 0.10, 0.84):
            box(
                "Staked cart side",
                (x, y, 0.866),
                (0.055, 0.061, 0.43),
                collection,
                clay("darkwood"),
                0.007,
            )
        for z in (0.774, 0.943):
            box("Side board", (x, 0.101, z), (0.042, 1.67, 0.113), collection, clay("wood"), 0.008)
    for z in (0.773, 0.943):
        box("Tail board", (0, 0.891, z), (0.90, 0.044, 0.114), collection, clay("wood"), 0.008)
    for offset, size, turn in (
        ((-0.17, -0.31, 0.696), (0.25, 0.29, 0.38), -0.19),
        ((0.16, 0.17, 0.696), (0.24, 0.33, 0.41), 0.18),
        ((-0.16, 0.54, 0.696), (0.257, 0.30, 0.42), -0.25),
        ((-0.10, 0.25, 0.99), (0.25, 0.32, 0.38), -0.43),
    ):
        grain_sack(collection, offset, size, turn)
    x, y, yaw = 3.69, 7.05, 0.38
    support = terrain_tree([land]).tree
    rotation = Matrix.Rotation(yaw, 3, "Z")
    feet = [rotation @ Vector(point) for point in ((-0.60, 0, 0), (0.60, 0, 0), (0, -0.91, 0))]
    heights = [ground_at(support, x + p.x, y + p.y) for p in feet]
    dx, dy, base = np.linalg.solve([[p.x, p.y, 1] for p in feet], heights)
    root = assembly("Parked cart on both wheels and its shoe", collection, (x, y, base - 0.004))
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = (
        Vector((0, 0, 1)).rotation_difference(Vector((-dx, -dy, 1)).normalized())
        @ rotation.to_quaternion()
    )
    return collection


def creel(collection, name, origin, size, yaw):
    # A pair of opposed diagonal weaves run between graduated hoops. The throat
    # turns inwards behind the open lip so it reads correctly from either end.
    body = group(name, collection)
    stations = (
        (0, 0.25),
        (0.08, 0.30),
        (0.24, 0.315),
        (0.52, 0.28),
        (0.74, 0.204),
        (0.91, 0.074),
        (0.94, 0.031),
    )

    def ring(y, r, n=48):
        return [
            (size * r * math.cos(a), size * y, size * (0.315 + r * math.sin(a)))
            for a in np.linspace(0, TAU, n + 1)
        ]

    hoops = [ring(y, r) for y, r in stations]
    hoops += [ring(-0.014, 0.251), ring(0.17, 0.145), ring(0.27, 0.081)]
    tubes("Willow hoops and the inward throat", hoops, 0.012 * size, body, "reed", 8)
    for direction in (-1, 1):
        strands = []
        for j in range(26):
            path = []
            for y in np.linspace(0, 0.94, 37):
                r = np.interp(y, *np.asarray(stations).T) + 0.0048 * direction * math.cos(y * 32)
                a = TAU * j / 26 + direction * y * 1.48
                path.append((size * r * math.cos(a), size * y, size * (0.315 + r * math.sin(a))))
            strands.append(path)
        tubes(
            "Diagonal split willow", strands, 0.0068 * size, body, "reed" if direction == 1 else "rope", 6
        )
    prongs = []
    for j in range(21):
        a = TAU * j / 21
        prongs.append(
            [
                (size * r * math.cos(a), size * y, size * (0.315 + r * math.sin(a)))
                for y, r in ((0, 0.247), (0.06, 0.226), (0.17, 0.145), (0.29, 0.069))
            ]
        )
    tubes("Inward funnel staves", prongs, 0.008 * size, body, "reed", 6)
    return assembly("Creel on the loading skid", body, origin, yaw)


def quay_creels(level):
    collection = group("Fishers' loading skid at the river stairs")
    # Low skids cross the quay and support both traps clear of the damp paving.
    for y in (-0.22, 0.38):
        box("Skid runner", (0, y, 0.048), (1.60, 0.105, 0.096), collection, clay("darkwood"), 0.012)
    for i in range(6):
        box(
            "Split loading batten",
            ((i - 2.5) * 0.245, 0.105, 0.113),
            (0.200, 1.02, 0.056),
            collection,
            clay("wood"),
            0.008,
        )
    roots = [
        creel(collection, "Large willow creel", (-0.37, -0.32, 0.141), 1.08, 0.12),
        creel(collection, "Small willow creel", (0.36, -0.23, 0.141), 0.93, -0.11),
    ]
    # Set aside the hand line in a broad, low spiral beside the skid.
    coil = []
    for a in np.linspace(0, TAU * 4.4, 185):
        r = 0.075 + 0.0075 * a
        coil.append(
            (0.94 + r * math.cos(a), 0.18 + 0.71 * r * math.sin(a), 0.021 + 0.004 * math.sin(a * 2))
        )
    coil += [(1.18, 0.35, 0.021), (1.27, 0.52, 0.020), (1.31, 0.68, 0.020)]
    tubes("Coiled hand line", [coil], 0.014, collection, "rope", 8)
    base = assembly("Fisher's landing", collection, (1.17, -0.94, level - 0.003), -0.28)
    for root in roots:
        root.parent = base
    return collection


def practice_post():
    collection = group("Replaceable rope-wrapped training post")
    # Split stone foot, fitted socket and a drawbored through-arm.
    box("Practice post stone foot", (0, 0, 0.092), (0.59, 0.49, 0.184), collection, clay("stone"), 0.035)
    box("Socket collar", (0, 0, 0.192), (0.37, 0.32, 0.064), collection, clay("iron"), 0.013)
    beam(
        "Hewn heartwood upright", (0, 0, 0.16), (0, 0, 1.89), 0.168, collection, clay("wood"), vertices=12
    )
    beam(
        "Truncated post crown",
        (0, 0, 1.879),
        (0, 0, 1.926),
        0.153,
        collection,
        clay("darkwood"),
        vertices=12,
    )
    box(
        "Crossarm through the mortise",
        (0, -0.013, 1.46),
        (1.51, 0.129, 0.148),
        collection,
        clay("wood"),
        0.028,
    )
    for x in (-0.64, 0.64):
        beam(
            "Rounded arm grip",
            (x - 0.142, -0.013, 1.46),
            (x + 0.142, -0.013, 1.46),
            0.089,
            collection,
            clay("darkwood"),
        )
    for z in (0.33, 1.46):
        beam(
            "Visible hardwood drawpin",
            (0, -0.183, z),
            (0, 0.184, z),
            0.035,
            collection,
            clay("darkwood"),
            vertices=10,
        )
    # Each stroke pad is a continuous helical winding, not a cylinder with painted stripes.
    for low, turns, pitch, radius in (
        (0.54, 5, 0.028, 0.176),
        (0.82, 13, 0.037, 0.181),
        (1.63, 4, 0.029, 0.169),
    ):
        strands = []
        # The three plies roll about the helix; their ridges survive the clay pass.
        for ply in range(3):
            path = []
            for t in np.linspace(0, turns * TAU, turns * 104 + 1):
                twist = 15 * t + TAU * ply / 3
                r = radius + 0.010 * math.sin(t / (2 * turns)) + pitch * 0.218 * math.cos(twist)
                z = low + pitch * t / TAU + pitch * 0.218 * math.sin(twist)
                path.append((r * math.cos(t), r * math.sin(t), z))
            strands.append(path)
        tubes("Three-ply wound striking pad", strands, pitch * 0.352, collection, "rope", 6)
    for side in (-1, 1):
        turns = 6
        ts = np.linspace(0, turns * TAU, turns * 20 + 1)
        path = [
            (side * (0.50 + 0.032 * t / TAU), -0.013 + 0.088 * math.cos(t), 1.46 + 0.088 * math.sin(t))
            for t in ts
        ]
        tubes("Arm-end binding", [path], 0.016, collection, "reed", 8)
    for side in (-1, 1):
        t = np.linspace(0, TAU * 2, 84)
        lash = [
            (0.196 * math.cos(a), 0.171 * math.sin(a), 1.454 + side * 0.100 * math.cos(a) + 0.003 * a)
            for a in t
        ]
        tubes("Crossed keeper lashing", [lash], 0.013, collection, "reed", 7)
    root = assembly("Training dummy socket origin", collection, (-3.2, -1.8, 0))
    root["runtime_anchor"] = "trainingDummy"
    return collection


def finish(destination, palette):
    for obj in destination.all_objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            role = slot.material.get("workshop_finish")
            if role:
                slot.material = palette[role]


def fibre_palette():
    return {
        "rope": surface("Twisted flax cord", (0.28, 0.172, 0.079), 0.87),
        "reed": surface("Polished split willow", (0.43, 0.296, 0.135), 0.69),
        "iron": surface("Forged iron and worn pins", (0.095, 0.087, 0.074), 0.51, 0.63),
    }
