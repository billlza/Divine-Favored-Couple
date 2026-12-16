"""Follow named texture coordinates across Blender object slots and USD mesh subsets."""

import numpy as np
from pxr import Usd, UsdGeom, UsdShade

from .validation import check


def source_charts(scene):
    """An explicit UV selection in a shared material must exist on every mesh using it."""
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            material = slot.material
            if not material or not material.node_tree:
                continue
            for node in material.node_tree.nodes:
                if node.type not in {"UVMAP", "NORMAL_MAP", "TANGENT"} or not node.uv_map:
                    continue
                if any(output.is_linked for output in node.outputs):
                    check(node.uv_map in obj.data.uv_layers, f"{obj.name}/{material.name} needs UV layer {node.uv_map}")


def runtime_charts(stage):
    """The exporter can rename the active chart to st. Resolve readers against the actual binding."""
    readers = {}
    for prim in stage.Traverse():
        if not prim.IsA(UsdShade.Shader) or prim.GetAttribute("info:id").Get() != "UsdPrimvarReader_float2":
            continue
        name = prim.GetAttribute("inputs:varname").Get()
        check(name, f"Unnamed UV reader on {prim.GetPath()}")
        readers.setdefault(prim.GetParent().GetPath(), set()).add(name)

    time = Usd.TimeCode(stage.GetStartTimeCode())
    checked = set()
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        mesh = UsdGeom.Mesh(prim)
        slots = UsdShade.MaterialBindingAPI(prim).GetMaterialBindSubsets()
        for owner in [prim, *(slot.GetPrim() for slot in slots)]:
            material, _ = UsdShade.MaterialBindingAPI(owner).ComputeBoundMaterial()
            if not material:
                continue
            key = material.GetPath()
            if key not in readers:
                continue
            for name in readers[key]:
                uv = UsdGeom.PrimvarsAPI(prim).GetPrimvar(name)
                context = f"{owner.GetPath()}/{material.GetPrim().GetName()} needs primvars:{name}"
                check(uv and uv.HasAuthoredValue(), context)
                values = np.asarray(uv.ComputeFlattened(time))
                if uv.GetInterpolation() == UsdGeom.Tokens.faceVarying:
                    count = len(mesh.GetFaceVertexIndicesAttr().Get(time))
                else:
                    check(uv.GetInterpolation() in (UsdGeom.Tokens.vertex, UsdGeom.Tokens.varying), context)
                    count = len(mesh.GetPointsAttr().Get(time))
                check(count > 0 and values.shape == (count, 2) and np.isfinite(values).all(), context)
            checked.add(key)
    check(readers and checked == set(readers), f"Unbound chart readers {set(readers) - checked}")
