"""Build the game's smooth shading for the held instrument pose.

Blender can recompute normals on the deformed mesh. A GPU skin instead transforms a fixed
normal with each joint. Taking that normal from the contorted bind pose lights the gradient
of the skin weights, particularly across the inside of the raised elbow and the thumb.
"""

import bpy
import numpy as np

from . import yoke
from .binding import mesh_weights
from .geometry import unit

FITTED = (*yoke.LAYERS, "Falling outer sleeve R", "Falling outer sleeve L", "Playing hand R", "Playing hand L")


def samples(mesh, graph):
    """Each fan on these continuous, smooth surfaces is represented by its geometric vertex normal."""
    active = mesh.evaluated_get(graph)
    normals = np.empty((len(active.data.vertices), 3), np.float32)
    active.data.vertices.foreach_get("normal", normals.ravel())
    return normals


def prepare(stage, frames):
    """Fit in pose space, preserving the editable Blender normals and the facial morph atlas."""
    surfaces = [stage.objects[name] for name in FITTED]
    influences = {obj: mesh_weights(obj) for obj in surfaces}
    series = {obj: [] for obj in surfaces}
    original = stage.frame_current
    try:
        for frame in frames:
            stage.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            for obj in surfaces:
                bones = [obj.parent.pose.bones[group.name] for group in obj.vertex_groups]
                rotations = np.array([np.asarray(b.matrix @ b.bone.matrix_local.inverted())[:3, :3] for b in bones])
                blended = np.einsum("nk,kij->nij", influences[obj], rotations)
                current = samples(obj, graph)
                candidate = np.linalg.solve(blended, current[:, :, None])[:, :, 0]
                series[obj].append(unit(candidate))
    finally:
        stage.frame_set(original)
    # Balance the two ends of the motion of each point independently. The instrument
    # is held still for much longer than the fingers are raised.
    fitted = {}
    for obj, poses in series.items():
        directions = np.stack(poses)
        indices = np.arange(directions.shape[1])
        first = np.einsum("tni,ni->tn", directions, directions[0]).argmin(axis=0)
        far = directions[first, indices]
        opposite = np.einsum("tni,ni->tn", directions, far).argmin(axis=0)
        fitted[obj.name.replace(" ", "_")] = unit(far + directions[opposite, indices]).astype(np.float32)
    return fitted
