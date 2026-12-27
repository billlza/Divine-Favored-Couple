"""The black-clad visitor at Tianquan. A flying platform, then a weapon.

The two soles ride the flat of the blade. During the leap the sword stops
independently. From the catch onward the grip and blade are evaluated in
one wrist frame, including the wind-up, full rotation and recovery.
"""

from math import sin, pi, tau, atan2
from mathutils import Vector, Quaternion

from arm_ik import carried, sleeve_pair, free_hand, GRIP_WRIST, UP, FORWARD
from company import hand, attendant
from felines import rigid
from geometry import Model
from garment import smooth
from movement import joint, bind, FPS

END = 19.75
LIFT = 13.875
LAND = 14.583333333
CATCH = 15.125
SWING = 16.271
FINISH = 17.992
ORIGIN = Vector((6.416, 19.661, 2.731))
HELD = Vector((0.337, -0.438, 1.015))
YAW = -1.14
FLAT = Quaternion((0, 1, 0), -pi / 2) @ Quaternion(UP, -pi / 2)
ZERO = Vector((0, 0, 0))
CLOSED = GRIP_WRIST - Vector((0.012, 0.004, 0))
RIDE = Vector((-0.471, HELD.y, HELD.z + 0.026 - 0.004))


def weapon():
    m = Model("Giant | sword")
    # Flush wrapping at the butt leaves room for a reverse grip.
    m.pole("ink", (0, 0, -0.093), (0, 0, 0.197), 0.01445, sides=18)
    for i in range(-4, 10):
        z = i * 0.019
        m.pole("bronze" if abs(i) >= 9 else "iron", (0, 0, z), (0, 0, z + 0.007), 0.01454, sides=18)
    m.lathe("iron", (0, 0, 0.16), [(0.024, 0), (0.039, 0.024), (0.043, 0.07)], sides=14)
    m.box("bronze", (0, 0, 0.267), (0.492, 0.059, 0.061))
    for s in (-1, 1):
        m.box("gold", (s * 0.226, 0, 0.268), (0.024, 0.064, 0.077))
        m.cushion("jade", (0, 0.037 * s, 0.269), (0.048, 0.011, 0.033), loops=7, sides=18)
    last = None
    for w, h in ((0.127, 0.289), (0.167, 0.353), (0.167, 1.649), (0.158, 1.864), (0.117, 2.037), (0.009, 2.284)):
        depth = 0.026 * min(1, w / 0.074)
        row = [
            m.point((w * x, depth * y, h))
            for x, y in (
                (1, 0),
                (0.791, 1),
                (0.381, 1),
                (0.241, 0.84),
                (-0.241, 0.84),
                (-0.381, 1),
                (-0.791, 1),
                (-1, 0),
                (-0.791, -1),
                (-0.381, -1),
                (-0.241, -0.84),
                (0.241, -0.84),
                (0.381, -1),
                (0.791, -1),
            )
        ]
        if last:
            for j in range(14):
                key = "silver" if j in (0, 1, 7, 8) else "bronze" if j in (3, 5, 10, 12) else "blade"
                m.face(key, last[j - 1], last[j], row[j], row[j - 1])
        else:
            m.face("blade", *reversed(row))
        last = row
    m.face("silver", *last)
    return m


def motion(t):
    approach = smooth(12.9, 13.852, t)
    air = min(1.0, max(0.0, (t - LIFT) / (LAND - LIFT)))
    # Drop from the flying blade, with acceleration in world metres.
    flight = air * (LAND - LIFT)
    velocity = (4.905 * (LAND - LIFT) ** 2 - RIDE.z) / (LAND - LIFT)
    height = max(0, RIDE.z + velocity * flight - 4.905 * flight * flight)
    travel = Vector((0.631, 0.094, 1.481)) * (1 - approach)
    sway = smooth(LAND, 14.922, t) * (1 - smooth(14.922, 15.381, t))
    carry = Vector((RIDE.x * (1 - air), RIDE.y * (1 - smooth(0, 0.747, air)), height)) + travel
    spin = smooth(SWING, FINISH, t)
    angle = YAW + tau * spin
    cover = Quaternion(UP, angle)
    grip = HELD.copy()
    catch = smooth(CATCH, 16.31, t)
    rest = smooth(17.881, 19.43, t)
    grip.x += 0.041 * catch - 0.067 * rest
    grip.y += 0.146 * catch - 0.099 * rest
    grip.z += 0.474 * catch - 0.373 * rest + 0.044 * sin(tau * spin)
    theta = 1.937 * catch + 0.193 * sin(pi * spin) - 0.161 * rest
    pitch = -0.087 * catch + 0.21 * sin(tau * spin) - 0.357 * rest
    orientation = Quaternion(UP, theta) @ Quaternion((0, 1, 0), pitch) @ FLAT
    # The wrist must stay on the same side of the shaft as the elbow.
    # Match the grip's radial vector to the projected forearm, maintaining
    # a fixed sword axis and the spacing of the fingers around the wrap.
    from arm_ik import elbow

    if t > CATCH:
        axis = orientation @ UP
        blade_offset = orientation @ CLOSED
        end = grip + blade_offset
        for _ in range(4):
            pivot = elbow(Vector((0.179, 0, 1.325)), end, Vector((0.717, 0.17, -1.24)))
            line = pivot - grip
            roll = atan2(blade_offset.cross(line).dot(axis), blade_offset.dot(line))
            end = grip + Quaternion(axis, roll) @ blade_offset
        orientation = Quaternion(axis, roll * smooth(CATCH, CATCH + 0.331, t)) @ orientation
    prop = grip - (carry - travel)
    prop.y -= 0.196 * smooth(LIFT, 14.193, t) * (1 - smooth(14.427, 14.853, t))
    if t < CATCH:
        close = smooth(14.84, CATCH, t)
        vacant = Vector((0.423, -0.183, 1.007))
        fingers = vacant.lerp(Vector((0.523, -0.438, 1.015)), smooth(14.251, 14.814, t))
        fingers.x -= 0.186 * close
    else:
        fingers = grip
    return carry, cover, sway, prop, fingers, orientation


def visitor(rng):
    steps = 1 + round(END * FPS)
    body, neck, weapon_path, reach, rest = [], [], [], [], []
    stumble = []
    hinge = Vector((0, 0, 1.017))
    heel = Vector((-0.107, -0.098, 0))
    stride = {s: [] for s in (-1, 1)}
    for i in range(steps):
        t = i / FPS
        carry, cover, sway, prop, fingers, orientation = motion(t)
        pitch = smooth(15.69, 16.583, t) * (1 - smooth(17.634, 18.761, t))
        angle = YAW + tau * smooth(SWING, FINISH, t)
        # Pivot over the ball of her left foot. Moving the root around
        # the centre instead makes both planted soles sweep across stone.
        anchor = Quaternion(UP, YAW) @ heel - cover @ heel
        body.append((t, cover @ carry + anchor, (0, 0, angle)))
        tilt = 0.111 * smooth(LAND, 14.803, t) * (1 - smooth(14.803, 15.087, t))
        stumble.append((t, ZERO, (0, tilt, 0)))
        # The sword's path remains independent until the hand arrives.
        balance = Quaternion((0, 1, 0), -tilt)
        neck.append(
            (
                t,
                ZERO,
                (
                    0.143 * sway + 0.04 * pitch,
                    -0.237 * sway + 0.114 * sin(t * 4.317) * pitch,
                    0.191 * sin(4 * t) * pitch,
                ),
            )
        )
        weapon_path.append((hinge + balance @ (prop - hinge), balance @ orientation))
        reach.append((hinge + balance @ (fingers - hinge), balance @ orientation))
        rest.append(
            (
                Vector((-0.314 - 0.157 * pitch, -0.099 - 0.061 * sway, 1.203 + 0.062 * pitch)),
                Quaternion((1, 0, 0), 0.717 - 0.441 * pitch),
            )
        )
        for s in (-1, 1):
            phase = (t - SWING) * 4 / (FINISH - SWING)
            lift = 0.091 * sin(phase * pi * 0.5) ** 2 if s > 0 and 0 < phase < 4 else 0
            stride[s].append((t, (0, 0, lift), (0, 0, 0)))
    base = joint("Giant | wheel", ORIGIN, body)
    waist = joint("Giant | unsteady", ORIGIN + hinge, stumble, parent=base)
    head = joint("Giant | balance", ORIGIN + UP * 1.421, neck, parent=waist)
    feet = {s: joint(f"Giant | sole {s}", ORIGIN, keys, parent=base) for s, keys in stride.items()}
    for obj in attendant(
        "Giant",
        ORIGIN,
        0,
        rng,
        role="dyer",
        coat="ink",
        trim="iron",
        separate_arms=True,
        feet=feet,
        height=1.69,
        neck=head,
        waist=waist,
        together=False,
        ranked=True,
    ):
        if not obj.parent:
            bind(obj, base)
    for label, track, m in (("shaft", weapon_path, weapon()), ("palm", reach, Model("Giant | fingers"))):
        pivot, frame = track[0]
        if label == "palm":
            hand(m, "dyer", CLOSED, FORWARD, UP, 1, gesture="brace")
        turn = carried(f"Giant | {label}", ORIGIN, track, parent=waist)
        m.points = [tuple(pivot + frame @ Vector(pt)) for pt in m.points]
        rigid(m, ORIGIN, 0, 1, turn)
    wrists = [p + q @ CLOSED for p, q in reach]
    sleeve_pair("Giant | grip", ORIGIN, 1, wrists, "ink", "silver", 1.31, parent=waist, tied=True)
    free_hand("Giant | counterweight", ORIGIN, -1, rest, "ink", "iron", waist, tied=True)


def withdraw(rng):
    from company import gaze_at
    from travellers import approach

    for i, (x, d, coat, dx, dy) in enumerate(
        (
            (5.097, 22.167, "whiteCloth", -0.633, 1.363),
            (3.878, 22.961, "deepBand", -0.061, 1.783),
            (7.24, 22.367, "moonFlax", 0.964, 1.528),
            (9.251, 21.631, "indigo", 1.271, 0.857),
        )
    ):
        label = f"Yinyang {i}"
        point = Vector((x, d, ORIGIN.z))
        yaw = gaze_at(x, d, ORIGIN)
        start = 15.911 + 0.085 * i
        end = start + 1.684
        root, feet, _ = approach(label, point, point + Vector((dx, dy, 0)), start, end, 4, heave=0.044, lift=0.116)
        neck = joint(
            label + " | recoil",
            point + UP * 1.433,
            [
                (0, ZERO, ZERO),
                (13.03, ZERO, ZERO),
                (13.84, ZERO, (-0.313, 0.057, 0.031)),
                (15.67, ZERO, (0.19, 0.069, -0.121)),
                (16.473, ZERO, (-0.213, 0.159, 0.144)),
                (19.75, ZERO, (0.166, -0.031, -0.124)),
            ],
            parent=root,
        )
        wrists = {}
        for sign in (-1, 1):
            hinge = point + Quaternion(UP, yaw) @ Vector((sign * 0.265, -0.077, 1.101))
            axis = Quaternion(UP, yaw) @ Vector((1, 0, 0))
            recoil = Quaternion(axis, 0.897 - 0.117 * sign).to_euler()
            wrists[sign] = joint(
                f"{label} | guard {sign}",
                hinge,
                [
                    (0, ZERO, ZERO),
                    (start - 0.16, ZERO, ZERO),
                    (start + 0.463, ZERO, recoil),
                    (end - 0.207, ZERO, recoil),
                    (end + 1.142, ZERO, ZERO),
                ],
                parent=root,
            )
        for obj in attendant(
            label,
            point,
            yaw,
            rng,
            role="porter" if i != 2 else "dyer",
            coat=coat,
            trim="ink",
            height=1.728,
            feet=feet,
            neck=neck,
            together=False,
            wrists=wrists,
            ranked=True,
        ):
            if not obj.parent:
                bind(obj, root)
