"""Su's covert approach and recovery at the Sword Tomb. Hold the
foot-to-blade transform through the jolt. Only the upper body overbalances.
"""

from math import sin, pi, exp
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils import Euler
import bpy
from garment import smooth
from geometry import Model
from felines import rigid
from jiange_house import Bearing, master, hand_pose, arm_path
from palm_fit import frame, blend
from petition import END, BREAK

HEIGHT = 5.33
HIT = 14.0
RIDER = "Rider"
START = Vector((5.217, 15.781, HEIGHT + 0.491))
MEET = 22.473


def speed(t):
    return smooth(BREAK + 0.073, 12.927, t)


def startle(t):
    u = speed(t)
    fear = smooth(HIT - 0.008, HIT + 0.31, t) * (1 - smooth(HIT + 0.31, HIT + 1.241, t))
    recoil = max(0, t - HIT)
    pitch = sin(recoil * 8.167) * exp(-2.63 * recoil)
    lurch = smooth(HIT, HIT + 0.783, t)
    turn = smooth(14.853, 16.657, t)
    discover = smooth(15.747, 16.593, t)
    hand = smooth(16.241, 17.079, t) * (1 - smooth(18.426, 19.383, t))
    d = Vector(
        (
            0.496 * sin(2 * pi * u) - 0.306 * lurch + 0.413 * turn,
            (MEET - START.y) * u + 1.021 * lurch + 0.274 * turn - 0.16 * pitch,
            0.094 * sin(3 * pi * u) + 0.331 * pitch + 0.049 * pitch**2 - 0.091 * lurch - 0.127 * turn,
        )
    )
    scan = (
        (0.716 * sin((t - BREAK) * 3.076) - 0.107)
        * smooth(BREAK, BREAK + 0.51, t)
        * (1 - smooth(12.487, 13.617, t))
    )
    tilt = 0.031 * sin(t * 1.71) + 0.759 * fear + 0.087 * pitch - 0.074 * hand
    return Bearing(
        displacement=d,
        yaw=pi + 0.341 * sin(2 * pi * u) - 0.171 * pitch + 2.993 * turn,
        roll=(0.027 * sin(3 * pi * u) + 0.484 * pitch, 0.047 * sin(4 * pi * u) - 0.311 * pitch),
        chest=(
            0.204 + 0.094 * sin(2.173 * t) * (1 - lurch) + tilt - 0.207 * discover,
            0.061 * scan - 0.167 * fear,
            0.117 * scan + 0.33 * sin(pi * turn),
        ),
        head=(
            0.041 + 0.247 * fear + 0.013 * sin(4.62 * t) + 0.211 * discover - 0.101 * hand,
            0.079 * scan - 0.14 * hand,
            scan + 0.931 * sin(pi * turn) - 0.267 * hand + 0.131 * discover,
        ),
    )


def sword(root, *, origin=START, label="Sword tomb | carried blade"):
    m = Model(label)
    # Its bevel ends outside both footprints, including the heels.
    prev = None
    for y, w in (
        (-1.879, 0.003),
        (-1.43, 0.184),
        (-0.781, 0.263),
        (-0.41, 0.274),
        (0.361, 0.274),
        (0.631, 0.251),
        (0.773, 0.249),
    ):
        ring = [
            m.point((s * w, y, z))
            for s, z in (
                (-1, -0.023),
                (-0.714, 0.002),
                (0.714, 0.002),
                (1, -0.023),
                (0.794, -0.048),
                (0, -0.079),
                (-0.794, -0.048),
            )
        ]
        if prev:
            for i in range(7):
                j = (i + 1) % 7
                m.face("questBlade" if i == 1 else "silver", prev[i], prev[j], ring[j], ring[i])
        else:
            m.face("silver", *reversed(ring))
        prev = ring
    m.face("silver", *prev)
    for side in (-1, 1):
        m.cable(
            "silverline",
            [
                (0.184 * side, -0.613, 0.003),
                (0.167 * side, -0.761, 0.003),
                (0.093 * side, -1.374, 0.003),
                (0.011 * side, -1.763, -0.003),
            ],
            0.004,
            sides=6,
            end_radius=0.001,
        )
        for j in range(3):
            m.cable(
                "gold",
                [
                    (side * (0.051 + 0.021 * j), 0.741, 0.004),
                    (side * (0.131 + 0.027 * j), 0.561, 0.004),
                    (side * (0.159 + 0.021 * j), 0.323, 0.004),
                ],
                0.0061,
                sides=6,
                end_radius=0.0031,
            )
        m.cable(
            "bronze",
            [
                (0, 0.817, -0.036),
                (0.187 * side, 0.811, -0.033),
                (0.307 * side, 0.759, -0.031),
                (0.361 * side, 0.617, -0.031),
            ],
            0.073,
            sides=14,
            end_radius=0.021,
        )
    m.pole("ink", (0, 0.781, -0.033), (0, 1.391, -0.033), 0.063, 0.061, sides=17)
    for i in range(19):
        y = 0.89 + 0.027 * i
        m.pole("bronze" if i % 4 else "gold", (0, y, -0.033), (0, y + 0.009, -0.033), 0.066, sides=18)
    m.cushion("jade", (0, 1.421, -0.027), (0.107, 0.103, 0.087), sides=22)
    # Soles begin six millimetres above the fitted ankle origin.
    rigid(m, origin + Vector((0, 0, 0.0032)), 0, 1, root)


def scratch(palm):
    """Settle the fingertips on the actual swept locks. Follow the head
    throughout the stroke, also when Su nods and looks back at Chen."""
    pieces = ("Combed hair", "Swept locks and side hair", "visage", "crown")
    points = []
    faces = []
    for label in pieces:
        mesh = bpy.context.scene.objects[RIDER + " | " + label].data
        start = len(points)
        points.extend(v.co.copy() for v in mesh.vertices)
        faces.extend(tuple(j + start for j in p.vertices) for p in mesh.polygons)
    scalp = BVHTree.FromPolygons(points, faces)
    poses = []
    for u in range(16):
        t = u / 15
        q = frame((-0.797, -0.447, 0.314), (-0.517, 0.364, -0.719))
        fingers = [q @ Vector(v) for v in palm.points]
        ys = -0.041 + 0.023 * t
        zs = 1.587 + 0.021 * t
        edge = []
        for x, y, z in fingers:
            hit = scalp.ray_cast((0.31, ys + y, zs + z), (-1, 0, 0), 0.49)[0]
            if hit is not None:
                edge.append(hit.x - x)
        if not edge:
            raise ValueError("Fingers cannot reach the temple")
        poses.append((Vector((max(edge) + 0.00136, ys, zs)), q))
    return poses


def flight():
    guide = []

    def gestures(s, t, palm):
        rest = hand_pose(s, 0.413, -0.337, 0.973, (s * 0.217, -0.611, -0.741))
        reach = hand_pose(s, 0.376, -0.324, 1.103, (-s * 0.473, -0.917, -0.091))
        alarm = hand_pose(
            s, 0.593, -0.201, 1.284 if s > 0 else 1.241, (s * 0.631, -0.647, -0.113 if s > 0 else 0.36)
        )
        right = hand_pose(s, 0.457, -0.176, 1.317, (-s * 0.657, -0.617, 0.473))
        lift = hand_pose(s, 0.389, -0.121, 1.493, (-s * 0.751, -0.373, 0.69))
        a = arm_path(
            s,
            t,
            [
                (BREAK, rest),
                (8.713, reach),
                (10.392, rest if s < 0 else reach),
                (12.519, reach),
                (HIT, reach),
                (14.334 if s > 0 else 14.404, alarm),
                (14.771, right),
                (15.517, reach),
                (16.131, right if s > 0 else rest),
                (16.757, lift if s > 0 else rest),
                (18.677, lift if s > 0 else rest),
                (19.187, right if s > 0 else rest),
                (END, rest),
            ],
        )
        if s < 0 or not 16.52 < t < 18.917:
            return a
        if not guide:
            guide.extend(scratch(palm))
        pivot = Vector((0, -0.011, 1.447))
        movement = Euler(startle(t).head).to_quaternion()
        gesture = 7.5 + 7.5 * sin(11.413 * (t - 17))
        k = min(14, int(gesture))
        pos, q = blend(guide[k], guide[k + 1], gesture - k)
        target = (pivot + movement @ (pos - pivot), movement @ q)
        return blend(a, target, smooth(16.52, 17.163, t) * (1 - smooth(18.337, 18.917, t)))

    def turn_sleeve(side, t):
        return 0.0 if side < 0 else 1.337 * smooth(15.881, 16.861, t) * (1 - smooth(18.526, 19.479, t))

    base = master(
        START,
        END,
        startle,
        gestures,
        blinks=[7.983, 10.713, 12.191, 14.137, 15.41, 16.734, 18.361],
        grounded=False,
        label=RIDER,
        elbow_bias=1.914,
        twist=turn_sleeve,
    )
    base["chapter_appearance"] = [BREAK - 0.314, BREAK, END, END]
    sword(base)
