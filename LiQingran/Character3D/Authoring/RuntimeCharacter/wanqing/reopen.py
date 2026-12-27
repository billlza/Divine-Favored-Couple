"""Reopen compiled stage files with scripts disabled. Run through verify_wanqing.py."""

from pathlib import Path

import bpy
import numpy as np
from blender_packing import verify_textures
from build_wanqing import RESOURCES, WORKSHOP
from mathutils import Vector
from pxr import Usd, UsdGeom

from . import expression, rain_locks, ravel, sable
from .actor_layers import material_folder
from .portrait_library import dependencies as surface_links, inspect_links
from .packages import TABLE_MAPS, WEATHER_MAPS, verify_runtime
from .stature import METRES_PER_UNIT
from .uv_check import source_charts
from .validation import check, image_size, read_json
from .weather import CHILLED


def check_reach(stage):
    from wanqing_reach import LAST, pose

    check(stage.GetStartTimeCode() == 1 and stage.GetEndTimeCode() == LAST and stage.GetTimeCodesPerSecond() == 24,
          "Incorrect delivery timeline")
    node = stage.GetPrimAtPath("/Stage/Opened/Reaching")
    check(node and node.IsA(UsdGeom.Xform), "Missing hand transform in delivery")
    track = UsdGeom.Xformable(node)
    check(track.TransformMightBeTimeVarying(), "Missing reaching animation")
    # USD can coalesce the repeated poses at each rest. Check the resolved value at every frame.
    for frame in range(1, LAST + 1):
        position, turn = pose(frame)
        expected = turn.to_matrix().to_4x4()
        expected.translation = position
        actual = np.asarray(track.GetLocalTransformation(Usd.TimeCode(frame))).T
        check(np.max(np.abs(actual - np.asarray(expected))) < 2.e-6, f"Incorrect reaching transform on frame {frame}")


def reopen(path, *, camera, fps, end, dependencies=()):
    check(bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False) == {"FINISHED"}, f"Failed to open {path.name}")
    stage = bpy.context.scene
    if path.stem.startswith("Qingran_"):
        units = stage.unit_settings
        check(units.system == "METRIC" and abs(units.scale_length - METRES_PER_UNIT) < 1.e-6,
              f"Incorrect standing height scale in {path.name}")
    libraries = {item.filepath for item in bpy.data.libraries}
    check(libraries == set(dependencies) | surface_links(path.stem), f"Incorrect links in {path.name}: {libraries}")
    for library in bpy.data.libraries:
        check(Path(bpy.path.abspath(library.filepath)).is_file() and not library.is_missing, f"Missing {library.filepath}")
    images = [item for item in bpy.data.images if item.source == "FILE" and item.users]
    check(images, f"No image data in {path.name}")
    for image in images:
        check(image.packed_file and not image.is_missing and min(image.size) > 0, f"Unreadable {image.name} in {path.name}")
    verify_textures(path.stem)
    inspect_links(path.stem)
    source_charts(stage)
    check(stage.camera and stage.camera.name == camera and stage.cycles.transparent_max_bounces >= 64, f"Bad review setup in {path.name}")
    check(stage.frame_current == stage.frame_start == 1 and stage.frame_end == end and stage.render.fps == fps,
          f"Wrong review timeline in {path.name}")
    print(f"{path.name} reopened with {len(images)} packed images")
    return stage


def packed_image(archive, name, dimensions):
    image = bpy.data.images[name]
    check(tuple(image.size) == dimensions, f"Unexpected size of {name} in Blender: {tuple(image.size)}")
    member = archive / name
    size = image_size(member)
    check(size == dimensions, f"{name} in {member.name} is {size}, expected {dimensions}")
    check(image.packed_file.data == member.read_bytes(), f"Packed {name} differs from {member.name}")


def portrait_maps(package, albedo):
    """Preserve native colour resolution independently of the two-channel relief and fibre maps."""
    with material_folder(package) as archive:
        packed_image(archive, albedo, (4096, 4096))
        packed_image(archive, "TeaIris.png", (1024, 1024))
        if package.stem == "Qingran":
            from hand_surface import SIZE

            packed_image(archive, ravel.WRIST_DYE, (SIZE, SIZE))
        for suffix in ("", "Normal", "Roughness"):
            packed_image(archive, sable.ATLAS + suffix + ".png", sable.SIZE)
        for name in ("PorcelainNormal", "PorcelainRoughness", "Nape", "NapeNormal", "NapeRoughness",
                     "Forelock", "ForelockNormal", "ForelockRoughness"):
            packed_image(archive, name + ".png", (2048, 2048))


def packed_surfaces(package, sizes, *, colour="Albedo"):
    """Compare the actual packed images, including the data maps that have no colour transform."""
    with material_folder(package) as archive:
        for stem, size in sizes.items():
            for suffix in (colour, "Normal", "Roughness"):
                packed_image(archive, stem + suffix + ".png", (size, size))


def first_expression(stage, *, playing=False):
    """All channels at one used to leave the neutral subject blinking and speaking at the same time."""
    seen = set()
    for obj in stage.objects:
        if obj.type != "MESH" or not obj.data.shape_keys:
            continue
        keys = obj.data.shape_keys.key_blocks
        check(obj.name in expression.CHANNELS and set(keys.keys()) == {"Basis", *expression.CHANNELS[obj.name]},
              f"Unexpected expression keys on {obj.name}")
        seen.add(obj.name)
        for key in keys:
            expected = {"Blink": .11, "LidArc": .3916, "Embouchure": 1.}.get(key.name, 0.) if playing else 0.
            check(abs(key.value - expected) < 1.e-5, f"Incorrect initial {obj.name}/{key.name} weight {key.value}")
    check(seen == set(expression.CHANNELS), "Missing facial controls")


def clips(stage, data):
    from character_rig import CONVERSION

    from wanqing import contacts, hands
    from wanqing.binding import transform

    rig, = (node for node in stage.objects if node.type == "ARMATURE")
    check([bone.name for bone in rig.pose.bones] == [row["name"] for row in data["bones"]], "Joint order mismatch")
    check({clip["name"] for clip in data["clips"]} == {"idle", "walking"}, "Unexpected clip list")
    # The relaxed grip is fitted at bind time. If the source starts posing
    # individual finger joints we need to re-evaluate that correction first.
    idle, = (clip for clip in data["clips"] if clip["name"] == "idle")
    fixed = {bone["name"]: np.asarray(transform(sample)) for bone, sample in zip(data["bones"], idle["frames"][0], strict=True)
             if bone["name"].split("_")[0] in hands.CURL}
    check(len(fixed) == 30, "Incomplete finger hierarchy")
    for clip in data["clips"]:
        rig.animation_data.action = bpy.data.actions["Qingran " + clip["name"]]
        check(len(clip["frames"]) == (120 if clip["name"] == "idle" else 30), "Incorrect motion duration")
        for frame, samples in enumerate(clip["frames"], start=1):
            stage.frame_set(frame)
            contacts.travelling(stage, bpy.context.evaluated_depsgraph_get())
            for pose, sample in zip(rig.pose.bones, samples, strict=True):
                local = pose.parent.matrix.inverted() @ pose.matrix if pose.parent else pose.matrix
                actual = CONVERSION @ local @ CONVERSION.inverted()
                if pose.name in fixed:
                    check(np.allclose(actual, fixed[pose.name], atol=1.e-6, rtol=0), f"Finger motion on {pose.name} at {frame}")
                error = np.max(np.abs(np.asarray(actual) - np.asarray(transform(sample))))
                check(error <= .00001, f"{pose.name} differs from {clip['name']} at {frame}, deviation {error}")
        print(f"Verified {clip['name']} against all {len(clip['frames'])} game frames")


def reply(stage):
    """Verify the evaluated, bevelled gold strokes. They must be hidden during her question."""
    import bmesh

    from wanqing.contacts import skin

    group = bpy.data.collections["Consent after the question"]
    check(group.hide_render and group.hide_viewport, "The reply was given before the question")
    mark = stage.objects["MealConsent"]
    steam = stage.objects["RiceSteam"]
    names = {f"KeStroke{i}" for i in range(5)} | {"KeMotes"}
    check({child.name for child in mark.children} == names and mark.parent == stage.objects["HotMeal"], "Detached golden reply")
    check(steam.parent == stage.objects["Rice bowl"] and .09 < steam.location.z < .1, "Steam must rise from the rice")
    group.hide_viewport = False
    try:
        graph = bpy.context.evaluated_depsgraph_get()
        for name in sorted(names):
            obj = stage.objects[name]
            skin(obj, graph)
            closed = bmesh.new()
            try:
                closed.from_mesh(obj.evaluated_get(graph).data)
                check(all(e.is_manifold and e.is_contiguous for e in closed.edges)
                      and all(face.calc_area() > 0 for face in closed.faces)
                      and closed.calc_volume(signed=True) > 0, f"Invalid gold geometry in {name}")
            finally:
                closed.free()
    finally:
        group.hide_viewport = True
        bpy.context.view_layer.update()
    print("Checked the five solid strokes, luminous motes and rice steam origin")


def check_shade(native):
    """Compare both sides of the interchange. The exporter may split UV and material seams."""
    from wanqing_layout import FIGURE

    from . import occlusion

    objects = occlusion.receivers(bpy.data.collections[FIGURE])
    values = []
    for obj in objects:
        layer = obj.data.attributes.get(occlusion.ATTRIBUTE)
        check(layer and layer.domain == "POINT" and layer.data_type == "FLOAT", f"Missing contact shade on {obj.name}")
        shade = np.empty(len(obj.data.vertices), dtype=np.float32)
        layer.data.foreach_get("value", shade)
        check(np.isfinite(shade).all() and shade.min() >= 0 and shade.max() <= 1, f"Invalid shade on {obj.name}")
        values.append(shade)
    packed = np.fromfile(native / "liqingran.vertices", dtype="<f4").reshape(-1, 24)[:, 3]
    # One cap or alpha card may have no field. Every stored value, including
    # those on a seam, must come from the opened master.
    expected = np.unique(np.r_[np.concatenate(values), np.float32(0)])
    check(np.array_equal(expected, np.unique(packed)), "Packed contact shade differs from Blender")
    print(f"Verified contact shade on {sum(map(len, values)):,} points")


def rainfall(stage):
    """Check the receiver on the reopened geometry, independent of the SceneKit collision plane."""
    from wanqing_floor_check import floor
    from wanqing_wall_check import verify as wall

    broken = bpy.data.collections["Rain and broken walls"]
    repaired = bpy.data.collections["Room after repairs"]
    figure = stage.objects["Qingran at the table"]
    prior = broken.hide_viewport, repaired.hide_viewport, figure.hide_viewport
    try:
        broken.hide_viewport = False
        repaired.hide_viewport = figure.hide_viewport = True
        bpy.context.view_layer.update()
        wall(stage)
        floor(stage)
        graph = bpy.context.evaluated_depsgraph_get()
        source = stage.objects["Drip"].matrix_world.translation
        pool = stage.objects["RainStrike"].matrix_world.translation
        check(2 < source.z - pool.z < 3 and (source.xy - pool.xy).length < .00001, "Roof leak lost its alignment")
        # Begin just below the tip of the straw. The centre and the rim of a
        # falling drop must all strike water before hitting timber or a clod.
        for x, y in ((0, 0), (.003, 0), (-.003, 0), (0, .003), (0, -.003)):
            ray = source + Vector((x, y, -.007))
            hit, point, normal, _, obj, _ = stage.ray_cast(graph, ray, Vector((0., 0., -1.)))
            check(hit and obj.name == "DripPool" and abs(point.z - pool.z) < .00005 and normal.z > .999,
                  f"Drip path blocked or mark away from the water at {ray}")
    finally:
        broken.hide_viewport, repaired.hide_viewport, figure.hide_viewport = prior
        bpy.context.view_layer.update()


def verify(folder):
    from flute_bank import MUSICIAN_MARK
    from wanqing_bamboo import verify as verify_bamboo
    from wanqing_forest_check import pack
    from wanqing_gift_check import delivery
    from wanqing_handset import reopen as verify_holds
    from wanqing_hemp import CUTS
    from wanqing_layout import ACTOR_MARK
    from wanqing_reach import LAST
    from wanqing_river_check import banks
    from wanqing_service_check import verify as serving

    from wanqing import (
        back_hair,
        bandeau,
        clearance,
        contacts,
        dining,
        face_check,
        feather,
        fringe,
        gestures,
        knot,
        music,
        passage,
        skin_check,
        temple_fall,
        wash_check,
    )

    art, native, rain = ((folder / "blender", folder / "native", folder / "rain") if folder is not None
                         else (WORKSHOP, RESOURCES, RESOURCES.parent / "RainStage"))
    master = art / "Qingran_Wanqing.blend"
    data = verify_runtime(native, master, rain)
    check_reach(Usd.Stage.Open(str(rain / "Landing.usdz")))

    stage = reopen(master, camera="Full length", fps=30, end=120)
    check_shade(native)
    manifest = read_json(native / "liqingran.native.json")
    feather.verify_groom(stage, manifest)
    for name in fringe.BACK:
        back_hair.guides(stage.objects[name])
    knot.verify(stage)
    first_expression(stage)
    face_check.geometry(stage, native, manifest)
    contacts.fringe(stage)
    clips(stage, data)
    stage = reopen(art / "Qingran_Shelter.blend", camera="Portrait", fps=24, end=97)
    for layer in WEATHER_MAPS:
        image = bpy.data.images.get(layer)
        check(image and image.packed_file and image.packed_file.data == (rain / layer).read_bytes(),
              f"Weather layer differs from the game: {layer}")
    first_expression(stage)
    for name in ("Storm", "Rinse", "Flight", "Kneeling", "Bed", "Upright", "Taking", "Await", "Supper", "HeldChopstick"):
        group = bpy.data.collections[name]
        hidden = name in ("Storm", "Rinse", "Flight", "Kneeling", "Bed", "Taking", "HeldChopstick")
        check(group.hide_render == group.hide_viewport == hidden, f"Wrong meal visibility for {name}")
        group.hide_viewport = False
    bpy.context.view_layer.update()
    supper = skin_check.Performance(rain / "Qingran.usdc", stage)
    portrait_maps(rain / "Qingran.usdc", CHILLED)
    packed_surfaces(rain / "Qingran.usdc", {ravel.KNEE.replace(" ", ""): ravel.KNEE_SIZE})
    packed_surfaces(rain / "Qingran.usdc", {k: cut.size for k, cut in CUTS.items()}, colour="")
    supper.worn_clothes(stage)
    supper.oral_surfaces(stage, rain / "Qingran.usdc")
    face_check.motion(stage, supper.stage)
    meals = (1, 25, 49, 73, 97)
    supper.hands(stage, ("Storm", "Bed", "Await", "Taking", "Rinse"), meals)
    lengths = [f"{pose} {name}" for pose in ("Bed", "Upright") for name in (*fringe.BACK, "Damp wisps")]
    check(not any(n in stage.objects for n in (temple_fall.NAME, temple_fall.BANK)), "Dry locks on the rain-soaked collar")
    supper.groom(stage, (*lengths, rain_locks.NAME), meals)
    gestures.verify_grip()
    clearance.verify()
    dinner = dining.sample(stage)
    washing = wash_check.sample(stage)
    stage = reopen(art / "Qingran_Riverside.blend", camera="Phrase", fps=24, end=passage.END)
    first_expression(stage, playing=True)
    verify_bamboo(stage.objects["FlutePerformance"])
    knot.verify(stage, river=True)
    bandeau.verify(stage)
    pin = ("Hairpin", "Crown", bandeau.NAME, knot.NAME)
    skin_check.closeup(stage, "Hairpin detail", pin, .76)
    # The near palm moves across the lower edge as the fingering changes.
    # Measure the actual camera at the extremes, including the raised digits.
    original = stage.frame_current
    try:
        for frame in passage.inspection_frames():
            stage.frame_set(frame)
            skin_check.closeup(stage, "Fingering", ("Playing hand R", "Playing hand L"), .54)
            skin_check.closeup(stage, "Hairpin detail", (*pin, *knot.PIN[1:]), .76)
    finally:
        stage.frame_set(original)
    skin_check.closeup(stage, "Playing portrait", ("Hairpin", "Hollow bamboo tube"), .63)
    stream = skin_check.Performance(rain / "QingranFlute.usdc", stage)
    portrait_maps(rain / "QingranFlute.usdc", "Porcelain.png")
    stream.oral_surfaces(stage, rain / "QingranFlute.usdc")
    stream.instrument(stage)
    pin_error = stream.motion(stage, knot.PIN, passage.inspection_frames())
    print(f"Matched pin, bead and silk in USD, max error {pin_error * 1.e6:.2f} µm")
    face_check.motion(stage, stream.stage)
    stream.brocade(stage)
    stream.medallion(stage)
    stream.groom(stage, (*fringe.BACK, "Flyaway lengths", temple_fall.NAME, temple_fall.BANK), passage.inspection_frames())
    stream.hands(stage, ("Playing",), passage.inspection_frames())
    # The web between two fingers can turn fastest between the held notes.
    stream.shading(stage, range(stage.frame_start, stage.frame_end + 1))
    stream.silk(music.verify_phrase())
    stage = reopen(art / "Wanqing.blend", camera="Meal", fps=24, end=97, dependencies=("//Qingran_Shelter.blend",))
    actor = stage.objects["Qingran at the table"]
    check(actor.instance_collection and np.allclose(actor.location, ACTOR_MARK), "Missing linked supper performance")
    pack(stage)
    serving(stage)
    packed_surfaces(rain / "Hut.usdz", TABLE_MAPS)
    with material_folder(rain / "Hut.usdz") as archive:
        for stem, size in (("Exposeddaub", (512, 256)), ("Roofseep", (768, 384)), ("Wetalder", (1024, 512))):
            for layer in ("Albedo", "Normal", "Roughness"):
                packed_image(archive, stem + layer + ".png", size)
        packed_image(archive, "PinesprayAlbedo.png", (1024, 512))
    reply(stage)
    rainfall(stage)
    dining.verify(stage, dinner)
    wash_check.verify(stage, washing)
    stage = reopen(art / "Riverside.blend", camera="Flute", fps=24, end=passage.END, dependencies=("//Qingran_Riverside.blend",))
    actor = stage.objects["Qingran at the stream"]
    check(actor.instance_collection and np.allclose(actor.location, MUSICIAN_MARK), "Wrong performance at the stream")
    linked = set(actor.instance_collection.all_objects.keys())
    check({"Playing hand L", "Playing hand R", "Falling outer sleeve L", "Falling outer sleeve R", "Hollow bamboo tube",
           "Flyaway lengths", "Qingran complexion"} <= linked, "Incomplete link to the playing figure")
    check({"Silver grass", "Rounded ledge stones", "Pine on ridge", "WaterReflectionDatum"} <= set(stage.objects.keys()),
          "Lost the reed bed, stones or reflection plane")
    banks(stage)
    with material_folder(rain / "FluteBank.usdz") as archive:
        packed_image(archive, "PinesprayAlbedo.png", (1024, 512))
    stage = reopen(art / "Handheld.blend", camera="Held", fps=24, end=250)
    packed_surfaces(rain / "Rental.usdz", {"Chencuff": 1024})
    verify_holds(stage)
    reopen(art / "Threshold.blend", camera="Door", fps=24, end=LAST)
    packed_surfaces(rain / "Landing.usdz", {"Chencuff": 1024})
    delivery()
    wood = reopen(art / "WoodStore.blend", camera="Stack", fps=24, end=1)
    check(len(wood.objects["Stack Heartwood"].data.vertices) == 35 * 26, "Incomplete stack of split cedar")
    check(len(wood.objects["Ridge Drooping cedar sprays"].data.polygons) == 29 * 4 * 5 * 14,
          "Incomplete reverse-angle cedars")
    wall = wood.objects["SouthBoards"]
    check(len([piece for piece in wall.children if piece.name.startswith("Cedar tie")]) == 4,
          "Incomplete coil on the cedar partition")
    print("Wanqing verification complete")
