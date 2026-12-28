"""The support foot, scuff and tablet in the saved animation."""

import numpy as np

from book import BASIS, PathProfile
from muted_jade import ASIDE, TIP
from procession_checks import cast, grip_index, paving, touch, travel
from replay_camera import takes
from tomb_checks import expect
from vision_checks import frame_distance


def verify_call(scene):
    profile = PathProfile(scene["district"])
    meshes, count, weights = cast(scene, "Ziping", ("Ziping",))
    floor = paving(scene, "Bank | slate spillway")
    palm = meshes["Ziping | arm -1 | palm"]
    tablet = meshes[TIP]
    visage = meshes["Ziping | visage"]
    boots = [meshes[f"Ziping | boot {i}"] for i in (-1, 1)]
    idx = grip_index(palm, tablet)
    gaps = []
    centres = []
    toes = []

    def sample(i, body):
        tablet.step(i)
        visage.step(i)
        for part in (*body, visage):
            expect(tablet, part, i)
        gaps.append(touch(palm, tablet, idx))
        centres.append(tablet.points.mean(axis=0))
        toes.append([boot.points.mean(axis=0) for boot in boots])
        if i > ASIDE.finish * 2:
            for boot in boots:
                level = profile.elevation(ASIDE.last)
                if abs(boot.points[:, 2].min() - level - 0.00042) > 0.00004:
                    raise ValueError(f"The scuff lost the stone at {i}/48")

    travel(profile, meshes, count, "Ziping", ASIDE, floor, measure=sample)
    soles = np.array(toes)[2 * ASIDE.finish :]
    if (
        np.ptp(soles[:, 0], axis=0).max() > 0.00004
        or not 0.09 < np.ptp(soles[:, 1, 1]) < 0.133
        or weights[2 * ASIDE.finish + 3 :].any()
    ):
        raise ValueError("Wrong foot rubs the ground or the robe never settles")
    if max(gaps) > 0.00093 or np.ptp(gaps) > 0.000019:
        raise ValueError("Unsupported receiver")
    camera = np.array(takes(scene)[0]["samples"])
    position = frame_distance(camera, np.array(centres)[::2] @ BASIS.T)
    boot = frame_distance(camera, np.array(toes)[::2, 1] @ BASIS.T)
    print(
        f"Jade | max gap {max(gaps) * 1000:.4f} mm, drift {np.ptp(gaps) * 1000:.4f} mm, right foot {np.ptp(soles[:, 1, 1]) * 1000:.3f} mm"
    )
    print("Focus", position[235:244].max(), position[365:375].max(), boot[310:337].max())
    if max(position[235:244].max(), position[365:375].max(), boot[310:337].max()) > 0.69:
        raise ValueError("Lost the receiver or the nervous foot")
