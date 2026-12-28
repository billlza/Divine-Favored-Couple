"""Match the returning orb to one palm while the other hand draws
the panel along its runner. The actor pauses on two planted soles.
"""

from math import pi, sin

import bpy
from mathutils import Vector

from arm_ik import free_hand
from chen_portrait import MOUTH, portrait
from court_dress import lashes
from door_hand import REACH_POLE, DoorHand, bend_wrist, offset
from garment import smooth
from hand_join import fit_join
from jade_players import moment
from jiange_house import eyes, hand_pose, lowered
from meditation import FIRST_LIGHT as Z
from movement import FPS
from night_desk import UP
from palm_fit import glove, sample
from pocket import END, LAST, R, crystal, seat
from procession import ProcessionPath, procession
from quiet_room import PULL, RUN, sliding
from speaking import act
from standing_cast import close_face, standing

WALK = ProcessionPath(3.471, 106.951, 103.651, 329, 10, 10, rest=(4, 400), departure_frames=9)
SHIFT = tuple(-RUN * smooth(329, 379, i) for i in range(1 + FPS * END))


def turn(t):
    see = moment(t, 10.83, 11.73, 13.47, 14.317)
    low = moment(t, 8, 9.71, 10.73, 11.73)
    hand = moment(t, 12.97, 13.617, 16.647, 17.313)
    speak = moment(t, 18.137, 18.971, 19.37, 20.71)
    return (
        (
            0.053 + 0.041 * hand + 0.023 * low + 0.013 * sin(2 * t),
            -0.037 * hand,
            0.271 * see + 0.351 * hand + 0.081 * speak,
        ),
        (
            0.031 + 0.537 * low + 0.269 * see + 0.23 * hand + 0.057 * speak,
            0.037 * see,
            -0.291 * low + 0.873 * see + 0.73 * hand + 0.227 * speak,
        ),
    )


def answer(label, role, base, neck, height):
    head = portrait(label, base, height)
    phrases = (
        (18.17, 0.161, 0.71),
        (18.437, 0.137, 0.47),
        (18.571, 0.137, 0.27),
        (18.813, 0.137, 0.51),
        (19.071, 0.157, 0),
        (19.243, 0.131, 0.413),
        (19.47, 0.147, 0.713),
        (19.713, 0.171, 1),
    )
    brows = (
        (0, 0.091),
        (9.67, 0.093),
        (10.87, 0.47),
        (11.93, 0.091),
        (15.73, -0.137),
        (17.71, 0.137),
        (18.67, 0.391),
        (19.31, 0.17),
        (END, -0.17),
    )
    act(head, neck, END, label, phrases, brows, astonished=True, mouth=MOUTH)
    head.attach(neck, eyes((1.71, 4.31, 7.97, 9.77, 11.317, 12.917, 15.91, 17.83, 19.17), END))
    lashes(head)


def reach(chest, base, times):
    hold = hand_pose(1, 0.329, -0.113, 1.197, (0.371, -0.531, -0.371))
    release = hand_pose(1, 0.393, -0.113, 1.111, (0.341, -0.411, -0.67))
    low = lowered(1)
    keys = []
    scene = bpy.context.scene
    for i, t in enumerate(times):
        # Disengage before the next stride. Once free, the wrist follows
        # the moving actor instead of being pulled back to the doorway.
        if i == 0 or (11.75 < t and i <= 405):
            scene.frame_set(i + 1)
            # Solve in the actual moving chest frame, not a linear guess
            # about the walk. Subtract the complete world displacement once.
            move = chest.matrix_world
            inv = move.to_3x3().inverted()
            centre = PULL + Vector((0, SHIFT[i], 0))
            wrist, q = offset(i)
            # Present the palm, then withdraw along the same clear tangent
            # before the shoulder turns. Never drag a bent finger through the pull.
            present = 1 - smooth(294, 301, i)
            retreat = smooth(399, 405, i)
            target = centre + wrist + Vector((-0.097, 0.039, -0.031)) * present
            target += Vector((-0.067, 0.012, -0.091)) * retreat
            exact = (
                Vector(chest["chapter_pivot"]) - base + inv @ (target - move.translation),
                inv.to_quaternion() @ q,
            )
        keys.append(
            sample(
                [
                    (0, low),
                    (11.77, low),
                    (12.013, hold),
                    (294 / FPS, exact),
                    (405 / FPS, exact),
                    (17.243, release),
                    (17.72, low),
                ],
                t,
            )
        )
    scene.frame_set(scene["chapter_still"])
    return keys


def palms(name, base, chest, times):
    for side in (-1, 1):
        tag = f"{name} | arm {side:+}"
        if side > 0:
            grip = DoorHand(tag)
            palm = grip.palm
            controls = bend_wrist(reach(chest, base, times))
        else:
            palm = glove(tag, side, role="porter", gesture="rest")
            receive = hand_pose(-1, 0.201, -0.323, 1.101, (0.37, -1, 0.041), (0, 0, 1))
            high = hand_pose(-1, 0.171, -0.39, 1.237, (0.39, -1, 0.071), (0, 0, 1))
            walk = hand_pose(-1, 0.311, -0.281, 1.017, (0.331, -1, 0.037), (0, 0, 1))
            offer = hand_pose(-1, 0.117, -0.431, 1.173, (0.71, -1, 0.061), (0, 0, 1))
            controls = [
                sample(
                    [
                        (0, receive),
                        (9.91, receive),
                        (10.87, high),
                        (11.41, high),
                        (12.67, walk),
                        (17.47, walk),
                        (18.91, offer),
                        (20, offer),
                    ],
                    t,
                )
                for t in times
            ]
            centre = seat(palm)
        free_hand(
            tag,
            base,
            side,
            controls,
            "sectSilk",
            "silver",
            chest,
            role="porter",
            palm=palm,
            tied=True,
            layered=True,
            outward=REACH_POLE,
            setback=0.081 if side > 0 else 0.077,
            phase=0.937 + side,
        )
        if side > 0:
            hand = bpy.context.scene.objects[tag + " | palm"]
            grip.bind(hand, controls[0], times)
            fit_join(hand, controls[0][0])
            fit_join(bpy.context.scene.objects[tag + " | wrist bone"], controls[0][0])
        else:
            parent = bpy.context.scene.objects[tag + " | wrist"]
            position = base + controls[0][0] + controls[0][1] @ centre - UP * R
            crystal([position, position], parent=parent)


def wait(t):
    nod = moment(t, 18.17, 18.417, 18.63, 19.17)
    gaze = moment(t, 15.71, 16.93, 18.51, 19.531)
    return (
        (0.057 + 0.041 * nod, 0.019 * sin(t * 1.31), -0.039 * gaze),
        (0.091 + 0.171 * nod + 0.113 * gaze, 0.031 * nod, 0.079 - 0.157 * gaze),
    )


def arms(s, t):
    look = hand_pose(s, 0.163, -0.28, 1.027, (-s * 0.53, -0.17, -0.57))
    return sample([(0, lowered(s)), (15.417, lowered(s)), (18.331, look), (20, look)], t)


def return_visit():
    sliding(SHIFT)
    procession(
        LAST,
        WALK,
        lambda _: Z,
        END,
        turn,
        answer,
        palms,
        role="porter",
        coat="sectSilk",
        edge="silver",
        belt="deepBand",
    )
    face = close_face(
        END, (1.113, 3.73, 7.71, 9.817, 12.717, 15.33, 17.17, 19.013), skin=(0.721, 0.407, 0.317)
    )
    standing(
        "Dan Bai",
        (3.877, 102.317, Z - 0.00558),
        -pi + 0.281,
        END,
        wait,
        arms,
        "iceSilk",
        "deepBand",
        "dyer",
        face,
    )
