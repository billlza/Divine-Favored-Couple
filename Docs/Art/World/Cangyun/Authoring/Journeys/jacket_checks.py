"""Test the jacket against wrist and chest at every half-frame."""

import numpy as np
from company import fittings
from tomb_checks import expect


class JacketCheck:
    def __init__(self, meshes, name, hands):
        self.solids = set()
        self.bonds = []
        self.free = []
        self.joints = []
        self.boots = []
        self.cut = fittings("porter")["hand"][:, 2] < -0.017
        if not self.cut.any():
            raise ValueError("Missing wrist reference")
        chest = meshes[name + " | chest"]
        face = meshes[name + " | visage"]
        for s, labels in zip((-1, 1), hands, strict=True):
            arm, hand = labels
            fore = meshes[name + " | " + arm + " | forearm"]
            top = meshes[name + " | " + arm + " | upper"]
            skin = meshes[fore.name + " | wrist skin"]
            palm = meshes[name + " | " + hand + " | palm"]
            self.joints.append((palm, skin))
            self.boots.append(meshes[f"{name} | leg {s} | shoe"])
            self.bonds.extend(((palm, skin), (fore, top), (top, chest)))
            self.free.extend(
                (
                    (palm, chest),
                    (palm, face),
                    (palm, fore),
                    (fore, face),
                    (fore, chest),
                    (skin, chest),
                    (skin, face),
                )
            )
        (p, _), (q, _) = self.joints
        self.free.append((p, q))
        self.solids = {m for pair in self.free + self.bonds for m in pair}

    def check(self, i, stage):
        from prop_contact import seat

        for obj in (*self.solids, *self.boots):
            obj.step(i)
        for boot in self.boots:
            seat(boot.points, stage, boot.name)
        for a, b in self.bonds:
            expect(a, b, i, True)
        for a, b in self.free:
            expect(a, b, i)
        for palm, skin in self.joints:
            for point in palm.points[self.cut]:
                hit, normal, _, _ = skin.geometry.find_nearest(point)
                if hit is None or np.dot(point - np.asarray(hit), normal) >= 0:
                    raise ValueError(f"Open wrist cut on {palm.name} at {i}/48")
