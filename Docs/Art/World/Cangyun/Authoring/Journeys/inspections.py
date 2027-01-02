"""Close views a player can open while reading a landmark.

Each insert is an editable Blender camera. The route, body and collision
coordinates stay in the uninterrupted walking simulation.
"""

from math import degrees, radians, isfinite, tan
import bpy
from mathutils import Vector
from book import BASIS


def examine(note, eye, target, vertical_fov, *, mount=None):
    scene = bpy.context.scene
    key = scene["district"] + "." + note
    data = bpy.data.cameras.new(key)
    data.sensor_fit = "VERTICAL"
    data.lens = data.sensor_height / (2 * tan(radians(vertical_fov) * 0.5))
    view = bpy.data.objects.new("Study | " + key, data)
    sight = Vector(target) - Vector(eye)
    if sight.length < 0.05:
        raise ValueError(f"Degenerate insert on {key}")
    view.location = eye
    view.rotation_euler = sight.to_track_quat("-Z", "Y").to_euler()
    view["note"] = key
    if mount is not None:
        carrier = scene.objects.get(mount)
        if carrier is None or "chapter_pivot" not in carrier:
            raise ValueError(f"Missing inspection mount {mount} for {key}")
        view["mount"] = mount
    view["distance"] = sight.length
    view.data.display_size = 0.141
    scene.collection.objects.link(view)


def inspections(scene):
    records = {}
    for camera in scene.objects:
        if camera.type != "CAMERA" or "note" not in camera:
            continue
        key = camera["note"]
        if key in records or camera.data.sensor_fit != "VERTICAL":
            raise ValueError(f"Duplicate or non-vertical insert {key}")
        world = camera.matrix_world
        eye = world.translation
        axis = world.to_quaternion() @ Vector((0, 0, -1))
        target = eye + axis * camera["distance"]
        vfov = degrees(camera.data.angle_y)
        if not (10 <= vfov <= 120 and all(isfinite(v) for v in (*eye, *target))):
            raise ValueError(f"Invalid study camera {key}")
        records[key] = dict(
            note=key, eye=(BASIS @ eye).tolist(), target=(BASIS @ target).tolist(), fieldOfView=vfov
        )
        if "mount" in camera:
            records[key]["mount"] = camera["mount"]
    return [records[k] for k in sorted(records)]
