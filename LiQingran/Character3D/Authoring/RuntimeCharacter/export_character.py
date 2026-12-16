"""Export evaluated DCC surfaces, per-part materials and verified skin buffers."""
import hashlib
import json
import math
import struct
from enum import Enum

from character_rig import CONVERSION
from mathutils import Vector

INDEX = struct.Struct("<I")


class VertexLayout(Enum):
    """The eight bytes after UV change meaning without displacing the skin weights."""
    WALKING = 2, "2f"
    WANQING = 4, "4h"

    def __init__(self, version, lid):
        self.version = version
        # Four aligned vectors (position + shade, normal + strand offset, tangent,
        # UV + lid motion), then four joint IDs and weights.
        self.vertex = struct.Struct(f"<3ff3ff4f2f{lid}4I4f")

    def eyelid(self, vertex, blink, arc):
        if self is VertexLayout.WALKING:
            delta = blink.data[vertex.index].co - vertex.co if blink else Vector((0, 0, 0))
            return delta.z, delta.y
        if not blink:
            return 0, 0, 0, 0
        # XYZ travel and an additional fore/aft lift at half closure, in signed micrometres.
        delta = CONVERSION.to_3x3() @ (blink.data[vertex.index].co - vertex.co)
        lift = CONVERSION.to_3x3() @ (arc.data[vertex.index].co - vertex.co)
        if not (delta.length <= .03 and math.hypot(lift.x, lift.y) < 5.e-7 and -.004 <= lift.z <= 5.e-7):
            raise ValueError(f"Unrepresentable eyelid motion at vertex {vertex.index}")
        return tuple(round(x * 1.e6) for x in (*delta, lift.z))


def digest(path):
    with path.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"path": path.name, "sizeBytes": path.stat().st_size, "sha256": checksum}


def base_image(material):
    """A declared albedo must actually drive colour. Resolve older single-map materials as before."""
    nodes = material.node_tree.nodes
    declared = material.get("albedoMap")
    if declared is not None:
        links = nodes["Principled BSDF"].inputs["Base Color"].links
        if len(links) != 1 or links[0].from_node.type != "TEX_IMAGE":
            raise ValueError(f"Missing base colour texture on {material.name}")
        image = links[0].from_node.image
        if image is None or image.name != declared:
            raise ValueError(f"Wrong base colour texture on {material.name}, expected {declared}")
        return image
    return next((n.image for n in nodes if n.type == "TEX_IMAGE" and n.image and n.image.name != material.get("detailMap")), None)


def strand_offset(mesh, vertex, point, tangent, normal):
    """Signed distance in metres from the strip centre along the exported transverse axis."""
    # geometry.ribbons emits the two endpoints of each section consecutively.
    # A sharply bent crown can reverse the frame, so U alone cannot tell us the sign.
    opposite = CONVERSION @ mesh.vertices[vertex.index ^ 1].co
    offset = .5 * (point - opposite).dot(tangent.cross(normal))
    if not 1.e-8 < abs(offset) <= .002:
        raise ValueError(f"Invalid strand offset at {mesh.name} vertex {vertex.index}")
    return offset


def material_record(material, group, identifier, strand):
    node = material.node_tree.nodes["Principled BSDF"]
    tex = base_image(material)
    default_surface = {"face": "skin", "body": "skin", "hair": "hair", "innerRobe": "cloth", "outerRobe": "cloth"}
    color = list(node.inputs["Base Color"].default_value)[:3]
    record = {
        "id": identifier, "name": material.name, "color": [1, 1, 1] if group == "face" and tex else color,
        "roughness": float(node.inputs["Roughness"].default_value), "metallic": float(node.inputs["Metallic"].default_value),
        "surface": material.get("surface") or default_surface.get(group, "metal"),
        "albedo": tex.name if tex else None, "detail": material.get("detailMap"),
    }
    if strand:
        required = {"hair": "hair", "ornaments": "cloth"}
        if group not in required or record["surface"] != required[group] or not tex or record["detail"]:
            raise ValueError(f"Missing strand profile on {material.name}")
        record["coverage"] = "strand" if group == "hair" else "tassel"
    return record


def influences(obj, vertex, joints):
    """Keep the four strongest weights in stable order, then normalise."""
    sources = ((obj.vertex_groups[g.group].name, g.weight) for g in vertex.groups)
    weights = sorted(((joints[name], w) for name, w in sources if name in joints), key=lambda pair: -pair[1])[:4]
    total = sum(weight for _, weight in weights)
    if not total > 0:
        raise ValueError(f"Unweighted vertex {vertex.index} on {obj.name}")
    weights.extend([(0, 0.)] * (4 - len(weights)))
    return [bone for bone, _ in weights], [weight / total for _, weight in weights]


def tangent_axis(normal, detail, flow, index):
    """Use the UV frame for detail maps and the groom direction for individual fibres."""
    if detail:
        tangent = CONVERSION.to_3x3() @ Vector(detail[:3])
    elif flow:
        direction = CONVERSION.to_3x3() @ flow.data[index].vector
        tangent = direction - normal * direction.dot(normal)
    else:
        tangent = normal.cross(Vector((0, 1, 0)))
    if tangent.length < .001:
        tangent = normal.cross(Vector((1, 0, 0)))
    tangent.normalize()
    return tangent


def write_payload(objects, rig, animations, output, source, head_source, *, layout, occlusion_layer=None):
    """Write the three streams. The caller adds any outfit data before publishing the manifest."""
    vertex = layout.vertex
    vertices, indices = bytearray(), bytearray()
    parts, palette = [], {}
    joints = {bone.name: index for index, bone in enumerate(rig.data.bones)}
    lower, upper = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for obj in objects:
        mesh, group = obj.data, obj["group"]
        mesh.calc_loop_triangles()
        flow = mesh.attributes.get("Strand direction")
        cornea = mesh.attributes.get("Corneal normal")
        shade = mesh.attributes.get(occlusion_layer) if occlusion_layer else None
        if shade is not None and (shade.domain != "POINT" or shade.data_type != "FLOAT"):
            raise ValueError(f"Wrong occlusion domain on {obj.name}")
        blink = mesh.shape_keys.key_blocks.get("Blink") if mesh.shape_keys else None
        arc = mesh.shape_keys.key_blocks.get("LidArc") if mesh.shape_keys else None
        if layout is VertexLayout.WANQING and (blink is None) != (arc is None):
            raise ValueError(f"Incomplete lid motion on {obj.name}")
        uv = mesh.uv_layers.get("RuntimeUV") or mesh.uv_layers.active
        if any(mat.get("detailMap") for mat in mesh.materials):
            if not uv:
                raise ValueError(f"No UV map for detail on {obj.name}")
            mesh.calc_tangents(uvmap=uv.name)
        for slot, material in enumerate(mesh.materials):
            triangles = [triangle for triangle in mesh.loop_triangles if triangle.material_index == slot]
            if not triangles:
                continue
            # The facial brow ribbons have their own fitted padding. Only
            # the groom and tassels expand to a minimum width on screen.
            fine = layout is VertexLayout.WANQING and group in ("hair", "ornaments") and material.get("fibreCoverage", False)
            if fine and (not flow or flow.domain != "POINT" or flow.data_type != "FLOAT_VECTOR" or len(mesh.vertices) % 2 or not uv):
                raise ValueError(f"Missing paired strand frame on {obj.name}")
            if material.name not in palette:
                palette[material.name] = material_record(material, group, f"material_{len(palette)}", fine)
            record = palette[material.name]
            if fine != ("coverage" in record):
                raise ValueError(f"Mixed strand and solid surfaces for {material.name}")

            start = len(indices) // INDEX.size
            cache = {}
            for triangle in triangles:
                for corner in triangle.loops:
                    loop = mesh.loops[corner]
                    v = mesh.vertices[loop.vertex_index]
                    coord = tuple(uv.data[corner].uv) if uv else (v.co.x * 20, v.co.z * 20)
                    normal = loop.normal if hasattr(loop, "normal") else v.normal
                    if cornea and record["surface"] == "eye":
                        normal = cornea.data[v.index].vector
                    detail = (*loop.tangent, loop.bitangent_sign) if record["detail"] else ()
                    key = (v.index, tuple(round(n, 5) for n in normal), tuple(round(n, 6) for n in coord), detail)
                    if key not in cache:
                        point = CONVERSION @ v.co
                        norm = CONVERSION.to_3x3() @ normal
                        for axis in range(3):
                            lower[axis] = min(lower[axis], point[axis])
                            upper[axis] = max(upper[axis], point[axis])
                        bones, weights = influences(obj, v, joints)
                        tangent = tangent_axis(norm, detail, flow, v.index)
                        lid = layout.eyelid(v, blink, arc)
                        ambient = shade.data[v.index].value if shade is not None else 0.
                        offset = strand_offset(mesh, v, point, tangent, norm) if fine else 0.
                        cache[key] = len(vertices) // vertex.size
                        vertices.extend(vertex.pack(*point, ambient, *norm, offset, *tangent, detail[3] if detail else 1,
                                                    *coord, *lid, *bones, *weights))
                    indices.extend(INDEX.pack(cache[key]))
            parts.append({"id": f"{obj.name}_{slot}", "group": group, "material": record["id"],
                          "indexStart": start, "indexCount": len(indices) // INDEX.size - start})

    vertex_path = output / "liqingran.vertices"
    index_path = output / "liqingran.indices"
    rig_path = output / "liqingran.rig.json"
    vertex_path.write_bytes(vertices)
    index_path.write_bytes(indices)
    rig_path.write_text(json.dumps(animations, separators=(",", ":")), encoding="utf-8")
    materials = list(palette.values())
    images = sorted({m[key] for m in materials for key in ("albedo", "detail") if m[key]})
    origin = {"file": source.name, "sha256": digest(source)["sha256"], "body": "Continuous anatomical MPFB mesh",
              "head": head_source, "license": "Licenses/BODY_LICENSE.ASSETS.md"}
    return {
        "schemaVersion": layout.version, "format": "dcc-skinned-v1", "characterId": "li_qingran", "displayName": "李清然", "source": origin,
        "vertexStride": vertex.size, "vertexCount": len(vertices) // vertex.size, "indexCount": len(indices) // INDEX.size,
        "bounds": [list(lower), list(upper)], "vertices": digest(vertex_path), "indices": digest(index_path),
        "rig": digest(rig_path), "textures": [digest(output / name) for name in images], "materials": materials, "parts": parts,
    }


def write_manifest(output, manifest):
    text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    (output / "liqingran.native.json").write_text(text, encoding="utf-8")
    print("NATIVE_CHARACTER", manifest["vertexCount"], manifest["indexCount"] // 3, len(manifest["parts"]),
          "bounds", manifest["bounds"], flush=True)


def export(objects, rig, animations, output, source, head_source="Reviewed November 12 fitted face", *, occlusion_layer=None):
    """Version 2 for the original 60-joint walking models."""
    manifest = write_payload(objects, rig, animations, output, source, head_source, layout=VertexLayout.WALKING,
                             occlusion_layer=occlusion_layer)
    write_manifest(output, manifest)
    return manifest
