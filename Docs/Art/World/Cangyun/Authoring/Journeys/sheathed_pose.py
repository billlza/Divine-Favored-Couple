"""A hand slides back and forth along the bound grip before the pair
walks off the ledge. The sword never comes out of its scabbard.
"""

import json
from functools import lru_cache
from math import cos, floor, pi, sin

from arm_ik import elbow
from array_mark import QINGRAN, TIME
from garment import smooth
from mathutils import Quaternion, Vector
from native_performance import RIG, author, matrix
from quiet_nods import turn

# The centre and axis of the bore in the relaxed native hand, in metres.
BORE = Vector((0.4083425, 0.903018, -0.20))
AXIS = Vector((0.40574, -0.296287, 1.0)).normalized()
PIVOT = Vector((0.4131, 0.9404, -0.20139))
SHAFT = Vector((0.02966, -0.68325, 1.0)).normalized()
FINGERS = {
    "thumb": ((0.30589, -0.31879, 0.89711), 0.01865),
    "index": ((-0.36161, 0.44762, -0.81785), 0.06365),
    "middle": ((-0.35925, 0.30553, -0.88181), 0.01809),
    "ring": ((-0.36281, 0.27244, -0.89115), 0.05487),
}
CYCLES = 8
START = 5.49
STOP = 12.13


def travel(t):
    ramp = 0.371
    length = STOP - START
    part = max(0.0, min(t - START, length))
    if part < ramp:
        phase = part * part / (2.0 * ramp)
    elif part > length - ramp:
        phase = length - ramp - (length - part) ** 2 / (2.0 * ramp)
    else:
        phase = part - 0.5 * ramp
    return CYCLES * phase / (length - ramp), min(1.0, min(part, length - part) / ramp)


def slide(t):
    touch = smooth(0.31, 0.913, t) * (1.0 - smooth(4.271, 5.316, t))
    return 0.0091 * touch * sin(5.31 * (t - 0.53) + 0.287 * sin(3.821 * t))


@lru_cache(maxsize=1)
def gait():
    """Read the actual travel clip so the embroidered hem moves with the legs."""
    rig = json.loads(RIG.read_bytes())
    records = rig["bones"]
    track = next(c for c in rig["clips"] if c["name"] == "walking")
    keys = track["frames"]
    if len(keys) != 30 or track["fps"] != 30:
        raise ValueError("Recheck the landing phase and stride of the walk")
    return records, [[matrix(a) for a in frame] for frame in keys]


def legs(rest, t):
    phase, effort = travel(t)
    if effort <= 0:
        return {"offset": Vector()}
    records, keys = gait()
    stamp = 22.0 + phase * 30.0
    i = floor(stamp)
    before, after = keys[i % 30], keys[(i + 1) % 30]
    solution = {}
    stage = []
    for k, record in enumerate(records):
        name = record["name"]
        parent = record["parent"]
        relative = before[k].lerp(after[k], stamp - i)
        world = stage[parent] @ relative if parent is not None else relative
        stage.append(world)
        if name == "root":
            solution["offset"] = (world.translation - rest[name].translation) * effort
        if name.startswith(("thigh_", "calf_", "foot_", "toe_", "skirt_", "sash_")):
            q = world.to_quaternion() @ rest[name].to_quaternion().inverted()
            solution[name] = Quaternion().slerp(q, effort)
    return solution


def pose(rest, t):
    phase, weight = travel(t)
    swing = sin(2 * pi * phase) * weight
    thinking = 1.0 - smooth(4.47, 5.461, t)
    breath = 0.017 * sin(2.63 * t)
    tense = smooth(1.23, 2.3, t) * (1.0 - smooth(4.61, 5.47, t))
    chest = turn(-0.077 * tense + breath, -0.041 * thinking + 0.041 * swing, -0.026 * thinking)
    spine = turn(breath * 0.47, -0.023 * thinking + 0.014 * swing)
    poses = legs(rest, t)
    poses.update(
        {
            "spine": spine,
            "chest": chest,
            "neck": turn(-0.071 * tense + breath, 0.139 * thinking),
            "head": turn(
                -0.048 * thinking - 0.061 * tense + 0.014 * sin(t * 2.17),
                0.34 * thinking - 0.031 * weight,
                0.031 * tense,
            ),
            "shoulder_R": turn(-0.031 * thinking, -0.011 * thinking, 0.011 * tense),
            "shoulder_L": chest,
            "upperarm_L": turn(0.024 + 0.233 * swing, -0.093, 0.123 - 0.039 * weight),
            "forearm_L": turn(0.113 + 0.283 * swing + 0.114 * weight, -0.089, 0.119),
            "hand_L": turn(0.086 + 0.317 * swing, 0, 0.067),
        }
    )
    for i in range(3):
        s = t - 0.113 * i
        poses["hair_" + str(i)] = turn(
            -0.071 - 0.159 * weight - 0.039 * sin(3.12 * s),
            0,
            -0.541 + 0.082 * i - 0.057 * sin(s * 3.13) - 0.047 * swing,
        )

    # Solve the shoulder after the moving chest, keeping the wrist on the
    # sword axis at all times. A closed grip travels just under 2 cm.
    shoulder = rest["root"].translation.copy()
    parent = "root"
    for joint in ("spine", "chest", "shoulder_R", "upperarm_R"):
        v = rest[joint].translation - rest[parent].translation
        shoulder += poses[parent] @ v if parent in poses else v
        parent = joint
    palm = Quaternion(SHAFT, 0.55811) @ AXIS.rotation_difference(SHAFT)
    wrist = PIVOT + slide(t) * SHAFT + palm @ (rest["hand_R"].translation - BORE)
    upper = rest["forearm_R"].translation - rest["upperarm_R"].translation
    lower = rest["hand_R"].translation - rest["forearm_R"].translation
    bend = elbow(shoulder, wrist, Vector((0.739, -0.35, 0.831)), upper.length, lower.length)
    poses["upperarm_R"] = upper.rotation_difference(bend - shoulder)
    poses["forearm_R"] = Quaternion(wrist - bend, -0.40055) @ lower.rotation_difference(wrist - bend)
    poses["hand_R"] = palm
    for finger, (axis, angle) in FINGERS.items():
        flex = 0.0011 * cos(5.31 * t) * thinking if finger in ("index", "thumb") else 0.0
        poses[finger + "_0_R"] = palm @ Quaternion(Vector(axis), angle + flex)
    return poses


def depart():
    actor = author(QINGRAN, pi, TIME[-1], pose, name="array_edge")
    for i, t in enumerate(TIME):
        actor.location = QINGRAN - Vector((0, 1.064 * travel(t)[0], 0))
        actor.keyframe_insert("location", frame=i + 1)
    return actor
