"""Read the two speakers back from the baked half-frame pose stream."""

import numpy as np
from auction_host import path_end
from auction_marks import BIDDER, CHEN, CLOCK, DEBIAO, PAUSE, POINT, WIPE
from jacket_checks import JacketCheck
from movement import FPS
from palm_fit import glove
from prop_contact import moving_meshes, seat, shape_poses
from tomb_checks import arm, expect, gap, sleeve


def verify_turns(actor, position):
    """Recover the horizontal forward axis from each exported head track."""
    origin = np.asarray(position[:2])

    def direction(target):
        v = np.asarray(target[:2]) - origin
        return np.array((v[0], 0.0, -v[1])) / np.linalg.norm(v)

    start = direction(CHEN)
    for second, mark in ((13, DEBIAO), (16, BIDDER)):
        target = direction(mark)
        to_mark = np.arctan2(np.cross(start, target)[1], start @ target)
        facing = actor.motion[0][second * 2 * FPS] @ start
        actual = np.arctan2(np.cross(start, facing)[1], start @ facing)
        # Small pitch and roll may shift the projected bearing. Keep
        # the horizontal component within one degree of its target.
        if abs(actual - np.clip(to_mark, -0.97, 0.97)) > np.deg2rad(1):
            raise ValueError(f"{actor.name} turns away from the speaker at {second}s")


def verify_station(ms):
    from auction_audience import RING

    ground = ms["Camp | deck"]
    people = [ms[f"Camp | spectator {i}"] for i in range(len(RING))]
    for k, actor in enumerate(people):
        seat(actor.points, ground, actor.name)
        expect(actor, ground, 0)
        for other in people[:k]:
            expect(actor, other, 0)
        face = ms[actor.name + (" | visage" if actor.name + " | visage" in ms else " | face")]
        if face.motion is None:
            raise ValueError(f"Missing reaction from {actor.name}")
        verify_turns(face, RING[k])
    # Each assembly must have four tyres on the surface. Find their
    # clusters after every static rotation, not in the wheel's initial frame.
    touches = 0
    for j in range(4):
        ground = ms[f"Camp | car park {j}"]
        for k in (-1, 1):
            wheel = ms[f"Camp | vehicle {j} {k} | running gear"]
            base = wheel.points
            low = base[base[:, 2] < base[:, 2].min() + 0.00001]
            sides = (low[:, :2] > low[:, :2].mean(axis=0)).astype(int)
            if set(map(tuple, sides)) != {(0, 0), (0, 1), (1, 0), (1, 1)}:
                raise ValueError(f"Missing wheel {j}/{k}")
            for v in low:
                hit = ground.geometry.ray_cast(v + [0.0, 0.0, 0.07], (0.0, 0.0, -1), 0.11)[0]
                if hit is None or abs(v[2] - hit.z) > 0.00001:
                    raise ValueError(f"Tyre unsupported {j}/{k} at {v}")
            touches += 4
    print(f"Field camp: {len(people)} grounded onlookers and {touches} tyre contacts", flush=True)


def verify_auction(scene, clip):
    deck = "Camp | deck"
    ms, n = moving_meshes(
        scene,
        lambda k: (
            k.startswith(("Wang", "Chen |", "Bidder |", "Camp | spectator", "Camp | car park", "Camp | vehicle"))
            or k == deck
        ),
        motion=clip,
    )
    if n != 2 * len(CLOCK) - 1:
        raise ValueError("Incomplete auction")
    verify_station(ms)
    host = JacketCheck(ms, "Chen", (("left", "aside"), ("right", "index")))
    bidder = JacketCheck(ms, "Bidder", (("arm -1", "hand -1"), ("arm 1", "hand 1")))
    cheek = ms["Chen | visage"]
    expressions = shape_poses(scene, cheek, n, ("Speak", "Smile"))
    reply = shape_poses(scene, ms["Bidder | visage"], n, ("Speak", "Resolve"))
    rate = 2 * FPS
    if (
        np.any(np.minimum(expressions.sum(axis=1), reply.sum(axis=1)) > 1e-5)
        or min(expressions[round(t * rate), k] for t, k in ((2.75, 0), (4.0, 1), (12.5, 0))) < 0.8
        or min(reply[round(15.833 * rate), 0], reply[round(17.417 * rate), 1]) < 0.97
        or max(*reply[round(rate * PAUSE)], *expressions[round(rate * PAUSE)]) > 1e-6
    ):
        raise ValueError("Misaligned exchange")
    lids = [
        m
        for k, m in ms.items()
        if k.startswith(
            ("Chen | Hazel", "Chen | Lower eyelid", "Chen | Upper eyelid", "Chen | Eyebrows", "Chen | Lash")
        )
    ]
    if len(lids) < 7:
        raise ValueError("Missing gaze geometry")
    target = ms["Wang"]
    boots = [ms[f"Wang | boot {s}"] for s in (-1, 1)]
    sleeves = [arm(ms, f"Wang | arm {s:+}") for s in (-1, 1)]
    index = ms["Chen | index | palm"]
    tip, base = path_end(glove("Probe", 1, role="porter", gesture="indicate"))
    offsets = []
    hits = []
    for i in range(n):
        t = i / rate
        host.check(i, ms[deck])
        bidder.check(i, ms[deck])
        for obj in (*lids, *boots, target, ms["Wang | hem and shoes"], *sleeves[0], *sleeves[1]):
            obj.step(i)
        for boot in boots:
            seat(boot.points, ms[deck], boot.name)
        for parts in sleeves:
            sleeve(ms, i, parts, "Wang")
        for lid in lids:
            expect(index, lid, i)
        if WIPE[0] <= t <= WIPE[1]:
            delta = gap(index, cheek)
            patch = [cheek.geometry.find_nearest(k)[3] for k in index.points[tip]]
            offsets.append((delta, min(patch)))
        if POINT[0] <= t <= POINT[1]:
            end = index.points[tip].mean(axis=0)
            direction = end - index.points[base].mean(axis=0)
            hit = target.geometry.ray_cast(end, direction / np.linalg.norm(direction), 4.0)
            if hit[0] is None:
                raise ValueError(f"The index misses Wang at {i}/{rate}")
            hits.append(np.array(hit[0]))
    if (
        len(offsets) < 42
        or np.min(offsets) < 0.00021
        or np.max(offsets) > 0.00117
        or np.max(np.ptp(np.array(offsets), axis=1)) > 0.00011
    ):
        raise ValueError("The fingertip must skim the corner of the eye without piercing the cheek")
    if len(hits) < 69 or np.linalg.norm(np.ptp(hits, axis=0)) > 0.037:
        raise ValueError("Unsteady aim")
    print(
        f"Auction: {n} poses, cheek {min(offsets)[0] * 1000:.3f}–{max(offsets)[0] * 1000:.3f} mm, "
        f"{len(hits)} directed points",
        flush=True,
    )
