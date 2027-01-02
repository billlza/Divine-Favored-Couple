"""Four staggered landings on the incised concrete outside the Agency.

Each level boot has an ankle target. Keep the lead sole planted while
the trailing foot arrives, then compress both leg chains before rising.
The impact moves the lead actor's entire hierarchy about the pelvis.
"""

from dataclasses import dataclass
from math import pi, sin

import bpy
from garment import smooth
from mathutils import Euler, Vector
from movement import FPS, bind, joint
from procession import SIDES, SOLED, leg_pair
from tide_voices import beat

END = 35
CUT = 15
IMPACT = 636
LEAD = "Li Buyi"
# Frame numbers belong to the 24 Hz scene clock. The sword form keeps
# its native 30 Hz action and meets this clock at the leading hoof.
MARKS = (
    (LEAD, 3.971, -47.731, 90, "inkSatin", "silver"),
    ("Kunlun West", 2.851, -49.437, 96, "teal", "gold"),
    ("Kunlun East", 5.181, -49.971, 103, "indigo", "brassThread"),
    ("Kunlun Rear", 3.937, -52.271, 111, "seaThread", "silver"),
)


def fall(t):
    """The guard breaks. Turn from upright to a reclining landing.
    A short first bounce dies out before the camera returns to Wang."""
    u = min(1.0, max(0.0, (t * FPS - IMPACT) / 22))
    force = min(1.0, max(0.0, (t * FPS - IMPACT - 22) / 7))
    pitch = 1.377 * smooth(0.0, 1.0, u) + 0.071 * sin(pi * force)
    # A decelerating horizontal run is tied to the same two landings.
    distance = 2.473 * u * (1.37 - 0.37 * u) + 0.079 * smooth(0, 1, force)
    height = 4.119 * u * (1 - u) - 0.596 * u + 0.097 * sin(pi * force)
    return (0, -distance, height), (pitch, 0, 0)


def swept(origin):
    # Bind the common carrier to the actor's independent root joints.
    # Their inverse pivots still refer to the upright garment and shoes.
    roots = [obj for obj in bpy.context.scene.objects
             if obj.name.startswith(LEAD + " | ") and "chapter_pivot" in obj and obj.parent is None]
    if len(roots) != 7:
        raise ValueError(f"Expected the pelvis, four leg links and both soles: {[o.name for o in roots]}")
    hinge = joint(LEAD + " | carried", origin + Vector((0, 0, 0.93)),
                  [(i / FPS, *fall(i / FPS)) for i in range(1 + END * FPS)])
    for obj in roots:
        bind(obj, hinge)


@dataclass(frozen=True)
class Arrival:
    slot: int

    @property
    def landing(self):
        return MARKS[self.slot][3]

    def descent(self, t):
        u = max(0., min(1., 1. + (t * FPS - self.landing) / 49))
        return 1.0 - 0.71 * smooth(0, 1, u) - 0.29 * u * u

    def compress(self, t):
        tick = t * FPS - self.landing
        return beat(tick, -1.73, 3.31, 4.13, 14.73)

    def recoil(self, t):
        if not self.slot:
            return 0.0
        age = t - IMPACT / FPS - (0.53, 0.93, 1.271)[self.slot - 1]
        return beat(age, 0, 0.271, 0.39, 1.137)

    def gait(self, label, elevation, end, *, prelude=None):
        key, x, d, _, _, _ = MARKS[self.slot]
        if prelude is not None or end != END or key != label:
            raise ValueError("The four visitors have fixed marks")
        a = Vector((x, d, elevation(d) - SOLED + 0.00051))
        keys, feet = [], {s: [] for s in SIDES}
        sign = -1 if self.slot % 2 else 1
        yaw = pi + (0., -0.189, 0.197, 0.037)[self.slot]
        for i in range(1 + end * FPS):
            t = i / FPS
            u = self.descent(t)
            height = (9.31 + 0.61 * self.slot) * u
            drift = -0.493 * u
            landing = self.compress(t)
            recoil = self.recoil(t)
            for s in SIDES:
                raised = 0.113 * smooth(4, -2, i - self.landing) if s == sign else 0
                angles = Euler((0, 0, yaw + s * 0.079))
                offset = (0, drift - 0.073 * s * sign * u, height + raised)
                feet[s].append((t, offset, angles))
            push = -0.091 * recoil
            hips = (0.021 * sign * landing, drift + push, height - 0.083 * landing - 0.053 * recoil)
            keys.append((t, hips, (0.073 * landing, sign * 0.021 * u, yaw)))
        hip = joint(label + " | stride", a, keys)
        boots = {s: joint(f"{label} | sole {s:+}", a, feet[s]) for s in SIDES}
        leg_pair(label, a, keys, feet, end)
        return a, hip, boots, None
