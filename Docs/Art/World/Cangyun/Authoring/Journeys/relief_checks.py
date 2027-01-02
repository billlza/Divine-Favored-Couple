"""Verify each half tick, including the hand resting on the raised seam."""


from baiyu_relief import CHEST, LOOK
from movement import FPS
from procession_checks import grip_index, touch
from prop_contact import bind_exported_pair, moving_meshes


def contemplate(scene, clip, manifest):
    glass = "Search | mirror and hook"
    actors, count = moving_meshes(
        scene, lambda key: key.startswith("Baiyu") or key == glass, motion=clip
    )
    mirror = actors.pop(glass)
    left = actors["Baiyu | arm -1 | palm"]
    right = actors["Baiyu | arm +1 | palm"]
    chest = actors["Baiyu"]
    if count != 961 or mirror.motion is None or mirror.motion is not left.motion:
        raise ValueError("Detached Yang mirror")
    grip = touch(left, mirror, grip_index(left, mirror))
    if not 0.0001 < grip < 0.00091:
        raise ValueError(f"Fingers lost the mirror handle: {grip}")
    bind_exported_pair(scene, actors["Baiyu | visage"], manifest["expression"], count, ("Speak", "Smile"))
    height, rest = [], []
    for tick in range(count):
        mirror.step(tick)
        right.step(tick)
        for name, mesh in actors.items():
            if mesh is not right:
                mesh.step(tick)
            if mirror.crosses(mesh) or (not name.startswith("Baiyu | arm +1") and right.crosses(mesh)):
                raise ValueError(f"Baiyu: crossing with {name} at {tick}/48")
        height.append(mirror.points.mean(0)[2])
        t = tick / (2 * FPS)
        if CHEST[0] <= t <= CHEST[1]:
            rest.append(min(min(chest.geometry.find_nearest(v)[3] for v in right.points),
                            min(right.geometry.find_nearest(v)[3] for v in chest.points)))
    low, high = round(LOOK[0] * 2 * FPS), round(LOOK[1] * 2 * FPS)
    if (len(rest) < 20 or min(rest) < 0.0001 or max(rest) > 0.00091
            or min(height[low:high]) < height[0] + 0.29 or abs(height[-1] - height[0]) > 0.001):
        raise ValueError("Missing hand contact, mirror lift or return")
    print(f"  Lingxi: {count} poses, hold {grip * 1000:.3f} mm, "
          f"palm {min(rest) * 1000:.3f}–{max(rest) * 1000:.3f} mm")
