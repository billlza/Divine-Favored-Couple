"""Reopen the authored performance and reconstruct the renderer's half ticks."""

import numpy as np

from piper import AT_LIP, BREAK
from tomb_checks import expect
from prop_contact import moving_meshes


def flute(ms, count):
    tube, face = ms["Qionghua | bamboo"], ms["Qionghua | visage"]
    torso = ms["Qionghua"]
    skirt = ms["Qionghua | hem and shoes"]
    # Use actual lip vertices, not the neck pivot or the controller's
    # nominal stop. Probe the fitted face in its local modelling frame.
    import bpy

    mesh = bpy.context.scene.objects[face.name].data
    lips = [
        i for i, v in enumerate(mesh.vertices) if abs(v.co.x) < 0.024 and 1.493 < v.co.z < 1.517 and v.co.y < -0.105
    ]
    if len(lips) < 80:
        raise ValueError("The lower lip cannot be measured")
    players = []
    for side in (-1, 1):
        label = f"Qionghua | arm {side}"
        hand = ms[f"Qionghua | hand {side}"]
        cuff, upper, wrist = (ms[label + " | " + k] for k in ("cuff", "shoulder", "wrist bone"))
        digits = [ms[f"Qionghua | finger {side}.{j}"] for j in range(4)]
        players.append((hand, cuff, upper, wrist, digits))
    pieces = [tube, face, torso, skirt]
    for hand, cuff, upper, wrist, digits in players:
        pieces.extend((hand, cuff, upper, wrist, *digits))

    seated = []
    reaches = []
    for tick in range(count):
        for m in pieces:
            m.step(tick)
        expect(tube, face, tick)
        expect(tube, torso, tick)
        for hand, cuff, upper, wrist, digits in players:
            for part in (tube, hand, face):
                expect(part, cuff, tick)
                expect(part, upper, tick)
            expect(wrist, tube, tick)
            expect(wrist, hand, tick, True)
            expect(cuff, upper, tick, True)
            expect(wrist, cuff, tick, True)
            expect(upper, torso, tick, True)
            for part in (torso, skirt):
                for link in (cuff, hand, wrist):
                    expect(link, part, tick)
            expect(hand, face, tick)
            expect(wrist, face, tick)
            for digit in digits:
                expect(digit, hand, tick, True)
                expect(digit, face, tick)
        if AT_LIP <= tick / 48 <= BREAK:
            seated.append(min(tube.geometry.find_nearest(p)[3] for p in face.points[lips]))
        if tick % 4 == 0:
            reaches.append(
                [
                    min(tube.geometry.find_nearest(p)[3] for p in finger.points)
                    for *_, digits in players
                    for finger in digits[:3]
                ]
            )
    if len(seated) < 6 * 48 or max(seated) > 0.0013:
        raise ValueError("The flute must stay at the lower lip throughout the challenge")
    contact = np.array(reaches)
    if contact.min(axis=0).max() > 0.0012 or contact.max(axis=0)[[0, 3, 5]].max() > 0.0013:
        raise ValueError("A supporting fingertip floats off the flute")
    if contact.max(axis=0)[[1, 2, 4]].min() < 0.01:
        raise ValueError("The moving fingertips no longer uncover the stops")
    print(
        f"Lingxi | {count} poses, lip gap at most {max(seated) * 1000:.3f} mm, "
        f"three lifted fingers and three resting contacts",
        flush=True,
    )


def held_blade(ms, count, label, floor):
    """Reconstruct both complete arm chains before measuring the blade tip."""
    def mesh(s):
        return ms[label + " | " + s]

    blade, grip, face, chest, hand = map(mesh, ["sword", "grip", "visage", "chest", "supporting | fingers"])
    arms = [
        tuple(mesh(prefix + k) for k in ("upper", "forearm", "forearm | wrist skin"))
        for prefix in ("", "supporting | ")
    ]
    legs = [mesh(f"leg {s} | {k}") for s in (-1, 1) for k in ("thigh", "shin")]
    pieces = [blade, grip, face, chest, hand, *arms[0], *arms[1], *legs]
    tip = []
    for tick in range(count):
        for part in pieces:
            part.step(tick)
        if blade.bound[0][2] < floor + 0.05:
            raise ValueError(f"Blade on the ground at {tick}/48")
        for obj in (face, chest, hand, *legs, *arms[0], *arms[1]):
            expect(blade, obj, tick)
        # A positive gap at the polished guard avoids piercing the palm.
        # The fingers and hilt are rigidly bound to the same track.
        if tick == 0:

            def closest(part):
                return min(blade.geometry.find_nearest(v)[3] for v in part.points)

            if not 0 < closest(grip) < 0.001 or not 0 < closest(hand) < 0.0021:
                raise ValueError("The sword is not resting inside both hands")
        for (upper, lower, skin), palm in zip(arms, (grip, hand), strict=True):
            for a, b in ((upper, chest), (lower, upper), (lower, skin), (skin, palm)):
                expect(a, b, tick, True)
            for piece in (lower, palm, skin):
                for part in (chest, face, *legs):
                    expect(piece, part, tick)
        for a in (grip, *arms[0]):
            for b in (hand, *arms[1]):
                expect(a, b, tick)
        tip.append(blade.points[-10:].mean(0))
    return np.asarray(tip)


def sword(ms, count):
    from wind_cut import NAME, READY
    from piper import FLOOR
    from spectral_host import CENTRE, LAUNCH
    from movement import FPS

    tip = held_blade(ms, count, NAME, FLOOR)
    rest = np.linalg.norm(tip[: int((READY - 0.4) * 48)] - tip[0], axis=1).max()
    if rest > 0.0001:
        raise ValueError(f"Chen moved the blade {rest:.6f} m before his reply")
    # The wave originates at a point on the measured tip, not at an
    # independently authored mark. It reaches the cloud on the cut tick.
    if len(ms["Blade | wave 0"].points) == 0:
        raise ValueError("The wave is missing")
    source = ms["Blade | wave 0"]
    far = ms["Blade | wave 3"]
    source.step(LAUNCH * 2)
    far.step(round(BREAK * FPS * 2))
    for edge, target in ((source, tip[LAUNCH * 2]), (far, np.array(CENTRE))):
        point = edge.points[21 * 8 : 22 * 8].mean(0)
        if np.linalg.norm(point - target) > 0.001:
            raise ValueError(f"Detached edge on {edge.name}")
    speed = 48 * np.linalg.norm(np.diff(tip, axis=0), axis=1)
    strokes = np.flatnonzero(speed > 11.0)
    if not (len(strokes) > 1 and strokes[0] <= 2 * LAUNCH <= strokes[-1] and strokes[-1] - strokes[0] < 22):
        raise ValueError(f"Expected one fast cut at frame {LAUNCH}")
    print(f"Lingxi | {count} sword poses, peak at {np.argmax(speed) / 48:.3f}s", flush=True)


def hosts(ms, count, plane):
    from spectral_host import CENTRE, WINGS

    # A shared plane controls both the Metal cloud and the ranks. Their
    # opposition must widen on screen before they fade from the scene.
    axis = np.array(plane[:3])
    if abs(np.linalg.norm(axis) - 1) > 0.00001 or abs(plane[3] - BREAK) > 0.00001:
        raise ValueError("Invalid rift")
    for side in (-1, 1):
        for tier in range(WINGS):
            group = ms[f"Host | {tier} | {side}"]

            def measure(t):
                group.step(round(t * 48))
                return np.mean(group.points - np.array(CENTRE), axis=0).dot(axis) * side

            before = measure(BREAK)
            if before <= 0 or measure(BREAK + 1.33) - before < 3.7:
                raise ValueError(f"{group.name} failed to break ranks")


def verify_storm(scene):
    prefixes = ("Qionghua", "Chen | Lingxi", "Blade | wave", "Host | ")
    meshes, count = moving_meshes(scene, lambda name: name.startswith(prefixes))
    hosts(meshes, count, scene["cut_plane"])
    sword(meshes, count)
    flute(meshes, count)
