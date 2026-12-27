"""Check the sight lines of optional chapter studies in the shipped geometry.

These cameras do not participate in the orbit collision solver. A valid
distance to the note alone lets an insert start inside a rock. Test the
central field against two-sided stationary geometry, even when no vertex
of a large triangle lies inside the frame. Animated targets are checked
separately in the actual presentation at the corresponding story time.
"""

from math import radians, tan
import numpy as np


def visible_sample_count(eye, target, fov, xyz, triangles):
    origin = np.asarray(eye, dtype=float)
    axis = np.asarray(target, dtype=float) - origin
    distance = np.linalg.norm(axis)
    front = axis / distance
    right = np.cross(front, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, front)
    a = tan(radians(fov) * 0.5)
    # Five columns and three rows around the aim, at 16:10.
    rays = np.asarray(
        [
            front + right * (a * x * 1.6) + up * (a * y)
            for x in (-0.62, -0.31, 0, 0.31, 0.62)
            for y in (-0.42, 0, 0.42)
        ]
    )
    reach = distance * 0.32
    end = origin + rays * reach
    lo = np.minimum(origin, end.min(0))
    hi = np.maximum(origin, end.max(0))
    low = xyz < lo
    high = xyz > hi
    keep = np.ones(len(triangles), dtype=bool)
    for i in range(3):
        keep &= ~(low[:, i][triangles].all(1) | high[:, i][triangles].all(1))
    p, q, r = (xyz[v].astype(float) for v in triangles[keep].T)
    edge, other = q - p, r - p
    delta = origin - p
    cross = np.cross(delta, edge)
    depth = np.einsum("ij,ij->i", other, cross)
    blocked = 0
    for direction in rays:
        normal = np.cross(direction, other)
        det = np.einsum("ij,ij->i", edge, normal)
        hit = np.abs(det) > 1e-10
        inv = np.divide(1.0, det, where=hit, out=np.zeros_like(det))
        u = np.einsum("ij,ij->i", delta, normal) * inv
        v = np.einsum("ij,j->i", cross, direction) * inv
        t = depth * inv
        if np.any(hit & (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1.00000001) & (t > 0.018) & (t < reach)):
            blocked += 1
    return len(rays) - blocked


def check_studies(manifest, positions, indices):
    if not manifest.get("inspections"):
        return
    stationary = []
    for part in manifest["parts"]:
        if part.get("anchor"):
            continue
        # The fragment stage cuts holes in effects and foliage cards.
        surface = manifest["materials"][part["material"]]
        if surface["journeySurface"] in {"flakes", "petals", "sparks", "mist", "stars", "spindrift"} or surface.get(
            "cutout"
        ):
            continue
        first = part["firstIndex"]
        stationary.append(indices[first : first + part["indexCount"]])
    faces = np.concatenate(stationary).reshape(-1, 3)
    for shot in manifest["inspections"]:
        clear = visible_sample_count(shot["eye"], shot["target"], shot["fieldOfView"], positions[:, :3], faces)
        if clear < 11:
            raise ValueError(f"{shot['note']}: foreground obstructs {15 - clear}/15 study rays")
