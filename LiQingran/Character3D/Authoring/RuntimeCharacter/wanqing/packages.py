"""Validate the native actor and the exported USD scenes without a running Blender."""

import zipfile
from pathlib import Path

import numpy as np
from pxr import Sdf, Usd, UsdGeom, UsdSkel

from . import ravel, sable, silver
from .actor_layers import ACTORS, validate_layers
from .uv_check import runtime_charts
from .validation import (
    check,
    check_hair_faces,
    image_size,
    normal_domain,
    verify_native,
)
from .weather import CHILLED

WEATHER_MAPS = ("RainDust.png", "RainFilm.png", "RainFilmNormal.png")

TABLE_MAPS = {
    "Celadon": 1024, "Drawnlinen": 1024, "Leafblade": 512,
    "Glazedamber": 512, "Roastchestnut": 512, "Braisedskin": 512, "Fishskin": 512,
    "Duckglaze": 512, "Roastglaze": 512, "Fishbroth": 512,
    "Pearlrice": 512, "Fin": 256, "Aromatics": 256,
}


def section(normals, entry, key):
    offset = entry["offsets"][key] // 12
    return normals[offset:offset + entry["points"]]


def check_roughness(stage, path):
    """Follow the actual shader connection. USD normal decoding would remap a packed scalar too."""
    from .loom import FABRICS

    wanted = {"Complexion": "Porcelain", "Complexion_body": "Nape", "Combed_black_hair": "InkStrands",
              "Satin_forelocks": "Forelock", "Tapered_sidelocks": "Forelock"}
    wanted[sable.MATERIAL.replace(" ", "_")] = sable.ATLAS
    wanted.update(QingranHand_skin="QingranHandPalm", QingranHand_nail="QingranHandNail")
    wanted.update(Enamel="Enamel", Gums_and_tongue="Gumsandtongue")
    if path.stem == "Qingran":
        wanted.update(Washed_hemp="RainHemp", Faded_hemp="RainLining", Pieced_hemp="RainPatch")
        wanted[ravel.WRIST.replace(" ", "_")] = "QingranHandPalm"
        wanted[ravel.KNEE.replace(" ", "_")] = ravel.KNEE.replace(" ", "")
    else:
        wanted.update({"Silk_" + name: name for name in FABRICS})
        wanted["Coiled_hair"] = "Coil"
        wanted[silver.MATERIAL.replace(" ", "_")] = silver.ATLAS
        wanted.update(Smoked_bamboo="Smokedbamboo", Dark_ferrule="Darkferrule", Thread_winding="Threadwinding",
                      River_gauze="Rivergauze", Silk_brocade="Silkbrocade")
    seen = set()
    for node in stage.Traverse():
        roughness = node.GetAttribute("inputs:roughness")
        if not roughness or not roughness.GetConnections():
            continue
        surface = node.GetParent().GetName()
        check(surface not in seen and surface in wanted, f"Unexpected roughness source {surface}")
        connected, = roughness.GetConnections()
        sample = stage.GetPrimAtPath(connected.GetPrimPath())
        check(connected.name == "outputs:r" and sample.GetAttribute("info:id").Get() == "UsdUVTexture",
              f"Missing scalar texture for {surface}")
        file = sample.GetAttribute("inputs:file").Get()
        expected = Path("textures", wanted[surface] + "Roughness.png")
        check(file and Path(file.path) == expected and sample.GetAttribute("inputs:sourceColorSpace").Get() == "raw",
              f"Wrong roughness atlas or colour space on {surface}")
        for channel, unit in (("scale", 1), ("bias", 0)):
            value = sample.GetAttribute("inputs:" + channel).Get()
            check(value is None or value[0] == unit, f"Unexpected roughness {channel} on {surface}")
        seen.add(surface)
    check(seen == set(wanted), f"Missing roughness on {set(wanted) - seen} in {path.name}")


def check_combed_normals(stage, path):
    mesh, = (UsdGeom.Mesh(p) for p in stage.Traverse() if p.IsA(UsdGeom.Mesh) and p.GetName() == "HairCards_LOD0_crown")
    check(mesh.GetNormalsInterpolation() == UsdGeom.Tokens.faceVarying and
          np.all(np.asarray(mesh.GetFaceVertexCountsAttr().Get()) == 3), "Changed crown normal or face domain")
    indices = np.asarray(mesh.GetFaceVertexIndicesAttr().Get())
    xyz = np.asarray(mesh.GetPointsAttr().Get())
    n = np.asarray(mesh.GetNormalsAttr().Get())
    check(len(indices) == len(n) and len(indices) and indices.min() >= 0 and indices.max() < len(xyz), "Invalid USD crown topology")
    check_hair_faces(xyz[indices].reshape(-1, 3, 3), n.reshape(-1, 3, 3), path.name)


def check_wash_set(stage):
    """The two seats are world marks. Moving either under a prop would change the actor frame."""
    root = stage.GetDefaultPrim()
    marks = ["WashMark", "RefugeMark"]
    marks.extend(camera + part for camera in ("Wolves", "Rinse", "Shelter")
                 for part in ("Eye", "Aim", "TravelMin", "TravelMax"))
    for name in marks:
        mark = root.GetChild(name)
        check(mark and mark.IsActive() and mark.IsA(UsdGeom.Xform), f"Missing stage mark {name}")
    for path in ("Mended/WashEave/EaveLantern", "Mended/WashEave/RainLip", "Mended/DoorLatch",
                 "Mended/DoorPivot/Door", "Mended/DoorPivot/DoorSeal", "Mended/Footfall_L", "Mended/Footfall_R",
                 "Mended/WashBasin/Waterline", "Mended/WashBasin/Washed_platter", "Rain_ferns"):
        prop = stage.GetPrimAtPath(root.GetPath().AppendPath(path))
        check(prop and prop.IsActive() and prop.IsA(UsdGeom.Xform), f"Missing prop {path}")
        if not path.endswith("/RainLip"):
            check(any(p.IsA(UsdGeom.Mesh) for p in Usd.PrimRange(prop)), f"Empty prop {path}")


def check_weighted_joints(stage, name, expected):
    """Check the actual influences, not just the existence of an armature."""
    path = stage.GetDefaultPrim().GetPath().AppendPath(f"LiQingran_Rig/{name}/{name}")
    prim = stage.GetPrimAtPath(path)
    check(prim and prim.IsActive() and prim.IsA(UsdGeom.Mesh) and prim.HasAPI(UsdSkel.BindingAPI),
          f"Missing bound mesh {name}")
    binding = UsdSkel.BindingAPI(prim)
    rig = binding.GetInheritedSkeleton()
    weights, indices = binding.GetJointWeightsPrimvar(), binding.GetJointIndicesPrimvar()
    check(rig and weights.HasValue() and indices.HasValue(), f"Missing armature or weights on {name}")
    joints = binding.GetJointsAttr().Get()
    if joints is None:
        joints = rig.GetJointsAttr().Get()
    w, i = np.asarray(weights.ComputeFlattened()), np.asarray(indices.ComputeFlattened())
    count = len(UsdGeom.Mesh(prim).GetPointsAttr().Get())
    width = weights.GetElementSize()
    check(joints and count and width > 0 and width == indices.GetElementSize() and w.shape == i.shape == (width * count,)
          and i.min() >= 0 and i.max() < len(joints) and np.all(w >= 0)
          and np.allclose(w.reshape(count, width).sum(axis=1), 1, rtol=0, atol=1.e-5), f"Invalid weights on {name}")
    active = {joints[int(k)] for k in np.unique(i[w > 0])}
    check(active == expected, f"Incorrect moving joints on {name}: {sorted(active)}")


def check_wash_arms(stage):
    """Follow the wash pose into the throw and the run through the door."""
    for side in "LR":
        shoulder = "root/Reach_" + side
        elbow = shoulder + "/Brace_" + side
        hand = "Rinse_hand_" + side
        wrist = elbow + "/Wrist_" + side
        fingers = wrist + "/Knuckles_" + side
        thumb = wrist + "/Thumb_" + side
        check_weighted_joints(stage, hand, {elbow, wrist, fingers, thumb})
        for index in range(5):
            check_weighted_joints(stage, f"{hand}_nail_{index}", {thumb if index == 0 else fingers})
        drape = elbow + "/Drape_" + side
        check_weighted_joints(stage, "Rinse_turned_cuff_" + side, {elbow})
        check_weighted_joints(stage, "Rinse_mended_sleeve_" + side, {elbow, drape})
        check_weighted_joints(stage, "Rinse_hanging_sleeve_" + side, {"root/spine/chest", shoulder, elbow, drape})
        thigh = "root/thigh_" + side
        calf = thigh + "/calf_" + side
        foot = calf + "/foot_" + side
        check_weighted_joints(stage, "Flight_shoe_" + side, {calf, foot})
        check_weighted_joints(stage, "Flight_stocking_" + side, {thigh, calf})
        check_weighted_joints(stage, "Flight_shoe_" + side + "_backstitch", {foot})
    check_weighted_joints(stage, "Kneeling_folds", {"root", "root/Kneel_lap", "root/Kneel_hem",
                                                    "root/Kneel_hem/Kneel_tuck",
                                                    "root/Kneel_hem/Fan_L", "root/Kneel_hem/Fan_R"})
    check_weighted_joints(stage, "Flight_overskirt", {"root", *(f"root/skirt_{i}" for i in range(4))})


def check_package(path, domain, *, actor_maps=None):
    """Resolve each actual USD texture and cross-check mesh point IDs with the binary normal streams."""
    entries, normals = domain
    if actor_maps is not None:
        check(path.stem in ACTORS and path.suffix == ".usdc", f"Unexpected actor stage {path.name}")
        paths = actor_maps
    else:
        check(path.stem not in ACTORS and path.suffix == ".usdz", f"Expected an archive for {path.name}")
        with zipfile.ZipFile(path) as archive:
            paths = set(archive.namelist())
            check(len(paths) == len(archive.infolist()) and archive.testzip() is None, f"Broken USDZ {path.name}")
            check(all(not Path(name).is_absolute() and ".." not in Path(name).parts for name in paths), f"External path in {path.name}")
    stage = Usd.Stage.Open(str(path))
    check(stage and stage.GetDefaultPrim(), f"Missing scene root in {path.name}")
    runtime_charts(stage)
    seen, textures = set(), set()
    for prim in stage.Traverse():
        if prim.GetTypeName() == "Shader":
            for attribute in prim.GetAttributes():
                if attribute.GetTypeName() != Sdf.ValueTypeNames.Asset:
                    continue
                asset = attribute.Get()
                name = str(Path(asset.path))
                check(asset.resolvedPath and name in paths, f"Unresolved texture {name} in {path.name}")
                if actor_maps is not None:
                    check(Path(asset.resolvedPath).resolve() == (path.parent / name).resolve(),
                          f"Unexpected resolution of {name} in {path.name}")
                textures.add(name)
        if not prim.IsA(UsdGeom.Mesh):
            continue
        if path.stem == "Rental":
            # SceneKit uses this same mesh for desk picking and occlusion.
            sizes = np.asarray(UsdGeom.Mesh(prim).GetFaceVertexCountsAttr().Get())
            check(sizes.size > 0 and np.all(sizes == 3), f"Untessellated desk surface {prim.GetPath()}")
        targets = UsdSkel.BindingAPI(prim).GetBlendShapeTargetsRel().GetTargets()
        if not targets:
            continue
        name = prim.GetName()
        check(name in entries and name not in seen, f"Unexpected morph {name} in {path.name}")
        seen.add(name)
        mesh = UsdGeom.Mesh(prim)
        entry = entries[name]
        count = entry["points"]
        check(count == len(mesh.GetPointsAttr().Get()), f"{name} lost its point correspondence")
        check(set(entry["offsets"]) == {"Basis", *(shape.name for shape in targets)}, f"{name} changed shape keys")

        base = section(normals, entry, "Basis")
        check(np.array_equal(base, np.asarray(mesh.GetNormalsAttr().Get())), f"{name} base normals differ")
        for target in targets:
            shape = UsdSkel.BlendShape(stage.GetPrimAtPath(target))
            raw = shape.GetPointIndicesAttr().Get()
            indices = np.arange(count) if raw is None else np.asarray(raw)
            expected = (section(normals, entry, target.name) - base)[indices]
            check(np.array_equal(expected, np.asarray(shape.GetNormalOffsetsAttr().Get())), f"{name}/{target.name} normal offsets differ")
    check(seen == set(entries) and textures, f"Incomplete mesh or texture domains in {path.name}")
    portrait = path.stem in ACTORS
    if portrait:
        check(textures == actor_maps, f"Unused or missing texture in {path.name}: {textures ^ actor_maps}")
    if path.stem in ("Rental", "Landing") or portrait:
        prefix = "QingranHand" if portrait else "ChenHand"
        fields = ("Nail", "NailNormal", "NailRoughness", "Creases", "Palm", "PalmRoughness")
        hand = {f"textures/{prefix}{kind}.png" for kind in fields}
        check(hand.issubset(textures), f"Lost hand texture in {path.name}: {hand - textures}")
    rooms = {
        "Hut": ("Wintercoat", "Wetalder", "Indigoedging", *TABLE_MAPS),
        "FluteBank": ("Siltgreenwater", "Riverstone0", "Reedbeds", "Willowfronds", "Siltandmoss"),
        "Qingran": (ravel.KNEE.replace(" ", ""),),
        "QingranFlute": ("Smokedbamboo", "Darkferrule", "Threadwinding", "Rivergauze", "Silkbrocade"),
        "Rental": ("Oiledcedar", "Oldivory", "Chencuff"),
        "Landing": ("Flagsilk", "Wetterrazzo", "Crinkledkraft", "Hallpaint", "Chencuff"),
    }
    if path.stem in rooms:
        maps = {f"textures/{material}{component}.png" for material in rooms[path.stem] for component in ("Albedo", "Normal", "Roughness")}
        check(maps <= textures, f"Missing surface maps in {path.name}: {maps - textures}")
    if path.stem == "QingranFlute":
        from .loom import RIVER_SILK

        for name in RIVER_SILK:
            check(f"textures/Bank{name}.png" in textures and f"textures/{name}.png" not in textures,
                  f"Incorrect river dye for {name}")
    if path.stem == "WoodStore":
        store = stage.GetDefaultPrim().GetChild("WoodStore")
        check(store and store.IsActive(), "Missing wood store")
        wall = store.GetChild("SouthBoards")
        check(wall and wall.IsActive(), "Missing timber partition at the end of the aisle")
        boards = [m for m in Usd.PrimRange(wall) if m.IsA(UsdGeom.Mesh) and m.GetName() == "Partition_Cedar_slats"]
        check(len(boards) == 1, "Missing south wall cedar")
        panel = np.asarray(UsdGeom.Mesh(boards[0]).GetPointsAttr().Get())
        check(panel[:, 0].min() < -2.04 and panel[:, 0].max() > 2.04
              and panel[:, 1].max() < -2. and np.ptp(panel[:, 2]) > 2.6, "Open seam in south return")
        finishes = ("rough_wood_diff_2k", "chinese_cedar_bark_diff_2k", "rock_01_diff_2k")
        check(all(f"textures/{name}.jpg" in textures for name in finishes), "Missing timber, bark or stone")
        pieces = {prim.GetName(): UsdGeom.Mesh(prim) for prim in Usd.PrimRange(store) if prim.IsA(UsdGeom.Mesh)}
        check(sum(key.startswith("Drip_board") for key in pieces) == 7, "Incomplete drip course")
        for name in ("Rocky_banks", "Ridge_Rain_cedar", "Ridge_Drooping_cedar_sprays"):
            mesh = pieces.get(name)
            check(mesh, f"Missing hillside layer {name}")
            points = np.asarray(mesh.GetPointsAttr().Get())
            check(np.min(points[:, 0]) < -7 and np.max(points[:, 0]) > 12,
                  f"Both sides of the clearing must have cover in {name}")
            check(np.min(points[:, 1]) < -4, f"Missing ground or trees behind the shed in {name}")
        for finish in ("Heartwood", "Sapwood", "Earlywood", "Rain_bark"):
            mesh = pieces.get("Stack_" + finish)
            check(mesh and len(mesh.GetPointsAttr().Get()) >= 35 * 13, f"Missing log surface {finish}")
    if path.stem == "Hut":
        check_wash_set(stage)
        check("textures/GarnetirisAlbedo.png" in textures and len(seen) == 5, "Missing eyes or breathing coat")
    if path.stem == "Qingran":
        from wanqing_hemp import CUTS

        check_wash_arms(stage)

        layers = {f"textures/{name}{layer}.png" for name in CUTS for layer in ("", "Normal", "Roughness")}
        check(layers <= textures, f"Missing worn fabrics in {path.name}: {layers - textures}")
        check("textures/" + ravel.WRIST_DYE in textures, "Missing colour on the injured wrist")
    if portrait:
        check_combed_normals(stage, path)
        check_roughness(stage, path)
        dry = "textures/Porcelain.png"
        cold = "textures/" + CHILLED
        check(textures & {dry, cold} == {cold if path.stem == "Qingran" else dry},
              f"Wrong complexion for {path.name}")
        check({"textures/Forelock.png", "textures/ForelockNormal.png"} <= textures, "Missing combed fringe maps")
    print(f"{path.name} checked, {len(seen)} morph meshes and {len(textures)} resolved textures")


def verify_runtime(native, master, rain):
    """Return the verified rig for the additional pose checks in Blender."""
    data = verify_native(native, master)
    face = normal_domain(rain, "expression")
    for actor, maps in validate_layers(rain).items():
        check(not (rain / (actor + ".usdz")).exists(), f"Stale actor package {actor}")
        check_package(rain / (actor + ".usdc"), face, actor_maps=maps)
    check_package(rain / "Hut.usdz", normal_domain(rain, "forest"))
    for filename in ("FluteBank.usdz", "Rental.usdz", "Landing.usdz", "WoodStore.usdz"):
        check_package(rain / filename, ({}, np.empty((0, 3))))
    for layer in WEATHER_MAPS:
        check(image_size(rain / layer) == (2048, 2048), f"Invalid weather layer {layer}")
    return data
