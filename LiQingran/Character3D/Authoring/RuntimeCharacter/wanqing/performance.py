"""Wardrobe and movement of the first three chapters, sharing a single expressive head."""

import math

import bpy
import numpy as np
from lib import scene
from lib.paths import require
from mathutils import Quaternion, Vector
from surface_image import glaze

from . import (
    damp_hair,
    drapery,
    feather,
    flight_rig,
    gestures,
    knot,
    ravel,
    shelter_sleeve,
    sleeve_fit,
    temple_fall,
)
from .binding import positions
from .fringe import BACK
from .loom import smooth
from .surfaces import Palette

COSTUME = ("innerRobe", "outerRobe")
KNOT = (knot.NAME, "Silhouette Knot")
STANDING = ("Tailored shoe_", "Tailored skirt", "Tailored sheer", "Rolled edge sheer", "Tailored tails", temple_fall.NAME)
SLEEVES = ("Tailored sleeve_", "Rolled edge sleeve_", sleeve_fit.TURN)


def wardrobe(collection, rig, maps):
    """She has not put on the folded clothes yet. Three postures share the bodice and
    expressions. Prefixes on USD meshes select only the parts that change their drape."""
    palette = Palette(maps)
    hemp = palette.mapped("Washed hemp", "RainHemp", roughness=.72)
    lining = palette.mapped("Faded hemp", "RainLining", roughness=.68)
    seam = palette.solid("Worn edge", (.028, .063, .071), roughness=.81)
    repair = (palette.mapped("Pieced hemp", "RainPatch", roughness=.82),
              palette.solid("Darning flax", (.216, .204, .151), roughness=.91))
    caps = {}
    for obj in list(collection.objects):
        if obj.type != "MESH":
            continue
        if obj.name.startswith("Tailored sleeve_"):
            caps[obj.name[-1]] = positions(obj).reshape(-1, shelter_sleeve.COLUMNS, 3)[:shelter_sleeve.CAP_ROWS]
        if obj.name.startswith("Tailored shoe_"):
            # Preserve the standing ankle, stocking and sole weights. She
            # still wears the old shoes, without the brocade or silver.
            obj.name = obj.name.replace("Tailored ", "Flight ")
            for i, material in enumerate(obj.data.materials):
                obj.data.materials[i] = seam if "Sole" in material.name or "backstitch" in obj.name else repair[0]
            if obj.name in ("Flight shoe_L", "Flight shoe_R"):
                flight_rig.separate_stocking(obj, collection)
            continue
        if obj.name in ("Forearms", *KNOT) or obj.name.startswith(SLEEVES + STANDING) or obj.get("group") == "ornaments":
            bpy.data.objects.remove(obj, do_unlink=True)
        elif obj.get("group") in COSTUME:
            for i, material in enumerate(obj.data.materials):
                if material.name in ("Silk Moon", "Silk Reed", "Silk River", "Silk Ink"):
                    obj.data.materials[i] = hemp
                elif material.name == "Silk Mist":
                    obj.data.materials[i] = lining
                elif material.name in ("Silk Peacock", "Corded rim"):
                    obj.data.materials[i] = seam
            if obj.name not in ("Tailored shirt", "Tailored robe", "Lapel shirt", "Lapel robe"):
                obj.name = "Supper " + obj.name
    flight_rig.overskirt(collection, rig, hemp, seam)
    gestures.attach(drapery.lap(collection, hemp), rig, "root")
    skirts = [drapery.seated_skirt(collection, hemp, repair, hidden=hidden) for hidden in (False, True)]
    # The same injury stays fixed on the skin while the surrounding cloth settles.
    tone, roughness, relief = ravel.knee_skin(np.mean([skirt.light for skirt in skirts], axis=0))
    knee = glaze(ravel.KNEE, tone, roughness, height=relief, repeat=False)
    for skirt in skirts:
        scene.assign(skirt.knee, bpy.data.materials[knee])
        for part in (skirt.cloth, skirt.repair, skirt.knee):
            gestures.attach(part, rig, "root")
    damp_hair.attach(collection, rig, bpy.data.materials["Guard hairs"])
    lay_hair(collection)
    gestures.hands(rig, collection, [hemp, lining, seam], caps, repair)
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.data.name = obj.name
            require(obj.parent == rig, f"Unbound stage part {obj.name}")
    bpy.context.view_layer.update()


def lay_hair(collection):
    """Lay the long hair on its side, preserving the order of the layers under compression."""
    rear = [collection.objects[name] for name in BACK]
    left = min(positions(obj)[:, 0].min() for obj in rear)
    for obj in rear:
        laid = obj.copy()
        laid.data = obj.data.copy()
        collection.objects.link(laid)
        laid.name = "Bed " + obj.name
        obj.name = "Upright " + obj.name
        points = positions(laid)
        drop = np.clip((1.514 - points[:, 2]) / .434, 0, 1)
        # The last portion of the locks rests on the floor while the head can turn.
        # Transfer those points to the stationary root, easing out the movement.
        share = smooth(.21, .52, drop)
        laid.vertex_groups.clear()
        for bone, weights in (("root", share), ("head", 1 - share)):
            group = laid.vertex_groups.new(name=bone)
            rigid = np.flatnonzero(weights == 1)
            group.add(rigid.tolist(), 1.0, "REPLACE")
            for i in np.flatnonzero((weights > 0) & (weights < 1)):
                group.add([int(i)], weights[i], "REPLACE")
        # Gravity acts towards -X. Retain a quarter of the shared stack's thickness
        # on the floor. Ease into contact over half a course of the inner veil
        # (about 20 mm) so either diagonal can support the turn into the planks.
        layer = .0005 + .25 * (points[:, 0] - left)
        drapery.settle(points, .42 * drop ** 1.52, margin=layer, loft=.020)
        feather.draped(laid, points)


def move(rig):
    """A four-second breath, a small movement of the chopsticks and a head turn towards the listener."""
    stage = bpy.context.scene
    stage.render.fps = 24
    stage.frame_start = 1
    stage.frame_end = 97
    axes = {"pitch": (1, 0, 0), "yaw": (0, 0, 1), "tilt": (0, 1, 0)}

    def angle(name, tick, **components):
        bone = rig.pose.bones[name]
        rest = bone.bone.matrix_local.to_quaternion()
        rotation = Quaternion()
        for key, value in components.items():
            rotation = rotation @ Quaternion(Vector(axes[key]), value)
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = rest.inverted() @ rotation @ rest
        bone.keyframe_insert(data_path="rotation_quaternion", frame=tick, group=name)

    for frame in range(1, stage.frame_end + 1, 4):
        time = math.tau * (frame - 1) / 96
        rise = .5 * (1 - math.cos(time))
        lift = rise ** 2
        angle("chest", frame, pitch=.014 - .01 * rise)
        angle("neck", frame, pitch=.046 - .045 * rise)
        angle("head", frame, pitch=.025 * math.sin(time), yaw=-.012 + .077 * math.sin(time), tilt=.048 - .022 * rise)
        angle("forearm_R", frame, pitch=-.17 * lift, tilt=-.034 * lift)
        angle("forearm_L", frame, pitch=-.02 * rise)
    for obj in stage.objects:
        if obj.type != "MESH" or not obj.data.shape_keys:
            continue
        keys = obj.data.shape_keys.key_blocks
        for key in keys:
            key.value = 0.
        if "Blink" in keys:
            for frame, value in ((1, 0), (28, 0), (30, 1), (31, 1), (34, 0), (97, 0)):
                keys["Blink"].value = value
                keys["Blink"].keyframe_insert(data_path="value", frame=frame)
    stage.frame_set(1)
