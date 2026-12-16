"""Editable review lighting, the actual idle / walking clips, and readable collections for Blender."""

import bpy
import numpy as np
from blender_packing import index_textures
from character_rig import CONVERSION
from lib import halt, scene
from lib.paths import require
from mathutils import Matrix
from wanqing_layout import FIGURE

from .binding import transform
from .stature import METRES_PER_UNIT

STUDIO = "Studio"


def motion(binding):
    """Play back the actual local-space animation, including the root's ground compensation."""
    rig = binding.rig
    actions = {}
    for clip in binding.motion["clips"]:
        name = clip["name"]
        require(name not in actions and clip["fps"] == 30 and clip["frames"], f"Invalid {name} animation")
        rig.animation_data_create()
        action = bpy.data.actions.new("Qingran " + name)
        action.use_fake_user = True
        rig.animation_data.action = action
        actions[name] = (action, len(clip["frames"]))
        for frame, snapshot in enumerate(clip["frames"], start=1):
            for bone, entry in zip(rig.pose.bones, snapshot, strict=True):
                rest = bone.bone.matrix_local
                if bone.parent:
                    rest = bone.parent.bone.matrix_local.inverted() @ rest
                pose = CONVERSION.inverted() @ transform(entry) @ CONVERSION
                bone.rotation_mode = "QUATERNION"
                bone.matrix_basis = rest.inverted() @ pose
                for channel in ("rotation_quaternion", "location"):
                    require(bone.keyframe_insert(data_path=channel, frame=frame, group=bone.name), f"Key failed on {bone.name}")
    require(set(actions) == {"idle", "walking"}, "The walking or idle animation is missing")
    stage = bpy.context.scene
    stage.render.fps = 30
    stage.frame_start = 1
    rig.animation_data.action, stage.frame_end = actions["idle"]
    stage.frame_set(1)
    for bone, expected in zip(rig.pose.bones, binding.palette, strict=True):
        actual = bone.matrix @ bone.bone.matrix_local.inverted()
        require(np.max(np.abs(np.asarray(actual) - expected)) < 4e-6, f"Idle pose changed at {bone.name}")


def cameras(mode):
    """Three lights in metre space. Keep all review objects outside the figure collection and the USD."""
    stage = bpy.context.scene
    studio = scene.collection(STUDIO)
    scene.use_cycles(stage, "CPU", samples=48, width=1280, height=1600)
    # A ray through the fringe and the eyebrow can cross several dozen fine strips.
    stage.cycles.transparent_max_bounces = 64
    stage.view_settings.view_transform = "AgX"
    scene.world_color(stage, (.138, .181, .204), strength=.6)
    scene.area_light("Window", (-1.33, -1.58, 2.86), (0, 0, 1.36), studio, 119, 1.58, (1, .91, .815))
    scene.area_light("Sky", (1.95, -.92, 2.02), (0, 0, 1.21), studio, 84, 1.73, (.73, .88, 1))
    scene.area_light("Edge", (.52, .98, 2.1), (0, 0, 1.34), studio, 56, .98, (.79, .91, 1))
    near = scene.camera("Portrait", (-.264, -1.006, 1.565), (0, -.045, 1.474), studio, lens=67)
    scene.camera("Front study", (.074, -1.059, 1.629), (0, -.044, 1.508), studio, lens=73)
    whole = scene.camera("Full length", (-.53, -3.67, 1.14), (0, 0, .86), studio, lens=68)
    if mode == "Shelter":
        stage.camera = near
        scene.camera("Chopsticks", (-.48, -1.13, 1.41), (-.05, -.31, 1.08), studio, lens=49)
    elif mode == "Riverside":
        stage.render.resolution_x, stage.render.resolution_y = 1600, 960
        scene.camera("Playing portrait", (-.405, -.864, 1.494), (.129, -.15, 1.467), studio, lens=58)
        # The right hand wraps towards us. Include the heel of both palms
        # below the tube, leaving space for the raised fingertips.
        scene.camera("Fingering", (.04, -.526, 1.807), (.173, -.216, 1.363), studio, lens=101)
        # The full pin spans 220 mm. Frame the farther scroll and the silk
        # streaming off the nearer one through the whole phrase.
        scene.camera("Hairpin detail", (-.161, -.472, 1.808), (-.038, .008, 1.668), studio, lens=114, roll=.164)
        stage.camera = scene.camera("Phrase", (-.94, -2.27, 1.369), (.05, -.14, 1.179), studio, lens=42)
        stage.camera.data.sensor_fit = "HORIZONTAL"
        stage.camera.data.sensor_width = 36
    elif mode == "Wanqing":
        # An oblique view across the junction of the bangs, ear lock and cap.
        scene.camera("Temple detail", (.51, -.492, 1.684), (.025, -.019, 1.59), studio, lens=92)
        stage.camera = whole
    else:
        raise ValueError(f"Unknown review mode {mode}")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.color_type = "TEXTURE"


def save(path):
    # Keep fitted vertices, bind matrices and animation in their common space.
    # The game applies this same conversion at the scene boundary.
    units = bpy.context.scene.unit_settings
    units.system = "METRIC"
    units.scale_length = METRES_PER_UNIT
    bpy.data.orphans_purge(do_recursive=True)
    require(bpy.ops.file.pack_all() == {"FINISHED"}, "Packing failed")
    index_textures(path.stem)
    halt.if_warned()
    bpy.context.preferences.filepaths.save_version = 0
    result = bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)
    require(result == {"FINISHED"} and path.is_file(), f"Cannot save {path}")


def reopen(master, name):
    """Each performance starts with a fresh armature. Avoid leaking poses or wardrobe across shots."""
    from . import back_hair, occlusion

    require(bpy.ops.wm.open_mainfile(filepath=str(master), load_ui=False, use_scripts=False) == {"FINISHED"},
            f"Cannot load {master.name}")
    bpy.context.scene.name = name
    studio = bpy.data.collections[STUDIO]
    for obj in list(studio.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(studio)
    collection = bpy.data.collections[FIGURE]
    back_hair.release(collection)
    # The other costumes have different folds. SceneKit computes their contact shade in the camera pass.
    for obj in occlusion.receivers(collection):
        attributes = obj.data.attributes
        attributes.remove(attributes[occlusion.ATTRIBUTE])
    rig, = (o for o in collection.objects if o.type == "ARMATURE")
    rig.animation_data_clear()
    for action in bpy.data.actions:
        action.use_fake_user = False
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.view_layer.update()
    return collection, rig
