"""The second chapter 295. The same man as the telephone exchange."""

from inspections import examine
from mathutils import Quaternion, Vector
from movement import clip
from replay_camera import dolly, moves
from rite_marks import BASE, END, PAUSE, YAW, Z
from rite_pose import supplicant
from rite_pressure import splinters, updraft
from rite_recoil import GUARDS, recoil
from service_terrace import service_road


def reversed_rite(p, rng):
    service_road(p, rng, Z)
    clip(END, BASE, 5.33, still=PAUSE)
    supplicant()
    for i in range(len(GUARDS)):
        recoil(i)
    splinters(rng)
    updraft(rng)

    actor = Quaternion((0.0, 0.0, 1.0), YAW)

    def at(x, y, z):
        return BASE + actor @ Vector((x, y, z))

    examine("drain", (0.241, -26.61, 15.311), (1.817, -24.117, 13.877), 51.331)
    examine("seal", at(-0.617, -1.317, 1.611), at(0.0, -0.231, 1.371), 32.131)
    examine("offer", at(0.47, -1.891, 1.331), at(0.0, -0.347, 1.213), 39.391)
    examine("bow", at(-0.731, -1.137, 0.617), at(0.017, -0.513, 0.317), 34.31)
    examine("watch", (2.411, 16.117, 17.437), (4.217, 8.971, 16.513), 49.137)

    still = (at(-0.39, -1.557, 1.793), at(0.0, -0.17, 1.477), 36.17)
    dolly(
        "seal",
        moves(
            (0.0, (1.731, -2.437, 17.541), at(0.0, -0.37, 1.31), 47.131),
            (1.647, at(-0.713, -1.677, 1.813), at(0.0, -0.31, 1.33), 33.371),
            (2.217, at(-0.417, -1.031, 1.597), at(0.0, -0.321, 1.439), 33.713),
            (2.913, at(0.117, -1.13, 1.593), at(0.0, -0.337, 1.437), 32.617),
            (3.773, at(0.517, -1.991, 1.029), at(0.521, -1.239, 0.071), 51.313),
            (4.781, at(0.311, -1.471, 2.137), (5.171, -2.631, 16.037), 59.31),
            (5.73, at(-0.917, -2.337, 2.817), (6.391, 0.817, 16.931), 57.91),
            (6.837, at(-1.137, -3.391, 2.731), (5.091, 0.733, 20.137), 62.73),
            (PAUSE, *still),
            turn=True,
        ),
        span=(0.0, PAUSE),
    )
    dolly(
        "offer",
        moves(
            (0.0, *still),
            (PAUSE, *still),
            (8.947, at(-0.173, -0.913, 1.697), at(0.0, -0.13, 1.557), 24.11),
            (9.317, at(-0.151, -0.891, 1.717), at(0.0, -0.117, 1.553), 21.311),
            (10.217, at(-0.31, -1.717, 1.331), at(0.0, -0.437, 1.097), 36.73),
            (10.797, at(-0.137, -1.491, 1.279), at(-0.057, -0.47, 1.113), 27.137),
            (11.617, at(0.391, -1.577, 1.679), at(0.017, -0.437, 1.463), 34.713),
            (12.713, at(0.149, -2.73, 1.871), at(0.0, -0.371, 0.991), 43.131),
            (13.917, at(-0.917, -2.471, 1.117), at(-0.091, -0.287, 0.713), 39.831),
            (14.417, at(-1.317, -2.313, 1.073), at(0.033, -0.473, 0.813), 41.171),
            (15.713, at(-1.611, -1.117, 0.783), at(-0.037, -0.617, 0.533), 39.331),
            (16.57, at(-1.351, -0.971, 0.397), at(0.0, -0.621, 0.237), 31.71),
            (17.317, at(-1.017, -0.773, 0.277), at(0.0, -0.581, 0.171), 30.73),
            (18.413, at(-1.47, -1.891, 1.117), at(0.07, -0.53, 0.617), 39.71),
            (END, (0.713, 0.431, 17.73), at(0.117, -0.113, 1.091), 51.713),
            turn=True,
        ),
        span=(PAUSE, END),
    )
