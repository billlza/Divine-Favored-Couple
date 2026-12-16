"""Fit the existing metre rig to the travel cycle. Game coordinates are Y up, forward along -Z."""

import math

import numpy as np
from lib.paths import require
from mathutils import Matrix, Vector

from .binding import SHOE_CONTACT, positions, transform
from .geometry import bend

# Same contract as LegacyLocomotion in the game. Phase 0 is the left contact.
STRIDE = 1.064
FRAMES = 30
LEFT_CONTACT = 22
SIDES = ("L", "R")


def directed(rest, start, end, origin):
    """Reorient a segment without stretching it or introducing axial twist."""
    delta = end - start
    require(abs(delta.length - origin.length) < 1.e-5, "Stretched walking segment")
    return Matrix.Translation(start) @ origin.rotation_difference(delta).to_matrix().to_4x4() @ rest.to_3x3().to_4x4()


def step(phase):
    """An anchored sole moves back by exactly the travelled distance during stance."""
    if phase <= .5:
        return STRIDE * (.25 - phase), 0., 0.
    swing = 2 * phase - 1
    sweep = swing * swing * (3 - 2 * swing)
    arc = math.sin(math.pi * swing) ** 2
    pitch = -.219 * math.sin(2 * math.pi * swing) * arc
    return STRIDE * (.5 * sweep - .25), .047 * arc, pitch


def leg(standing, sole, side, phase, sway):
    thigh, calf, foot = (name + "_" + side for name in ("thigh", "calf", "foot"))
    rest_hip, rest_knee, rest_ankle = (standing[name].translation for name in (thigh, calf, foot))
    reach, lift, pitch = step(phase)
    rotation = Matrix.Rotation(pitch, 4, "X")
    height = float(np.min((sole - np.asarray(rest_ankle)) @ np.asarray(rotation)[1, :3]))
    ankle = Vector((rest_ankle.x, SHOE_CONTACT + lift - height, rest_ankle.z - reach))
    hip = rest_hip + sway
    upper, lower = rest_knee - rest_hip, rest_ankle - rest_knee
    knee = bend(hip, ankle, Vector((0, 0, -1)), upper.length, lower.length)
    return {
        thigh: directed(standing[thigh], hip, knee, upper),
        calf: directed(standing[calf], knee, ankle, lower),
        foot: Matrix.Translation(ankle) @ rotation @ standing[foot].to_3x3().to_4x4(),
    }


def drape(standing, phase, sway):
    """The front and back clear the knees and trailing heel. The sides carry the cloth round with each step."""
    left = step(phase)[0] / (.25 * STRIDE)
    right = step((phase + .5) % 1)[0] / (.25 * STRIDE)
    spread = math.cos(2 * math.pi * phase) ** 2
    angles = (.132 * left, .132 * right, .294 + .056 * spread, -.072 - .132 * spread)
    result = {}
    for index, pitch in enumerate(angles):
        name = "skirt_" + str(index)
        original = standing[name]
        pivot = original.translation + sway
        result[name] = Matrix.Translation(pivot) @ Matrix.Rotation(pitch, 4, "X") @ original.to_3x3().to_4x4()
    return result


def retime(binding, collection):
    """Replace only the walking root, legs and four cloth channels. The idle sample remains the fitting pose."""
    data = binding.motion
    standing = {}
    idle, = (clip for clip in data["clips"] if clip["name"] == "idle")
    walk, = (clip for clip in data["clips"] if clip["name"] == "walking")
    require(len(walk["frames"]) == FRAMES and walk["fps"] == FRAMES, "Unexpected travel clock")
    for joint, sample in zip(data["bones"], idle["frames"][0], strict=True):
        parent = joint["parent"]
        parent_matrix = Matrix.Identity(4) if parent is None else standing[binding.names[parent]]
        standing[joint["name"]] = parent_matrix @ transform(sample)
    soles = {}
    for side in SIDES:
        obj = collection.objects["Tailored shoe_" + side]
        rest = positions(obj)
        floor = rest[rest[:, 2] < rest[:, 2].min() + .0001]
        require(len(floor) >= 48, f"No complete sole on {side}")
        points = floor[:, (0, 2, 1)].copy()
        points[:, 0] *= -1
        points[:, 1] = SHOE_CONTACT
        soles[side] = points

    for index, frame in enumerate(walk["frames"]):
        phase = ((index - LEFT_CONTACT) % FRAMES) / FRAMES
        angle = 2 * math.pi * phase
        sway = Vector((-.018 * math.sin(angle), -.010 - .042 * math.cos(angle)**2, 0))
        world = {"root": Matrix.Translation(sway) @ standing["root"]}
        for side, offset in zip(SIDES, (0., .5), strict=True):
            world.update(leg(standing, soles[side], side, (phase + offset) % 1, sway))
        world.update(drape(standing, phase, sway))
        for name, matrix in world.items():
            slot = binding.names.index(name)
            parent = data["bones"][slot]["parent"]
            local = world[binding.names[parent]].inverted() @ matrix if parent is not None else matrix
            pos, quat, scale = local.decompose()
            require((scale - Vector((1, 1, 1))).length < 1e-5, f"Scale in {name} at {index}")
            frame[slot] = {"translation": list(pos), "rotation": [quat.x, quat.y, quat.z, quat.w]}
