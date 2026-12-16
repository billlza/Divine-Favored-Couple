"""Fit the crown and long cards to the head, then to each performance pose."""

from itertools import pairwise

import numpy as np
from lib.paths import require
from mathutils.bvhtree import BVHTree
from wanqing_mesh import components

from . import hair_frames
from .binding import positions
from .geometry import unit
from .loom import smooth
from .validation import check_groom_slots, check_hair_faces


def comb_out(lock, amount):
    """A short guide can double back as it enters the knot. Open out those bends before fitting."""
    centre = lock[:, 1].copy()
    blend = amount[2:, None]
    if len(centre) < 4:
        return
    # Concentrate most of the change in short, broad strips. Do not disturb the pinned hairline.
    path = np.linalg.norm(np.diff(centre[1:], axis=0), axis=1).sum()
    length = np.linalg.norm(centre[-1] - centre[1])
    require(length > 1.e-6 and path > 1.e-6, "Collapsed path into the topknot")
    width = np.linalg.norm(lock[:, 2] - lock[:, 0], axis=1)
    ease = smooth(.17, .88, width.max() / path)
    guide = centre.copy()
    for _ in range(4):
        guide[2:-1] = (guide[1:-2] + 2 * guide[2:-1] + guide[3:]) * .25
    chord = np.linspace(centre[1], centre[-1], len(centre) - 1)
    guide[1:] += (chord - guide[1:]) * (.83 * ease)
    lock[2:] += ((guide[2:] - centre[2:]) * blend)[:, None]
    shrink = (1. + (width / (.411 * length)) ** 4) ** -.25
    lock[:] = lock[:, 1:2] + (lock - lock[:, 1:2]) * (1 - amount * (1 - shrink))[:, None, None]


def polish(cards, cap):
    # Use rest-space geometry. Preserve the exact two rows pinned to the scalp.
    mesh = cards.data
    p, q = positions(cards), positions(cap)
    tree = BVHTree.FromPolygons(q.tolist(), [poly.vertices[:] for poly in cap.data.polygons])
    bounds = components(mesh)
    require(len(bounds) == 97, "Expected all 96 crown ribbons")
    anchors = (bounds[:-1, None] + np.arange(6)).ravel()
    roots = p[anchors]
    targets = np.zeros_like(p)
    strength = np.zeros(len(p))
    for index, (start, end) in enumerate(pairwise(bounds)):
        lock = p[start:end].reshape(-1, 3, 3)
        t = np.linspace(0., 1., len(lock))
        # Narrow the great sweeps at the parting. Retain individual high and low tiers.
        amount = smooth(1.605, 1.643, lock[:, 1, 2]) * smooth(.05, .35, t)
        amount[:2] = 0
        comb_out(lock, amount)
        shrink = (1. - .48 * amount * smooth(.43, .89, t))[:, None, None]
        lock[:] = lock[:, 1:2] + (lock - lock[:, 1:2]) * shrink
        tier = .00126 + .00042 * np.sin(index * 2.488) + .000136 * np.cos(5 * t + 2.5 * index)
        for row in np.flatnonzero(amount > 0):
            # Wide sections follow the local surface. At a narrow tip, two adjacent samples
            # can hit opposite sides of a facet and rotate the section inside out.
            axis = np.asarray(tree.find_nearest(lock[row, 1])[1])
            width = np.linalg.norm(lock[row, 0] - lock[row, 2])
            follow = smooth(.001, .0025, width)
            camber = min(.000107, .088 * width)
            for col in range(3):
                i = start + int(row) * 3 + col
                here, normal, _, gap = tree.find_nearest(p[i])
                require(here is not None and gap < .025, f"No scalp below card {index} row {row}")
                delta = p[i] - np.asarray(here)
                desired = tier[row] - camber * abs(col - 1)
                guide = unit(axis + follow * (np.asarray(normal) - axis))
                p[i] += (desired - np.dot(delta, normal)) * guide * amount[row]
                targets[i] = guide
                strength[i] = amount[row]
    require(np.array_equal(roots, p[anchors]), "The comb moved the pinned hairline")
    mesh.vertices.foreach_set("co", p.astype(np.float32).ravel())
    mesh.update()
    # A card can carry split normals from the pre-fit guides. Recover the actual area
    # vectors on the reshaped triangles before easing them into the underlying crown.
    faces = np.asarray([tuple(face.vertices) for face in mesh.polygons])
    a, b, c = p[faces].transpose(1, 0, 2)
    area = np.cross(b - a, c - a)
    normals = np.zeros_like(p)
    for corners in faces.T:
        np.add.at(normals, corners, area)
    normals = unit(normals)
    alignment = np.sum(normals * targets, axis=1)
    sign = np.where(alignment < 0., -1., 1.)
    targets *= sign[:, None]
    # Ease only into a direction visible from every face sharing the corner.
    facing = np.sum(unit(area)[:, None] * targets[faces], axis=2)
    margin = np.ones(len(p))
    np.minimum.at(margin, faces, facing)
    weight = (strength * .722 * smooth(.035, .57, margin))[:, None]
    custom = unit(normals * (1. - weight) + targets * weight)
    # At the knot a broad face can outweigh the much smaller, turned
    # triangle at its tip even before easing towards the crown.
    fitted = hair_frames.fit_normals(p, faces, custom)
    mesh.normals_split_custom_set_from_vertices(fitted.tolist())
    mesh.update()
    verify(cards)


def sections(cards):
    bounds = components(cards.data)
    require(np.all(np.diff(bounds) % 3 == 0) and np.min(np.diff(bounds)) >= 9, f"Broken sections in {cards.name}")
    for start, end in pairwise(bounds):
        yield slice(start, end)


def fall(cards):
    """Smooth the last turn of each long card after binding, without moving its centre line."""
    mesh = cards.data
    p = positions(cards)
    faces = np.asarray([tuple(face.vertices) for face in mesh.polygons])
    require(faces.shape == (len(mesh.polygons), 3), f"Expected triangles in {cards.name}")
    corner_normals = np.asarray([tuple(n.vector) for n in mesh.corner_normals])
    shading = np.empty_like(p)
    shading[faces.ravel()] = corner_normals
    require(np.allclose(shading[faces.ravel()], corner_normals, rtol=0., atol=.0002), f"Split corner normals on {cards.name}")
    for row in sections(cards):
        hair_frames.untwist(p[row].reshape(-1, 3, 3))
    mesh.vertices.foreach_set("co", p.astype(np.float32).ravel())
    mesh.update()
    fitted = hair_frames.fit_normals(p, faces, shading)
    mesh.normals_split_custom_set_from_vertices(fitted.tolist())
    mesh.update()


def ease_ends(cards, original, points):
    """Keep the original drape above the shoulder. Allow the tips to turn into the gust."""
    tips = []
    for row in sections(cards):
        rest = original[row].reshape(-1, 3, 3)
        lock = points[row].reshape(-1, 3, 3)
        hair_frames.ease_tip(lock)
        # The bend starts at the nape. Finish turning the whole section
        # before its tip curls upwards, avoiding a twist across the centre.
        turn = smooth(1.432, 1.184, rest[:, 1, 2])
        gust = np.sin(35. * rest[len(rest) // 2, 1, 1] + 9. * rest[-1, 1, 2])
        hair_frames.comb_lengths(rest, lock, turn, tip_width=.243, gust=gust, riverside=True)
        hair_frames.advance_tip(lock)
        require(len(rest) >= hair_frames.TIP_ROWS, f"Short windblown lock on {cards.name}")
        tips.append(row.stop + np.arange(1 - 3 * hair_frames.TIP_ROWS, 0, 3))

    # The final sections turn across the wind. Skin each edge with the
    # centre of its own section so a narrow tip cannot fold inside out.
    guide = np.asarray(tips)
    centres = np.zeros((len(guide), hair_frames.TIP_ROWS, len(cards.vertex_groups)))
    for i, row in enumerate(guide):
        for j, vertex in enumerate(row):
            for value in cards.data.vertices[int(vertex)].groups:
                centres[i, j, value.group] = value.weight
    weights = hair_frames.tip_weights(centres, original[guide])
    vertices = guide[:, :, None] + np.array([-1, 0, 1])
    for group in cards.vertex_groups:
        group.remove(vertices.ravel().tolist())
    for i, j, group in zip(*np.nonzero(weights), strict=True):
        cards.vertex_groups[int(group)].add(vertices[i, j].tolist(), float(weights[i, j, group]), "REPLACE")


# Blender and a USD renderer can choose different diagonals for the same
# quad. Use all four possible triangles for normals and contact checks.
QUAD_TRIANGLES = ((0, 1, 2), (0, 2, 3), (0, 1, 3), (1, 2, 3))


def draped(cards, points):
    """Rebuild the normal field after the curtain has changed shape in bind space."""
    mesh = cards.data
    faces = np.asarray([tuple(face.vertices) for face in mesh.polygons])
    require(faces.ndim == 2 and faces.shape[1] in (3, 4), f"Unexpected hair sections in {cards.name}")
    if faces.shape[1] == 4:
        faces = faces[:, QUAD_TRIANGLES].reshape(-1, 3)
    normals = hair_frames.fit_normals(points, faces)
    mesh.vertices.foreach_set("co", points.astype(np.float32).ravel())
    mesh.update()
    mesh.normals_split_custom_set_from_vertices(normals.tolist())
    mesh.update()


def check_folds(xyz, triangles, bounds, label):
    """Different ribbons overlap by design. Faces of one connected ribbon must stay disjoint off their seams."""
    groups = np.repeat(np.arange(len(bounds) - 1), np.diff(bounds))
    strips = groups[triangles[:, 0]]
    require(np.all(groups[triangles] == strips[:, None]), f"Crossed hair components in {label}")
    tree = BVHTree.FromPolygons(xyz.tolist(), triangles.tolist(), all_triangles=True)
    for i, j in tree.overlap(tree):
        if i < j and strips[i] == strips[j]:
            require(not set(triangles[i]).isdisjoint(triangles[j]), f"{label} folds back at its faces {i}, {j}")


def verify(cards):
    mesh = cards.data
    bounds = components(mesh)
    if cards.name == "HairCards_LOD0_crown":
        require(len(bounds) == 97 and np.all(np.diff(bounds) % 3 == 0), "Damaged combed locks")
        require(all(len(f.vertices) == 3 for f in mesh.polygons), "Unexpected crown polygons")
    mesh.calc_loop_triangles()
    triangles = np.asarray([tuple(face.vertices) for face in mesh.loop_triangles])
    loops = np.asarray([tuple(face.loops) for face in mesh.loop_triangles])
    xyz = positions(cards)
    check_folds(xyz, triangles, bounds, cards.name)
    shading = np.asarray([tuple(n.vector) for n in mesh.corner_normals])
    check_hair_faces(xyz[triangles], shading[loops], f"Blender {cards.name}")
    return len(bounds) - 1, len(triangles)


def verify_groom(stage, manifest):
    """Inspect each connected lock and lash, then match the material regions used by the renderer."""
    objects = [obj for obj in stage.objects if obj.type == "MESH" and obj.get("group") == "hair"]
    slots = {}
    counts = []
    for obj in objects:
        counts.append(verify(obj))
        mesh = obj.data
        require(len(mesh.materials), f"Missing material on {obj.name}")
        sizes = np.bincount([t.material_index for t in mesh.loop_triangles], minlength=len(mesh.materials))
        for index, (finish, count) in enumerate(zip(mesh.materials, sizes, strict=True)):
            require(finish and count > 0, f"Unused material slot {index} on {obj.name}")
            slots[f"{obj.name}_{index}"] = (finish.name, 3 * int(count))
    check_groom_slots(manifest, slots)
    pieces, faces = np.sum(counts, axis=0)
    print(f"Verified {len(objects)} hair meshes, {pieces:,} connected pieces and {faces * 3:,} oriented corners")
