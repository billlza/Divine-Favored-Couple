"""Verify the invitation, refusal and departure on the actual planked deck."""

import numpy as np
from book import PathProfile
from clearance import frames
from conversation_frame import camera_path, require_framing
from deck_party import REN_NAME, ROUTE, THROW, WANG
from movement import FPS
from procession_checks import travel
from prop_contact import bind_exported_pair, moving_meshes, seat
from tomb_checks import arm, expect, sleeve

FLOOR = "Deck | plank joints, tar caulking and tie bolts"
RAIL = "Gunwales | return rails and cleats"
RIGGING = "Silk and bamboo | paired outboard spars"
CLOUD = "Omen | a coil above the hair"
LEADER = "Wang Shouyi"


def glance(clip, count):
    tracks = {t["name"]: t for t in clip["tracks"]}
    eye = tracks[REN_NAME + " | upglance"]
    pivot = np.asarray(eye["pivot"])
    head_r, head_t = frames(tracks[REN_NAME + " | neck"])
    eye_r, eye_t = frames(eye)
    drift = np.linalg.norm((head_r - eye_r) @ pivot + head_t - eye_t, axis=1).max()
    cosine = ((head_r * eye_r).sum(axis=(1, 2)) - 1) * .5
    angle = np.arccos(np.clip(cosine, -1., 1.))
    if not (len(angle) == count and drift < .00017 and .271 < angle[388] < .281
            and np.max(angle[:375]) < .001 and np.max(angle[420:]) < .001):
        raise ValueError(f"Eye roll missed its hinge or cue: {drift:.6f} m, {angle.max():.5f} rad")


def hands(pieces, role):
    return [arm(pieces, f"{role} | arm {s:+}") for s in (-1, 1)]


def framing(native, clip, manifest):
    """Track the eyes or cloud through both continuous 16:10 playbacks.

    Smooth camera motion alone cannot rule out a pan across an empty
    stanchion. Check composition here, then inspect occlusion in Metal.
    """
    lens = camera_path(manifest)
    tracks = {track["name"]: track for track in clip["tracks"]}

    def pivot(name):
        joint = tracks[name]
        r, t = frames(joint)
        return r @ np.asarray(joint["pivot"]) + t

    faces = [pivot(name + " | swing Upper eyelid") for name in ("Chen", LEADER, WANG, REN_NAME)]
    faces.append(native.eye_centres())
    cloud = pivot(REN_NAME + " | over the rail") + [0, 2.071, 0]
    if lens.shape != (1825, 7) or cloud.shape != (1825, 3):
        raise ValueError("Incomplete barge composition samples")
    require_framing("grey_omen", lens, [*faces, cloud], aspect=1.6, margin=0.1)
    print(f"  Framing | {len(lens)} samples with a face or the omen inside the margins", flush=True)


def inspection(scene, native, clip, manifest):
    roles = (REN_NAME, LEADER, WANG)
    parts, count = moving_meshes(
        scene, lambda k: k in (FLOOR, RAIL, RIGGING, CLOUD) or k.split(" | ")[0] in roles, motion=clip
    )
    if count != 1825 or count != len(native.skin):
        raise ValueError("Missing deck poses")
    floor = parts[FLOOR]
    railing = parts[RAIL]
    cloud = parts[CLOUD]
    if floor.motion or railing.motion or cloud.motion is None:
        raise ValueError("Misplaced planks or floating cloud proxy")
    for name, field in ((WANG, "companionExpression"), (REN_NAME, "expression")):
        bind_exported_pair(scene, parts[name + " | visage"], manifest[field], count, ("Speak", "Resolve"))
    bind_exported_pair(scene, parts[WANG + " | hem and shoes"], manifest["cloth"], count, ("Gather", "Settle"))
    glance(clip, count)
    framing(native, clip, manifest)
    yaw = native.skin[:, native.index["head"], 0, 2]
    if np.ptp(yaw[1259:1326]) < .30:
        raise ValueError("Qingran no longer shakes her head")
    actors = {a: [p for name, p in parts.items() if name == a or name.startswith(a + " | ")]
              for a in (REN_NAME, LEADER)}
    arms = {role: hands(parts, role) for role in actors}
    start = round(THROW * FPS * 2)
    active = range(start - 17, start + 93)
    for s in (-1, 1):
        for name in actors:
            boot = parts[f"{name} | boot {s}"]
            seat(boot.points, floor, boot.name)
    print(f"  Upglance | {count} gaze samples, refusal and two pairs of planted shoes", flush=True)
    minimum = float("inf")
    for i in range(count):
        for name, meshes in actors.items():
            for piece in meshes:
                piece.step(i)
            for hand in arms[name]:
                sleeve(parts, i, hand, name)
        cloud.step(i)
        head = parts[REN_NAME + " | Combed hair"]
        gap = cloud.bound[0][2] - head.bound[1][2]
        if not .031 < gap < .47:
            raise ValueError(f"Detached grey coil at {i}/48, gap {gap}")
        coat = parts[REN_NAME + " | hem and shoes"]
        for s in (-1, 1):
            boot, shin, thigh = (parts[f"{REN_NAME} | {n}"] for n in (f"boot {s}", f"shin {s:+}", f"thigh {s:+}"))
            for leg in (boot, shin, thigh):
                expect(leg, coat, i)
            expect(boot, shin, i, True)
            expect(shin, thigh, i, True)
        if i not in active:
            continue
        for piece in actors[REN_NAME]:
            expect(piece, railing, i)
            expect(piece, parts[RIGGING], i)
            expect(piece, floor, i)
            for other in actors[LEADER]:
                expect(piece, other, i)
        palm = arms[LEADER][0][0]
        if abs(i-start) <= 1:
            minimum = min(minimum, min(parts[REN_NAME].geometry.find_nearest(p)[3] for p in palm.points))
    if not .031 < minimum < .571:
        raise ValueError(f"Missed over-rail gesture: {minimum} m")
    print(f"  Gunwale | {count} poses, closest approach of the open hand {1000*minimum:.2f} mm", flush=True)
    travel(PathProfile("grey_omen"), parts, count, WANG, ROUTE, floor.geometry)
