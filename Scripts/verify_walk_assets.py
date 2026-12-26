"""Check the two shipped Metal landscapes against their Blender sources."""

import hashlib
import json
import struct
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WALK = ROOT / "Sources/DivineFavoredCoupleApp/Resources/CangyunWalk"
ART = ROOT / "Docs/Art/World/Cangyun/Authoring"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_lids(part, material, pivot, vertices, closed):
    """Only the four lids use the untextured UV pair as an angular displacement and yaw."""
    blink = np.asarray(part["blink"], dtype=float)
    if (blink.shape != (5,) or not np.isfinite(blink).all() or blink[1] - pivot[1] <= .06
            or np.linalg.norm(blink[:3] - pivot[:3]) >= .28
            or not (.3 <= blink[3] <= 10 and 1 <= blink[4] <= 15 and blink[3] < blink[4])):
        raise ValueError(f"Invalid eye pivot or timing at {pivot}")
    if (material["name"] != "Townsfolk skin" or material.get("texture") or material.get("surfaceMap")
            or np.max(np.linalg.norm(vertices[:, :3] - blink[:3], axis=1)) > .08):
        raise ValueError(f"Invalid lid batch at {pivot}")
    angles = vertices[:, 4]
    if (not (-1.25 < angles.min() < -.05 and .05 < angles.max() < 1.25)
            or not np.allclose(vertices[:, 5], pivot[3], rtol=0., atol=1.e-6)):
        raise ValueError(f"Invalid lid arcs at {pivot}")
    if not np.any(vertices[:, 3] - closed > .1) or np.ptp(closed) < .1:
        raise ValueError(f"Missing closed-lid occlusion at {pivot}")


def residents(manifest, vertices, indices):
    """A gaze pivot must move the skin, eyes, hair and head covering as one portrait."""
    portraits = {}
    eyelids = set()
    panels = set()
    for number, part in enumerate(manifest["parts"]):
        material = manifest["materials"][part["material"]]
        cornea = material["name"] == "Townsfolk eye"
        if cornea != material.get("cornea", False) or (cornea and any(material.get(k) for k in ("texture", "surfaceMap"))):
            raise ValueError("Invalid Pingxi corneal surface")
        if "glance" not in part:
            if "blink" in part or material["name"] in {"Townsfolk eye", "Townsfolk hair", "Townsfolk complexion"}:
                raise ValueError("Stranded eye, lid or hair mesh")
            continue
        pivot = np.asarray(part["glance"], dtype=float)
        if (pivot.shape != (4,) or not np.isfinite(pivot).all() or abs(pivot[3]) > np.pi
                or part.get("anchor") or material.get("leafMotion") or material.get("reflection")):
            raise ValueError(f"Invalid Pingxi glance on part {number}")
        transforms = [p["matrix"] for p in manifest["instances"] if p["part"] == number]
        if len(transforms) != 1 or not np.array_equal(transforms[0], np.eye(4).ravel()):
            raise ValueError(f"Instanced head at {number}")
        start = part["firstIndex"]
        ids = indices[start:start + part["indexCount"]]
        points = vertices["shape"][ids]
        if not len(points) or np.max(np.linalg.norm(points[:, :3] - pivot[:3], axis=1)) > .46:
            raise ValueError(f"Portrait outside the neck frame at {number}")
        if material["name"] == "Townsfolk complexion":
            if material.get("texture") != "pingxi_portraits_diff_1k.jpg" or not material.get("surfaceMap"):
                raise ValueError(f"Missing facial pigment or relief on part {number}")
            uv = points[:, 4:6]
            columns = np.floor(3 * uv[:, 0]).astype(int)
            weight = vertices["tint"][ids, 3]
            if not (0 < uv.min() and uv.max() < 1 and np.ptp(columns) == 0 and weight.min() < .35 and weight.max() == 1):
                raise ValueError(f"Invalid skin projection on part {number}")
            # Inside the lip ring the skin scan must have no influence, even in sunlight.
            color = vertices["tint"][np.unique(ids)]
            lining = (color[:, 3] == 1) & (color[:, 1] < .01) & (color[:, 0] < .07)
            if np.count_nonzero(lining) != 304:
                raise ValueError(f"Missing inner mouth pigment on part {number}")
            panels.add(int(columns[0]))
        if "blink" in part:
            if tuple(pivot) in eyelids:
                raise ValueError(f"Duplicate blink on part {number}")
            check_lids(part, material, pivot, points, vertices["tint"][ids, 3])
            eyelids.add(tuple(pivot))
        else:
            portraits.setdefault(tuple(pivot), set()).add(material["name"])
    if eyelids != portraits.keys():
        raise ValueError("Missing lids or face in Pingxi")
    required = {"Townsfolk eye", "Townsfolk complexion", "Townsfolk hair"}
    coverings = {"Homespun reed", "Homespun madder", "Townsfolk straw"}
    if len(portraits) != 3 or panels != {0, 1, 2} or any(not required < names for names in portraits.values()) or (
        set.union(*portraits.values()) != required | coverings
    ):
        raise ValueError("Incomplete Pingxi street portraits")


def scanned_surface(material, atlas, colour_k, relief_mm):
    """Check that Metal sees the authoring pigment and a matching linear data tile."""
    colour = f"{atlas}_diff_{colour_k}k.jpg"
    detail = f"{atlas}_{relief_mm}mm_surface.png"
    if material.get("texture") != colour or material.get("surfaceMap") != detail:
        raise ValueError(f"Missing colour or relief on {material['name']}")
    source = ART / "Candidates/pingxi-woodland-road/Textures" / atlas / colour
    if digest(source) != digest(WALK / colour):
        raise ValueError(f"Altered pigment on {material['name']}")
    with (WALK / detail).open("rb") as handle:
        if handle.read(24) != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", 1024, 1024):
            raise ValueError(f"Truncated relief on {material['name']}")


def wickerwork(manifest, vertices, indices):
    """Weld the UV seam before testing the two-sided closure of the actual street mesh."""
    parts = [part for part in manifest["parts"]
             if manifest["materials"][part["material"]]["name"] == "Split osier and reed skin"]
    if len(parts) != 1 or any(k in parts[0] for k in ("glance", "blink", "anchor")):
        raise ValueError("Missing or moving Pingxi wickerwork")
    part = parts[0]
    scanned_surface(manifest["materials"][part["material"]], "pingxi_wicker", 1, 1)
    start = part["firstIndex"]
    ids, corners = np.unique(indices[start:start + part["indexCount"]], return_inverse=True)
    data = vertices[ids]
    uv = data["shape"][:, 4:6]
    a, b, c = uv[corners.reshape(-1, 3)].transpose(1, 0, 2)
    u, v = b - a, c - a
    if not np.all(np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) > 1.e-8) or np.ptp(data["tint"][:, 0]) < .2:
        raise ValueError("Lost fibre direction or seasoning on the street")

    # A capped length is a sphere topologically, a closed cord is a torus.
    # The packed vertex format duplicates the first section at every UV seam.
    xyz, welded = np.unique(data["shape"][:, :3], axis=0, return_inverse=True)
    faces = welded.ravel()[corners.reshape(-1, 3)].astype(np.int64)
    after = np.roll(faces, -1, axis=1)
    directed = np.sort((faces * len(xyz) + after).ravel())
    if np.any(np.diff(directed) == 0) or not np.array_equal(directed, np.sort((after * len(xyz) + faces).ravel())):
        raise ValueError("Open or doubled edge in the wickerwork")
    # Count each connected component independently. Every join below replaces
    # a larger representative by a smaller one. The set can only shrink.
    root = np.arange(len(xyz))
    while True:
        labels = root[faces]
        low = np.min(labels, axis=1, keepdims=True)
        if np.all(labels == low):
            break
        np.minimum.at(root, labels, low)
        root = root[root]
    points = np.bincount(root)
    triangles = np.bincount(root[faces[:, 0]], minlength=len(points))
    euler = (points - triangles // 2)[points != 0]
    stems = 9 * (13 + 22) + 4 * 54
    plies = (8 + 4) * 2 * 3
    if len(euler) != stems + plies or np.count_nonzero(euler == 2) != stems or np.count_nonzero(euler == 0) != plies:
        raise ValueError("Missing or joined window strips, stakes, reeds or cord plies")


def street_details(manifest, vertices, indices):
    """Protect the fitted hands, rolled vessels and hand-spun coats through vertex packing."""
    # One batch per material. No stationary body part may pick up the neck transform.
    jacket_triangles = 2 * (88 * 57 + 2 * 40 * 36)
    pieces = [
        ("Townsfolk hands", "pingxi_palms", 6 * 6772 * 2, 1),
        ("Glazed charcoal-brown rain jars", "pingxi_iron_glaze", 4 * (151 * 96 * 2 + 2 * (96 - 2)), 1),
    ]
    pieces.extend(("Patched flax " + dye, "pingxi_flax", jacket_triangles, 2) for dye in ("slate", "walnut", "moss"))
    for label, atlas, triangles, relief_mm in pieces:
        parts = [p for p in manifest["parts"] if manifest["materials"][p["material"]]["name"] == label]
        if len(parts) != 1 or parts[0]["indexCount"] != triangles * 3 or any(k in parts[0] for k in ("glance", "blink", "anchor")):
            raise ValueError(f"Incorrect stationary geometry for {label}")
        part = parts[0]
        material = manifest["materials"][part["material"]]
        scanned_surface(material, atlas, 1, relief_mm)
        start = part["firstIndex"]
        samples = vertices[indices[start:start + part["indexCount"]]]
        uv = samples["shape"][:, 4:6]
        if atlas == "pingxi_flax":
            # Both open sides and the two sleeve seams are laid out in metres.
            # A degenerate triangle or a triplanar fallback loses the actual grain.
            a, b, c = uv.reshape(-1, 3, 2).transpose(1, 0, 2)
            x, y = b - a, c - a
            area = x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]
            if not (np.ptp(uv, axis=0).min() > 1.2 and np.abs(area).min() > 1.e-7):
                raise ValueError(f"Missing cloth pattern on {label}")
        elif not (.009 < uv[:, 1].min() and uv[:, 1].max() < .991 and np.ptp(uv[:, 0]) > .9):
            raise ValueError(f"Missing seam or gutter on {label}")
        if label == "Townsfolk hands":
            coverage = samples["tint"][:, 3]
            if not (.009 < uv[:, 0].min() and uv[:, 0].max() < .991 and coverage.min() < .53 and coverage.max() > .96):
                raise ValueError("Missing cuticles or detached wrist island")


def water(manifest, vertices, indices):
    """Every triangle uses one local capture, independent of draw order."""
    parts = [part for part in manifest["parts"] if manifest["materials"][part["material"]].get("reflection")]
    if len(parts) != 1:
        raise ValueError("Expected a single water batch")
    part = parts[0]
    material = manifest["materials"][part["material"]]
    if any(material.get(k) for k in ("texture", "surfaceMap", "leafMotion", "cutout", "horizon")):
        raise ValueError("Unexpected surface channels on Pingxi water")
    path = WALK / material["reflection"]
    with path.open("rb") as handle:
        header = handle.read(24)
    if header != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", 1024, 512):
        raise ValueError("Invalid reflection atlas")
    start = part["firstIndex"]
    corners = indices[start:start + part["indexCount"]].reshape(-1, 3)
    uv = vertices["shape"][corners, 4:6]
    tiles = {(u, v) for u in (.125, .375, .625, .875) for v in (.25, .75)}
    if not np.all(uv == uv[:, :1]) or {tuple(c) for c in uv[:, 0]} != tiles:
        raise ValueError("Missing or ambiguous water probe")


def street_surface(manifest, vertices, indices):
    """The two exported charts meet exactly where the walking sound changes."""
    route = json.loads((ROOT / "Sources/GameKernel/Config/cangyun_walk_pingxi.json").read_text())
    entry = route["townEntrance"]
    stations = route["stations"]
    left, right = (np.interp(entry, [s["distance"] for s in stations], [s[k] for s in stations]) for k in ("left", "right"))
    surfaces = [m for m in manifest["materials"] if m.get("silt")]
    expected = {"pingxi_paving_diff_2k.jpg", "pingxi_cartway_diff_2k.jpg", "brown_mud_leaves_01_diff_2k.jpg"}
    if (len(surfaces) != len(expected) or {m["texture"] for m in surfaces} != expected or
            len({m["roughness"] for m in surfaces}) != 1 or not all(m.get("surfaceMap") for m in surfaces)):
        raise ValueError("Inconsistent coating at the Pingxi road edges")

    def surface(name, relief):
        albedo = f"pingxi_{name}_diff_2k.jpg"
        parts = [p for p in manifest["parts"] if manifest["materials"][p["material"]].get("texture") == albedo]
        if len(parts) != 1:
            raise ValueError(f"Missing or incomplete Pingxi {name}")
        part = parts[0]
        scanned_surface(manifest["materials"][part["material"]], f"pingxi_{name}", 2, relief)
        ids = indices[part["firstIndex"]:part["firstIndex"] + part["indexCount"]]
        if not len(ids):
            raise ValueError(f"Empty Pingxi {name}")
        xyzuv = vertices["shape"][ids]
        distance = -xyzuv[:, 2]
        lo, hi = distance.min(), distance.max()
        if name == "paving":
            aligned = abs(float(lo) - entry) <= 1e-5 and hi >= stations[-1]["distance"]
        else:
            aligned = abs(float(hi) - entry) <= 1e-5 and lo <= stations[0]["distance"]
        if not aligned:
            raise ValueError(f"Pingxi {name} does not match the town footstep transition")
        fade = vertices["tint"][ids, 3]
        ends = np.abs(distance - entry) < 1e-5
        if fade[ends].min() < .84 or fade.min() > .4:
            raise ValueError(f"Missing road dust along the {name} threshold")
        seam = ends & (xyzuv[:, 0] >= left) & (xyzuv[:, 0] <= right)
        if not seam.any() or np.any(fade[seam] != 1):
            raise ValueError(f"Open material edge at the {name} threshold")
        samples = np.column_stack((xyzuv[seam, :3], vertices["tint"][ids[seam], :3]))
        return np.unique(samples, axis=0)

    if not np.array_equal(surface("paving", 24), surface("cartway", 36)):
        raise ValueError("Different geometry or colour on the two sides of the street threshold")


def vegetation(manifest, vertices, indices):
    """In the v3 breeze, pigment alpha pins the petioles and the whole of a fallen leaf."""
    growing, fallen = 0, 0
    woodland = []
    for part in manifest["parts"]:
        surface = manifest["materials"][part["material"]]
        if surface.get("texture") == "pingxi_elm_bough.png":
            start = part["firstIndex"]
            ids = np.unique(indices[start:start + part["indexCount"]])
            pins = vertices["tint"][ids, 3]
            v = vertices["shape"][ids, 5]
            root, middle, tip = np.isclose(v, .984), np.isclose(v, .5), np.isclose(v, 0.)
            # The two quads have distinct face normals at the fold. The GPU
            # duplicates those middle vertices. Both copies must be pinned alike.
            count = part["indexCount"] // 12
            for mask, expected in ((root, 1), (middle, 2), (tip, 1)):
                sample = vertices["shape"][ids[mask]]
                positions, multiplicity = np.unique(sample[:, :3], axis=0, return_counts=True)
                if (len(positions) != count * 2 or not np.all(multiplicity == expected)
                        or not np.array_equal(np.sort(sample[:, 4]), np.repeat([0., 1.], count * expected))):
                    raise ValueError("Incorrect elm cross section")
            if (not surface.get("cutout") or not 0 < surface.get("leafMotion", 0) <= 1
                    or part["indexCount"] % 12 or not np.all(root | middle | tip)
                    or not np.all(pins[root] == 1) or not np.all(pins[middle] == np.float16(.74))
                    or not np.all(pins[tip] == 0)):
                raise ValueError("Detached elm bough or invalid stem weights")
            woodland.append(count)
            continue
        if surface.get("texture") != "pingxi_verge_diff_1k.jpg":
            continue
        if not 0 < surface.get("leafMotion", 0) <= 1 or not surface.get("surfaceMap"):
            raise ValueError("Missing leaf wind response or relief")
        start = part["firstIndex"]
        ids = np.unique(indices[start:start + part["indexCount"]])
        points = vertices["shape"][ids]
        pins = vertices["tint"][ids, 3]
        # UVs are flipped for Metal. The bottom row in game space is fallen foliage.
        v = 4 * (1 - points[:, 5])
        height = v - np.floor(v)
        tip = (v < 3) & (height > .92)
        ground = v > 3
        if (not np.any(tip) or not np.any(height < .08) or np.any(pins[ground | (height < .08)] != 1)
                or np.any(pins[tip] >= 1) or np.any(height < .07) or np.any(height > .93)):
            raise ValueError("Detached stem, moving litter or lost UV margin")
        growing += int(tip.sum())
        fallen += int(ground.sum())
    if not growing or not fallen:
        raise ValueError("Missing leaf geometry")
    if sorted(woodland) != [76] * 3 + [90] * 3:
        raise ValueError("Incomplete elm geometry on the road or the hills")


def harvest(manifest, blend, vertices, indices):
    """Check both source links, root weights and lighting on repeated harvest meshes."""
    route = ROOT / "Sources/GameKernel/Config/cangyun_walk_pingxi.json"
    if (manifest.get("sourceHarvestSHA256") != digest(blend.with_name("Pingxi_Harvest.blend"))
            or manifest.get("sourceRouteSHA256") != digest(route)):
        raise ValueError("Pingxi harvest layer or road profile is stale")
    moving = {"silk", "grain", "grass", "reed", "leaf", "ochre", "linen", "flag", "rust"}
    fixed = {"bronze", "tea", "fruit", "cord", "cane", "straw", "lacquer", "amber"}
    placements = np.bincount([item["part"] for item in manifest["instances"]], minlength=len(manifest["parts"]))
    found = set()
    for number, part in enumerate(manifest["parts"]):
        surface = manifest["materials"][part["material"]]
        if not surface["name"].startswith("Pingxi | "):
            continue
        key = surface["name"].removeprefix("Pingxi | ")
        if key not in moving | fixed:
            continue
        if not placements[number] or part["indexCount"] <= 0 or part["indexCount"] % 3:
            raise ValueError(f"Missing harvest geometry on {key}")
        found.add(key)
        weight = surface.get("leafMotion", 0)
        if (key in moving and not 0 < weight <= .384) or (key in fixed and weight != 0):
            raise ValueError(f"Incorrect wind response on {key}")
        start = part["firstIndex"]
        block = vertices[indices[start:start + part["indexCount"]]]
        pins = block["tint"][:, 3]
        if key in {"flag", "grass", "reed", "leaf", "ochre"} and (pins.max() != 1 or pins.min() >= .5):
            raise ValueError(f"Missing fixed roots or movable tips on {key}")
        if key in {"grass", "reed"} and not np.all(pins[block["shape"][:, 1] < 0] == 1):
            raise ValueError(f"Moving below-ground roots on {key}")
        if key in {"grain", "silk"} and (pins.min() != 0 or pins.max() >= .5):
            raise ValueError(f"Missing free grain or plume tips on {key}")
        if key in {"grain", "leaf", "cane"} and not np.any(block["shape"][:, 3] > 0):
            raise ValueError(f"Missing local occlusion on {key}")
    if missing := (moving | fixed) - found:
        raise ValueError(f"Missing Pingxi harvest materials {sorted(missing)}")


def valley(manifest, vertices, indices):
    """Audit the actual coordinates used for the mountain spring in the Metal pack."""
    if len(manifest["instances"]) > 12000:
        raise ValueError("Pingxi exceeds its placement budget")
    counts = np.bincount([item["part"] for item in manifest["instances"]], minlength=len(manifest["parts"]))
    by_style = {}
    for number, part in enumerate(manifest["parts"]):
        surface = manifest["materials"][part["material"]]
        key = surface.get("valleySurface")
        if key is None:
            continue
        if (part.get("glance") or part.get("anchor") or counts[number] < 1
                or any(surface.get(k) for k in ("cornea", "reflection", "cutout", "silt", "hillside", "leafMotion"))):
            raise ValueError(f"Incompatible valley state on {key}")
        if (key == "plaster") != bool(surface.get("texture")) or (key == "plaster") != bool(surface.get("surfaceMap")):
            raise ValueError(f"Missing or unexpected maps on {key}")
        by_style.setdefault(key, []).append(number)
    if set(by_style) != {"cliff", "pine", "plaster", "fall", "pool"}:
        raise ValueError("Incomplete valley surface set")
    for key in ("pine", "cliff"):
        if not any(counts[i] > 1 for i in by_style[key]):
            raise ValueError(f"Lost geometry sharing for {key}")

    def stream(key):
        matches = by_style[key]
        if len(matches) != 1 or counts[matches[0]] != 1:
            raise ValueError(f"Expected one {key} mesh")
        item = next(item for item in manifest["instances"] if item["part"] == matches[0])
        if not np.array_equal(item["matrix"], np.eye(4).ravel()):
            raise ValueError(f"{key} must be baked in world coordinates")
        part = manifest["parts"][matches[0]]
        first = part["firstIndex"]
        return vertices["shape"][np.unique(indices[first:first + part["indexCount"]])]

    pool, fall = stream("pool"), stream("fall")
    level = pool[0, 1]
    if np.ptp(pool[:, 1]) > .001 or not np.allclose(pool[:, [0, 2]] - pool[:, 4:6] * [1, -1],
                                                     pool[0, [0, 2]] - pool[0, 4:6] * [1, -1], atol=.001):
        raise ValueError("Invalid impact coordinates or non-level basin")
    across, seconds = fall[:, 4:6].T
    # Each streamline starts on the shelf. After the lip, the fall distance
    # is 1/2 g t^2. A flipped or cropped UV island gives the wrong water speed.
    lip = fall[seconds == 0]
    if len(lip) < 4 or np.ptp(lip[:, 1]) > .25 or np.median(lip[:, 1]) < level + 10:
        raise ValueError("Missing or collapsed waterfall lip")
    for u in np.unique(across):
        row = fall[across == u]
        profile = row[:, 1] + 4.905 * np.maximum(0, row[:, 5]) ** 2
        if (row[:, 5].min() >= 0 or np.ptp(profile) > .002 or row[:, 1].min() >= level
                or np.max(np.diff(np.sort(row[row[:, 5] >= 0, 5])), initial=0.) > .15):
            raise ValueError(f"Discontinuous stream at {u:.3f} m")


def mesh_buffer(manifest, kind, count, dtype):
    """Verify the stored file and the exact byte sequence Metal will read."""
    name = manifest[kind + "File"]
    if not name or Path(name).name != name or ".." in name or "\\" in name:
        raise ValueError(f"Invalid {kind} file")
    path = WALK / name
    expected = count * np.dtype(dtype).itemsize
    file_hash = "sha256" if kind == "vertex" else "indexSHA256"
    if not 0 < path.stat().st_size < 100 * 1024 * 1024 or digest(path) != manifest[file_hash]:
        raise ValueError(f"Damaged or oversize mesh buffer {name}")
    content_key = kind + "ContentSHA256"
    encoding = manifest.get("bufferEncoding")
    if encoding is None:
        if content_key in manifest or path.stat().st_size != expected:
            raise ValueError(f"Invalid raw mesh buffer {name}")
        return np.memmap(path, dtype=dtype, mode="r")
    if encoding != "zlib":
        raise ValueError(f"Unknown mesh encoding {encoding}")
    reader = zlib.decompressobj()
    data = reader.decompress(path.read_bytes(), expected + 1)
    if (not reader.eof or reader.unused_data or reader.unconsumed_tail or len(data) != expected
            or hashlib.sha256(data).hexdigest() != manifest[content_key]):
        raise ValueError(f"Invalid decoded mesh buffer {name}")
    return np.frombuffer(data, dtype=dtype)


def check(name, blend):
    manifest = json.loads((WALK / (name + ".runtime.json")).read_bytes())
    if digest(blend) != manifest["sourceBlendSHA256"]:
        raise ValueError(f"{name}: out-of-date Blender export")
    street = name == "pingxi"
    stride = 40 if street else 48
    if manifest["vertexStride"] != stride or manifest["version"] != (3 if street else 2):
        raise ValueError(f"{name}: unexpected landscape vertex layout")
    if not 3 <= manifest["vertexCount"] <= 4_000_000 or not 3 <= manifest["indexCount"] <= 12_000_000:
        raise ValueError(f"{name}: invalid mesh element counts")
    layout = np.dtype([("shape", "<f4", 8), ("tint", "<f2" if street else "<f4", 4)])
    vertices = mesh_buffer(manifest, "vertex", manifest["vertexCount"], layout)
    indices = mesh_buffer(manifest, "index", manifest["indexCount"], "<u4")
    if not all(np.isfinite(vertices[key]).all() for key in ("shape", "tint")) or indices.max() >= manifest["vertexCount"]:
        raise ValueError(f"{name}: invalid mesh data")
    if street:
        tint = vertices["tint"]
        if np.signbit(tint).any() or tint.max() > 1:
            raise ValueError("Invalid street tint channel")
        occlusion = vertices["shape"][:, 3]
        if occlusion.min() < 0 or occlusion.max() > 1 or not np.any(occlusion > .1):
            raise ValueError("Invalid or missing Pingxi ambient occlusion")
        residents(manifest, vertices, indices)
        street_details(manifest, vertices, indices)
        wickerwork(manifest, vertices, indices)
        water(manifest, vertices, indices)
        street_surface(manifest, vertices, indices)
        vegetation(manifest, vertices, indices)
        harvest(manifest, blend, vertices, indices)
        valley(manifest, vertices, indices)
    elif (any("glance" in part or "blink" in part for part in manifest["parts"])
          or any("reflection" in material or "cornea" in material for material in manifest["materials"])):
        raise ValueError("Only Pingxi has residents and local reflection captures")
    textures = {manifest["sky"]}
    for material in manifest["materials"]:
        textures.update(material[key] for key in ("texture", "surfaceMap", "reflection") if material.get(key))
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
