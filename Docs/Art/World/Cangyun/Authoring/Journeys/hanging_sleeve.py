"""Signed half-frame checks use the same wrist pivot and fold as the vertex shader."""

import numpy as np


def hanging_sleeve(native, tick, points, *, temple=False, fist=False, sewing=None):
    """Match ChapterDrape.hangingSleeve and hangSleeve in the vertex pass."""
    if sewing not in (None, "L", "R") or sum((fist, temple, sewing is not None)) > 1:
        raise ValueError("Choose one sleeve gesture")
    side = sewing if sewing is not None else "R"
    transform = native.skin[tick, native.index["forearm_" + side], :3, :3]
    t = tick / 48
    h = native.world[tick, native.index["hand_" + side], :3, 3]
    pivot, start, length, damp, back = 0.016, 0.116, 0.238, 0.851, 0.319

    def smooth(a, b):
        u = np.clip((t - a) / (b - a), 0.0, 1.0)
        return u * u * (3.0 - 2.0 * u)

    if sewing is not None:
        from needle_pose import stitches

        # A short phase lag on the loose end, without integrating state.
        # Both cuffs retain weight while the needle pauses between pulls.
        draw, slack = stitches(max(0, t - 0.137))
        lift = 0.81 + 0.11 * draw - 0.053 * slack if side == "R" else 0.857
        back = 0.271 + 0.137 * slack - 0.057 * draw if side == "R" else -0.317
        damp = 1.0
    elif fist:
        lift = smooth(0.793, 2.39) * (1.0 - smooth(15.417, 18.813))
        back = 0.631 + 0.067 * np.sin(7.71 * (t - 2.341)) * np.exp(-1.93 * max(0.0, t - 2.341)) * smooth(
            1.89, 2.341
        )
        back -= (
            0.057
            * np.sin(6.941 * (t - 15.541))
            * np.exp(-1.73 * max(0.0, t - 15.541))
            * smooth(15.217, 15.541)
        )
        damp = 0.781
    elif temple:
        lift = smooth(0.273, 1.317) * (1.0 - smooth(4.617, 5.661))
        # Recovery travels down the panel from the wrist.
        back = 0.7743 + 0.064 * np.sin(8.17 * (t - 1.271)) * np.exp(-1.67 * max(0.0, t - 1.271)) * smooth(
            0.917, 1.271
        )
        back -= 0.067 * np.sin(9.37 * (t - 4.641)) * np.exp(-2.15 * max(0.0, t - 4.641)) * smooth(4.317, 4.641)
        damp = 0.85
    else:
        lift = smooth(4.22, 5.152) * (1.0 - smooth(8.135, 9.247))
    if lift == 0:
        return points.copy()
    flutter = 0.0
    if not temple and not fist and sewing is None:
        flutter = 0.14 * np.sin(10.1 * (t - 5.14)) * np.exp(-2.74 * max(0.0, t - 5.14)) * smooth(4.81, 5.14)
        flutter -= 0.133 * np.sin(8.7 * (t - 8.03)) * smooth(7.71, 8.16) * np.exp(-2.13 * max(0.0, t - 8.04))

    grain = np.array([0.0458 if side == "R" else -0.0458, -0.5214, 0.8521])
    out = transform @ grain
    out /= np.linalg.norm(out)
    gravity = out * out[1] - np.array([0.0, 1.0, 0.0])
    gravity /= np.linalg.norm(gravity)
    gravity = gravity * np.cos(back) - np.cross(out, gravity) * np.sin(back)
    fold = min(1.46, np.arccos(-out[1]) * lift * (damp + flutter))
    depth = np.maximum(0, (points - h) @ out - start)
    across = (points - h) @ gravity - pivot
    across = across / np.sqrt(1.0 + (across / 0.087) ** 2)
    arc = np.minimum(depth, length)
    loose = depth - arc
    angle = fold * arc / length
    c, s = np.cos(angle), np.sin(angle)
    radius = length / fold
    x = (radius - across) * s + loose * c - depth
    y = (radius - across) * (1.0 - c) + loose * s
    return points + x[:, None] * out + y[:, None] * gravity
