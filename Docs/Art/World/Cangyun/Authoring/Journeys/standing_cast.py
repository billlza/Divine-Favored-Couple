"""Actors with planted feet, articulated upper bodies, eyelids and sleeves.

The neck and wrists are solved in the chest frame. An object resting on
a palm uses the very same wrist transform as its fingers.
"""

from dataclasses import replace
from random import Random

from arm_ik import free_hand
from company import attendant
from court_dress import lashes, lip_colour
from disciple_groom import tied_knot
from jasmine import jasmine
from jiange_house import eyes
from mathutils import Vector
from movement import FPS, joint
from palm_fit import glove
from seated_portrait import Portrait, heads
from speaking import act

ZERO = (0, 0, 0)
HIPS = Vector((0, 0, 0.983))
NECK = Vector((0, -0.011, 1.447))


def standing(
    name,
    origin,
    yaw,
    end,
    pose,
    arms,
    coat,
    edge,
    role,
    likeness,
    *,
    prop=None,
    belt="deepBand",
    support=None,
    pointing=None,
    adornments=None,
    suspension=None,
    drape=None,
    boot_cut=None,
    hand_fit=None,
    outward=1.281,
    turnback=0.,
):
    origin = Vector(origin)
    times = tuple(i / FPS for i in range(1 + round(end * FPS)))
    station = joint(
        name + " | feet", origin, [(t, ZERO, (0, 0, yaw)) for t in (0, end)], parent=suspension
    )
    hem = station
    if boot_cut is not None and suspension is None:
        raise ValueError("Custom contact shoes require an independent support surface")
    if drape is not None:
        hem = joint(name + " | wind", origin, [(t, ZERO, ZERO) for t in (0, end)], parent=station)
    rotations = [(t, *pose(t)) for t in times]
    torso = joint(
        name + " | chest",
        origin + HIPS,
        [(t, ZERO, r) for t, r, _ in rotations],
        parent=station,
    )
    neck = joint(
        name + " | neck",
        origin + NECK,
        [(t, ZERO, r) for t, _, r in rotations],
        parent=torso,
    )

    pieces = attendant(
        name,
        origin,
        0,
        Random(name),
        height=1.69,
        role=role,
        coat=coat,
        trim=edge,
        belt=belt,
        ranked=True,
        adornments=adornments,
        brocade=True,
        portrait=likeness,
        neck=neck,
        waist=torso,
        hem=hem,
        feet={s: station for s in (-1, 1)},
        boot_cut=boot_cut,
        separate_arms=True,
        together=False,
    )
    if drape is not None:
        drape(next(o for o in pieces if o.name == name + " | hem and shoes"), len(times))
    for s in (-1, 1):
        boot = next(o for o in pieces if o.name == f"{name} | boot {s}")
        # Suspended figures receive no contact shadow on the valley floor.
        if suspension is None:
            boot["sole_marks"] = (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)
        label = f"{name} | arm {s:+}"
        gesture = "indicate" if s == pointing else ("clap" if s == support else "rest")
        if hand_fit is not None and gesture != "rest":
            raise ValueError("Custom hand and anatomical gesture are mutually exclusive")
        palm = hand_fit(label, s, role) if hand_fit else glove(label, s, role=role, gesture=gesture)
        free_hand(
            label,
            origin,
            s,
            [arms(s, t) for t in times],
            coat,
            edge,
            torso,
            role=role,
            palm=palm,
            held=prop(s, palm) if prop else None,
            tied=True,
            layered=True,
            outward=outward,
            turnback=turnback,
            setback=0.078,
            phase=0.933 + s,
        )


def close_face(
    end,
    blinks,
    *,
    skin,
    words=(),
    brows=(),
    formal=False,
    smile=False,
    open_mouth=False,
    hairstyle=None,
):
    def build(name, role, base, neck, height):
        head = Portrait(name, role, base, height, iris="irisGlaze")
        head.pattern = replace(head.pattern, skin=skin)
        heads.build(head, beard=False, headwear=False)
        if role == "porter":
            tied_knot(head, neck)
        else:
            lip_colour(head)
            if hairstyle:
                hairstyle(head, neck)
            else:
                jasmine(head, neck, formal=formal)
        if words:
            act(head, neck, end, name, words, brows, smile=smile, astonished=open_mouth)
        head.attach(neck, eyes(blinks, end))
        lashes(head)

    return build
