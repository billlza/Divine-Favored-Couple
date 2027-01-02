"""Validation shared by the asset checker and the half-frame corridor sweep."""

from base64 import b64decode
from dataclasses import dataclass

import numpy as np

# One dense pair per body or facial track. Validate the intended actor as well as
# the displacement limits. Names remain stable across the different visits.
# A gait tilts each side of the hem in turn. Only the primary
# walker has a pair of scanned, articulated skirt targets.
STEPS = {"grey_omen": 8, "unraised_hand": 15, "unfamiliar_jade": 8, "muted_jade": 12, "parting_bank": 14, "soul_lamp": 12, "crystal_crossing": 10, "roving_healers": 12, "yaochi_garden": 18, "yaochi_elixir": 32}

COMPANION_DRAPES = {"dragon_lake": ("Elder | current", .181, .491)}
FLIGHT_WINDOW = [12.61, 13.31, 20., 20.]

DRAPES = {
    "grey_omen": ("Wang Debiao | stride", .06, .231),
    "rain_stag": ("Li Buyi | stride", .06, .49),
    "night_dispatch": ("Wang Shouyi | wind", .137, .481),
    "unraised_hand": ("Wang Shouyi | stride", .06, .231),
    "unfamiliar_jade": ("Wang Shouyi | stride", .06, .231),
    "muted_jade": ("Ziping | stride", .06, .231),
    "parting_bank": ("Pilgrim | stride", .06, .231),
    "soul_lamp": ("Ziping | stride", .06, .231),
    "needle_light": ("Mending | tension", .09, .19),
    "crystal_crossing": ("Chen | stride", .06, .231),
    "four_patients": ("Dan Bai | stride", .06, .231),
    "two_lamps": ("Yuyao | stride", .043, .79),
    "dragon_lake": ("Xu An | current", .181, .491),
    "phoenix_litter": ("Yuyao | stride", .043, .79),
    "roving_healers": ("Messenger | stride", .06, .231),
    "yaochi_garden": ("Zhang | stride", .06, .231),
    "yaochi_elixir": ("Danyun | stride", .06, .231),
    "arena_final": ("Tang | stride", 0.01, 0.5),
    # From an upright mark to a .479 m knee drop and a further .108 m
    # transfer towards the heels. The two targets are both load-bearing.
    "dan_ruins": ("Zhou | silk", 0.45, 0.61),
    "reversed_rite": ("Daliang | silk", 0.45, 0.61),
}

GRIPS = {
    "closed_week": ("Chen | sleeve +1 | wrist", .011, .034),
    "unfamiliar_jade": ("Chen | sleeve +1 | wrist", .011, .034),
    "wall_strike": ("Zhao Ying | sleeve +1 | wrist", .011, .034),
    "crystal_crossing": ("Chen | arm +1 | wrist", .04, .08),
}


def check_grip(weights, fps):
    """Close through the curled knuckles, squeeze, then unfold in reverse."""
    w = np.asarray(weights)
    if (fps != 24 or w.ndim != 2 or len(w)<3 or w.shape[1]!=2 or not np.isfinite(w).all()
            or w.min()<0 or np.max(w.sum(1))>1.000001 or w[[0,-1]].any()
            or np.max(np.abs(np.diff(w,axis=0)))>.19
            or np.any((w[:,1]>0) & (w.sum(1)<.99999))):
        raise ValueError("Invalid finger closure")
    poses = np.where(w[:,0]>=.999, 1, np.where(w[:,1]>=.999, 2, 0))
    extremes=poses[poses!=0]
    if len(extremes)==0 or extremes[np.r_[True,np.diff(extremes)!=0]].tolist()!=[1,2,1]:
        raise ValueError("Missing or repeated grip")


def check_pull(weights):
    """Grip the door before it moves. Unfurl the thumb before walking away."""
    curve = np.asarray(weights)
    if (curve.shape != (481, 2) or curve[:302].any() or curve[402:].any()
            or not np.allclose(curve[323:383], [0, 1], atol=1.e-6, rtol=0)
            or not np.allclose(curve[[312, 391]], [1, 0], atol=1.e-6, rtol=0)
            or np.any(np.diff(curve[312:324, 1]) <= 0)
            or np.any(np.diff(curve[382:392, 1]) >= 0)):
        raise ValueError("Door grip lost its contact window")


RESPONDENTS = {
    "grey_omen": ("Wang Debiao | expression", "Resolve"),
    "rain_stag": ("Wang Shouyi | expression", "Resolve"),
    "black_smoke": ("Chen | expression", "Smile"),
    "golden_flame": ("Chen | expression", "Resolve"),
    "street_supper": ("Chen | expression", "Resolve"),
    "night_dispatch": ("Chen | expression", "Smile"),
    "qingfeng_visit": ("Qingfeng guest | expression", "Smile"),
    "black_saber": ("Chen | expression", "Resolve"),
    "roof_watch": ("Guest | expression", "Resolve"),
    "black_tide": ("Zhao Ying | expression", "Resolve"),
    "held_answer": ("Yue | expression", "Resolve"),
    "spring_witness": ("Yuyao | expression", "Resolve"),
    "twin_manuals": ("Lin | expression", "Resolve"),
    "jade_boxes": ("Su | expression", "Resolve"),
    "two_lamps": ("Envoy | expression", "Resolve"),
    "closed_city": ("Sleeper | expression", "Resolve"),
    "silent_news": ("Yuyao | expression", "Resolve"),
    "hidden_sign": ("Liu | expression", "Resolve"),
    "ghost_disc": ("Tokugawa | expression", "Resolve"),
    "jade_report": ("Yuning | expression", "Resolve"),
    "intercept": ("Courier | expression", "Resolve"),
    "auction": ("Bidder | expression", "Resolve"),
}

SPEAKERS = {
    "grey_omen": ("Ren Xiaozhao | expression", "Resolve"),
    "rain_stag": ("Li Buyi | expression", "Resolve"),
    "unraised_hand": ("Wang Shouyi | expression", "Resolve"),
    "stitched_turtle": ("Chen | expression", "Smile"),
    "closed_week": ("Chen | expression", "Resolve"),
    "elder_warning": ("Liu | expression", "Resolve"),
    "black_smoke": ("Wang Shouyi | expression", "Resolve"),
    "golden_flame": ("Danyun | expression", "Resolve"),
    "quiet_mirror": ("Baiyu | expression", "Smile"),
    "street_supper": ("Wang Shouyi | expression", "Resolve"),
    "night_dispatch": ("Wang Shouyi | expression", "Resolve"),
    "unfamiliar_jade": ("Wang Shouyi | expression", "Smile"),
    "qingfeng_visit": ("Chen | expression", "Smile"),
    "black_saber": ("Ren Wuchang | expression", "Resolve"),
    "roof_watch": ("Ren Wuchang | expression", "Resolve"),
    "black_tide": ("Chen | expression", "Resolve"),
    "zhenwu_array": ("Qingzhu | expression", "Resolve"),
    "muted_jade": ("Ziping | expression", "Resolve"),
    "inverted_pool": ("Keeper | expression", "Resolve"),
    "bait_plan": ("Chen | expression", "Smile"),
    "held_answer": ("Su | expression", "Resolve"),
    "moon_rescue": ("Yue | expression", "Smile"),
    "two_skies": ("Yuyao | expression", "Resolve"),
    "spring_witness": ("Zhang | expression", "Smile"),
    "crystal_crossing": ("Chen | expression", "Resolve"),
    "four_patients": ("Dan Bai | expression", "Resolve"),
    "twin_manuals": ("Chen | expression", "Resolve"),
    "jade_boxes": ("Liu | expression", "Resolve"),
    "two_lamps": ("Yuyao | expression", "Resolve"),
    "broken_illusion": ("Chen | expression", "Smile"),
    "closed_city": ("Guest | expression", "Resolve"),
    "silent_news": ("Herald | expression", "Resolve"),
    "immortal_array": ("Yuning | expression", "Smile"),
    "hidden_sign": ("Mei | expression", "Resolve"),
    "yang_mirror": ("Chen | expression", "Smile"),
    "wall_strike": ("Lin | expression", "Resolve"),
    "ghost_disc": ("Visitor | expression", "Smile"),
    "jade_report": ("Yuyao | expression", "Resolve"),
    "auction": ("Chen | expression", "Smile"),
    "star_chart": ("Wang | expression", "Smile"),
    "returned_gift": ("Chen | expression", "Smile"),
    "intercept": ("Daliang | expression", "Smile"),
    "silent_peak": ("Luo | expression", "Smile"),
    "hidden_errand": ("Dan pupil | expression", "Resolve"),
    "strange_ingredient": ("Danyun | expression", "Resolve"),
    "jiange_assembly": ("Su | expression", "Resolve"),
    "pepper_memory": ("Su | expression", "Resolve"),
    "quiet_reply": ("Mei | expression", "Resolve"),
    "lost_disciple": ("Taoist | expression", "Resolve"),
    "phoenix_litter": ("Yuyao | expression", "Resolve"),
    "roving_healers": ("Healer | expression", "Resolve"),
    "council": ("Zhang | expression", "Resolve"),
    "blood_kiln": ("Broadcast | expression", "Smile"),
    "sect_sendoff": ("Su | expression", "Resolve"),
    "sect_standoff": ("Su | expression", "Resolve"),
    "rosy_cliff": ("Su | expression", "Resolve"),
    "sword_tomb": ("Su | expression", "Resolve"),
    "yaochi_cell": ("Danyun | expression", "Resolve"),
}


@dataclass
class ShapePair:
    track: int
    weights: np.ndarray
    gather: np.ndarray
    settle: np.ndarray

    def apply(self, mesh, tick):
        g, s = self.weights[tick]
        return mesh + g * self.gather + s * self.settle


def check_impact_fold(w, fps):
    """The first landing, the launch and the flattening on the broken shells."""
    if fps != 24 or w.shape != (841, 2):
        raise ValueError("Invalid landing clock")
    ticks = np.arange(len(w))

    def ease(a, b):
        u = np.clip((ticks - a) / (b - a), 0, 1)
        return u*u*(3 - 2*u)

    landing = ease(88, 97) * (1 - ease(99, 117))
    settle = ease(645, 656)
    launch = ease(633, 644) * (1 - settle)
    if not np.allclose(w, np.column_stack((landing + launch, settle)), atol=1.e-6, rtol=0):
        raise ValueError("Missing landing, launch or cloth settling after the hoof strike")


def check_steps(weights, fps, steps):
    if fps != 24 or steps < 2 or not np.all(weights[[0,-1]]==0):
        raise ValueError("Expected a complete walk from and to rest")
    if np.any(np.min(weights,axis=1)>0) or np.max(np.abs(np.diff(weights,axis=0))) > .351:
        raise ValueError("Discontinuous or opposing skirt folds")
    poses=np.flatnonzero(np.max(weights,axis=1)>.97)
    holds=np.split(poses,np.flatnonzero(np.diff(poses)>1)+1)
    if len(holds)!=steps:
        raise ValueError(f"Expected {steps} steps")
    for i,hold in enumerate(holds):
        if not np.all(weights[hold,i%2]>.97):
            raise ValueError("Left and right steps must alternate")


def check_rise(weights, fps, *, urgent=False):
    """The urgent summons has one short approach. The litter scene
    also needs a pause to draw the curtain and a second run beyond."""
    steps = ((185, 215, 2),) if urgent else ((207, 257, 4), (284, 354, 6))
    if fps != 24 or weights.shape != (361 if urgent else 409, 2):
        raise ValueError("Unexpected departure duration")
    seat, billow = weights.T
    if not (np.all(seat[:159 if urgent else 166] == 1) and np.all(seat[steps[0][0]:] == 0)
            and np.all(np.diff(seat) <= 0)
            and np.max(np.abs(np.diff(seat))) < .083
            and np.max(np.abs(np.diff(billow))) < .33):
        raise ValueError("Discontinuous seat transfer")
    rest = np.ones(len(billow), dtype=bool)
    for start, end, count in steps:
        curve = billow[start:end+1]
        hits = np.count_nonzero((curve[:-1] <= .97) & (curve[1:] > .97))
        if hits != count or curve[0] or curve[-1]:
            raise ValueError("Skirt lost the footfall rhythm")
        rest[start + 1:end] = False
    if np.any(billow[rest]):
        raise ValueError("Walking folds outside the exit")


def check_bows(weights, fps, *, offering=False):
    """Count distinct supported bows. Each must reach the stone, hold
    briefly and return to a fully upright kneel before the next begins."""
    expected = 1 if offering else 3
    if fps != 24 or np.any(weights[0]) or not np.array_equal(weights[-1], [int(offering), 0]):
        raise ValueError("Incorrect stance before or after the bows")
    low = np.flatnonzero(weights[:, 1] >= .997)
    rests = np.split(low, np.flatnonzero(np.diff(low) > 1) + 1)
    if len(rests) != expected or any(len(group) < fps * .20 for group in rests):
        raise ValueError(f"Expected {expected} held bows")
    bounds = [0, *[group[-1] for group in rests]]
    stops = [*[group[0] for group in rests], len(weights)]
    for a, b in zip(bounds, stops, strict=True):
        if not np.any(weights[a:b, 0] > .97):
            raise ValueError("Missing return to an upright kneel")
    if np.max(abs(np.diff(weights, axis=0))) > .105:
        raise ValueError("A discontinuous transfer of weight")


def check_flight(weights, fps, *, trailing):
    """The two accelerations carry the coats at different times. The
    smaller rebound outlasts both the checked blade and the gaze.
    """
    first, second, rebound, end = (386, 413, 430, 441) if trailing else (378, 406, 424, 434)
    if fps != 24 or weights.shape != (481, 2):
        raise ValueError("Wrong clock for the airborne exchange")
    if (np.any(weights[:344]) or np.any(weights[end:]) or np.any(np.min(weights, axis=1) > 0)
            or np.max(np.abs(np.diff(weights, axis=0))) > .151):
        raise ValueError("Discontinuous flight folds or a moving rest")
    if (tuple(np.argmax(weights, axis=0)) != (first, second)
            or min(weights[first, 0], weights[second, 1]) < .99
            or not .159 < weights[rebound, 0] < .251):
        raise ValueError("Lost the two advances or the delayed recovery")


RESPONSES = {"four_patients": tuple(f"Bed {i} | expression" for i in range(1,5))}


def responses(doc):
    group = RESPONSES.get(doc.get("route"), ())
    if bool(group) != ("responses" in doc):
        raise ValueError("Missing or unexpected response cast")
    values = doc.get("responses", [])
    if not isinstance(values, list) or len(values) != len(group):
        raise ValueError("Incomplete response cast")
    return zip(group, values, strict=True)


def read_pair(doc, indices, field, *, response=None):
    """All vertices on the dedicated track, and only those vertices, must
    access this dense table. Validate before the walk can be sampled."""
    expression = field in ("expression","companionExpression")
    faces = RESPONDENTS if field == "companionExpression" else SPEAKERS
    value = response[1] if response else doc[field]
    motion = doc["motion"]
    track, first, count = (value[k] for k in ("track", "firstVertex", "vertexCount"))
    if not (
        all(type(i) is int for i in (track, first, count))
        and 0 <= track < len(motion["tracks"])
        and 3 <= count <= 32768
        and 0 <= first <= doc["vertexCount"] - count
    ):
        raise ValueError("Morph range is out of bounds")
    bone = motion["tracks"][track]
    if expression and doc.get("route") not in faces:
        raise ValueError("Unexpected speaker in this chapter")
    if response:
        joint, lower, upper = response[0], 0.003, 0.021
        expression = True
    elif expression:
        joint, lower, upper = faces[doc["route"]][0], 0.003, 0.021
    elif field == "grip" and doc.get("route") in GRIPS:
        joint, lower, upper = GRIPS[doc["route"]]
    elif field == "companionCloth" and doc.get("route") in COMPANION_DRAPES:
        joint, lower, upper = COMPANION_DRAPES[doc["route"]]
    elif field == "cloth" and doc.get("route") in DRAPES:
        joint, lower, upper = DRAPES[doc["route"]]
    else:
        raise ValueError("Unexpected drape in this chapter")
    if bone["name"] != joint or "hemScale" in bone:
        raise ValueError("Incompatible morph bone")
    if doc["route"] == "dragon_lake":
        if bone.get("appearance") != FLIGHT_WINDOW:
            raise ValueError("Flight cloth separated from the airborne cast")
    elif doc["route"]=="silent_peak":
        if bone.get("appearance")!=[8.25,8.667,20.,20.]:
            raise ValueError("Expression must arrive with Luo")
    elif "appearance" in bone:
        raise ValueError("Incompatible morph bone")
    seen = np.zeros(count, dtype=bool)
    for part in doc["parts"]:
        a = part["firstIndex"]
        vi = indices[a : a + part["indexCount"]]
        in_span = (vi >= first) & (vi < first + count)
        if part.get("track") == track:
            if not in_span.all():
                raise ValueError("Morph misses part of its rig")
            seen[vi - first] = True
        elif in_span.any():
            raise ValueError("Morph shares vertices with another rig")
    if not seen.all():
        raise ValueError("Unreferenced morph vertex")
    w = np.asarray(value["weights"], dtype=float)
    if not (
        w.shape == (len(bone["samples"]), 2)
        and np.isfinite(w).all()
        and w.min() >= 0
        and w.max() <= 1
        and w.sum(axis=1).max() <= 1.000001
        and np.all(w[motion["still"]] == 0)
        and np.all(w.max(0) > 0.97)
    ):
        raise ValueError("Invalid morph curve")
    if field == "cloth" and doc["route"] == "rain_stag":
        check_impact_fold(w, motion["fps"])
    elif field == "cloth" and doc["route"] == "needle_light":
        if (motion["fps"] != 24 or len(w) != 481
                or not np.allclose(w[[0, 133, 227, 358]], [[0, 0], [1, 0], [0, 1], [.81, 0]], atol=.0001, rtol=0)
                or np.abs(np.diff(w, axis=0)).max() > .047):
            raise ValueError("Lost the two needle pulls or the intervening slack")
    elif field == "cloth" and doc["route"] == "night_dispatch":
        if (motion["fps"] != 24 or w.shape != (481, 2)
                or not np.allclose(w[[27, 240, 457]], ((1, 0), (0, 0), (0, 1)), atol=1.e-6, rtol=0)
                or np.abs(np.diff(w, axis=0)).max() > 0.091):
            raise ValueError("Interrupted wake of the flying sword")
    elif field == "grip":
        check_grip(w, motion["fps"])
        if doc["route"] == "crystal_crossing":
            check_pull(w)
    elif doc["route"] == "dragon_lake":
        check_flight(w, motion["fps"], trailing=field == "companionCloth")
    elif not expression and doc["route"] in {"dan_ruins", "reversed_rite"}:
        check_bows(w, motion["fps"], offering=doc["route"] == "reversed_rite")
    elif not expression and doc["route"] in {"phoenix_litter", "two_lamps"}:
        check_rise(w, motion["fps"], urgent=doc["route"] == "two_lamps")
    elif not expression and doc["route"] in STEPS:
        check_steps(w,motion["fps"],STEPS[doc["route"]])
    raw = b64decode(value["targets"], validate=True)
    if len(raw) != 64 * count:
        raise ValueError("Invalid morph target size")
    targets = np.frombuffer(raw, dtype="<f4").reshape(count, 4, 4)
    deltas = targets[:, ::2, :3]
    normals = targets[:, 1::2, :3]
    distance = np.linalg.norm(deltas, axis=2)
    if not (
        np.isfinite(targets).all()
        and (targets[:, :, 3] == 0).all()
        and distance.max() <= upper
        and np.all(distance.max(axis=0) > lower)
        and np.allclose(np.linalg.norm(normals, axis=2), 1, rtol=0, atol=0.001)
    ):
        raise ValueError("Invalid morph target vectors")
    interp = np.empty((2 * len(w) - 1, 2))
    interp[::2] = w
    interp[1::2] = (w[:-1] + w[1:]) * 0.5
    return ShapePair(track, interp, deltas[:, 0].astype(float), deltas[:, 1].astype(float))


def check_poses(doc, indices, vertices):
    """Validate every required shape and give the sweep an independent
    displacement envelope per joint. A partial pair is not a valid walk.
    """
    name = doc.get("route")
    if (("cloth" in doc) != (name in DRAPES) or ("expression" in doc) != (name in SPEAKERS)
            or ("grip" in doc) != (name in GRIPS)
            or ("grip" in doc and any(k in doc for k in ("companionExpression", "companionCloth", "responses")))
            or ("companionCloth" in doc) != (name in COMPANION_DRAPES)
            or ("companionExpression" in doc) != (name in RESPONDENTS)
            or ("companionCloth" in doc and ("expression" in doc or "cloth" not in doc))
            or ("companionExpression" in doc and "expression" not in doc)):
        raise ValueError("Missing or unexpected shape bindings")
    channels = {}
    for key in ("grip", "cloth", "companionCloth", "expression", "companionExpression"):
        if key in doc:
            pair = check_shape(doc, indices, vertices, key)
            if pair.track in channels:
                raise ValueError("Repeated shape track")
            channels[pair.track] = pair
    active = None
    for response in responses(doc):
        pair = check_shape(doc, indices, vertices, "responses", response=response)
        support = np.any(pair.weights != 0, axis=1)
        if pair.track in channels or (active is not None and (active & support).any()):
            raise ValueError("Overlapping or repeated response shapes")
        active = support if active is None else active | support
        channels[pair.track] = pair
    return channels


def check_shape(doc, indices, vertices, key, *, response=None):
    """Read back the actual octahedral rest normals. The shape deltas must
    preserve real triangles and the normals must stay in the same hemisphere."""
    pair = read_pair(doc, indices, key, response=response)
    v = response[1] if response else doc[key]
    first = v["firstVertex"]
    rows = vertices[first : first + v["vertexCount"]]
    uv = rows[:, 6:8]
    normals = np.column_stack((uv, 1 - np.abs(uv).sum(axis=1)))
    normals[:, :2] -= np.copysign(1, uv) * np.maximum(0, -normals[:, 2:])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    targets = np.frombuffer(b64decode(v["targets"], validate=True), dtype="<f4").reshape(-1, 4, 4)
    if np.min(np.einsum("nic,nc->ni", targets[:, 1::2, :3], normals)) <= 0:
        raise ValueError("Morph normal reverses during interpolation")
    faces = indices.reshape(-1, 3)
    faces = faces[(faces[:, 0] >= first) & (faces[:, 0] < first + len(rows))] - first
    for tick in np.unique(pair.weights, axis=0, return_index=True)[1]:
        pts = pair.apply(rows[:, :3], tick)
        a, b, c = (pts[vi] for vi in faces.T)
        if (np.linalg.norm(np.cross(b - a, c - a), axis=1) <= 1e-11).any():
            raise ValueError(f"Collapsed morph at {tick / 48:.4f}s")
    return pair
