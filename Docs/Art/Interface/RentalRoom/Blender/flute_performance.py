"""Author the illustrated flute pose on the regular walking skeleton, in metres."""

import math

import bpy
import numpy as np
from flute_bank import CAMERA_EYE, MUSICIAN_MARK
from illustration_face import positions
from mathutils import Matrix, Quaternion, Vector
from portrait_globes import globes
from wanqing_bamboo import flute_prop

DIGITS = ("thumb", "index", "middle", "ring", "pinky")
UP = Vector((0, 0, 1))
AXIS = Vector((0.833, -0.448, -0.303)).normalized()
FRONT = Vector((-0.42, -0.907, 0.055)).normalized()


def lip_shape(head):
    base = positions(head.data.shape_keys.reference_key.data)
    weight = np.asarray([v.value for v in head.data.attributes["Lip surface weight"].data])
    weight /= weight.max()
    active = weight > 0.76
    center = np.average(base[active], axis=0, weights=weight[active])
    delta = base - center
    lip = head.shape_key_add(name="Embouchure")
    shaped = base.copy()
    shaped[:, 0] -= 0.125 * weight * delta[:, 0]
    shaped[:, 1] -= 0.0021 * weight * np.exp(-((delta[:, 0] / 0.019) ** 2))
    shaped[:, 2] += 0.0009 * np.tanh(delta[:, 2] / 0.002) * weight
    lip.data.foreach_set("co", shaped.astype("f").ravel())
    # The air edge touches the front of the lower lip at the drawn corner.
    return Vector((center[0] + 0.005, float(np.min(shaped[active, 1])) - 0.0007, center[2] - 0.0005))


def frame(long, across):
    forward = long.normalized()
    right = (across - forward * across.dot(forward)).normalized()
    return Matrix((right, forward, right.cross(forward))).transposed()


class Pose:
    def __init__(self, rig):
        self.rig = rig
        self.world = {}

    def base(self, name):
        b = self.rig.data.bones[name]
        if b.parent is None:
            return b.matrix_local.copy()
        return self.matrix(b.parent.name) @ b.parent.matrix_local.inverted() @ b.matrix_local

    def matrix(self, name):
        if name not in self.world:
            self.world[name] = self.base(name)
        return self.world[name]

    def orientation(self, name, desired, at):
        ref = self.base(name)
        q = ref.to_quaternion().inverted() @ desired
        pb = self.rig.pose.bones[name]
        pb.rotation_quaternion = q
        pb.keyframe_insert(data_path="rotation_quaternion", frame=at, group=name)
        self.world[name] = ref @ q.to_matrix().to_4x4()

    def twist(self, name, axis, angle, at):
        self.orientation(name, Quaternion(axis, angle) @ self.base(name).to_quaternion(), at)

    def aim(self, name, target, at):
        base = self.base(name)
        q = base.to_quaternion()
        self.orientation(
            name, (q @ Vector((0, 1, 0))).rotation_difference((target - base.translation).normalized()) @ q, at
        )

    def two_links(self, first, second, target, pole, at):
        base = self.base(first).translation
        axis = (target - base).normalized()
        d = (target - base).length
        l1 = self.rig.data.bones[first].length
        l2 = self.rig.data.bones[second].length
        reach = max(abs(l1 - l2) + 0.0001, min(d, l1 + l2 - 0.0001))
        along = (l1 * l1 - l2 * l2 + reach * reach) / (2 * reach)
        perpendicular = pole - axis * pole.dot(axis)
        elbow = base + axis * along + perpendicular.normalized() * math.sqrt(max(0, l1 * l1 - along * along))
        self.aim(first, elbow, at)
        self.aim(second, target, at)


def hand_phrase(pose, side, mouth, at, breath):
    right = side == "R"
    center = 0.161 if right else 0.253

    def prefix(name):
        return name + "_" + side

    rig = pose.rig
    palm_axis = (UP * 0.89 + FRONT * 0.36 + AXIS * (0.16 if right else -0.12)).normalized()
    grip = mouth + AXIS * center
    hand = prefix("hand")
    hb = rig.data.bones[hand]
    middle = rig.data.bones[prefix("middle_0")]
    spread = rig.data.bones[prefix("pinky_0")].head_local - rig.data.bones[prefix("index_0")].head_local
    src = frame(middle.head_local - hb.head_local, spread)
    desired = frame(palm_axis, AXIS if right else -AXIS) @ src.inverted()
    # Aim with the real offset from wrist joint to middle MCP in this hand.
    wrist = grip - UP * 0.051 - FRONT * 0.004 - desired @ (middle.head_local - hb.head_local)
    pose.two_links(prefix("upperarm"), prefix("forearm"), wrist, Vector((-0.11 if right else 0.24, -0.17, -0.51)), at)
    pose.orientation(hand, desired.to_quaternion() @ hb.matrix_local.to_quaternion(), at)
    for i, digit in enumerate(DIGITS):
        names = [prefix(digit + "_" + str(j)) for j in range(3)]
        along = (i - 2) * (0.019 if right else -0.019)
        if i == 0:
            target = grip - AXIS * 0.019 - UP * 0.008 - FRONT * 0.008
            pole = -FRONT
        else:
            lift = 0.004 * max(0, breath) * int((i == 2 and right) or (i == 3 and not right))
            target = grip + AXIS * along + UP * (0.006 + lift) + FRONT * 0.006
            pole = UP + FRONT * 0.64
        last = rig.data.bones[names[2]].length
        direction = (-UP * 0.78 + FRONT * 0.48).normalized() if i else (UP * 0.48 + FRONT * 0.69).normalized()
        dip = target - direction * last
        pose.two_links(names[0], names[1], dip, pole, at)
        pose.aim(names[2], target, at)


def play(rig, contact):
    """Record the phrase and return the listener in the skull's rest space."""
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, 96
    for ob in [rig] + [o.data.shape_keys for o in scene.objects if o.type == "MESH" and o.data.shape_keys]:
        ob.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion()
        pb.location = (0, 0, 0)
    prop = flute_prop()
    prop.rotation_mode = "QUATERNION"
    # Local +X runs over the finger holes; the pipe itself follows local +Z.
    radial = (UP - AXIS * AXIS.dot(UP)).normalized()
    prop.rotation_quaternion = Matrix((radial, AXIS.cross(radial), AXIS)).transposed().to_quaternion()
    for at in range(1, 98, 8):
        at = min(96, at)
        phase = 2 * math.pi * (at - 1) / 95
        breath = math.sin(phase)
        pose = Pose(rig)
        pose.twist("root", UP, 0.78, at)
        pose.twist("chest", UP, 0.13, at)
        pose.twist("neck", UP, -0.35, at)
        head_rot = Quaternion(UP, -0.62) @ Quaternion((0, 1, 0), -0.13) @ Quaternion((1, 0, 0), 0.14 + 0.004 * breath)
        pose.orientation("head", head_rot @ pose.base("head").to_quaternion(), at)
        mouth = pose.matrix("head") @ rig.data.bones["head"].matrix_local.inverted() @ contact
        prop.location = mouth
        prop.keyframe_insert(data_path="location", frame=at)
        for side in ["R", "L"]:
            hand_phrase(pose, side, mouth, at, breath)
    for ob in [o for o in scene.objects if o.type == "MESH" and o.data.shape_keys]:
        keys = ob.data.shape_keys.key_blocks
        if "Embouchure" in keys:
            for at in [1, 96]:
                keys["Embouchure"].value = 1
                keys["Embouchure"].keyframe_insert(data_path="value", frame=at)
        if "Speak" in keys:
            keys["Speak"].value = 0
        if "Blink" in keys:
            for at, w in [(1, 0.30), (60, 0.31), (62, 0.98), (64, 0.92), (67, 0.31), (96, 0.30)]:
                keys["Blink"].value = w
                keys["Blink"].keyframe_insert(data_path="value", frame=at)
    scene.frame_set(1)
    # Look just past the listener at the end of a phrase. Both eyes converge on
    # this single point beside the lens. The pose and camera share stage metres.
    head_bone = rig.pose.bones["head"]
    deformation = rig.matrix_world @ head_bone.matrix @ head_bone.bone.matrix_local.inverted()
    listener = Vector(CAMERA_EYE) + Vector((0.18, -0.055, -0.065))
    return deformation.inverted() @ (listener - Vector(MUSICIAN_MARK))


def record(rig, head, contact):
    globes(head, play(rig, contact))
