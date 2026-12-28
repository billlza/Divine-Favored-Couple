"""Read the packaged forearm and all fifteen moving joints back at 48 Hz."""

import numpy as np
from hand_pivots import NAMES
from hanging_sleeve import hanging_sleeve
from mathutils.bvhtree import BVHTree
from movement import FPS
from sight_marks import CLOCK


class RightHand:
    def __init__(self, native, arms):
        # Join only true seam duplicates. Adjacency in the anatomical
        # surface is what matters when testing non-neighbouring faces.
        selection = (arms.rest[:, 0] > 0.1) & (arms.rest[:, 1] < 1.01)
        faces = arms.faces[np.all(selection[arms.faces], axis=1)]
        used, ids = np.unique(faces, return_inverse=True)
        points, chosen, domain = np.unique(arms.rest[used], axis=0, return_index=True, return_inverse=True)
        self.sample = used[chosen]
        self.rest = points
        self.faces = domain.ravel()[ids].reshape(-1, 3)
        self.neighbors = [set(triangle) for triangle in self.faces]
        dominant = arms.bones[self.sample, 0]
        self.finger = [dominant == native.index[k] for k in NAMES[2::3]]
        if any(np.count_nonzero(b) < 43 for b in self.finger):
            raise ValueError("Missing fingertip")
        core = dominant == native.index["hand_R"]
        front = np.isin(dominant, [native.index[k] for k in NAMES[3:9]])
        self.palm = self.faces[np.all(core[self.faces], axis=1)]
        self.first = self.faces[np.all(front[self.faces], axis=1)]

    def check(self, pose, i):
        x = pose[self.sample]
        tree = BVHTree.FromPolygons(x, self.faces, all_triangles=True)
        for a, b in tree.overlap(tree):
            if a < b and self.neighbors[a].isdisjoint(self.neighbors[b]):
                raise ValueError(f"Finger surfaces {a} and {b} intersect at {i}/48")
        return x

    def clearances(self, points):
        palm = BVHTree.FromPolygons(points, self.palm, all_triangles=True)
        fingers = BVHTree.FromPolygons(points, self.first, all_triangles=True)
        return [
            min((fingers if j == 0 else palm).find_nearest(p)[3] for p in points[part])
            for j, part in enumerate(self.finger)
        ]


def check_fist(native):
    hands = native.surface("Forearms")
    sleeve = native.surface("sleeve_R")
    costume = native.surface("Tailored shirt")
    fist = RightHand(native, hands)
    if len(native.skin) != 2 * len(CLOCK) - 1:
        raise ValueError("Missing half-frame poses")
    falls = []
    gaps = []
    tips = []
    corner = sleeve.rest[:, 1].argmin()
    for i, m in enumerate(native.skin):
        t = i / (2 * FPS)
        xyz = hands.skin(m)
        x = fist.check(xyz, i)
        tips.append(x[fist.finger[1]].mean(0))
        cloth = hanging_sleeve(native, i, sleeve.skin(m), fist=True)
        hand = hands.geometry(xyz)
        if hand.overlap(sleeve.geometry(cloth)) or hand.overlap(costume.geometry(costume.skin(m))):
            raise ValueError(f"Hand entered the collar or the moving silk at {i}/48")
        if 2.79 < t < 5.77 or 13.21 < t < 15.37:
            gaps.append(fist.clearances(x))
            falls.append(native.world[i, native.index["hand_R"], 1, 3] - cloth[corner, 1])
        if i == 0 or i + 1 == len(native.skin):
            relative = (x - native.skin[i, native.index["hand_R"], :3, 3]) @ native.skin[
                i, native.index["hand_R"], :3, :3
            ]
            for tag in fist.finger:
                if np.max(np.linalg.norm(relative[tag] - fist.rest[tag], axis=1)) > 0.0001:
                    raise ValueError("Hand does not return to its relaxed shape")
    if np.linalg.norm(np.diff(tips, axis=0), axis=1).max() > 0.031:
        raise ValueError("Skipped wrist pose")
    high = np.max(gaps, axis=0)
    if (
        high[0] > 0.00117
        or max(high[1:]) > 0.0051
        or min(np.min(gaps, axis=0)) < 0.00031
        or not 0.251 < min(falls) <= max(falls) < 0.371
    ):
        raise ValueError(f"Open grip or raised sleeve: {high}, {min(falls)}..{max(falls)}")
    print(
        f"Grip: {len(tips)} hand poses, fingertip gaps ≤ {high * 1000} mm, "
        f"corner fall {min(falls) * 1000:.2f}..{max(falls) * 1000:.2f} mm",
        flush=True,
    )
