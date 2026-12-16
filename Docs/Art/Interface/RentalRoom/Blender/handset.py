"""Galaxy S26 Ultra in metres, with a portrait banking hold and a landscape game hold."""

import math

import bpy
import numpy as np
from hand_anatomy import grip
from hand_cuff import knit
from hand_material import skin
from hand_topology import hand_source
from mathutils import Matrix
from workshop import box, ellipsoid, empty, material, mesh, rod

LENGTH, WIDTH, THICKNESS = 0.1636, 0.0781, 0.0079
DISPLAY = (0.15872, 0.07326)


def outline(length, width, radius, count=16):
    rim = []
    for sx, sy, a in [(1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 3 * math.pi / 2)]:
        for theta in np.linspace(a, a + math.pi / 2, count):
            rim.append(
                (
                    sx * (length / 2 - radius) + radius * math.cos(theta),
                    sy * (width / 2 - radius) + radius * math.sin(theta),
                )
            )
    return rim


def slab(name, loc, size, radius, depth, bevel, mat, parent):
    w, h = size
    pts = []
    faces = []
    for shrink, z in [(bevel, -depth / 2), (0, -depth / 2 + bevel), (0, depth / 2 - bevel), (bevel, depth / 2)]:
        pts.extend((x, y, z) for x, y in outline(w - 2 * shrink, h - 2 * shrink, radius - shrink))
    n = len(pts) // 4
    for j in range(3):
        for i in range(n):
            k = j * n + i
            following = j * n + (i + 1) % n
            faces.append((k, following, following + n, k + n))
    faces.extend([tuple(reversed(range(n))), tuple(range(3 * n, 4 * n))])
    ob = mesh(name, pts, faces, mat, parent, loc, smooth=True)
    ob.data.polygons[-1].use_smooth = False
    ob.data.polygons[-2].use_smooth = False
    return ob


def settle(phone, level):
    """Rest the back cover and the raised camera on a common tangent, preserving the plan anchor."""
    graph = bpy.context.evaluated_depsgraph_get()
    parts = []
    for part in phone.children:
        if part.type != "MESH":
            continue
        obj = part.evaluated_get(graph)
        points = np.empty((len(obj.data.vertices), 3), np.float32)
        obj.data.vertices.foreach_get("co", points.ravel())
        transform = np.array(obj.matrix_local)
        parts.append(points @ transform[:3, :3].T + transform[:3, 3])
    points = np.concatenate(parts)
    left = points[:, 0] < 0

    def heights(angle):
        return math.cos(angle) * points[:, 2] - math.sin(angle) * points[:, 0]

    def imbalance(angle):
        height = heights(angle)
        return height[left].min() - height[~left].min()

    lo, hi = -.12, .12
    if not imbalance(lo) < 0 < imbalance(hi):
        raise ValueError("Rest angle outside the camera housing clearance")
    for _ in range(24):
        middle = (lo + hi) / 2
        if imbalance(middle) < 0:
            lo = middle
        else:
            hi = middle
    pitch = (lo + hi) / 2
    phone.rotation_euler.y = pitch
    phone.location.z = level - heights(pitch).min()


def make_phone(parent, level):
    phone = empty("Handset", (0.24, 0.27, level), parent)
    material("Graphite aluminium", (0.14, 0.151, 0.168), 0.33, 0.77)
    material("Polished rail", (0.31, 0.329, 0.35), 0.24, 0.83)
    material("Back graphite glass", (0.059, 0.068, 0.078), 0.47, 0.24)
    material("Lens sapphire", (0.015, 0.035, 0.060), 0.17, 0.44)
    material("OLED mask", (0.009, 0.010, 0.013), 0.29, 0.04)
    material("ScreenPixels", (0.02, 0.02, 0.02), 0.32)
    slab("S26 aluminium frame", (0, 0, 0), (LENGTH, WIDTH), 0.0089, THICKNESS, 0.00066, "Graphite aluminium", phone)
    slab("Back cover", (0, 0, -0.00363), (0.16225, 0.07675), 0.0083, 0.00098, 0.00023, "Back graphite glass", phone)
    slab("Edge polish", (0, 0, 0.00315), (0.16313, 0.07761), 0.00869, 0.00052, 0.00011, "Polished rail", phone)
    slab("Cover glass", (0, 0, 0.00363), (0.16259, 0.07711), 0.00845, 0.00071, 0.00016, "OLED mask", phone)
    rim = outline(*DISPLAY, 0.0069)
    panel = mesh(
        "DisplayPixels",
        [(0, 0, 0.00401)] + [(x, y, 0.00401) for x, y in rim],
        [(0, i + 1, (i + 1) % len(rim) + 1) for i in range(len(rim))],
        "ScreenPixels",
        phone,
    )
    uv = panel.data.uv_layers.new(name="Pixels")
    for loop in panel.data.loops:
        v = panel.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (v.x / DISPLAY[0] + 0.5, v.y / DISPLAY[1] + 0.5)
    for r, z, mat in [(0.00173, 0.00403, "OLED mask"), (0.00096, 0.00410, "Lens sapphire")]:
        ellipsoid("Front camera", (DISPLAY[0] / 2 - 0.00415, 0, z), (r, r, 0.00010), mat, phone, 48, 8)
    for x, label, sz in [(0.027, "VolumeRocker", 0.0195), (0.003, "Power key", 0.010)]:
        slab(label, (x, WIDTH / 2 + 0.00036, 0), (sz, 0.00145), 0.00067, 0.00215, 0.0002, "Polished rail", phone)
    for x in [-0.057, 0.054]:
        for s in [-1, 1]:
            box(
                "Antenna break", (x, s * (WIDTH / 2 - 0.00016), 0), (0.00105, 0.00048, 0.0058), "Rubber", 0.00012, phone
            )
    box("USB C socket", (-LENGTH / 2 - 0.00005, 0, 0), (0.0003, 0.0086, 0.0027), "Rubber", 0.00013, phone)
    for i in range(6):
        box(
            "Speaker slot",
            (-LENGTH / 2, -0.009 - i * 0.0019, -0.0002),
            (0.00034, 0.00086, 0.00165),
            "Ink",
            0.00016,
            phone,
        )
    # Three main lenses share the raised island on the upper rear quarter.
    slab(
        "Rear camera island",
        (0.046, 0.020, -0.0051),
        (0.061, 0.0215),
        0.0105,
        0.0033,
        0.00052,
        "Back graphite glass",
        phone,
    )
    for x, y, r in [
        (0.067, 0.020, 0.0082),
        (0.046, 0.020, 0.0082),
        (0.025, 0.020, 0.0082),
        (0.056, 0.0005, 0.0052),
        (0.034, 0.0005, 0.004),
    ]:
        for z, rr, h, mat in [
            (-0.0069, r, 0.0011, "Graphite aluminium"),
            (-0.0079, r * 0.92, 0.00043, "Polished rail"),
            (-0.0081, r * 0.80, 0.00032, "Lens sapphire"),
        ]:
            ellipsoid("Optical ring", (x, y, z), (rr, rr, h), mat, phone, 44, 12)
    ellipsoid("Flash diffuser", (0.065, 0.002, -0.0044), (0.0021, 0.0021, 0.00055), "Enamel", phone)
    for i in range(7):
        x = -0.062 + i * 0.0027
        rod("Edge abrasion", (x, -0.03885, 0.0026), (x + 0.00075, -0.03888, 0.0024), 0.00006, "ScrapedEdge", phone)
    settle(phone, level)
    holds(phone)
    rest = empty("PhoneRest", phone.location, parent)
    rest.rotation_euler = phone.rotation_euler
    held = empty("PhoneRaised", (0.19, -0.38, 1.24), parent)
    held.rotation_euler = (math.radians(64), math.radians(-3), math.radians(-2.5))
    upright = empty("PhoneUpright", held.location, parent)
    upright.rotation_euler = (held.rotation_euler.to_matrix() @ Matrix.Rotation(math.pi / 2, 3, "Z")).to_euler()
    return phone


def holds(phone):
    """Two independent mounts, each with a hold calibrated on the evaluated hand."""
    source = hand_source()
    skin(source, "ChenHand")
    knit()
    wide = empty("Grip", parent=phone)
    vertical = empty("PortraitGrip", parent=phone)
    vertical.rotation_euler.z = -math.pi / 2
    for side in (-1, 1):
        grip(side, empty("Hand mount", parent=wide), source, portrait=False)
        shift = (-side * 0.044, -0.020 if side > 0 else -0.038, 0.0)
        grip(side, empty("Portrait hand", shift, vertical), source, portrait=True)
