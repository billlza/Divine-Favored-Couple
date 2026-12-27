"""The reverse sight line is the puppet's view of the same street.
Verify all six figures, both moving props and the foot plants on reopening.
"""

import bpy
from math import tan
import numpy as np
from mathutils import Vector

from prop_contact import moving_meshes
from watchers import FLOOR


def sightings(scene):
    lens = scene.objects["Study | dead_site.mist"]
    eye = lens.location
    people = ["Chen", "Lin"] + [f"Outside | bystander {i}" for i in range(4)]
    # Which figures the camera sees is a property of their poses too.
    # Check the opening, holds, changes of stance and the final frame.
    parts = [scene.objects[name + " | face"] for name in people]
    centres = [Vector(np.mean([v.co[:] for v in head.data.vertices], axis=0)) for head in parts]
    end = scene.frame_end
    reach = tan(lens.data.angle_y / 2)
    ticks = sorted(set([*range(1 + 220, end, 5), end]))
    try:
        for frame in ticks:
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            for name, obj, centre in zip(people, parts, centres, strict=True):
                target = obj.matrix_world @ centre
                ray = target - eye
                r = lens.matrix_world.inverted() @ target
                if r.z >= 0 or abs(r.y) >= -r.z * reach or abs(r.x) >= -r.z * reach * 1.45:
                    raise ValueError(f"Outside the eye at {frame}: {name}")
                hit, _, _, _, surface, _ = scene.ray_cast(graph, eye, ray.normalized(), distance=ray.length + 0.171)
                if not hit or surface != obj:
                    owner = surface.name if surface else "no surface"
                    raise ValueError(f"At {frame} {owner} hides {name}")
    finally:
        scene.frame_set(scene["chapter_still"])
    print(f"Site | {len(ticks) * len(people)} clear sight lines, six faces")


def search(scene):
    sightings(scene)
    meshes, count = moving_meshes(scene, lambda name: name.startswith(("Chen |", "Lin |")))
    for name, label in (("Chen", "inspection lamp"), ("Lin", "two metre spear")):
        group = {k: v for k, v in meshes.items() if k.startswith(name + " |")}
        shoes = [group[name + f" | leg {side:+} | shoe"] for side in (-1, 1)]
        prop = group[f"{name} | {label}"]
        palm = group[name + " | grip"]
        if prop.motion is None or palm.motion is not prop.motion:
            raise ValueError(f"{label}: grip detached from wrist")
        gap = min(prop.geometry.find_nearest(v)[3] for v in palm.points)
        if gap > 0.001:
            raise ValueError(f"{label} floats above the palm")
        if name == "Lin":
            # The end profiles are centred on the shaft axis. Use the
            # furthest axial projection, independent of the current pose.
            p = prop.points
            axis = p[np.argmax(np.linalg.norm(p - p[0], axis=1))] - p[0]
            axis = axis / np.linalg.norm(axis)
            length = np.ptp(p @ axis)
            if abs(length - 2) > 0.001:
                raise ValueError(f"Expected a two metre spear, got {length:.4f}")
        track = []
        for i in range(count):
            for item in group.values():
                item.step(i)
            track.append([item.points.mean(axis=0) for item in shoes])
            planted = min(item.bound[0][2] for item in shoes)
            if not -0.0001 <= planted - FLOOR < 0.005:
                raise ValueError(f"{name}: soles at {planted - FLOOR} m from floor")
            for item in group.values():
                if item is prop or item is palm:
                    continue
                if prop.crosses(item):
                    raise ValueError(f"{item.name} crosses {label} at {i}/48")
        stride = np.asarray(track)
        skate = np.linalg.norm(np.diff(stride, axis=0), axis=2).min(axis=1).max()
        if skate > 0.004 or np.min(stride[-1, :, 1] - stride[0, :, 1]) < 9.93:
            raise ValueError(f"Incorrect ground contact for {name}")
        print(f"{name} | {count} poses, grip {1000 * gap:.2f} mm, plant drift {1000 * skate:.2f} mm")
