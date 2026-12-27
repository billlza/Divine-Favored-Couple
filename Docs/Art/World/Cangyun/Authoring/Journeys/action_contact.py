"""Check staged contacts against the saved scene, independently of the exporter."""

from contextlib import contextmanager

import numpy as np
from mathutils.bvhtree import BVHTree


@contextmanager
def playback(scene):
    try:
        yield
    finally:
        scene.frame_set(scene["chapter_still"])


def local(obj):
    return np.asarray([(*v.co, 1.0) for v in obj.data.vertices])


def at(obj, points):
    return (points @ np.asarray(obj.matrix_world).T)[:, :3]


def surface(obj, points):
    return BVHTree.FromPolygons(points, [list(p.vertices) for p in obj.data.polygons])


def gate(scene):
    arm = scene.objects["Lin | arm -1"]
    coat = scene.objects["Zhao Ying"]
    prop = scene.objects["Lin | dropped sidearm"]
    bed = scene.objects["Nine skies | gate steps"]
    recipient = surface(coat, at(coat, local(coat)))
    sill = surface(bed, at(bed, local(bed)))
    reach = local(arm)
    model = local(prop)
    gaps = []
    heights = []
    with playback(scene):
        for tick in range(51):
            scene.frame_set(1 + tick)
            positions = at(prop, model)
            point = positions[np.argmin(positions[:, 2])]
            floor = sill.ray_cast((point[0], point[1], 13.2), (0, 0, -1), 3.0)[0]
            if floor is None:
                raise ValueError("The prop is not over a step")
            heights.append(point[2] - floor.z)
        for tick in range(63, 133):
            scene.frame_set(1 + tick)
            points = at(arm, reach)
            if recipient.overlap(surface(arm, points)):
                raise ValueError(f"Lin crosses Zhao's sleeve at {tick / 24:.4f}s")
            if tick in (87, 99):
                gaps.append(min(recipient.find_nearest(p)[3] for p in points))
    if (
        min(heights) < -0.0001
        or heights[0] < 0.5
        or max(heights[35:40]) < 0.03
        or max(heights[i] for i in (34, 40, 50)) > 0.00085
    ):
        raise ValueError(f"Lost the step, first impact or rebound: {heights[33:42]}")
    if len(gaps) != 2 or max(gaps) > 0.00075:
        raise ValueError(f"Lin misses Zhao's sleeve: {gaps}")
    print(f"Gate | held, impact, rebound and rest checked. Touches in mm: {np.asarray(gaps) * 1000}")


def qinling(scene):
    planted = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Planted javelin")]
    shaft = scene.objects.get("Javelin | eighteenth")
    if len(planted) != 17 or not shaft or not shaft.parent or shaft.parent.name != "Javelin | release":
        raise ValueError("Qinling requires seventeen planted spears and a separate thrown shaft")
    halves = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Cloud barge | broken stem")]
    if len(halves) != 2 or {o.parent.name for o in halves} != {
        "Cloud barge | severed side -1",
        "Cloud barge | severed side +1",
    }:
        raise ValueError("Missing separate broken halves of the bow")
    tip = local(shaft)
    index = np.argmax(tip[:, 2])
    with playback(scene):
        scene.frame_set(137)
        target = at(shaft, tip)[index]
        pivots = [np.asarray(obj.parent.matrix_world.translation) for obj in halves]
        if max(np.linalg.norm(p - target) for p in pivots) > 0.011:
            raise ValueError(f"Javelin missed the break point: {target}, {pivots}")
        scene.frame_set(157)
        a, b = [np.asarray(obj.parent.matrix_world.translation) for obj in halves]
        if np.linalg.norm(a - b) < 6.0:
            raise ValueError("The bow failed to separate after the hit")


def verify_action(scene, name):
    if name == "heaven_gate":
        gate(scene)
    elif name == "tiger_spire":
        qinling(scene)
    elif name == "thunder_prison":
        guards = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Thunder guard ")]
        reactions = {o.parent.name for o in guards if o.parent}
        if len(guards) != 36 or reactions != {f"Recoil {i:02d}" for i in range(36)}:
            raise ValueError("The thirty-six generals must each react")
    elif name == "demon_tower":
        phase = []
        for obj in scene.objects:
            if obj.type == "MESH" and obj.name.startswith("Yun | hound"):
                layer = obj.data.uv_layers.active
                uv = np.asarray([corner.uv[:] for corner in layer.data])
                if np.any(np.ptp(uv, axis=0) > 0.0001):
                    raise ValueError("The pull tears a hunter apart")
                phase.append(uv[0, 0])
        count = sum(t < 3.0 for t in phase)
        survivors = sum(t > 7.25 for t in phase)
        if count < 20 or survivors < 20 or count + survivors != len(phase):
            raise ValueError("The first rush must leave an encircling pack")
