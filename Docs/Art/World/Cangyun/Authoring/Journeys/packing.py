"""Combine measured atlas geometry with the editable foreground, in Metal axes."""

import json
import zlib
from dataclasses import dataclass
from pathlib import Path

import bpy
import numpy as np
from blender_occlusion import occlusion
from occlusion_probes import RAY_OFFSET, cells
from geometry import OVERLAY
from export_pingxi import digest, evaluated_parts, street_vertices
from mathutils.bvhtree import BVHTree
from pxr import Usd, UsdGeom
from walk_surfaces import oct_encode

from book import ATLAS, BASIS, WALK, route_file
from surfaces import PALETTE, SCANS
from movement import rig, controller
from swatches import DRIFTING, draw_ranges, palette, verify_drift, verify_fitted_cloth
from drape_checks import DRAPES
from filaments import pack_strips, quantize_strips, share_normals, strand_scale
from garment import fold_corners, is_drape, packet
from woodland import branches, split_crown


@dataclass
class Section:
    material: dict
    points: np.ndarray  # xyz, occlusion, uv, unit normals, pigment + weight
    indices: np.ndarray
    anchor: str | None = None
    track: int | None = None
    targets: np.ndarray | None = None


WATER = {
    "Creek___reflective_green_water",
    "StillBasinWater",
    "Deep_jade_pond_with_soft_ripples",
    "Blue_hour_water_with_broken_lantern_reflections",
    "Still_rainwater_in_shallow_dips",
    "Dark_water_between_the_split_ice",
}


def finish(name):
    if name in WATER:
        return "water"
    if "suspended_waterfall" in name or "caught_in_flight" in name:
        return "stillFall"
    if name.endswith("_snow") or name == "Undulating_snow_on_steps_and_rock_cuts":
        return "snow"
    if any(k in name for k in ("_leaf", "_needles", "Willow_", "Maple_", "Sedge_", "_scrub", "grasses")):
        return "foliage"
    if "lantern" in name or name in {"Amber_window_paper", "Pavilion___amber_paper"}:
        return "lantern"
    return "matter"


def atlas_material(mesh, group):
    name = mesh.GetPrim().GetName()
    surface = group.GetChild("Surface")
    color = list(surface.GetAttribute("inputs:diffuseColor").Get())
    emission = list(surface.GetAttribute("inputs:emissiveColor").Get())
    data = dict(
        name=name,
        roughness=float(surface.GetAttribute("inputs:roughness").Get()),
        journeySurface=finish(name),
        emission=emission,
    )
    for label, key in (("Grain", "texture"), ("Relief", "surfaceMap"), ("TransmittedLight", "texture")):
        item = group.GetChild(label)
        if not item:
            continue
        image = Path(item.GetAttribute("inputs:file").Get().path)
        if image.parent != Path("Surfaces") or not (ATLAS / image).is_file():
            raise ValueError(f"Missing surface for {name}: {image}")
        data[key] = image.name
        data["atlasTile"] = True
        color = [1.0, 1.0, 1.0]
        if label == "TransmittedLight":
            data["emission"] = [0.91, 0.086, 0.011]
    data["color"] = color + [1.0]
    return data


WOODWORK = {
    "WeatheredTimber": ("wood", (1.32, 1.107, 0.913)),
    "WeatheredTimberLight": ("wood", (1.491, 1.18, 0.94)),
    "WetRoofTimber": ("wood", (0.618, 0.539, 0.481)),
    "DryTimberInterior": ("wood", (1.48, 1.203, 0.859)),
    "StrawMat": ("fabric", (1.18, 0.867, 0.482)),
    "WornFlaxCloth": ("fabric", (0.75, 0.74, 0.54)),
}


def grain(name, material, xyz, normal, faces):
    scan, tint = WOODWORK[name]
    color, relief, length = SCANS[scan]
    material.update(texture=color, surfaceMap=relief, color=[*tint, 1.0])
    triangles = faces.reshape(-1, 3)
    a, b, c = (xyz[ix] for ix in triangles.T)
    axes = np.argmax(abs(np.cross(b - a, c - a)), axis=1)
    unique, index = np.unique(faces.astype("u8") * 3 + np.repeat(axes, 3).astype("u8"), return_inverse=True)
    ids, axes = unique // 3, unique % 3
    points = xyz[ids]
    block = np.zeros((len(points), 13), dtype="f")
    block[:, :3], block[:, 6:9] = points, normal[ids]
    block[:, 4] = np.where(axes == 0, points[:, 2], points[:, 0]) / length
    block[:, 5] = np.where(axes == 1, points[:, 2], -points[:, 1]) / length
    return Section(material, block, index.astype("<u4").reshape(-1, 3))


def original_sections(key):
    stage = Usd.Stage.Open(str(ATLAS / (key + ".usdc")))
    if not stage:
        raise ValueError(key)
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        model = UsdGeom.Mesh(prim)
        material = atlas_material(model, stage.GetPrimAtPath("/Surfaces/" + prim.GetName()))
        xyz = np.asarray(model.GetPointsAttr().Get())
        normal = np.asarray(model.GetNormalsAttr().Get())
        faces = np.asarray(model.GetFaceVertexIndicesAttr().Get())
        if xyz.shape != normal.shape or not np.all(np.asarray(model.GetFaceVertexCountsAttr().Get()) == 3):
            raise ValueError(f"Unexpected triangle layout on {prim.GetName()}")
        if prim.GetName() in WOODWORK:
            yield grain(prim.GetName(), material, xyz, normal, faces)
            continue
        coord = UsdGeom.PrimvarsAPI(model).GetPrimvar("st")
        if material.get("texture"):
            # A vertex can cross a UV seam. Split there only, retaining indexed normals.
            if not coord or coord.GetInterpolation() != "faceVarying" or not coord.IsIndexed():
                raise ValueError(f"Missing seam chart on {prim.GetName()}")
            chart = np.asarray(coord.GetIndices())
            pairs = faces.astype(np.uint64) << 32 | chart.astype(np.uint64)
            _, first, indices = np.unique(pairs, return_index=True, return_inverse=True)
            use = faces[first]
            uv = np.asarray(coord.Get())[chart[first]]
        else:
            use = np.arange(len(xyz))
            indices = faces
            uv = None
        block = np.zeros((len(use), 13), dtype="f")
        block[:, :3] = xyz[use]
        block[:, 6:9] = normal[use]
        if uv is not None:
            block[:, 4] = uv[:, 0]
            block[:, 5] = 1.0 - uv[:, 1]
        tints = model.GetDisplayColorPrimvar()
        if tints.HasValue():
            block[:, 9:12] = np.clip(np.asarray(tints.Get())[use], 0.0, 1.0)
            block[:, 12] = 0.27 if material.get("texture") else 1.0
        triangles = np.asarray(indices, dtype="<u4").reshape(-1, 3)
        triangles, sprigs = split_crown(key, prim.GetName(), block[:, :3], triangles)
        if sprigs:
            yield Section(*sprigs)
            selected, remap = np.unique(triangles, return_inverse=True)
            block, triangles = block[selected], remap.astype("<u4").reshape(-1, 3)
        yield Section(material, block, triangles)


def attachments(scene, tracks):
    # Geometry is read back from the saved project so edits to mesh positions,
    # normals, UVs and object transforms survive without rerunning generation.
    parts = {}
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        matrix = np.asarray(obj.matrix_world)
        linear = BASIS @ matrix[:3, :3] @ BASIS.T
        shift = BASIS @ matrix[:3, 3]
        if np.linalg.det(linear) < 0.000001:
            raise ValueError(f"Collapsed or mirrored attachment {obj.name}")
        bone = controller(obj)
        track = tracks[bone] if bone else -1
        if bone and "anchor" in obj:
            raise ValueError(f"Ambiguous motion on {obj.name}")
        anchor = "sequence" if bone else obj.get("anchor", "")
        for key, block in evaluated_parts(obj, lambda mat: mat.name, overlay=OVERLAY):
            if bone and scene["district"] in DRAPES:
                verify_fitted_cloth(f"{bone}/{key}", PALETTE[key].finish)
            if PALETTE[key].finish == "fineHair":
                block[:, 4] *= strand_scale(linear)
                # Keep the exact transformed edges until they can be rounded together.
                block = block.astype(np.float64)
            if PALETTE[key].finish in DRIFTING:
                verify_drift(f"{obj.name}/{key}", block[:, 4:6].reshape(-1, 3, 2))
            if is_drape(obj):
                block = fold_corners(obj, key, block, linear)
            block[:, :3] = block[:, :3] @ linear.T + shift
            block[:, 6:9] = block[:, 6:9] @ np.linalg.inv(linear)
            parts.setdefault((anchor, track, key), []).append(block)
    if not parts:
        raise ValueError("Empty model")
    for (anchor, track, key), blocks in sorted(parts.items()):
        swatch = PALETTE[key]
        data = dict(
            name="Detail_" + key,
            color=[*swatch.pigment, 1.0],
            roughness=swatch.roughness,
            journeySurface=swatch.finish,
            emission=list(swatch.emission),
        )
        if key in ("mapleSprig", "willowSprig"):
            data = branches(key)
        if key in ("limestone", "snowStone", "frostStone") or key.startswith("flagstone"):
            from vista import SWATCH

            album, donor = SWATCH[key]
            stage = Usd.Stage.Open(str(ATLAS / (album + ".usdc")))
            surface = stage.GetPrimAtPath("/Surfaces/" + donor)
            data.update(
                atlasTile=True,
                texture=Path(surface.GetChild("Grain").GetAttribute("inputs:file").Get().path).name,
                surfaceMap=Path(surface.GetChild("Relief").GetAttribute("inputs:file").Get().path).name,
            )
        if swatch.scan:
            if swatch.saturation != 1.0:
                data["saturation"] = swatch.saturation
            color, relief, _ = SCANS[swatch.scan]
            for image in (color, relief):
                if not (WALK / image).is_file():
                    raise ValueError(f"Missing scan {image}")
            data.update(texture=color, surfaceMap=relief)
        corners=np.concatenate(blocks)
        if swatch.finish=="fineHair":
            share_normals(corners)
        vertices, lookup = np.unique(corners, axis=0, return_inverse=True)
        triangles = lookup.astype("<u4").reshape(-1, 3)
        if swatch.finish == "fineHair":
            vertices = quantize_strips(vertices, triangles)
        yield Section(
            data, vertices[:, :13], triangles, anchor or None,
            track if track >= 0 else None,
            vertices[:, 13:] if vertices.shape[1] > 13 else None,
        )


def clean(section):
    xyz = section.points[:, :3]
    a, b, c = (xyz[k] for k in section.indices.T)
    bad = np.linalg.norm(np.cross(b - a, c - a), axis=1) <= 1e-11
    if np.any(bad):
        raise ValueError(f"Degenerate face on {section.material['name']} ({bad.sum()}) at {a[bad][0]}")
    norm = np.linalg.norm(section.points[:, 6:9], axis=1)
    if not len(norm) or not len(section.indices) or not np.isfinite(section.points).all():
        raise ValueError(f"Invalid points on {section.material['name']}")
    broken = np.flatnonzero(norm < 0.000001)
    if len(broken):
        raise ValueError(f"Missing normal on {section.material['name']} at {xyz[broken[0]]}")
    section.points[:, 6:9] /= norm[:, None]


def bake(sections, profile):
    """Multi-metre occlusion around the route. Round samples, never positions."""
    low = np.array([min(profile.left) - 14, min(profile.z) - 3, -max(profile.d) - 12])
    high = np.array([max(profile.right) + 14, max(profile.z) + 14, -min(profile.d) + 12])
    batches, probes, entries = [], [], []
    for section in sections:
        if section.anchor or section.material["journeySurface"] not in {
            "matter",
            "polished",
            "pelt",
            "snow",
            "lantern",
            "foliage",
            "silk",
            "flags",
        }:
            continue
        block = section.points
        xyz = block[:, :3]
        near = np.all((xyz >= low) & (xyz <= high), axis=1)
        if not np.any(near):
            continue
        triangles = section.indices[near[section.indices].any(axis=1)]
        batches.append(xyz[triangles].reshape(-1, 3))
        ids = np.flatnonzero(near)
        probes.append(block[ids][:, [0, 1, 2, 6, 7, 8]])
        entries.append((block, ids))
    if not batches:
        raise ValueError("No foreground to shade")
    surface, ids = np.unique(np.concatenate(batches), axis=0, return_inverse=True)
    tree = BVHTree.FromPolygons(surface.tolist(), ids.reshape(-1, 3).tolist(), all_triangles=True)
    probes = np.concatenate(probes)
    bins = cells(probes)
    _, first, inverse = np.unique(bins, axis=0, return_index=True, return_inverse=True)
    print(f"Shading {len(first):,} of {len(probes):,} nearby samples", flush=True)
    ao = occlusion(tree, probes[first, :3], probes[first, 3:], radius=1.17, offset=RAY_OFFSET, count=16)
    local = ao[inverse.ravel()]
    i = 0
    for block, indices in entries:
        block[indices, 3] = local[i : i + len(indices)]
        i += len(indices)


def lighting(profile, scene):
    site = profile.site
    source = json.loads((ATLAS / (site.source(profile.name) + ".json")).read_text())
    sun = BASIS @ np.array(site.luminary) if site.luminary else np.array(source["sun"])
    if not np.isfinite(sun).all() or not .04 < sun[1] / max(float(np.linalg.norm(sun)), 1e-7) < .999:
        raise ValueError("Unsuitable sun inclination")
    lamps = []
    if not site.sky_from:
        lamps.extend([*light["position"], min(9.0, max(0.1, light["power"] * 0.11))] for light in source["lamps"])
    palette = [site.light.lamps] * len(lamps)
    landmarks = 0
    for obj in scene.objects:
        if not obj.hide_render and obj.type == "LIGHT" and obj.data.type == "POINT":
            slot = landmarks if obj.get("landmark") else len(lamps)
            lamps.insert(slot, [*(BASIS @ np.array(obj.matrix_world.translation)).tolist(), float(obj.data.energy)])
            palette.insert(slot, tuple(obj.data.color))
            if obj.get("landmark"):
                landmarks += 1
    if landmarks > 4:
        raise ValueError(f"At most four landmark lights on {profile.name}")
    if len(lamps) > 192:
        raise ValueError(f"Too many lamps on {profile.name}")
    scheme = site.light
    rig = dict(
        sun=(sun / np.linalg.norm(sun)).tolist(),
        centre=(BASIS @ np.array(site.focus)).tolist(),
        span=site.span,
        light=scheme.key,
        fill=scheme.fill,
        sky=scheme.sky,
        air=scheme.air,
        extinction=scheme.extinction,
        glow=scheme.lamps,
        lamps=lamps,
    )
    if any(not np.allclose(rgb, scheme.lamps, atol=1e-6) for rgb in palette):
        rig["lampColors"] = palette
    if landmarks:
        rig["landmarkCount"] = landmarks
    if "swell" in scene:
        rig["swell"] = float(scene["swell"])
    if "cut_plane" in scene:
        x,y,z,time = scene["cut_plane"]
        rig["breach"] = [x,z,-y,time]
    if "mist_bank" in scene:
        rig["mistBank"] = list(scene["mist_bank"])
    if "mist_ceiling" in scene:
        if "mist_bank" not in scene:
            raise ValueError(f"{profile.name}: a mist ceiling requires a bank")
        rig["mistCeiling"] = list(scene["mist_ceiling"])
    return rig


def pack(profile, source, output, *, quick=False):
    import hashlib
    from vista import write_atlas
    from inspections import inspections
    from replay_camera import takes

    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    name = profile.name
    scene = bpy.context.scene
    if scene.get("route") != digest(route_file(name)):
        raise ValueError(f"Changed ground stations for {name}, refit the model")
    if scene.get("district") != name:
        raise ValueError(f"Wrong Blender project for {name}")
    motion = rig(scene)
    tracks = {v["name"]: i for i, v in enumerate(motion["tracks"])} if motion else {}
    layers = list(attachments(scene, tracks))
    sections = layers if profile.site.sky_from else [*original_sections(name), *layers]
    for section in sections:
        clean(section)
    illumination = lighting(profile, scene)
    materials, slots = palette(s.material for s in sections)
    if not quick:
        bake(sections, profile)
    regions = output / "CangyunAtlas"
    regions.mkdir(parents=True, exist_ok=True)
    write_atlas(profile, source, layers, illumination, regions, motion)
    atlas = regions if profile.site.sky_from else ATLAS
    chunks = []
    indices = []
    count = 0
    for section in sections:
        values = section.points
        if section.material["journeySurface"] == "fineHair":
            if section.anchor != "sequence" or section.track is None:
                raise ValueError("Missing hair joint")
            values = pack_strips(values, section.indices)
        flat = np.column_stack((values[:, :6], oct_encode(values[:, 6:9]), values[:, 9:]))
        vertices = street_vertices(flat)
        chunks.append(vertices)
        indices.append(section.indices.ravel() + count)
        count += len(vertices)
    parts, indices = draw_ranges(sections, slots, indices)
    placements = [{"part": i, "matrix": np.eye(4).ravel().tolist()} for i in range(len(parts))]
    index_count = sum(map(len, indices))
    if count > 4_000_000 or index_count > 12_000_000 or len(materials) > 256:
        raise ValueError(f"Out of bounds {name} {count} {index_count} {len(parts)}")
    print(f"{name}: {len(materials)} materials in {len(parts)} draws, {len(illumination['lamps'])} local lights")
    doc = dict(
        version=3,
        route=name,
        vertexStride=40,
        bufferEncoding="zlib",
        sky=name + ".sky.png",
        lighting=illumination,
        sourceRouteSHA256=digest(route_file(name)),
        sourceBlendSHA256=digest(source),
        sourceAtlasSHA256=digest(atlas / (name + ".usdc")),
        materials=materials,
        parts=parts,
        instances=placements,
        shaded=not quick,
    )
    if len(materials) < len(parts):
        doc["materialBinding"] = "indexed"
    doc.update(packet(scene, sections, tracks))
    if name=="arena_final":
        from silver_mask import fitting

        doc["faceGuard"] = fitting(scene, illumination)
    if motion:
        from native_performance import native_take

        if take := native_take(scene):
            if profile.name == "needle_light":
                from seated_fitting import costume, sewing_fit

                take["costume"] = costume(take, sewing_fit)
            elif profile.name == "crystal_crossing":
                from seated_fitting import costume

                take["costume"] = costume(take)
            motion["heroine"] = take
        doc["motion"] = motion
    if close_views := inspections(scene):
        doc["inspections"] = close_views
    if lenses := takes(scene):
        doc["replays"] = lenses
    directory = output / "CangyunWalk"
    directory.mkdir(parents=True, exist_ok=True)
    for key, items, tail, stamp in (
        ("vertex", chunks, "vertices", "sha256"),
        ("index", indices, "indices", "indexSHA256"),
    ):
        array = np.concatenate(items)
        payload = memoryview(array).cast("B")
        dest = directory / f"{name}.{tail}"
        packed = zlib.compress(payload, level=6)
        if len(packed) >= 100 * 1024**2 or zlib.decompress(packed) != payload:
            raise ValueError(f"Invalid compressed asset {dest}")
        dest.write_bytes(packed)
        doc.update(
            {
                key + "Count": len(array),
                key + "File": dest.name,
                stamp: digest(dest),
                key + "ContentSHA256": hashlib.sha256(payload).hexdigest(),
            }
        )
    (directory / f"{name}.runtime.json").write_text(json.dumps(doc, indent=2, allow_nan=False) + "\n")
    print(f"Packed {name}: {count:,} vertices, {index_count // 3:,} faces", flush=True)
