"""Author and bake Li Qingran's non-looping sword performances on her portrait rig."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FIGURE = ROOT / "Docs/Art/Interface/RentalRoom/Blender/Qingran_Performance.blend"
RESOURCES = ROOT / "Sources/DivineFavoredCoupleApp/Resources/LiQingran3D"
sys.path.insert(0, str(ROOT / "LiQingran/Character3D/Authoring/RuntimeCharacter"))
from character_rig import CONVERSION

sys.path.insert(0, str(HERE))
import spirit_stag
import effect_meshes

FPS = 30
RIGHT = "hand_R"
EDGE = Vector((-0.16, -0.95, 0.26)).normalized()
# Local silhouette poses in Blender's forward (-Y) frame. Directions specify the
# painted gesture of the arms and blade. Foot support stays on the source rig.
# Right upper arm, forearm, blade direction, left upper arm, forearm, torso yaw, lean.
POSES = {
    "rest": (
        (-0.26, -0.08, -0.9),
        (-0.24, -0.31, -0.86),
        (-0.17, -0.93, 0.15),
        (0.25, -0.1, -0.9),
        (0.22, -0.30, -0.85),
        0,
        0,
    ),
    "listen": (
        (-0.54, 0.18, -0.76),
        (-0.19, -0.93, 0.17),
        (-0.13, -0.18, 0.98),
        (0.37, -0.3, -0.8),
        (-0.42, -0.50, 0.75),
        -10,
        -3,
    ),
    "coil": (
        (-0.83, 0.16, -0.37),
        (0.21, -0.72, 0.65),
        (-0.77, 0.38, 0.58),
        (0.34, -0.44, -0.80),
        (-0.80, -0.44, 0.36),
        -27,
        -7,
    ),
    "wake": (
        (-0.54, -0.82, 0.05),
        (0.11, -0.98, 0.17),
        (0.03, -0.99, 0.12),
        (0.86, 0.29, -0.35),
        (0.63, 0.51, 0.16),
        28,
        8,
    ),
    "sweep": (
        (-0.81, -0.45, 0.24),
        (-0.87, -0.35, 0.21),
        (-0.86, -0.44, 0.22),
        (0.68, 0.15, -0.60),
        (0.70, 0.25, 0.12),
        6,
        1,
    ),
    "gather": (
        (-0.55, -0.18, -0.74),
        (0.62, -0.58, 0.53),
        (0.78, -0.47, 0.24),
        (0.42, -0.23, -0.78),
        (-0.46, -0.47, 0.72),
        -17,
        -5,
    ),
    "ascend": (
        (-0.81, -0.38, 0.43),
        (-0.37, -0.39, 0.86),
        (-0.23, -0.28, 0.93),
        (0.8, -0.16, -0.53),
        (0.75, 0.21, -0.16),
        -24,
        -8,
    ),
    "crown": (
        (-0.42, 0.06, 0.89),
        (0.38, -0.70, 0.57),
        (0.88, -0.38, 0.30),
        (0.76, 0.17, -0.55),
        (0.77, 0.33, 0.15),
        9,
        -5,
    ),
    "horizon": (
        (-0.46, -0.84, 0.22),
        (0.07, -0.97, 0.21),
        (0.03, -0.98, 0.16),
        (0.86, 0.2, 0.10),
        (0.81, 0.29, 0.10),
        21,
        4,
    ),
    "veil": (
        (-0.79, -0.16, -0.48),
        (0.39, -0.65, 0.65),
        (0.52, -0.20, 0.82),
        (0.66, -0.30, -0.55),
        (-0.45, -0.53, 0.71),
        -24,
        -3,
    ),
    "scatter": (
        (-0.82, 0.20, 0.28),
        (-0.81, 0.04, 0.40),
        (-0.70, -0.30, 0.68),
        (0.83, 0.19, 0.22),
        (0.76, -0.18, 0.44),
        33,
        -6,
    ),
    "return": (
        (-0.51, -0.79, -0.12),
        (0.31, -0.80, 0.49),
        (0.18, -0.75, 0.63),
        (0.61, 0.11, -0.68),
        (0.56, 0.20, -0.48),
        2,
        4,
    ),
    "vow": (
        (-0.38, -0.24, -0.84),
        (0.57, -0.55, 0.61),
        (0.02, -0.06, 0.99),
        (0.42, -0.18, -0.86),
        (-0.62, -0.48, 0.64),
        -4,
        0,
    ),
    "part": (
        (-0.60, -0.56, 0.53),
        (-0.15, -0.39, 0.91),
        (0.02, -0.15, 0.99),
        (0.74, 0.19, -0.51),
        (0.66, 0.24, -0.34),
        8,
        -9,
    ),
    "canopy": (
        (-0.57, -0.40, 0.53),
        (0.61, -0.73, 0.08),
        (0.89, -0.42, 0.12),
        (0.59, 0.17, 0.49),
        (0.65, -0.29, 0.35),
        -15,
        -7,
    ),
    "point": (
        (-0.63, -0.66, -0.10),
        (0.12, -0.99, 0.06),
        (0.03, -0.99, 0.03),
        (0.56, 0.07, -0.74),
        (0.71, 0.30, -0.12),
        21,
        7,
    ),
}
# The middle beat is the start of the active phase. The last key closes the action.
# The early school forms are also available in the techniques panel.
FORMS = {
    "startled_bough": [
        (0, "rest"),
        (0.16, "listen"),
        (0.30, "coil"),
        (0.40, "point"),
        (0.55, "sweep"),
        (0.84, "rest"),
    ],
    "driving_rain": [
        (0, "rest"),
        (0.19, "listen"),
        (0.33, "coil"),
        (0.46, "point"),
        (0.55, "gather"),
        (0.66, "wake"),
        (0.77, "gather"),
        (0.86, "point"),
        (0.95, "crown"),
        (1.15, "wake"),
        (1.52, "rest"),
    ],
    "dappled_canopy": [
        (0, "rest"),
        (0.21, "gather"),
        (0.42, "canopy"),
        (0.58, "sweep"),
        (0.77, "crown"),
        (0.99, "point"),
        (1.30, "rest"),
    ],
    "white_stag": [
        (0, "rest"),
        (0.20, "listen"),
        (0.43, "ascend"),
        (0.63, "crown"),
        (0.91, "canopy"),
        (1.22, "sweep"),
        (1.38, "point"),
        (1.68, "return"),
        (1.90, "rest"),
    ],
    "breaking_waves": [
        (0, "rest"),
        (0.22, "listen"),
        (0.48, "coil"),
        (0.71, "wake"),
        (0.95, "sweep"),
        (1.25, "return"),
        (1.56, "rest"),
    ],
    "over_cangzhou": [
        (0, "rest"),
        (0.30, "gather"),
        (0.62, "ascend"),
        (0.90, "crown"),
        (1.10, "horizon"),
        (1.40, "sweep"),
        (1.76, "rest"),
    ],
    "cloud_without_form": [
        (0, "rest"),
        (0.23, "veil"),
        (0.46, "scatter"),
        (0.77, "ascend"),
        (1.02, "return"),
        (1.42, "rest"),
    ],
    "dao_one": [
        (0, "rest"),
        (0.42, "listen"),
        (0.86, "vow"),
        (1.13, "vow"),
        (1.46, "part"),
        (1.90, "part"),
        (2.20, "return"),
        (2.60, "rest"),
    ],
}


def digest(path):
    data = path.read_bytes()
    return {"path": path.name, "sizeBytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def sword_mesh(rig):
    # The hilt is centred in the resting palm, the blade grows along its local Z.
    hand = rig.data.bones[RIGHT]
    grip = hand.head_local.lerp(hand.tail_local, 0.75) + Vector((0.0, -0.013, 0.0))
    frame = Matrix.Translation(grip) @ EDGE.to_track_quat("Z", "Y").to_matrix().to_4x4()
    vertices, faces, slots = [], [], []

    def profile(rings, colors):
        n = len(rings[0])
        base = len(vertices)
        vertices.extend(p for ring in rings for p in ring)
        for j in range(len(rings) - 1):
            for i in range(n):
                a = base + j * n + i
                b = base + j * n + (i + 1) % n
                faces.append((a, b, b + n, a + n))
                slots.append(colors[i % len(colors)])
        faces.extend(
            (tuple(reversed(range(base, base + n))), tuple(range(len(vertices) - n, len(vertices))))
        )
        slots.extend((colors[0], colors[0]))

    def turned(zr, material, n=16):
        profile(
            [
                [(r * math.cos(i * math.tau / n), r * math.sin(i * math.tau / n), z) for i in range(n)]
                for z, r in zr
            ],
            [material],
        )

    # Separate bevels and a raised central spine catch light along a dark blade.
    rings = []
    for z, width, thickness in (
        (0.092, 0.028, 0.006),
        (0.125, 0.036, 0.007),
        (0.235, 0.029, 0.006),
        (0.77, 0.017, 0.004),
        (0.958, 0.001, 0.0008),
    ):
        rings.append(
            [
                (width, 0, z),
                (0.77 * width, thickness * 0.67, z),
                (0, thickness, z),
                (-0.77 * width, thickness * 0.67, z),
                (-width, 0, z),
                (-0.77 * width, -thickness * 0.67, z),
                (0, -thickness, z),
                (0.77 * width, -thickness * 0.67, z),
            ]
        )
    profile(rings, [1, 0, 0, 1, 1, 0, 0, 1])
    turned([(-0.118, 0.019), (-0.103, 0.025), (-0.085, 0.019), (0.072, 0.018), (0.092, 0.028)], 2)
    for k in range(9):
        z = -0.078 + k * 0.016
        turned([(z, 0.018), (z + 0.003, 0.021), (z + 0.008, 0.018)], 3)
    for z in (-0.105, 0.066):
        turned([(z, 0.020), (z + 0.005, 0.024), (z + 0.012, 0.022)], 1)
    guard = []
    for x, w, z in (
        (-0.118, 0.005, 0.117),
        (-0.089, 0.016, 0.111),
        (-0.040, 0.023, 0.092),
        (0, 0.029, 0.089),
        (0.04, 0.023, 0.092),
        (0.089, 0.016, 0.111),
        (0.118, 0.005, 0.117),
    ):
        guard.append([(x, -w, z - 0.010), (x, w, z - 0.010), (x, w, z + 0.010), (x, -w, z + 0.010)])
    profile(guard, [2, 1, 2, 1])
    turned([(-0.164, 0.009), (-0.147, 0.030), (-0.124, 0.023), (-0.113, 0.014)], 2)
    for i in range(11):
        a = math.tau * i / 11
        strand = []
        for j in range(7):
            f = j / 6
            rad = 0.004 * (1 - 0.66 * f)
            center = Vector(
                (
                    0.012 * math.cos(a) + 0.047 * f * f,
                    -0.060 * f * f + 0.014 * math.sin(a) * f,
                    -0.154 - 0.157 * f,
                )
            )
            strand.append(
                [
                    tuple(
                        center
                        + Vector((rad * math.cos(t * math.tau / 5), rad * math.sin(t * math.tau / 5), 0))
                    )
                    for t in range(5)
                ]
            )
        profile(strand, [4 if i % 3 else 5])
    mesh = bpy.data.meshes.new("Suxian blade, moon-white hilt and silk tassel")
    mesh.from_pydata([frame @ Vector(p) for p in vertices], [], faces)
    mesh.update()
    obj = bpy.data.objects.new("素弦剑 · Suxian", mesh)
    bpy.context.scene.collection.objects.link(obj)
    palette = [
        ("Night steel", (0.081, 0.118, 0.157), 0.72),
        ("Polished cutting facets", (0.67, 0.83, 0.90), 0.84),
        ("Moon white jade", (0.87, 0.90, 0.87), 0.26),
        ("Pearl grip ridges", (0.48, 0.60, 0.61), 0.54),
        ("Crimson silk", (0.59, 0.033, 0.048), 0.19),
        ("Silk highlights", (0.92, 0.115, 0.075), 0.22),
    ]
    for name, color, metal in palette:
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1)
        if mat.node_tree is None:
            mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Roughness"].default_value = 0.29 if metal > 0.5 else 0.54
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", slots)
    weights = obj.vertex_groups.new(name=RIGHT)
    weights.add(list(range(len(vertices))), 1, "REPLACE")
    arm = obj.modifiers.new("Right palm", "ARMATURE")
    arm.object = rig
    obj.parent = rig
    obj["sword_blade"] = True
    obj["heel"] = frame @ Vector((0, 0, 0.092))
    obj["tip"] = frame @ Vector((0, 0, 0.959))
    return obj


def author_action(rig, form, beats):
    action = bpy.data.actions.new(form)
    action.use_fake_user = True
    rig.animation_data_create().action = action
    bones = rig.pose.bones
    previous = {}
    for time, label in beats:
        frame = round(time * FPS) + 1
        for b in bones:
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = Quaternion()
            b.location = (0, 0, 0)
            b.scale = (1, 1, 1)
            # The non-looping fall also animates these channels. Define their
            # standing values so switching actions in Blender cannot leave a bent knee.
            if frame == 1:
                if b.name == "root":
                    b.keyframe_insert(data_path="location", frame=frame, group=b.name)
                if b.name.startswith(("thigh_", "calf_", "foot_", "toe_", "skirt_")):
                    b.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=b.name)
        up, fore, edge, lup, lfore, yaw, lean = POSES[label]
        load = math.sin(math.pi * time / beats[-1][0])
        # Evaluate the parent frame without forcing depsgraph evaluation of the full mesh.
        worlds = {}

        def joint(name, *, direction=None, local_axis=None, angles=None):
            pb = bones[name]
            rest = pb.bone.matrix_local
            parent = pb.parent

            def parent_world(b):
                if b.name in worlds:
                    return worlds[b.name]
                return (
                    parent_world(b.parent) @ b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local
                    if b.parent
                    else b.bone.matrix_local.copy()
                )

            pre = (
                (parent_world(parent) @ parent.bone.matrix_local.inverted() @ rest)
                if parent
                else rest.copy()
            )
            if angles:
                delta = Euler(tuple(math.radians(v) for v in angles), "XYZ").to_quaternion()
                quat = rest.to_quaternion().inverted() @ delta @ rest.to_quaternion()
            elif direction:
                base = pre.to_quaternion()
                axis = Vector(local_axis) if local_axis is not None else Vector((0, 1, 0))
                quat = (
                    base.inverted()
                    @ (base @ axis).rotation_difference(Vector(direction).normalized())
                    @ base
                )
            else:
                quat = Quaternion()
            if name in previous:
                quat.make_compatible(previous[name])
            pb.rotation_quaternion = quat
            previous[name] = quat.copy()
            worlds[name] = pre @ quat.to_matrix().to_4x4()
            pb.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=name)

        joint("root", angles=(0, 0, 0.16 * yaw))
        joint("spine", angles=(0.34 * lean, 0, 0.29 * yaw))
        joint("chest", angles=(0.65 * lean, 0, 0.54 * yaw))
        joint("neck", angles=(-0.23 * lean, 0, -0.26 * yaw))
        joint("head", angles=(-0.26 * lean, 0, -0.36 * yaw))
        joint("shoulder_R", angles=(0, -3 * load, 0))
        joint("upperarm_R", direction=up)
        joint("forearm_R", direction=fore)
        joint(
            RIGHT,
            direction=edge,
            local_axis=rig.data.bones[RIGHT].matrix_local.to_quaternion().inverted() @ EDGE,
        )
        joint("shoulder_L", angles=(0, 2 * load, 0))
        joint("upperarm_L", direction=lup)
        joint("forearm_L", direction=lfore)
        joint("hand_L", angles=(8 * load, 0, -8 * load))
        for finger in ("thumb", "index", "middle", "ring", "pinky"):
            for i in range(3):
                joint(
                    f"{finger}_{i}_R",
                    angles=(8 if finger == "thumb" else 18, 7 if finger == "thumb" else 0, -5),
                )
        for i in range(3):
            joint(f"hair_{i}", angles=(load * (3 + i), load * yaw * 0.09, 0))
        for i in range(4):
            joint(f"skirt_{i}", angles=(load * (2 if i % 2 == 0 else -2), 0, -yaw * 0.12))
        for i in range(2):
            joint(f"sash_{i}", angles=(load * 9, (-1) ** i * load * 6, -yaw * 0.17))
    return action


def author_defeat(rig):
    """A hand to the ground, the knees fold, then she settles on her side."""
    beats = [
        (0, "rest"),
        (0.20, "gather"),
        (0.43, "veil"),
        (0.66, "gather"),
        (0.92, "rest"),
        (1.12, "rest"),
    ]
    author_action(rig, "arena_defeat", beats)
    bones = rig.pose.bones
    scene = bpy.context.scene
    import numpy as np

    skinned = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and not o.get("sword_blade")
        and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)
    ]
    if not skinned:
        raise ValueError("Defeat pose requires the visible character geometry")
    for (t, _), angle in zip(beats, (0, 9, 34, 68, 86, 87)):
        frame = round(t * FPS) + 1
        scene.frame_set(frame)
        u = angle / 87
        root = bones["root"]

        def in_world(b, axis, radians):
            rest = b.bone.matrix_local.to_quaternion()
            b.rotation_quaternion = rest.inverted() @ Quaternion(axis, radians) @ rest
            b.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=b.name)

        rest = root.bone.matrix_local.to_quaternion()
        roll = Quaternion((0, 1, 0), math.radians(17 * u)) @ Quaternion((1, 0, 0), -math.radians(angle))
        root.rotation_quaternion = rest.inverted() @ roll @ rest
        root.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=root.name)
        for side, knee, hip in (("L", 7, -4), ("R", 10, -6)):
            in_world(bones["thigh_" + side], (1, 0, 0), math.radians(hip * math.sin(u * math.pi)))
            in_world(bones["calf_" + side], (1, 0, 0), math.radians(knee * math.sin(u * math.pi)))
        for i in range(4):
            in_world(bones["skirt_" + str(i)], (1, 0, 0), math.radians((-3 + i) * math.sin(u * math.pi)))
        root.location = (0, 0, 0)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        bottom = 10
        for obj in skinned:
            ev = obj.evaluated_get(deps)
            mesh = ev.to_mesh()
            try:
                co = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
                mesh.vertices.foreach_get("co", co)
                m = np.asarray(ev.matrix_world)
                bottom = min(bottom, float((co.reshape(-1, 3) @ m[2, :3] + m[2, 3]).min()))
            finally:
                ev.to_mesh_clear()
        if abs(bottom) > 2.4:
            raise ValueError("Unbounded defeat pose")
        root.location = (
            root.bone.matrix_local.to_quaternion().inverted()
            @ Vector((0, 0, 0.008 - bottom - 0.32 * u * u))
            if angle
            else Vector((0, 0, 0))
        )
        root.keyframe_insert(data_path="location", frame=frame, group=root.name)

    # After skinning, settle the trailing hem and hair against the stone in source
    # space. The native lit and shadow passes use the same local-height limit.
    tree = bpy.data.node_groups.new("Stone contact after the fall", "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes, links = tree.nodes, tree.links
    inp = nodes.new("NodeGroupInput")
    out = nodes.new("NodeGroupOutput")
    pos = nodes.new("GeometryNodeInputPosition")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    links.new(pos.outputs[0], separate.inputs[0])
    above = nodes.new("ShaderNodeMath")
    above.operation = "MAXIMUM"
    above.inputs[1].default_value = 0.008
    links.new(separate.outputs[2], above.inputs[0])
    joined = nodes.new("ShaderNodeCombineXYZ")
    for i in (0, 1):
        links.new(separate.outputs[i], joined.inputs[i])
    links.new(above.outputs[0], joined.inputs[2])
    shape = nodes.new("GeometryNodeSetPosition")
    links.new(inp.outputs[0], shape.inputs["Geometry"])
    links.new(joined.outputs[0], shape.inputs["Position"])
    links.new(shape.outputs[0], out.inputs[0])
    for obj in skinned:
        if not obj.matrix_world.is_identity:
            raise ValueError("Floor contact requires metre-space character geometry")
        mod = obj.modifiers.new("Floor contact", "NODES")
        mod.node_group = tree


def build(output):
    bpy.ops.wm.open_mainfile(filepath=str(FIGURE), load_ui=False, use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    rig.animation_data_clear()
    for mesh in bpy.data.meshes:
        keys = mesh.shape_keys
        if keys:
            keys.animation_data_clear()
            for key in keys.key_blocks:
                key.value = 0
    sword_mesh(rig)
    spirit_stag.build()
    effect_meshes.build()
    for name, beats in FORMS.items():
        author_action(rig, name, beats)
    author_defeat(rig)
    rig.animation_data.action = bpy.data.actions["breaking_waves"]
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = round(2.60 * FPS) + 1
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()), compress=True)


def bake(source, output):
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    blade = next(o for o in scene.objects if o.get("sword_blade"))
    base = json.loads((output / "liqingran.rig.json").read_bytes())
    names = [b["name"] for b in base["bones"]]
    if names != [b.name for b in rig.data.bones]:
        raise ValueError("Actor skeleton changed")
    inv = CONVERSION.inverted()
    for bone, record in zip(rig.data.bones, base["bones"]):
        world = CONVERSION @ bone.matrix_local @ inv
        flat = [v for col in world.inverted().transposed() for v in col]
        if max(abs(a - b) for a, b in zip(flat, record["inverseBind"])) > 0.0002:
            raise ValueError(bone.name)

    def vec(p):
        return [round(float(x), 6) for x in p]

    def transform(m):
        loc, q, _ = m.decompose()
        return {"translation": vec(loc), "rotation": vec([q.x, q.y, q.z, q.w])}

    mesh = blade.data
    mesh.calc_loop_triangles()
    verts = []
    palette = [vec(m.diffuse_color[:3]) for m in mesh.materials]
    for tri in mesh.loop_triangles:
        normal = CONVERSION.to_3x3() @ tri.normal
        for i in tri.vertices:
            verts.append(
                vec(CONVERSION @ mesh.vertices[i].co) + vec(normal) + palette[tri.material_index]
            )
    clips = []
    for name in (*FORMS, "arena_defeat"):
        action = bpy.data.actions[name]
        rig.animation_data.action = action
        first, last = map(round, action.frame_range)
        frames = []
        edges = []
        for frame in range(first, last + 1):
            scene.frame_set(frame)
            posed = {p.name: CONVERSION @ p.matrix @ inv for p in rig.pose.bones}
            frames.append(
                [
                    transform(
                        posed[p.parent.name].inverted() @ posed[p.name] if p.parent else posed[p.name]
                    )
                    for p in rig.pose.bones
                ]
            )
            hand = rig.pose.bones[RIGHT]
            skin = CONVERSION @ hand.matrix @ hand.bone.matrix_local.inverted()
            edges.append(vec(skin @ Vector(blade["heel"])) + vec(skin @ Vector(blade["tip"])))
        clips.append(dict(name=name, fps=FPS, frames=frames, edges=edges))
    payload = {
        "version": 1,
        "rigSHA256": digest(output / "liqingran.rig.json")["sha256"],
        "sourceSHA256": digest(source)["sha256"],
        "blade": verts,
        "stag": spirit_stag.bake(scene),
        "effects": effect_meshes.bake(),
        "heel": vec(CONVERSION @ Vector(blade["heel"])),
        "tip": vec(CONVERSION @ Vector(blade["tip"])),
        "defeat": {k: v for k, v in clips[-1].items() if k != "edges"},
        "actions": clips[:-1],
    }
    dest = output / "liqingran.swordplay.json"
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, separators=(",", ":")) + "\n")
    tmp.replace(dest)
    manifest = output / "liqingran.native.json"
    data = json.loads(manifest.read_bytes())
    data["swordplay"] = digest(dest)
    tmp = manifest.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(manifest)
    print(
        "BAKED",
        len(verts) // 3,
        "blade triangles",
        [(c["name"], len(c["frames"])) for c in clips],
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["model", "bake"])
    parser.add_argument("--blend", type=Path, default=HERE / "SwordForms.blend")
    parser.add_argument("--runtime", type=Path, default=RESOURCES)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.action == "model":
        build(args.blend)
    else:
        bake(args.blend, args.runtime)
