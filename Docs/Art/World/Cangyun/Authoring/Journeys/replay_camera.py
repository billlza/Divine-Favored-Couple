"""Independent, continuous camera takes for the field notes.

The editable camera, its target and its zoom live on the same timeline as
the cast. Reopen the .blend and read evaluated transforms on export. No
runtime camera depends on object names or the authoring callbacks.
"""

from math import atan2, cos, degrees, isfinite, radians, remainder, sin, tan, tau
import bpy
from mathutils import Vector
from book import BASIS
from movement import FPS
from garment import smooth


def shot_limit(scene):
    return {"dragon_lake": 4, "returned_gift": 3, "spirit_sight": 3, "ember_arm": 3}.get(scene["district"], 2)


def dolly(note, pose, *, span=None):
    scene = bpy.context.scene
    key = scene["district"] + "." + note
    if not any(obj.get("note") == key for obj in scene.objects):
        raise ValueError(f"No field note for {key}")
    existing = [c["replay"] for c in scene.objects if "replay" in c]
    if key in existing or len(existing) >= shot_limit(scene):
        raise ValueError(f"Repeated or excess replay lens: {key}")
    first, last = scene.frame_start, scene.frame_end
    if span is not None:
        ticks = [s * FPS for s in span]
        if any(not isfinite(t) or t != round(t) for t in ticks):
            raise ValueError(f"Lens boundaries must be film ticks: {span}")
        first, last = (scene.frame_start + round(t) for t in ticks)
        if not scene.frame_start <= first < last <= scene.frame_end:
            raise ValueError(f"Lens outside performance: {span}")
    lens = bpy.data.cameras.new("Replay | " + key)
    lens.sensor_fit = "VERTICAL"
    lens.display_size = 0.163
    camera = bpy.data.objects.new("Dolly | " + key, lens)
    aim = bpy.data.objects.new("Focus | " + key, None)
    aim.empty_display_size = 0.129
    camera["replay"] = key
    if span is not None:
        camera["replay_frames"] = [first, last]
    scene.collection.objects.link(camera)
    scene.collection.objects.link(aim)
    look = camera.constraints.new(type="TRACK_TO")
    look.target = aim
    look.track_axis = "TRACK_NEGATIVE_Z"
    look.up_axis = "UP_Y"
    try:
        for tick in range(first, last + 1):
            scene.frame_set(tick)
            eye, target, fov = pose((tick - 1) / FPS, scene)
            if not 10 <= fov <= 120 or (Vector(eye) - Vector(target)).length < 0.1:
                raise ValueError(f"Invalid framing {key} at {tick}")
            camera.location = eye
            aim.location = target
            lens.lens = lens.sensor_height / (2 * tan(radians(fov) * 0.5))
            camera.keyframe_insert(data_path="location", frame=tick)
            aim.keyframe_insert(data_path="location", frame=tick)
            lens.keyframe_insert(data_path="lens", frame=tick)
    finally:
        scene.frame_set(scene["chapter_still"])


def pan(eye, a, b, amount):
    """Choose the short horizontal arc, independent of lens-to-subject
    distance. A pan between opposite shoulders must not run through
    the lens or accelerate as its interpolated target passes the eye.
    """
    left = Vector(a[2]) - Vector(a[1])
    right = Vector(b[2]) - Vector(b[1])
    yaw = atan2(left.y, left.x)
    yaw += amount * remainder(atan2(right.y, right.x) - yaw, tau)
    radius = left.xy.length * (1 - amount) + right.xy.length * amount
    return eye + Vector((radius * cos(yaw), radius * sin(yaw), left.z * (1 - amount) + right.z * amount))


def moves(*keys, turn=False):
    """Each key contains seconds, eye, target and vertical lens angle.
    Ease into each hold with zero end speed. Use dolly for subject tracking.
    """
    if len(keys) < 2 or keys[0][0] != 0 or any(a[0] >= b[0] for a, b in zip(keys, keys[1:])):
        raise ValueError("Missing or unsorted camera keys")

    def pose(t, scene):
        for a, b in zip(keys, keys[1:]):
            if t <= b[0]:
                w = smooth(a[0], b[0], t)
                eye = Vector(a[1]).lerp(Vector(b[1]), w)
                return (
                    eye,
                    pan(eye, a, b, w) if turn else Vector(a[2]).lerp(Vector(b[2]), w),
                    a[3] + (b[3] - a[3]) * w,
                )
        return keys[-1][1:]

    return pose


def takes(scene):
    """Consecutive shots may share only the frame held at intermission.
    A camera without a subrange intentionally covers the complete clip.
    """
    cameras = [c for c in scene.objects if "replay" in c]
    if not cameras:
        return []
    limit = shot_limit(scene)
    if len(cameras) > limit or len({c["replay"] for c in cameras}) != len(cameras):
        raise ValueError("Repeated or excess replay camera")
    result = []
    expected = scene.frame_start

    def span(c):
        return tuple(c.get("replay_frames", (scene.frame_start, scene.frame_end)))

    for camera in sorted(cameras, key=span):
        first, last = span(camera)
        if first != expected or not first < last <= scene.frame_end or last - first > 20 * FPS:
            raise ValueError(f"Disjoint camera interval on {camera.name}")
        result.append(read_take(scene, camera, first, last))
        expected = last
    if scene.frame_end > 1 + 20 * FPS and (
        len(result) != 2 or result[0]["samples"][-1] != result[1]["samples"][0]
    ):
        raise ValueError("Long takes must share a continuous lens at the hold")
    if expected != scene.frame_end:
        raise ValueError("Incomplete coverage of the chapter")
    return result


def read_take(scene, camera, first, last):
    if camera.type != "CAMERA" or camera.data.sensor_fit != "VERTICAL" or camera.parent:
        raise ValueError(f"Invalid playback camera {camera.name}")
    (constraint,) = camera.constraints
    if (
        constraint.type != "TRACK_TO"
        or constraint.track_axis != "TRACK_NEGATIVE_Z"
        or constraint.up_axis != "UP_Y"
        or not constraint.target
        or constraint.mute
    ):
        raise ValueError(f"Lost focus target on {camera.name}")
    samples = []
    try:
        for frame in range(first, last + 1):
            scene.frame_set(frame)
            eye = camera.matrix_world.translation
            target = constraint.target.matrix_world.translation
            forward = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
            if forward.dot((target - eye).normalized()) < 0.99999:
                raise ValueError(f"Camera turns away from its target at {frame}")
            values = [*(BASIS @ eye), *(BASIS @ target), degrees(camera.data.angle_y)]
            if not all(isfinite(n) for n in values):
                raise ValueError(f"Nonfinite lens sample at {frame}")
            samples.append([round(float(v), 7) for v in values])
    finally:
        scene.frame_set(scene["chapter_still"])
    return dict(note=camera["replay"], samples=samples)
