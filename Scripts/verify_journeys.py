"""Validate the authored chapters against the geometry both Mac renderers consume."""

import json
from pathlib import Path
import re
import sys

import numpy as np
from pxr import Usd, UsdGeom, UsdShade

from verify_walk_assets import ART, ROOT, WALK, digest, mesh_buffer

sys.path[:0] = [str(ART / "Journeys"), str(ART / "Atlas")]
from book import ATLAS, MODELS, SITES, route_file, PathProfile
from clearance import sweep
from orbit import atlas_shot
from architecture import FACADES, layer_file
from verify_atlas import SHOTS, check_mesh

APP = ROOT / "Sources/DivineFavoredCoupleApp"
KERNEL = ROOT / "Sources/GameKernel"
LAYOUT = np.dtype([("shape", "<f4", 8), ("tint", "<f2", 4)])
INSPECTIONS = {
    "century_avenue": {"century_avenue.traffic", "century_avenue.city", "century_avenue.lions"},
    "ascension_desk": {"ascension_desk.wait", "ascension_desk.bell", "ascension_desk.portrait"},
    "lotus_sea": {"lotus_sea.blaze", "lotus_sea.blade"},
    "night_camp": {"night_camp.signal", "night_camp.report"},
    "arena_final": {"arena_final.doors", "arena_final.last"},
    "execution_dais": {"execution_dais.answer", "execution_dais.breath"},
    "gate_mirror": {"gate_mirror.watch", "gate_mirror.silent"},
    "soul_room": {"soul_room.ring", "soul_room.room"},
    "spirit_mine": {"spirit_mine.sky"},
    "clear_pool": {"clear_pool.bow"},
    "longteng": {"longteng.dim", "longteng.blade"},
    "lingxi": {"lingxi.plants", "lingxi.falls"},
    "hunter_house": {"hunter_house.basket", "hunter_house.meal"},
}

ANCHORS = {
    "century_avenue": {"sequence"},
    "ascension_desk": {"sequence"},
    "lotus_sea": {"sequence"},
    "night_camp": {"sequence"},
    "arena_final": {"sequence"},
    "execution_dais": {"sequence"},
    "gate_mirror": {"sequence"},
    "soul_room": {"sequence"},
    "spirit_mine": {"sequence"},
    "clear_pool": {"sequence"},
    "longteng": {"sequence"},
    "lingxi": {"sequence"},
    "hunter_house": {"sequence"},
    "coliseum": {"sequence"},
    "heaven_gate": {"sequence"},
    "kunlun_peak": {"sequence"},
    "farewell": {"sequence"},
    "thunder_prison": {"sequence"},
    "undercourt": {"sequence"},
    "thunder_basin": {"sequence"},
    "demon_tower": {"sequence"},
    "tiger_spire": {"sequence"},
    "gale": {"sequence"},
    "sky_barge": {"sequence"},
    "sword_mist": {"sequence"},
    "cloud_kiosk": {"sequence"},
    "peach_isle": {"sequence"},
    "tiger_sword": {"sequence"},
    "vault": {"sequence"},
    "zhenwu": {"sequence"},
    "jiange": {"flyingSword"},
    "pingxi_flight": {"flyingSword", "escort"},
    "zhongzhou": {"westernPeak", "easternPeak"},
    "wedding": {"escort"},
    "canglan": {"speaker"},
}
REQUIRED = {
    "lotus_sea": {"carminePetal", "karmaSea", "karmaFlame", "alloy", "sparks", "oath", "flame"},
    "night_camp": {"vortex", "watchWard", "alloy", "flame", "lantern", "foliage"},
    "arena_final": {"cheer", "fingerLight", "rune", "alloy", "lantern"},
    "execution_dais": {"cinnabar", "oath", "alloy", "sparks", "cloudDeck"},
    "century_avenue": {"movingGlass","alloy","cloudSteel","riverMist","polished","lantern","foliage"},
    "ascension_desk": {"portraitGlass", "alloy", "lantern", "cloudDeck", "silk"},
    "gate_mirror": {"livingGlass","snow","flakes","drift"},
    "soul_room": {"polished", "lantern", "stars"},
    "spirit_mine": {"pelt", "divination", "stars"},
    "clear_pool": {"water", "foliage", "petals"},
    "longteng": {"polished", "lantern"},
    "lingxi": {"cascade", "petals", "water", "spindrift"},
    "hunter_house": {"flame", "polished"},
    "pingxi_flight": {"cloudDeck", "glider", "foliage", "petals"},
    "cloud_kiosk": {"alpine"},
    "coliseum": {"worldRing", "flags"},
    "demon_tower": {"pelt", "swallowed"},
    "farewell": {"petals", "ribbons", "silk"},
    "gale": {"bulwark", "polished", "sprayFoam", "squall", "stormSea"},
    "heaven_gate": {"cascade", "cloudTrace", "cloudDeck", "water"},
    "kunlun_peak": {"cascade", "drift", "alpine", "cloudDeck"},
    "nightclub": {"polished"},
    "peach_isle": {"petals", "water"},
    "shelter": {"rune"},
    "sky_barge": {"windSail", "cloudDeck"},
    "sword_mist": {"flakes", "petals", "snow"},
    "thunder_basin": {"condense", "polished", "petals"},
    "thunder_prison": {"discharge", "flags"},
    "tiger_spire": {"pelt", "windSail"},
    "tiger_sword": {"water", "flags"},
    "undercourt": {"divination", "stars", "polished"},
    "vault": {"rune"},
    "zhenwu": {"flags"},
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


def check_chapter_sources(references, guide):
    """Chapter numbers can repeat. Check the reader address on that exact row."""
    table = guide.split("## 可行走段落", 1)[-1].split("\n## ", 1)[0]
    rows = [row for row in table.splitlines() if row.startswith("| [")]
    require(len(rows) == len(references), "Catalogue and journey guide length differ")
    for row, (guide_row, reader) in enumerate(zip(rows, references, strict=True), 1):
        links = re.findall(r"\(https://fanqienovel\.com/reader/(\d+)\)", guide_row.split("|")[1])
        require(reader in links, f"Missing reader {reader} at catalogue row {row}")


def catalog():
    """Every footprint has a model, a ground profile, a published source and a view."""
    expected = set(SITES) | {"pingxi"}
    ids = {p.stem.removeprefix("cangyun_walk_") for p in (KERNEL / "Config").glob("cangyun_walk_*.json")}
    require(ids == expected, f"Missing or unknown profiles: {ids ^ expected}")
    require({p.stem for p in MODELS.glob("*.blend")} == set(SITES), "Unpaired Blender project")
    require({p.stem for p in ATLAS.glob("*.usdc")} == expected, "Unpaired USD stage")
    require({p.stem for p in (ATLAS / "Layers").glob("*.usdc")} == set(FACADES), "Unpaired geometry layer")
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

    check_chapter_sources(references, (ROOT / "Docs/Narrative/CANGYUN_JOURNEY.md").read_text())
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


def check_sublayer(name, layer, directory):
    wanted = [layer_file(name)] if name in FACADES else []
    require(list(layer.subLayerPaths) == wanted, f"{name}: unexpected sublayer composition")
    if wanted:
        data = directory / wanted[0]
        require(data.is_file() and layer.customLayerData.get("architectureSHA256") == digest(data),
                f"{name}: missing or stale architecture")


def vista(name, source, triangles, lighting):
    stage = Usd.Stage.Open(str(ATLAS / (name + ".usdc")))
    check_sublayer(name, stage.GetRootLayer(), ATLAS)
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
    expected = atlas_shot(name, lighting, used)
    require(shot.keys() == expected.keys(), f"{name}: unmatched camera metadata")
    for field, value in expected.items():
        require(shot[field] == value, f"{name}: stale orbit {field}")
    return used


def verify_coat(name, manifest, tint, indices):
    """Partial guard-hair colours must not bleach all of the parent's materials."""
    fur = {"tiger_spire": "Detail_ochreFur", "demon_tower": "Detail_sable", "spirit_mine": "Detail_ivoryFur"}
    if name not in fur:
        return
    required = fur[name]
    total = 0
    for part, material in zip(manifest["parts"], manifest["materials"], strict=True):
        if material["name"] == "Detail_iron":
            start = part["firstIndex"]
            weight = tint[indices[start : start + part["indexCount"]], 3]
            require(not np.any(weight), f"{name}: paint overrides iron texture")
        if material["name"] != required:
            continue
        start = part["firstIndex"]
        colour = tint[indices[start : start + part["indexCount"]]]
        dye = colour[colour[:, 3] > 0.8, :3].astype(np.float32)
        if not len(dye):
            continue
        ceiling = np.array(material["color"][:3])
        require(np.all(dye <= ceiling + 0.002), f"{name}: paint bleaches {required}")
        total += np.count_nonzero(dye[:, 0] < 0.83 * ceiling[0])
    require(total > 1200, f"{name}: missing dyed guard hairs on {required}")


def face_guard(data):
    points, normals, indices = (np.asarray(data[k]) for k in ("points","normals","indices"))
    require(
        points.ndim==2 and normals.shape==points.shape and 500<=len(points)<=8192 and points.shape[1]==3
        and np.isfinite(points).all() and np.isfinite(normals).all()
        and np.allclose(np.linalg.norm(normals,axis=1),1,atol=0.0001)
        and np.all(points>=[-.095,1.425,-.155]) and np.all(points<=[.095,1.64,-.03]),
        "Arena face guard is outside its bind space",
    )
    require(
        indices.ndim==1 and indices.dtype.kind in "iu" and 1500<=indices.size<=50000 and indices.size%3==0
        and indices.min()>=0 and indices.max()<len(points),
        "Arena face guard has invalid indices",
    )
    a,b,c=points[indices.reshape(-1,3)].transpose(1,0,2)
    require(np.all(np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-10),"Collapsed mask triangles")


def verify_aperture(name, manifest, vertices, indices):
    disks = [
        (p, manifest["materials"][p["material"]])
        for p in manifest["parts"]
        if manifest["materials"][p["material"]]["journeySurface"] in {"livingGlass","portraitGlass"}
    ]
    require(len(disks) == int(name in {"gate_mirror","ascension_desk"}), f"{name}: expected exactly one live view in a mirror scene")
    if not disks:
        return
    part, material = disks[0]
    require(not ({"texture", "surfaceMap", "reflection"} & material.keys()), f"{name}: live disk must be untextured")
    if name == "gate_mirror":
        require(material["journeySurface"] == "livingGlass" and "anchor" not in part and "track" not in part,
                f"{name}: live disk must be stationary")
        diameter = (2., 4.)
    else:
        track = part.get("track")
        joints = manifest.get("motion",{}).get("tracks",[])
        require(material["journeySurface"] == "portraitGlass" and part.get("anchor") == "sequence"
                and type(track) is int and 0 <= track < len(joints)
                and joints[track]["name"] == "Yu Ci | wrist"
                and not {"hemScale","appearance"} & joints[track].keys(),
                f"{name}: glass must follow the rigid wrist")
        diameter = (.21, .35)
    start = part["firstIndex"]
    shape = vertices[indices[start : start + part["indexCount"]]]
    span = np.ptp(shape[:, :3], axis=0)
    require(
        diameter[0] <= span[0] <= diameter[1] and abs(span[1] - span[0]) < 0.001 and span[2] < 0.001,
        f"{name}: invalid aperture plane",
    )
    centre = (shape[:, :2].max(axis=0) + shape[:, :2].min(axis=0)) * 0.5
    mapped = (shape[:, :2] - centre) / [span[0], -span[1]]
    require(
        np.sum(mapped**2, axis=1).max() <= 0.25001
        and np.linalg.norm(mapped + 0.5 - shape[:, 4:6], axis=1).max() < 0.0001,
        f"{name}: wrong live image coordinates",
    )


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
    verify_coat(name, manifest, tint, indices)
    verify_aperture(name, manifest, values, indices)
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
    if "motion" in manifest:
        steps = sweep(PathProfile(name), manifest, values, indices)
        print(f"{name}: {steps:,} rigid poses checked at 48 Hz")
    return length


def check_motion(name, doc, expected):
    require(("motion" in doc) == expected, f"{name}: missing or unexpected keyframes")
    for part in doc["parts"]:
        require(("track" in part) == (part.get("anchor") == "sequence"), f"{name}: invalid bone binding")
    if not expected:
        return
    clip = doc["motion"]
    focus = np.asarray(clip["focus"])
    tracks = clip["tracks"]
    require(
        clip["fps"] == 24 and 0.1 <= clip["radius"] <= 150 and focus.shape == (3,) and np.linalg.norm(focus) < 1000,
        f"{name}: invalid animation clock or shadow projection",
    )
    require(
        1 <= len(tracks) <= 64
        and len({track["name"] for track in tracks}) == len(tracks)
        and {part["track"] for part in doc["parts"] if "track" in part} == set(range(len(tracks))),
        f"{name}: unused or missing motion tracks",
    )
    data = np.asarray([track["samples"] for track in tracks], dtype=float)
    pivot = np.asarray([track["pivot"] for track in tracks], dtype=float)
    require(
        pivot.shape == (len(tracks), 3) and (np.linalg.norm(pivot, axis=1) < 1000).all(),
        f"{name}: invalid joint centres",
    )
    require(
        data.ndim == 3
        and data.shape[2] == 7
        and 2 <= data.shape[1] <= 481
        and 0 <= clip["still"] < data.shape[1]
        and np.isfinite(data).all(),
        f"{name}: bad motion channels",
    )
    for track in tracks:
        require(1 <= len(track["name"].encode("utf-8")) <= 128, f"{name}: invalid track label")
        if "hemScale" in track:
            folds=np.asarray(track["hemScale"],dtype=float)
            require(folds.shape==(data.shape[1],) and np.isfinite(folds).all()
                    and folds.min()>=.22 and folds.max()<=1.18 and abs(folds[clip["still"]]-1)<.0001
                    and np.allclose(track["samples"],[0,0,0,0,0,0,1],atol=1e-5,rtol=0),
                    f"{name}: invalid hem contraction")
        if "appearance" in track:
            a, b, c, d = track["appearance"]
            end = (data.shape[1] - 1) / clip["fps"]
            require(
                0 <= a <= b < c <= d <= end and (a < b or a == 0) and (c < d or d == end),
                f"{name}: invalid appearance",
            )
    q = data[:, :, 3:]
    require(
        np.allclose(np.linalg.norm(q, axis=2), 1, atol=0.0001)
        and (np.linalg.norm(data[:, :, :3], axis=2) <= 300).all(),
        f"{name}: nonrigid animation",
    )
    reference = data[:, clip["still"], :]
    require(np.allclose(reference[:, :6], 0, atol=0.0001), f"{name}: atlas frame is not the reference pose")
    require(np.any(abs(data[:, :, :6]) > 0.001), f"{name}: no joint moves")
    # Discontinuities larger than 90 degrees between two film frames are
    # either a flipped interpolation or a prop teleport, both visible in play.
    delta = abs((q[:, 1:] * q[:, :-1]).sum(axis=2))
    require((delta > np.sqrt(0.5)).all(), f"{name}: discontinuous angular motion")


def validate_inspections(name, shots, items):
    required = INSPECTIONS.get(name, set())
    if shots is None:
        require(not required, f"{name}: missing study cameras")
        return
    require(isinstance(shots, list) and len(shots) == len(required) > 0, f"{name}: wrong study camera count")
    require({row["note"] for row in shots} == required, f"{name}: unknown or duplicate camera")
    for row in shots:
        item = next((x for x in items if x["dialogue"] == row["note"]), None)
        require(item is not None, f"{name}: view without a note")
        origin = np.array([item["position"][a] for a in "xyz"])
        lens = row["fieldOfView"]
        require(10 <= lens <= 120, f"{name}: invalid lens")
        eye, target = (np.array(row[k], dtype="f") for k in ("eye", "target"))
        for p in (eye, target):
            require(
                p.shape == (3,) and np.linalg.norm(p - origin) <= item["radius"] + 6, f"{name}: misplaced study"
            )
        axis = target - eye
        require(np.hypot(axis[0], axis[2]) > 1.0e-4 * np.linalg.norm(axis), f"{name}: degenerate study camera")


def validate_lighting(name, rig):
    """Mirror the specialisation and physical ranges the Metal pass reads."""
    sources = rig["lamps"]
    require(len(sources) <= 192, f"{name}: too many lights")
    if sources:
        values = np.asarray(sources, dtype=float)
        require(
            values.shape == (len(sources), 4)
            and np.isfinite(values).all()
            and (abs(values[:, :3]) <= 1000).all()
            and (0.01 <= values[:, 3]).all()
            and (values[:, 3] <= 180).all(),
            f"{name}: invalid lamps",
        )
    require(("swell" in rig) == (name == "gale"), f"{name}: inconsistent sea state")
    if "swell" in rig:
        require(0.01 <= rig["swell"] <= 1.0, f"{name}: invalid swell")
    require(
        ("mistBank" in rig) == (name in {"sword_mist", "pingxi_flight", "lingxi"}),
        f"{name}: inconsistent mist volume",
    )
    if "mistBank" in rig:
        near, far, edge, extinction = rig["mistBank"]
        require(
            -1000 <= near < far <= 1000
            and 0.1 <= edge <= 100
            and far - near >= 2 * edge
            and 0.001 <= extinction <= 2,
            f"{name}: invalid bank",
        )
    if "landmarkCount" in rig:
        count = rig["landmarkCount"]
        require(
            type(count) is int and 1 <= count <= min(4, len(rig["lamps"])), f"{name}: invalid fixed lamp budget"
        )
    if "lampColors" in rig:
        colors = np.asarray(rig["lampColors"], dtype=float)
        require(
            colors.shape == (len(rig["lamps"]), 3)
            and np.isfinite(colors).all()
            and ((colors >= 0) & (colors <= 4)).all(),
            f"{name}: invalid local light palette",
        )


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
    check_motion(name, doc, "sequence" in ANCHORS.get(name, set()))
    rig = doc["lighting"]
    validate_lighting(name, rig)
    if "inspections" in doc or name in INSPECTIONS:
        items = read(route_file(name).parent / f"interactables_{name}.json")["interactables"]
        validate_inspections(name, doc.get("inspections"), items)
    require(("faceGuard" in doc) == (name == "arena_final"), f"{name}: wrong head attachment")
    if "faceGuard" in doc:
        face_guard(doc["faceGuard"])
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
        rendered = vista(name, doc["sourceBlendSHA256"], cursor // 3, rig)
    print(f"{name}: {cursor // 3:,} triangles, {lengths} batches, {len(anchors)} moving groups", flush=True)
    return rendered


if __name__ == "__main__":
    finishes = catalog()
    textures = set()
    for location in SITES:
        textures.update(check(location, finishes))
    generated = {p.name for p in (ATLAS / "Surfaces").glob("Chapter_*.png")}
    require(generated <= textures, f"Unused plates: {generated - textures}")
