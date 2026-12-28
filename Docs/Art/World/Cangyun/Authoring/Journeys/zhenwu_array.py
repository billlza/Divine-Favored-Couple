"""One continuous view of the courtyard. A visitor can stop at the
formation or walk into the second movement among the elders. Replaying
either note uses the same pose, lens and sample at the threshold.
"""

from mathutils import Vector

from garment import smooth
from inspections import examine
from movement import clip
from replay_camera import dolly, moves
from yaochi_seeds import END, FLOOR, PAUSE, STILL
from zhenwu_fight import battle
from zhenwu_ground import forecourt


def views():
    order = ((5.71, 10.713, 17.971), (6.39, 12.331, 17.817), 21.53)
    rank = ((4.91, 7.173, 18.117), (6.317, 13.91, 18.131), 47.31)
    leave = ((4.417, 8.31, 18.771), (6.717, 14.713, 18.217), 37.71)
    edge = ((3.513, 8.913, 18.13), (6.43, 11.037, 17.731), 41.117)
    hit = ((4.517, 10.47, 17.83), (6.417, 11.37, 17.817), 26.31)
    recognition = ((4.731, 10.17, 16.913), (4.17, 7.93, 16.731), 23.971)
    spent = ((4.813, 9.731, 16.63), (4.13, 8.01, 16.621), 21.11)
    # A single two-second drift, clear of sword tips, at the foot of the
    # ramp. The forecourt remains live while the player crosses the hold.
    threshold = ((5.017, 11.917, 16.817), (3.171, 14.131, 16.571), 41.13)
    elders = ((5.117, 12.31, 16.817), (3.531, 14.131, 16.571), 37.31)
    thought = ((4.931, 14.17, 16.931), (3.731, 13.21, 16.737), 19.713)
    jade = ((5.531, 14.617, 17.83), (6.173, 15.417, 17.53), 16.73)
    lip = ((5.937, 14.87, 17.83), (6.373, 15.67, 17.797), 13.71)
    all_seven = ((5.131, 11.917, 18.91), (6.471, 16.917, 18.117), 52.71)
    drain = ((5.547, 14.17, 17.43), (6.337, 15.531, 17.31), 23.31)
    last = ((5.473, 9.831, 17.131), (6.531, 17.417, 16.631), 43.91)
    from_steps = ((6.1, 22.1, 17.31), (6.21, 17.713, 16.73), 51.13)
    for name, key in (
        ("order", order),
        ("rank", rank),
        ("leave", leave),
        ("blade", edge),
        ("error", hit),
        ("recognise", recognition),
        ("spent", spent),
        ("elders", elders),
        ("lotus", thought),
        ("seed", jade),
        ("first", lip),
        ("others", all_seven),
        ("roots", drain),
        ("fade", from_steps),
    ):
        examine(name, *key)
    pose = moves(
        (0.0, (5.073, 7.31, 19.117), (6.371, 13.31, 17.831), 37.317),
        (2.17, *order),
        (3.47, (6.817, 10.71, 17.917), (6.47, 12.413, 17.817), 17.171),
        (5.417, *rank),
        (6.817, *leave),
        (7.617, (4.131, 8.73, 18.471), (7.713, 12.17, 18.731), 41.971),
        (8.53, *edge),
        (9.5, *hit),
        (10.731, (4.937, 11.371, 18.217), (8.17, 15.131, 18.371), 28.31),
        (11.73, (5.317, 10.831, 17.71), (7.317, 13.67, 17.731), 37.31),
        (13.13, *recognition),
        (14.73, *spent),
        (16.41, (4.931, 10.31, 16.417), (6.417, 8.41, 16.313), 46.311),
        (PAUSE, *threshold),
        (18.713, *elders),
        (20.13, *thought),
        (20.973, (4.171, 14.313, 16.731), (3.783, 13.17, 16.731), 17.13),
        (22.61, (4.631, 13.971, 17.031), (5.833, 15.571, 17.341), 37.31),
        (23.731, *jade),
        (24.43, (5.713, 14.517, 17.731), (6.153, 15.317, 17.61), 13.713),
        (25.27, *lip),
        (26.593, (6.041, 12.47, 18.61), (6.417, 16.73, 18.141), 54.13),
        (27.917, *all_seven),
        (29.31, *drain),
        (30.71, (6.717, 14.11, 17.113), (6.371, 15.61, 17.117), 24.317),
        (32.771, (6.731, 11.53, 16.737), (6.417, 16.931, 16.717), 37.71),
        (34.917, *last),
        (END, (4.73, 8.417, 17.913), (6.31, 16.731, 16.241), 41.31),
        turn=True,
    )

    def follow_recoil(t, scene):
        eye, target, fov = pose(t, scene)
        track = smooth(9.03, 9.5, t) * (1 - smooth(10.617, 11.671, t))
        if track > 0:
            # A fixed target at the sword tip loses the elder as soon
            # as he is thrown backwards. Track the actual chest arc.
            neck = scene.objects["Ziping | neck"].matrix_world.translation
            target = Vector(target).lerp(neck - Vector((0, 0, 0.217)), track)
            fov += (39.7 - fov) * track
        return eye, target, fov

    dolly("order", follow_recoil, span=(0.0, PAUSE))

    def follow_seed(t, scene):
        eye, target, fov = pose(t, scene)
        # Drift down to the moving seed before it reaches the lip.
        # As the lens pulls back, reveal the six hands behind her.
        track = smooth(23.07, 23.71, t) * (1.0 - smooth(25.73, 26.49, t))
        if track > 0:
            point = scene.objects["Qingzhu | swallow"].matrix_world.translation
            target = Vector(target).lerp(point, 0.83 * track)
        return eye, target, fov

    dolly("elders", follow_seed, span=(PAUSE, END))


def zhenwu_array(p, rng):
    clip(END, (6.417, 12.73, FLOOR + 1.73), 11.717, still=STILL)
    forecourt(p, rng)
    battle()
    views()
