"""Validate narrative timing independently of the Blender authoring rigs."""

import numpy as np

from clearance import frames
from drape_checks import check_grip
from dream_motion import dream
from hearing_checks import dialogue
from vision_checks import frame_distance, intervals, named, origins


def tears(doc):
    clip = doc["motion"]
    head = next(t for t in clip["tracks"] if t["name"] == "Wang Rui | looking")
    R, T = frames(head)
    drops = named(clip, "Wang Rui | tear ", ("-1", "+1"))
    starts = []
    for s in ("-1", "+1"):
        # Remove the neck motion before measuring the length of the trail.
        local = np.einsum("ni,nij->nj", origins(drops[s]) - T[::2], R[::2])
        fall = np.linalg.norm(local - local[0], axis=1)
        if not 0.051 < fall[-1] < 0.079 or np.min(np.diff(fall)) < -0.0001 or np.max(np.diff(fall)) > 0.003:
            raise ValueError(f"{s}: cheek contact lost")
        wet = named(clip, "Wang Rui | track " + s + ".", [f"{k:02}" for k in range(13)])
        limits = intervals(wet[k] for k in sorted(wet))
        if (
            np.min(np.diff(limits[:, 0])) < 0.19
            or np.abs(limits[0, 0] - np.argmax(fall > 0.00011) / clip["fps"]) > 0.19
            or abs(
                limits[-1, 1] - (len(fall) - 1 - np.argmax(abs(fall[::-1] - fall[-1]) > 0.00011)) / clip["fps"]
            )
            > 0.23
        ):
            raise ValueError("Tear lights the cheek before the bead arrives")
        starts.append(limits[0, 0])
    if not 1.2 < starts[1] - starts[0] < 1.8:
        raise ValueError("The two tears must be staggered")


def breach(doc):
    clip = doc["motion"]
    pieces = named(clip, "Practice | blow ", map(str, range(9)))
    # The right knuckle does not reach the wall until tick 75.
    for name, obj in pieces.items():
        pts = origins(obj)
        if (
            np.max(np.ptp(pts[:76], axis=0)) > 0.00001
            or pts[76, 0] - pts[75, 0] < 0.09
            or np.max(np.ptp(pts[99:], axis=0)) > 0.00001
            or not 5.15 < pts[-1, 1] < 5.152
        ):
            raise ValueError(f"Rubble {name} moved before contact, failed to break free or never settled")
    cracks = named(clip, "Practice | rupture ", ("+1", "-1"))
    if not np.allclose(
        intervals(cracks.values())[:, :2], np.array([[75, 76], [75, 76]]) / 24, atol=0.00001, rtol=0
    ):
        raise ValueError("Crack marks out of phase")
    w = np.asarray(doc["grip"]["weights"])
    check_grip(w, clip["fps"])
    words = np.asarray(doc["expression"]["weights"])
    if w[: 9 * 24].any() or words[:76].any() or words[7 * 24 :].any():
        raise ValueError("Lin and Zhao react out of order")


def exchange(doc):
    clip = doc["motion"]
    pieces = named(clip, "Search | ", ("nephrite", "polished bronze"))
    pendant = origins(pieces["nephrite"])
    mirror = origins(pieces["polished bronze"])
    if (
        np.linalg.norm(pendant[0] - pendant[-1]) > 0.00001
        or np.linalg.norm(pendant[156] - pendant[402]) > 0.00001
    ):
        raise ValueError("A different object was returned")
    if (
        np.linalg.norm(pendant[0] - pendant[156]) < 0.19
        or np.linalg.norm(pendant[156] - pendant[249]) < 0.31
        or np.max(np.ptp(pendant[249:337], axis=0)) > 0.00001
        or np.ptp(mirror[:, 1]) < 0.21
        or np.max(np.abs(pendant[249:337] - mirror[249:337] - [-0.139, -0.167, 0])) > 0.00002
    ):
        raise ValueError("The jade is not hanging on the hook")


def bargain(doc):
    clip = doc["motion"]
    dialogue(doc, ("Mei", "Liu"), 6.61, 12)
    rows = {t["name"]: t for t in clip["tracks"]}
    # No movement at the basin during the conversation.
    rings = named(clip, "Veil | turn ", map(str, range(5)))
    for row in rings.values():
        movement = np.asarray(row["samples"])
        if (
            np.max(np.ptp(movement[:289], axis=0)) > 0.00001
            or np.max(movement[:, 1]) < 0.49
            or movement[-1, 1] > -0.147
        ):
            raise ValueError("The search resolved during the exchange or remained open")
    head = origins(rows["Mei | neck"])[:, 1]
    if min(head[:42]) - max(head[103:127]) < 0.033 or head[-1] - min(head) < 0.033:
        raise ValueError("The bow or recovery is missing")
    gesture = origins(rows["Liu | arm +1 | wrist"])
    if gesture[188, 1] - gesture[0, 1] < 0.37:
        raise ValueError("The elder never raises his arm")


def seal(doc):
    clip = doc["motion"]
    nodes = named(clip, "Seal | register ", ("0", "1", "2"))
    tracks = {row["name"]: row for row in clip["tracks"]}
    elder = origins(tracks["Yuning | neck"])
    chen = origins(tracks["Chen | looking"])
    if np.min(elder[:, 1] - chen[:, 1]) < 5.3:
        raise ValueError("The lookout has lost the height above the array")
    for i, turn in enumerate((-1, 1, -1)):
        ring = nodes[str(i)]
        centres = origins(ring)
        if np.max(np.linalg.norm((centres - chen)[:, [0, 2]], axis=1)) > 0.311:
            raise ValueError("Chen has left the centre of the array")
        R, _ = frames(ring)
        turns = turn * np.unwrap(np.arctan2(R[:, 0, 2], R[:, 0, 0]))
        if (
            turns[-1] - turns[0] < 0.87 + 0.41 * i
            or np.min(np.diff(turns)) < -0.00001
            or np.ptp(turns[-120:]) > 0.00001
        ):
            raise ValueError("The seals fail to turn in opposition and settle")
    if np.ptp(origins(nodes["2"])[:, 1]) < 0.79:
        raise ValueError("The outer rim never climbs")


def awakening(doc):
    clip = doc["motion"]
    dialogue(doc, ("Herald", "Yuyao"), 3, 15)
    tracks = {t["name"]: t for t in clip["tracks"]}
    opening(tracks, 120)


def opening(tracks, start):
    # Relative rotations suppress the parent's breathing and gaze. Before the
    # news, neither lid can move. During the first opening they move together.
    neck = frames(tracks["Yuyao | neck"])[0]
    for side, low, high in (("Upper", 0.429, 0.483), ("Lower", 0.186, 0.223)):
        R = frames(tracks[f"Yuyao | swing {side} eyelid"])[0]
        relative = neck.transpose(0, 2, 1) @ R
        cosine = ((relative @ relative[0].T).trace(axis1=1, axis2=2) - 1) * 0.5
        angle = np.arccos(np.clip(cosine, -1, 1))
        if (
            angle[: start + 1].max() > 0.0001
            or np.diff(angle[start : start + 19]).min() < -0.0001
            or angle[start + 18 : start + 80].min() < low
            or angle[start + 18 : start + 80].max() > high
        ):
            raise ValueError(f"{side} eyelid moved before the news or failed to open")


def enclosure(doc):
    clip = doc["motion"]
    dialogue(doc, ("Guest", "Sleeper"), 5.25, 10)
    tracks = {t["name"]: t for t in clip["tracks"]}
    lanes = named(clip, "Boundary | wave ", map(str, range(4)))
    frames = intervals(lanes[str(i)] for i in range(4))
    if (
        frames[0, 0] <= 10
        or frames[-1, 1] > 15
        or np.min(np.diff(frames[:, 0])) < 0.61
        or np.min(frames[:, 1] - frames[:, 0]) < 1.63
        or np.any(frames[:, 2:] != 20)
    ):
        raise ValueError("Sealing waves out of order")
    cart = origins(tracks["Seller | stride"])[:, 2]
    wrist = origins(tracks["Rover | arm +1 | wrist"])[:, 1]
    elapsed = np.arange(len(cart)) / clip["fps"]
    if np.ptp(cart[elapsed < 10]) > 0.00001 or np.ptp(wrist[elapsed < frames[0, 0]]) > 0.013:
        raise ValueError("Premature street activity")
    reach = elapsed[wrist > wrist[0] + 0.313]
    if not len(reach) or reach[0] < frames[0, 0] or reach[-1] > 18:
        raise ValueError("The alarm is missing or outside the encounter")
    strides = cart[(elapsed >= reach[0]) & (elapsed <= reach[-1])]
    if strides[-1] - strides[0] < 2 or cart[-1] - cart[0] < 6.51:
        raise ValueError("The carrier stopped for the alarm")


def audience_framing(clip, samples):
    view = np.asarray(samples)
    tracks = {t["name"]: t for t in clip["tracks"]}
    return np.stack(
        [
            frame_distance(view, origins(tracks[name + " | neck"]) + [0, 0.093, 0])
            for name in ("Yuyao", "Envoy")
        ]
    )


def full_gate(clip, samples):
    """In the last half second of the approach, the disc must fill
    a readable portion of the frame without clipping the outer ring.
    """
    pivots = [np.asarray(t["pivot"]) for t in named(clip, "Mirage | split ", map(str, range(8))).values()]
    centre = np.mean(pivots, axis=0)
    view = np.asarray(samples)[188:202]
    if view.shape != (14, 7):
        raise ValueError("Incomplete sword view")
    border = np.stack(
        [
            frame_distance(view, centre + 1.754 * np.array((np.cos(u), np.sin(u), 0.0)))
            for u in np.arange(128) * np.pi / 64
        ]
    )
    if np.max(border) > 0.91 or np.min(np.max(border, axis=0)) < 0.59:
        raise ValueError("Disc leaves the image or recedes before the blow")


def mirage(doc):
    """The eight moving sectors all follow the swing in the first
    court. Only then can the hand in the second court examine the clasp.
    """
    clip = doc["motion"]
    if clip["fps"] != 24:
        raise ValueError("Unexpected clock at the screen")
    tracks = {t["name"]: t for t in clip["tracks"]}
    grip = origins(tracks["Memory | Chen | hold"])
    full_gate(clip, doc["replays"][0]["samples"])
    velocity = np.linalg.norm(np.diff(grip, axis=0), axis=1) * clip["fps"]
    hit = int(np.argmax(velocity))
    if hit != 201 or velocity[hit] < 5 or np.max(velocity[:150]) > 0.001:
        raise ValueError("The sword is missing its single stroke")
    sectors = named(clip, "Mirage | split ", map(str, range(8)))
    visible = intervals(sectors.values())
    if (
        np.any(visible[:, :2] != 0)
        or np.min(visible[:, 2]) < (hit + 1) / clip["fps"]
        or np.max(visible[:, 3]) > 9.21
        or np.ptp(visible[:, 3]) < 0.26
    ):
        raise ValueError("Sectors fading before contact or not clearing separately")
    for piece in sectors.values():
        travel = np.linalg.norm(origins(piece) - origins(piece)[0], axis=1)
        if travel[: hit + 1].max() > 0.0001 or travel[hit + 4] < 0.049 or travel[-1] < 0.71:
            raise ValueError("A sector does not follow the blade")
    hand = origins(tracks["Chen | cuff -1 | wrist"])
    if np.ptp(hand[:241], axis=0).max() > 0.001 or np.ptp(hand[241:, 2]) < 0.29:
        raise ValueError("Search belongs to the second court")
    speech = np.max(doc["expression"]["weights"], axis=1)
    if np.max(speech[:350]) > 0.01 or np.max(speech[350:]) < 0.97:
        raise ValueError("Chen cannot speak to Dan Bai during the memory")


def summons(doc):
    clip = doc["motion"]
    tracks = {t["name"]: t for t in clip["tracks"]}
    opening(tracks, 96)
    angles = audience_framing(clip, doc["replays"][0]["samples"])
    if not np.all(angles.min(axis=0) < 0.86):
        raise ValueError("Both faces left the screen during the transfer")
    # The authors split each syllable between open speech and the
    # compressed lips. Its envelope is the sum, including mixed vowels.
    envoy = np.asarray(doc["companionExpression"]["weights"])
    mistress = np.asarray(doc["expression"]["weights"])
    report = envoy.sum(axis=1)
    insist = mistress.sum(axis=1)
    folds = np.asarray(doc["cloth"]["weights"])
    # Alarm, rebuke, report, intake of breath, question and reply.
    # All three ranges work together only during the involuntary gasp.
    if (
        np.max(report[5:40]) < 0.97
        or np.max(envoy[5:40, 0]) < 0.77
        or np.max(mistress[55:91, 0]) < 0.79
        or np.max(insist[55:91]) < 0.97
        or np.max(envoy[95:169, 1]) < 0.97
        or np.max(mistress[225:294, 0]) < 0.97
        or np.max(envoy[305:344, 0]) < 0.97
        or np.max(report[173:304]) > 0.01
        or np.max(insist[298:]) > 0.01
        or not np.any((report > 0.5) & (insist > 0.5) & (folds[:, 0] > 0.97))
    ):
        raise ValueError("The report, intake of breath and answer are out of order")
    root = origins(tracks["Yuyao | stride"])
    if (
        np.ptp(root[:161], axis=0).max() > 0.0001
        or root[185, 1] - root[0, 1] < 0.3
        or root[-1, 2] - root[185, 2] < 0.61
        or np.ptp(root[216:], axis=0).max() > 0.0001
    ):
        raise ValueError("Yuyao left the seat before the news or did not approach the curtain")
    if np.ptp(origins(tracks["Envoy | knees"]), axis=0).max() > 0.0001:
        raise ValueError("The envoy must remain kneeling")
    for side in ("+1", "-1"):
        wrist = origins(tracks[f"Envoy | arm {side} | wrist"])[:, 0]
        flutter = np.diff(wrist[281:329], n=2)
        if (
            np.ptp(np.diff(wrist[190:248], n=2)) > 0.001
            or np.ptp(flutter) < 0.005
            or np.count_nonzero(flutter[:-1] * flutter[1:] < 0) < 10
        ):
            raise ValueError("Missing tremor before the final reply")


def inventory_frame(doc, a):
    tracks = {t["name"]: t for t in doc["motion"]["tracks"]}
    subjects = [np.array([4.83, 10.411, -6.137])]
    for name in ("Dan Bai | neck", "Su | neck", "Chen | looking", "Liu | neck"):
        head = origins(tracks[name])
        subjects.extend((head + [0, 0.09, 0], head - [0, 0.181, 0]))
    subjects.append(origins(tracks["Dan Bai | arm +1 | wrist"]) + [0.07, 0.06, -0.04])
    for side in ("-1", "+1"):
        subjects.append(origins(tracks["Medicine chest | runner " + side]) + [0, 0.091, 0])
        subjects.append(origins(tracks["Liu | arm " + side + " | wrist"]))
    return np.stack([frame_distance(a, v) for v in subjects]).min(axis=0)


def inventory(doc):
    clip = doc["motion"]
    dialogue(doc, ("Liu", "Su"), 7.71, 17)
    lids = named(clip, "Medicine chest | runner ", ("-1", "+1"))
    if clip["fps"] != 24:
        raise ValueError("Incorrect cabinet clock")
    for side, start, end in (("-1", 29, 66), ("+1", 115, 156)):
        p = origins(lids[side])
        lift = p[:, 2] - p[0, 2]
        if (
            np.max(np.ptp(p[:, :2], axis=0)) > 0.00001
            or np.max(abs(lift[: start + 1])) > 0.00001
            or np.min(np.diff(lift)) < -0.00001
            or np.max(np.diff(lift)) > 0.008
            or np.max(abs(lift[end:] - 0.161)) > 0.00001
        ):
            raise ValueError(f"Lid {side} left its runner or opened out of order")
    tracks = {v["name"]: v for v in clip["tracks"]}
    pause = origins(tracks["Chen | sleeve -1 | wrist"])[:, 1]
    sample = origins(tracks["Dan Bai | arm +1 | wrist"])[:, 1]
    if not (
        169 <= pause.argmax() <= 188
        and pause[180] - pause[0] > 0.24
        and abs(pause[268] - pause[0]) < 0.031
        and sample[323] - sample[0] > 0.239
        and abs(sample[180] - sample[0]) < 0.031
    ):
        raise ValueError("Missing interruption or late inspection of the medicine")
    if not np.all(inventory_frame(doc, np.asarray(doc["replays"][0]["samples"])) < 0.861):
        raise ValueError("Empty frame over the medicine bench")


def phone_coverage(doc, a):
    track = {t["name"]: t for t in doc["motion"]["tracks"]}
    face = origins(track["Chen | looking"]) + [0, 0.053, 0.093]
    finger = origins(track["Chen | sleeve +1 | wrist"]) + [-0.059, -0.101, 0.081]
    glass = np.array([4.81, 14.066, -6.137])
    return np.stack([frame_distance(a, origin) for origin in (face, glass, finger, face - [0, 0.24, 0.05])])


def exit_press(doc):
    clip = doc["motion"]
    tracks = {t["name"]: t for t in clip["tracks"]}
    eye = frames(tracks["Chen | swing Upper eyelid"])[0]
    neck = frames(tracks["Chen | looking"])[0]
    relative = neck.transpose(0, 2, 1) @ eye
    half = np.arccos(np.clip(((relative @ relative[0].T).trace(axis1=1, axis2=2) - 1) * 0.5, -1, 1))
    if np.min(half[145:181]) < 0.209 or np.max(half[145:181]) > 0.287:
        raise ValueError("The glance should narrow without closing the eyes")
    wrist = origins(tracks["Chen | sleeve +1 | wrist"])
    if (
        clip["fps"] != 24
        or not np.allclose(wrist[156:160], wrist[156], rtol=0, atol=0.0001)
        or min(wrist[141, 1], wrist[175, 1]) - wrist[156, 1] < 0.079
        or wrist[156, 2] - wrist[0, 2] < 0.29
    ):
        raise ValueError("The fingertip and exit clock do not match")
    samples = np.asarray(doc["replays"][0]["samples"])
    if not np.all(phone_coverage(doc, samples).min(axis=0) < 0.946):
        raise ValueError("The phone and Chen both leave the frame")
    corners = np.stack(
        [
            frame_distance(samples, np.array([4.81 + x, 14.066, -6.137 + y]))
            for x in (-0.045, 0.045)
            for y in (-0.09, 0.09)
        ]
    )
    # These are the three continuous inserts, not a picture added in post.
    for start, end in ((34, 41), (193, 228), (264, 318)):
        outer = np.max(corners[:, start:end], axis=0)
        if not (np.min(outer) > 0.52 and np.max(outer) < 0.91):
            raise ValueError("Inactive or cropped phone detail")


def lessons(doc):
    """The lower face must remain supported while Lin takes both slips.
    Compare wrists in each moving tablet frame including interpolated poses.
    """
    clip = doc["motion"]
    dialogue(doc, ("Chen", "Lin"), 10.831, 16)
    tracks = {t["name"]: t for t in clip["tracks"]}
    slips = named(clip, "Manual | flight ", ("-1", "+1"))
    samples = np.asarray(doc["replays"][0]["samples"])
    if clip["fps"] != 24 or len(samples) != 385:
        raise ValueError("Incorrect lesson clock")
    subjects = []
    for side, read, second in ((-1, 156, 211), (1, 211, 156)):
        obj = slips[f"{side:+}"]
        position = origins(obj)
        if (
            np.max(np.ptp(position[78:92], axis=0)) > 0.00001
            or position[67, 1] - position[78, 1] < 0.21
            or np.max(np.diff(position[67:79, 1])) >= 0
            or position[read, 1] - position[second, 1] < 0.039
            or position[-1, 2] - position[78, 2] < 0.059
        ):
            raise ValueError("The two slips must land together and be raised in turn")
        rot, centre = frames(obj)
        for owner, hand, interval in (("Chen", side, slice(None, 184)), ("Lin", -side, slice(156, None))):
            wrist = tracks[f"{owner} | sleeve {hand:+} | wrist"]
            local = np.einsum("ni,nij->nj", frames(wrist)[1] - centre, rot)
            if np.max(np.ptp(local[interval], axis=0)) > 0.00069:
                raise ValueError(f"{owner} lost contact during the transfer")
        projection = frame_distance(samples, position + [0, 0.041, 0])
        if max(projection[read], projection[78]) > 0.59:
            raise ValueError("The demonstration leaves the frame")
        subjects.append(projection)
    palm = origins(tracks["Chen | sleeve -1 | wrist"])
    if np.min(np.diff(palm[[314, 326, 335, 347], 0]) * [-1, 1, -1]) < 0.147:
        raise ValueError("Missing dismissive wave")
    for name in ("Chen | looking", "Lin | looking", "Chen | sleeve -1 | wrist"):
        subjects.append(frame_distance(samples, origins(tracks[name]) + [0, 0.041, 0]))
    if not np.all(np.min(subjects, axis=0) < 0.863):
        raise ValueError("Lost the handoff during a camera move")


def bedside(doc):
    """Check the two passes without consulting the rig or its timing table."""
    from drape_checks import responses

    clip = doc["motion"]
    track = {t["name"]: t for t in clip["tracks"]}
    samples = np.asarray(doc["replays"][0]["samples"])
    if clip["fps"] != 24 or len(samples) != 481:
        raise ValueError("Incomplete rounds")
    feet = [origins(track[f"Dan Bai | sole {side}"]) for side in ("-1", "+1")]
    toe = np.stack(feet)
    base = toe[:, 0, 1].mean()
    height = toe[:, :, 1] - base
    if not (
        np.max(np.abs(height.min(axis=0))) < 0.00001
        and np.min(height.max(axis=1)) > 0.045
        and np.max(np.ptp(toe[:, :, 0], axis=1)) < 0.00001
    ):
        raise ValueError("No stationary support for a side step")
    for side in range(2):
        down = height[side] < 0.0001
        slip = abs(np.diff(toe[side, :, 2]))[down[1:] & down[:-1]]
        if np.count_nonzero(down[:-1] & ~down[1:]) != 18 or len(slip) == 0 or np.max(slip) > 0.0001:
            raise ValueError("A planted shoe slid or missed a side step")
    curves = [np.asarray(binding["weights"]) for _, binding in responses(doc)]
    centres = [origins(track[f"Bed {i + 1} | neck"]) for i in range(4)]
    first, second = (named(clip, f"Remedy | {stage} ", ("1", "2", "3", "4")) for stage in ("first", "second"))
    stops = []
    subjects = []
    for j, group in enumerate((first, second)):
        for b in range(4) if not j else reversed(range(4)):
            bead = group[str(b + 1)]
            pos = origins(bead)
            window = intervals([bead])[0]
            tick = round(window[2] * 24)
            if not 23 < tick < 465 or np.max(abs(window * 24 - [0, 0, tick, tick + 2])) > 0.0001:
                raise ValueError("A remedy fades before contact")
            stops.append(tick)
            delta = pos[tick] - centres[b][tick]
            if (
                not 0.074 < delta[0] < 0.093
                or not 0.116 < delta[1] < 0.129
                or abs(delta[2]) > 0.005
                or pos[tick - 2, 1] - pos[tick, 1] < 0.03
            ):
                raise ValueError("The bead did not enter the assigned mouth")
            if curves[b][tick, 0] < 0.99 or curves[b][tick + 9, 1] < 0.99:
                raise ValueError("Swallow and arrival clocks differ")
            if max(np.ptp(p[tick - 10 : tick + 11, 2]) for p in feet) > 0.0001:
                raise ValueError("The physician stepped during the intake")
            projection = frame_distance(samples, pos)
            if np.max(projection[tick - 5 : tick + 2]) > 0.771:
                raise ValueError("The transfer is outside the aperture")
            # Follow the bead only while it is actually in the hand or in flight.
            projection[: tick - 21] = np.inf
            projection[tick + 1 :] = np.inf
            subjects.append(projection)
    separations = np.diff(stops)
    if not np.all((separations >= 40) & (separations <= 70)):
        raise ValueError("The four beds must be visited in order, then in reverse")
    cover = np.sum([np.any(w != 0, axis=1) for w in curves], axis=0)
    if np.max(cover) > 1 or np.count_nonzero(np.diff((cover > 0).astype(np.int8)) == 1) != 8:
        raise ValueError("Patients react outside their own visits")
    explanation = np.asarray(doc["expression"]["weights"])
    if np.any(explanation[: stops[-1] + 1]) or explanation[stops[-1] + 1 :].max() < 0.97:
        raise ValueError("The explanation must follow both rounds")
    for head in centres:
        subjects.append(frame_distance(samples, head + [0, 0.107, 0]))
    for bone, offset in (
        ("neck", (0.079, 0.061, 0)),
        ("arm +1 | wrist", (0.13, 0.071, 0)),
        ("arm -1 | wrist", (0, 0, 0)),
        ("stride", (0, 0.861, 0)),
    ):
        subjects.append(frame_distance(samples, origins(track[f"Dan Bai | {bone}"]) + offset))
    if np.max(np.min(subjects, axis=0)) > 0.861:
        raise ValueError("Lost both the physician and the beds")


def transfer(doc):
    """Inspect what a player can see, using only exported matrices and lenses."""
    from transfer_checks import ARRIVAL, DEPARTURE

    clip = doc["motion"]
    tracks = {v["name"]: v for v in clip["tracks"]}
    first, second = [np.asarray(v["samples"]) for v in doc["replays"]]
    if first.shape != (229, 7) or second.shape != (253, 7):
        raise ValueError("Lost one side of the crossing")

    def follows(name, places, begin, end):
        matrix, translation = frames(tracks[name])
        matrix, translation = matrix[::2], translation[::2]
        # A material point held at the first sample must stay in the
        # same local frame until the last. Distance alone allows sliding.
        base = matrix[begin].T @ (places[begin] - translation[begin])
        errors = np.linalg.norm(matrix @ base + translation - places, axis=1)
        if errors[begin:end+1].max() > .00009:
            raise ValueError(f"{name} lost contact during transfer")

    def centre(name):
        track = tracks[name]
        rotation, translation = frames(track)
        return (rotation @ (np.array(track["pivot"]) + [0, .0587, 0]) + translation)[::2]

    departure, arrival = centre(DEPARTURE), centre(ARRIVAL)
    follows("Desk | sleeve +1 | wrist", departure, 0, 156)
    follows("Chen | arm -1 | wrist", arrival, 261, 480)
    glass = np.array([4.81, 14.066, -6.154])
    bottom = origins(tracks[DEPARTURE])
    if (np.min(bottom[:156,1]) < glass[1] + .00059 or
        np.max(np.linalg.norm(bottom[156:] - glass - [0,.00039,0],axis=1))>.00005):
        raise ValueError("The crystal must touch the screen once at 6.5 s")

    from drape_checks import check_pull

    curve = np.asarray(doc["grip"]["weights"])
    check_grip(curve, clip["fps"])
    check_pull(curve)
    door = origins(tracks["Stillness | door"])
    follows("Chen | arm +1 | wrist", door, 324, 381)
    if (np.max(np.ptp(door[:,:2],axis=0))>.0001 or
        np.max(np.abs(door[:330,2]+106.802))>.0001 or
        np.max(np.abs(door[379:,2]+105.482))>.0001 or
        not np.all((np.diff(door[329:380,2])>.0005)&(np.diff(door[329:380,2])<.04))):
        raise ValueError("The door must close quietly in one movement")
    stride = origins(tracks["Chen | stride"])
    if (np.ptp(stride[:330],axis=0).max()>.0001 or
        np.ptp(stride[379:401],axis=0).max()>.0001 or
        not np.allclose(stride[[0,379,463,480],2],[-106.951,-105.631,-103.651,-103.651],rtol=0,atol=.0001)):
        raise ValueError("Missing rest at the threshold")
    mouth=np.asarray(doc["expression"]["weights"])
    if np.any(mouth[:423]) or mouth[450:].max()<.97:
        raise ValueError("Chen must wait until he has closed the door to speak")
    for view, subject, start, end in (
        (first,departure[:229],45,177), (first,glass,177,201),
        (second,arrival[228:],0,41), (second,[5.897,19.821,-106.117],67,98),
        (second,door[228:],107,151), (second,[3.477,20.377,-103.49],221,252)
    ):
        if frame_distance(view,subject)[start:end].max()>.81:
            raise ValueError(f"Subject outside the lens from {start} to {end}")


def witness(doc):
    """Watch the stalks incline before Yuyao speaks, then hear Zhang answer.
    In exported coordinates up is +y. The garden lies in front of Yuyao."""
    clip = doc["motion"]
    dialogue(doc, ("Yuyao","Zhang"), 11.5, 18.75, companion_first=True)
    fps=clip["fps"]
    stems=named(clip,"Long spring | ",map(str, range(7)))
    starts=[]
    for k in map(str,range(7)):
        track=stems[k]
        if np.ptp(origins(track),axis=0).max()>.00001:
            raise ValueError(f"Long spring root {k} lifted from its bed")
        rotation,_=frames(track)
        top=rotation[::2,:,1]
        active=np.flatnonzero((top[:,0]>.09)&(top[:,2]<-.09))
        if (len(active)<6*fps or np.median(top[3*fps:6*fps],axis=0)[1]>.989 or
            np.linalg.norm(np.diff(top,axis=0),axis=1).max()>.062):
            raise ValueError(f"Broken inclination on stalk {k}")
        starts.append(active[0])
    smile=np.asarray(doc["expression"]["weights"])[:,1]
    if starts[0]>=fps or starts[-1]-starts[0]<.34*fps or smile[:13*fps].any() or smile[17*fps:].max()<.99:
        raise ValueError("The grove and the smile lost their cues")


def inspect_currents(doc):
    """Silence over the forest. Two fronts arrive once, on the same tick.
    A forked stripe which sticks through the other after impact is a break."""
    clip = doc["motion"]
    waves = [named(clip, title + " | arm ", map(str, range(4))) for title in ("Milky Way", "Tianlan")]
    chase = named(clip, "Entwined | turn ", map(str, range(7)))
    contact = np.array([-.713, 32.713, -24.317])
    at = 270
    for i, group in enumerate(waves):
        for q in group.values():
            points = origins(q)
            distance = np.linalg.norm(points - contact, axis=1)
            if (distance[0] < 14.0 or np.any(np.diff(distance) > .00001) or
                distance[at-1] < .002 or distance[at:].max() > .00002 or
                (i == 0 and np.ptp(points[:,1]) < 15) or (i == 1 and np.ptp(points[:,0]) < 14)):
                raise ValueError(f"Misaligned sword at {q['name']}")
    first = intervals(waves[0].values())
    second = intervals(waves[1].values())
    turns = intervals(chase.values())
    if not (4 < first[:,0].min() and first[:,1].max() < second[:,0].min() and
            second[:,1].max() < at/clip["fps"] and np.all(np.diff(turns[:,0]) > .16)
            and abs(turns[0,0]-at/clip["fps"]) < .001):
        raise ValueError("The entwined turns appeared before interception")
    signs = []
    for q in chase.values():
        if np.max(np.abs(origins(q)-contact)) > .00001:
            raise ValueError("Crossing slid out of the forest")
        rot,_ = frames(q)
        v=rot[2*at:,:,0]
        signs.append(np.sum(np.cross(v[:-1],v[1:])[:,1]))
    if min(abs(np.asarray(signs))) < 6 or np.any(np.array(signs[1:])*signs[:-1]>=0):
        raise ValueError("Lost the opposing roll of the two streams")
    view=np.asarray(doc["replays"][0]["samples"])
    if np.max(frame_distance(view,contact)[at:])>.67:
        raise ValueError("The replay loses the crossing")
    if np.any(np.asarray(doc["expression"]["weights"])[7*clip["fps"]:]):
        raise ValueError("Yuyao must stop speaking before Tianlan appears")


def hesitation(doc):
    """Two interruptions by Su separated by the disciple's reply.
    Yue responds to the second one only after the pause."""
    dialogue(doc,("Su","Yue"),15.5,20)
    speech=np.asarray(doc["expression"]["weights"])
    if (np.max(speech[:110])<.99 or speech[112:321].any() or
        np.max(speech[322:359])<.79 or speech[360:].any()):
        raise ValueError("Su interrupts the apology or forgets the second question")
    tracks={m["name"]:m for m in doc["motion"]["tracks"]}
    for fixed in ("Su | stance","Baiyu | feet","Yue | feet"):
        if np.ptp(origins(tracks[fixed]),axis=0).max()>.00001:
            raise ValueError(f"A listener slid on the terrace: {fixed}")
    if np.ptp(tracks["Yue | neck"]["samples"][314:382],axis=0)[4]<.21:
        raise ValueError("Yue must look back at her master before speaking")
    camera=np.asarray(doc["replays"][0]["samples"])
    for mark,begin,end in (([4.45,11.421,-15.517],31,63),([3.781,11.397,-13.543],109,215),
                           ([6.417,11.417,-16.437],262,286),([6.617,11.417,-14.013],385,429)):
        if np.max(frame_distance(camera,mark)[begin:end])>.67:
            raise ValueError(f"Missing face at {begin}..{end}")


def zhenwu_array(doc):
    """Verify the actual addressable cast, not a sequence of event labels."""
    cast=doc["motion"]
    tracks={t["name"]:t for t in cast["tracks"]}
    actors=["Qingzhu"]+[f"Yaochi {i}"for i in range(1,7)]
    pills={name for name in tracks if name.endswith(" | swallow")}
    if pills!={a+" | swallow"for a in actors}:
        raise ValueError("There must be seven distinct seeds")
    windows=intervals(tracks[a+" | swallow"] for a in actors)
    if not (np.all(windows[:,:2]==0) and windows[0,2]<25.76<windows[0,3] and
            np.min(windows[1:,2])>windows[0,3] and np.max(windows[1:,3])<26.9):
        raise ValueError("The six companions must follow their leader")
    for actor,window in zip(actors,windows,strict=True):
        flight=origins(tracks[actor+" | flight"])
        if not (flight[0,2]-flight[212,2]>3.31 and np.ptp(flight[212:456,2])<.001
                and flight[614,1]-flight[-1,1]>.91):
            raise ValueError(f"Missing retreat or loss of strength: {actor}")
        wrist=tracks[actor+" | arm -1 | wrist"]
        rotation,offset=frames(wrist)
        bead=tracks[actor+" | swallow"]
        release=int((window[2]-.17)*24)
        held=rotation[::2][:release]@np.array(bead["pivot"])+offset[::2][:release]
        centre=origins(bead)
        if np.max(np.linalg.norm(held-centre[:release],axis=1))>.00008:
            raise ValueError(f"Seed is not in the hand: {actor}")
        mouth=origins(tracks[actor+" | neck"])
        tick=round(window[2]*24)
        if not (np.linalg.norm(centre[tick]-mouth[tick])<.179 and
                np.linalg.norm(centre[tick-39]-mouth[tick-39])>.27):
            raise ValueError(f"Seed fails to reach the lips: {actor}")
    blade=origins(tracks["Zhenwu | volley"])
    elder=origins(tracks["Ziping | returning"])
    if (np.argmin(blade[:,2])!=228 or np.ptp(elder[215:229],axis=0).max()>.0001
        or np.linalg.norm( elder[264]-elder[228])<3.):
        raise ValueError("The strike must precede the recoil")
    for name in ("Zhenwu | outer circle","Zhenwu | light"):
        q=np.asarray(tracks[name]["samples"])[265:432,3:]
        steps=np.minimum(np.linalg.norm(np.diff(q,axis=0),axis=1),np.linalg.norm(q[1:]+q[:-1],axis=1))
        if steps.min()<.006:
            raise ValueError("The disciples cannot stop the array")
    if np.ptp(np.asarray(tracks["Front | exhaustion"]["samples"])[306:421,3])<.13:
        raise ValueError("The first disciple never weakens")
    if np.ptp(np.asarray(tracks["Chen | stance"]["samples"]),axis=0).max()>.00001:
        raise ValueError("The sword demonstration was only contemplated")
    camera=np.vstack((np.array(doc["replays"][0]["samples"])[:-1],doc["replays"][1]["samples"]))
    for actor, window in zip(actors[1:], windows[1:], strict=True):
        mark = origins(tracks[actor + " | swallow"])
        tick = round((window[2] + .01) * 24)
        span = slice(tick - 4, tick + 2)
        if frame_distance(camera[span], mark[span]).max() > .81:
            raise ValueError(f"Yaochi companion out of frame: {actor}")
    for label,lo,hi,rise in (("Qingzhu | neck",33,75,.111),("Ziping | neck",207,280,.107),
                            ("Front | witness",317,352,.111),("Chen | neck",469,497,.111),
                            ("Qingzhu | swallow",572,620,0.)):
        target=origins(tracks[label])+[0,rise,0]
        if frame_distance(camera[lo:hi],target[lo:hi]).max()>.61:
            raise ValueError(f"Lost intended subject at {lo}..{hi}: {label}")


def call_for_help(doc):
    """The lower heel has a planned scuff, not a sliding walk. Check
    both ends of the stance and every sample on the supporting side."""
    tracks={row["name"]:row for row in doc["motion"]["tracks"]}
    left=origins(tracks["Ziping | sole -1"])
    right=origins(tracks["Ziping | sole +1"])
    if (np.ptp(left[168:],axis=0).max()>.00004 or abs(left[-1,2]-left[0,2]-5.1)>.001
        or np.ptp(right[168:,1])>.00004 or np.ptp(right[168:233],axis=0).max()>.00004
        or np.ptp(right[351:],axis=0).max()>.00004 or np.linalg.norm(left[-1]-right[-1])>.00004):
        raise ValueError("Foot drift on the stone causeway")
    # Pivots are at the original gait origin. Recover the real sole centre
    # under the boot rather than treating the pivot as a heel.
    shoe=tracks["Ziping | sole +1"]
    rot,offset=frames(shoe)
    base=np.asarray(shoe["pivot"])+[.107,.006,.037]
    ground=(rot@base+offset)[::2,2]
    if not (.103<np.ptp(ground[233:351])<.131 and np.abs(np.diff(ground[228:353])).sum()>.571):
        raise ValueError("The nervous scuff is missing")
    voice=np.array(doc["expression"]["weights"]).max(axis=1)
    if voice[:233].any() or voice[353:].any() or np.max(voice[237:261])<.97:
        raise ValueError("Whisper outside the sound barrier")
    neck=np.array(tracks["Ziping | neck"]["samples"])
    if np.ptp(neck[377:445,4])<.27:
        raise ValueError("The call interrupts him but he never looks up")
    slots={part.get("track") for part in doc["parts"]
           if doc["materials"][part["material"]]["journeySurface"]=="nephrite"}
    if slots!={doc["motion"]["tracks"].index(tracks["Ziping | arm -1 | wrist"])}:
        raise ValueError("The message slipped out of his hand")


def returning_flame(doc):
    """Follow a single casting from the bank, through the turn, back
    to the bank. A fast cut or a second projectile cannot satisfy this."""
    tracks={row['name']:row for row in doc["motion"]["tracks"]}
    palm=tracks["Fenkong | flame"]
    p=origins(palm)
    turn=141
    away=162
    hit=222
    if not (len(p)==481 and np.ptp(p[turn:away+1,0])<.0001
            and np.max(np.diff(p[:turn+1,0]))<.0001 and np.min(np.diff(p[away:hit+1,0]))>.001
            and np.max(np.linalg.norm(np.diff(p,axis=0),axis=1))<1.87):
        raise ValueError("Broken turn at the sword wall")
    distance=p[0,0]-p[turn,0]
    if not (distance>64. and (p[hit,0]-p[away,0])/(hit-away) > 2.*distance/(turn-6)):
        raise ValueError("Return flight too slow")
    source=origins(tracks["Fenkong | feet"])[0]
    if not (np.linalg.norm((p[hit]-source)[[0,2]])<.001
            and 1.01 < p[hit,1]-source[1] < 1.02 and abs(p[hit,0]-p[0,0])<.001):
        raise ValueError("The fist misses its caster")
    for key in ("gust","soil"):
        wave=tracks["Liyuan | "+key]
        if (np.linalg.norm(np.asarray(wave["pivot"])-source)>.001
                or wave["appearance"][0]!=hit/24 or wave["appearance"][3]<14.):
            raise ValueError("Blast must follow, not anticipate, contact")
    for name,row in tracks.items():
        if name.startswith("Fenkong | ") and not (row["appearance"][2]==hit/24 and row["appearance"][3]<9.45):
            raise ValueError("Caster visible after the blast")
    if np.ptp(origins(tracks["Chen | feet"]),axis=0).max()>.0001:
        raise ValueError("The sword wall must hold")
    camera=np.array(doc["replays"][0]["samples"])
    if np.max(frame_distance(camera,p)[19:hit+1])>.61:
        raise ValueError("The camera lost the reflected flame")


def shenjiang(doc):
    """Both hands and their carried objects settle together. The only
    remaining movement on Chen is his blink."""
    tracks=doc["motion"]["tracks"]
    for row in tracks:
        name=row["name"]
        values=np.array(row["samples"])
        if "eyelid" in name:
            continue
        interval=values[124:] if "| arm " in name else values
        if np.ptp(interval,axis=0).max()>.00001:
            raise ValueError(f"Stillness broken at the pass: {name}")
    for draw in doc["parts"]:
        if "track" not in draw:
            continue
        pigment=doc["materials"][draw["material"]]
        if max(pigment["emission"])>0 or pigment["journeySurface"] in {"swordTrace","sparks","lightning"}:
            raise ValueError("A sword without light cannot have an emissive attachment")
    hands=named(doc["motion"],"Chen | arm ",[f"{s:+} | {key}" for s in (-1,1) for key in ("upper","lower","wrist")])
    a,b=(origins(hands[f"{s:+} | wrist"]) for s in (-1,1))
    gap=b[:,0]-a[:,0]
    if not (gap[0]<.29 and gap[70]>1 and np.max(np.diff(gap[71:124]))<.002):
        raise ValueError("The sword cannot leave the scabbard")
    camera=np.array(doc["replays"][0]["samples"])
    for target,start,end in (([4.317,13.337,-12.917],28,76),([4.311,13.681,-13.313],160,202),
                             ([0.,33.117,-117.],263,282),([21.37,9.431,-38.71],346,360)):
        if np.max(frame_distance(camera,target)[start:end])>.43:
            raise ValueError(f"Lost the blade, swordsman, pass or river at {start}..{end}")


def retreating(doc):
    tracks={a["name"]:a for a in doc["motion"]["tracks"]}
    sign=tracks["Two fish | turn"]
    a,b,c,d=sign["appearance"]
    if (a,b)!=(0,0) or not 3.5<c<d<5.5:
        raise ValueError("The sign must disappear before the retreat")
    if np.ptp(origins(tracks["Watcher | feet"]),axis=0).max()>.00001:
        raise ValueError("The last witness followed the others")
    for name,start,end,length in (("Pilgrim",166,316,6.314),("Fellow",213,330,5.514)):
        p=origins(tracks[name+" | stride"])
        if (np.ptp(p[:start+1],axis=0).max()>.00001 or np.ptp(p[end:],axis=0).max()>.00001 or
            np.linalg.norm(p[-1]-p[0]-[0,0,length])>.0001 or
            p[start+11,2]-p[start,2]<.071):
            raise ValueError(f"{name}: unexpected timing on the walk back")
    view=np.asarray(doc["replays"][0]["samples"])
    for mark,i,j in (([6.917,.879,-17.331],31,49),([6.917,.87,-17.317],100,129),
                     ([3.531,2.97,-12.817],67,75),(origins(tracks["Pilgrim | neck"])+[0,.117,0],176,218),
                     (origins(tracks["Fellow | sole +1"]),274,286),
                     (origins(tracks["Fellow | neck"])+[0,.091,0],246,258)):
        if np.max(frame_distance(view,mark)[i:j])>.81:
            raise ValueError(f"Lost the departure between frames {i} and {j}")


def water_below(doc):
    """The only turning water-shaped object in this realm is the sign."""
    kinds={m["journeySurface"] for m in doc["materials"]}
    if "stillWater" not in kinds or kinds.intersection({"water","lakeDepth","shallowPond","cascade"}):
        raise ValueError("A current has entered the still pool")
    wet=[part for part in doc["parts"]
         if doc["materials"][part["material"]]["journeySurface"]=="stillWater"]
    if not wet or any("track" in p or "anchor" in p for p in wet):
        raise ValueError("Time-dependent ripples in the bright space")
    tracks={t["name"]:t for t in doc["motion"]["tracks"]}
    elder=origins(tracks["Keeper | feet"])
    listener=origins(tracks["Chen | feet"])
    axle=tracks["Two fish | turn"]
    if (np.ptp(elder,axis=0).max()>.00001 or np.ptp(listener,axis=0).max()>.00001 or
        np.max(abs(elder-listener-[0,0,-10]))>.0001 or
        np.max(abs((elder+listener)*.5+[0,3.63,0]-origins(axle)))>.0001):
        raise ValueError("Keeper, traveller and sign have lost their spacing")
    q=np.asarray(axle["samples"])[:,3:]
    if np.max(abs(q[:,[0,2]]))>.00001 or np.any(abs(np.sum(q[:-1]*q[1:],axis=1))>.999999):
        raise ValueError("The sign has tilted or stopped turning")
    speech=np.asarray(doc["expression"]["weights"])[:,0]
    if (speech[:276].any() or max(speech[276:339])<.95 or speech[340:377].any() or
        max(speech[377:442])<.75 or speech[442:].any()):
        raise ValueError("The keeper asks twice, with only a short rest between")
    view=np.asarray(doc["replays"][0]["samples"])
    for mark,i,j in (([4.937,6.117,-6.717],61,75),([5.357,7.29,-17.111],266,281),
                     ([4.937,9.743,-11.717],149,162),([5.017,7.617,-16.831],316,348),
                     ([5.017,7.617,-16.831],395,427)):
        if np.max(frame_distance(view,mark)[i:j])>.63:
            raise ValueError(f"Missed the witness, case or keeper at {i}..{j}")


def listening(doc):
    """Two short pulses precede the end of the walk. The visitor is
    already standing still by the time the third question is heard."""
    clip=doc["motion"]
    pulses=named(clip,"Soul light | pulse ",("0","1"))
    a,b=intervals([pulses["0"],pulses["1"]])
    if a[0]<5 or a[-1]+.17>b[0] or b[1]>=7.25 or b[-1]>9:
        raise ValueError("The two pulses no longer precede the approach")
    tracks={t["name"]:t for t in clip["tracks"]}
    route=origins(tracks["Ziping | stride"])
    if not (np.ptp(route[:175],axis=0).max()<.00001 and np.ptp(route[317:],axis=0).max()<.00001 and
            np.linalg.norm(route[-1]-route[0]-[0,0,-5.387])<.0001):
        raise ValueError("No pause at the end of the approach")
    face=np.asarray(tracks["Ziping | neck"]["samples"])[:,3]
    if not (face[376]>.047 and face[418]<-.063 and face[463]>-.027):
        raise ValueError("No relief after the third question")
    view=np.asarray(doc["replays"][0]["samples"])
    for mark,i,j in (([4.39,2.391,-16.7],42,69),([4.931,2.71,-10.947],146,188),
                     ([6.917,.879,-17.331],356,376),([6.115,2.981,-12.37],406,443),
                     (origins(tracks["Trial | flying sword"]),85,98),
                     (origins(tracks["Ziping | sole +1"]),246,265)):
        if np.max(frame_distance(view,mark)[i:j])>.61:
            raise ValueError(f"The trial leaves the frame between {i} and {j}")


def unlettered(doc):
    clip=doc["motion"]
    times=intervals(list(named(clip,"Nameless | aperture ",("0","1","2")).values()))
    if times[:,0].min()<6 or times[:,1].max()>8.1 or times[:,2].min()<15 or times[:,3].max()>17.5:
        raise ValueError("The light does not accompany the upward glances")
    tracks={t["name"]:t for t in clip["tracks"]}
    for name,a,b in (("Yuyao",213,344),("Fenye",303,354)):
        pitch=np.asarray(tracks[name+" | neck"]["samples"])[:,3]
        if pitch[99] < -.04 or pitch[456]<-.01 or pitch[a:b].max()>-.273 or (name=="Fenye" and pitch[233]<0):
            raise ValueError(f"Both must read the tablet before looking up in turn: {name}")
    view=np.asarray(doc["replays"][0]["samples"])
    for mark,a,b in (([4.117,9.851,-13.131],157,191),([6.11,9.823,-13.143],244,286),
                     ([5.117,9.26,-12.137],92,126),([5.137,15.073,-9.817],361,391)):
        if np.max(frame_distance(view,mark)[a:b])>.41:
            raise ValueError(f"Lost sight of the tablet, reader or skylight at {a}..{b}")


def recalled_vow(doc):
    """A recollection on the screen behind the group. It must never
    read as someone striking with a blade during the conversation."""
    clip=doc["motion"]
    labels=[str(i) for i in range(11)]
    group=named(clip,"Vow | remembered ",labels)
    order=[group[label] for label in labels]
    times=intervals(order)
    if (times[0,0]<13 or times[-1,-1]>18.5 or
        np.min(np.diff(times,axis=0))<.11 or times[:,2].min()-times[:,1].max()<1):
        raise ValueError("Vow is not a cascade after the discussion")
    view=np.asarray(doc["replays"][0]["samples"])
    for shade in order:
        pos=origins(shade)
        if (np.max(abs(pos[:,2]+19.594))>.001 or np.ptp(pos[:,0])>.0001 or
            not 0.2<pos[0,1]-pos[-1,1]<.25 or np.any(np.diff(pos[:,1])>.0001) or
            np.max(frame_distance(view,pos)[371:382])>.95):
            raise ValueError(f"A sword leaves the memory screen: {shade['name']}")
    for mark,a,b in (([4.71,18.837,-15.28],37,103),([4.22,18.837,-12.531],144,235),
                     ([4.71,18.837,-15.28],270,307),([5.117,18.67,-19.59],349,382)):
        if np.max(frame_distance(view,mark)[a:b])>.51:
            raise ValueError(f"Missing speaker or panel in the recollection at {a}..{b}")
    words,smile=np.asarray(doc["expression"]["weights"]).T
    if (words[:78].max()<.99 or words[118:265].any() or words[271:288].max()<.69 or
        words[307:].any() or smile[86:102].min()<.63):
        raise ValueError("Chen fails to smile or interrupts the rescue question")


CHECKS = {
    "zhenwu_array": zhenwu_array,
    "muted_jade": call_for_help,
    "returning_flame": returning_flame,
    "river_pass": shenjiang,
    "parting_bank": retreating,
    "inverted_pool": water_below,
    "soul_lamp": listening,
    "bare_scroll": unlettered,
    "bait_plan": recalled_vow,
    "held_answer": hesitation,
    "two_skies": inspect_currents,
    "moon_rescue": dream,
    "spring_witness": witness,
    "crystal_crossing": transfer,
    "four_patients": bedside,
    "twin_manuals": lessons,
    "one_use": exit_press,
    "jade_boxes": inventory,
    "two_lamps": summons,
    "broken_illusion": mirage,
    "closed_city": enclosure,
    "immortal_array": seal,
    "silent_news": awakening,
    "vacant_court": tears,
    "wall_strike": breach,
    "yang_mirror": exchange,
    "hidden_sign": bargain,
}
