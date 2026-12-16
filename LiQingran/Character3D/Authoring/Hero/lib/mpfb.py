"""Headless access to the cached MPFB 2.0.17 body generator.

The generator's code is GPL and is used only as a tool; its body mesh, targets
and weights are CC0. It runs from an isolated Blender profile under
``.build/tooling`` so that no user add-on, preference or log is touched.

Launch Blender with the four ``BLENDER_USER_*`` variables (config, scripts,
datafiles, extensions) pointing into that profile, as tools/produce.py does for
a stage that runs the generator. ``enable`` refuses a generator whose files are
not those its record names (``lib/generator.py``).

Besides the body it makes, the generator fits its standard skeleton to it
(``add_skeleton``); ``lower_arms`` sets that in the rest pose the hero is built
in, and ``weights`` reads the generator's weights for its bones.
"""
import math
from pathlib import Path

import addon_utils
import bpy
import numpy as np
from mathutils import Matrix

from . import generator
from .paths import MPFB_PROFILE, require

MODULE = "bl_ext.user_default.mpfb"
VERSION = (2, 0, 17)
RACES = ("african", "asian", "caucasian")
# The generator's standard skeleton and its CC0 weights, data/rigs/standard/rig.default.json and weights.default.json.
SKELETON = "default"
SIDES = (("L", 1.0), ("R", -1.0))      # the subject's left arm lies at +x, the right at -x


def enable():
    generator.check()
    for kind in ("CONFIG", "SCRIPTS", "DATAFILES", "EXTENSIONS"):
        resource = Path(bpy.utils.user_resource(kind))
        require(resource.is_relative_to(MPFB_PROFILE), f"Blender {kind} is not the isolated profile: {resource}")
    user_data = MPFB_PROFILE / "mpfb-user-data"
    require(user_data.is_dir(), f"The generator's user-data directory is missing: {user_data}")
    from bl_ext.user_default.mpfb._preferences import MpfbPreferences

    bpy.utils.register_class(MpfbPreferences)
    entry = bpy.context.preferences.addons.new()
    entry.module = MODULE
    entry.preferences.mpfb_user_data = str(user_data)
    bpy.utils.unregister_class(MpfbPreferences)
    addon_utils.enable(MODULE, default_set=True, persistent=False)
    from bl_ext.user_default.mpfb import VERSION as found

    require(tuple(found) == VERSION, f"Body generator is version {found}, expected {VERSION}")


def macro(gender, age, race, muscle=0.5, weight=0.5, proportions=0.5, height=0.5, cupsize=0.5, firmness=0.5):
    """A complete macro description. ``race`` maps african/asian/caucasian to weights that sum to one."""
    require(set(race) == set(RACES) and abs(sum(race.values()) - 1.0) < 1e-9, "Race weights must cover all three and sum to one")
    values = dict(gender=gender, age=age, muscle=muscle, weight=weight, proportions=proportions,
                  height=height, cupsize=cupsize, firmness=firmness)
    for name, value in values.items():
        require(0.0 <= value <= 1.0, f"Macro {name} is outside 0..1")
    return {**values, "race": dict(race)}


def create_human(description):
    """Create the full construction mesh (with helpers) at one metre per unit."""
    from bl_ext.user_default.mpfb.services.humanservice import HumanService

    human = HumanService.create_human(
        mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
        feet_on_ground=True, scale=0.1, macro_detail_dict=description,
    )
    bpy.context.view_layer.update()
    return human


def world_points(human):
    """Positions of every construction vertex, helpers included, as the generator shapes it with its targets: neither
    the mask that hides the helpers nor a skeleton's pose is applied. The skeleton's own deformation is left out even at
    rest, where it would only add the rounding of single precision."""
    switched = [modifier for modifier in human.modifiers if modifier.type in ("MASK", "ARMATURE")]
    previous = [modifier.show_viewport for modifier in switched]
    try:
        for modifier in switched:
            modifier.show_viewport = False
        bpy.context.view_layer.update()
        evaluated = human.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            require(len(mesh.vertices) == len(human.data.vertices), "Evaluation changed the construction mesh")
            points = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
            mesh.vertices.foreach_get("co", points)
            matrix = np.array(evaluated.matrix_world, dtype=np.float64)
        finally:
            evaluated.to_mesh_clear()
    finally:
        for modifier, state in zip(switched, previous):
            modifier.show_viewport = state
        bpy.context.view_layer.update()
    points = points.reshape(-1, 3).astype(np.float64)
    return points @ matrix[:3, :3].T + matrix[:3, 3]


def quads(human, count):
    """The quads of the construction mesh whose corners are all among its first ``count`` vertices, and each corner's
    UV: ``(Q, 4)`` vertex indices and ``(Q, 4, 2)`` UVs. Every polygon of the construction mesh is a quad."""
    mesh = human.data
    sizes = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_total", sizes)
    starts = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_start", starts)
    require(bool(np.all(sizes == 4)) and np.array_equal(starts, 4 * np.arange(len(starts))),
            "The construction mesh holds polygons that are not quads, or its corners are not in the order of its polygons")
    corners = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    require(mesh.uv_layers.active is not None, "The construction mesh has no UV map")
    uv = np.empty(len(mesh.loops) * 2, dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    corners, uv = corners.reshape(-1, 4), uv.reshape(-1, 4, 2)
    chosen = (corners < count).all(axis=1)
    return corners[chosen], uv[chosen]


def add_skeleton(human):
    """The generator's standard skeleton (``SKELETON``) on ``human``, with the generator's weights for it.

    The generator builds it where the human stands, at one metre per unit; one built with any turn, scale or offset is
    refused, since the stages read its bones in the world's frame.
    """
    from bl_ext.user_default.mpfb.services.humanservice import HumanService

    armature = HumanService.add_builtin_rig(human, SKELETON, import_weights=True)
    require(np.array_equal(np.array(armature.matrix_world), np.eye(4)),
            f"The generator built its skeleton with a turn, a scale or an offset: {np.array(armature.matrix_world).tolist()}")
    return armature


def _hang(head, elbow, outward):
    """How far an upper arm from ``head`` to ``elbow`` hangs out from straight down, seen from the front, in radians;
    ``outward`` is +1 for the subject's left arm, at +x, and -1 for the right."""
    along = np.asarray(elbow, dtype=np.float64) - np.asarray(head, dtype=np.float64)
    return math.atan2(outward * along[0], -along[2])


def lower_arms(armature, drop):
    """Turns each upper arm about the front-to-back axis through its shoulder until it hangs ``drop`` radians out from
    straight down, seen from the front, and makes that the rest pose of the skeleton and of the body with it.

    The generator's own ``apply_pose_as_rest_pose`` does the second: it bakes the body's targets into its shape, applies
    the pose to it and starts the skeleton afresh from there. The forearms and hands follow their upper arms unturned.
    """
    from bl_ext.user_default.mpfb.services.rigservice import RigService

    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="POSE")
    for side, outward in SIDES:
        upper, elbow = armature.pose.bones[f"upperarm01.{side}"], armature.pose.bones[f"lowerarm01.{side}"]
        shoulder = upper.head.copy()
        turn = outward * (_hang(shoulder, elbow.head, outward) - drop)
        upper.matrix = Matrix.Translation(shoulder) @ Matrix.Rotation(turn, 4, "Y") @ Matrix.Translation(-shoulder) @ upper.matrix
        bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode="OBJECT")
    RigService.apply_pose_as_rest_pose(armature)
    bones = armature.data.bones
    for side, outward in SIDES:
        hang = _hang(bones[f"upperarm01.{side}"].head_local, bones[f"lowerarm01.{side}"].head_local, outward)
        require(abs(hang - drop) < 1e-6, f"The {side} upper arm hangs {math.degrees(hang):.4f} degrees out at rest, "
                                         f"not the {math.degrees(drop):.4f} it was turned to")


def skeleton(armature):
    """The skeleton at rest, in the world's frame, each bone after its parent (its children in order of name): the
    bones' names, each one's parent's index (-1 for the root), rest matrix ``(B, 4, 4)`` and tail ``(B, 3)``."""
    roots = sorted((bone for bone in armature.data.bones if bone.parent is None), key=lambda bone: bone.name)
    require(len(roots) == 1, f"The skeleton has {len(roots)} roots, not one: {[bone.name for bone in roots]}")
    order, waiting = [], roots
    while waiting:
        bone = waiting.pop(0)
        order.append(bone)
        waiting.extend(sorted(bone.children, key=lambda child: child.name))
    require(len(order) == len(armature.data.bones), "The skeleton holds bones that its root does not reach")
    place = {bone.name: index for index, bone in enumerate(order)}
    parents = np.array([place[bone.parent.name] if bone.parent else -1 for bone in order], dtype=np.int16)
    rest = np.array([np.array(bone.matrix_local, dtype=np.float64) for bone in order])
    tails = np.array([np.array(bone.tail_local, dtype=np.float64) for bone in order])
    return [bone.name for bone in order], parents, rest, tails


def weights(human, names, count):
    """The generator's weights of the first ``count`` vertices of ``human`` for the bones ``names``: three arrays, the
    vertex, the bone's index in ``names`` and the weight, for every weight above zero, vertex by vertex. A vertex with no
    weight for any bone is refused: the skeleton would leave it behind."""
    bones = {group.index: names.index(group.name) for group in human.vertex_groups if group.name in names}
    vertices, chosen, values = [], [], []
    for vertex in human.data.vertices[:count]:
        found = sorted((bones[item.group], item.weight) for item in vertex.groups if item.group in bones and item.weight > 0.0)
        require(len(found) > 0, f"Vertex {vertex.index} of the body has no weight for any bone")
        for bone, weight in found:
            vertices.append(vertex.index)
            chosen.append(bone)
            values.append(weight)
    return np.array(vertices, dtype=np.int32), np.array(chosen, dtype=np.int16), np.array(values, dtype=np.float32)


def remove(*objects):
    """Deletes ``objects`` and the data they hold, so that bodies made and measured one after another do not pile up."""
    for item in objects:
        data = item.data
        require(isinstance(data, (bpy.types.Mesh, bpy.types.Armature)),
                f"{item.name} holds {type(data).__name__}, which is not removed here")
        bpy.data.objects.remove(item, do_unlink=True)
        (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.armatures).remove(data)


def group_members(human):
    """Vertex-group name -> sorted vertex indices."""
    names = [group.name for group in human.vertex_groups]
    members = {name: [] for name in names}
    for vertex in human.data.vertices:
        for item in vertex.groups:
            members[names[item.group]].append(vertex.index)
    return {name: np.array(indices, dtype=np.int32) for name, indices in members.items()}
