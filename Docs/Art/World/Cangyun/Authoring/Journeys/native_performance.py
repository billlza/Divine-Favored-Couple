"""Round-trip a short chapter performance on Qingran's shipped armature.

All pose channels are joint-local translations and unit quaternions.
The armature in the Blender source stays editable. Mesh, skin weights,
facial animation and shading still come from the native player in game.
"""

import hashlib
import json


import bpy
from mathutils import Matrix, Vector, Quaternion
from book import ASSETS, BASIS
from movement import FPS

FOLDER = ASSETS / "LiQingran3D"
RIG = FOLDER / "liqingran.rig.json"
Y_UP = Matrix(BASIS.tolist()).to_4x4()
METRES = 1.69 / 1.66513
NAME = "Qingran | native armature"


def matrix(row):
    x, y, z, w = row["rotation"]
    return Matrix.LocRotScale(Vector(row["translation"]), Quaternion((w, x, y, z)).normalized(), None)


def bones():
    return json.loads(RIG.read_bytes())["bones"]


def rest_pose(records):
    transforms = {}
    for bone in records:
        parent = bone["parent"]
        basis = transforms[records[parent]["name"]] if parent is not None else Matrix.Identity(4)
        transforms[bone["name"]] = basis @ matrix(bone["rest"])
    return transforms


def create_armature(origin, facing, records, rest):
    data = bpy.data.armatures.new(NAME)
    actor = bpy.data.objects.new(NAME, data)
    scene = bpy.context.scene
    scene.collection.objects.link(actor)
    bpy.context.view_layer.objects.active = actor
    actor.location = origin
    actor.rotation_euler.z = -facing
    actor.scale = (METRES,) * 3
    actor["rig_sha256"] = hashlib.sha256(RIG.read_bytes()).hexdigest()
    actor.show_in_front = True
    data.display_type = "STICK"
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        for row in records:
            name = row["name"]
            bone = data.edit_bones.new(name)
            parent = row["parent"]
            if parent is not None:
                bone.parent = data.edit_bones[records[parent]["name"]]
            # Set a finite length before installing the oriented rest matrix.
            bone.tail = (0, 0.081, 0)
            bone.matrix = Y_UP.transposed() @ rest[name]
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
    return actor


def author(origin, facing, seconds, solve, *, name, articulate=None):
    """The solver returns new bind-to-world rotations at selected joints.
    Untouched fingers, hair and cloth keep their exact parent-relative pose.
    """
    records = bones()
    rest = rest_pose(records)
    actor = create_armature(origin, facing, records, rest)
    actor["ticks"] = 1 + round(seconds * FPS)
    actor["take"] = name
    original = {q["name"]: matrix(q["rest"]) for q in records}
    prior = {}
    # A local fold is expressed about the skin crease in bind space.
    # Conjugate by the original rest transform, so the parent carries it
    # without changing the bind palette or any existing character clip.
    inverse = {key: m.inverted() for key,m in rest.items()} if articulate else {}
    for i in range(actor["ticks"]):
        poses = solve(rest, i / FPS)
        bends = articulate(i / FPS) if articulate else {}
        if set(bends) - rest.keys() or bends.keys() & (poses.keys() | {'root'}):
            raise ValueError('An articulated joint must have one driver')
        world = {}
        for row in records:
            name = row["name"]
            parent = row["parent"]
            root = world[records[parent]["name"]] if parent is not None else Matrix.Identity(4)
            base = root @ original[name]
            if name in bends:
                q, delta = bends[name]
                base = base @ inverse[name] @ Matrix.LocRotScale(delta, q, None) @ rest[name]
            if name in poses:
                aim = poses[name] @ rest[name].to_quaternion()
                base = Matrix.LocRotScale(base.translation, aim, None)
            if name == "root":
                base.translation += poses["offset"]
            world[name] = base
            if name not in poses and name not in bends and name != "root":
                continue
            bone = actor.pose.bones[name]
            delta = (root @ original[name]).inverted() @ base
            q = delta.to_quaternion()
            if name in prior and q.dot(prior[name]) < 0:
                q.negate()
            prior[name] = q
            bone.rotation_mode = "QUATERNION"
            bone.rotation_quaternion = q
            bone.keyframe_insert("rotation_quaternion", frame=i + 1)
            if name == "root" or name in bends:
                bone.location = delta.translation
                bone.keyframe_insert("location", frame=i + 1)
    return actor


def native_take(scene):
    """Extract against the shipped hierarchy after constraints and edits."""
    actor = scene.objects.get(NAME)
    if actor is None:
        return None
    records = bones()
    digest = hashlib.sha256(RIG.read_bytes()).hexdigest()
    if actor["rig_sha256"] != digest or actor.type != "ARMATURE" or actor.parent or actor.constraints:
        raise ValueError("Stale or unbound native armature")
    travels = actor["take"] == "array_edge"
    if actor.animation_data and actor.animation_data.action:
        for layer in actor.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        if travels and curve.data_path == "location":
                            continue
                        if not curve.data_path.startswith("pose.bones["):
                            raise ValueError("Only the recorded path may move the armature object")
    if len(actor.pose.bones) != len(records) or any(abs(x - METRES) > 1e-6 for x in actor.scale):
        raise ValueError("Wrong native armature or character scale")
    if abs(actor.rotation_euler.x) + abs(actor.rotation_euler.y) > 1e-6:
        raise ValueError("Only yaw at the actor mark")
    rest = rest_pose(records)
    for row in records:
        name = row["name"]
        bone = actor.data.bones[name]
        baseline = rest[name].inverted() @ Y_UP @ bone.matrix_local
        if max(abs(v - (i == j)) for i, line in enumerate(baseline) for j, v in enumerate(line)) > 1e-4:
            raise ValueError(f"Changed bind pose for {name}")
        source = row["parent"]
        if (bone.parent.name if bone.parent else None) != (records[source]["name"] if source is not None else None):
            raise ValueError(f"Reparented {name}")
    frames = []
    marks = []
    try:
        for tick in range(1, actor["ticks"] + 1):
            scene.frame_set(tick)
            marks.append(list(Y_UP.to_3x3() @ actor.location))
            frame = []
            for row in records:
                bone = actor.pose.bones[row["name"]]
                parent = bone.parent.matrix.inverted() if bone.parent else Y_UP
                mat = parent @ bone.matrix
                if any(abs(v - 1) > 1e-4 for v in mat.to_scale()) or mat.determinant() <= 0:
                    raise ValueError(f"Scale in {bone.name} at {tick}")
                q = mat.to_quaternion()
                frame.append(
                    dict(
                        translation=[round(v, 7) for v in mat.translation],
                        rotation=[round(v, 7) for v in (q.x, q.y, q.z, q.w)],
                    )
                )
            frames.append(frame)
    finally:
        scene.frame_set(scene["chapter_still"])
    return dict(
        origin=marks[0],
        **({"marks": marks} if travels else {}),
        facing=-actor.rotation_euler.z,
        rigSHA256=digest,
        clip=dict(name=actor["take"], fps=FPS, frames=frames),
    )
