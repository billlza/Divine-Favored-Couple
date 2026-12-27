"""Match the walkable ground against the exact triangles Metal reads, using Blender's BVH."""

import argparse
import json
import sys
import zlib
from collections import Counter
from math import ceil, hypot
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from book import SITES, WALK, PathProfile

# These materials have no rigid volume at shoe or shoulder height.
SOFT = {
    "squall",
    "bulwark",
    "sprayFoam",
    "foliage",
    "flakes",
    "petals",
    "sparks",
    "mist",
    "stars",
    "burst",
    "ribbons",
    "ring",
    "lightning",
    "rune",
    "flags",
    "shard",
}


def solids(directory, p):
    doc = json.loads((directory / f"{p.name}.runtime.json").read_text())
    data = zlib.decompress((directory / doc["vertexFile"]).read_bytes())
    points = np.frombuffer(data, dtype="<f4").reshape(doc["vertexCount"], 10)[:, [0, 2, 1]] * [1.0, -1.0, 1.0]
    faces = np.frombuffer(zlib.decompress((directory / doc["indexFile"]).read_bytes()), dtype="<u4")
    low = np.array([min(p.left) - 0.35, p.d[0] - 0.35, min(p.z) - 0.36])
    high = np.array([max(p.right) + 0.35, p.d[-1] + 0.35, max(p.z) + 2.1])
    polygons, keys, deck = [], [], []
    for part in doc["parts"]:
        material = doc["materials"][part["material"]]
        if material["journeySurface"] in SOFT:
            continue
        start = part["firstIndex"]
        triangles = faces[start : start + part["indexCount"]].reshape(-1, 3)
        if part.get("anchor") in {"speaker", "escort"}:
            # These vertices are in actor coordinates, not floor coordinates.
            # Check their swept bounds separately with the actual motor and camera.
            continue
        if part.get("anchor") == "flyingSword":
            deck.append(triangles)
            continue
        near = triangles[np.all((points[triangles].max(1) > low) & (points[triangles].min(1) < high), axis=1)]
        polygons.append(near)
        keys.extend([material["name"]] * len(near))
    selected, index = np.unique(np.concatenate(polygons), return_inverse=True)
    tree = BVHTree.FromPolygons(points[selected].tolist(), index.reshape(-1, 3).tolist(), all_triangles=True)
    if bool(p.flight) != bool(deck):
        raise ValueError("Missing carrier or undeclared flight")
    if deck:
        ids, remap = np.unique(np.concatenate(deck), return_inverse=True)
        carrier = BVHTree.FromPolygons(points[ids].tolist(), remap.reshape(-1, 3).tolist(), all_triangles=True)
        # The second pair of shoes needs solid steel too. At Jiange the guide
        # stands on an adjacent blade. At Pingxi the two share the centreline.
        decks = [(0, 0, 0), (0, 1.08, 0)] if p.name == "pingxi_flight" else [(0, 0, 0), (-0.93, 1.524, 0.12)]
        for x, y, h in decks:
            for u in (-0.107, 0.0, 0.107):
                for v in (-0.156, 0.0, 0.156):
                    start = (x + u, y + v, h + 0.10)
                    support, _, _, _ = carrier.ray_cast(start, (0, 0, -1), 0.19)
                    if support is None or abs(support.z - h) > 0.009:
                        raise ValueError(f"No support on blade {start}")
        if carrier.ray_cast((0, 0, 0.22), (0, 0, 1), 1.7)[0] is not None:
            raise ValueError("Guide and rider overlap")
    return tree, keys


def audit(p, directory, spacing):
    tree, names = solids(directory, p)
    slope = max(abs(np.diff(edge) / np.diff(p.d)).max() for edge in (p.left, p.right))
    inset = 0.34 * hypot(1, slope)
    count = 0
    faults = []

    def ground(x, y, z):
        if p.flight and p.flight["takeoff"] <= y <= p.flight["landing"]:
            # The landing and moving deck have already been checked in
            # their local coordinates, which follow the travel position.
            return True
        hit, _, face, _ = tree.ray_cast((x, y, z + 0.175), (0, 0, -1), 0.35)
        return hit is not None

    def add(category, x, y, z, name):
        faults.append(
            dict(
                category=category, x=round(float(x), 3), y=round(float(y), 3), dz=round(float(z), 3), material=name
            )
        )

    if p.name == "wedding":
        # A rigid support can be at the right height and still cut through
        # the processional carpet. Check the *top* material independently.
        for y in np.linspace(-33.4, 29.56, 6297):
            z = p.elevation(y)
            for x in (-1.52, -0.81, 0.0, 0.81, 1.52):
                hit, _, face, _ = tree.ray_cast((x, y, z + 0.184), (0, 0, -1), 0.36)
                if hit is None:
                    add("runner gap", x, y, -0.36, "void")
                elif names[face] not in {"Detail_velvet", "Detail_warmred", "Detail_gold"}:
                    add("runner covered", x, y, hit.z - z, names[face])
    for y in np.linspace(p.d[0] + 0.34, p.d[-1] - 0.34, 1 + ceil((p.d[-1] - p.d[0] - 0.68) / spacing)):
        z = p.elevation(y)
        left, right = p.edge(y, -1) + inset, p.edge(y, 1) - inset
        for x in np.linspace(left, right, 1 + ceil((right - left) / spacing)):
            count += 1
            # A foot can bridge a seam between flags but not a missing tile.
            if not ground(x, y, z) and not any(
                ground(x + u, y + v, z) for u, v in ((0.066, 0), (-0.066, 0), (0, 0.084), (0, -0.084))
            ):
                hit, _, face, _ = tree.ray_cast((x, y, z + 0.175), (0, 0, -1), 12)
                add("unsupported", x, y, hit[2] - z if hit else -12, names[face] if hit else "void")
            # A ray through the body also sees low lintels and overhead beams.
            hit, _, face, _ = tree.ray_cast((x, y, z + 1.87), (0, 0, -1), 1.68)
            if hit:
                add("body", x, y, hit[2] - z, names[face])
                continue
            for dz in (0.535, 1.185, 1.604):
                for axis in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
                    hit, _, face, _ = tree.ray_cast((x, y, z + dz), axis, 0.24)
                    if hit:
                        add("wall", x, y, dz, names[face])
                        break
                if hit:
                    break
    return dict(route=p.name, spacing=spacing, points=count, issues=faults)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+", choices=list(SITES))
    parser.add_argument("--directory", type=Path, default=WALK)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--spacing", type=float, default=0.12)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if not 0.01 <= args.spacing <= 0.25:
        raise ValueError(args.spacing)
    args.output.mkdir(parents=True, exist_ok=True)
    bad = 0
    for name in args.names:
        report = audit(PathProfile(name), args.directory, args.spacing)
        issues = report["issues"]
        bad += len(issues)
        leaders = Counter((i["category"], i["material"]) for i in issues)
        print(
            f"{name}: {report['points']:,} supports, {len(issues):,} issues. {leaders.most_common(7)}", flush=True
        )
        (args.output / (name + ".json")).write_text(json.dumps(report, indent=2) + "\n")
    if bad:
        raise ValueError(f"{bad} unsupported or obstructed samples")


if __name__ == "__main__":
    main()
