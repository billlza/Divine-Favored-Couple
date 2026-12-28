"""Shoe contact and skirt clearance in the interleaved game poses."""

import numpy as np
from mathutils.bvhtree import BVHTree

from book import PathProfile
from drape_checks import check_steps, STEPS
from prop_contact import cloth_poses, moving_meshes
from procession import SIDES, SECTIONS
from tomb_checks import expect


def paving(scene, label):
    m = scene.objects[label]
    return BVHTree.FromPolygons(
        [m.matrix_world @ v.co for v in m.data.vertices], [p.vertices[:] for p in m.data.polygons]
    )


def cast(scene, primary, labels):
    ms, count = moving_meshes(scene, lambda name: name.startswith(labels))
    curve = cloth_poses(scene, ms[primary + " | hem and shoes"], count)
    check_steps(curve[::2], scene.render.fps, STEPS[scene["district"]])
    return ms, count, curve


def travel(p, ms, count, label, path, pavement, *, measure=None, bearing=0.):
    hem = ms[label + " | hem and shoes"]
    chest = ms[label]
    legs = []
    hands = []
    for s in SIDES:
        boot = ms[f"{label} | boot {s}"]
        shin = ms[f"{label} | shin {s:+}"]
        thigh = ms[f"{label} | thigh {s:+}"]
        legs.append((boot, shin, thigh))
        prefix = f"{label} | arm {s:+} | "
        if prefix + "palm" in ms:
            hands.append(tuple(ms[prefix + k] for k in ("palm", "wrist bone", "cuff", "shoulder")))
    actors = [hem, chest, *[piece for side in legs + hands for piece in side]]
    foot_positions = []
    gaps = []
    measured = []
    clearance = []

    def height(m):
        return np.min(m.points[:, 2] - np.interp(m.points[:, 1], p.d, p.z))

    for i in range(count):
        for piece in actors:
            piece.step(i)
        clearance.append(height(hem))
        check = []
        positions = []
        for boot, shin, thigh in legs:
            for section in (boot, shin, thigh):
                expect(section, hem, i)
            expect(boot, shin, i, touching=True)
            expect(shin, thigh, i, touching=True)
            check.append(height(boot))
            centre = boot.points[:SECTIONS].mean(axis=0)
            positions.append(centre)
            if check[-1] < 0.001:
                x, y, z = centre
                ground = pavement.ray_cast((x, y, z + 0.21), (0, 0, -1), 0.41)[0]
                if ground is None or not -0.001 < z - ground.z < 0.021:
                    raise ValueError(f"{label} misses the walkway at {i}/48")
                measured.append(z - ground.z)
        expect(hem, chest, i, touching=True)
        for palm, wrist, cuff, upper in hands:
            for a, b in ((palm, wrist), (wrist, cuff), (cuff, upper), (upper, chest)):
                expect(a, b, i, touching=True)
            for a, b in ((palm, cuff), (palm, chest), (palm, hem), (cuff, chest), (cuff, hem)):
                expect(a, b, i)
        if measure:
            measure(i, actors)
        gaps.append(check)
        foot_positions.append(positions)
    gaps = np.array(gaps)
    if not measured or np.min(gaps) < -0.00004 or np.max(np.min(gaps, axis=1)) > 0.0013 or min(clearance) < 0.003:
        raise ValueError(f"{label}: lost support or grounded cloth: {gaps.min()}, {min(clearance)}")
    # A planted foot must be fixed to its own patch of floor throughout
    # each swing, including the intervening runtime interpolation samples.
    positions = np.array(foot_positions)
    largest = 0.0
    if path.steps == 0:
        largest = np.linalg.norm(positions - positions[0], axis=2).max()
        if gaps.max() > 0.0013:
            raise ValueError(f"{label}: lifted shoe while seated")
    for run in path.runs():
        for beat in range(run.steps + 1):
            start = 2 * (run.start + beat * run.frames)
            end = start + 2 * run.frames
            fixed = beat % 2
            supported = positions[start : end + 1, fixed]
            drift = np.linalg.norm(supported - supported[0], axis=1)
            largest = max(largest, drift.max())
            swing = gaps[start : end + 1, 1 - fixed]
            if not 0.053 < swing.max() < 0.086 or gaps[start : end + 1, fixed].max() > 0.0013:
                raise ValueError(f"{label}: invalid support on beat {beat}")

    if path.rest is not None:
        first, second = path.runs()
        pause = slice(first.finish * 2, second.start * 2 + 1)
        both = positions[pause]
        if gaps[pause].max() > 0.0013 or np.max(np.abs(both - both[0])) > 0.0001:
            raise ValueError(f"{label} shifted during the pause")
    travel = positions[-1, :, :2] - positions[0, :, :2]
    planned = (path.last - path.first) * np.array([-np.sin(bearing), np.cos(bearing)])
    if largest > 0.0001 or not np.allclose(travel, planned, atol=0.008):
        raise ValueError(f"{label}: sliding stance or short walk: {largest} / {travel}")
    print(
        f"{label} | {count} samples, {path.steps} steps, {largest * 1000:.4f} mm slip, "
        f"{min(clearance) * 1000:.2f} mm minimum hem clearance"
    )


def visit(scene):
    from pilgrim import VISITOR, YU

    p = PathProfile(scene["district"])
    ms, count, _ = cast(scene, "Zhang", ("Zhang", "Yuyao"))
    stone = paving(scene, "Yaochi | hill path")
    travel(p, ms, count, "Zhang", VISITOR, stone)
    travel(p, ms, count, "Yuyao", YU, stone)


def grip_index(palm, item):
    return min(range(len(palm.points)), key=lambda i: item.geometry.find_nearest(palm.points[i])[3])


def touch(palm, item, index):
    return item.geometry.find_nearest(palm.points[index])[3]


def reveal(ms, count):
    """Use one measured vertex per contact. A sliding grasp which
    merely swaps the nearest finger during the lift should not pass."""
    from tomb_checks import arm, sleeve
    from movement import FPS

    examiner = [arm(ms, f"Yuyao | arm {s:+}") for s in SIDES]
    bearer = [arm(ms, f"Danyun | arm {s:+}") for s in SIDES]
    vessel, lid, medicine = [ms["Danyun | " + key] for key in ("bronze vessel", "lid", "Hunyuan")]
    fixed = [ms[k] for k in ("Danyun", "Danyun | hem and shoes", "Yuyao", "Yuyao | hem and shoes")]
    grasp = examiner[1][0]
    pieces = [*fixed, *(part for hand in examiner + bearer for part in hand)]
    if medicine.motion is not vessel.motion or lid.motion is None or lid.motion is vessel.motion:
        raise ValueError("The cover must be removable and the pellet must ride in the vessel")
    hold = 345 * 2
    oven = [0.0, 0.0]
    peak = 0.0
    cover_hold = None
    seat = None
    opened = []
    for i in range(count):
        for m in (*pieces, lid, vessel, medicine):
            m.step(i)
        for a, b in ((vessel, lid), (vessel, medicine), (medicine, lid)):
            expect(a, b, i)
        for m in pieces:
            expect(lid, m, i)
            expect(vessel, m, i)
        for parts in examiner:
            sleeve(ms, i, parts, "Yuyao")
            expect(parts[3], parts[1], i, True)
            for other in bearer:
                for a in parts:
                    for b in other:
                        expect(a, b, i)
        if not i:
            pads = [grip_index(hand[0], vessel) for hand in bearer]
            rim = grip_index(lid, vessel)
            seat = grip_index(medicine, vessel)
        if touch(medicine, vessel, seat) > 0.00031:
            raise ValueError(f"Pellet floats above the bowl at {i}/{2 * FPS}")
        for j, (palm, *_) in enumerate(bearer):
            oven[j] = max(oven[j], touch(palm, vessel, pads[j]))
        if i <= hold and touch(lid, vessel, rim) > 0.00057:
            raise ValueError(f"Furnace opens before the examiner grasps it at {i}/{2 * FPS}")
        if i >= hold:
            if i == hold:
                cover_hold = grip_index(grasp, lid)
            peak = max(peak, touch(grasp, lid, cover_hold))
            opened.append(lid.bound[0] - medicine.bound[1])
    if max(oven) > 0.00069 or peak > 0.00117:
        raise ValueError(f"Lost furnace contact: hands {oven}, grip {peak}")
    offsets = np.asarray(opened)
    if offsets[:, 2].max() < 0.136 or offsets[-1, 0] < 0.159:
        raise ValueError("The lid never lifts and moves aside to show the medicine")
    print(
        f"Danyun | {count} samples, support {max(oven) * 1000:.3f} mm, "
        f"Yuyao grip {peak * 1000:.3f} mm, reveal {offsets[-1, 0] * 1000:.1f} mm clear"
    )


def offering(scene):
    from offering import BEARER, GUIDES
    from prop_contact import wrist_pigments

    p = PathProfile(scene["district"])
    ms, count, _ = cast(scene, "Danyun", ("Danyun", "Yuyao", *(g[0] for g in GUIDES)))
    stone = paving(scene, "Yaochi | long gallery")
    for label in ("Danyun", "Yuyao"):
        wrist_pigments(scene, label + " | arm")
    camera = next(obj for obj in scene.objects if obj.get("replay") == "yaochi_elixir.procession")
    hold = camera["replay_frames"][1] - scene.frame_start
    for label, path, *_ in (("Danyun", BEARER), *GUIDES):
        approach, departure = path.runs()
        if not approach.finish < hold < departure.start:
            raise ValueError(f"{label} pauses before both boots are planted")
        travel(p, ms, count, label, path, stone)
    reveal(ms, count)
