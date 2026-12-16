"""Share the eyelid relief between Blender's action slots and the exported UsdSkel samples."""

from itertools import pairwise

import numpy as np
from bpy_extras.anim_utils import action_get_channelbag_for_slot
from lib.paths import require
from pxr import UsdGeom, UsdSkel, Vt

from . import lid_arc
from .expression import FACE, LASHES

SURFACES = (FACE, *LASHES)


def channel(mesh, key):
    data = mesh.data.shape_keys
    animation = data.animation_data
    bag = action_get_channelbag_for_slot(animation.action, animation.action_slot)
    path = data.key_blocks[key].path_from_id("value")
    curves = [f for f in bag.fcurves if f.data_path == path]
    require(len(curves) == 1, f"Missing or duplicate {key} on {mesh.name}")
    return curves[0]


def animate(scene):
    """Bake the arc into the editable action, without scripted drivers or additional bones."""
    for name in SURFACES:
        mesh = scene.objects[name]
        blink = channel(mesh, "Blink")
        data = mesh.data.shape_keys.animation_data
        bag = action_get_channelbag_for_slot(data.action, data.action_slot)
        path = mesh.data.shape_keys.key_blocks["LidArc"].path_from_id("value")
        require(not any(f.data_path == path for f in bag.fcurves), f"Duplicate arc on {name}")
        curve = bag.fcurves.new(path)
        times = [float(scene.frame_start)]
        for frame in range(scene.frame_start, scene.frame_end):
            # The Blender curve can turn back between adjacent frame numbers,
            # particularly where the 95-frame breath was retimed to four seconds.
            samples = [blink.evaluate(frame + t) for t in (0., .25, .5, .75, 1.)]
            count = 16 if np.ptp(samples) > .0005 else 1
            times.extend(frame + step / count for step in range(1, count + 1))
        curve.keyframe_points.add(len(times))
        for point, time in zip(curve.keyframe_points, times, strict=True):
            point.co = time, lid_arc.weight(blink.evaluate(time))
            point.interpolation = "LINEAR"
        curve.update()
    scene.frame_set(scene.frame_start)


def tracks(stage):
    """Resolve local names through the mesh bindings. USD assigns different tokens to the lash rows."""
    clip, = (UsdSkel.Animation(p) for p in stage.Traverse() if p.IsA(UsdSkel.Animation))
    slots = list(clip.GetBlendShapesAttr().Get())
    wanted = {name.replace(" ", "_") for name in SURFACES}
    indices = {}
    for prim in stage.Traverse():
        name = prim.GetName()
        if name not in wanted or not prim.IsA(UsdGeom.Mesh):
            continue
        binding = UsdSkel.BindingAPI(prim)
        tokens = binding.GetBlendShapesAttr().Get()
        targets = binding.GetBlendShapeTargetsRel().GetTargets()
        local = {p.name: slots.index(t) for p, t in zip(targets, tokens, strict=True)}
        require(name not in indices and {"Blink", "LidArc"} <= local.keys(), f"Invalid blink channels for {name}")
        indices[name] = local["Blink"], local["LidArc"]
    require(set(indices) == wanted and len(set(np.ravel(list(indices.values())))) == 6, "Missing lid or lash tracks")
    return clip, np.asarray(list(indices.values())).T


def order_clip(clip):
    """Reorder names and values together. Keep every time code and the default sample, if authored."""
    names = clip.GetBlendShapesAttr()
    tokens = list(names.Get())
    weights = clip.GetBlendShapeWeightsAttr()
    times = weights.GetTimeSamples()
    default = weights.Get()
    if default is not None:
        from pxr import Usd
        times.append(Usd.TimeCode.Default())
    values = np.asarray([weights.Get(t) for t in times], dtype=np.float32)
    order = lid_arc.channel_order(tokens, values)
    require(names.Set([tokens[i] for i in order]), "Could not set expression order")
    for time, data in zip(times, values, strict=True):
        require(weights.Set(Vt.FloatArray.FromNumpy(data[order]), time), f"Missing expression sample at {time}")
    inverse = [list(names.Get()).index(token) for token in tokens]
    stored = np.asarray([weights.Get(t) for t in times])
    require(np.array_equal(stored[:, inverse], values), "Expression order changed the performance")


def resample(stage):
    """USD records whole frames. A half-closed eye also needs its relief *between* frames."""
    clip, (blinks, arcs) = tracks(stage)
    channel = clip.GetBlendShapeWeightsAttr()
    times = channel.GetTimeSamples()
    require(times == list(range(1, int(stage.GetEndTimeCode()) + 1)), "Unexpected blink sampling period")
    values = np.array([channel.Get(t) for t in times])
    closure = values[:, blinks]
    require(np.isfinite(values).all() and np.allclose(closure, closure[:, :1], atol=1.e-6) and
            np.allclose(values[:, arcs], lid_arc.weight(closure), atol=2.e-5), "Mismatched lid motion before interpolation")
    for time, (start, end) in zip(times[:-1], pairwise(values), strict=True):
        steps = lid_arc.segments(start[blinks[0]], end[blinks[0]])
        for step in range(1, steps):
            t = step / steps
            frame = start + t * (end - start)
            frame[arcs] = lid_arc.weight(frame[blinks])
            require(channel.Set(Vt.FloatArray.FromNumpy(frame.astype(np.float32)), time + t), f"Missing subframe at {time + t}")
    order_clip(clip)
