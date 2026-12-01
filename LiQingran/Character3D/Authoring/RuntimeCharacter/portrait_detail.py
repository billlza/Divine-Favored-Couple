"""Fitted corneas, a walnut iris atlas and surface-seated brows and tear lines."""
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from character_hair import tube


def iris_atlas(output):
    size = 1024
    y, x = (np.mgrid[:size, :size] + .5) / size * 4 - 2
    r, a = np.hypot(x, y), np.arctan2(y, x)
    def ramp(x, lo, hi):
        t = np.clip((x - lo) / (hi - lo), 0, 1)
        return t * t * (3 - 2 * t)
    fibres = .55 * np.sin(a * 43 + 3.7 * r + np.sin(a * 9)) + .3 * np.sin(a * 91 - 5.2 * r) + .15 * np.sin(a * 163 + 8 * r)
    collar = np.exp(-((r - .52 - .026 * np.sin(17 * a)) / .09) ** 2)
    value = (.81 + .29 * fibres + .26 * collar) * (1 - .55 * ramp(r, .82, .98))
    iris = value[:, :, None] * np.array([.34, .216, .154])
    pupil = ramp(r, .405, .45)[:, :, None]
    iris = iris * pupil + np.array([.057, .041, .037]) * (1 - pupil)
    sclera = np.array([.755, .697, .662]) - .044 * np.exp(-((r - 1.03) / .13) ** 2)[:, :, None]
    limbus = ramp(r, .95, 1.035)[:, :, None]
    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = iris * (1 - limbus) + sclera * limbus
    image = bpy.data.images.new('liqingran_iris.png', width=size, height=size, alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw = str(output / image.name)
    image.file_format = 'PNG'
    image.save()
    image.pack()
    return image


def eye_contours(head, eye_slot):
    mesh = head.data
    edges = {}
    for face in mesh.polygons:
        for edge in face.edge_keys:
            edges.setdefault(edge, set()).add(face.material_index == eye_slot)
    adjacent = {}
    for (a, b), kinds in edges.items():
        if len(kinds) == 2:
            adjacent.setdefault(a, []).append(b)
            adjacent.setdefault(b, []).append(a)
    if not adjacent or any(len(neighbours) != 2 for neighbours in adjacent.values()):
        raise ValueError('Expected closed skin-to-cornea boundaries')
    remaining, rings = set(adjacent), []
    while remaining:
        first = min(remaining)
        ring = [first]
        prev, node = first, adjacent[first][0]
        while node != first:
            ring.append(node)
            left, right = adjacent[node]
            prev, node = node, right if left == prev else left
        remaining.difference_update(ring)
        pts = np.asarray([mesh.vertices[i].co[:] for i in ring])
        pts = np.roll(pts, -int(np.argmin(pts[:, 0])), axis=0)
        end = int(np.argmax(pts[:, 0]))
        a, b = pts[:end + 1], np.concatenate((pts[:1], pts[:end - 1:-1]))
        rings.append((a, b) if a[:, 2].mean() > b[:, 2].mean() else (b, a))
    if len(rings) != 2:
        raise ValueError('Expected two fitted eyes')
    return rings


def add_blink(obj, contours):
    points = np.asarray([v.co[:] for v in obj.data.vertices])
    dest = points.copy()
    x, depth, height = points.T
    for upper, lower in contours:
        upper = upper[np.argsort(upper[:, 0])]
        lower = lower[np.argsort(lower[:, 0])]
        uz, lz = (np.interp(x, edge[:, 0], edge[:, 2]) for edge in (upper, lower))
        uy, ly = (np.interp(x, edge[:, 0], edge[:, 1]) for edge in (upper, lower))
        inside = (x > upper[0, 0]) & (x < upper[-1, 0]) & (np.abs(depth - (uy + ly) / 2) < .014)
        closure = lz * .76 + uz * .24
        fade = np.clip(1 - np.maximum(height - uz, lz - height) / .012, 0, 1)
        weight = fade * fade * (3 - 2 * fade) * inside
        z = np.clip(height, lz, np.maximum(lz, uz))
        dest[:, 2] += (closure - z) * weight * .99
        dest[:, 1] -= .0015 * weight * np.clip((uz - lz) / .012, 0, 1)
    # Resting lids overlap the upper iris slightly. Preserve the same seam when
    # baking the closed shape for both the eye and adjoining lid skin.
    rest = points + .13 * (dest - points)
    obj.data.vertices.foreach_set('co', np.asarray(rest, dtype=np.float32).ravel())
    obj.data.update()
    obj.shape_key_add(name='Basis')
    blink = obj.shape_key_add(name='Blink')
    blink.data.foreach_set('co', np.asarray(dest, dtype=np.float32).ravel())
    blink.value = 0


def fit_eyes(head, eye_slot, output, transform):
    mesh = head.data
    coords = mesh.attributes['Iris_Plane'].data
    uv = mesh.uv_layers['RuntimeUV']
    contours = eye_contours(head, eye_slot)
    camera = bpy.data.objects['Reference_Matched_Approximate']
    basis = (transform @ camera.matrix_world).to_quaternion()
    normals = np.zeros((len(mesh.vertices), 3), dtype=np.float32)
    used = set()
    for face in mesh.polygons:
        if face.material_index != eye_slot:
            continue
        for li in face.loop_indices:
            vi = mesh.loops[li].vertex_index
            a, b, _ = coords[vi].vector
            uv.data[li].uv = (np.clip(.5 + a * .219, .002, .998), np.clip(.5 - b * .219, .002, .998))
            if vi not in used:
                radial = a * a + b * b
                mesh.vertices[vi].co.y -= .0019 * max(0, 1 - radial) ** 2
                # The curved tear film has a continuous optical normal right
                # up to the lid, independent of the skin's shared seam normals.
                n = Vector((a * .47, -b * .47, math.sqrt(max(.20, 1 - .20 * radial))))
                normals[vi] = basis @ n.normalized()
                used.add(vi)
    mesh.attributes.new('Corneal normal', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', normals.ravel())
    mesh.update()
    add_blink(head, contours)
    return iris_atlas(output), contours


def add_features(head, transform, collection, contours):
    from character_source import material
    camera = bpy.data.objects['Reference_Matched_Approximate']
    matrix = transform @ camera.matrix_world
    scale = 780 / camera.data.ortho_scale
    direction = (matrix.to_3x3() @ Vector((0, 0, -1))).normalized()
    mesh = head.data
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices[:] for p in mesh.polygons])
    def sample(x, y, lift):
        start = matrix @ Vector(((x - 390) / scale, (320 - y) / scale, 0))
        point, normal, _, _ = tree.ray_cast(start, direction)
        if point is None:
            raise ValueError('Brow missed the fitted forehead')
        return point + normal * lift

    rng = np.random.default_rng(1821)
    hairs, widths = [], []
    for xs, ys in [((348, 366, 385, 405), (323, 315, 312, 316)),
                   ((459, 478, 498, 520), (308, 301, 296, 304))]:
        for _ in range(165):
            t = rng.uniform(.025, .975)
            x = xs[0] + (xs[-1] - xs[0]) * t
            arc = math.sin(math.pi * t)
            y = np.interp(x, xs, ys) + rng.uniform(-2.6, 3.2) * arc
            growth = (-1 if xs[0] < 400 else 1) * rng.uniform(2.5, 6.5)
            hairs.append([sample(x + growth * f, y - 2.3 * math.sin(f * 1.8), .00013 + f * .00013)
                          for f in (0, .34, .68, 1)])
            radius = rng.uniform(.00010, .00020) * (.55 + .45 * arc)
            widths.append([radius * v for v in (.52, 1, .72, .1)])
    hair = tube('Fitted brow fibres', hairs, 0, collection, material('Warm brow fibres', (.031, .017, .012), .62),
                strand_radii=widths)
    hair['group'] = 'hair'
    paths = [[Vector((x, y - .00018, z + .00022)) for x, y, z in lower] for _, lower in contours]
    tear = material('Lid wet margin', (.39, .22, .177), .21)
    obj = tube('Lower lid tear menisci', paths, .00028, collection, tear, sides=6)
    obj['group'] = 'face'
    add_blink(obj, contours)
    roots = [[Vector((x, y - .00027, z - .00010)) for x, y, z in upper] for upper, _ in contours]
    widths = [[.00017 + .00038 * math.sin(math.pi * i / (len(path) - 1)) for i in range(len(path))] for path in roots]
    lash = tube('Upper lash roots', roots, 0, collection, material('Soft umber lashline', (.050, .027, .021), .55),
                sides=6, strand_radii=widths)
    lash['group'] = 'hair'
    add_blink(lash, contours)
