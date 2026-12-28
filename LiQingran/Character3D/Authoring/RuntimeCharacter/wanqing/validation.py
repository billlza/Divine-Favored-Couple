"""Read the compiled character and the normal domains independently of the scene builders."""

import hashlib
import json
import struct
from itertools import pairwise

import numpy as np

from . import expression, grain, hair_frames, lid_arc, sable, silver, stature, tassels


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_enamel(corners, red, channel):
    """Check the lip-facing edge and both dental arches in bind space, independently on each side."""
    check(channel in ("Albedo", "Roughness"), f"Unknown enamel channel {channel}")
    check(red.ndim == 1 and corners.shape == (red.size, 3) and np.isfinite(corners).all(), "Invalid enamel samples")
    for side in (-1, 1):
        mask = side * corners[:, 0] > 0
        depth = corners[mask, 1]
        shade = red[mask]
        # Seating the teeth moves the front crowns relative to the lips. Retain
        # an absolute check at the opening and measure the full incisor band
        # from its leading edge, not from a plane through the soft tissue.
        check(depth.size and 0. < depth.min() < .0045 and np.ptp(depth) > .039, "Misplaced or shortened dental arch")
        edge = shade[depth < .0045]
        incisors = depth - depth.min() < .0045
        shoulder = shade[incisors & (depth >= .0045)]
        far = shade[depth > .018]
        count = np.count_nonzero(incisors)
        check(min(len(edge), len(shoulder)) > 64 and len(far) > count > 300, "Truncated dental arch")
        for front in (edge, shoulder):
            if channel == "Albedo":
                check(np.percentile(front, 75) > 2 * np.percentile(far, 95), "Unshaded back teeth")
            else:
                check(np.percentile(front, 25) + .11 < np.percentile(far, 25), "Glossy molars")


def hair_triangles(counts):
    """Triangulate USD corners, keeping their own normals even where two share a point."""
    check(counts.ndim == 1 and counts.size and np.all((counts == 3) | (counts == 4)), "Invalid USD hair polygon")
    starts = np.cumsum(counts) - counts
    return np.vstack((starts[:, None] + [0, 1, 2], starts[counts == 4, None] + [0, 2, 3]))


def check_hair_faces(triangles, normals, source):
    """A positive signed projection is required at each of the three corners, not just the mean."""
    check(triangles.shape == normals.shape and len(triangles) and triangles.shape[1:] == (3, 3),
          f"{source} lost the hair normal domain")
    a, b, c = triangles.transpose(1, 0, 2)
    area = np.cross(b - a, c - a)
    signed = np.sum(area[:, None] * normals, axis=2)
    check(np.isfinite(signed).all() and np.min(signed) > 1e-11,
          f"{source} has {np.count_nonzero(~np.isfinite(signed) | (signed <= 1e-11))} collapsed or reversed hair corners")


def check_brow(uv, lane):
    """Measure the two narrow strips after triangle splitting and float32 export."""
    count = 2 * (sable.COLUMNS - 1) * (sable.ROWS - 1)
    check(lane in (0, 1) and uv.shape == (count, 3, 2) and np.isfinite(uv).all(), "Incomplete brow chart")
    pixels = uv.astype(np.float64) * sable.SIZE - (lane * sable.LANE, 0.)
    bounds = np.array((sable.LANE, sable.HEIGHT)) - sable.MARGIN
    check(np.allclose(pixels.min(axis=(0, 1)), sable.MARGIN, atol=1.e-4, rtol=0.)
          and np.allclose(pixels.max(axis=(0, 1)), bounds, atol=1.e-4, rtol=0.), "Brow crosses atlas lanes")
    u, v = (pixels[:, 1] - pixels[:, 0]).T
    x, y = (pixels[:, 2] - pixels[:, 0]).T
    area = np.prod(bounds - sable.MARGIN)
    check(np.allclose(u * y - v * x, 2. * area / count, atol=.003, rtol=0.), "Folded brow chart")


def check_medallion(uv):
    """The disk is a triangle fan. The annular strip is 32 quads on the raised rim."""
    check(uv.shape == (96, 3, 2) and np.isfinite(uv).all(), "Incomplete medallion")
    a, b, c = uv.astype(np.float64).transpose(1, 0, 2)
    u, v = (b - a).T
    s, t = (c - a).T
    check(np.all(u * t - v * s > 0.), "Folded medallion chart")
    radii = np.sort(silver.SPAN * np.linalg.norm(uv - .5, axis=2))
    face = np.isclose(radii[:, 0], 0., atol=.005)
    rim = radii[~face]
    check(face.sum() == 32 and np.allclose(radii[face, 1:], 16.7125, atol=.005)
          and np.allclose(rim[:, [0, 2]], [14.6, 16.], atol=.005)
          and np.all(np.min(np.abs(rim[:, 1, None] - [14.6, 16.]), axis=1) < .005),
          "Silver face or rim off the die")


def check_groom_slots(manifest, expected):
    """Match every Blender hair material slot to exactly one non-empty Metal draw range."""
    surfaces = {material["id"]: material["name"] for material in manifest["materials"]}
    actual = {}
    for part in manifest["parts"]:
        if part["group"] != "hair":
            continue
        name = part["id"]
        check(name not in actual and part["indexCount"] > 0, f"Repeated or empty grooming slot {name}")
        check(part["material"] in surfaces, f"Missing material on {name}")
        actual[name] = (surfaces[part["material"]], part["indexCount"])
    check(actual and actual.keys() == expected.keys(), f"Unmatched hair slots {sorted(actual.keys() ^ expected.keys())}")
    for name, region in expected.items():
        check(actual[name] == region, f"Material or index count differs on {name}")


def check_tip_weights(bounds, joint, weight, name):
    """Both edges of each short terminal section must follow its central guide."""
    size = np.diff(bounds)
    check(size.size and bounds[0] == 0 and bounds[-1] == len(joint)
          and np.all((size >= 9) & (size % 3 == 0)), f"Unexpected section layout on {name}")
    tips = np.concatenate([np.arange(max(first, end - 3 * hair_frames.TIP_ROWS), end)
                           for first, end in pairwise(bounds)])
    # USD may reorder slots and pad with zero-weight joints.
    joints = joint[tips]
    weights = weight[tips]
    for bone in np.unique(joints):
        share = np.sum((joints == bone) * weights, axis=-1).reshape(-1, 3)
        check(np.allclose(share, share[:, 1:2], atol=2.e-6, rtol=0.),
              f"Transverse weight drift on {name} at joint {bone}")


def check_coil(uv):
    """A mirrored chart is valid, but no triangle may bridge the cut in the azimuth."""
    grain.check_winding(uv, "Coiled hair")
    check(uv.min() >= 0. and uv.max() <= 1. and np.ptp(uv[:, :, 1], axis=1).max() <= .5,
          "Knot winds across the seam")


def check_forelocks(uv):
    """One atlas strip per triangle, with space for the filter at both ends."""
    from .comb import LANES, SIZE

    check(uv.ndim == 3 and uv.shape[1:] == (3, 2) and len(uv) and np.isfinite(uv).all(), "Missing forelock UVs")
    lane = np.floor(uv[:, :, 0] * LANES)
    check(np.all((0 <= lane) & (lane < LANES)) and np.all(lane == lane[:, :1]), "Forelock samples across strips")
    local = uv - np.stack((lane / LANES, np.zeros_like(lane)), axis=-1)
    gutter = np.minimum(local, np.array([1. / LANES, 1.]) - local)
    check(np.min(gutter) >= 2. / SIZE, "Forelock repeats into an adjacent root or tip")
    # Locks on opposite sides can be mirrored. Both need a footprint
    # larger than half a texel squared after float32 export.
    a, b, c = uv.astype(np.float64).transpose(1, 0, 2)
    u, v = (b - a).T
    s, t = (c - a).T
    check(np.min(np.abs(u * t - v * s)) > 1. / SIZE**2, "Collapsed forelock UVs")


def check_strand_edges(vertices, triangles, source):
    """Check both ends of the transverse edge, independently of Blender's vertex order."""
    u, v = vertices[triangles, 12], vertices[triangles, 13]
    check(np.allclose(np.abs(u - .5), .492, atol=1.e-6, rtol=0) and np.all((.008 <= v) & (v < .992)),
          f"Invalid strand lookup coordinates in {source}")
    # The two endpoints of a cross section have the same lookup row. A
    # constant-width section can share it with the diagonal, so check length too.
    other = np.roll(triangles, -1, axis=1)
    span = vertices[triangles, :3] - vertices[other, :3]
    radius = .5 * np.linalg.norm(span, axis=2)
    fraction = (v - .008) / .984
    matches = ((u != np.roll(u, -1, axis=1)) & (v == np.roll(v, -1, axis=1))
               & (np.abs(radius * np.sqrt(1 - fraction ** 2) - .00052) < 2.e-7))
    check(np.all(matches.sum(axis=1) == 1), f"Missing or ambiguous cross section in {source}")
    a, b = triangles[matches], other[matches]
    check(np.array_equal(np.unique(np.concatenate((a, b))), np.unique(triangles)), f"Incomplete strips in {source}")
    for tip, opposite in ((a, b), (b, a)):
        offset = .5 * (vertices[tip, :3] - vertices[opposite, :3])
        side = np.cross(vertices[tip, 8:11], vertices[tip, 4:7])
        signed = np.sum(offset * side, axis=1)
        check(np.all(np.abs(signed) > 1.e-8) and np.allclose(signed, vertices[tip, 7], atol=1.e-8, rtol=0),
              f"Bad strand offset in {source}")


def read_json(path):
    return json.loads(path.read_bytes())


def sha256(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_file(directory, record):
    path = directory / record["path"]
    check(path.name == record["path"] and not path.is_symlink() and path.is_file(), f"Expected a local file in {directory}: {path}")
    check(path.stat().st_size == record["sizeBytes"] and sha256(path) == record["sha256"], f"Stale asset {path.name}")


def image_size(path):
    with path.open("rb") as stream:
        header = stream.read(24)
    check(header[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", f"Missing PNG header {path}")
    return struct.unpack(">II", header[16:])


def verify_motion(folder, manifest):
    rig = read_json(folder / manifest["rig"]["path"])
    check(len(rig["bones"]) == 60, "Missing joints in the live skeleton")
    bank = read_json(folder / manifest["swordplay"]["path"])
    check(bank["rigSHA256"] == manifest["rig"]["sha256"], "Mismatched animation bank")
    return rig


def verify_walk_edit(original, fitted):
    """All unedited channels must be identical before an existing motion bank can use the new file."""
    fields = {"bones", "clips"}
    check(original.keys() == fitted.keys() == fields, "Unexpected skeleton fields")
    check(original["bones"] == fitted["bones"] and len(fitted["bones"]) == 60, "Rest skeleton or bind matrices changed")
    names = [bone["name"] for bone in fitted["bones"]]
    moving = {"root", *(f"skirt_{i}" for i in range(4)), *(f"{part}_{side}" for side in "LR" for part in ("thigh", "calf", "foot"))}
    check(moving <= set(names), "Missing legs or cloth joints")
    check(sorted(c["name"] for c in original["clips"]) == ["idle", "walking"], "Missing motion source")
    for before, after in zip(original["clips"], fitted["clips"], strict=True):
        if before["name"] == "idle":
            check(before == after, "Standing pose changed")
            continue
        check(before.keys() == after.keys() == {"name", "fps", "frames"} and after["name"] == "walking"
              and before["fps"] == after["fps"] == 30 and len(after["frames"]) == 30, "Walking cycle changed")
        for first, last in zip(before["frames"], after["frames"], strict=True):
            for name, old, new in zip(names, first, last, strict=True):
                if name not in moving:
                    check(old == new, f"Unexpected motion on {name}")
                else:
                    location, rotation = np.asarray(new["translation"]), np.asarray(new["rotation"])
                    check(location.shape == (3,) and np.isfinite(location).all() and rotation.shape == (4,)
                          and abs(np.linalg.norm(rotation) - 1.) < 1e-5, f"Invalid transform on {name}")
                    if name != "root":
                        check(np.allclose(location, old["translation"], atol=2.e-6, rtol=0), f"Joint stretched at {name}")


def read_mesh(folder, manifest):
    # Decode on the *consumer* offsets. The four joints occupy bytes 64 through 79.
    check(manifest["schemaVersion"] == 4 and manifest["vertexStride"] == 96, "Unexpected vertex layout")
    vertices = np.fromfile(folder / manifest["vertices"]["path"], dtype="<f4").reshape(-1, 24)
    indices = np.fromfile(folder / manifest["indices"]["path"], dtype="<u4")
    check(len(vertices) == manifest["vertexCount"] and len(indices) == manifest["indexCount"], "Truncated skin buffers")
    check(0 < len(indices) <= 3 * 320_000 and len(indices) % 3 == 0 and indices.max() < len(vertices), "Bad triangle domain")
    return vertices, indices


def lid_offsets(vertices):
    """V4 uses the eight bytes at offset 56 for four signed displacements in micrometres."""
    delta = vertices[:, 14:16].view("<i2").astype(np.float64) * 1.e-6
    lift = delta[:, 3]
    check(np.max(np.linalg.norm(delta[:, :3], axis=1)) <= .03, "Excessive blink travel")
    check(-.004 <= lift.min() < -.001 and lift.max() == 0, "Invalid lid lift")
    # Rounding both the travel and its squared lift to micrometres costs at most one micrometre.
    check(np.max(abs(lift + delta[:, 1]**2 / (8. * lid_arc.RADIUS))) <= 1.e-6, "Inconsistent blink arc")
    return delta


def check_cornea(shade, source):
    """Each row is a facet of the optical surface, from the open eye to beneath the lids."""
    check(shade.ndim == 2 and shade.shape[1] == 3 and len(shade) > 0
          and np.all((0. <= shade) & (shade <= 1.)), f"Invalid eye occlusion on {source}")
    check(shade.min() < .2 and shade.max() > .7, f"Missing lid shadow or open cornea on {source}")
    # Crossing a single facet should never remove more than half of the diffuse light.
    # At that contrast the edge of the shadow reads as individual triangles.
    change = np.ptp(shade, axis=1).max()
    check(change < .5, f"Faceted lid shadow on {source}: {change:.3f} across one triangle")


def verify_buffers(folder, manifest):
    vertices, indices = read_mesh(folder, manifest)
    check(np.isfinite(vertices[:, :14]).all(), "Non-finite vertex")
    motion = lid_offsets(vertices)
    shade = vertices[:, 3]
    check(0 <= shade.min() <= shade.max() <= 1 and np.std(shade) > .03, "Invalid or missing contact shade")
    for start in (4, 8):
        norm = np.linalg.norm(vertices[:, start:start + 3], axis=1)
        check(np.allclose(norm, 1, atol=2.e-4), "Unnormalised surface frame")
    joints = vertices[:, 16:20].view("<u4")
    weights = vertices[:, 20:]
    check(joints.max() < 60 and weights.min() >= 0 and np.allclose(weights.sum(axis=1), 1, atol=2.e-5), "Invalid skin weights")
    materials = {material["id"]: material for material in manifest["materials"]}
    check(len(materials) == len(manifest["materials"]), "Duplicate material")
    next_index = 0
    hair = set()
    eyes = set()
    medallions = []
    brows = {name + "_0": lane for lane, name in enumerate(expression.BROW_BASES)}
    fibre_groups = {"strand": "hair", "tassel": "ornaments"}
    for part in manifest["parts"]:
        check(part["indexStart"] == next_index and part["indexCount"] > 0 and part["indexCount"] % 3 == 0, f"Bad range {part['id']}")
        check(part["material"] in materials, f"Unknown material {part['material']}")
        corners = indices[next_index:next_index + part["indexCount"]]
        if materials[part["material"]]["name"] == sable.MATERIAL:
            check(part["group"] == "face" and part["id"] in brows, f"Misplaced brow on {part['id']}")
            check_brow(vertices[corners.reshape(-1, 3), 12:14], brows.pop(part["id"]))
        if materials[part["material"]]["name"] == silver.MATERIAL:
            medallions.append((part["id"], part["group"]))
            check_medallion(vertices[corners.reshape(-1, 3), 12:14])
        if materials[part["material"]]["surface"] == "eye":
            check_cornea(shade[corners].reshape(-1, 3), part["id"])
            eyes.add(part["id"])
        if part["id"].startswith(("Tailored robe_", "Tailored shirt_", "Tailored sleeve_", "Tailored band_",
                                  "Tailored bow_", "Tailored ribbon_", "Tailored tails_", "Tailored sheer_")):
            grain.check_winding(vertices[corners.reshape(-1, 3), 12:14], part["id"])
        if not part["id"].startswith(("Qingran complexion_", "Live lashes ")):
            check(not np.any(motion[corners]), f"Stray lid channel in {part['id']}")
        if part["group"] == "hair":
            check(part["id"] not in hair and materials[part["material"]]["surface"] == "hair", f"Invalid hair part {part['id']}")
            hair.add(part["id"])
            triangle = corners.reshape(-1, 3)
            check_hair_faces(vertices[triangle, :3], vertices[triangle, 4:7], f"Metal {part['id']}")
            if materials[part["material"]].get("albedo") == "Forelock.png":
                check_forelocks(vertices[triangle, 12:14])
            if part["id"] == "Coiled hair_0":
                check_coil(vertices[triangle, 12:14])
        coverage = materials[part["material"]].get("coverage")
        if coverage is not None:
            check(coverage in fibre_groups and part["group"] == fibre_groups[coverage], f"Unexpected strand group in {part['id']}")
            check_strand_edges(vertices, corners.reshape(-1, 3), part["id"])
        else:
            check(not np.any(vertices[corners, 7]), f"Strand offsets outside a profiled surface in {part['id']}")
        next_index += part["indexCount"]
    check(next_index == len(indices), "Unassigned triangles")
    check(len(eyes) == 2, "Expected two separate optical surfaces")
    check(not brows, f"Missing brow surfaces: {list(brows)}")
    check(medallions == [("Pendant_1", "ornaments")], "Missing or misplaced medallion")
    stature.verify(vertices[:, 1], indices, manifest["parts"])
    check("HairCards_LOD0_crown_0" in hair, "Missing combed hair in Metal")
    check("Coiled hair_0" in hair, "Missing knot in Metal")
    check("Swept forelocks_0" in hair, "Missing fringe in Metal")
    locks = [part for part in manifest["parts"] if part["id"].startswith("Falling sidelocks_")]
    check([part["id"] for part in locks] == ["Falling sidelocks_0", "Falling sidelocks_1"], "Missing or reordered sidelock layers")
    for part, finish in zip(locks, ("Satin forelocks", "Tapered sidelocks"), strict=True):
        dye = materials[part["material"]]
        check(part["id"] in hair and dye["name"] == finish and dye["albedo"] == "Forelock.png"
              and dye["detail"] == "ForelockDetail.png", f"Wrong hair surface on {part['id']}")
    print(f"Metal geometry verified, {len(vertices):,} vertices and {len(indices) // 3:,} triangles")


def verify_materials(folder, manifest):
    cloth = manifest["travelCloth"]
    surfaces = manifest["materials"]
    profiles = [item for item in surfaces if "coverage" in item]
    hair = [item for item in profiles if item["coverage"] == "strand"]
    threads = [item for item in profiles if item["coverage"] == "tassel"]
    check(len(profiles) == 4 and len(threads) == 2, "Incomplete or unknown fibre profiles")
    check(sorted(item["albedo"] for item in hair) == ["Guard.png", "Lash.png"], "Missing or misplaced strand profiles")
    check({item["name"]: item["albedo"] for item in threads} == {name: data[0] + ".png" for name, data in tassels.THREADS.items()},
          "Wrong silk thread profiles")
    for item in profiles:
        expected = "hair" if item["coverage"] == "strand" else "cloth"
        check(item["surface"] == expected and item["detail"] is None
              and image_size(folder / item["albedo"]) == (64, 64), f"Unexpected strand profile on {item['id']}")
    dyes = {item["id"] for item in surfaces if item["name"].startswith("Silk ")}
    check(len(dyes) == 6 and set(cloth["dyes"]) == dyes, "Incomplete travelling costume")
    for dye in cloth["dyes"].values():
        check(len(dye) == 3 and all(0 <= x <= 1 for x in dye), "Invalid travelling dye")
    response = [(item["name"], item["surface"], item["skinResponse"]) for item in surfaces if "skinResponse" in item]
    check(response == [("Complexion", "skin", "SkinResponse.png")], "Missing or misplaced skin response")
    maps = {material[role] for material in [*surfaces, cloth] for role in ("albedo", "detail", "skinResponse") if material.get(role)}
    named = {item["path"] for item in manifest["textures"]}
    chase, = [item for item in surfaces if item["name"] == silver.MATERIAL]
    check(chase["surface"] == "metal" and chase["metallic"] > .8 and chase["albedo"] == silver.ATLAS + ".png"
          and chase["detail"] == silver.ATLAS + "Detail.png", "Missing chased silver finish")
    strokes, = [item for item in surfaces if item["name"] == sable.MATERIAL]
    check(strokes["surface"] == "hair" and strokes["albedo"] == sable.ATLAS + ".png"
          and strokes["detail"] == sable.ATLAS + "Detail.png", "Missing projected brow hairs")
    check(image_size(folder / strokes["albedo"]) == sable.SIZE, "Wrong brow resolution")
    check(len(named) == len(manifest["textures"]) == 35 and named == maps, "Missing, duplicate or unused maps")
    check(image_size(folder / "SkinResponse.png") == (2048, 2048), "Wrong skin response dimensions")
    for name, pixels in (("Porcelain", 4096), ("Nape", 2048), ("TeaIris", 1024), ("PlainLinen", 1024),
                         ("Coil", 1024), ("Forelock", 2048), (silver.ATLAS, silver.SIZE)):
        check(image_size(folder / (name + ".png")) == (pixels, pixels), f"Unexpected resolution for {name}")
    for material in [*surfaces, cloth]:
        if material["detail"]:
            base = image_size(folder / material["albedo"])
            # The reviewed 4K complexion has a separate 2K pore/roughness bake.
            expected = (2048, 2048) if material["albedo"] == "Porcelain.png" else base
            check(image_size(folder / material["detail"]) == expected, f"Mismatched detail map {material['detail']}")


def verify_native(folder, master):
    from .portrait_library import COLLECTION, files

    data = read_json(folder / "liqingran.native.json")
    check(data["schemaVersion"] == 4 and data["characterId"] == "li_qingran", "Unexpected character package")
    source = data["source"]
    check(source["file"] == master.name and source["sha256"] == sha256(master), "The compiled character belongs to a different sculpt")
    check(source["libraries"] == files(master.parent / COLLECTION), "The packed texture libraries have changed")
    for name in ("LIQINGRAN_BODY_LICENSE.md", "ICT-FaceKit-LICENSE.txt"):
        check(name in source["license"] and (folder / name).read_text(encoding="utf-8").strip(), f"Missing licence {name}")
    for field in ("vertices", "indices", "rig", "swordplay"):
        verify_file(folder, data[field])
    for file in data["textures"]:
        verify_file(folder, file)
    verify_buffers(folder, data)
    verify_materials(folder, data)
    from .stage_face import verify
    verify(data, np.fromfile(folder / data["indices"]["path"], dtype="<u4"))
    return verify_motion(folder, data)


def normal_domain(folder, subject):
    name = subject + "_normals"
    entries = read_json(folder / (name + ".json"))
    path = folder / (name + ".bin")
    check(path.stat().st_size % 12 == 0, f"Truncated triplet in {name}")
    normals = np.fromfile(path, dtype="<f4").reshape(-1, 3)
    if subject == "expression":
        expected = {name.replace(" ", "_"): {"Basis", *channels} for name, channels in expression.CHANNELS.items()}
        actual = {name: set(record["offsets"]) for name, record in entries.items()}
        check(actual == expected, "Incomplete portrait normal channels")
    else:
        check(subject == "forest" and len(entries) == 5, "Missing coat normals")
    check(len(normals) and np.allclose(np.linalg.norm(normals, axis=1), 1, atol=.002),
          f"Invalid morph normals {name}")
    offset = 0
    for mesh, section in entries.items():
        check(section["points"] > 0 and "Basis" in section["offsets"], f"No rest surface for {mesh}")
        for shape, start in section["offsets"].items():
            check(start == offset, f"Gap or overlap at {mesh}/{shape}")
            offset += section["points"] * 12
    check(offset == path.stat().st_size, f"Bad packed normals length for {name}")
    return entries, normals
