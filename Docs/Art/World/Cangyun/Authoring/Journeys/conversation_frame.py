"""Measure who stays in the frame during a moving conversation.

Use the shipped projection, head motion and the halfway interpolated
samples. A rail can be perfectly smooth while it pans past both faces.
Measure occlusion against static game triangles, including the slab
between the observers and the player on the lower floor.
"""

import numpy as np
from sightlines import intersections, stationary_faces
from vision_checks import origins


def half_steps(rows):
    values = np.asarray(rows, dtype=float)
    result = np.empty((2 * len(values) - 1, values.shape[1]))
    result[::2] = values
    result[1::2] = (values[1:] + values[:-1]) / 2
    return result


def normalized(rays):
    lengths = np.linalg.norm(rays, axis=1)
    if not np.isfinite(lengths).all() or lengths.min() < 1e-6:
        raise ValueError("Degenerate conversation camera")
    return rays / lengths[:, None]


def sight_is_clear(origins, targets, vertices, triangles):
    """Trace one segment per camera time. Crop triangles by both endpoint
    clouds, then by successive sections of the take. Keep triangle extents,
    since the slab hiding the fight can be wider than the entire shot.
    """
    if origins.shape != targets.shape or not len(targets):
        raise ValueError("Empty or mismatched view segment list")
    bounds = vertices[triangles]
    lower, upper = bounds.min(axis=1), bounds.max(axis=1)
    del bounds
    active = np.arange(len(triangles))

    def crop(start, end, subset):
        low = np.minimum(start.min(axis=0), end.min(axis=0))
        high = np.maximum(start.max(axis=0), end.max(axis=0))
        return subset[((lower[subset] <= high) & (upper[subset] >= low)).all(axis=1)]

    active = crop(origins, targets, active)
    clear = np.ones(len(targets), dtype=bool)
    for first in range(0, len(targets), 32):
        view = slice(first, first + 32)
        parts = crop(origins[view], targets[view], active)
        if not len(parts):
            continue
        points, faces = np.unique(triangles[parts], return_inverse=True)
        surface, faces = vertices[points], faces.reshape(-1, 3)
        for idx, (eye, goal) in enumerate(zip(origins[view], targets[view], strict=True), first):
            line = goal - eye
            distance = np.linalg.norm(line)
            if not distance > 0.1:
                raise ValueError("Subject inside the near plane")
            clear[idx] = not intersections(eye, (line / distance)[None, :], distance, surface, faces)[0]
    return clear


def require_subject(doc, names, *, first=0, last=None, aspect=4 / 3, geometry=None):
    """A face in the open 4:3 core is inside either wider Mac framing.
    Endpoints are inclusive movie ticks. The eyelid pivot moves with the
    head but, unlike its vertices, does not turn away during a blink.
    """
    tracks = {t["name"]: t for t in doc["motion"]["tracks"]}
    (take,) = doc["replays"]
    count = len(take["samples"])
    if last is None:
        last = count - 1
    if not names or not 0 <= first < last < count or not 0 < aspect <= 1.6:
        raise ValueError("Invalid conversation interval")
    interval = slice(first, last + 1)
    camera = half_steps(take["samples"][interval])
    marks = []
    for name in names:
        lid = tracks.get(name + " | swing Lower eyelid")
        if lid is None or len(lid["samples"]) != count:
            raise ValueError(f"{name}: missing or mistimed eye line")
        marks.append(half_steps(origins(lid)[interval]))
    require_framing(take["note"], camera, marks, first=first, aspect=aspect, geometry=geometry)


def require_framing(label, camera, marks, *, aspect, first=0, margin=0, geometry=None):
    """Check the projection of moving subjects at every tick and midpoint."""
    if not marks or not 0 < aspect <= 1.6 or not 0 <= margin < 1:
        raise ValueError("Invalid subject bounds")
    eye, aim, lens = camera[:, :3], camera[:, 3:6], camera[:, 6]
    front = normalized(aim - eye)
    right = normalized(np.cross(front, [0, 1, 0]))
    up = np.cross(right, front)
    radius = (1 - margin) * np.tan(np.deg2rad(lens / 2))
    present = np.zeros(len(camera), dtype=bool)
    for target in marks:
        if target.shape != eye.shape or not np.isfinite(target).all():
            raise ValueError(f"{label}: invalid subject trajectory")
        offset = target - eye
        depth = (offset * front).sum(axis=1)
        across = abs((offset * right).sum(axis=1))
        height = abs((offset * up).sum(axis=1))
        in_frame = (depth > 0.1) & (np.maximum(across / aspect, height) < depth * radius)
        needed = in_frame & ~present
        if geometry is None:
            present |= in_frame
        elif needed.any():
            present[needed] = sight_is_clear(eye[needed], target[needed], *geometry)
    if not present.all():
        gaps = np.flatnonzero(~present) / 2 + first
        raise ValueError(f"{label}: no subject at tick {gaps[0]:g}, {len(gaps)} missing samples")


# These dialogue scenes change the subject of the shot without a cut.
# An inspection target can anchor a static prop, but moving faces and
# wrists must be evaluated on the same clock as the lens.
_HANDOFFS = {
    "elder_warning": (("Liu", "Chen"), ("Baji | lids -1 hinge",), ()),
    "street_supper": (
        ("Chen", "Wang Shouyi"), ("Wang Shouyi | arm +1 | wrist", "Chen | sleeve -1 | wrist"), ("strip",)
    ),
    "scarred_gate": (("Lin", "Chen"), (), ("pile", "scorch", "scar", "gate")),
    "qingfeng_visit": (
        ("Chen", "Qingfeng guest", "Qingfeng companion", "Qingfeng attendant"), (), ("medicine", "gifts")
    ),
    "rain_stag": (("Wang Shouyi", "Li Buyi", "Kunlun West", "Kunlun East", "Kunlun Rear"),
                  (), ("shells", "master")),
}


def camera_path(doc):
    """Join successive takes at the one common, stationary inspection frame."""
    takes = doc["replays"]
    if not takes or any(len(t["samples"]) < 2 for t in takes):
        raise ValueError(f"{doc['route']}: missing take")
    rows = list(takes[0]["samples"])
    for take in takes[1:]:
        if not np.array_equal(rows[-1], take["samples"][0]):
            raise ValueError(f"{doc['route']}: camera jumped at the hold")
        rows.extend(take["samples"][1:])
    return half_steps(rows)


def require_exchange(doc, faces, joints, notes, *, added=()):
    name = doc["route"]
    camera = camera_path(doc)
    tracks = {t["name"]: t for t in doc["motion"]["tracks"]}
    inspections = {t["note"]: t["target"] for t in doc["inspections"]}
    marks = list(added)
    lids = [role + " | swing Lower eyelid" for role in faces]
    for key in [*lids, *joints]:
        if key not in tracks:
            raise ValueError(f"{name}: missing subject {key}")
        marks.append(half_steps(origins(tracks[key])))
    for note in notes:
        target = inspections.get(name + "." + note)
        if target is None or np.shape(target) != (3,):
            raise ValueError(f"{name}: missing target {note}")
        marks.append(np.broadcast_to(target, (len(camera), 3)))
    if name == "scarred_gate":
        # The first bank of shells continues ten metres up the street.
        marks.append(np.broadcast_to([-7.79, 5.61, 54.17], (len(camera), 3)))
    require_framing(name, camera, marks, aspect=1.6, margin=0.1)


def check_lead_exchange(doc, native):
    """Use the skinned eye centres from the Blender verification pass."""
    from book import BASIS

    marks = [native.eye_centres()]
    notes = ()
    if doc["route"] == "stitched_turtle":
        notes = ("green", "red")
        for side in ("L", "R"):
            hand = native.index["hand_" + side]
            marks.append(native.place(native.world[:, hand, :3, 3]) @ BASIS.T)
    require_exchange(doc, ("Chen",), (), notes, added=marks)


# The first section of the bridge take follows the spiders below the road.
DIALOGUES = {
    "black_tide": (("Chen", "Zhao Ying"), 146),
    "roof_watch": (("Lin", "Guest", "Ren Wuchang", "Onlooker"), 0),
}


def check_dialogue(doc, positions, indices):
    if doc["route"] in _HANDOFFS:
        require_exchange(doc, *_HANDOFFS[doc["route"]])
    if doc["route"] in DIALOGUES:
        names, start = DIALOGUES[doc["route"]]
        walls = stationary_faces(doc, indices)
        require_subject(doc, names, first=start, geometry=(positions[:, :3], walls))
