"""Registered photographic view and low-frequency relief for the common skinned face."""

import json
from pathlib import Path
import numpy as np


def lid_rings(head):
    if "portrait_0_upper" not in head:
        from portrait_detail import eye_contours

        return sorted(eye_contours(head, 1), key=lambda pair: pair[0][:, 0].mean())
    points = np.array([v.co[:] for v in head.data.vertices])
    return [
        (points[list(head[f"portrait_{s}_upper"])], points[list(head[f"portrait_{s}_lower"])]) for s in (0, 1)
    ]


class Registration:
    """The portrait carries the original orthographic pixel coordinates on its vertices."""

    def __init__(self, head):
        rest = np.asarray([p.co[:] for p in head.data.shape_keys.reference_key.data])
        uv = positions_attribute(head.data.attributes["Original_reference_uv"])
        target = np.column_stack((780 * uv[:, 0] - 0.35, 640 * (1 - uv[:, 1]) - 0.35))
        design = np.column_stack((rest, np.ones(len(rest))))
        # Recover the view from the rest vertices and their registered pixels.
        # Expression-key coordinates do not participate in this fit.
        self.matrix = np.linalg.lstsq(design, target, rcond=None)[0]
        right = self.matrix[:3, 0]
        right = right / np.linalg.norm(right)
        up = -self.matrix[:3, 1]
        up = up - right * np.dot(right, up)
        up /= np.linalg.norm(up)
        self.back = np.cross(right, up)
        self.right = right
        self.up = up

    def image(self, pts):
        return np.asarray(pts) @ self.matrix[:3] + self.matrix[3]


def positions_attribute(attr):
    values = np.empty((len(attr.data), 3), "f")
    attr.data.foreach_get("vector", values.ravel())
    return values


class PortraitRelief:
    def __init__(self, head):
        self.view = Registration(head)
        doc = json.loads(Path(__file__).with_name("PortraitRelief.json").read_text())
        self.samples = np.array(doc["samples"], dtype=float)
        controls = np.array(doc["tangentialSamples"], dtype=float)
        self.centres = controls[:, 1:3]
        self.support = controls[:, 3]
        # Solve in the fitted image plane. Its inverse projection has zero
        # component along the view ray, so a shallow second angle cannot invent depth.
        basis = self.influences(self.centres)
        self.slide = np.linalg.solve(basis + 0.14 * np.eye(len(basis)), controls[:, 4:6]) @ np.linalg.pinv(
            self.view.matrix[:3]
        )

    def influences(self, pixels):
        delta = pixels[:, None, :] - self.centres
        return np.exp(-0.5 * np.sum(delta * delta, axis=2) / self.support**2)

    def apply(self, points, front, side):
        pixels = self.view.image(points)
        x, y = pixels.T
        total = np.zeros(len(points))
        weights = np.full(len(points), 0.38)
        for _, cx, cy, width, displacement in self.samples:
            weight = np.exp(-0.5 * ((x - cx) ** 2 + (y - cy) ** 2) / width**2)
            total += weight * displacement
            weights += weight
        offset = front * total / weights * 0.001
        # Round the lobule and the transition from the alae into the cheek.
        # The nostril recesses and the base of the philtrum retain their relief.
        lobule = np.exp(-(((x - 445) / 10) ** 2) - ((y - 401) / 9) ** 2)
        alae = np.exp(-(((x - 433) / 9) ** 2) - ((y - 409) / 6) ** 2)
        alae += np.exp(-(((x - 458) / 8) ** 2) - ((y - 403) / 6) ** 2)
        offset += front * (0.0014 * alae - 0.0026 * lobule)
        return (
            points + offset[:, None] * self.view.back + (self.influences(pixels) @ self.slide) * side[:, None]
        )
