"""Build Li Qingran's hut performance from the reviewed, weighted full-body sculpture."""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[4]
RESOURCE = ROOT / "Sources/DivineFavoredCoupleApp/Resources/RainStage"
SOURCE = ROOT / "LiQingran/Character3D/Deliverables/FullBody_2026-11-17_Expression/LiQingran_FullBody.blend"


def export_usdz(name, animate=False, *, output=None, texture_limit=2048, triangulate=False):
    folder = RESOURCE if output is None else Path(output)
    result = bpy.ops.wm.usd_export(
        filepath=str(folder / (name + ".usdz")),
        export_animation=animate,
        triangulate_meshes=triangulate,
        export_armatures=True,
        export_shapekeys=True,
        export_subdivision="TESSELLATE",
        export_textures_mode="NEW",
        generate_materialx_network=False,
        export_custom_properties=False,
        export_cameras=False,
        export_lights=False,
        convert_orientation=True,
        export_global_forward_selection="NEGATIVE_Z",
        export_global_up_selection="Y",
        convert_scene_units="METERS",
        usdz_downscale_size=str(texture_limit),
        root_prim_path="/Stage",
    )
    if result != {"FINISHED"}:
        raise RuntimeError(f"USD export did not finish for {name}: {result}")


def compact_groom(collection, rig):
    """Keep individual eyelids and face targets. Consolidate filaments for real-time skinning."""
    for group in ["hair", "ornaments", "outerRobe", "innerRobe"]:
        pieces = [
            o for o in collection.objects if o.type == "MESH" and o.get("group") == group and not o.data.shape_keys
        ]
        if group == "hair":
            # Texture tangents and explicitly combed strand normals belong to
            # their own mesh. Joining them onto the automatic-normal knot tubes
            # can create zero loop normals at the tube seam.
            pieces = [
                o
                for o in pieces
                if not o.data.has_custom_normals and not any(m.get("detailMap") for m in o.data.materials)
            ]
        if len(pieces) < 2:
            continue
        for obj in pieces:
            keep_fibres = obj.name in ("Loose lengths", "Portrait fringe fibres", "Portrait lock sections")
            if len(obj.data.vertices) > 5000 and group in ("hair", "ornaments") and not keep_fibres:
                bpy.context.view_layer.objects.active = obj
                mesh = obj.modifiers.new("Groom screen density", "DECIMATE")
                mesh.ratio = 0.36
                bpy.ops.object.modifier_move_to_index(modifier=mesh.name, index=0)
                bpy.ops.object.modifier_apply(modifier=mesh.name)
        bpy.ops.object.select_all(action="DESELECT")
        for o in pieces:
            o.select_set(True)
        bpy.context.view_layer.objects.active = pieces[0]
        bpy.ops.object.join()
        pieces[0].name = "Qingran_" + group
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion()
        pb.location = (0, 0, 0)


def perform(rig, head):
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 96

    # Bake hand, wrist, head and breath into the actual skeleton in its local rest axes.
    def rotate(name, world_axis, angle, frame):
        bone = rig.pose.bones[name]
        rest = bone.bone.matrix_local.to_quaternion()
        bone.rotation_quaternion = rest.inverted() @ Quaternion(Vector(world_axis), angle) @ rest
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=name)

    for f in range(1, 98, 4):
        f = min(f, 96)
        t = (f - 1) * 2 * math.pi / 95
        inhale = (1 - math.cos(t)) * 0.5
        for side, s in [("R", -1), ("L", 1)]:
            rotate("upperarm_" + side, (0, 1, 0), s * 0.58, f)
            rotate("forearm_" + side, (1, 0, 0), -0.90 + 0.09 * inhale if side == "R" else -0.46, f)
            rotate("hand_" + side, (0, 1, 0), -0.12 * s + 0.08 * inhale, f)
            for j, name in enumerate(["thumb", "index", "middle", "ring", "pinky"]):
                for segment in (0, 1, 2):
                    rotate(f"{name}_{segment}_{side}", (0, 1, 0), s * (0.10 if j < 2 else 0.20), f)
        rotate("chest", (1, 0, 0), 0.045 + 0.016 * inhale, f)
        rotate("neck", (1, 0, 0), 0.055 - 0.040 * inhale, f)
        rotate("head", (0, 0, 1), -0.11 + 0.115 * math.sin(t), f)
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.data.shape_keys:
            continue
        keys = obj.data.shape_keys.key_blocks
        obj.data.shape_keys.animation_data_clear()
        if "Blink" in keys:
            for f, v in [(1, 0), (27, 0), (29, 1), (30, 1), (33, 0), (96, 0)]:
                keys["Blink"].value = v
                keys["Blink"].keyframe_insert(data_path="value", frame=f)
        if "Speak" in keys:
            for f, v in [(1, 0), (15, 0.18), (20, 0.6), (24, 0.1), (29, 0.8), (34, 0.13), (40, 0.55), (48, 0), (96, 0)]:
                keys["Speak"].value = v
                keys["Speak"].keyframe_insert(data_path="value", frame=f)
    scene.frame_set(1)


def main():
    from flute_performance import lip_shape, record
    from illustration_costume import tailor
    from illustration_face import sculpt
    from illustration_paint import pigment
    from illustration_strands import groom
    from portrait_features import detail
    from portrait_globes import globes
    from walking_export import write_walking_model

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--walking-output", type=Path, default=ROOT / "Sources/DivineFavoredCoupleApp/Resources/LiQingran3D"
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(SOURCE)) as (_, dst):
        dst.collections = ["LiQingran full body"]
    collection = dst.collections[0]
    bpy.context.scene.collection.children.link(collection)
    rig = next(o for o in collection.objects if o.type == "ARMATURE")
    head = next(o for o in collection.objects if o.name == "LiQingran_FaceNeck")
    frame, _ = sculpt(head, collection)
    contact = lip_shape(head)
    detail(head, collection, rig)
    pigment(head, frame, HERE)
    globes(head)
    groom(head, frame, collection, rig)
    tailor(collection, rig)
    compact_groom(collection, rig)
    from hero_finishing import refine

    refine(collection, rig)
    perform(rig, head)
    # Plain human-readable material identities for native PBR and animation inspection.
    for mat in bpy.data.materials:
        if mat.name.startswith(("Natural black fiber", "Hair mass", "Strands ")):
            nodes = mat.node_tree.nodes
            bsdf = nodes.get("Principled BSDF")
            if not bsdf:
                bsdf = nodes.new("ShaderNodeBsdfPrincipled")
                output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
                mat.node_tree.links.new(bsdf.outputs[0], output.inputs["Surface"])
            bsdf.inputs["Base Color"].default_value = (0.013, 0.010, 0.009, 1)
            bsdf.inputs["Roughness"].default_value = 0.66
            bsdf.inputs["Specular IOR Level"].default_value = 0.14
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Qingran_Performance.blend"), compress=True)
    export_usdz("Qingran", True)
    from shape_normals import write_normals

    write_normals(RESOURCE / "Qingran.usdz")
    write_walking_model(collection, rig, HERE / "Qingran_Performance.blend", args.walking_output)
    record(rig, head, contact)
    from flute_costume import fit

    fit(rig)
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Qingran_Flute.blend"), compress=True)
    export_usdz("QingranFlute", True)
    write_normals(RESOURCE / "QingranFlute.usdz", verify_shared=True)
    print(
        "PERFORMANCE",
        len(rig.data.bones),
        len(head.data.vertices),
        "BLENDSHAPES",
        tuple(head.data.shape_keys.key_blocks.keys()),
    )


if __name__ == "__main__":
    main()
