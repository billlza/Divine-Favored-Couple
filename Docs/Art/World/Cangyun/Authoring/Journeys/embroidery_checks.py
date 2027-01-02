"""Verify a planted performance and check the relief on the folded silk."""

import numpy as np
from apology_checks import inspect
from embroidery_desk import DESK
from prop_contact import moving_meshes
from scalp_check import inspect_hair
from silk_pattern import FRAME, GREEN, MARK, NORMAL, PANEL


def check_stitches(scene, clip):
    pieces, count = moving_meshes(scene, {FRAME, DESK, PANEL, GREEN, MARK}.__contains__, motion=clip)
    if len(pieces) != 5 or count != 961:
        raise ValueError("Missing panel, frame or one of the two colours")
    panel = pieces[PANEL]
    # The return flap must not be mistaken for the front. Use the
    # outer intersection and limit both stand-off and embed depth.
    for key in (GREEN, MARK):
        thread = pieces[key]
        heights = []
        for xyz in thread.points:
            distance = panel.geometry.ray_cast(xyz + 0.011 * NORMAL, -NORMAL, 0.017)[3]
            if distance is None:
                raise ValueError(f"Detached {key} at {xyz}")
            heights.append(distance - 0.011)
        bottom, top = min(heights), max(heights)
        if bottom < -0.0014 or top > 0.0059 or top < 0.002:
            raise ValueError(f"Unexpected {key} relief {bottom} ... {top}")
        print(f"  {key}: {len(heights)} vertices, {bottom*1000:.3f} to {top*1000:.3f} mm")
    if pieces[GREEN].crosses(pieces[MARK]):
        raise ValueError("The small red mark is lost in the green outline")
    return min(part.bound[0][1] for part in pieces.values()), max(part.bound[1][1] for part in pieces.values())


def check_reply(scene, native, clip):
    inspect(scene, native, clip, "Three | threshold", ("Chen",))
    inspect_hair(scene, clip, "Chen")
    near, far = check_stitches(scene, clip)
    head = native.skin[:, native.index["head"], 1, 2]
    if not (head[0] < 0.063 and np.min(head[268:348]) > 0.29 and head[613] < 0.039 and head[-1] > 0.237):
        raise ValueError("The head should dip, rise to listen, then lower again")
    forearms = [native.surface(key) for key in ("Forearms", "sleeve_L", "sleeve_R")]
    arms, count = moving_meshes(scene, lambda s: s.startswith("Chen | arm "), motion=clip)
    if not arms or count != len(native.skin):
        raise ValueError("Missing hands in the conversation")
    for i, pose in enumerate(native.skin):
        for patch in forearms:
            if native.place(patch.skin(pose))[:, 1].max() >= near:
                raise ValueError(f"Qingran reaches the sewing table at {i}/48")
        for piece in arms.values():
            piece.step(i)
            if piece.bound[0][1] <= far:
                raise ValueError(f"{piece.name} reaches the stand at {i}/48")
    print(f"  Needlework: both pairs of sleeves clear the desk over {count} poses")
