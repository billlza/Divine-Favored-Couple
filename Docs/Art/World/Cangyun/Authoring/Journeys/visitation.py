"""Chapters 298–299. A visit to Earth, not the later shelter assignment."""

from math import cos, sin, tau

from geometry import Model, light
from inspections import examine
from mathutils import Vector
from movement import bind, clip, joint
from replay_camera import dolly, moves
from shelter_gallery import gallery
from visiting_pair import END, PAUSE, escort


def last_light(rng):
    # Cool motes linger in the slant of the windows. No switch of
    # character, clothes, or room for the final seconds of the visit.
    centre = Vector((3.611, 14.177, 0.597))
    for i in range(3):
        m = Model(f"Last light | loose thread {i}")
        for j in range(31):
            a = rng.random() * tau
            radius = rng.uniform(0.391, 0.766)
            h = rng.uniform(0.161, 1.319)
            point = centre + Vector((radius * cos(a), radius * sin(a), h))
            s = rng.uniform(0.0009, 0.0037)
            m.cushion(
                "soul" if j % 2 else "pearlGlaze",
                point,
                (s, s, s * 1.76),
                sides=5,
                loops=3,
            )
        t = 14.18 + 0.287 * i
        carrier = joint(
            f"Last light | upward drift {i}",
            centre,
            [
                (0, (0, 0, 0), (0, 0, 0)),
                (t, (0, 0, 0), (0, 0, 0.231 * i)),
                (END, (0.119 * i, 0, 0.737 - 0.14 * i), (0, 0, 1.378 + 0.381 * i)),
            ],
            appearance=(t, t + 0.773, 16.731 + 0.093 * i, END),
        )
        bind(m.build(), carrier)
    light(
        "Last light | turn toward the windows",
        (4.701, 15.549, 2.71),
        3.087,
        color=(0.613, 0.883, 1),
        landmark=True,
    )


def lenses():
    examine("kitchen", (1.187, -12.011, 2.634), (3.627, -13.537, 1.819), 33.561)
    examine("walk", (3.346, 13.981, 2.137), (3.783, 11.479, 1.883), 38.93)
    examine("parting", (3.241, 15.789, 2.416), (4.437, 15.139, 1.917), 29.181)
    dolly(
        "walk",
        moves(
            (0, (1.091, 6.747, 2.217), (3.921, 4.137, 1.714), 36.616),
            (1.71, (2.174, 8.673, 2.161), (3.971, 5.863, 1.826), 35.37),
            (3.17, (3.047, 10.733, 2.121), (3.461, 6.927, 1.99), 25.174),
            (4.53, (3.607, 12.117, 2.084), (4.141, 9.041, 1.891), 37.718),
            (5.731, (3.717, 13.691, 1.961), (4.483, 10.706, 1.839), 33.171),
            (6.961, (3.911, 14.491, 2.151), (3.921, 11.676, 1.943), 32.753),
            (PAUSE, (3.937, 14.893, 2.171), (3.92, 11.641, 1.943), 34.27),
            turn=True,
        ),
        span=(0, PAUSE),
    )
    dolly(
        "parting",
        moves(
            (0, (3.937, 14.893, 2.171), (3.92, 11.641, 1.943), 34.27),
            (PAUSE, (3.937, 14.893, 2.171), (3.92, 11.641, 1.943), 34.27),
            (9.743, (3.739, 16.531, 2.134), (3.823, 12.769, 1.804), 36.317),
            (11.671, (3.374, 17.597, 2.124), (4.21, 14.771, 1.733), 36.747),
            (12.763, (3.797, 16.923, 2.17), (4.711, 15.39, 1.742), 35.487),
            (13.667, (3.731, 16.476, 1.93), (4.511, 15.48, 1.718), 27.487),
            (14.594, (3.817, 15.872, 2.431), (4.417, 15.418, 1.924), 32.131),
            (15.701, (3.663, 15.748, 2.214), (4.219, 14.828, 1.996), 41.214),
            (16.683, (4.021, 15.563, 2.168), (3.62, 14.147, 2.081), 26.33),
            (END, (4.177, 15.573, 2.141), (3.601, 14.152, 2.087), 21.93),
            turn=True,
        ),
        span=(PAUSE, END),
    )


def soul_visit(p, rng):
    clip(END, (3.847, 11.124, 1.731), 24, still=15.25)
    gallery(rng)
    escort()
    last_light(rng)
    lenses()
