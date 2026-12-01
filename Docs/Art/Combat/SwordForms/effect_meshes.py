"""Reusable three-dimensional spell surfaces. Coordinates below follow the stroke, from its root to its tip."""

import math
import bpy

MESHES = ("Willow blade", "Breaking wave lip", "Storm corona")


def grid(collection, name, nu, nv, sample, offset, color):
    points = []
    uv = []
    faces = []
    for i in range(nu + 1):
        u = i / nu
        for j in range(nv + 1):
            v = j / nv
            x, h, d = sample(u, v)
            points.append((x, -d, h))
            uv.append((u, v))
            if i and j:
                k = i * (nv + 1) + j
                faces.append((k - nv - 2, k - 1, k, k - nv - 1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    collection.objects.link(ob)
    ob.location = offset
    ob["technique_surface"] = name
    mat = bpy.data.materials.new(name + " material")
    mat.diffuse_color = (*color, 1)
    stone = mat.node_tree.nodes.get("Principled BSDF")
    stone.inputs["Base Color"].default_value = (*color, 1)
    stone.inputs["Roughness"].default_value = 0.34
    mesh.materials.append(mat)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    layer = mesh.uv_layers.new(name="Stroke coordinates")
    for loop in mesh.loops:
        layer.uv[loop.index].vector = uv[loop.vertex_index]
    attr = mesh.attributes.new("Parametric coordinates", "FLOAT2", "POINT")
    for value, coord in zip(attr.data, uv):
        value.vector = coord
    return ob


def build():
    group = bpy.data.collections.new("Sword effects · editable profiles")
    bpy.context.scene.collection.children.link(group)

    def willow(u, v):
        cross = 2 * v - 1
        width = (0.018 + 0.34 * math.sin(math.pi * u) ** 0.83) * (1 - 0.34 * u)
        curl = 0.28 * u * u + 0.035 * math.sin(math.pi * 2 * u)
        return (
            cross * width + u * u * 0.17,
            curl
            + 0.11 * (1 - abs(cross)) * (math.sin(math.pi * u))
            - 0.055 * cross * cross
            + cross * u * 0.13,
            2 * u - 1,
        )

    def tide(u, v):
        angle = v * 2.63
        lip = 0.78 + 0.14 * math.sin(u * 8.4) + 0.08 * math.sin(u * 16.1 + 0.4)
        return (0.70 * math.sin(angle) + v * 0.26, lip * (1 - math.cos(angle)) * 0.56, u)

    def corona(u, v):
        a = u * math.tau
        b = v * math.tau
        c = 1 + 0.11 * math.sin(3 * a + 0.6) + 0.065 * math.cos(7 * a)
        tube = 0.136 + 0.049 * math.sin(5 * a + 0.7) + 0.027 * math.cos(9 * a)
        radius = c + tube * math.cos(b)
        return (
            math.cos(a) * radius,
            math.sin(a) * radius * 0.79,
            0.84 * tube * math.sin(b) + 0.13 * math.sin(3 * a + 0.45) + 0.068 * math.cos(5 * a),
        )

    grid(group, MESHES[0], 15, 6, willow, (-3, 0, 0), (0.34, 0.53, 0.28))
    grid(group, MESHES[1], 48, 12, tide, (-5, 0, 0), (0.10, 0.52, 0.53))
    grid(group, MESHES[2], 72, 14, corona, (-7, 0, 1), (0.68, 0.39, 0.14))


def bake():
    result = {}
    for key, name in zip(("leaf", "wave", "corona"), MESHES):
        obj = next(o for o in bpy.context.scene.objects if o.get("technique_surface") == name)
        mesh = obj.data
        mesh.calc_loop_triangles()
        art = mesh.attributes["Parametric coordinates"].data
        vals = []
        for v in mesh.vertices:
            x, y, z = v.co
            nx, ny, nz = v.normal
            u, t = art[v.index].vector
            vals.append([round(float(q), 5) for q in (x, z, -y, nx, nz, -ny, u, t)])
        result[key] = {
            "vertices": vals,
            "indices": [int(i) for f in mesh.loop_triangles for i in f.vertices],
        }
    return result
