"""Anatomical hands in the Wanqing postures. Measurements are in the actor's bind frame."""

from dataclasses import dataclass

import bpy
import numpy as np
import wanqing_chopsticks
from hand_anatomy import fit_phalanges, pose_hand
from hand_material import skin
from hand_surface import PIGMENT, SIZE, fields
from hand_topology import hand_source
from lib.paths import require
from mathutils import Vector
from surface_image import tile
from wanqing_rice import mouthful
from workshop import MAT

from . import flight_rig, ravel
from .drapery import SLEEVE_COLUMNS, SLEEVE_ROWS, sleeve
from .geometry import bend, unit
from .table_hands import TABLE, Drawing

HAND_SCALE = .814


@dataclass(frozen=True)
class Gesture:
    wrist: np.ndarray
    elbow: np.ndarray
    axes: np.ndarray
    targets: np.ndarray
    sticks: tuple = ()


def palm(side, forward, toward):
    """Align palm normal to 'toward', then the fingers. The right hand is mirrored once."""
    long = unit(np.asarray(forward))
    into = unit(toward - long * np.dot(long, toward))
    right = 1 if side == "L" else -1
    width = right * np.cross(long, into)
    return np.stack((width, long, into))


def fit_elbow(rig, side, shoulder, wrist, guide):
    upper = rig.data.bones["upperarm_" + side].length
    lower = rig.data.bones["forearm_" + side].length
    joint = bend(Vector(shoulder), Vector(wrist), Vector(guide) - Vector(shoulder), upper, lower)
    return np.array(joint)


def rest(rig, side, label, fingers):
    sign = 1 if side == "L" else -1
    if label == "Bed" and side == "R":
        # Keep the palm flush with the rounded cheek. The forearm, cuff and
        # fingertips follow this common wrist before the head turn is applied.
        wrist = np.array([-.117936, -.12927, 1.427994])
        shoulder = np.array([-.153, .022, 1.318])
        pole = np.array([-.252, -.238, 1.175])
        axes = palm(side, (.167, .362, .94), (1, -.05, -.29))
    elif label == "Bed":
        wrist = np.array([.013, -.424, 1.167])
        shoulder = np.array([.153, -.085, 1.31])
        pole = np.array([.235, -.28, 1.175])
        axes = palm(side, (-1, -.13, -.19), (0, 1, 0))
    elif label == "Rinse":
        # Kneeling behind the low tub. Reach past each side of the raised
        # knee, the injured wrist beside the platter and the other at the rim.
        shoulder = np.array(flight_rig.SHOULDER) * (sign, 1, 1)
        pole = np.array([.428 * sign, -.24, 1.214])
        if side == "R":
            wrist = np.array([-.148, -.52095, 1.461])
            axes = palm(side, (.281, -.96, -.031), (.55, .16, -.82))
        else:
            wrist = np.array([.155, -.491, 1.454])
            axes = palm(side, (-.30, -.94, -.23), (-.57, .23, -.81))
    elif label == "Storm":
        z = 1.136 if side == "L" else 1.234
        # The upper hand rests on the high knee and the lower touches the projecting front pleat.
        wrist = np.array([sign * .046, -.405 if side == "L" else -.376, z])
        shoulder = np.array(flight_rig.SHOULDER) * (sign, 1, 1)
        pole = np.array([.240 * sign, -.294, z + (.030 if side == "L" else -.038)])
        axes = palm(side, (-sign, .405, -.21), (0, 1, 0))
    else:
        raise ValueError(f"Unknown resting hand {label}")
    elbow = fit_elbow(rig, side, shoulder, wrist, pole)
    guide = fingers[:, 1:].copy()
    t = np.arange(1, 4)[None, :] / 3
    guide[:, :, 2] += t ** 2 * np.array([.011, .038, .038, .038, .038])[:, None]
    guide[:, :, 0] -= t * .39 * fingers[:, -1:, 0]
    guide[:, :, 1] -= t ** 2 * np.array([.001, .017, .017, .017, .017])[:, None]
    return Gesture(wrist, elbow, axes, wrist + fit_phalanges(fingers, guide) @ axes)


def table_gesture(rig, side, label, drawing: Drawing, fingers):
    wrist = np.asarray(drawing.wrist) * .001
    sign = 1 if side == "L" else -1
    shoulder = (.153 * sign, -.026, 1.344)
    if label == "Taking":
        shoulder = (.153, -.090, 1.302) if side == "L" else (-.156, -.057, 1.312)
    elbow = fit_elbow(rig, side, shoulder, wrist, np.asarray(drawing.elbow) * .001)
    axes = palm(side, drawing.forward, drawing.palm_normal)
    local = fit_phalanges(fingers, np.asarray(drawing.fingers) * .001)
    sticks = tuple(wrist + np.asarray(ends) * .001 @ axes for ends in drawing.sticks)
    return Gesture(wrist, elbow, axes, wrist + local @ axes, sticks)


def attach(obj, rig, name):
    """Bind an entire tailored part to a bone in its existing rest space."""
    require(name in rig.data.bones and obj.parent is None, f"Invalid binding for {obj.name} on {name}")
    obj.parent = rig
    group = obj.vertex_groups.new(name=name)
    group.add(list(range(len(obj.data.vertices))), 1, "REPLACE")
    mod = obj.modifiers.new("Fitted to pose", "ARMATURE")
    mod.object = rig
    if len(obj.modifiers) > 1:
        bpy.context.view_layer.objects.active = obj
        require("FINISHED" in bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0), f"Cannot bind {obj.name}")


def bind_sleeve(part, rig, bone, rows):
    """Use the same interpolant for the cut panels and every stitch on their surface."""
    if bone == "chest":
        attach(part, rig, bone)
        return
    require(len(part.data.vertices) == len(rows), f"Lost sleeve coordinates for {part.name}")
    part.parent = rig
    upper = part.vertex_groups.new(name="chest")
    lower = part.vertex_groups.new(name=bone)
    t = rows / (SLEEVE_ROWS - 1)
    weights = np.clip((t - .58) / .38 if bone == "head" else (t - .26) / .39, 0, 1)
    for weight in np.unique(weights):
        indices = np.flatnonzero(weights == weight).tolist()
        if weight < 1:
            upper.add(indices, 1 - weight, "REPLACE")
        if weight > 0:
            lower.add(indices, weight, "REPLACE")
    part.modifiers.new("Elbow and shoulder", "ARMATURE").object = rig


def injured_wrist(source):
    """Only the right wrist in the shelter carries this pigment. Keep the shared palm relief."""
    material = MAT["QingranHand skin"].copy()
    material.name = ravel.WRIST
    bs = material.node_tree.nodes["Principled BSDF"]
    colour, = bs.inputs["Base Color"].links
    require(colour.from_node.image.name == "QingranHandPalm.png", "Missing palm pigment")
    surface = fields(source, PIGMENT["QingranHand"], SIZE, tint=ravel.wrist)
    colour.from_node.image = tile(ravel.WRIST_DYE, surface[:, :, :3])
    return material


def hands(rig, collection, cloths, caps, repair):
    source = hand_source()
    skin(source, "QingranHand")
    wrist = injured_wrist(source)
    wanqing_chopsticks.finishes()
    chain = source[2] * HAND_SCALE
    for label in ("Await", "Taking", "Storm", "Bed", "Rinse"):
        for side in ("R", "L"):
            drawing = TABLE.get((label, side))
            pose = table_gesture(rig, side, label, drawing, chain) if drawing else rest(rig, side, label, chain)
            bag, cuff, patch, rows = sleeve(collection, cloths, label, side, pose.wrist, pose.elbow, caps[side], repair)
            # Both hands travel with the chest during the salute. One hand steadies the bowl in
            # world space during the lift. The lower hand under the bed moves with her cheek.
            if label == "Taking":
                bone = "forearm_R" if side == "R" else "root"
            elif label == "Rinse":
                flight_rig.sleeve_controls(rig, side, pose)
                bone = "Brace_" + side
            elif label == "Bed" and side == "R":
                bone = "head"
            else:
                bone = "chest"
            courses = np.arange(len(bag.data.vertices)) // SLEEVE_COLUMNS
            for part, stations in ((bag, courses), (patch, rows)):
                if label == "Rinse":
                    flight_rig.sleeve(part, rig, side, stations)
                else:
                    bind_sleeve(part, rig, bone, stations)
            attach(cuff, rig, bone)
            before = set(bpy.context.scene.objects)
            press = None
            if label == "Storm" and side == "R":
                press = ravel.reach_into_cuff(pose.wrist, pose.elbow)
            palm, original = pose_hand(f"{label} hand {side}", None, source, pose.wrist, pose.axes, pose.targets,
                                       "QingranHand", HAND_SCALE, elbow=pose.elbow, levels=1, skinned=True, press=press)
            if side == "R":
                palm.data.materials[0] = wrist
            if pose.sticks:
                mouthful(pose.sticks)
            for index, (a, b) in enumerate(pose.sticks):
                wanqing_chopsticks.make(f"HeldChopstick{index}", f"HeldChopstickInlay{index}", a, b)
            for obj in sorted(set(bpy.context.scene.objects) - before, key=lambda part: part.name):
                if label != "Rinse":
                    attach(obj, rig, bone)
                elif obj == palm:
                    flight_rig.hand(palm, rig, side, original)
                else:
                    require(obj.name.startswith(palm.name + " nail "), f"Unknown wash attachment {obj.name}")
                    attach(obj, rig, ("Thumb_" if obj.name.endswith(" 0") else "Knuckles_") + side)


def verify_grip():
    """Check the smoothed hand, nails and chopsticks at rest and through the lift, in the exported pose."""
    from mathutils.bvhtree import BVHTree

    stage = bpy.context.scene
    original = stage.frame_current
    try:
        for frame in (1, 25, 49, 73, 97):
            stage.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            palm_parts = [o for o in stage.objects if o.name.startswith("Taking hand R")]
            require(len(palm_parts) == 6, "The gripping hand and all five nails must be present")
            hand = BVHTree.FromObject(stage.objects["Taking hand R"], graph)
            sticks = [stage.objects["HeldChopstick" + str(i)] for i in range(2)]
            meshes = [BVHTree.FromObject(obj, graph) for obj in sticks]
            require(not meshes[0].overlap(meshes[1]), f"Crossed chopsticks at frame {frame}")
            for part in palm_parts:
                surface = BVHTree.FromObject(part, graph)
                for mesh in meshes:
                    require(not surface.overlap(mesh), f"Chopstick intersects {part.name} at frame {frame}")
            for obj in sticks:
                vertices = np.asarray([v.co[:] for v in obj.evaluated_get(graph).data.vertices])
                a, _, b = vertices.reshape(3, 16, 3).mean(axis=1)
                require(abs(np.linalg.norm(a - b) - .26) < .00001, "Chopstick length changed")
                t = np.linspace(.03125, .5625, 137)
                radii = np.interp(t, [0, .17, 1], [.004, .0036, .0021])
                clearance = []
                for point, radius in zip(a + t[:, None] * (b - a), radii):
                    point = Vector(point)
                    hit, normal, _, distance = hand.find_nearest(point)
                    clearance.append(np.copysign(distance, (point - hit).dot(normal)) - radius)
                first = np.argmin(clearance[:66])
                second = 67 + np.argmin(clearance[67:])
                require((t[second] - t[first]) * .26 > .028, f"Only one contact on {obj.name} at frame {frame}")
                require(min(clearance) >= 0 and max(min(clearance[:66]), min(clearance[67:])) < .0005,
                        f"{obj.name} lost its two contacts at frame {frame}: closest margin {min(clearance)} m")
                print(f"Contact at frame {frame}, {obj.name}: palm {min(clearance[:66]) * 1000:.3f} mm, "
                      f"fingers {min(clearance[67:]) * 1000:.3f} mm")
    finally:
        stage.frame_set(original)
