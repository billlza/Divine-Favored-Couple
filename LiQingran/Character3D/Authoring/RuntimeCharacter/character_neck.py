"""Join the portrait neck to the torso along their actual cut contours."""
import math

import bmesh
import numpy as np
from mathutils import Vector

TORSO_RIM = 1.401
PORTRAIT_RIM = 1.422


def rim(mesh, height):
    edges = [e for e in mesh.edges if e.is_boundary and all(abs(v.co.z - height) < .00002 for v in e.verts)]
    adjacent = {}
    for edge in edges:
        for vertex in edge.verts:
            adjacent.setdefault(vertex, []).append(edge.other_vert(vertex))
    if not adjacent or any(len(neighbors) != 2 for neighbors in adjacent.values()):
        raise ValueError("The neck cut must produce a closed contour")
    center = sum((v.co for v in adjacent), Vector((0, 0, 0))) / len(adjacent)
    start = min(adjacent, key=lambda v: math.atan2(v.co.y - center.y, v.co.x - center.x))
    contour = [start]
    previous, vertex = start, adjacent[start][0]
    while vertex != start:
        contour.append(vertex)
        left, right = adjacent[vertex]
        previous, vertex = vertex, right if left == previous else left
    if len(contour) != len(adjacent):
        raise ValueError("The neck cut contains more than one contour")
    area = sum(a.co.x * b.co.y - b.co.x * a.co.y for a, b in zip(contour, contour[1:] + contour[:1]))
    return contour if area > 0 else contour[:1] + contour[:0:-1]


def perimeter(contour):
    lengths = np.cumsum([0] + [(b.co - a.co).length for a, b in zip(contour, contour[1:] + contour[:1])])
    return lengths / lengths[-1]


def stitch(mesh, lower, upper):
    """Triangulate by arc length so both hand-shaped boundary loops survive."""
    low_t, high_t = perimeter(lower), perimeter(upper)
    i = j = 0
    while i < len(lower) or j < len(upper):
        a, b = lower[i % len(lower)], upper[j % len(upper)]
        if j == len(upper) or (i < len(lower) and low_t[i + 1] <= high_t[j + 1]):
            i += 1
            triangle = (a, lower[i % len(lower)], b)
        else:
            j += 1
            triangle = (a, upper[j % len(upper)], b)
        mesh.faces.new(triangle).smooth = True


def join(body, head, atlas):
    lower_mesh, upper_mesh = bmesh.new(), bmesh.new()
    try:
        lower_mesh.from_mesh(body.data)
        upper_mesh.from_mesh(head.data)
        lower = rim(lower_mesh, TORSO_RIM)
        upper = rim(upper_mesh, PORTRAIT_RIM)
        # Bring the trapezius gently into the portrait's tilted neck.
        offset = (sum((v.co for v in upper), Vector()) / len(upper)
                  - sum((v.co for v in lower), Vector()) / len(lower))
        offset.z = 0
        for v in lower_mesh.verts:
            t = min(1, max(0, (v.co.z - 1.345) / (TORSO_RIM - 1.345)))
            v.co += offset * (.45 * t * t * (3 - 2 * t))
        bottom = np.array([v.co[:] for v in lower + lower[:1]])
        low_t, high_t = perimeter(lower), perimeter(upper)[:-1]
        top = np.array([v.co[:] for v in upper])
        base = np.column_stack([np.interp(high_t, low_t, bottom[:, axis]) for axis in range(3)])
        current = lower
        for t in (.35, .70, 1.0):
            profile = base + (top - base) * (1 - (1 - t) ** 1.4)
            profile[:, 2] = TORSO_RIM + t * (PORTRAIT_RIM - TORSO_RIM)
            ring = [lower_mesh.verts.new(p) for p in profile]
            stitch(lower_mesh, current, ring)
            current = ring
        lower_mesh.normal_update()
        lower_mesh.to_mesh(body.data)
        body.data.update()

        # The 8-bit bake exposes its stored sRGB samples. Imported GPU textures
        # decode sRGB, while a uniform diffuse colour must already be linear.
        uv = upper_mesh.loops.layers.uv['RuntimeUV']
        samples = [loop[uv].uv[:] for vertex in upper for loop in vertex.link_loops]
        pixels = np.empty(len(atlas.pixels), dtype=np.float32)
        atlas.pixels.foreach_get(pixels)
        width, height = atlas.size[:]
        xy = np.clip(np.array(samples) * [width, height], 0, [width - 1, height - 1]).astype(int)
        colors = pixels.reshape(height, width, 4)[xy[:, 1], xy[:, 0], :3]
        srgb = np.median(colors, axis=0)
        linear = np.where(srgb <= .04045, srgb / 12.92, ((srgb + .055) / 1.055) ** 2.4)
        return linear.tolist()
    finally:
        upper_mesh.free()
        lower_mesh.free()

