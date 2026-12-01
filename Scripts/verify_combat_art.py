"""Verify the sources, draw buffers and bindings shipped for Li Qingran's eight sword forms."""

import json

import numpy as np
from verify_walk_assets import ROOT, digest

RES = ROOT / "Sources/DivineFavoredCoupleApp/Resources"
DCC = ROOT / "Docs/Art/Interface/RentalRoom/Blender"
FORMS = {
    "startled_bough",
    "driving_rain",
    "dappled_canopy",
    "breaking_waves",
    "over_cangzhou",
    "white_stag",
    "cloud_without_form",
    "dao_one",
}


def load(path):
    return json.loads(path.read_bytes())


def resource(folder, record):
    path = folder / record["path"]
    if path.stat().st_size != record["sizeBytes"] or digest(path) != record["sha256"]:
        raise ValueError(f"Damaged runtime asset {path.name}")
    return path


def unit_normals(label, vectors):
    lengths = np.linalg.norm(vectors, axis=1)
    if not np.isfinite(lengths).all() or not np.all((lengths > 0.94) & (lengths < 1.06)):
        raise ValueError(f"{label} contains invalid shading normals")


def check():
    folder = RES / "LiQingran3D"
    hero = load(folder / "liqingran.native.json")
    if hero["source"]["sha256"] != digest(DCC / hero["source"]["file"]):
        raise ValueError("Walking mesh does not match the Blender character")
    for texture in hero["textures"]:
        resource(folder, texture)
    vertex = np.memmap(resource(folder, hero["vertices"]), dtype="<f4", mode="r")
    if hero["vertexStride"] != 96 or vertex.size != hero["vertexCount"] * 24:
        raise ValueError("Unexpected walking mesh layout or length")
    points = vertex.reshape(-1, 24)
    unit_normals("Li Qingran", points[:, 4:7])
    indices = np.memmap(resource(folder, hero["indices"]), dtype="<u4", mode="r")
    if indices.size != hero["indexCount"] or indices.max() >= len(points):
        raise ValueError("Invalid character indices")
    rig = resource(folder, hero["rig"])
    sword = load(resource(folder, hero["swordplay"]))
    original = ROOT / "Docs/Art/Combat/SwordForms/SwordForms.blend"
    if sword["sourceSHA256"] != digest(original) or sword["rigSHA256"] != digest(rig):
        raise ValueError("Sword action export does not match its Blender library or character skeleton")
    if {a["name"] for a in sword["actions"]} != FORMS or len(sword["actions"]) != len(FORMS):
        raise ValueError("Incomplete sword action library")
    skeleton = len(load(rig)["bones"])
    for action in sword["actions"]:
        edges = np.array(action["edges"])
        if (
            action["fps"] != 30
            or edges.shape != (len(action["frames"]), 6)
            or not np.isfinite(edges).all()
            or any(len(pose) != skeleton for pose in action["frames"])
        ):
            raise ValueError(f"Blade track and pose samples disagree in {action['name']}")
    if set(sword["effects"]) != {"leaf", "wave", "corona"}:
        raise ValueError("Incomplete modeled effect surfaces")
    for name, mesh in sword["effects"].items():
        v, ix = np.array(mesh["vertices"]), np.array(mesh["indices"])
        if (
            v.ndim != 2
            or v.shape[1] != 8
            or not np.isfinite(v).all()
            or not np.all(np.ptp(v[:, :3], axis=0) > 0.03)
            or not np.all((v[:, 6:] >= 0) & (v[:, 6:] <= 1))
            or ix.size < 3
            or ix.size % 3
            or ix.min() < 0
            or ix.max() >= len(v)
        ):
            raise ValueError(f"Invalid {name} surface geometry, UVs or indices")
        unit_normals(name, v[:, 3:6])
    wolf = load(RES / "ArenaWolf/mountain_wolf.json")
    if (
        digest(ROOT / "Docs/Art/World/Cangyun/Authoring/MountainWolf/MountainWolf.blend")
        != wolf["sourceSHA256"]
    ):
        raise ValueError("Wolf export does not match the Blender animal")
    for key in ("mesh", "albedo", "normal", "orm"):
        resource(RES / "ArenaWolf", wolf[key])
    print(
        f"Verified {len(points):,} character vertices, {indices.size // 3:,} triangles, "
        f"{len(FORMS)} hand-bound actions, three 3D spell surfaces and the arena wolf."
    )


if __name__ == "__main__":
    check()
