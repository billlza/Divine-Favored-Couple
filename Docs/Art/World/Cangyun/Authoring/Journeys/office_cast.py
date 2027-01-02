"""A stationary cast with independent gaze and upper-body response.
Knee, ankle and shoe geometry is shared with the city's pedestrians.
"""

from random import Random

from mathutils import Euler, Vector

from civilian import stationary_leg
from felines import rigid
from geometry import Model
from movement import FPS, bind, joint
from street_actor import ZERO, gesture, head_and_torso

UP = Vector((0, 0, 1))


def stand(
    name, point, yaw, end, *, role, coat, pose, portrait, hands=None, hood=False,
    animate=None, scale=1.0, trim="vinyl",
):
    if (hands is None) == (animate is None):
        raise ValueError(f"{name} requires exactly one hand solver")
    if not 0.5 <= scale <= 2:
        raise ValueError(f"{name} requires a plausible body scale")
    base = Vector(point) - UP * (0.00297 * scale)
    station = joint(name + " | stance", base, [(t, ZERO, (0, 0, yaw)) for t in (0, end)])
    station.scale = (scale,) * 3
    legs = Model(name + " | shoes and trousers")
    soles = []
    for s in (-1, 1):
        _, markers = stationary_leg(legs, s, 0, laced=True)
        soles.extend(markers)
    rigid(legs, base, 0, 1, station)["sole_marks"] = soles
    times = tuple(i / FPS for i in range(1 + round(FPS * end)))
    posture, gaze = zip(*(pose(t) for t in times), strict=True)
    waist = head_and_torso(
        name,
        base,
        [(Vector(), Euler(v)) for v in posture],
        gaze,
        Random(name),
        role,
        coat,
        trim,
        portrait_fit=portrait,
        hood=hood,
        tailored=not hood,
    )
    bind(waist, station)
    for s in (-1, 1):
        label = f"{name} | sleeve {s:+}"
        if animate:
            animate(label, base, waist, times, s)
        else:
            gesture(label, base, s, [hands(s, t) for t in times], role, waist, coat, ribbed=True)
    return station
