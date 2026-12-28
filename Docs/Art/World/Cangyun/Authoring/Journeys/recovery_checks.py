"""Supported feet and the same seated fold in the two healing-room visits."""

import numpy as np

from book import PathProfile
from drape_checks import check_rise
from phoenix_exit import FLOOR, Y
from procession_checks import grip_index, paving, touch, travel
from prop_contact import cloth_poses, moving_meshes
from quiet_seat import Seated
from stand_checks import check_train
from tomb_checks import expect
from urgent_report import ALERT, FIRST, UPRIGHT


def seated_visit(scene, clip):
    ms, n = moving_meshes(scene, lambda k: k.startswith(("Yuyao", "Phoenix | high seat")), motion=clip)
    hem, seat = ms["Yuyao | hem and shoes"], ms["Phoenix | high seat"]
    urgent = scene["district"] == "two_lamps"
    if urgent:
        folds = cloth_poses(scene, hem, n)
        check_rise(folds[::2], clip["fps"], urgent=True)
        hem.step(0)
        check_train(scene, clip, "Envoy")
    # Measure the leading panel against the actual shins. Fitting the
    # back to the chair alone once left a 35 cm shelf over the knees.
    height = hem.points[:, 2] - FLOOR
    knee = hem.points[(height > 0.47) & (height < 0.59)]
    if len(knee) < 100 or not 0.12 < Y - np.min(knee[:, 1]) < 0.229:
        raise ValueError("The lap opens too far ahead of the knees")
    pad = grip_index(hem, seat)
    readings = []

    def contact(i, actors):
        for piece in actors:
            expect(piece, seat, i)
        readings.append(touch(hem, seat, pad))

    travel(
        PathProfile(scene["district"]),
        ms,
        n,
        "Yuyao",
        ALERT if urgent else Seated(),
        paving(scene, "Inner court | carpet"),
        measure=contact,
    )
    if len(readings) != n:
        raise ValueError("Incomplete cushion contact sweep")
    loaded = readings[: int(FIRST * 48) + 1] if urgent else readings
    if min(loaded) < 0.0001 or max(loaded) > 0.0011:
        raise ValueError(f"The skirt lost the cushion at {min(loaded)}–{max(loaded)} m")
    print(f"Yuyao | {len(loaded)} seat contacts, maximum gap {1000 * max(loaded):.4f} mm")
    if urgent:
        clear = readings[round(UPRIGHT * 48) :]
        if min(clear) < 0.031 or clear[-1] < 0.61:
            raise ValueError(f"Skirt has not cleared the cushion: {min(clear)}, {clear[-1]}")
        print(f"Yuyao | detached from seat by {min(clear) * 1000:.2f} mm, final gap {clear[-1]:.3f} m")
        check_curtain(scene, ms, n)


def check_curtain(scene, ms, n):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from healing_silk import RAIL
    from urgent_report import MARK

    curtain = scene.objects["Inner court | gauze"]
    tree = BVHTree.FromPolygons(
        [curtain.matrix_world @ v.co for v in curtain.data.vertices],
        [p.vertices[:] for p in curtain.data.polygons],
    )
    face = ms["Yuyao | visage"]
    hands = [ms[f"Yuyao | arm {s:+} | palm"] for s in (-1, 1)]
    edge = max((curtain.matrix_world @ v.co).y for v in curtain.data.vertices)
    # The two lateral waves in stirCurtain have amplitudes .024 and .009.
    if not RAIL < edge < RAIL + 0.17:
        raise ValueError("Curtain does not follow the rail")
    for i in range(n):
        face.step(i)
        a = Vector(face.points.mean(axis=0))
        axis = MARK + Vector((0, 0, 1)) - a
        if tree.ray_cast(a, axis, axis.length)[0] is None:
            raise ValueError(f"Unscreened audience at {i}/48")
        for palm in hands:
            palm.step(i)
            if palm.points[:, 1].min() <= edge + 0.033:
                raise ValueError(f"Hand inside the moving silk at {i}/48")
    print(f"Yuyao | {n} screened views of the kneeling envoy")
