"""Fitted hands at the head of twelve alternating chains (283)."""

from math import atan2, cos, sin, tau

from arm_ik import GRIP_WRIST, elbow
from company import attendant, hand
from geometry import Model, light
from lake_cliffs import CENTRE, UP, station
from mathutils import Quaternion, Vector
from shaft_hand import shaft_hand
from street_actor import arm_pole, radial_grip
from tailoring import sleeve


def watchman(i, rng, foot, out, direction):
    name = f"Watcher {i:02}"
    yaw = atan2(-out.x, out.y)
    rot = Quaternion(UP, yaw)
    coat = "ink" if i == 8 else rng.choice(("deepBand", "indigo", "mulberry", "moonFlax"))
    trim = "brassThread" if i % 3 else "sandFlax"
    attendant(
        name,
        foot,
        yaw,
        rng,
        height=1.69,
        role="porter",
        ranked=True,
        together=False,
        separate_arms=True,
        coat=coat,
        trim=trim,
    )

    arms = Model(name + " | braced sleeves")
    target = Vector((-0.221, -0.471, 1.162))
    # The anvil end of the last link goes straight through the fist.
    axis = rot.inverted() @ direction
    _, pose = radial_grip(target, UP.rotation_difference(axis), -1, arm_pole(-1))
    fist = shaft_hand(name + " | fist", -1, GRIP_WRIST)
    fist.points = [tuple(target + pose @ Vector(v)) for v in fist.points]
    for s in (-1, 1):
        shoulder = Vector((s * 0.179, 0, 1.325))
        wrist = target + pose @ GRIP_WRIST if s < 0 else Vector((0.28, -0.116, 0.863))
        bend = elbow(shoulder, wrist, arm_pole(s))
        sleeve(arms, arms, coat, trim, shoulder, bend, wrist, s, 0.147 + i, Vector((s, 0, 0)), tied=True)
        if s > 0:
            hand(arms, "porter", wrist, (wrist - bend).normalized(), (1, 0, 0), s, gesture="rest")
    for mesh in (arms, fist):
        obj = mesh.build()
        obj.location = foot
        obj.rotation_euler.z = yaw
    return foot + rot @ target


def locks(rng):
    for i in range(12):
        summit, out = station(i)
        # Leave the radial plane through the grip, not through the heels.
        across = out.cross(UP)
        grip = summit - 0.471 * out - 0.221 * across + 1.162 * UP
        bed = CENTRE + 0.364 * out - 2.784 * UP
        axis = (bed - grip).normalized()
        center = watchman(i, rng, summit, out, axis)
        if (center - grip).length > 0.00002:
            raise ValueError(f"Unseated grip at {i}")
        m = Model(f"Terrestrial branch {i:02} | links")
        m.put(
            "gold",
            grip,
            axis,
            ((0.019, -0.123), (0.026, -0.09), (0.0146, -0.067), (0.0146, 0.072), (0.029, 0.081), (0.031, 0.121)),
            sides=12,
        )
        a = axis.cross(UP).normalized()
        b = a.cross(axis)
        # Adjacent links interlock by more than the diameter of the wire.
        pitch = 0.265
        count = 1 + int(((bed - grip).length - 0.222) / pitch)
        for k in range(count):
            at = grip + axis * (0.247 + pitch * k)
            cross = b if k % 2 else a
            points = [at + 0.159 * axis * cos(j * tau / 12) + 0.071 * cross * sin(j * tau / 12) for j in range(12)]
            m.cable("sunLink", points, 0.0176, closed=True, sides=5)
        obj = m.build()
        obj["link_count"] = count
        light(
            f"Terrestrial branch {i:02} | reflected shine",
            grip - 0.417 * out + UP * 0.367,
            1.575,
            color=(1.091, 0.638, 0.229),
        )
