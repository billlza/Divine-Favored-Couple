"""Fit the dressed H figure to the *existing* 60-joint animation palette.

The sculpt is already in a relaxed pose. Invert the blended deformation of the opening idle
sample, rather than rotating each joint's share separately. This keeps the bound surface
coincident across the folds, cuff and skin even where four joints meet.
"""
import json
from dataclasses import dataclass

import bpy
import numpy as np
from character_rig import CONVERSION, bind
from lib import skinning
from lib.paths import require
from mathutils import Matrix, Quaternion

SHOE_CONTACT = .002


def transform(entry):
    x, y, z, w = entry["rotation"]
    return Matrix.Translation(entry["translation"]) @ Quaternion((w, x, y, z)).to_matrix().to_4x4()


def target_bone(name):
    """Alias only explicitly represented channels. Unsupported influences are errors."""
    if name == "hips":
        return "root"
    if name == "upper_chest":
        return "chest"
    if name.startswith("sleeve_"):
        _, side, panel, link = name.split("_")
        require(side in ("L", "R") and panel in ("front", "back") and link in "0123", f"Unknown sleeve {name}")
        return "forearm_" + side
    if name.startswith("ribbon_"):
        _, chain, link = name.split("_")
        require(chain in ("0", "1", "2") and link in ("0", "1"), f"Unknown ribbon {name}")
        return "sash_0" if chain == "0" else "sash_1"
    return name.replace("_twist_", "_")


def skirt_weights(points, names, drop):
    """Interpolate round the four old skirt panels. Both layers use the same field, not nearest quadrant."""
    x, y = points[:, 0], points[:, 1]
    amount = drop / np.maximum(1e-8, np.abs(x) + np.abs(y))
    result = np.zeros((len(points), len(names)))
    for i, component in enumerate((x, -x, -y, y)):
        result[:, names.index(f"skirt_{i}")] = amount * np.maximum(0, component)
    return result


def converted(points, influences, skeleton, names, *, hands=False):
    source = influences.dense(len(skeleton.names))
    weights = np.zeros((len(points), len(names)))
    skirt = np.zeros(len(points))
    for i in np.flatnonzero(source.any(axis=0)):
        name = skeleton.names[i]
        if name.startswith("skirt_"):
            skirt += source[:, i]
        else:
            weights[:, names.index(target_bone(name))] += source[:, i]
    if skirt.any():
        weights += skirt_weights(points, names, skirt)
    if hands:
        from .travel_hands import isolate_fingertips
        weights = isolate_fingertips(weights, names)
    require(np.allclose(weights.sum(axis=1), 1, atol=1e-7), "Bone remapping dropped influences")
    return skinning.Influences.strongest(weights)


def hair_weights(points, names, pivot):
    """Slide the curtain from head to nape, shoulder, then waist. The head lock is rigid above the jaw."""
    below = np.clip((pivot - points[:, 2]) / .19, 0, 3)
    field = np.zeros((len(points), len(names)))
    for i, name in enumerate(("head", "hair_0", "hair_1", "hair_2")):
        field[:, names.index(name)] = np.maximum(0.0, 1 - np.abs(below - i))
    return skinning.Influences.strongest(field)


def positions(obj, *, shape=None):
    """Read mesh or absolute shape-key positions in a common object-space frame."""
    points = obj.data.vertices if shape is None else obj.data.shape_keys.key_blocks[shape].data
    data = np.empty((len(points), 3), dtype=np.float32)
    points.foreach_get("co", data.ravel())
    return data.astype(np.float64)


def mesh_weights(obj):
    """Return one normalised palette row per vertex, in the mesh's group order."""
    result = np.zeros((len(obj.data.vertices), len(obj.vertex_groups)))
    for vertex in obj.data.vertices:
        for group in vertex.groups:
            result[vertex.index, group.group] = group.weight
    total = result.sum(axis=1)
    require(np.allclose(total, 1., atol=2.e-6), f"Lost a joint on {obj.name}")
    return result / total[:, None]


def solve_bind(posed, deformation):
    """Batched inverse of the LBS deformation. A singular blend must not silently move a point."""
    linear = deformation[:, :3, :3]
    rhs = posed - deformation[:, :3, 3]
    points = np.linalg.solve(linear, rhs[:, :, None])[:, :, 0]
    require(np.isfinite(points).all() and np.max(np.abs(np.einsum("nij,nj->ni", linear, points) - rhs)) < 1e-7,
            "Failed to invert the animation's blended deformation")
    return points


@dataclass(frozen=True)
class Binding:
    rig: bpy.types.Object
    names: tuple
    palette: np.ndarray
    origin: np.ndarray
    motion: dict

    @classmethod
    def create(cls, collection, source, rig_file):
        rig, _ = bind([], collection)
        names = tuple(b.name for b in rig.data.bones)
        motion = json.loads(rig_file.read_bytes())
        require(tuple(b["name"] for b in motion["bones"]) == names, "Animation joints differ from the Blender rig")
        idle, = (clip for clip in motion["clips"] if clip["name"] == "idle")
        world, palette = [], []
        for joint, sample in zip(motion["bones"], idle["frames"][0], strict=True):
            parent = joint["parent"]
            live = (Matrix.Identity(4) if parent is None else world[parent]) @ transform(sample)
            world.append(live)
            inverse_bind = Matrix(np.reshape(joint["inverseBind"], (4, 4)).T)
            actual = CONVERSION @ rig.data.bones[joint["name"]].matrix_local @ CONVERSION.inverted()
            require(np.allclose(actual @ inverse_bind, np.eye(4), atol=2e-6), f"Bind matrix differs at {joint['name']}")
            palette.append(CONVERSION.inverted() @ live @ inverse_bind @ CONVERSION)
        floor = source.rig.heads[source.rig.index("root"), 2]
        return cls(rig, names, np.asarray(palette), np.array([0, 0, SHOE_CONTACT - floor]), motion)

    def rigid(self, name, size):
        bones = np.zeros((size, 4), dtype=np.int32)
        weights = np.zeros((size, 4))
        bones[:, 0] = self.names.index(name)
        weights[:, 0] = 1
        return skinning.Influences(bones, weights)

    def attach(self, obj, group, influences):
        count = len(obj.data.vertices)
        if isinstance(influences, str):
            influences = self.rigid(influences, count)
        errors = skinning.checks({obj.name: influences}, {obj.name: count}, len(self.names))
        require(not errors, f"Bad binding for {obj.name}: {errors}")
        require(not obj.vertex_groups and not obj.modifiers and obj.parent is None, f"{obj.name} already bound")
        posed = positions(obj) + self.origin
        deformation = np.einsum("nk,nkij->nij", influences.weights, self.palette[influences.bones])
        rest = solve_bind(posed, deformation).astype(np.float32)
        obj.data.vertices.foreach_set("co", rest.ravel())
        if obj.data.shape_keys:
            for key in obj.data.shape_keys.key_blocks:
                target = np.empty_like(rest)
                key.data.foreach_get("co", target.ravel())
                changed = solve_bind(target + self.origin, deformation).astype(np.float32)
                key.data.foreach_set("co", changed.ravel())
            obj.data.vertices.foreach_set("co", rest.ravel())
        obj.data.update()
        obj["group"] = group
        obj.parent = self.rig
        for bone in np.unique(influences.bones[influences.weights > 0]):
            part = obj.vertex_groups.new(name=self.names[bone])
            vertices, slots = np.where((influences.bones == bone) & (influences.weights > 0))
            weight = influences.weights[vertices, slots]
            rigid = weight == 1.0
            if rigid.any():
                part.add(vertices[rigid].tolist(), 1, "REPLACE")
            for vertex, value in zip(vertices[~rigid], weight[~rigid]):
                part.add([int(vertex)], float(value), "REPLACE")
        modifier = obj.modifiers.new("Weighted bind", "ARMATURE")
        modifier.object = self.rig
        return obj
