"""Wang Shouyi paces, pauses over the daily herbs, then turns to the door."""

from math import sin

from arm_ik import free_hand
from inspections import examine
from jiange_house import hand_pose
from movement import clip
from palm_fit import blend, glove
from procession import procession
from replay_camera import dolly, moves
from scent_cast import WANG
from standing_cast import close_face
from tide_voices import END, beat, say
from watch_steps import DEPTH, Pacing, turning_hem
from week_room import FLOOR, room


def impatience(t):
    first = beat(t, -1.31, -0.17, 0.713, 1.971)
    tray = beat(t, 4.19, 5.63, 6.217, 7.13)
    glance = beat(t, 8.317, 9.917, 10.73, 11.917)
    listen = beat(t, 15.71, 17.73, 18.71, 20.413)
    breath = sin(t * 2.713)
    return (
        (0.039 + 0.091 * tray + 0.049 * listen + 0.013 * breath,
         0.023 * glance, 0.137 * first - 0.117 * glance),
        (0.053 + 0.581 * tray - 0.061 * listen + 0.019 * sin(2.913 * t),
         -0.057 * tray + 0.081 * listen, 0.63 * first - 0.219 * tray - 0.417 * glance),
    )


def hesitate(label, base, torso, times):
    walk = Pacing()
    for side in (-1, 1):
        name = f"{label} | arm {side:+}"
        poses = []
        for t in times:
            swing = side * walk.swing(t)
            low = hand_pose(side, 0.351, -0.156 + 0.117 * swing, 0.876 + 0.051 * abs(swing),
                            (-0.179 * side, -0.321 + 0.391 * swing, -1))
            if side < 0:
                reach = hand_pose(side, 0.257, -0.371, 1.257, (0.17, -0.531, 0.917))
                low = blend(low, reach, beat(t, 16.713, 18.071, 18.617, 19.97))
            poses.append(low)
        free_hand(name, base, side, poses, "teal", "gold", torso, role="porter",
                  palm=glove(name, side, role="porter"), layered=True, outward=0.846,
                  setback=0.094, tied=True, phase=0.71 * side + 0.113)


def visitor():
    face = close_face(
        END, (0.79, 2.113, 4.031, 5.231, 6.717, 8.917, 10.731, 12.717, 14.91, 16.71, 18.97),
        skin=(0.497, 0.29, 0.181), open_mouth=True,
        words=say((11, (0.731, 0.31, 0.0, 0.43, 1.0, 0.11, 0.51, 0.0)),
                  (65, (0.13, 0.73, 0.31, 0.0)), (255, (0.13, 0.417, 0.0))),
        brows=((0, -0.19), (1.73, -0.531), (3.17, -0.071), (5.71, -0.391), (6.73, 0.171),
               (9.13, -0.119), (10.37, -0.73), (11.731, 0.19), (16.31, 0.11), (18.17, 0.57), (END, -0.217)),
    )
    procession(WANG, Pacing(), lambda d: FLOOR, END, impatience, face, hesitate,
               role="porter", coat="teal", edge="gold", belt="inkSatin", drape=turning_hem)


def studies():
    wait = ((0.11, 1.931, 2.073), (-0.913, 1.651, 2.073), 23.917)
    pace = ((0.33, 0.217, 0.877), (-0.037, 1.581, 0.757), 27.731)
    tray = ((1.931, 1.87, 1.113), (1.331, 2.641, 0.617), 23.371)
    door = ((0.731, 0.437, 2.317), (0.091, 2.913, 1.93), 43.17)
    again = ((-0.43, 1.531, 1.981), (0.917, 1.591, 2.093), 21.13)
    tide = ((-1.967, 1.217, 2.191), (-0.493, 1.571, 2.073), 27.371)
    # The player may inspect the note after a reversal. Anchor the
    # portraits and the foot study to the moving hips in the initial
    # +X stance. The herbal tray and the door keep fixed cameras.
    for key, lens in (
        ("wait", wait),
        ("pace", ((-0.591, 0.591, 0.897), (-0.981, DEPTH, 0.749), 31.713)),
        ("again", ((-0.137, 1.971, 1.931), (-0.953, DEPTH, 2.073), 23.311)),
        ("tide", ((-0.091, 1.223, 2.23), (-0.953, DEPTH, 2.057), 26.731)),
    ):
        examine(key, *lens, mount=WANG + " | stride")
    for key, lens in (("tray", tray), ("door", door)):
        examine(key, *lens)
    dolly("wait", moves(
        (0, (0.271, -0.093, 2.471), (-0.913, 1.677, 2.09), 41.13),
        (0.971, *wait),
        (1.591, (0.337, 1.113, 1.977), (-0.537, 1.557, 2.077), 29.73),
        (2.747, *pace),
        (3.741, (0.913, 0.217, 0.861), (0.881, 1.59, 0.693), 27.33),
        (4.831, (2.113, 0.77, 2.163), (1.151, 1.613, 1.971), 44.71),
        (5.917, *tray),
        (6.301, (1.917, 1.871, 1.031), (1.331, 2.631, 0.593), 24.71),
        (7.417, *door),
        (8.417, *again),
        (9.417, (-1.437, 1.331, 2.171), (0.117, 1.591, 2.071), 22.171),
        (10.113, *tide),
        (11.113, (-2.171, 1.31, 1.971), (-1.083, 1.601, 2.051), 23.917),
        (12.537, (-1.031, -0.171, 1.317), (-1.053, 1.583, 1.17), 49.53),
        (13.617, (-0.437, 0.317, 1.017), (-1.053, 1.581, 0.713), 26.417),
        (14.913, (1.031, -0.413, 1.913), (-0.917, 1.557, 1.671), 37.917),
        (16.17, (1.831, 1.471, 2.113), (0.057, 1.591, 2.081), 21.71),
        (17.373, (1.171, 2.381, 2.147), (0.077, 1.587, 2.071), 23.317),
        (18.173, (0.837, 2.537, 2.037), (0.031, 1.637, 2.071), 21.371),
        (19.031, (1.013, 2.113, 1.891), (0.27, 1.913, 1.717), 27.71),
        (END, (1.073, 0.131, 2.27), (0.031, 2.41, 1.731), 49.117),
        turn=True,
    ))


def unraised_hand(p, rng):
    clip(END, (0, DEPTH, 1.737), 3.713, still=0)
    room(p, closed=True)
    visitor()
    studies()
