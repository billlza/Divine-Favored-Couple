"""Pose the original anatomical phalanges and seat curved nail plates in the skin."""

import numpy as np
from hand_cuff import cuff
from hand_nails import Fingers
from hand_surface import layout
from hand_topology import unit
from mathutils import Vector
from workshop import mesh


def retarget(points, rest_chains, targets, wrist, axes):
    """Blend rigid link frames, with a separate falloff at the shorter thumb metacarpal."""
    if np.shape(rest_chains) != (5, 4, 3) or np.shape(targets) != (5, 4, 3):
        raise ValueError("Hand needs five chains of four joints")
    if not np.isfinite(targets).all() or not np.allclose(axes @ axes.T, np.eye(3), atol=1e-5):
        raise ValueError("Invalid hand targets or wrist orientation")
    initial = wrist + points @ axes
    sums = np.zeros_like(initial)
    total = np.zeros(len(points))
    nearest = np.full(len(points), np.inf)
    for chain, target in zip(rest_chains, targets, strict=True):
        for j in range(3):
            a, b = chain[j:j + 2]
            start, end = target[j:j + 2]
            along = b - a
            u = np.clip((points - a) @ along / np.dot(along, along), 0, 1)
            residual = points - a - u[:, None] * along
            dist = np.linalg.norm(residual, axis=1)
            rotate = Vector(along @ axes).rotation_difference(Vector(end - start)).to_matrix()
            posed = start + u[:, None] * (end - start) + (residual @ axes) @ np.asarray(rotate).T
            weight = (dist * dist + 0.003**2) ** -3.0
            sums += posed * weight[:, None]
            total += weight
            nearest = np.minimum(nearest, dist)
    thumb = np.clip((-points[:, 0] - 0.013) / 0.023, 0, 1)
    blend = np.clip((points[:, 1] - (0.080 - 0.051 * thumb)) / 0.020, 0, 1) * np.clip((0.028 - nearest) / 0.013, 0, 1)
    return initial + (sums / total[:, None] - initial) * blend[:, None]


def align_wrist(rest, deformed, wrist, axes, elbow, scale):
    """Re-centre the proximal wrist on the forearm. Never move the palm or any joint of a finger."""
    along = rest[:, 1] / scale
    turn = Vector(axes[1]).rotation_difference(Vector(wrist - elbow))
    shaft = rest.copy()
    shaft[:, 2] -= (0.007 - 0.231 * along) * scale
    corrected = wrist + shaft @ axes @ np.asarray(turn.to_matrix()).T
    share = np.clip((0.020 - along) / 0.037, 0.0, 1.0)
    return deformed + (corrected - deformed) * (share * share * (3 - 2 * share))[:, None]


def pose_hand(name, parent, source, wrist, axes, targets, prefix, scale=1, *, elbow=None, levels=2, skinned=False, press=None):
    """Return a posed mesh and the corresponding wrist-space positions for weight fitting."""
    rest, faces, fingers, source_uv = source
    rest, fingers = rest * scale, fingers * scale
    posed = retarget(rest, fingers, targets, wrist, axes)
    if elbow is not None:
        posed = align_wrist(rest, posed, wrist, axes, elbow, scale)
    flip = np.linalg.det(axes) < 0
    polys = [face[::-1] for face in faces] if flip else faces
    obj = mesh(name, posed.tolist(), polys, prefix + " skin", parent, smooth=True)
    uv = layout(source_uv)
    if flip:
        uv = uv[:, ::-1, :]
    obj.data.uv_layers.new(name="Hand atlas").data.foreach_set("uv", uv.astype("f").ravel())
    sub = obj.modifiers.new("Anatomical smoothing", "SUBSURF")
    sub.levels = sub.render_levels = levels
    skin_mesh = Fingers(obj, rest)
    if skinned:
        skin_mesh.bake(obj, sub, press)
    elif press is not None:
        raise ValueError("Finger pressure needs a resolved skin")
    for index, chain in enumerate(fingers):
        skin_mesh.plate(obj, parent, chain, index, prefix, scale, flip)
    return obj, skin_mesh.rest if skinned else rest


def fit_phalanges(fingers, guide):
    """Follow the drawn joint directions while keeping all fifteen original phalanx lengths."""
    if fingers.shape != (5, 4, 3) or guide.shape != (5, 3, 3):
        raise ValueError("Hand pattern must describe three links on each finger")
    lengths = np.linalg.norm(np.diff(fingers, axis=1), axis=2)
    change = np.diff(np.concatenate((fingers[:, :1], guide), axis=1), axis=1)
    extent = np.linalg.norm(change, axis=2)
    if not np.all(extent > 1.e-8) or not np.all(lengths > 0):
        raise ValueError("Coincident or invalid finger joints")
    steps = change * (lengths / extent)[..., None]
    pose = np.cumsum(np.concatenate((fingers[:, :1], steps), axis=1), axis=1)
    if not np.allclose(lengths, np.linalg.norm(np.diff(pose, axis=1), axis=2), atol=1.e-9):
        raise ValueError("Stretched finger")
    return pose


# Millimetres in the handset mount. Index finger under the back glass, thumb on the display.
# The shorter reach across the vertical screen also changes the curve of the other digits.
WIDE_GRIP = (
    ((103.295, -35.964, 35.070), (71.333, -26.642, 21.576), (60.641, -13.658, 5.519)),
    ((100.188, 37.080, -8.573), (78.195, 38.269, -13.798), (55.945, 34.317, -8.752)),
    ((83.679, 21.258, -33.317), (59.488, 16.827, -28.972), (43.766, 10.783, -10.912)),
    ((88.546, 4.872, -43.751), (70.962, 0.312, -28.544), (61.588, -8.824, -7.864)),
    ((96.145, -13.426, -45.677), (87.874, -18.207, -35.166), (86.249, -25.319, -18.410)),
)
TALL_GRIP = (
    ((103.117, -41.703, 35.349), (73.338, -28.732, 20.003), (57.105, -19.968, 5.847)),
    ((100.185, 36.372, -9.344), (77.823, 34.177, -12.091), (58.009, 22.332, -10.292)),
    ((83.736, 21.739, -33.079), (59.637, 16.624, -28.978), (43.922, 10.584, -10.909)),
    ((88.183, 2.138, -43.897), (70.297, 0.124, -28.494), (61.042, -9.236, -7.859)),
    ((96.132, -14.053, -45.677), (87.776, -18.199, -34.965), (86.159, -25.490, -18.286)),
)


def grip(side, parent, source, *, portrait):
    long = unit(np.array([-0.528428, 0.8017216, -0.3082049]))
    across = np.array([0.0496942, -0.3339271, -0.9152352])
    across = unit(across - long * np.dot(across, long))
    basis = np.stack((across, long, -np.cross(across, long)))
    wrist = np.array([0.1580357, -0.0667475, 0.0139646])
    guide = np.asarray(TALL_GRIP if portrait else WIDE_GRIP) * .001
    local = fit_phalanges(source[2], (guide - wrist) @ basis.T)
    mirror = np.array([side, 1, 1])
    targets = (wrist + local @ basis) * mirror
    name = ("RightGrip" if side > 0 else "LeftGrip") + ("Upright" if portrait else "")
    pose_hand(name, parent, source, wrist * mirror, basis * mirror, targets, "ChenHand")
    sleeve = cuff(parent, -long * mirror, name=name + " cuff")
    sleeve.location = wrist * mirror
