"""The look-development stage's studio in Blender: the portrait light (``lib/lighting.py``), and the sky and the view
transform it is seen under, as every stage that shows the head under it lights her (``stages/s30_lookdev.py``,
``stages/s40_review.py``, ``stages/s41_bake_parity.py``, ``stages/s62_hair_review.py``); and the full-length light
under the same sky and view transform, for pictures of the whole of her. A module of its own, so that the stages that
light nothing, the bake's among them, are not made from the light. Import only inside Blender.
"""
import math

import bpy

from . import lighting
from . import scene as stage
from .paths import require


def turntable(scene, view, rig, focus, frames, directory):
    """Render a full turn into ``directory`` as numbered frames.

    The camera and the lights go round the head together, so the lighting stays put. Once the turn is rendered they stand
    where they stood before it, on their own, the turn's pivot is gone and the scene keeps its data between renders as it
    did: nothing rendered after the turn depends on what it did.

    Frames left there by an earlier, longer turn are removed first, or a film made from the folder would play them on.
    """
    for stale in directory.glob("[0-9][0-9][0-9][0-9].png"):
        stale.unlink()
    turned = [view] + [obj for obj in rig.objects if obj.type == "LIGHT"]
    require(all(obj.parent is None for obj in turned), "The turntable's camera and lights stand on their own before it turns them")
    persistent = scene.render.use_persistent_data
    pivot = bpy.data.objects.new("Turntable", None)
    rig.objects.link(pivot)
    pivot.location = focus
    bpy.context.view_layer.update()
    # Each keeps its own place, its location and rotation, which the pivot's inverse, as it stood, takes it back to; once
    # it is parented to nothing again, which clears that inverse as every change of parent does (Blender's
    # ED_object_parent), it stands where it stood, to the last bit. The inverse is set after the parent for that reason.
    for obj in turned:
        obj.parent = pivot
        obj.matrix_parent_inverse = pivot.matrix_world.inverted()
    scene.render.use_persistent_data = True
    for frame in range(frames):
        pivot.rotation_euler[2] = 2.0 * math.pi * frame / frames
        stage.render(scene, view, directory / f"{frame + 1:04d}.png")
    for obj in turned:
        obj.parent = None
    bpy.data.objects.remove(pivot)
    scene.render.use_persistent_data = persistent
    bpy.context.view_layer.update()


def light(scene, destination, focus, key_side):
    """The portrait light (``lighting.portrait``) about ``focus``, with its key on the subject's ``key_side``, under a dim
    grey sky, seen through the AgX view transform."""
    _lit(scene, destination, focus, lighting.portrait(key_side))


def light_full_length(scene, destination, face, key_side):
    """The full-length light (``lighting.full_length``) about ``face``, the point the head's cameras frame, with its key
    on the subject's ``key_side``, under the portrait light's sky and view transform: her face is lit as ``light`` lights
    it, and the rest of her down to her soles."""
    _lit(scene, destination, face, lighting.full_length(key_side))


def _lit(scene, destination, about, lights):
    """``lights`` (``lighting.Light``) made in ``destination``, each aimed at ``about`` from its offset, under a dim grey
    sky, seen through the AgX view transform."""
    stage.world_color(scene, (0.20, 0.20, 0.21), strength=0.45)
    for made_light in lights:
        made = stage.area_light(made_light.name, about + made_light.offset, about, destination, power=made_light.power,
                                size=made_light.size, color=made_light.color)
        made.visible_glossy = made_light.glossy
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
