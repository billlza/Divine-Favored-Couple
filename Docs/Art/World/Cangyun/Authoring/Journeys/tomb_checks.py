"""Packed-pose contact checks for the petition, flight and flash step."""

from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
import numpy as np

from movement import controller, rig, FPS
from prop_contact import MotionSurface, moving_meshes
from sect_checks import attached, jaw
from sword_rider import HIT, HEIGHT
from petition import HALL, BREAK

FOOT = "Tomb | Chen | leg +1 | boot"
HEM = "Rider | hem and shoes"
BLADE = "Sword tomb | carried blade"


def subframes(track, first, last, steps):
    """Linear travel and shortest-arc rotation, evaluated at gameplay times."""
    if "hemScale" in track:
        raise ValueError("Expected rigid contact surfaces")
    rows = np.array(track["samples"][first : last + 1])
    q = [Quaternion((w, x, y, z)).normalized() for x, y, z, w in rows[:, 3:]]
    rotation = np.array(
        [q[i].slerp(q[i + 1], j / steps).to_matrix() for i in range(len(rows) - 1) for j in range(steps)]
        + [q[-1].to_matrix()]
    )
    travel = rows[:, :3]
    v = np.arange(steps) / steps
    centre = (travel[:-1, None, :] + np.diff(travel, axis=0)[:, None, :] * v[None, :, None]).reshape((-1, 3))
    pivot = np.array(track["pivot"])
    return rotation, np.vstack((centre, travel[-1])) + pivot - rotation @ pivot


def impact(scene):
    # Boot toe almost tangent to the sloping fabric. Check *between*
    # the usual half-frame samples too, including through the reversal.
    step = 16
    hit = round(HIT * FPS)
    first, last = hit - 7, hit + 7
    parts = (FOOT, HEM, BLADE, "Tomb | Chen | sleeve +1", "Tomb | Chen | leg +1 | shin")
    names = {controller(scene.objects[n]) for n in parts}
    fine = {t["name"]: subframes(t, first, last, step) for t in rig(scene)["tracks"] if t["name"] in names}
    toe, cloth, blade, sleeve, shin = [MotionSurface(scene.objects[name], fine) for name in parts]
    count = (last - first) * step + 1
    for i in range(count):
        for part in (toe, cloth, blade, sleeve, shin):
            part.step(i)
        if blade.bound[0][2] < HEIGHT or any(blade.crosses(limb) for limb in (sleeve, toe, shin)):
            raise ValueError(f"Sword intersects landing or attacker at {(first * step + i) / (step * FPS):.5f}s")
        if toe.crosses(cloth):
            raise ValueError(f"Boot enters coat at {(first * step + i) / (step * FPS):.5f}s")
        if i == (hit - first) * step:

            def meets(distance):
                return bool(BVHTree.FromPolygons(toe.points + [0, distance, 0], toe.faces).overlap(cloth.geometry))

            low, high = 0, 0.002
            if not meets(high):
                raise ValueError("Missed kick at peak extension")
            for _ in range(9):
                mid = (low + high) / 2
                if meets(mid):
                    high = mid
                else:
                    low = mid
            print(f"Sword tomb | {count} poses at {FPS * step} Hz, boot travel to coat {1000 * high:.3f} mm")


def expect(x, y, tick, touching=False):
    if x.crosses(y) != touching:
        problem = "left" if touching else "crossed"
        raise ValueError(f"{x.name} {problem} {y.name} at {tick}/48")


def gap(a, b):
    return min(b.geometry.find_nearest(p)[3] for p in a.points)


def arm(ms, key):
    return tuple(ms[f"{key} | {part}"] for part in ("palm", "cuff", "shoulder", "wrist bone"))


def sleeve(ms, tick, parts, torso):
    palm, cuff, upper, wrist = parts
    coat = ms[torso]
    hem = ms[f"{torso} | hem and shoes"]
    for a, b in ((palm, cuff), (palm, coat), (palm, hem), (cuff, hem), (cuff, coat)):
        expect(a, b, tick)
    for a, b in ((wrist, palm), (cuff, upper), (upper, coat)):
        expect(a, b, tick, True)


def request(ms):
    """Knees stay on the dais while the backs, gaze, wrists and fingers move."""
    names = ("Duan Feng", "Xu An", "Zhen He")
    group = [m for k, m in ms.items() if k.startswith(("Su", *names))]
    elbows = [arm(ms, f"Duan Feng | {label}") for label in ("near", "far")]
    fingers = [[ms[f"Duan Feng | near | digit {i} | {part}"] for part in ("first", "fold")] for i in range(5)]
    near, far = (e[0] for e in elbows)
    students = [ms[f"{n} | visage"] for n in names]
    rest = [ms[f"{n} | hem and shoes"] for n in names]
    heights, grip = [], []
    for i in range(round(BREAK * 48) + 1):
        for m in group:
            m.step(i)
        for m in rest:
            if not -0.0002 <= m.bound[0][2] - HALL <= 0.001:
                raise ValueError(f"{m.name} fails to kneel at {i}/48")
        heights.append([m.points[:, 2].mean() for m in students])
        attached(ms, i)
        for parts in elbows:
            sleeve(ms, i, parts, "Duan Feng")
        for j, (base, tip) in enumerate(fingers):
            expect(base, tip, i, True)
            expect(base, near, i, True)
            for item in (near, far, rest[0]):
                expect(tip, item, i)
            for pair in fingers[:j]:
                for digit in pair:
                    expect(base, digit, i)
                    expect(tip, digit, i)
        if i in (0, 48 * 4, 48 * 6):
            grip.append(gap(fingers[0][1], near))
    y = np.array(heights)
    if np.any(y[0] - y[:97].min(axis=0) < 0.02) or np.any(y[144] - y[:97].min(axis=0) < 0.02):
        raise ValueError("One or more students failed to bow and recover")
    if min(grip[:2]) < 0.012 or grip[2] > 0.006 or y[144, 0] - y[-1, 0] < 0.05:
        raise ValueError(f"Expected delayed clench and lowered head after Su speaks: {grip}")
    print(
        f"Sword tomb | {len(heights)} court poses, index-to-palm gap {grip[0] * 1000:.2f} to {grip[2] * 1000:.2f} mm"
    )


def approach(ms, total):
    rider = [m for k, m in ms.items() if k.startswith(("Rider", "Sword tomb | carried"))]
    traveller = [m for k, m in ms.items() if k.startswith("Tomb | Chen")]
    shoes = [m for m in traveller if m.name.endswith("boot")]
    blade = ms[BLADE]
    if len(shoes) != 2:
        raise ValueError("Both feet must be present for the flash step")
    for side in (-1, 1):
        boot = ms[f"Rider | boot {side}"]
        if (
            blade.motion is None
            or boot.motion is not blade.motion
            or gap(boot, blade) > 0.001
            or boot.crosses(blade)
        ):
            raise ValueError(f"{boot.name} must rest on the blade during flight")
    arms = [arm(ms, f"Rider | arm {s:+}") for s in (-1, 1)]
    head = ms["Rider | visage"]
    locks = ms["Rider | Combed hair"]
    adornments = [ms["Rider | " + part] for part in ("Swept locks and side hair", "crown", "beard", "moustache")]
    jump, height, stroke, motion = [], [], [], []
    for i in range(round((BREAK - 0.333) * 48), total):
        for m in (*rider, *traveller):
            m.step(i)
        for mesh in traveller:
            if mesh.bound[0][2] < HEIGHT - 0.001:
                raise ValueError(f"{mesh.name} below the landing at {i}/48")
            for other in rider:
                expect(mesh, other, i)
        if min(m.bound[0][2] for m in shoes) > HEIGHT + 0.007:
            jump.append(i)
        if blade.bound[0][2] < HEIGHT:
            raise ValueError(f"Blade touching the ground at {i}/48")
        for parts in arms:
            sleeve(ms, i, parts, "Rider")
            palm, cuff, upper, _ = parts
            for piece in (head, locks):
                expect(palm, piece, i)
                expect(cuff, piece, i)
            expect(upper, head, i)
            for piece in adornments:
                expect(palm, piece, i)
        if 17.17 <= i / 48 <= 18.333:
            stroke.append(gap(arms[1][0], locks))
        height.append(ms[FOOT].bound[0][2] - HEIGHT)
        motion.append((head.points.mean(axis=0), ms[HEM].points.mean(axis=0)))
    if not (
        jump
        and 12.28 < jump[0] / 48 < 12.38
        and 12.7 < jump[-1] / 48 < 12.81
        and len(jump) == jump[-1] - jump[0] + 1
    ):
        raise ValueError("Expected a single jump during the flash step")
    if max(height) < 1.1 or max(stroke) > 0.002:
        raise ValueError(f"Incomplete kick or missing scratch: {max(height)} m, {max(stroke)} m")
    head, hem = np.array(motion).transpose(1, 0, 2)
    lean = head[:, 1] - hem[:, 1]
    if np.ptp(hem[:, 1]) < 7 or lean.max() < 0.62 or lean[-1] > -0.1:
        raise ValueError(f"Missing approach, recoil or turn: {lean.min()}..{lean.max()}")
    print(
        f"Sword tomb | {len(height)} flight poses, heel lift {max(height):.3f} m, finger–hair gap {1000 * max(stroke):.2f} mm"
    )


def encounter(scene):
    jaw(scene)
    ms, n = moving_meshes(
        scene,
        lambda name: (
            name.startswith(
                ("Su | ", "Duan Feng", "Xu An", "Zhen He", "Rider", "Sword tomb | carried", "Tomb | Chen")
            )
            or name == "Su"
        ),
    )
    request(ms)
    approach(ms, n)
    impact(scene)
