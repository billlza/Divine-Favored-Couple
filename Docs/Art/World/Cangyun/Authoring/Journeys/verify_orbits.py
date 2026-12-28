"""Probe the visible USD surface through the interactive Atlas camera arc."""

import argparse
import itertools
import json
import sys
from math import asin, atan2, cos, radians, sin, tan
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from pxr import Usd, UsdGeom

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "Atlas")]
from book import ATLAS, SITES
from atlas_locations import SHOTS


# AtlasLandscape clamps to the extrema below. Include the two drag offsets
# exercised by the macOS tests as well as the more densely sampled sweep.
ANGLES = tuple(
    itertools.product(
        [
            -0.26,
            -0.222,
            -0.19,
            -0.16,
            -0.13,
            -0.09,
            -0.05,
            0,
            0.05,
            0.09,
            0.13,
            0.16,
            0.19,
            0.222,
            0.26,
        ],
        [-0.035, 0, 0.024, 0.041, 0.085],
        [0.82, 0.86, 0.91, 0.955, 1, 1.07, 1.13],
    )
)
RAYS = tuple(itertools.product((-0.2, 0, 0.2), (-0.12, 0, 0.12)))


def scene_geometry(name):
    stage = Usd.Stage.Open(str(ATLAS / (name + ".usdc")))
    points, faces, materials = [], [], []
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        if UsdGeom.Imageable(prim).ComputeVisibility() == UsdGeom.Tokens.invisible:
            continue
        mesh = UsdGeom.Mesh(prim)
        vertices = np.asarray(mesh.GetPointsAttr().Get())
        if not np.all(np.asarray(mesh.GetFaceVertexCountsAttr().Get()) == 3):
            raise ValueError(f"{prim.GetPath()}: expected triangles")
        if not np.array_equal(
            np.asarray(mesh.ComputeLocalToWorldTransform(Usd.TimeCode.Default())),
            np.eye(4),
        ):
            raise ValueError(f"{prim.GetPath()}: expected world coordinates")
        triangles = np.asarray(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1, 3)
        faces.extend((triangles + len(points)).tolist())
        points.extend(vertices.tolist())
        materials.extend([prim.GetName()] * len(triangles))
    if not faces:
        raise ValueError(f"{name}: no visible triangles")
    return BVHTree.FromPolygons(points, faces, all_triangles=True), materials


def foreground(tree, materials, position, target, yaw, pitch, zoom):
    offset = position - target
    heading = atan2(offset.x, offset.z) + yaw
    angle = asin(offset.y / offset.length) + pitch
    radius = offset.length * zoom
    eye = (
        target
        + Vector((sin(heading) * cos(angle), sin(angle), cos(heading) * cos(angle)))
        * radius
    )
    front = (target - eye).normalized()
    right = front.cross(Vector((0, 1, 0))).normalized()
    up = right.cross(front)
    hits = []
    for x, y in RAYS:
        ray = front + x * right + y * up
        _, _, face, _ = tree.ray_cast(eye, ray, radius * 0.22 * ray.length)
        if face is not None:
            hits.append(materials[face])
    return hits


def check_home(name, tree, materials, shot):
    """Match the 20 initial landscape probes on macOS, without a reflector.

    The interactive orbit sweep rejects walls near the lens. A completely
    clear orbit can still crop out all but two surfaces at the home position.
    """
    eye = Vector(shot["eye"])
    front = (Vector(shot["aim"]) - eye).normalized()
    right = front.cross(Vector((0, 1, 0))).normalized()
    up = right.cross(front)
    slope = tan(radians(shot["lens"]) * 0.5)
    surfaces = set()
    depths = []
    for v in (-0.82, -0.46, -0.06, 0.35):
        for u in (-0.81, -0.42, 0, 0.43, 0.80):
            ray = front + slope * (u * right + v * 0.58 * up)
            position, _, index, _ = tree.ray_cast(eye, ray, shot["far"] * ray.length)
            if index is not None:
                surfaces.add(materials[index])
                depths.append((position - eye).dot(front))
    if len(surfaces) < 3 or min(depths) <= 0 or max(depths) <= 1.4 * min(depths):
        raise ValueError(f"{name}: shallow home view, surfaces {sorted(surfaces)}, depths {depths}")


def verify(name, directory):
    shot = json.loads((directory / (name + ".json")).read_bytes())
    tree, materials = scene_geometry(name)
    check_home(name, tree, materials, shot)
    eye, aim = Vector(shot["eye"]), Vector(shot["aim"])
    failures = []
    for angles in ANGLES:
        hits = foreground(tree, materials, eye, aim, *angles)
        if len(hits) > 1:
            failures.append((len(hits), angles, sorted(set(hits))))
    if failures:
        count, angles, objects = max(failures)
        print(
            f"{name}: {len(failures)} obstructed views, worst {count}/9 at {angles} by {objects}",
            flush=True,
        )
    else:
        print(f"{name}: {len(ANGLES)} clear views", flush=True)
    return len(failures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shots", type=Path, default=ATLAS)
    parser.add_argument("names", nargs="*")
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    names = args.names or sorted(SHOTS.keys() | SITES.keys())
    if sum(verify(name, args.shots) for name in names):
        raise ValueError("Check the foreground of the listed cameras")
    print(
        f"{len(names)} locations, {len(ANGLES) * len(names)} views, {len(ANGLES) * len(names) * len(RAYS)} rays"
    )


if __name__ == "__main__":
    main()
