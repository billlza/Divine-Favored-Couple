"""Fit two closed eyeballs inside the skinned lid openings of the portrait."""

import bmesh
import bpy
import numpy as np
from mathutils.kdtree import KDTree

from portrait_reference import Registration, lid_rings

NAMES = ("Qingran right eye", "Qingran left eye")
PUPILS = np.array([[380.0, 346.0], [484.0, 328.0]])
RADII = (12.3, 12.0)


class EyeSeat:
    def __init__(self, view, ring, pupil, iris_radius):
        upper, lower = ring
        points = np.vstack((upper, lower))
        right, up, back = view.right, view.up, view.back
        self.frame = np.stack((right, up, back))
        projected = view.image(points)
        width = np.ptp(projected[:, 0])
        px_per_m = np.linalg.norm(view.matrix[:3, 0])
        self.iris = iris_radius / px_per_m
        plane = (pupil - view.matrix[3]) @ np.linalg.pinv(view.matrix[:3])
        r = np.linalg.norm((points - plane) @ self.frame[:2].T, axis=1)
        self.radius = max(width * 0.59 / px_per_m, r.max() * 1.035)
        front = points @ back - np.sqrt(np.maximum(0, self.radius**2 - r * r))
        self.center = plane + back * (np.quantile(front, 0.21) - plane @ back - 0.0008)
        self.neutral = back

    def wrap_lid(self, points, clearance):
        diff = points - self.center
        x, y, z = (diff @ self.frame.T).T
        radius2 = self.radius**2 - x * x - y * y
        front = np.sqrt(np.maximum(0, radius2))
        front += 0.00135 * np.maximum(0, 1 - (x * x + y * y) / (self.iris * 1.14) ** 2) ** 2
        # Only move the facial side of the aperture. Rear scalp and extremities
        # may have overlapping projected coordinates but are outside this hemisphere.
        front_half = z > self.radius * 0.25
        rise = np.maximum(0, front + clearance - z)
        use = front_half & (radius2 > 0) & (rise < 0.018)
        return points + np.where(use, rise, 0)[:, None] * self.neutral


def remember_rims(head, rings):
    tree = KDTree(len(head.data.vertices))
    for v in head.data.vertices:
        tree.insert(v.co, v.index)
    tree.balance()
    for side, (upper, lower) in enumerate(rings):
        for name, pts in [("upper", upper), ("lower", lower)]:
            ids = [tree.find(p)[1] for p in pts]
            if len(set(ids)) != len(ids):
                raise ValueError("Repeated eyelid control")
            head[f"portrait_{side}_{name}"] = ids


def open_sockets(head):
    bm = bmesh.new()
    bm.from_mesh(head.data)
    eye_faces = [f for f in bm.faces if f.material_index == 1]
    if len(eye_faces) < 100:
        raise ValueError("Expected fitted ocular caps before globe replacement")
    bmesh.ops.delete(bm, geom=eye_faces, context="FACES_ONLY")
    bm.to_mesh(head.data)
    bm.free()
    head.data.update()
    attr = head.data.attributes.get("Corneal normal")
    if attr is not None:
        head.data.attributes.remove(attr)


def fit_lids(head, seats):
    collection = head.users_collection[0]
    actors = [head] + [
        o
        for o in collection.objects
        if o.type == "MESH" and o != head and o.data.shape_keys and "Blink" in o.data.shape_keys.key_blocks
    ]
    for ob in actors:
        keys = ob.data.shape_keys.key_blocks
        for key in keys:
            points = np.empty((len(key.data), 3), "f")
            key.data.foreach_get("co", points.ravel())
            clearance = (0.00175 if key.name == "Blink" else 0.00060) + (0.00028 if ob != head else 0)
            for seat in seats:
                points = seat.wrap_lid(points, clearance)
            if ob == head and key.name == "Blink":
                for i, seat in enumerate(seats):
                    upper = np.asarray(head[f"portrait_{i}_upper"], dtype=int)
                    lower = np.asarray(head[f"portrait_{i}_lower"], dtype=int)
                    axes = seat.frame[:2]
                    a = (points[upper] - seat.center) @ axes.T
                    b = (points[lower] - seat.center) @ axes.T
                    a = a[np.argsort(a[:, 0])]
                    b = b[np.argsort(b[:, 0])]
                    for ids, overlap in [(upper, -0.00016), (lower, 0.00016)]:
                        coords = (points[ids] - seat.center) @ axes.T
                        seam = (
                            np.interp(coords[:, 0], a[:, 0], a[:, 1])
                            + np.interp(coords[:, 0], b[:, 0], b[:, 1])
                        ) * 0.5
                        points[ids] += (seam - coords[:, 1] + overlap)[:, None] * seat.frame[1]
            key.data.foreach_set("co", points.astype("f").ravel())
        key = ob.data.shape_keys.reference_key
        basis = np.empty((len(key.data), 3), "f")
        key.data.foreach_get("co", basis.ravel())
        ob.data.vertices.foreach_set("co", basis.ravel())
        ob.data.update()


def sphere(seat, look):
    right, up, neutral = seat.frame
    horizontal = right - look * np.dot(right, look)
    horizontal /= np.linalg.norm(horizontal)
    vertical = np.cross(look, horizontal)
    vertical /= np.linalg.norm(vertical)
    if np.dot(vertical, up) < 0:
        vertical = -vertical
    basis = np.stack((horizontal, vertical, look))
    # Additional rings at the corneal limbus resolve its transition into the sclera.
    poles = np.unique(
        np.r_[np.linspace(0, np.pi, 51), np.arcsin(seat.iris / seat.radius) * np.array([0.70, 0.86, 1, 1.12])]
    )
    longitude = 64
    az = np.arange(longitude) * 2 * np.pi / longitude
    vs = [seat.center + (seat.radius + 0.00135) * look]
    uv = [(0.5, 0.5)]
    faces = []
    for t, angle in enumerate(poles[1:-1]):
        radial = seat.radius * np.sin(angle)
        front = seat.radius * np.cos(angle)
        dome = 0.00135 * max(0, 1 - (radial / (seat.iris * 1.14)) ** 2) ** 2 if angle < np.pi / 2 else 0
        for i, phase in enumerate(az):
            u = radial * np.cos(phase)
            v = radial * np.sin(phase)
            vs.append(seat.center + np.array([u, v, front + dome]) @ basis)
            uv.append(
                np.clip([0.5 + 0.25 * u / seat.iris, 0.5 + 0.25 * v / seat.iris], 0.001, 0.999)
                if angle < np.pi / 2
                else [0.002, 0.50]
            )
            current = 1 + t * longitude + i
            following = 1 + t * longitude + (i + 1) % longitude
            if t:
                faces.append((current - longitude, current, following, following - longitude))
            else:
                faces.append((0, current, following))
    rear = len(vs)
    vs.append(seat.center - seat.radius * look)
    uv.append((0.002, 0.5))
    last = rear - longitude
    for i in range(longitude):
        faces.append((last + i, rear, last + (i + 1) % longitude))
    return np.asarray(vs, dtype="f"), np.asarray(uv, dtype="f"), faces


def globes(head, fixation=None):
    from portrait_eyes import eye_texture
    from pathlib import Path

    view = Registration(head)
    rings = lid_rings(head)
    material = head.data.materials[1]
    collection = head.users_collection[0]
    rig = head.parent
    if fixation is None:
        seats = [EyeSeat(view, ring, p, r) for ring, p, r in zip(rings, PUPILS, RADII)]
        remember_rims(head, rings)
        open_sockets(head)
        fit_lids(head, seats)
        from lid_margin import build as build_margins

        build_margins(head, seats)
        # Each globe and its pupil rotate as a rigid body. Only the lids blink.
        for name, seat in zip(NAMES, seats):
            mesh = bpy.data.meshes.new(name)
            obj = bpy.data.objects.new(name, mesh)
            collection.objects.link(obj)
            obj.parent = rig
            obj["group"] = "face"
            obj["eye_center"] = seat.center.tolist()
            obj["eye_radius"] = seat.radius
            obj["iris_radius"] = seat.iris
    else:
        seats = []
        for name, ring, p, r in zip(NAMES, rings, PUPILS, RADII):
            obj = collection.objects[name]
            seat = EyeSeat(view, ring, p, r)
            seat.center = np.array(obj["eye_center"])
            seat.radius = obj["eye_radius"]
            seat.iris = obj["iris_radius"]
            seats.append(seat)
    contours = []
    for side, (name, seat, ring) in enumerate(zip(NAMES, seats, rings)):
        obj = collection.objects[name]
        mesh = obj.data
        look = seat.neutral if fixation is None else np.asarray(fixation) - seat.center
        look = look / np.linalg.norm(look)
        pos, uv, faces = sphere(seat, look)
        uv[:, 0] = (uv[:, 0] + side) * 0.5
        if fixation is None:
            mesh.from_pydata(pos, [], faces)
            mesh.update()
            mesh.materials.append(material)
            mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
            mapping = mesh.uv_layers.new(name="RuntimeUV")
            group = obj.vertex_groups.new(name="head")
            group.add(list(range(len(pos))), 1, "REPLACE")
            mod = obj.modifiers.new("Head binding", "ARMATURE")
            mod.object = rig
        else:
            mesh.vertices.foreach_set("co", pos.ravel())
            mesh.update()
            mapping = mesh.uv_layers["RuntimeUV"]
        indices = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", indices)
        mapping.data.foreach_set("uv", uv[indices].ravel())
        right = seat.frame[0] - look * np.dot(seat.frame[0], look)
        right /= np.linalg.norm(right)
        up = np.cross(look, right)
        up /= np.linalg.norm(up)
        axes = np.stack((right, up))
        contours.append(tuple((loop - seat.center) @ axes.T / seat.iris for loop in ring))
    filename = "QingranIris.png" if fixation is None else "QingranFluteIris.png"
    image = eye_texture(contours, Path(__file__).resolve().parent, filename)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    tex = next(n for n in nodes if n.type == "TEX_IMAGE")
    tex.image = image
    tex.extension = "EXTEND"
    coord = next((n for n in nodes if n.type == "UVMAP" and n.uv_map == "RuntimeUV"), None)
    if coord is None:
        coord = nodes.new("ShaderNodeUVMap")
        coord.uv_map = "RuntimeUV"
    links.new(coord.outputs["UV"], tex.inputs["Vector"])
    shader = nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.17
    shader.inputs["Specular IOR Level"].default_value = 0.41
