"""Pose-space tailoring and contact-corrective hands for the flute performance."""

import math

import bmesh
import bpy
import numpy as np
from flute_performance import AXIS, DIGITS, FRONT
from hand_anatomy import pose_hand
from hand_material import skin
from hand_topology import hand_source, unit
from hand_weights import webbing
from illustration_strands import curve
from mathutils import Matrix, Vector
from workshop import MAT, material, mesh, tube


def rest_bind(ob, rig, names, weights):
    """Undo the fitted pose at each point before attaching the hand or garment."""
    data = ob.data
    if weights.shape != (len(data.vertices), len(names)) or np.any(weights < 0) or not np.allclose(weights.sum(axis=1), 1.0):
        raise ValueError(f"Invalid skin weights on {ob.name}")
    if ob.modifiers or ob.parent:
        raise ValueError(f"Expected a resolved, unbound surface on {ob.name}")
    matrices = []
    for name in names:
        bone = rig.pose.bones[name]
        matrices.append(np.asarray(bone.matrix @ bone.bone.matrix_local.inverted()))
    blended = np.einsum("nk,kij->nij", weights, np.array(matrices))
    linear = blended[:, :3, :3]
    if not np.all(np.linalg.det(linear) > 0.01):
        raise ValueError(f"Collapsed joint blend on {ob.name}")
    posed = np.empty((len(data.vertices), 3), dtype=np.float32)
    data.vertices.foreach_get("co", posed.ravel())
    target = posed - blended[:, :3, 3]
    points = np.linalg.solve(linear, target[:, :, None])[:, :, 0]
    data.vertices.foreach_set("co", points.astype(np.float32).ravel())
    data.update()
    ob.parent = rig
    for index, name in enumerate(names):
        group = ob.vertex_groups.new(name=name)
        column = weights[:, index]
        rigid = np.flatnonzero(column == 1.0)
        if len(rigid):
            group.add(rigid.tolist(), 1.0, "REPLACE")
        for i in np.flatnonzero((column > 0.0) & (column < 1.0)):
            group.add([int(i)], float(column[i]), "REPLACE")
    ob.modifiers.new("Performance skin", "ARMATURE").object = rig


def fabric(name, grid, slots, materials, inward=False):
    rows, n, _ = grid.shape
    faces = []
    for j in range(rows - 1):
        for i in range(n):
            a = j * n + i
            b = j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    if inward:
        faces = [f[::-1] for f in faces]
    ob = mesh(name, grid.reshape(-1, 3).tolist(), faces, materials[0], smooth=True)
    for m in materials[1:]:
        ob.data.materials.append(MAT[m])
    for f in ob.data.polygons:
        f.material_index = slots[f.index // n]
    return ob


def pose_to_world(rig, part, pts):
    p = rig.pose.bones[part]
    m = np.asarray(p.matrix @ p.bone.matrix_local.inverted())
    return pts @ m[:3, :3].T + m[:3, 3]


def wrap(rig):
    theta = np.arange(88) * 2 * math.pi / 88
    s = np.sin(theta)
    c = np.cos(theta)
    front = np.maximum(c, 0)

    # Collar circle dips at the sternum. Its outer rows run over the shoulder
    # into a continuous silk body; no body triangles are left behind the opening.
    def ring(w, depth, z, offset, fold=0):
        pleat = fold * (0.56 * np.sin(theta * 9 + 0.4) + 0.44 * np.sin(theta * 16 - 0.8))
        return np.stack(((w + pleat) * s, offset - (depth + pleat) * c, np.broadcast_to(z, s.shape)), axis=1)

    top = ring(0.066, 0.060, 1.426 - 0.109 * front**2.6, -0.028)
    top[:, 1] -= 0.051 * front**4
    shoulder = ring(0.162, 0.104, 1.381 - 0.103 * front**2.5, -0.033, 0.001)
    rings = [(top * (1 - t) + shoulder * t) for t in np.linspace(0, 1, 12)]
    slots = [3, 2, 2, 2, 1, 1, 2, 1, 0, 0, 0]
    for t in np.linspace(0, 1, 31)[1:]:
        w = np.interp(t, [0, 0.27, 0.55, 0.79, 1], [0.162, 0.166, 0.149, 0.130, 0.147])
        d = np.interp(t, [0, 0.25, 0.47, 0.79, 1], [0.104, 0.112, 0.108, 0.086, 0.094])
        z = (1.381 - 0.103 * front**2.5) * (1 - t) + 1.003 * t
        rings.append(ring(w, d, z, -0.033 + 0.01 * t, 0.002 + t * 0.003))
        slots.append(0 if t < 0.70 else (3 if t > 0.94 else 4))
    grid = pose_to_world(rig, "chest", np.asarray(rings))
    ob = fabric(
        "Wrapped ivory silk and jade sash",
        grid,
        slots,
        ["Flute ivory", "Glacier silk", "Woven celadon", "Midnight piping", "Deep jade sash"],
        inward=True,
    )
    rest_bind(ob, rig, ["chest"], np.ones((len(ob.data.vertices), 1)))
    # Broad, curved celadon front insert, tailored to the same chest.
    n = 45
    rows = 28
    vs = []
    fs = []
    for j, t in enumerate(np.linspace(0, 1, rows)):
        w = 0.070 + 0.035 * t
        z = 1.27 - 0.159 * t
        # The front panel follows the chest ellipse and tucks under both lapels.
        for i, u in enumerate(np.linspace(-1, 1, n)):
            x = 0.007 + w * u
            y = -0.037 - (0.115 - 0.015 * t) * math.sqrt(max(0.01, 1 - (x / (0.165 - 0.024 * t)) ** 2)) - 0.002
            vs.append((x, y, z + 0.006 * u - 0.005 * u * u))
            if i and j:
                k = j * n + i
                fs.append((k - n - 1, k - 1, k, k - n))
    pts = pose_to_world(rig, "chest", np.array(vs))
    ob = mesh("Celadon chest wrap", pts.tolist(), fs, "Woven celadon", smooth=True)
    ob.data.materials.append(MAT["Glacier silk"])
    ob.data.materials.append(MAT["Midnight piping"])
    for f in ob.data.polygons:
        row = f.index // (n - 1)
        f.material_index = 2 if row in (0, 5) else 1 if row < 5 else 0
    rest_bind(ob, rig, ["chest"], np.ones((len(vs), 1)))


def sleeve(rig, side, wrist, inner=False):
    p = rig.pose.bones
    shoulder = np.array(p["upperarm_" + side].head)
    elbow = np.array(p["forearm_" + side].head)
    if inner:
        controls = [elbow, elbow * 0.67 + wrist * 0.33, elbow * 0.31 + wrist * 0.69, wrist]
        widths = [0.042, 0.038, 0.030, 0.024]
        sag = 0.002
        name = "Silk wrist inset "
    else:
        inward = unit(np.array(p["chest"].tail) - shoulder)
        controls = [
            shoulder + inward * 0.065,
            shoulder,
            (shoulder * 0.56 + elbow * 0.44),
            elbow,
            elbow * 0.70 + wrist * 0.30,
            elbow * 0.37 + wrist * 0.63,
        ]
        widths = [0.048, 0.065, 0.073, 0.078, 0.068, 0.056]
        sag = 0.087
        name = "Falling outer sleeve "
    n = 72
    N = 49
    t = np.linspace(0, 1, N)
    centers = curve(controls, N)
    tangent = np.gradient(centers, axis=0)
    th = np.arange(n) * 2 * math.pi / n
    rows = []
    prior = unit(np.cross(tangent[0], np.array(FRONT)))
    for j, k in enumerate(t):
        axis = unit(tangent[j])
        across = unit(prior - axis * np.dot(axis, prior))
        prior = across
        depth = unit(np.cross(axis, across))
        ray = np.cos(th)[:, None] * across + np.sin(th)[:, None] * depth
        r = np.interp(k, np.linspace(0, 1, len(widths)), widths)
        folds = (
            (0.0017 if inner else 0.008)
            * (0.63 * np.cos(5 * th + 4 * k) + 0.31 * np.cos(9 * th - 5 * k) + 0.25 * np.sin(3 * th + 14 * k))
            * (0.24 + 0.76 * math.sin(k * math.pi * 0.72))
        )
        pts = centers[j] + ray * (r + folds)[:, None]
        pts[:, 2] -= sag * (0.18 + 0.82 * np.clip(-ray[:, 2], 0, 1)) * (math.sin(k * math.pi * 0.73) ** 1.2)
        if not inner:
            # A wide Han sleeve hangs in a fold from shoulder to raised wrist.
            # Its lower seam keeps falling under gravity even as the arm bends up.
            trail = unit(np.array([-0.75, 0.32, -0.98]))
            fall_dir = unit(trail - axis * np.dot(trail, axis))
            hem = (0.5 + 0.5 * ray @ fall_dir) ** 2.4
            belly = math.sin(math.pi * k) ** 0.95
            pts += hem[:, None] * belly * (0.20 if side == "R" else 0.155) * trail
            pts += ray * (hem * 0.011 * belly * np.sin(11 * th + 17 * k))[:, None]
        rows.append(pts)
    # Turn the cuff under so it has a visible lining and a proper hem.
    rows.extend(
        [
            centers[-1] + (rows[-1] - centers[-1]) * scale - tangent[-1] * shift
            for scale, shift in [(0.98, 0.21), (0.90, 0.39), (0.88, 0.65)]
        ]
    )
    slots = ([0] * (N - 2) + [1, 2, 1, 1]) if inner else ([0] * (N - 10) + [1, 2] + [1] * 6 + [2, 1, 2, 1])
    ob = fabric(name + side, np.asarray(rows), slots, ["Flute ivory", "Glacier silk", "Midnight piping"])
    blend = np.clip((np.concatenate([t, [1, 1, 1]]) - 0.45) / 0.34, 0, 1) if not inner else np.ones(N + 3)
    weights = np.column_stack((1 - blend, blend)).repeat(n, axis=0)
    rest_bind(ob, rig, ["upperarm_" + side, "forearm_" + side], weights)
    return ob


# Height, depth towards the fingertips, axial distance in mm and angle of the distal phalanx.
# The three stopping fingers flex over the tube. The thumb opposes from below.
PLAYING_FINGERS = (
    (-10.112, 4.0, 36.0, 14.0),
    (9.101, 1.0, 21.0, 144.0),
    (7.859, 0.0, 0.0, 153.0),
    (9.275, 1.0, -21.0, 137.0),
    (13.0, -8.0, -36.0, 92.0),
)


def stopping_pose(chain, roots):
    """Solve two links for each finger after seating the end of its last phalanx on the bore."""
    lengths = np.linalg.norm(np.diff(chain, axis=1), axis=2)
    pose = []
    for i, (base, target, finger) in enumerate(zip(roots, PLAYING_FINGERS, lengths, strict=True)):
        upper, lower, distal = finger
        tip = np.array(target[:3]) * 0.001
        angle = math.radians(target[3])
        dip = tip - distal * np.array([math.cos(angle), math.sin(angle), 0.0])
        delta = dip - base
        span = np.linalg.norm(delta)
        if not abs(upper - lower) < span < upper + lower:
            raise ValueError(f"Unreachable tone hole on finger {i}")
        along = unit(delta)
        normal = unit(np.array([along[1], -along[0], 0.0]))
        reach = (upper**2 + span**2 - lower**2) / (2 * span)
        arc = math.sqrt(upper**2 - reach**2)
        joint = base + reach * along + (-arc if i == 0 else arc) * normal
        pose.append([base, joint, dip, tip])
    return np.asarray(pose)


def musician_hand(rig, side, source, mouth, *, back_to_listener, press=None):
    """Turn a hand around the flute by a half-turn, preserving its handedness."""
    if side not in ("R", "L"):
        raise ValueError(f"Unknown playing hand {side}")
    right = side == "R"
    direction = np.array(AXIS)
    up = unit(np.array([0, 0, 1]) - direction * direction[2])
    viewer = unit(np.array(FRONT) - direction * np.dot(FRONT, direction) - up * np.dot(FRONT, up))
    grip = mouth + direction * (0.158 if right else 0.254)
    across = -direction if right else direction
    if back_to_listener:
        across, viewer = -across, -viewer
    long = unit(up * 0.82 + viewer * 0.57)
    axes = np.stack((across, long, -np.cross(across, long) if right else np.cross(across, long)))
    scale = 0.82
    chain = source[2] * scale
    wrist = grip - up * 0.001 - viewer * 0.023 - chain[2, 0] @ axes
    basis = np.stack((up, viewer, -across))
    roots = (wrist + chain[:, 0] @ axes - grip) @ basis.T
    targets = grip + stopping_pose(chain, roots) @ basis
    elbow = np.asarray(rig.pose.bones["forearm_" + side].head)
    obj, pts = pose_hand(
        "Playing hand " + side, None, source, wrist, axes, targets, "QingranHand", scale, elbow=elbow, skinned=True, press=press
    )
    # Finger pads and keratin must deform with the same joint. A separately animated
    # last link would lift the nail away from the finger bed on a high note.
    distances = []
    for finger in chain:
        a, b = finger[[0, -1]]
        delta = b - a
        along = np.clip((pts - a) @ delta / np.dot(delta, delta), 0, 1)
        distances.append(np.linalg.norm(pts - a - along[:, None] * delta, axis=1))
    chosen = np.argmin(distances, axis=0)
    amount = np.clip((pts[:, 1] - 0.072 * scale) / (0.038 * scale), 0, 1)
    weights = np.zeros((len(pts), 6))
    weights[:, 0] = 1 - amount
    weights[np.arange(len(pts)), chosen + 1] = amount
    digits = [digit + "_1_" + side for digit in DIGITS]
    # Keep the rigid fingertips and palm. Along the webbing a hard switch between
    # the two nearest finger bones would crease a continuous patch of skin.
    edges = np.empty((len(obj.data.edges), 2), np.int32)
    obj.data.edges.foreach_get("vertices", edges.ravel())
    grip_points = np.empty((len(pts), 3), np.float32)
    obj.data.vertices.foreach_get("co", grip_points.ravel())
    rest_bind(obj, rig, ["hand_" + side, *digits], webbing(weights, edges, grip_points))
    for i, name in enumerate(digits):
        plate = bpy.data.objects[f"{obj.name} nail {i}"]
        rest_bind(plate, rig, [name], np.ones((len(plate.data.vertices), 1)))
    return wrist, targets


def fit(rig):
    collection = bpy.data.collections["LiQingran full body"]
    for obj in list(collection.objects):
        if obj.get("group") == "outerRobe":
            bpy.data.objects.remove(obj, do_unlink=True)
        elif obj.get("group") == "body":
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            covered = [
                f
                for f in bm.faces
                if (p := f.calc_center_median()).z > 0.76
                and (p.z < 1.307 or (abs(p.x) > 0.056 and p.z < 1.39) or (abs(p.x) > 0.103 and p.z < 1.437))
            ]
            bmesh.ops.delete(bm, geom=covered, context="FACES")
            bm.to_mesh(obj.data)
            bm.free()
            obj.data.update()
    # The long lengths fall away from the instrument in the breeze at the bank.
    hair = bpy.data.objects["Qingran_hair"]
    a = np.array([v.co[:] for v in hair.data.vertices])
    t = np.clip((1.54 - a[:, 2]) / 0.69, 0, 1)
    wave = 0.83 + 0.23 * np.sin(28 * a[:, 0] + 11 * a[:, 1] + 2.1 * t)
    wind = unit(np.array([-0.40, 0.91, 0.04]))
    a += wind[None, :] * (0.31 * t**1.45 * wave)[:, None]
    a[:, 2] += 0.056 * t * t * (0.65 + 0.35 * np.sin(31 * a[:, 0]))
    hair.data.vertices.foreach_set("co", a.astype("f").ravel())
    hair.data.update()
    for name, rgb, rough in [
        ("Flute ivory", (0.76, 0.74, 0.78), 0.79),
        ("Glacier silk", (0.28, 0.53, 0.58), 0.68),
        ("Woven celadon", (0.15, 0.37, 0.415), 0.70),
        ("Midnight piping", (0.049, 0.105, 0.128), 0.64),
        ("Deep jade sash", (0.044, 0.132, 0.145), 0.69),
    ]:
        material(name, rgb, rough)
    ornaments = bpy.data.objects["Qingran_ornaments"]
    bm = bmesh.new()
    bm.from_mesh(ornaments.data)
    carry = {"BlackLacquer", "InnerBoreDarkWood", "BrushedSilver", "TealSilk", "Flute carrying cord"}
    bmesh.ops.delete(
        bm, geom=[f for f in bm.faces if ornaments.data.materials[f.material_index].name in carry], context="FACES"
    )
    pivot = Vector((0.030, -0.056, 1.722))
    turn = Matrix.Rotation(-0.31, 3, "Y") @ Matrix.Rotation(math.pi, 3, "Z")
    for v in {v for f in bm.faces if ornaments.data.materials[f.material_index].name.startswith("Pin •") for v in f.verts}:
        v.co = pivot + turn @ (v.co - pivot)
    bm.to_mesh(ornaments.data)
    bm.free()
    ornaments.data.update()
    for j in range(3):
        path = [
            (0.031 + 0.044 * math.cos(t), -0.038 + 0.037 * math.sin(t), 1.730 + j * 0.0028 + 0.006 * math.cos(t + 0.3))
            for t in np.linspace(0, 2 * math.pi, 65)
        ]
        ob = tube("Celadon bun ribbon", path, 0.0033, "Glacier silk", n=9)
        pts = pose_to_world(rig, "head", np.array([v.co[:] for v in ob.data.vertices]))
        ob.data.vertices.foreach_set("co", pts.astype("f").ravel())
        rest_bind(ob, rig, ["head"], np.ones((len(pts), 1)))
    source = hand_source()
    skin(source, "QingranHand")
    mouth = np.array(bpy.data.objects["FlutePerformance"].location)
    wrap(rig)
    for side in ["R", "L"]:
        wrist, _ = musician_hand(rig, side, source, mouth, back_to_listener=False)
        sleeve(rig, side, wrist)
        sleeve(rig, side, wrist, True)
