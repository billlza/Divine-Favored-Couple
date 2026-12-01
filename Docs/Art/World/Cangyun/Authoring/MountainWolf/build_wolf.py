"""Fit the CC0 grey wolf in metres, sculpt its gait, then export the saved Blender mesh."""

import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
MODEL = HERE / "MountainWolf.blend"
OUTPUT = ROOT / "Sources/DivineFavoredCoupleApp/Resources/ArenaWolf"
SHAPES = ("Stride left", "Stride right", "Alert breath", "Lunge")


def ease(low, high, v):
    t = min(1, max(0, (v - low) / (high - low)))
    return t * t * (3 - 2 * t)


def model():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.import_scene.gltf(filepath=str(HERE / "grey-wolf.glb"))
    obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    obj.name = "苍云山狼 · 山灰冬毛"
    mesh = obj.data
    matrix = obj.matrix_world.copy()
    coords = [matrix @ v.co for v in mesh.vertices]
    lo, hi = min(v.z for v in coords), max(v.z for v in coords)
    scale = 1.07 / (hi - lo)
    obj.matrix_world.identity()
    for vertex, p in zip(mesh.vertices, coords):
        vertex.co = Vector((p.x, p.y, p.z - lo)) * scale
    mesh.update()
    obj.shape_key_add(name="Basis")
    for name in SHAPES:
        key = obj.shape_key_add(name=name)
        for i, v in enumerate(mesh.vertices):
            x, y, z = v.co
            head = ease(0.11, 0.40, -y) * ease(0.48, 0.83, z)
            tail = ease(0.31, 0.62, y)
            side = 1 if x >= 0 else -1
            fore = -y > 0.03
            standing = 1 - ease(0.15, 0.61, z)
            # The hanging tail is behind the hocks; isolate it from the rear feet.
            leg = standing * (1 - tail * ease(0.11, 0.27, z))
            if name.startswith("Stride"):
                sign = 1 if name == SHAPES[0] else -1
                phase = sign * side * (1 if fore else -1)
                delta = Vector((0.010 * side * leg, -phase * 0.20 * leg, 0.077 * max(0, phase) * leg))
                delta.x += sign * 0.089 * tail
                delta.z += head * sign * 0.012
            elif name == "Alert breath":
                delta = Vector(
                    (
                        x * 0.035 * ease(0.31, 0.65, z),
                        -0.013 * head,
                        0.027 * head + 0.015 * ease(0.38, 0.67, z),
                    )
                )
                delta.x += tail * 0.065
            else:
                delta = Vector(
                    (
                        head * 0.015,
                        -0.18 * head - 0.052 * ease(0.36, 0.73, z),
                        -0.10 * head + 0.025 * tail,
                    )
                )
            key.data[i].co = v.co + delta
    keys = mesh.shape_keys.key_blocks
    for frame, a, b, alert, lung in [
        (1, 0, 0, 0.3, 0),
        (7, 1, 0, 0.75, 0),
        (13, 0, 0, 0.4, 0),
        (19, 0, 1, 0.7, 0),
        (25, 0, 0, 0.3, 0),
        (32, 0, 0, 0.8, 0),
        (39, 0, 0, 0.4, 1),
        (48, 0, 0, 0.3, 0),
    ]:
        for k, value in zip(SHAPES, (a, b, alert, lung)):
            keys[k].value = value
            keys[k].keyframe_insert(data_path="value", frame=frame)
    scene = bpy.context.scene
    scene.frame_end = 48
    scene.render.fps = 30
    scene.frame_set(1)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL), compress=True)


def bake():
    bpy.ops.wm.open_mainfile(filepath=str(MODEL), load_ui=False, use_scripts=False)
    obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    mesh = obj.data
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active
    keys = mesh.shape_keys.key_blocks

    def axis(v):
        return (-v.x, v.z, v.y)  # game faces -Z

    vertex, idx, records = {}, [], []
    for tri in mesh.loop_triangles:
        for loop in tri.loops:
            i = mesh.loops[loop].vertex_index
            v = mesh.vertices[i]
            u, t = uv.uv[loop].vector
            n = mesh.corner_normals[loop].vector
            shifts = [axis(keys[k].data[i].co - keys["Basis"].data[i].co) for k in SHAPES]
            record = struct.pack(
                "<24f",
                *axis(keys["Basis"].data[i].co),
                1,
                *axis(n),
                0,
                *shifts[0],
                u,
                *shifts[1],
                1 - t,
                *shifts[2],
                0,
                *shifts[3],
                0,
            )
            if record not in vertex:
                vertex[record] = len(records)
                records.append(record)
            idx.append(vertex[record])
    OUTPUT.mkdir(exist_ok=True, parents=True)

    def put(name, data):
        (OUTPUT / name).write_bytes(data)
        return {"path": name, "sizeBytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    def plate(label):
        im = next(
            im for im in bpy.data.images if im.name.split(".")[0].lower() == label and im.packed_file
        )
        data = im.packed_file.data
        assert data[:2] == bytes.fromhex("ffd8")
        return put("mountain_wolf_" + label + ".jpg", data)

    doc = {
        "version": 1,
        "sourceSHA256": hashlib.sha256(MODEL.read_bytes()).hexdigest(),
        "vertexCount": len(records),
        "indexCount": len(idx),
        "mesh": put(
            "mountain_wolf.mesh", b"".join(records) + struct.pack("<" + str(len(idx)) + "I", *idx)
        ),
        "albedo": plate("diffuse"),
        "normal": plate("normal"),
        "orm": plate("orm"),
    }
    (OUTPUT / "mountain_wolf.json").write_text(json.dumps(doc, indent=2) + "\n")
    print("BAKED WOLF", len(records), "vertices", len(idx) // 3, "triangles")


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1]
    {"model": model, "bake": bake}[mode]()
