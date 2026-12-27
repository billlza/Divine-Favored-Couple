"""Two approaches to Zhang Mengchu. The wind reaches the river before
the palace apron. His second glance goes back down the way he came.
"""

from math import exp, sin

from council_cast import zhang_portrait
from garment import smooth
from geometry import Model
from jiange_house import arm_path, eyes, hand_pose, lowered
from mathutils import Vector
from movement import FPS, bind, joint
from reed_grove import bamboo
from seated_portrait import Portrait
from standing_cast import standing

END = 14.5
DECK = 11.357
ZHANG = Vector((3.621, 15.923, DECK - 0.006))
# Arrival time at the shoulder, propagation in floor coordinates, speed,
# strength. The world-space fragment pass uses the same fronts in XZ.
FRONTS = ((2.875, (1, -0.09), 4.5, 1), (9.875, (-0.23, 1), 3.25, 0.41))


def answer(t):
    upward = smooth(0.137, 1.447, t) * (1 - smooth(4.141, 5.633, t))
    guard = smooth(1.377, 2.458, t) * (1 - smooth(4.111, 6.339, t))
    strain = smooth(3.083, 3.814, t) * (1 - smooth(4.017, 4.773, t))
    reconsider = smooth(4.061, 5.533, t) * (1 - smooth(6.633, 7.984, t))
    # His eyes lead the torso on the second, more distant disturbance.
    look = smooth(7.836, 8.931, t) * (1 - 0.536 * smooth(11.971, 13.917, t))
    turn = smooth(8.537, 10.183, t) * (1 - 0.777 * smooth(11.933, 14.043, t))
    chest = (
        0.031
        - 0.041 * upward
        + 0.083 * strain
        - 0.034 * guard
        + 0.041 * reconsider
        + 0.014 * sin(t * 2.017),
        -0.059 * guard + 0.027 * turn,
        -0.192 * guard + 0.376 * turn,
    )
    head = (
        0.071
        - 0.298 * upward
        + 0.183 * reconsider
        - 0.227 * look
        + 0.013 * sin(t * 3.271),
        0.081 * guard - 0.137 * look + 0.073 * reconsider,
        -0.063 - 0.507 * upward + 0.123 * reconsider + 1.119 * look - 0.357 * turn,
    )
    return chest, head


def stay(s, t):
    if s == 1:
        brace = hand_pose(s, 0.371, -0.187, 1.004, (0.27, -0.74, -0.44))
        return arm_path(
            s,
            t,
            [(1.664, lowered(s)), (2.961, brace), (3.714, brace), (5.604, lowered(s))],
        )
    ready = hand_pose(
        s, 0.284, -0.392, 1.198, (0.04, -0.604, 0.491), (0.511, 0.343, 0.713)
    )
    stop = hand_pose(
        s, 0.243, -0.421, 1.338, (0.019, -0.191, 0.913), (0.312, -0.71, 0.281)
    )
    held = hand_pose(
        s, 0.164, -0.362, 1.187, (0.38, -0.677, 0.123), (0.821, 0.153, 0.817)
    )
    return arm_path(
        s,
        t,
        [
            (1.187, lowered(s)),
            (2.213, ready),
            (2.789, stop),
            (3.73, stop),
            (4.987, held),
            (5.666, held),
            (7.483, lowered(s)),
        ],
    )


def likeness(name, role, base, neck, h):
    head = Portrait(name, role, base, h, iris="irisGlaze")
    blinks = eyes((0.517, 3.789, 5.641, 7.794, 11.374, 13.417), END)
    zhang_portrait(
        head,
        neck,
        sorted(
            [
                *blinks,
                (1.727, -0.084),
                (2.419, -0.113),
                (3.214, -0.083),
                (8.871, -0.067),
                (10.633, 0.014),
            ]
        ),
    )


def watch():
    standing(
        "Zhang",
        ZHANG,
        -0.944,
        END,
        answer,
        stay,
        "keeperSilk",
        "oldLinen",
        "porter",
        likeness,
    )


def sway(t, x, y):
    tx = ty = 0
    for centre, axis, speed, strength in FRONTS:
        direction = Vector(axis).normalized()
        delay = direction.dot(Vector((x - ZHANG.x, y - ZHANG.y))) / speed
        age = t - centre - delay
        breeze = smooth(-1.738, -0.127, age) * (1 - smooth(0.017, 2.923, age))
        strength *= breeze * (
            0.091 + 0.017 * sin(2.37 * y + 0.63 * x) + 0.014 * sin(3.271 * age)
        )
        tail = exp(-((0.93 * (age - 1.38)) ** 2)) * 0.017 * sin(4.617 * (age - 1.417))
        tx -= direction.y * (strength + breeze * tail)
        ty += direction.x * (strength + breeze * tail)
    return tx, ty, 0


def answering_grove(rng):
    for i, (x, y) in enumerate(
        (
            (6.314, 14.817),
            (6.839, 13.49),
            (6.79, 12.719),
            (6.484, 15.745),
            (6.343, 18.41),
            (6.258, 17.23),
            (6.198, 16.974),
            (6.396, 19.417),
            (6.419, 21.138),
        )
    ):
        base = (x, y, DECK - 0.361)
        label = f"High bank | cane {i}"
        m = Model(label)
        bamboo(m, base, rng.uniform(3.86, 6.41), rng)
        keys = [
            (j / FPS, (0, 0, 0), sway(j / FPS, x, y))
            for j in range(round(END * FPS) + 1)
        ]
        bind(m.build(), joint(label + " | root", base, keys))


def verify_trace(scene):
    """Check the response in the saved animation, independent of the pose curves."""
    import numpy as np
    from action_contact import playback
    from prop_contact import moving_meshes
    from tomb_checks import arm, expect, sleeve

    open_terrace(scene)
    ms, n = moving_meshes(scene, lambda s: s.startswith("Zhang"))
    arms = [arm(ms, f"Zhang | arm {s:+}") for s in (-1, 1)]
    palm = arms[0][0]
    lift = []
    for i in range(n):
        for part in (ms["Zhang"], ms["Zhang | hem and shoes"], *arms[0], *arms[1]):
            part.step(i)
        for pair in arms:
            sleeve(ms, i, pair, "Zhang")
        expect(arms[0][0], arms[1][0], i)
        lift.append(palm.points[:, 2].mean())
    if not (
        0.474 < max(lift) - lift[0] < 0.697
        and abs(lift[0] - lift[-1]) < 0.05
        and max(lift[8 * 48 :]) < lift[0] + 0.077
        and 2 < np.argmax(lift) / 48 < 4.35
    ):
        raise ValueError(
            "Zhang must check the first gesture and withhold a second strike"
        )
    with playback(scene):
        for when, direction, _, _ in FRONTS:
            scene.frame_set(scene.frame_start + round(when * FPS))
            sight = scene.objects["Zhang | visage"].matrix_world.to_3x3() @ Vector(
                (0, -1, 0)
            )
            if sight.xy.normalized().dot(Vector(direction).normalized()) > -0.96:
                raise ValueError(f"Wrong source bearing at {when}")
        gain = []
        for i in range(9):
            reed = scene.objects[f"High bank | cane {i} | root"]
            pitch = []
            for tick in range(0, round(END * FPS) + 1, 3):
                scene.frame_set(scene.frame_start + tick)
                pitch.append(Vector(reed.rotation_euler[:2]).length)
            gain.append(max(pitch[58:]) / max(pitch[:58]))
            if pitch[0] > 0.001 or pitch[-1] > 0.001:
                raise ValueError(f"Unsettled cane {i}")
        if not 0.22 < np.mean(gain) < 0.68:
            raise ValueError("The second wind must be weaker")
    print(
        f"Zhang | {n} samples, gesture {max(lift) - lift[0]:.3f} m, second sway {np.mean(gain):.3f} of first"
    )


def open_terrace(scene):
    """The inland court extends past the last legal foot position.
    Check the central aisle and both sides under the eaves in the actual
    landscape so that moving the atlas lens cannot hide a buried hall.
    """
    from mathutils.bvhtree import BVHTree

    obj = scene.objects["Above the timberline"]
    rock = [
        f.vertices[:]
        for f in obj.data.polygons
        if obj.data.materials[f.material_index].name
        in {"ridge", "rock", "shale", "moss"}
    ]
    if not rock:
        raise ValueError("Missing shelter ledges")
    hull = BVHTree.FromPolygons(
        [obj.matrix_world @ v.co for v in obj.data.vertices], rock
    )
    for x in (-1.514, 0.394, 2.31):
        for y in (35.417, 36.96, 38.176, 39.63, 41.146, 42.337):
            for z in (DECK + 0.087, DECK + 2.153, DECK + 4.617, DECK + 5.469):
                if (
                    hull.ray_cast((x, y, z), (0, 1, 0), 0.648)[0] is not None
                    or hull.ray_cast((x, y, z), (0, 0, 1), 0.536)[0] is not None
                ):
                    raise ValueError(
                        f"Cliff enters the pavilion near {x:.2f}, {y:.2f}, {z:.2f}"
                    )
