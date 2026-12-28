"""Check the two real shoe soles and follow all three skinned figures at 48 Hz."""

from math import sqrt

import bpy
import numpy as np
from book import BASIS
from hanging_sleeve import hanging_sleeve
from inspections import inspections
from mathutils import Vector
from prop_contact import moving_meshes, seat
from replay_camera import takes


def moon_rays(scene, light):
    still = next(k for k in inspections(scene) if k["note"] == "silent_peak.moon")
    take = next(item for item in takes(scene) if item["note"] == "silent_peak.stillness")
    samples = take["samples"]
    views = [(*still["eye"], *still["target"], still["fieldOfView"]), samples[83], samples[-2]]
    frames = (scene["chapter_still"], 199 + 83, scene.frame_end - 1)
    inspect_disc(scene, light, views, frames)


def inspect_disc(scene, light, views, frames, *, subject="Moon", radius=.0371):
    # The shader radius is a sine. On the plane perpendicular to
    # the light direction, the same angular radius uses a tangent.
    slope = radius / sqrt(1.0 - radius * radius)
    sky = Vector(BASIS.T @ np.array(light)).normalized()
    east = sky.cross(Vector((0.0, 0.0, 1.0))).normalized()
    vertical = east.cross(sky)
    count = 0
    try:
        for k, (sample, frame) in enumerate(zip(views, frames, strict=True)):
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            eye = Vector(BASIS.T @ np.array(sample[:3]))
            aim = Vector(BASIS.T @ np.array(sample[3:6]))
            forward = (aim - eye).normalized()
            right = forward.cross(Vector((0.0, 0.0, 1.0))).normalized()
            up = right.cross(forward)
            for i in range(17):
                t = i * np.pi / 8
                ray = (
                    sky + (slope if i < 16 else 0.0) * (east * float(np.cos(t)) + vertical * float(np.sin(t)))
                ).normalized()
                half_h = ray.dot(forward) * np.tan(np.radians(sample[6] * 0.5))
                if half_h <= 0.0 or abs(right.dot(ray)) > 1.6 * half_h or abs(up.dot(ray)) > half_h:
                    raise ValueError(f"{subject} out of frame at lens {k}, ray {i}")
                hit, xyz, _, _, obj, _ = scene.ray_cast(graph, eye, ray, distance=660.0)
                if hit:
                    raise ValueError(f"{subject} behind {obj.name} at {xyz} in lens {k}, ray {i}")
                count += 1
    finally:
        scene.frame_set(scene["chapter_still"])
    print(f"{subject}: {len(views)} lenses, {count} unobstructed rays", flush=True)


def steps(parts, count):
    stone = parts["Pass | knoll"]
    runs = []
    for side in (1, -1):
        sole = parts[f"Chen | leg {side} | shoe"]
        positions = []
        for t in range(count):
            sole.step(t)
            positions.append(sole.points[sole.rest[:, 1].argmin()])
        positions = np.asarray(positions)
        height = positions[:, 2] - 23.671
        transfer = np.flatnonzero(height > 0.00037)
        if not len(transfer) or transfer[-1] - transfer[0] + 1 != len(transfer):
            raise ValueError(f"Expected one transfer for {sole.name}")
        a, b = transfer[0], transfer[-1]
        if not 0.06 < max(height) < 0.073 or min(height) < 0.0001 or not 62 < a < b < 121:
            raise ValueError(f"Invalid swing for {sole.name}: {a}..{b}/48")
        if (
            np.abs(positions[:a] - positions[0]).max() > 0.0001
            or np.abs(positions[b + 1 :] - positions[-1]).max() > 0.0001
        ):
            raise ValueError(f"Foot continued moving after landing: {sole.name}")
        for t in (0, b + 1):
            sole.step(t)
            seat(sole.points, stone, sole.name)
        runs.append((a, b, positions[-1, 1] - positions[0, 1]))
    if not runs[0][1] < runs[1][0] or not np.allclose([r[2] for r in runs], [0.4685, 0.937], atol=0.0002):
        raise ValueError(f"Wrong order or reach of the two steps: {runs}")
    print("Footfalls: two distinct transfers, no third gather", [(int(a), int(b)) for a, b, _ in runs], flush=True)


def observe_arrival(parts, actor, count):
    eyes = parts["Chen | Hazel eye"]
    pupil = parts["Luo | Hazel eye"]
    boot = parts["Luo | boot 1"]
    watch = actor.index["head"]
    paths = []
    for i in range(round(8.25 * 48), count):
        for piece in (eyes, pupil, boot):
            piece.step(i)
        sole = boot.points.mean(0)
        gaze = actor.place(actor.world[i, watch, :3, 3])
        other = eyes.points.mean(0)
        target = pupil.points.mean(0)
        if min(np.linalg.norm(target[:2] - p[:2]) for p in (gaze, other)) <= 15.0:
            raise ValueError(f"Arrival too close at {i}/48")
        if i >= 531:
            sight = actor.skin[i, watch, :3, :3] @ np.array([0.0, 0.0, -1.0]) @ actor.axes
            line = target - gaze
            if sight @ line < 0.985 * np.linalg.norm(line) * np.linalg.norm(sight):
                raise ValueError(f"Lost Luo at {i}/48")
        paths.append(sole)
    path = np.array(paths)
    if (
        path[:, 2].min() < 29.83
        or np.ptp(path[-7 * 48 :], axis=0).max() > 0.0002
        or np.linalg.norm(path[0] - path[-1]) < 7.11
    ):
        raise ValueError("The aerial figure must arrive and hold above the valley")
    print("Moon: arrival and hover, both horizontal distances >15 m", flush=True)


def wrist(actor):
    sleeve = actor.surface("sleeve_R")
    arms = actor.surface("Forearms")
    fingertip = arms.bones[:, 0] == actor.index["index_2_R"]
    face = actor.surface("Qingran complexion")
    fringe = actor.surface("Swept forelocks")
    corner = sleeve.rest[:, 1].argmin()
    gaps = []
    falls = []
    track = []
    for i, m in enumerate(actor.skin):
        h = arms.skin(m)
        cloth = hanging_sleeve(actor, i, sleeve.skin(m), temple=True)
        track.append(cloth[corner])
        hand = arms.geometry(h)
        panel = sleeve.geometry(cloth)
        if panel.overlap(hand):
            raise ValueError(f"Elbow or wrist through silk at {i}/48")
        # The same skinned surface covers the face, neck and shoulders.
        f = face.skin(m)
        visible = face.geometry(f)
        if visible.overlap(hand) or visible.overlap(panel):
            raise ValueError(f"Sleeve or hand through skin at {i}/48")
        if h[:, 1].max() > 1.39 and fringe.geometry(fringe.skin(m)).overlap(hand):
            raise ValueError(f"Fingertips through bangs at {i}/48")
        if 77 <= i <= 205:
            gaps.append(min(visible.find_nearest(pt)[3] for pt in h[fingertip]))
            falls.append(actor.world[i, actor.index["hand_R"], 1, 3] - cloth[corner, 1])
    if min(gaps) < 0.006 or max(gaps) > 0.018 or not 0.227 < min(falls) <= max(falls) < 0.361:
        raise ValueError(f"Lost eyelash gesture {min(gaps)}..{max(gaps)}, drop {min(falls)}..{max(falls)}")
    if np.linalg.norm(np.diff(track, axis=0), axis=1).max() > 0.041:
        raise ValueError("Sleeve flipped between frames")
    print(
        f"Temple: {len(track)} poses, fingertip gap {min(gaps) * 1000:.2f}..{max(gaps) * 1000:.2f} mm, "
        f"cuff fall {min(falls) * 1000:.1f}..{max(falls) * 1000:.1f} mm",
        flush=True,
    )


def check_peak(scene, actor, clip, light):
    moon_rays(scene, light)
    parts, n = moving_meshes(
        scene,
        lambda k: k.startswith(("Chen | leg", "Chen | Hazel", "Luo | Hazel", "Luo | boot")) or k == "Pass | knoll",
        motion=clip,
    )
    if n != 961 or n != len(actor.skin):
        raise ValueError("Expected the full approach and pause")
    steps(parts, n)
    observe_arrival(parts, actor, n)
    wrist(actor)
