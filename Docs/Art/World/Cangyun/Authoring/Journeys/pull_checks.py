"""Fitted screen, grip, pull and stride in the reopened Blender model."""

from itertools import product

import numpy as np

from book import PathProfile
from drape_checks import check_grip, check_pull, check_steps
from lens_checks import near_field
from movement import FPS
from pocket import LAND
from procession_checks import grip_index, paving, touch, travel
from prop_contact import cloth_poses, moving_meshes, shape_poses
from quiet_visit import WALK
from tomb_checks import arm, expect
from transfer_checks import ARRIVAL, DEPARTURE


def controls(scene, clip):
    def wanted(k):
        return (
            k in ("Chen", "Dan Bai")
            or k.startswith(
                (
                    "Chen | arm",
                    "Chen | hem",
                    "Chen | thigh",
                    "Chen | shin",
                    "Chen | boot",
                    "Dan Bai | arm",
                    "Dan Bai | hem",
                    "Desk | sleeve",
                    "Desk | chest",
                    "Desk | shoes",
                    "Study | desk",
                    "Study | touch",
                    "Study | frame",
                    "Stillness | silk",
                    "Stillness | lined",
                )
            )
            or k in (DEPARTURE + " | shell", ARRIVAL + " | shell")
        )

    ms, n = moving_meshes(scene, wanted, motion=clip)
    if n != 961 or clip["fps"] != FPS:
        raise ValueError("Wrong handoff clock")
    curve = cloth_poses(scene, ms["Chen | hem and shoes"], n)
    check_steps(curve[::2], FPS, WALK.steps)
    fingers = shape_poses(scene, ms["Chen | arm +1 | palm"], n, ("Curl", "Clench"))
    check_grip(fingers[::2], FPS)
    check_pull(fingers[::2])
    return ms, n


def grip_pins(palm, door):
    """Pin a different pad on each digit. Keep the same five material
    points through the entire stroke, including the interpolated frames.
    """
    from company import fittings
    from shaft_hand import finger_weights

    spec = fittings("porter")
    source = spec["hand"]
    if len(palm.points) != len(source):
        raise ValueError("Lost the hand fitting at the door")
    digits = finger_weights(source, spec["knuckles"], spec["fingers"]).argmax(axis=1)
    pins = []
    for digit in range(5):
        tips = np.flatnonzero((digits == digit) & (source[:, 2] >= 0.073))
        if not len(tips):
            raise ValueError(f"Missing finger {digit} at the pull")
        pins.append(min(tips, key=lambda k: touch(palm, door, k)))
    return pins


def palm_join(hand, wrist, tick):
    """Sample the two skin normals meeting at every contact polygon.

    This is a join between two bones. There must be overlap here, but
    it must read as one surface in both the hook and the relaxed pose.
    """
    pairs = hand.geometry.overlap(wrist.geometry)
    if not pairs:
        raise ValueError(f"Detached wrist at {tick}/48")

    def normals(mesh, faces):
        # Smoothly shaded quads. Use both triangles of each face,
        # independent of which diagonal the renderer chooses.
        corners = np.asarray([mesh.faces[i] for i in faces])
        if corners.ndim != 2 or corners.shape[1] != 4:
            raise ValueError(f"Contact reached a capped wrist at {tick}/48")
        a, b, c, d = mesh.points[corners].transpose(1, 0, 2)
        area = np.cross(c - a, d - b)
        length = np.linalg.norm(area, axis=1)
        if not np.isfinite(length).all() or np.min(length) < 1.0e-11:
            raise ValueError(f"Collapsed wrist face at {tick}/48")
        return area / length[:, None]

    i, j = np.asarray(pairs).T
    cosine = np.einsum("ij,ij->i", normals(hand, i), normals(wrist, j))
    return float(np.rad2deg(np.arccos(np.clip(cosine.min(), -1.0, 1.0))))


def check_window_view(scene):
    """Check the parallax behind the sitter from a fixed eye in the doorway.

    Distances are actual Blender metres. Keep the sky open above the low
    bridge and retain a gap between the eaves and the far mountains.
    """
    from mathutils.bvhtree import BVHTree

    from meditation import FIRST_LIGHT, ROOM

    def geometry(name):
        m = scene.objects[name]
        return BVHTree.FromPolygons(
            [m.matrix_world @ v.co for v in m.data.vertices], [p.vertices[:] for p in m.data.polygons]
        )

    bvh = geometry("Passage | islands behind bamboo")
    city = geometry("Study | skyline")
    # The reveal and the exchange on the veranda look through different
    # gaps. Test both against the city, including above the eaves.
    for index, eye in enumerate(((4.913, ROOM - 0.217, 19.801), (1.743, 103.027, 20.237))):
        for x in range(-44, 45):
            for z in range(-18, 29):
                ray = (1, x * 0.013, z * 0.014)
                if index == 0 and ray[1] ** 2 + (ray[2] - 0.176) ** 2 > 0.16:
                    continue
                point, _, _, depth = city.ray_cast(eye, ray, 191.0)
                if point is not None and point.z > 3 and bvh.ray_cast(eye, ray, depth)[0] is None:
                    raise ValueError(f"Apartment towers visible from the quiet room at {point}")
    origin = np.array((3.87, ROOM, FIRST_LIGHT + 1.15))
    depths = []
    for height in (0.461, 0.81, 1.173, 1.53, 1.91, 2.24):
        for step in range(-5, 6):
            target = np.array((8.03, ROOM + step * 0.174, FIRST_LIGHT + height))
            p, _, _, _ = bvh.ray_cast(origin, target - origin, 140.0)
            depths.append(float("inf") if p is None else p[0])
    x = np.array(depths)
    if not (
        np.sum(x < 14) >= 2
        and np.sum((x > 21) & (x < 30)) >= 8
        and np.sum((x > 34) & (x < 44)) >= 8
        and np.sum((x > 65) & np.isfinite(x)) >= 8
        and np.isinf(x).sum() >= 10
    ):
        raise ValueError("Lost the bamboo, bridge, pavilion, ridge or sky behind the round window")
    print("Round window | independent depth samples", len(x), "open sky", int(np.isinf(x).sum()))


def inspect_transfer(scene, clip, manifest):
    check_window_view(scene)
    first, second = manifest["replays"]
    for key in ("Study | desk", "Study | gallery", "Study | reading alcove"):
        near_field(scene, key, first)
    for key in ("Stillness | lined chamber", "Passage | timber and stone"):
        near_field(scene, key, second)
    ms, n = controls(scene, clip)
    front = ms["Stillness | silk and lattice"]
    wall = ms["Stillness | lined chamber"]
    orb = ms[DEPARTURE + " | shell"]
    other = ms[ARRIVAL + " | shell"]
    jacket = [m for k, m in ms.items() if k.startswith("Desk |")]
    desk = [ms["Study | " + k] for k in ("desk", "frame and rear cameras", "touchscreen")]
    a = ms["Desk | sleeve +1 | palm"]
    left, right = [arm(ms, "Chen | arm " + s) for s in ("-1", "+1")]
    hem = ms["Chen | hem and shoes"]
    legs = [m for k, m in ms.items() if k.startswith(("Chen | shin", "Chen | thigh"))]
    secondary = [m for k, m in ms.items() if k.startswith("Dan Bai")]
    paths = [(a, orb, 0, 312), (left[0], other, 522, 960), (right[0], front, 647, 763)]
    pins = {}
    readings = [[], [], []]
    pads, contacts = [], []
    joins = []
    probed = set()
    edges = [set(face) for face in right[0].faces]
    common = [
        *product(left, right),
        *product((left[0], right[0], left[1], right[1]), legs),
        *product((*left, *right, hem, ms["Chen"]), (front, wall)),
        *product(jacket, desk),
    ]
    for s in ("-1", "+1"):
        palm, cuff, *_ = arm(ms, "Dan Bai | arm " + s)
        common.append((palm, cuff))
        common.extend(product((palm, cuff), (ms["Dan Bai"], ms["Dan Bai | hem and shoes"])))

    def tick(i, actors):
        palm = right[0]
        joins.append(palm_join(palm, right[3], i))
        # A rigid transform cannot create a self intersection, so check
        # each different pair of finger weights just once.
        shape = tuple(palm.targets[0][i])
        if shape not in probed:
            for u, v in palm.geometry.overlap(palm.geometry):
                if u < v and edges[u].isdisjoint(edges[v]):
                    raise ValueError(f"Fold inside the pulling hand at {i}/48")
            probed.add(shape)
        for m in [*jacket, *secondary, front, orb, other]:
            m.step(i)
        for x, y in common:
            expect(x, y, i)
        if i <= 354:
            for piece in jacket + desk:
                expect(orb, piece, i)
            if i >= 312:
                bottom = orb.points[orb.points[:, 2].argmin()]
                if np.linalg.norm(bottom - LAND) > 0.000067:
                    raise ValueError(f"Crystal moved off screen at {i}/48")
        if i >= 474:
            for piece in [*actors, front, wall, *secondary]:
                expect(other, piece, i)
            for x, y in product(actors, secondary):
                expect(x, y, i)
        if 647 <= i <= 763:
            if not pads:
                pads.extend(grip_pins(right[0], front))
            contacts.append([touch(right[0], front, k) for k in pads])
        for k, (hand, item, lo, hi) in enumerate(paths):
            if lo <= i <= hi:
                if i == lo:
                    pins[k] = grip_index(hand, item)
                readings[k].append(touch(hand, item, pins[k]))

    ground = paving(scene, "Passage | timber and stone")
    travel(PathProfile("crystal_crossing"), ms, n, "Chen", WALK, ground, measure=tick)
    if len(joins) != n or max(joins) > 47 or max(joins[647:764]) > 41:
        raise ValueError(f"Broken wrist transition at {np.argmax(joins)}/48")
    print(f"Quiet wrist | {len(probed)} distinct flexions, worst join {max(joins):.2f} degrees")
    gaps = np.asarray(contacts)
    if (
        gaps.shape != (117, 5)
        or not np.isfinite(gaps).all()
        or gaps.min() < 0.00012
        or gaps.max() > 0.0009
        or np.ptp(gaps, axis=0).max() > 0.00005
    ):
        raise ValueError("A finger slides on or leaves the door pull")
    print("Quiet grip · five pad distances in mm", (1000 * gaps.mean(0)).round(3))
    for measured, (hand, _, lo, hi) in zip(readings, paths, strict=True):
        if len(measured) != hi - lo + 1 or min(measured) < 0.00012 or max(measured) > 0.00065:
            raise ValueError(f"Lost contact at {hand.name}")
        print(
            f"{hand.name}: {len(measured)} contacts at {min(measured) * 1000:.3f}–{max(measured) * 1000:.3f} mm"
        )
