"""A pair of Lingxi disciples on the first errand. The cases and
their shoulder ties ride on each upper body, including its counterturn.
"""

from math import sin
from random import Random

from arm_ik import free_hand
from felines import rigid
from garment import smooth
from geometry import Model
from jiange_house import hand_pose
from kitchen import greens, woven
from palm_fit import glove
from procession import ProcessionPath, procession
from provisions import pouch
from standing_cast import close_face

LEAD = ProcessionPath(3.617, -24.783, -19.493, 9, 12, 11)
SECOND = ProcessionPath(5.014, -25.649, -20.547, 17, 12, 11)


def satchel(label, base, chest, trim):
    m = Model(label + " | willow pack")
    shaft = 0.334
    woven(m, (0, shaft, 0.974), 0.172, 0.359)
    m.cushion("hemp", (0, shaft, 1.287), (0.164, 0.152, 0.041), sides=24)
    greens(m, (-0.073, shaft, 1.304), Random(label), 11)
    for j in range(2):
        pouch(
            m,
            (0.054, shaft - 0.004, 1.326 + 0.031 * j),
            flavour=3 * j,
            yaw=0.196 - 0.193 * j,
        )
    for side in (-1, 1):
        points = [
            (side * x, y, z)
            for x, y, z in (
                (0.091, 0.206, 1.312),
                (0.108, 0.112, 1.367),
                (0.123, 0.048, 1.409),
                (0.136, -0.013, 1.414),
                (0.146, -0.092, 1.358),
                (0.173, -0.116, 1.291),
                (0.191, -0.084, 1.207),
                (0.181, 0.006, 1.153),
                (0.141, 0.199, 1.093),
            )
        ]
        m.cable(trim, points, 0.013, sides=9)
        m.cable(
            "gold",
            [(x + side * 0.012, y - 0.001, z) for x, y, z in points],
            0.0023,
            sides=5,
        )
        m.rim("bronze", (side * 0.172, -0.118, 1.291), 0.024, 0.0042, sides=19)
    rigid(m, base, 0, 1, chest)


def basket_sleeves(path, coat, edge):
    def sleeves(name, base, torso, times):
        satchel(name, base, torso, edge)
        for s in (-1, 1):
            arm = f"{name} | arm {s:+}"
            palm = glove(arm, s, role="dyer")
            poses = []
            for t in times:
                beat = path.swing(t) * s
                poses.append(
                    hand_pose(
                        s,
                        0.351,
                        -0.156 + 0.131 * beat,
                        0.876 + 0.057 * abs(beat),
                        (-0.179 * s, -0.321 + 0.417 * beat, -1),
                    )
                )
            free_hand(
                arm,
                base,
                s,
                poses,
                coat,
                edge,
                torso,
                role="dyer",
                palm=palm,
                layered=True,
                outward=0.846,
                setback=0.094,
                tied=True,
                phase=0.727 * s,
            )

    return sleeves


def walkers(p, end):
    _herbalist(p, end, "Messenger", LEAD, "iceSilk", "deepBand")
    _herbalist(p, end, "Fellow", SECOND, "keeperSilk", "gold")


def _herbalist(p, end, label, path, coat, edge):
    """Each walker owns the motion callbacks for their arms and pack."""

    def stride(t):
        beat = path.swing(t)
        glance = smooth(2.064, 2.916, t) * (1 - smooth(3.67, 4.836, t))
        turn = glance * (-1 if path is LEAD else 1)
        return (
            (
                0.057 * path.effort(t) + 0.014 * sin(t * 2.391),
                0.021 * beat,
                -0.093 * beat + 0.097 * turn,
            ),
            (
                0.073 * path.effort(t) - 0.053 * glance,
                -0.041 * turn,
                0.054 * beat + 0.507 * turn,
            ),
        )

    blink = (
        (1.041, 2.674, 5.848, 9.127, 13.611, 17.31)
        if path is LEAD
        else (0.47, 3.956, 6.319, 10.831, 12.632, 16.663)
    )
    complexion = (0.704, 0.423, 0.307) if path is LEAD else (0.664, 0.361, 0.231)
    procession(
        label,
        path,
        p.elevation,
        end,
        stride,
        close_face(end, blink, skin=complexion),
        basket_sleeves(path, coat, edge),
        role="dyer",
        coat=coat,
        edge=edge,
        belt="teal",
        shaped=path is LEAD,
    )


def departure(scene):
    from action_contact import natural_salute
    from book import PathProfile
    from procession_checks import cast, paving, travel

    p = PathProfile(scene["district"])
    ms, count, _ = cast(scene, "Messenger", ("Messenger", "Fellow"))
    trail = paving(scene, "Lingxi | red earth")
    for label, path in (("Messenger", LEAD), ("Fellow", SECOND)):
        travel(p, ms, count, label, path, trail)
        if ms[label + " | willow pack"].motion is not ms[label].motion:
            raise ValueError(f"{label} lost the medicine pack")
    from clasp import verify_clasp

    consultation(scene)
    verify_clasp(scene)
    natural_salute(scene, ("Wanderer",), p.elevation(20.0))


def consultation(scene):
    """An articulated portrait faces the patient independently of the clasp.
    Resolve local -Y through the authored hierarchy at every speech and bow tick.
    """
    from action_contact import playback
    from mathutils import Vector

    with playback(scene):
        actors = [scene.objects[name + " | visage"] for name in ("Wanderer", "Healer")]
        for tick in range(174, 445):
            scene.frame_set(scene.frame_start + tick)
            for a, b in (actors, actors[::-1]):
                axis = a.matrix_world.to_3x3() @ Vector((0, -1, 0))
                line = b.matrix_world.translation - a.matrix_world.translation
                if axis.xy.normalized().dot(line.xy.normalized()) < 0.89:
                    raise ValueError(
                        f"{a.name} turns away from the consultation at {tick}/24"
                    )
    print("Lingxi | reciprocal gaze through diagnosis and clasp, 271 poses")
