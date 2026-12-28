"""Zunshang raises a second, gilded plate. Wang draws his own conclusion."""

from math import sin

from floating_relief import sky
from garment import smooth
from inspections import examine
from mathutils import Vector
from movement import clip
from orrery import inlay
from replay_camera import dolly, moves
from star_cast import holder, witness
from star_marks import END, PAUSE, PLATE
from star_site import observatory


def resonance(path):
    """Keep the reaction to the hum under five millimetres. The static
    low-motion view has no movement at all."""

    def shot(t, scene):
        eye, aim, angle = path(t, scene)
        pressure = smooth(2.617, 3.413, t) - smooth(3.513, 4.841, t)
        kick = Vector((0.0013 * sin(31 * t), 0.0011 * sin(39 * t), 0.0041 * sin(41 * t))) * pressure
        return Vector(eye) + kick, Vector(aim) + 0.31 * kick, angle

    return shot


def star_chart(p, rng):
    observatory(p, rng)
    clip(END, PLATE, 4.97, still=8.5)
    holder()
    inlay()
    witness()
    sky()

    examine("relief", (0.139, -21.411, 25.457), (-1.413, -17.61, 26.71), 63.83)
    examine("vault", (3.683, 1.413, 26.191), (4.327, 0.379, 25.668), 33.93)
    examine("taishan", (3.71, -1.871, 28.391), (4.021, 0.741, 27.31), 49.17)
    examine("palm", (2.413, 1.891, 25.593), (3.373, 2.587, 25.401), 33.33)
    examine("ridge", (6.441, 41.317, 26.47), (3.771, 31.831, 24.171), 49.17)

    exchange = ((0.971, 0.917, 25.741), (3.93, 1.39, 25.323), 42.317)
    dolly(
        "vault",
        resonance(
            moves(
                (0.0, (0.53, -1.817, 25.67), (4.491, 0.931, 25.191), 47.17),
                (1.217, (2.17, -0.113, 25.217), (4.373, 0.411, 25.331), 32.97),
                (2.33, (3.631, 0.987, 25.68), (4.327, 0.381, 25.563), 31.71),
                (3.131, (3.861, 1.091, 26.164), (4.327, 0.379, 25.645), 32.113),
                (3.93, (3.611, 1.241, 26.344), (4.327, 0.379, 25.764), 33.591),
                (5.231, (1.717, 1.11, 26.071), (4.317, 0.417, 26.291), 54.13),
                (6.437, (0.073, 0.911, 26.873), (4.329, 0.319, 26.811), 43.73),
                (7.39, (0.731, -0.537, 27.813), (4.177, 0.351, 26.871), 46.113),
                (8.531, (2.617, -1.614, 28.741), (4.211, 0.413, 27.137), 47.713),
                (9.337, (3.437, -1.117, 28.537), (3.997, 0.517, 27.137), 39.131),
                (10.317, (2.141, -0.91, 27.27), (4.41, 0.441, 26.847), 47.871),
                (11.271, (1.331, 0.247, 26.143), (4.21, 0.61, 25.831), 48.131),
                (PAUSE, *exchange),
                turn=True,
            )
        ),
        span=(0.0, PAUSE),
    )

    dolly(
        "palm",
        moves(
            (0.0, *exchange),
            (PAUSE, *exchange),
            (14.247, (2.977, 1.849, 25.811), (3.331, 2.821, 25.737), 24.113),
            (14.71, (3.383, 1.923, 25.83), (3.321, 2.781, 25.693), 20.37),
            (15.473, (3.77, 2.077, 25.543), (3.407, 2.527, 25.397), 31.413),
            (15.73, (3.717, 2.097, 25.477), (3.387, 2.581, 25.371), 29.731),
            (16.331, (3.913, 1.813, 25.621), (3.411, 2.643, 25.531), 31.317),
            (17.417, (3.21, 1.857, 25.783), (3.321, 2.791, 25.723), 26.171),
            (18.41, (2.341, 1.47, 25.613), (3.473, 2.573, 25.491), 36.77),
            (END, (0.131, 0.731, 26.197), (4.161, 1.39, 25.417), 43.871),
            turn=True,
        ),
        span=(PAUSE, END),
    )
