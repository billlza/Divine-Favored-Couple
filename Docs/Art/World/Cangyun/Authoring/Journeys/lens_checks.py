"""Probe the sight line at playback cadence in the authoring scene."""

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from book import BASIS
from movement import controller
from prop_contact import moving_meshes
from sightlines import sampled_view, study_rays


def near_field(scene, obstacle, take):
    grove = scene.objects[obstacle]
    if controller(grove) or grove.type != "MESH" or grove.hide_render:
        raise ValueError(f"Expected a fixed obstacle: {obstacle}")
    data = grove.data
    data.calc_loop_triangles()
    tree = BVHTree.FromPolygons(
        [grove.matrix_world @ v.co for v in data.vertices],
        [t.vertices[:] for t in data.loop_triangles],
        all_triangles=True,
    )
    samples = sampled_view(np.asarray(take["samples"]))
    blocked = []
    for i, row in enumerate(samples):
        origin, rays, reach = study_rays(row[:3], row[3:6], row[6])
        eye = Vector(origin @ BASIS)
        for v in rays @ BASIS:
            if tree.ray_cast(eye, Vector(v), reach * 0.417 * np.linalg.norm(v))[0] is not None:
                blocked.append(i)
                break
    if blocked:
        raise ValueError(f"{obstacle} obstructs {len(blocked)} poses of {take['note']} from tick {blocked[0]}")
    print(f"{take['note']}: {len(samples) * len(rays)} clear rays at 48 Hz")


def verify_bow(scene, clip):
    """Hands should meet across the knuckles, then separate without
    piercing one another on either side of the hold."""
    names = [f"Mei | arm {s:+} | palm" for s in (-1, 1)]
    parts, n = moving_meshes(scene, names.__contains__, motion=clip)
    fist, palm = (parts[k] for k in names)
    counts = []
    spans = []
    for i in range(n):
        fist.step(i)
        palm.step(i)
        if fist.crosses(palm):
            raise ValueError(f"Hands intersect at {i}/48")
        if 3 * 48 <= i <= 6.5 * 48:
            near = np.array([v for v in palm.points if fist.geometry.find_nearest(v, 0.004)[0] is not None])
            if len(near) < 55 or np.linalg.norm(np.ptp(near, axis=0)) < 0.073:
                raise ValueError(f"No support during the bow at {i}/48")
            counts.append(len(near))
            spans.append(np.linalg.norm(np.ptp(near, axis=0)))
    print(f"Bow: {n} poses, coverage {min(counts)} points across {1000 * min(spans):.2f} mm")
