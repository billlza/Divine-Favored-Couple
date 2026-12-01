"""Fitted portrait planes, a layered fringe and a sewn shoulder yoke on the shared character."""

import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from illustration_face import FaceFrame, positions
from illustration_strands import Shells, surface


def shell_tree(obj):
    return BVHTree.FromPolygons(
        [v.co for v in obj.data.vertices], [p.vertices[:] for p in obj.data.polygons]
    )


def face_planes(collection, head, frame):
    # Work in the registered portrait frame. The same map is applied to every
    # expression pose, wet rim and globe so the contact of a closed lid survives.
    for obj in collection.objects:
        if obj.type != "MESH" or not (
            obj.get("group") == "face"
            or obj.name.startswith(("Upper lash roots", "Tapered upper and lower eyelash"))
        ):
            continue
        shapes = list(obj.data.shape_keys.key_blocks) if obj.data.shape_keys else []

        def sculpt(block):
            p = frame.local(positions(block))
            x, y, z = p.T
            front = np.clip((y + 0.052) / 0.045, 0, 1)

            def weight(cx, cz, sx, sz):
                return np.exp(-(((abs(x) - cx) / sx) ** 2) - ((z - cz) / sz) ** 2) * front

            cheek = weight(0.054, -0.061, 0.027, 0.037)
            chin = weight(0, -0.102, 0.039, 0.019)
            alar = weight(0.014, -0.043, 0.008, 0.010)
            orbit = weight(0.043, 0, 0.025, 0.017)
            delta = np.column_stack(
                (
                    np.sign(x) * (0.0025 * cheek + 0.00075 * alar),
                    0.0018 * cheek
                    - 0.00140 * weight(0, -0.027, 0.011, 0.016)
                    + 0.00075 * weight(0.023, -0.065, 0.012, 0.012),
                    0.0030 * chin - 0.11 * z * orbit + 0.00080 * weight(0.041, 0.019, 0.022, 0.011),
                )
            )
            return frame.world(p + delta).astype("f")

        if shapes:
            for key in shapes:
                key.data.foreach_set("co", sculpt(key.data).ravel())
            obj.data.vertices.foreach_set("co", positions(shapes[0].data).ravel())
        else:
            obj.data.vertices.foreach_set("co", sculpt(obj.data.vertices).ravel())
        obj.data.update()


def fringe(collection, rig, head, frame):
    scalp = next(o for o in collection.objects if o.name.startswith("Scalp underlayer"))
    trees = [shell_tree(o) for o in (head, scalp, collection.objects["Portrait lock sections"])]
    positions_out = []
    faces = []
    uvs = []
    flow = []
    right, front, up = (Vector(v) for v in frame.axes)

    def forehead(x, z):
        start = frame.world(np.array([x, 0.28, z]))
        hits = [tree.ray_cast(Vector(start), -front)[0] for tree in trees]
        surface_points = [p for p in hits if p is not None]
        if not surface_points:
            raise ValueError(f"Fringe lost the head at {x}, {z}")
        return max(surface_points, key=lambda p: p.dot(front))

    for k in range(16):
        s = (k - 7.5) / 7.5
        root_x = s * 0.044 + 0.009 + 0.0018 * math.sin(k * 2.4)
        end_x = s * 0.073 - 0.006 + 0.002 * math.sin(k * 4.1)
        tip_z = 0.014 + 0.007 * (0.5 + 0.5 * math.sin(k * 2.38)) - 0.034 * abs(s) ** 4
        spine = []
        widths = []
        for j in range(32):
            t = j / 31
            x = (1 - t) * root_x + t * end_x - 0.007 * math.sin(t * math.pi) * (0.4 + s)
            root_z = 0.119 + 0.009 * math.sin(k * 1.83) - 0.012 * s * s
            z = root_z * (1 - t) + tip_z * t
            emerge = min(1.0, t / (0.49 + 0.08 * math.sin(k * 2.3)))
            emerge = emerge * emerge * (3 - 2 * emerge)
            point = (
                forehead(x, z)
                + front * (-0.008 + 0.0091 * emerge + 0.0015 * math.sin(math.pi * t))
                + up * (0.0021 * (1 - t))
            )
            spine.append(point)
            widths.append(
                (0.0019 + 0.00165 * math.sin(k * 1.71) ** 2)
                * (0.25 + 0.75 * math.sin(math.pi * min(0.99, t * 0.78 + 0.13)) ** 0.63)
                * max(0.045, min(1, (1 - t) / 0.27))
            )
        base = len(positions_out)
        sides = 12
        tangent = np.gradient(np.asarray(spine), axis=0)
        tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        for j, (pt, wd) in enumerate(zip(spine, widths)):
            normal = front
            axis = Vector(tangent[j]).cross(normal).normalized()
            outward = axis.cross(Vector(tangent[j])).normalized()
            for q in range(sides):
                a = q * math.tau / sides
                relief = wd * 0.17 * math.sin(a) * (1 + 0.10 * math.cos(3 * a + j * 0.045 + k))
                positions_out.append(tuple(pt + axis * (wd * math.cos(a)) + outward * relief))
                flow.append(tangent[j])
                if j:
                    i = base + (j - 1) * sides + q
                    nxt = base + (j - 1) * sides + (q + 1) % sides
                    faces.append((i, i + sides, nxt + sides, nxt))
                    u0 = q / sides
                    u1 = (q + 1) / sides
                    v0 = (j - 1) / 31
                    v1 = j / 31
                    uvs.extend(((u0, v0), (u0, v1), (u1, v1), (u1, v0)))
        for j, reverse in [(0, False), (31, True)]:
            ring = [base + j * sides + q for q in range(sides)]
            if reverse:
                ring.reverse()
            for i in range(1, sides - 1):
                faces.append((ring[0], ring[i], ring[i + 1]))
                uvs.extend(((0.45, 0.45), (0.55, 0.46), (0.50, 0.54)))
    mesh = bpy.data.meshes.new("Layered tapered locks")
    mesh.from_pydata(positions_out, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Combed fringe over the brow", mesh)
    collection.objects.link(obj)
    obj.parent = rig
    obj["group"] = "hair"
    mesh.materials.append(bpy.data.materials["Combed black hair"])
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.uv_layers.new(name="RuntimeUV").data.foreach_set("uv", np.asarray(uvs, "f").ravel())
    mesh.attributes.new("Strand direction", "FLOAT_VECTOR", "POINT").data.foreach_set(
        "vector", np.asarray(flow, "f").ravel()
    )
    obj.vertex_groups.new(name="head").add(list(range(len(positions_out))), 1, "REPLACE")
    obj.modifiers.new("Portrait rig", "ARMATURE").object = rig


def shoulder_yokes(collection, rig):
    body = collection.objects["LiQingran_ContinuousBody"]
    robe = collection.objects["Qingran_outerRobe"]
    body_tree = shell_tree(body)
    cloth_tree = shell_tree(robe)
    silk = surface("Double-faced ivory shoulder silk", (0.75, 0.745, 0.71), 0.77, "cloth")
    pearl = surface("Raised pearl couching", (0.61, 0.58, 0.45), 0.55, "cloth")
    ribbon = surface("Celadon under-thread", (0.23, 0.37, 0.35), 0.69, "cloth")

    def bind(obj):
        obj.parent = rig
        obj["group"] = "outerRobe"
        groups = {g.name: obj.vertex_groups.new(name=g.name) for g in body.vertex_groups}
        for v in obj.data.vertices:
            hit = body_tree.find_nearest(v.co)
            poly = body.data.polygons[hit[2]]
            weights = {}
            for i in poly.vertices:
                src = body.data.vertices[i]
                inv = 1 / max(0.0005, (src.co - hit[0]).length) ** 2
                for g in src.groups:
                    n = body.vertex_groups[g.group].name
                    weights[n] = weights.get(n, 0) + g.weight * inv
            chosen = sorted(weights.items(), key=lambda p: -p[1])[:4]
            total = sum(x for _, x in chosen)
            if total <= 0:
                raise ValueError("Shoulder without a supporting bone")
            for n, wt in chosen:
                groups[n].add([v.index], wt / total, "REPLACE")
        obj.modifiers.new("Fitted shoulder skin", "ARMATURE").object = rig

    for side in (-1, 1):
        grid = []
        for i in range(25):
            t = i / 24
            row = []
            for j in range(41):
                a = -1.91 + 3.82 * j / 40
                x = 0.078 + 0.147 * t + 0.008 * math.cos(a * 1.8) * t
                center = Vector((side * x, -0.035 - 0.025 * t, 1.364 - 0.102 * t))
                ray = Vector((0, math.sin(a), math.cos(a)))
                # Cast from the air to the visible surface to bridge clipped triangles
                # across the joined bodice and sleeve cap.
                hits = [k.ray_cast(center + ray * 0.25, -ray, 0.35)[0] for k in (body_tree, cloth_tree)]
                out = [v for v in hits if v is not None]
                if not out:
                    raise ValueError((side, i, j, "unsupported shoulder"))
                p = max(out, key=lambda v: (v - center).dot(ray))
                row.append(
                    np.asarray(
                        p
                        + ray
                        * (0.004 + 0.007 * math.sin(t * math.pi) + 0.002 * math.cos(a * 6.4 + 2 * t))
                    )
                )
            grid.append(row)
        grid = np.asarray(grid)
        # Relax narrow scan spikes while retaining the curved cap and woven rim.
        for _ in range(4):
            smooth = grid.copy()
            smooth[1:-1, 1:-1] = 0.52 * grid[1:-1, 1:-1] + 0.12 * (
                grid[:-2, 1:-1] + grid[2:, 1:-1] + grid[1:-1, :-2] + grid[1:-1, 2:]
            )
            grid = smooth
        n, m = grid.shape[:2]
        verts = grid.reshape((-1, 3)).tolist()
        # A turned-under edge gives the fabric physical thickness from profile.
        bottom = grid.copy()
        bottom[:, :, 2] -= 0.0032
        verts += bottom.reshape((-1, 3)).tolist()
        faces = []
        for i in range(n - 1):
            for j in range(m - 1):
                q = i * m + j
                f = (q, q + m, q + m + 1, q + 1)
                if side < 0:
                    f = f[::-1]
                faces.extend((f, tuple(x + n * m for x in reversed(f))))
        rim = (
            list(range(m))
            + [i * m + m - 1 for i in range(1, n)]
            + list(range(n * m - 2, (n - 1) * m - 1, -1))
            + [i * m for i in range(n - 2, 0, -1)]
        )
        for k, index in enumerate(rim):
            following = rim[(k + 1) % len(rim)]
            faces.append((index, following, following + n * m, index + n * m))
        mesh = bpy.data.meshes.new("Turned shoulder")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        name = "Left" if side < 0 else "Right"
        ob = bpy.data.objects.new(name + " shoulder yoke", mesh)
        collection.objects.link(ob)
        mesh.materials.append(silk)
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        bind(ob)
        stitches = Shells()
        for idx, slot in ((21, 0), (23, 1)):
            line = grid[idx].copy()
            line[:, 2] += 0.0012
            stitches.tube(line, 0.00091, 0.00070, (1, 0, 0), slot, 8)
        # Hand-laid, alternating reed-leaf motifs along the shoulder seam.
        for k in range(5, 36, 4):
            for sign in (-1, 1):
                leaf = np.array(
                    [
                        grid[20, k],
                        grid[17, k + sign],
                        grid[16, k + 2 * sign],
                        grid[19, k + sign],
                        grid[20, k] + [0, 0, 0.00025],
                    ]
                )
                leaf[:, 2] += 0.0016
                stitches.tube(leaf, 0.00065, 0.00049, (1, 0, 0), 0, 7)
        sewn = stitches.build(
            collection, rig, name + " shoulder embroidery", [pearl, ribbon], "outerRobe", bone="chest"
        )
        sewn.vertex_groups.clear()
        sewn.modifiers.clear()
        bind(sewn)


def pendant(collection, rig):
    # Outline petals follow the flat silver openwork in the two illustrations.
    src = collection.objects["Qingran_ornaments"]
    silver = bpy.data.materials["Earring_Silver"]
    jade = surface("Celadon pendant glaze", (0.090, 0.38, 0.37), 0.24, "jade", 0.21)
    soft = surface("Deep silk binding", (0.041, 0.137, 0.142), 0.68, "cloth")
    trace = Shells()
    for side in (-1, 1):
        used = {
            i
            for p in src.data.polygons
            if src.data.materials[p.material_index].name == "Earring_Turquoise"
            for i in p.vertices
        }
        tips = np.array(
            [src.data.vertices[i].co[:] for i in used if side * (src.data.vertices[i].co.x - 0.032) > 0]
        )
        if len(tips) < 20:
            raise ValueError("Missing original tassel")
        center = np.array([np.median(tips[:, 0]), tips[:, 1].min() - 0.0030, tips[:, 2].max() + 0.002])
        for angle in (0, 0.4 * math.pi, 0.8 * math.pi, 1.2 * math.pi, 1.6 * math.pi):
            t = np.linspace(0, math.tau, 24)
            x = 0.0040 * np.sin(t)
            z = 0.0053 * (1 - np.cos(t))
            curve = np.column_stack(
                [
                    center[0] + x * np.cos(angle) + z * np.sin(angle),
                    center[1] - 0.00055 * np.cos(t),
                    center[2] - x * np.sin(angle) + z * np.cos(angle),
                ]
            )
            trace.tube(curve, 0.00081, 0.00064, (0, -1, 0), 0, 8)
        for k in range(3):
            a = np.linspace(0, math.tau, 23)
            c = np.column_stack(
                (
                    center[0] + 0.0016 * np.cos(a),
                    center[1] + 0.0003 * np.sin(a),
                    center[2] - 0.003 * k + 0.0018 * np.sin(a),
                )
            )
            trace.tube(c, 0.00062, 0.00050, (0, -1, 0), 1 if k == 1 else 0, 8)
        for k in range(5):
            t = np.linspace(0, 1, 18)
            sg = (k - 2) / 2
            p = np.column_stack(
                (
                    center[0] + 0.0012 * sg + (0.0015 + 0.0018 * t) * sg * np.sin(math.pi * t),
                    center[1] + 0.0012 * np.sin(t * 4 + k),
                    center[2] - 0.008 - (0.049 + 0.0035 * math.sin(k)) * t,
                )
            )
            trace.tube(p, 0.00053 * (1 - 0.72 * t), 0.00042 * (1 - 0.72 * t), (0, -1, 0), 2, 6)
    trace.build(
        collection, rig, "Lotus filigree ear pendants", [silver, jade, soft], "ornaments", bone="head"
    )


def refine(collection, rig, *, tailored_flute_sleeves=False):
    head = collection.objects["LiQingran_FaceNeck"]
    frame = FaceFrame(head)
    face_planes(collection, head, frame)
    fringe(collection, rig, head, frame)
    if not tailored_flute_sleeves:
        shoulder_yokes(collection, rig)
    pendant(collection, rig)
