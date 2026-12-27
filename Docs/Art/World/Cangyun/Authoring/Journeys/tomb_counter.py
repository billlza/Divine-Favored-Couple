"""Chen leaves the cave on foot. His support foot clears the floor for
the flash step only. Solve the kicking knee from the fixed boot and hip.
"""

from math import pi, sin
from random import Random
from mathutils import Euler, Vector, Quaternion
from garment import smooth
from movement import joint, FPS
from arm_ik import elbow
from company import hand
from civilian import tube, shoe
from street_actor import samples, link, head_and_torso, HIP
from geometry import Model
from felines import rigid
from petition import END
from sword_rider import HIT, HEIGHT

NAME = "Tomb | Chen"
ORIGIN = Vector((5.214, 30.486, HEIGHT))
READY = Vector((5.847, 21.793, HEIGHT))
DISTANCE = 2.733
UP = Vector((0, 0, 1))
ARRIVE = 12.792
LAUNCH = 12.293
REACH = 0.38397


def weight(t):
    return smooth(13.224, 13.694, t) * (1 - smooth(14.413, 14.861, t))


def kick(t):
    return smooth(13.661, HIT, t) * (1 - smooth(HIT, 14.296, t))


def chamber(t):
    return smooth(13.241, 13.648, t) * (1 - smooth(14.286, 14.754, t))


def transit(t):
    u = smooth(LAUNCH, ARRIVE, t)
    # The arc around the blade is short enough to read as a flash of movement
    # and wide enough that the two men never pass through each other.
    shift = Vector((1.919 * sin(pi * u), 0, 0.248 * sin(pi * u)))
    return shift + u * (READY - ORIGIN - Vector((0, -DISTANCE, 0))), pi * u


def stance(walk):
    posture = []
    looks = []
    for i, (pos, sway) in enumerate(walk):
        t = i / FPS
        delta, yaw = transit(t)
        drive = kick(t)
        load = weight(t)
        chase = sin(yaw)
        pause = smooth(15.857, 16.291, t) * (1 - smooth(18.913, 19.411, t))
        pitch = 0.017 + 0.013 * sin(2.44 * t) - 0.311 * drive + 0.193 * chase + 0.04 * pause
        offset = Vector((0.097 * load, 0.043 * drive, -0.037 * load))
        posture.append((pos + delta + offset, Euler((pitch, sway.y + 0.107 * drive, yaw + sway.z + 0.197 * load))))
        looks.append(
            (
                -0.191 + 0.166 * drive + 0.118 * pause,
                0.021 * sin(t * 2.413),
                -0.157 + 0.157 * chase + 0.144 * load + 0.081 * sin(t * 3.67),
            )
        )
    return posture, looks


def leg(s, poses, steps):
    label = NAME + f" | leg {s:+}"
    heel = Vector((s * 0.131, 0.031, 0.102))
    hips = []
    knees = []
    ankles = []
    soles = []
    for i, ((delta, body), step) in enumerate(zip(poses, steps, strict=True)):
        t = i / FPS
        shift, angle = transit(t)
        facing = Quaternion(UP, angle)
        hip = HIP + delta + Quaternion(UP, body.z) @ Vector((s * 0.096, 0, 0))
        ankle = step + shift + facing @ heel
        roll = 0.0
        pitch = 0.0
        if s > 0:
            w = kick(t)
            raise_leg = chamber(t)
            ankle += Vector(
                (
                    -0.029 * raise_leg - 0.343 * w,
                    0.119 * raise_leg + (REACH - 0.119) * w,
                    0.628 * raise_leg + 0.544 * w,
                )
            )
            roll = 0.041 * raise_leg
            pitch = -0.347 * w + 0.841 * (raise_leg - w)
        guide = facing @ Vector((s * 0.161, -1, 0))
        if s > 0:
            guide = guide.lerp(Vector((0.107, 0.396, 1.14)), chamber(t))
        try:
            knee = elbow(hip, ankle, guide, 0.422, 0.408)
        except ValueError as error:
            raise ValueError(f"{label} cannot reach at {i}/24") from error
        hips.append(hip)
        knees.append(knee)
        ankles.append(ankle)
        soles.append((t, ankle - heel, (pitch, roll, angle + (0.381 * raise_leg if s > 0 else 0))))
    link(
        label + " | thigh",
        ORIGIN,
        None,
        hips,
        knees,
        "vinyl",
        (
            (-0.051, 0.081),
            (0.083, 0.106),
            (0.344, 0.111),
            (0.679, 0.09),
            (0.941, 0.083),
            (1.074, 0.069),
            (1.143, 0.033),
        ),
        transport=s > 0,
    )
    link(
        label + " | shin",
        ORIGIN,
        None,
        knees,
        ankles,
        "vinyl",
        (
            (-0.114, 0.047),
            (-0.026, 0.076),
            (0.091, 0.081),
            (0.29, 0.079),
            (0.596, 0.069),
            (0.881, 0.056),
            (1, 0.061),
        ),
        transport=s > 0,
    )
    boot = Model(label + " | boot")
    shoe(boot, heel, s)
    joint_foot = joint(label + " | ankle", ORIGIN + heel, soles)
    rigid(boot, ORIGIN, 0, 1, joint_foot)


def sweep(s, waist):
    name = NAME + f" | sleeve {s:+}"
    shoulder = Vector((s * 0.189, 0, 1.328))
    m = Model(name)
    bend = Vector((s * 0.254, 0.016, 1.051))
    fist = Vector((s * 0.281, -0.191, 0.906))
    tube(
        m,
        "charcoal",
        [
            (shoulder + Vector((0, 0, 0.036)), 0.071),
            (shoulder, 0.089),
            (shoulder.lerp(bend, 0.381), 0.099),
            (bend.lerp(shoulder, 0.217), 0.089),
            (bend, 0.086),
            (bend.lerp(fist, 0.214), 0.081),
            (bend.lerp(fist, 0.817), 0.061),
            (fist, 0.054),
        ],
    )
    tube(m, "vinyl", [(fist.lerp(bend, 0.17), 0.058), (fist, 0.056), (fist.lerp(bend, -0.033), 0.051)])
    hand(m, "porter", fist, (fist - bend).normalized(), UP, s, gesture="grip")
    poses = []
    for i in range(1 + round(END * FPS)):
        t = i / FPS
        arm = 0.276 * sin(6.317 * (t - 8.443)) * smooth(8.1, 8.594, t) * (1 - smooth(11.471, 11.717, t))
        arm += 0.746 * weight(t)
        # Draw the arm on the kicking side back from the rising guard.
        # Hold the counterweight through the extension and early recovery.
        counterweight = 0.197 * chamber(t) if s > 0 else 0.0
        spread = 0.063 + (0.181 if s > 0 else 0.481) * kick(t)
        poses.append((t, (0, 0, 0), (s * arm - 0.091 + counterweight, -s * spread, 0.161 * s * weight(t))))
    root = joint(name + " | pivot", ORIGIN + shoulder, poses, parent=waist)
    rigid(m, ORIGIN, 0, 1, root)


def counter():
    walk, steps = samples(NAME, ORIGIN, END, [(8.1875, 11.46, -DISTANCE, 7)])
    poses, looks = stance(walk)
    waist = head_and_torso(NAME, ORIGIN, poses, looks, Random("Chen at the gate"), "porter", "charcoal", "silver")
    for s in (-1, 1):
        leg(s, poses, steps[s])
        sweep(s, waist)
