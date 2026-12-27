"""Reopen the checked-in models without scripts and validate their relative assets."""

import sys
import json
import numpy as np
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from book import MODELS, SITES, WALK, route_file
from hashlib import sha256
from movement import rig
from action_contact import verify_action
from board_contact import verify_hand
from inspections import inspections


def verify(name):
    source = MODELS / (name + ".blend")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    if scene["district"] != name or scene["route"] != sha256(route_file(name).read_bytes()).hexdigest():
        raise ValueError(f"Wrong ground profile in {source}")
    if not scene.camera or not any(ob.type == "MESH" for ob in scene.objects):
        raise ValueError(f"Missing authoring camera or geometry in {source}")
    manifest = json.loads((WALK / (name + ".runtime.json")).read_bytes())
    for a, b in zip(manifest.get("inspections", []), inspections(scene), strict=True):
        if a["note"] != b["note"] or any(
            not np.allclose(a[k], b[k], atol=1.0e-5, rtol=1.0e-6) for k in ("eye", "target", "fieldOfView")
        ):
            raise ValueError(f"{name}: stale close view of {a['note']}")
    baked = manifest.get("motion")
    clip = rig(scene)
    if (baked is None) != (clip is None):
        raise ValueError(f"{name}: animation data missing from one side of the export")
    if clip:

        def compare(a, b):
            return np.allclose(a, b, rtol=1e-6, atol=1e-5)

        if not all(baked[k] == clip[k] for k in ("fps", "still", "radius", "focus")):
            raise ValueError(f"{name}: different action landmark")
        for a, b in zip(baked["tracks"], clip["tracks"], strict=True):
            if (
                a["name"] != b["name"]
                or a.get("appearance") != b.get("appearance")
                or a.get("hemScale") != b.get("hemScale")
                or not compare(a["pivot"], b["pivot"])
                or not compare(a["samples"], b["samples"])
            ):
                raise ValueError(f"{name}: stale joint poses in {a['name']}")
    if name == "arena_final":
        from silver_mask import check

        check(scene, manifest)
    verify_hand(scene, name)
    verify_action(scene, name)
    images = set()
    for material in bpy.data.materials:
        if material.get("scan"):
            tiles = [node.image for node in material.node_tree.nodes if node.type == "TEX_IMAGE"]
            if not tiles:
                raise ValueError(f"Unlinked scan on {name}/{material.name}")
            for image in tiles:
                path = Path(bpy.path.abspath(image.filepath)).resolve()
                if not image.filepath.startswith("//") or path.parent != WALK or not path.is_file():
                    raise ValueError(f"Broken scan on {name}/{material.name}: {path}")
                if min(image.size) < 512:
                    raise ValueError(f"Undecodable scan: {path}")
                images.add(path.name)
    triangles = sum(len(p.data.loop_triangles) for p in scene.objects if p.type == "MESH" and not p.hide_render)
    if not triangles:
        raise ValueError(f"No source triangles in {source}")
    print(f"{name}: {triangles:,} model triangles and {len(images)} relative images", flush=True)


if __name__ == "__main__":
    if not bpy.app.background:
        raise RuntimeError("Run in a separate background Blender process")
    for key in SITES:
        verify(key)
