"""Contact measurements on the animated Blender mesh, before triangulation."""

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

# Heights are absolute, in Blender Z-up metres. The top of the thin ruling
# and upper pole of the black stone are measured separately from the wood.
PLAYS = {
    "peach_isle": (26.103, 4.319 + 0.838, (3.256,)),
    "cloud_kiosk": (20.49, 7.84 + 0.838, (0.673, 1.157, 3.196)),
}


def vertices(obj, material="tanned"):
    mesh = obj.data
    palm = {slot.material_index for slot in mesh.polygons if mesh.materials[slot.material_index].name == material}
    active = {i for face in mesh.polygons if face.material_index in palm for i in face.vertices}
    if not active:
        raise ValueError(f"No palm vertices on {obj.name}")
    return np.asarray([(*mesh.vertices[i].co, 1.0) for i in sorted(active)])


def distances(scene, name):
    y, z, hits = PLAYS[name]
    (wrist,) = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.endswith("cuff 1")]
    hand = vertices(wrist)
    (board,) = [obj for obj in scene.objects if obj.name.startswith("The long game |")]
    tree = BVHTree.FromObject(board, bpy.context.evaluated_depsgraph_get())
    board_inverse = np.linalg.inv(np.asarray(board.matrix_world))
    if not np.allclose(board_inverse, np.eye(4)):
        raise ValueError(f"{name}: expected a board in the authored world frame")
    if name == "peach_isle":
        piece = BVHTree.FromObject(scene.objects["Guixu | black stone"], bpy.context.evaluated_depsgraph_get())
    samples = []
    try:
        for frame in range(1, scene.frame_end + 1):
            scene.frame_set(frame)
            pts = (hand @ np.asarray(wrist.matrix_world).T)[:, :3]
            inside = (np.abs(pts[:, 0]) < 0.367) & (np.abs(pts[:, 1] - y) < 0.3685)

            def clearance(point):
                u, v, h = point
                hit = tree.ray_cast((u, v, z + 0.3), (0, 0, -1), 0.54)[0]
                if hit is None:
                    raise ValueError(f"Missing top at {point}")
                return h - hit.z

            wood = min((clearance(pt) for pt in pts[inside]), default=np.inf)
            if name == "peach_isle":
                stone = scene.objects["Guixu | black stone"]
                # Cast on the real biconvex stone, in the moving hand frame.
                local = np.linalg.inv(np.asarray(stone.matrix_world))
                samplespace = hand @ np.asarray(wrist.matrix_world).T @ local.T
                near = (samplespace[:, 0] + 9 * 0.0364) ** 2 + (samplespace[:, 1] - y - 4 * 0.0364) ** 2 < 0.0167**2
                target = np.inf
                for u, v, h, _ in samplespace[near]:
                    hit = piece.ray_cast((u, v, z + 0.21), (0, 0, -1), 0.38)[0]
                    if hit is not None:
                        target = min(target, h - hit.z)
            else:
                target = wood
            samples.append((wood, target))
    finally:
        scene.frame_set(scene["chapter_still"])
    return np.asarray(samples), [round(t * scene.render.fps) for t in hits]


def verify_hand(scene, name):
    if name not in PLAYS:
        return
    samples, ticks = distances(scene, name)
    gap = samples[ticks, 1]
    print(f"{name}: board clearance {samples[:, 0].min() * 1000:.2f} mm, fingertip contact in mm {gap * 1000}")
    if np.min(samples[:, 0]) < -0.0002 or np.min(samples[:, 1]) < -0.0003 or not (np.abs(gap) < 0.00075).all():
        raise ValueError(f"{name}: fingers miss or cross the receiving surface")
