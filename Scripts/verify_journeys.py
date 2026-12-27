"""Validate the authored chapters against the geometry both Mac renderers consume."""

import json
from pathlib import Path
import re
import sys

import numpy as np
from pxr import Usd, UsdGeom, UsdShade

from verify_walk_assets import ART, ROOT, WALK, digest, mesh_buffer

sys.path[:0] = [str(ART / "Journeys"), str(ART / "Atlas")]
from book import ATLAS, MODELS, SITES, route_file
from verify_atlas import SHOTS, check_mesh

APP = ROOT / "Sources/DivineFavoredCoupleApp"
KERNEL = ROOT / "Sources/GameKernel"
LAYOUT = np.dtype([("shape", "<f4", 8), ("tint", "<f2", 4)])
ANCHORS = {
    "jiange": {"flyingSword"},
    "zhongzhou": {"westernPeak", "easternPeak"},
    "wedding": {"escort"},
    "canglan": {"speaker"},
}
REQUIRED = {
    "wanqing": {"water"},
    "qingyun": {"burst"},
    "zhongzhou": {"vortex"},
    "wilds": {"shard", "rune"},
    "cangbo": {"stillFall", "shard"},
    "youdu": {"water", "lantern"},
    "north_gate": {"seal", "trace", "rebuild", "flakes"},
    "wedding": {"silk", "ribbons", "petals"},
    "canglan": {"flame"},
    "fire_bridge": {"lava", "eruption", "spray"},
    "sea_palace": {"claw", "canopy", "collapse", "water"},
    "abyss": {"iris", "lightning"},
    "daluo": {"assay", "petals"},
}


def require(truth, message):
    if not truth:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def catalog():
    """Every footprint has a model, a ground profile, a published source and a view."""
    expected = set(SITES) | {"pingxi"}
    ids = {p.stem.removeprefix("cangyun_walk_") for p in (KERNEL / "Config").glob("cangyun_walk_*.json")}
    require(ids == expected, f"Missing or unknown profiles: {ids ^ expected}")
    require({p.stem for p in MODELS.glob("*.blend")} == set(SITES), "Unpaired Blender project")
    require({p.stem for p in ATLAS.glob("*.usdc")} == expected, "Unpaired USD stage")
    require(
        {p.stem for p in (KERNEL / "Config").glob("interactables_*.json")}
        == {"interactables_" + name for name in ids},
        "Interaction file mismatch",
    )
    require(
        {p.stem for p in (KERNEL / "Config").glob("dialogue_*.json")} == {"dialogue_" + name for name in ids},
        "Dialogue file mismatch",
    )
    references = re.findall(
        r'stop\(\.\w+,\s*"[^"]+",\s*"[^"]+",\s*"(\d+)"', (KERNEL / "World/CangyunJourney.swift").read_text()
    )
    require(len(references) == len(set(references)) == len(ids), "Missing or repeated novel reader ID")
    # Swift and Metal must agree on the integer sent to the shader for every finish.
    shader = (APP / "Rendering/JourneyLighting.metalh").read_text().split("enum class JourneySurface", 1)[1]
    kinds = [key.strip() for key in shader.split("{", 1)[1].split("}", 1)[0].split(",")]
    fields = (APP / "Rendering/World3D/JourneyLighting.swift").read_text()
    indices = {name: int(i) for name, i in re.findall(r"case \.(\w+): (\d+)\s", fields)}
    require(indices == {key: i for i, key in enumerate(kinds)}, "Surface IDs diverge between Swift and Metal")
    return set(kinds)


def tile(folder, name):
    require(name and Path(name).name == name and ".." not in name and "\\" not in name, f"Invalid tile {name}")
    path = folder / name
    require(path.is_file() and path.stat().st_size > 64, f"Missing tile {path}")


def vista(name, source, triangles):
    stage = Usd.Stage.Open(str(ATLAS / (name + ".usdc")))
    require(stage and stage.GetRootLayer().customLayerData.get("sourceSHA256") == source, f"{name}: stale vista")
    require(
        UsdGeom.GetStageUpAxis(stage) == "Y" and UsdGeom.GetStageMetersPerUnit(stage) == 1,
        f"{name}: vista/walk metric mismatch",
    )
    used = set()
    count = 0
    for prim in stage.Traverse():
        if prim.IsA(UsdGeom.Mesh):
            model = UsdGeom.Mesh(prim)
            count += check_mesh(model)
            material, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()
            require(material and material.GetSurfaceOutput().HasConnectedSource(), f"{name}: unbound {prim}")
            if any(child.GetAttribute("inputs:file") for child in material.GetPrim().GetChildren()):
                uv = UsdGeom.PrimvarsAPI(model).GetPrimvar("st")
                require(
                    uv
                    and uv.GetInterpolation() == "vertex"
                    and len(uv.Get()) == len(model.GetPointsAttr().Get())
                    and np.isfinite(np.asarray(uv.Get())).all(),
                    f"{name}: invalid UVs on {prim}",
                )
        image = prim.GetAttribute("inputs:file")
        if image and image.Get():
            path = Path(image.Get().path)
            require(path.parent == Path("Surfaces"), f"{name}: misplaced tile {path}")
            tile(ATLAS / "Surfaces", path.name)
            used.add(path.name)
    require(count == triangles, f"{name}: atlas has {count} triangles, expected {triangles}")
    shot = read(ATLAS / (name + ".json"))
    require(shot["sky"] == name + ".sky.png" and used == set(shot["tiles"]), f"{name}: incomplete atlas plate")
    require(
        np.linalg.norm(np.subtract(shot["aim"], shot["eye"])) > 0.1 and 10 <= shot["lens"] <= 145,
        f"{name}: invalid first view",
    )
    return used


def buffers(name, manifest):
    require(
        manifest["bufferEncoding"] == "zlib" and manifest["vertexStride"] == LAYOUT.itemsize,
        f"{name}: expected little-endian 40-byte v3 vertices",
    )
    count = manifest["vertexCount"]
    length = manifest["indexCount"]
    require(3 <= count <= 4_000_000 and 3 <= length <= 12_000_000 and length % 3 == 0, f"{name}: invalid counts")
    require(
        manifest["vertexFile"] == name + ".vertices" and manifest["indexFile"] == name + ".indices",
        f"{name}: swapped buffer names",
    )
    vertices = mesh_buffer(manifest, "vertex", count, LAYOUT)
    indices = mesh_buffer(manifest, "index", length, "<u4")
    values, tint = vertices["shape"], vertices["tint"]
    require(
        np.isfinite(values).all()
        and np.isfinite(tint).all()
        and not np.signbit(tint).any()
        and tint.max() <= 1
        and indices.max() < count,
        f"{name}: invalid vertex or index",
    )
    require(np.max(np.abs(values[:, 6:8])) <= 1.00001, f"{name}: invalid octahedral normal")
    ao = values[:, 3]
    require(
        0 <= ao.min() and 0.1 < ao.max() <= 1 and np.count_nonzero(ao > 0.01) > 1000,
        f"{name}: missing contact bake",
    )
    for start in range(0, length, 300_000):
        faces = indices[start : start + 300_000].reshape(-1, 3)
        a, b, c = (values[idx, :3] for idx in faces.T)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        require(np.all(area > 1e-11), f"{name}: collapsed face near index {start}")
    return length


def check(name, kinds):
    doc = read(WALK / (name + ".runtime.json"))
    project = MODELS / (name + ".blend")
    require(
        doc["version"] == 3 and doc["route"] == name and doc.get("shaded") is True,
        f"{name}: preview or wrong stage",
    )
    require(doc["sourceRouteSHA256"] == digest(route_file(name)), f"{name}: refit stations")
    require(doc["sourceBlendSHA256"] == digest(project), f"{name}: stale .blend export")
    require(doc["sourceAtlasSHA256"] == digest(ATLAS / (name + ".usdc")), f"{name}: wrong USD stage")
    require(doc["sky"] == name + ".sky.png", f"{name}: wrong panorama")
    tile(ATLAS, doc["sky"])
    lengths = len(doc["parts"])
    require(
        1 <= lengths <= 256 and len(doc["instances"]) == len(doc["materials"]) == lengths, f"{name}: part mismatch"
    )
    cursor = 0
    used = set()
    anchors = set()
    for i, (part, instance, material) in enumerate(
        zip(doc["parts"], doc["instances"], doc["materials"], strict=True)
    ):
        require(
            instance["part"] == part["material"] == i and instance["matrix"] == np.eye(4).ravel().tolist(),
            f"{name}: unbaked placement {i}",
        )
        require(
            part["firstIndex"] == cursor and part["indexCount"] > 0 and part["indexCount"] % 3 == 0,
            f"{name}: gap or overlap in {i}",
        )
        cursor += part["indexCount"]
        if "anchor" in part:
            anchors.add(part["anchor"])
        used.add(material["journeySurface"])
        for channel in ("texture", "surfaceMap"):
            if channel in material:
                tile(ATLAS / "Surfaces" if material.get("atlasTile") else WALK, material[channel])
    require(anchors == ANCHORS.get(name, set()), f"{name}: wrong moving groups {anchors}")
    require(REQUIRED.get(name, set()) <= used <= kinds, f"{name}: unexpected or missing shader {used}")
    require(cursor == buffers(name, doc), f"{name}: unrendered indices")
    rendered = set()
    if name not in SHOTS:
        rendered = vista(name, doc["sourceBlendSHA256"], cursor // 3)
    print(f"{name}: {cursor // 3:,} triangles, {lengths} batches, {len(anchors)} moving groups", flush=True)
    return rendered


if __name__ == "__main__":
    finishes = catalog()
    textures = set()
    for location in SITES:
        textures.update(check(location, finishes))
    generated = {p.name for p in (ATLAS / "Surfaces").glob("Chapter_*.png")}
    require(generated <= textures, f"Unused plates: {generated - textures}")
