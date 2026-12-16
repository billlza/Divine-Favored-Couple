"""Shape the residents' palms in their own wrist frames before the left/right reflection."""

import bpy
import numpy as np
import pingxi_palms

from .forms import smooth, unit

DIGITS = ("Thumb", "Index", "Middle", "Ring", "Little")


def colour(person, points, joints):
    """Cold veins under the back of the hand, warm joints and hard, light nail edges."""
    nail, tip = person.parts["nails"].T
    distance = np.linalg.norm(points[:, None] - joints[:, :3].reshape(1, -1, 3), axis=2).min(axis=1)
    redness = smooth(.022, .007, distance)
    skin = np.asarray(person.pattern.skin)
    x, y, z = points.T * 1000
    vein = np.zeros_like(x)
    for offset, slope in ((-15, -.24), (5.3, -.08), (6.8, .18)):
        path = x - offset + slope * z + .71 * np.sin(z * .104 + 2 * offset)
        vein += np.exp(-(path / 3.6)**2 - ((z - 36) / 43)**4) * smooth(1., -11., y)
    palm = smooth(4., 16., y)
    tone = skin * (.928 + .052 * np.cos(.135 * z[:, None]))
    tone += redness[:, None] * (.072, -.014, -.009)
    tone += palm[:, None] * (.067, .024, .028) - vein[:, None] * (.062, .018, .002)
    plate = skin * (.994, .907, .97) + (.083, .042, .041)
    plate = plate + smooth(.65, .99, tip[:, None]) * (.126, .16, .132)
    tone += nail[:, None] * (plate - tone)
    return tone, .87 * (1 - nail)


def phalanges(points, joints):
    """Soft selection by distance to the three segments of each finger, never across a posed grip."""
    bones = np.diff(joints, axis=1)
    relative = points[:, None, None] - joints[None, :, :-1]
    fraction = np.sum(relative * bones, axis=3) / np.sum(bones * bones, axis=2)
    closest = relative - bones * np.clip(fraction[..., None], 0., 1.)
    squared = np.sum(closest ** 2, axis=3).min(axis=2)
    nearest = squared.argmin(axis=1)
    weight = np.exp(-(squared - squared.min(axis=1, keepdims=True)) / .0047**2)
    return nearest, weight / weight.sum(axis=1, keepdims=True)


def bend(points, joints, angles, gather):
    """Flex about the basal joints. Roll the thumb around its oblique axis separately."""
    nearest, influence = phalanges(points, joints)
    result = points.copy()
    for i, chain in enumerate(joints):
        base = chain[0]
        along = unit(chain[-1] - base)
        offset = points - base
        weight = influence[:, i] * smooth(.002, .034, offset @ along)
        x, y, z = offset.T
        # The neutral fingers fan out. Ease their lateral spread when holding a load.
        tilt = -np.arctan2(along[0], along[2]) * gather * (.43 if i == 0 else 1.)
        u = x * np.cos(tilt) + z * np.sin(tilt)
        v = z * np.cos(tilt) - x * np.sin(tilt)
        roll = angles[i]
        new = np.column_stack((u, y * np.cos(roll) + v * np.sin(roll), v * np.cos(roll) - y * np.sin(roll)))
        result += weight[:, None] * (new - offset)
    return result, nearest


def finish(obj, uv, exposure):
    mesh = obj.data
    layer = mesh.uv_layers.new(name=pingxi_palms.UV).uv
    coordinates = uv * pingxi_palms.SPAN[:2]
    layer.foreach_set("vector", coordinates.astype(np.float32).ravel())
    pigment = mesh.color_attributes.active_color
    rgba = np.empty((len(mesh.vertices), 4), np.float32)
    pigment.data.foreach_get("color", rgba.ravel())
    rgba[:, 3] = exposure
    pigment.data.foreach_set("color", rgba.ravel())
    modifier = obj.modifiers.new("Round the fingertips", "SUBSURF")
    modifier.levels = modifier.render_levels = 1
    modifier.uv_smooth = "PRESERVE_BOUNDARIES"
    with bpy.context.temp_override(object=obj, active_object=obj):
        result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if result != {"FINISHED"} or len(obj.data.polygons) != 4 * len(uv):
        raise ValueError(f"Unresolved fingers on {obj.name}")


def hand(person, sign, wrist, pose):
    points = person.parts["hand"].astype(float)
    faces = person.parts["grip"]
    uv = person.parts["palm_uv"]
    joints = person.parts["knuckles"]
    tone, exposure = colour(person, points, joints)
    folded, nearest = bend(points, joints, pose.curl, pose.gather)
    axis = unit(pose.fingers)
    thumb = unit(np.cross(pose.palm, axis))
    palm = np.cross(axis, thumb)
    posed = folded @ np.stack((sign * thumb, palm, axis)) + wrist
    if sign < 0:
        faces, uv = faces[:, ::-1], uv[:, ::-1]
    obj = person.make("Weathered hand", posed, faces.tolist(), "palm", tint=tone)
    distance = np.linalg.norm(points - joints[nearest, -1], axis=1)
    for digit, name in enumerate(DIGITS):
        ids = np.flatnonzero((nearest == digit) & (distance < .026))
        obj.vertex_groups.new(name=name).add(ids.tolist(), 1., "REPLACE")
    finish(obj, uv, exposure)
    return obj
