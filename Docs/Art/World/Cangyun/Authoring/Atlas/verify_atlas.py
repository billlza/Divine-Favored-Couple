"""Reopen each runtime USD and verify the mesh, surface files and Blender provenance."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from pxr import Usd, UsdGeom

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_locations import CANDIDATES, ORBIT_RADII, SHOTS


def check_mesh(mesh):
    points = np.asarray(mesh.GetPointsAttr().Get())
    normals = np.asarray(mesh.GetNormalsAttr().Get())
    counts = np.asarray(mesh.GetFaceVertexCountsAttr().Get())
    faces = np.asarray(mesh.GetFaceVertexIndicesAttr().Get())
    if (
        len(points) == 0
        or normals.shape != points.shape
        or not np.isfinite(points).all()
        or not np.isfinite(normals).all()
        or np.any(np.linalg.norm(normals, axis=1) < 1e-5)
    ):
        raise ValueError(f"Invalid positions or normals at {mesh.GetPath()}")
    if (
        not len(counts)
        or not np.all(counts == 3)
        or len(faces) != 3 * len(counts)
        or faces.min() < 0
        or faces.max() >= len(points)
    ):
        raise ValueError(f"Invalid triangles at {mesh.GetPath()}")
    a, b, c = (points[f] for f in faces.reshape(-1, 3).T)
    if np.any(np.linalg.norm(np.cross(b - a, c - a), axis=1) <= 1e-11):
        raise ValueError(f"Collapsed triangle at {mesh.GetPath()}")
    return len(counts)


def verify(folder):
    for site, (label, _, arm, _) in SHOTS.items():
        shot = json.loads((folder / (site + ".json")).read_bytes())
        radius = np.linalg.norm(np.subtract(shot["eye"], shot["aim"]))
        if not np.isclose(radius, ORBIT_RADII.get(site, arm)):
            raise ValueError(f"{site}: orbit no longer matches authored distance")
        model = Usd.Stage.Open(str(folder / (site + ".usdc")))
        (blend,) = CANDIDATES.glob(f"*/Cangyun_{label}.blend")
        if (
            model.GetRootLayer().customLayerData["sourceSHA256"]
            != hashlib.sha256(blend.read_bytes()).hexdigest()
        ):
            raise ValueError(f"{site} does not match its Blender source")
        tiles = set()
        triangles = sum(check_mesh(UsdGeom.Mesh(p)) for p in model.Traverse() if p.IsA(UsdGeom.Mesh))
        if not triangles:
            raise ValueError(f"No renderable geometry in {site}")
        for p in model.Traverse():
            image = p.GetAttribute("inputs:file")
            if image and image.Get():
                path = Path(image.Get().path)
                if path.parent != Path("Surfaces") or not (folder / path).is_file():
                    raise ValueError(f"{site}: missing surface tile {path}")
                tiles.add(path.name)
        if (
            set(shot["tiles"]) != tiles
            or shot["sky"] != site + ".sky.png"
            or not (folder / shot["sky"]).is_file()
        ):
            raise ValueError(f"{site}: incomplete surface or lighting resources")
        print(f"{site}: {triangles:,} triangles; {len(tiles)} tiles", flush=True)


if __name__ == "__main__":
    (directory,) = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    verify(Path(directory).resolve())
