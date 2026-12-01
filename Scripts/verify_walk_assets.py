"""Check the two shipped Metal landscapes against their Blender sources."""

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
WALK = ROOT / "Sources/DivineFavoredCoupleApp/Resources/CangyunWalk"
ART = ROOT / "Docs/Art/World/Cangyun/Authoring"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(name, blend):
    manifest = json.loads((WALK / (name + ".runtime.json")).read_bytes())
    if digest(blend) != manifest["sourceBlendSHA256"]:
        raise ValueError(f"{name}: out-of-date Blender export")
    for file_key, hash_key, count_key, stride in (
        ("vertexFile", "sha256", "vertexCount", 48),
        ("indexFile", "indexSHA256", "indexCount", 4),
    ):
        path = WALK / manifest[file_key]
        if path.stat().st_size != manifest[count_key] * stride or digest(path) != manifest[hash_key]:
            raise ValueError(f"{name}: damaged buffer {path.name}")
    vertices = np.memmap(WALK / manifest["vertexFile"], dtype="<f4", mode="r")
    indices = np.memmap(WALK / manifest["indexFile"], dtype="<u4", mode="r")
    if not np.isfinite(vertices).all() or indices.max() >= manifest["vertexCount"]:
        raise ValueError(f"{name}: invalid mesh data")
    textures = {manifest["sky"]}
    for material in manifest["materials"]:
        textures.update(material[key] for key in ("texture", "surfaceMap") if material.get(key))
    for tile in textures:
        if not (WALK / tile).is_file():
            raise ValueError(f"{name}: missing {tile}")
    anchored = sum(p["indexCount"] for p in manifest["parts"] if p.get("anchor") == "trainingDummy")
    if (name == "training_court") != (anchored > 0):
        raise ValueError(f"{name}: incorrect training dummy assignment")
    print(f"{name}: {len(indices) // 3:,} triangles, {len(textures)} maps, Blender SHA-256 verified")


if __name__ == "__main__":
    check("pingxi", ART / "Candidates/pingxi-woodland-road/Cangyun_Pingxi.blend")
    check("training_court", ART / "TrainingCourt/TrainingCourt.blend")
