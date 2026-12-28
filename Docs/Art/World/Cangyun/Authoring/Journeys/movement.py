"""Small rigid rigs with Blender keyframes, in metres and radians.

A chapter shares one cast clock at 24 fps across its takes. The reference frame is the still arrangement
in the atlas. The game receives rigid transforms relative to that exact frame,
including all parent constraints. A hand and anything it holds can therefore
share a track without changing the static vertex layout.
"""

import math
import bpy
from mathutils import Matrix, Vector
from book import BASIS

FPS = 24
HAND = Matrix(BASIS.tolist())


def clip(seconds, focus, radius, *, still=None):
    scene = bpy.context.scene
    if "chapter_focus" in scene:
        raise ValueError("Only one performance per location")
    scene.render.fps = FPS
    scene.render.fps_base = 1
    scene.frame_start = 1
    scene.frame_end = 1 + round(seconds * FPS)
    scene["chapter_focus"] = list(focus)
    scene["chapter_radius"] = radius
    scene["chapter_still"] = 1 + round((seconds if still is None else still) * FPS)
    scene.frame_set(scene["chapter_still"])


def joint(label, pivot, keys, *, parent=None, appearance=None):
    """Each key holds a time, translation from rest and XYZ Euler rotation."""
    scene = bpy.context.scene
    if "chapter_focus" not in scene or label in scene.objects or len(keys) < 2:
        raise ValueError(f"Missing clip or duplicate joint {label}")
    obj = bpy.data.objects.new(label, None)
    scene.collection.objects.link(obj)
    obj.empty_display_type = "ARROWS"
    obj.empty_display_size = 0.131
    obj["chapter_pivot"] = list(pivot)
    if appearance is not None:
        obj["chapter_appearance"] = [float(v) for v in appearance]
    if parent is not None:
        bind(obj, parent)
    # A long clip can carry a full cast through multiple takes. Preserve
    # every changing value, but give constant axes just the two end keys.
    # This also keeps a stationary root editable without hundreds of knots.
    channels = (("location", 1), ("rotation_euler", 2))
    animated = {
        path: tuple(
            axis for axis in range(3)
            if any(sample[column][axis] != keys[0][column][axis] for sample in keys)
        )
        for path, column in channels
    }
    start = 0
    for index, (seconds, displacement, angles) in enumerate(keys):
        frame = 1 + round(seconds * FPS)
        if frame <= start or frame > scene.frame_end:
            raise ValueError(f"Out of sequence key {label} at {seconds}")
        obj.location = Vector(pivot) + Vector(displacement)
        obj.rotation_euler = angles
        for path, _ in channels:
            if index in (0, len(keys) - 1) or len(animated[path]) == 3:
                obj.keyframe_insert(data_path=path, frame=frame)
            else:
                for axis in animated[path]:
                    obj.keyframe_insert(data_path=path, index=axis, frame=frame)
        start = frame
    return obj


def gather(name, origin, keys):
    """The feet stay at the origin. Only the vertical folds can shorten.
    The scale is relative to the standing still in which the mesh is saved.
    """
    obj = joint(name, origin, [(t, (0, 0, 0), (0, 0, 0)) for t, _ in keys])
    obj["gathered_hem"] = True
    for t, factor in keys:
        obj.scale.z = factor
        obj.keyframe_insert(data_path="scale", index=2, frame=1 + round(FPS * t))
    return obj


def bind(obj, controller):
    if obj.parent or "anchor" in obj:
        raise ValueError(f"Conflicting parent for {obj.name}")
    obj.parent = controller
    obj.matrix_parent_inverse = Matrix.Translation(-Vector(controller["chapter_pivot"]))
    return obj


def controller(obj):
    p = obj.parent
    while p is not None:
        if "chapter_pivot" in p:
            return p.name
        p = p.parent
    return ""


def sole_marks(scene, names):
    """Measure in the same reference pose used to pack the triangle data."""
    result = []
    for obj in sorted((o for o in scene.objects if "sole_marks" in o), key=lambda o: o.name):
        if obj.type != "MESH" or obj.hide_render:
            raise ValueError(f"Invalid shoe source {obj.name}")
        points = list(obj["sole_marks"])
        if len(points) not in (4, 8):
            raise ValueError(f"Expected one or two heels on {obj.name}")
        for i in range(0, len(points), 4):
            x, y, z, yaw = points[i : i + 4]
            centre = HAND @ (obj.matrix_world @ Vector((x, y, z)))
            axis = HAND @ (obj.matrix_world.to_3x3() @ Vector((math.sin(yaw), -math.cos(yaw), 0)))
            if abs(axis.y) > 0.001 or not 0.77 < axis.length < 1.3:
                raise ValueError(f"Expected a level sole at {obj.name}")
            item = dict(centre=list(centre), forward=[axis.x, axis.z])
            if parent := controller(obj):
                item["track"] = names.index(parent)
            result.append(item)
    if len(result) > 24:
        raise ValueError("Too many nearby foot contacts")
    return result


def bounded_timeline(scene):
    """Two adjoining takes may share a longer cast, with a single hold.
    A free-running sequence or any one lens is still limited to 20 s.
    """
    last = scene.frame_end
    if last <= 1 + 20 * FPS:
        return last >= 2
    spans = sorted(tuple(c["replay_frames"]) for c in scene.objects if "replay_frames" in c)
    return (len(spans) == 2 and spans[0][0] == 1 and spans[1][1] == last
            and spans[0][1] == spans[1][0] and all(0 < b-a <= 20*FPS for a,b in spans))


def rig(scene):
    """Sample rigid joints and explicitly marked, vertically gathered skirts."""
    names = sorted({controller(obj) for obj in scene.objects if obj.type == "MESH" and not obj.hide_render} - {""})
    if not names:
        if "chapter_focus" in scene:
            raise ValueError("Clip without visible meshes")
        return None
    if (
        scene.frame_start != 1
        or not bounded_timeline(scene)
        or scene.render.fps != FPS
        or scene.render.fps_base != 1
        or len(names) > 64
        or not 1 <= scene["chapter_still"] <= scene.frame_end
    ):
        raise ValueError(f"Unsupported clip duration, rate or bone count: {scene.name}")
    scene.frame_set(scene["chapter_still"])
    refs = {name: scene.objects[name].matrix_world.copy() for name in names}
    tracks = {name: dict(name=name, pivot=list(HAND @ refs[name].translation), samples=[]) for name in names}
    for name in names:
        owner = scene.objects[name]
        while owner is not None and "chapter_appearance" not in owner:
            owner = owner.parent
        if owner:
            window = list(owner["chapter_appearance"])
            a, b, c, d = window
            duration = (scene.frame_end - 1) / FPS
            if not (0 <= a <= b < c <= d <= duration and (a < b or a == 0) and (c < d or d == duration)):
                raise ValueError(f"Bad visibility interval: {name}")
            tracks[name]["appearance"] = window
    for frame in range(1, scene.frame_end + 1):
        scene.frame_set(frame)
        for name in names:
            basis = scene.objects[name].matrix_world
            delta = HAND @ basis.to_3x3() @ refs[name].to_3x3().inverted() @ HAND.transposed()
            if scene.objects[name].get("gathered_hem"):
                h = delta[1][1]
                if (
                    scene.objects[name].parent
                    or not 0.22 <= h <= 1.18
                    or (basis.translation - refs[name].translation).length > 1e-5
                ):
                    raise ValueError(f"Unanchored or collapsed hem on {name} at {frame}")
                delta[1][1] = 1
                if any(abs(delta[i][j] - float(i == j)) > 1e-5 for i in range(3) for j in range(3)):
                    raise ValueError(f"Non-vertical cloth transformation on {name} at {frame}")
                tracks[name].setdefault("hemScale", []).append(round(h, 7))
            if scene.objects[name].get("crystal_scale"):
                if (name not in {"Crystal | departure", "Crystal | return"}
                        or scene.get("district") != "crystal_crossing" or "hemScale" in tracks[name]):
                    raise ValueError(f"Unexpected crystal transform on {name}")
                size = delta.col[0].length
                if not 0.067 <= size <= 1.00001:
                    raise ValueError(f"Collapsed or oversized crystal at {frame}")
                delta *= 1 / size
                # Test orthogonality as well as the determinant. Otherwise
                # a sheared parent can silently distort the child's pose.
                gram = delta.transposed() @ delta
                if any(abs(gram[i][j] - float(i == j)) > 1e-5 for i in range(3) for j in range(3)):
                    raise ValueError(f"Distorted crystal on {name} at {frame}")
                tracks[name].setdefault("uniformScale", []).append(round(size, 7))
            scale = delta.to_scale()
            if abs(delta.determinant() - 1) > 0.0001 or any(abs(s - 1) > 0.0001 for s in scale):
                raise ValueError(f"Non-rigid transform on {name} at {frame}")
            rotation = delta.to_quaternion().normalized()
            offset = HAND @ (basis.translation - refs[name].translation)
            data = [*offset, rotation.x, rotation.y, rotation.z, rotation.w]
            if not all(math.isfinite(v) for v in data):
                raise ValueError(f"Non-finite track {name} at {frame}")
            tracks[name]["samples"].append([round(a, 7) for a in data])
    scene.frame_set(scene["chapter_still"])
    data = dict(
        fps=FPS,
        focus=list(HAND @ Vector(scene["chapter_focus"])),
        radius=scene["chapter_radius"],
        still=scene["chapter_still"] - 1,
        tracks=list(tracks.values()),
    )
    ambient = [i for i, name in enumerate(names) if scene.objects[name].get("ambient_cycle")]
    if ambient:
        data["ambientTracks"] = ambient
    if scene.get("district") == "ember_arm":
        chain=("upper -1","lower -1","palm -1","digit -1 1.0","digit -1 1.1","digit -1 1.2")
        data["regrowth"]=[names.index("Oni | "+bone) for bone in chain]
    if marks := sole_marks(scene, names):
        data["soles"] = marks
    return data
