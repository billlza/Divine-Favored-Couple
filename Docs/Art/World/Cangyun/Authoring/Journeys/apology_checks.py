"""The native actress and the other three figures occupy one continuous stage."""

from itertools import product

import numpy as np

from prop_contact import moving_meshes
from scalp_check import inspect_hair
from tomb_checks import arm, expect, sleeve


def inspect(scene, native, clip, name, roles):
    def include(k):
        return (
            k in (name, *roles)
            or k.startswith(tuple(r + " | arm " for r in roles))
            or k.endswith(" | hem and shoes")
        )

    pieces, n = moving_meshes(scene, include, motion=clip)
    if n != 961 or len(native.skin) != n:
        raise ValueError("Missing a half tick during the conversation")
    floor = pieces[name].geometry
    lift = native.level_footing()
    for shoe in (native.surface("shoe_L"), native.surface("shoe_R")):
        initial = native.place(shoe.skin(native.skin[0]))
        initial[:, 2] += lift[0]
        low = initial[initial[:, 2].argmin()]
        hit = floor.ray_cast(low + [0, 0, 0.017], (0, 0, -1), 0.023)[0]
        if hit is None or abs(low[2] - hit.z - 0.002) > 0.00014:
            raise ValueError(f"Floating shoe at {low}, support {hit}")
        for i, pose in enumerate(native.skin):
            step = native.place(shoe.skin(pose))
            step[:, 2] += lift[i]
            if np.max(np.abs(step - initial)) > 0.00014:
                raise ValueError(f"Step at {i}/48 during conversation")
    hands = {r: [arm(pieces, r + " | arm " + s) for s in ("-1", "+1")] for r in roles}
    for i in range(n):
        for item in pieces.values():
            item.step(i)
        for role, pair in hands.items():
            for p in pair:
                sleeve(pieces, i, p, role)
            for a, b in product(*pair):
                expect(a, b, i)
    print(f"Courtyard | {n} planted poses and {1 + len(roles)} continuous listening marks")


def reply(scene, native, clip):
    inspect(scene, native, clip, "Waiting | dialogue terrace", ("Su", "Yue", "Baiyu"))
    pitch = native.skin[:, native.index["head"], 1, 2]
    if not (
        pitch[0] > 0.04
        and np.max(pitch[220:241]) < -0.009
        and np.min(pitch[314:467]) > 0.31
        and pitch[242] - pitch[361] < -0.28
        and pitch[-1] < 0.07
    ):
        raise ValueError("Missing attempt at eye contact before the apology")


def question(scene, native, clip):
    inspect(scene, native, clip, "Recollection | the upper walk", ("Chen", "Yue", "Baiyu"))
    inspect_hair(scene, clip, "Chen")
