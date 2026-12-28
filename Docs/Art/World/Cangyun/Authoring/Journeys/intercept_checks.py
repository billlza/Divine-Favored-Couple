"""Read the two performers back from the saved rig including half frames."""

import numpy as np
from book import BASIS
from intercept_actors import END, PAUSE
from movement import FPS
from prop_contact import moving_meshes, seat, shape_poses


def check_report(scene, clip):
    labels = (
        "Courier | visage",
        "Daliang | visage",
        "Print shop | floor",
        "Daliang | beard",
        "Daliang | whiskers 1",
        "Daliang | whiskers -1",
    )
    soles = tuple(k for s in (-1, 1) for k in (f"Courier | leg {s} | shoe", f"Daliang | boot {s}"))
    parts, count = moving_meshes(
        scene,
        lambda k: k in labels + soles or k.startswith(("Daliang | Upper eyelid", "Daliang | Lower eyelid")),
        motion=clip,
    )
    rate = 2 * FPS
    if count != 1 + round(END * rate):
        raise ValueError("Incomplete encounter")
    jaw = parts["Daliang | visage"]
    listener = shape_poses(scene, jaw, count, ("Speak", "Smile"))
    speaker = shape_poses(scene, parts["Courier | visage"], count, ("Speak", "Resolve"))
    # Keep the report, the question and the confirmation on separate beats.
    if (
        np.any(np.minimum(listener[:, 0], speaker[:, 0]) > 1e-5)
        or min(speaker[rate, 0], listener[round(4.125 * rate), 0], speaker[round(5.17 * rate), 0]) < 0.82
        or max(*listener[round(PAUSE * rate)], *speaker[round(PAUSE * rate)]) > 1e-5
    ):
        raise ValueError("Report, question and confirmation out of sequence")
    floor = parts["Print shop | floor"]

    def facial(part, i):
        part.step(i)
        rot, shift = jaw.motion
        return (part.points @ BASIS.T - shift[i]) @ rot[i] @ BASIS

    apertures = []
    hair = []
    for i in range(count):
        for key in soles:
            parts[key].step(i)
            seat(parts[key].points, floor, key)
        gaps = []
        for suffix in ("", ".001"):
            # The first edge of the eyelid mesh touches the lash line.
            up, down = (facial(parts[f"Daliang | {key} eyelid{suffix}"], i) for key in ("Upper", "Lower"))
            gaps.append(np.linalg.norm(up[22] - down[22]))
        apertures.append(gaps)
        hair.append([facial(parts[k], i)[:, 2].mean() for k in labels[3:]])
    gaps = np.array(apertures)
    delta = np.array(hair) - hair[0]
    squint = round(9.125 * rate)
    smile = round(9.917 * rate)
    if (
        np.any(gaps[squint] > gaps[0] - 0.003)
        or np.any(abs(gaps[-1] - gaps[0]) > 0.0001)
        or listener[squint, 1] > 0.005
        or listener[smile, 1] < 0.99
    ):
        raise ValueError("The listener must narrow both eyes before breaking into a smile")
    if delta[round(4.125 * rate), 0] > -0.008 or min(delta[smile, 1:]) < 0.003 or np.max(abs(delta[-1])) > 0.0001:
        raise ValueError("Whiskers lost the corners of the mouth, or beard detached from the chin")
    print(
        f"Report: {count} poses, {len(soles)} grounded shoes, eyelid gaps {gaps[squint] * 1000} mm at the pause",
        flush=True,
    )
