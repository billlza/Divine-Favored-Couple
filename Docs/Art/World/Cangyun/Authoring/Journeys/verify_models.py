"""Reopen the checked-in models without scripts and validate their relative assets."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from book import MODELS, SITES, WALK, route_file
from hashlib import sha256


def verify(name):
    source = MODELS / (name + ".blend")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    if scene["district"] != name or scene["route"] != sha256(route_file(name).read_bytes()).hexdigest():
        raise ValueError(f"Wrong ground profile in {source}")
    if not scene.camera or not any(ob.type == "MESH" for ob in scene.objects):
        raise ValueError(f"Missing authoring camera or geometry in {source}")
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
