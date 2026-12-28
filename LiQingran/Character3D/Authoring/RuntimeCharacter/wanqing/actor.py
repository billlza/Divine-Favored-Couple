"""One dressed mesh for the native renderer and the animated Wanqing scene."""

import json
import shutil

import bpy
from export_character import VertexLayout, digest, write_manifest, write_payload
from lib.paths import require
from wanqing_layout import FIGURE

from . import back_hair, costume, occlusion, portrait, sidelocks, silver, walking
from .binding import Binding
from .loom import TRAVEL_DYES
from .surfaces import Palette, travel_maps
from .validation import verify_walk_edit


def assemble(source, fitting, maps, resources):
    """Build in a disposable background file. Only the named figure's renderable parts are retained."""
    objects = fitting.objects
    collection = bpy.data.collections.new(FIGURE)
    bpy.context.scene.collection.children.link(collection)
    binding = Binding.create(collection, source, resources / "liqingran.rig.json")
    palette = Palette(maps)
    materials = palette.make()
    bpy.context.view_layer.update()
    portrait.features(source, objects["figure"], collection, binding, palette)
    costume.dress(source, collection, binding, materials)
    walking.retime(binding, collection)
    costume.hair(fitting, collection, binding, materials)
    costume.jewellery(objects, collection, binding, materials)
    bpy.context.view_layer.update()
    for group in objects.values():
        for obj in group.values():
            if obj.parent is binding.rig:
                if collection not in obj.users_collection:
                    collection.objects.link(obj)
                for previous in obj.users_collection:
                    if previous != collection:
                        previous.objects.unlink(obj)
            else:
                bpy.data.objects.remove(obj, do_unlink=True)
    # The original crown and back cards have only just moved over from Fitting.
    back_hair.travelling(collection)
    silver.chase(collection.objects["Pendant"], palette)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.view_layer.update()
    return collection, binding


def travel_costume(manifest, maps, output):
    """Version 3 adds a shared linen weave and one dye for each of the six lengths of silk."""
    fabrics = {m["name"]: m["id"] for m in manifest["materials"]
               if m["surface"] == "cloth" and m["albedo"] and "coverage" not in m}
    require(set(fabrics) == {"Silk " + name for name in TRAVEL_DYES}, "Incomplete travel wardrobe")
    travel_maps(maps)
    colour, detail = "PlainLinen.png", "PlainLinenDetail.png"
    for name in (colour, detail):
        shutil.copyfile(maps / name, output / name)
        manifest["textures"].append(digest(output / name))
    manifest["travelCloth"] = {"albedo": colour, "detail": detail,
                               "dyes": {fabrics["Silk " + name]: dye for name, dye in TRAVEL_DYES.items()}}


def skin_response(manifest, maps, output):
    """The head has a dedicated UV atlas for thickness, curvature and cavity. Hands use the body atlas."""
    face, = (layer for layer in manifest["materials"] if layer["name"] == "Complexion")
    require(face["surface"] == "skin" and face["albedo"] == "Porcelain.png", "Missing complexion UV domain")
    name = "SkinResponse.png"
    shutil.copyfile(maps / name, output / name)
    face["skinResponse"] = name
    manifest["textures"].append(digest(output / name))


# Depth writes on the cutout cards hide later fragments. An explicit sequence
# keeps the inner layers first, including after re-linking a mesh in Blender.
# The translucent temple sweep overlaps the sidelock roots and the fringe.
# Its edges must land on the already drawn hair, especially from behind.
CARD_LAYERS = (
    "Combed crown", "Inner cascade", "Layered black silk",
    "HairCards_LOD0_crown", sidelocks.NAME, "HairCards_LOD0_back", "HairCards_LOD0_flyaways",
    "Swept forelocks", "Temple sweep",
)


def surface_order(obj):
    """Within each mesh group draw opaque surfaces, then cards, then individual fibres."""
    if any(mat.get("fibreCoverage") for mat in obj.data.materials):
        return 2, 0
    if any(mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].is_linked for mat in obj.data.materials):
        return 1, CARD_LAYERS.index(obj.name) if obj["group"] == "hair" else 0
    return 0, 0


def bind_motion_bank(resources, output, manifest):
    """Keep the original skeleton and the complete action bank. Only its reference to the walk file changes."""
    previous = json.loads((resources / "liqingran.native.json").read_bytes())
    rig = resources / "liqingran.rig.json"
    bank = resources / "liqingran.swordplay.json"
    require(digest(rig) == previous["rig"] and digest(bank) == previous["swordplay"], "Stale input rig or motion bank")
    updated = output / rig.name
    require(digest(updated) == manifest["rig"], "Unexpected exported rig")
    verify_walk_edit(json.loads(rig.read_bytes()), json.loads(updated.read_bytes()))
    payload = json.loads(bank.read_bytes())
    require(payload["rigSHA256"] == previous["rig"]["sha256"], "Motion bank belongs to a different skeleton")
    payload["rigSHA256"] = manifest["rig"]["sha256"]
    rebound = output / bank.name
    rebound.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    require(json.loads(rebound.read_bytes()) == payload, "Bank did not survive re-encoding")
    manifest["swordplay"] = digest(rebound)


def native(collection, binding, maps, resources, output, source):
    """Write the live geometry and the matched garment and animation metadata."""
    output.mkdir(exist_ok=True)
    meshes = sorted((obj for obj in collection.objects if obj.type == "MESH"), key=surface_order)
    images = set()
    for obj in meshes:
        for material in obj.data.materials:
            for key in ("albedoMap", "detailMap"):
                if key in material:
                    images.add(material[key])
    for name in sorted(images):
        shutil.copyfile(maps / name, output / name)
    manifest = write_payload(meshes, binding.rig, binding.motion, output, source, head_source="ICT FaceKit · fitted H portrait",
                             layout=VertexLayout.WANQING, occlusion_layer=occlusion.ATTRIBUTE)
    require({item["path"] for item in manifest["textures"]} == images, "Unreferenced or missing texture")
    require(manifest["indexCount"] <= 320_000 * 3, "Live figure exceeds the triangle budget")
    travel_costume(manifest, maps, output)
    skin_response(manifest, maps, output)
    bind_motion_bank(resources, output, manifest)
    from .stage_face import pack
    manifest["stageFace"] = pack(meshes, output, manifest)
    manifest["source"]["license"] = "LIQINGRAN_BODY_LICENSE.md, ICT-FaceKit-LICENSE.txt"
    write_manifest(output, manifest)
    return manifest
