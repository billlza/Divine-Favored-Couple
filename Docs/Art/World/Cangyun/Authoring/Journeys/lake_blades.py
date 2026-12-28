"""The quick draw, a fading trace, and a separate fight above the lake."""

from math import atan2, sin

import bpy
from arm_ik import GRIP_WRIST, grip
from company import attendant
from duelist import draw, scabbard
from garment import smooth
from geometry import Model
from lake_cliffs import UP
from lake_companions import END, TIMES, ZERO
from mathutils import Quaternion, Vector
from movement import bind, joint
from shaft_hand import shaft_hand
from siege import hand_sword
from standing_cast import close_face

DUAN = Vector((-6.661, 17.237, 10.47))
YAW = -0.687
LEAVE = 13.25


def right_handed(sample):
    """The actor faces -Y. Reflect the existing two-handed draw so the
    blade sits on anatomical right. Re-seat each heel of the hand by
    rolling about the unaltered common centreline of the bore.
    """
    p, q = sample
    roll = atan2(GRIP_WRIST.y, -GRIP_WRIST.x) - atan2(GRIP_WRIST.y, GRIP_WRIST.x)
    mirrored = Quaternion((q.w, q.x, -q.y, -q.z))
    return Vector((-p.x, p.y, p.z)), mirrored @ Quaternion(UP, roll)


def flight(t):
    strike = smooth(LEAVE, 14.087, t)
    carry = smooth(13.847, 15.293, t)
    return (17.417 * strike + 5.714 * carry, -4.893 * strike - 3.731 * carry, 7.819 * strike - 2.781 * carry)


def duan(rng):
    root = joint(
        "Duan Feng | launch",
        DUAN,
        [
            (
                t,
                flight(t),
                (
                    0.157 * smooth(LEAVE, 13.46, t) - 0.171 * smooth(13.413, 14.023, t),
                    -0.107 * smooth(LEAVE, 13.422, t),
                    YAW + 1.86 * smooth(LEAVE, 13.738, t),
                ),
            )
            for t in TIMES
        ],
    )
    neck = joint(
        "Duan Feng | listens",
        DUAN + 1.447 * UP,
        [
            (
                t,
                ZERO,
                (
                    0.021 * sin(t * 1.97) + 0.163 * smooth(11.1, 11.93, t) - 0.376 * smooth(12.196, 13.129, t),
                    0,
                    0.537 * smooth(11.91, 12.816, t),
                ),
            )
            for t in TIMES
        ],
        parent=root,
    )
    body = attendant(
        "Duan Feng",
        DUAN,
        0,
        rng,
        role="porter",
        coat="sectSilk",
        trim="silver",
        portrait=close_face(END, (1.716, 6.177, 10.715, 12.31, 17.41), skin=(0.629, 0.377, 0.28)),
        ranked=True,
        height=1.69,
        separate_arms=True,
        neck=neck,
        together=False,
    )
    for o in body:
        bind(o, root)
    blade = hand_sword("Duan Feng", ZERO, profile=(0.297, 0.571, 0.766))
    case = scabbard()
    case.name = "Duan Feng | case"
    hilt, sheath = zip(*(draw(min(7.25, max(0, (t - 11.787) * 2.517))) for t in TIMES), strict=True)
    for key, side, tool, path in (("sword", -1, blade, hilt), ("sheath", 1, case, sheath)):
        grip(
            "Duan Feng | " + key,
            DUAN,
            side,
            [right_handed(item) for item in path],
            tool,
            coat="sectSilk",
            edge="silver",
            parent=root,
            tied=True,
            palm=shaft_hand(f"Duan Feng | {key} | fingers", side, GRIP_WRIST),
        )
    trace()


def trace():
    """Capture the actual outline on the last planted frame. Keep the
    edge and trailing hair in place while the swordsman moves away.
    """
    scene = bpy.context.scene
    scene.frame_set(1 + round(LEAVE * scene.render.fps))
    origin = joint(
        "Quick draw | afterimage",
        DUAN,
        [(0, ZERO, ZERO), (LEAVE, ZERO, ZERO), (13.827, (0.713, -0.037, 0.121), ZERO)],
        appearance=(LEAVE, 13.329, 13.431, 13.847),
    )
    shape = Model("Quick draw | cast-off light")
    for obj in scene.objects:
        if obj.type != "MESH" or not obj.name.startswith("Duan Feng"):
            continue
        if obj.name.endswith((" | temple wisps", " | lashes +1", " | lashes -1")):
            continue
        base = len(shape.points)
        shape.points.extend(tuple(obj.matrix_world @ v.co) for v in obj.data.vertices)
        for face in obj.data.polygons:
            shape.face("silverline", *(base + index for index in face.vertices))
    bind(shape.build(), origin)
    scene.frame_set(scene["chapter_still"])
