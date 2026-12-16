"""Convert the Pingxi trees to continuous branches for both painted and clay atlas views."""

import math

import numpy as np

# The source has one trunk and either 18 × 5 or 19 × 4 individual branch sprays.
# Keep a whole spray when reducing density, so its leaflets never part from their wood.
SIDE_SHOOTS = 8
LEAVES = 3
WOOD_FACES = 3 * (1 + SIDE_SHOOTS)
LEAF_FACES = 2 * LEAVES * SIDE_SHOOTS
ROLES = ("elm_twigs", "elm_leaves", "leaf_sprays", "tree_template")


def normalized(vectors):
    lengths = np.linalg.norm(vectors, axis=-1, keepdims=True)
    if not np.all(np.isfinite(lengths)) or np.any(lengths < 1e-12):
        raise ValueError("Collapsed branch or normal")
    return vectors / lengths


def surface(key, geometry):
    positions, triangles = geometry
    p, tri = np.asarray(positions, dtype="f"), np.asarray(triangles, dtype="I")
    a, b, c = (p[indices] for indices in tri.T)
    face = np.cross(b - a, c - a)
    normals = np.zeros_like(p)
    for indices in tri.T:
        np.add.at(normals, indices, face)
    return key, p, normalized(normals), None, None, tri


def twig(geometry, start, end, radius):
    points, triangles = geometry
    direction = normalized(end - start)
    side = normalized(np.cross(direction, (0, 0, 1) if abs(direction[2]) < .98 else (1, 0, 0)))
    lateral = np.cross(direction, side)
    base = len(points)
    # The twig narrows to a point beyond the terminal blades.
    for i in range(3):
        angle = i * math.tau / 3
        points.append(start + radius * (math.cos(angle) * side + math.sin(angle) * lateral))
        triangles.append((base + i, base + (i + 1) % 3, base + 3))
    points.append(end)


def elm_parts(mesh, slot, points, material):
    guides = [list(f.vertices) for f in mesh.polygons if f.material_index == slot]
    wood, blades = ([], []), ([], [])
    bark, = (mat for mat in mesh.materials if mat != material)
    rng = np.random.default_rng(7243)
    stem_u, _ = material["stem_uv"]
    for a, b in zip(guides[::2], guides[1::2], strict=True):
        if len(a) != 4 or len(b) != 4 or [a[3], a[2]] != b[:2]:
            raise ValueError("Expected paired elm quads in the original UV orientation")
        start = points[a[0]] * (1 - stem_u) + points[a[1]] * stem_u
        tip = points[b[2:]].mean(axis=0)
        axis = tip - start
        length = np.linalg.norm(axis)
        width = (points[a[1]] - points[a[0]]) * .5
        twig(wood, start, tip, length * .009)
        for j in range(SIDE_SHOOTS):
            t = (j + 1) / (SIDE_SHOOTS + 1)
            root = start + axis * (t - .062)
            sign = 1 if j % 2 else -1
            reach = (1 - abs(t - .38) * .73) * sign * rng.uniform(.61, .9)
            shoot = width * reach + axis * rng.uniform(.097, .196)
            twig(wood, root, root + shoot, length * .0041)
            for k in range(LEAVES):
                stem = root + shoot * (.223 + .32 * k)
                midrib = axis * rng.uniform(.114, .203) + width * sign * rng.uniform(.117, .288)
                midrib[2] += rng.uniform(-.069, .071) * length
                side = normalized(np.cross(midrib, (0., 0., 1.))) * (.31 * np.linalg.norm(midrib))
                centre = stem + .485 * midrib
                vertices, faces = blades
                offset = len(vertices)
                vertices.extend((stem, centre + side, stem + midrib, centre - side))
                faces.extend(((offset, offset + 1, offset + 2), (offset, offset + 2, offset + 3)))
    yield surface((bark.name, "twig"), wood)
    yield surface((material.name, "leaves"), blades)


def thin_sprays(parts, pixels):
    """The root, trunk and major limbs are small. Preserve them exactly, including their sockets."""
    out = []
    count = None
    for part in parts:
        key, points, normals, _, _, faces = part
        if not key[1]:
            out.append(part)
            continue
        stride = {"twig": WOOD_FACES, "leaves": LEAF_FACES}[key[1]]
        groups = faces.reshape(-1, stride, 3)
        if count is not None and count != len(groups):
            raise ValueError("Leaf and branch groups do not match")
        count = len(groups)
        # Each major limb keeps at least one branch, including the first and last.
        keep = min(count, max(20, round(.042 * pixels)))
        selected = np.rint(np.linspace(0, count - 1, keep)).astype(int)
        ids, local = np.unique(groups[selected], return_inverse=True)
        out.append((key, points[ids], normals[ids], None, None, local.reshape(-1, 3)))
    if count not in (76, 90) or len(out) != 3:
        raise ValueError("Incomplete elm")
    return out


def root_ring(points):
    """Find the actual lower ring after removing UV and normal splits in the bark."""
    root = np.unique(points[points[:, 2] < points[:, 2].min() + .145], axis=0)
    if len(root) not in (6, 9):
        raise ValueError(f"Expected a windbreak or elm trunk, got {len(root)} root points")
    delta = root - root.mean(axis=0)
    return root[np.argsort(np.arctan2(delta[:, 1], delta[:, 0]))]


def crown(base, top, radius, detail):
    """Angular clusters around a tapered trunk. The centreline runs from wood to foliage."""
    count, pairs = ((6, 2), (13, 3), (26, 5))[detail]
    rng = np.random.default_rng(913 + int(np.rint(100 * radius.sum())))
    points, faces, pigments = [], [], []
    for i in range(count):
        f = (i + .5) / count
        angle = i * 2.399963 + rng.uniform(-.29, .29)
        axis = np.array((math.cos(angle), math.sin(angle), 0.)) * radius
        across = np.array((-math.sin(angle), math.cos(angle), 0.)) * radius
        height = -.843 + f * 1.68
        root = top + (base - top) * (radius[2] * (1.1 - height) / (top[2] - base[2]))
        spread = (.795 + .32 * math.sin(f * math.pi)) * (1 - .365 * f**5)
        reach = rng.uniform(.763, 1.27) * spread
        tip = root + reach * axis + (0., 0., radius[2] * rng.uniform(.154, .472))
        mid = np.linspace(root, tip, pairs + 1)
        mid[:, 2] -= .169 * radius[2] * np.sin(np.linspace(0, np.pi, pairs + 1))
        start = len(points)
        points.extend(mid)
        color = np.array((.09, .139, .058)) * (.443 + .664 * f) * rng.uniform(.754, 1.177)
        pigments.extend(color * (.61 + .49 * u) for u in np.linspace(0., 1., pairs + 1))
        # The first two triangles meet inside the trunk, the last pair ends at the apex.
        for j in range(pairs):
            for sign in (-1, 1):
                width = sign * rng.uniform(.184, .513) * spread
                corner = mid[j + 1] + width * across + axis * rng.uniform(-.17, .164)
                corner[2] += radius[2] * rng.uniform(-.244, .188)
                a, b, c = start + j, start + j + 1, len(points)
                points.append(corner)
                pigments.append(color * rng.uniform(.781, 1.28))
                faces.append((a, b, c) if sign == 1 else (a, c, b))
    return (points, faces), np.asarray(pigments, dtype="f")


def distant_tree(parts, detail):
    """Preserve the actual root ring. The very first bark batch may be an elevated twig."""
    trunk = min((part for part in parts if not part[0][1]), key=lambda part: part[1][:, 2].min())
    root = root_ring(trunk[1])
    foliage = [p for p in parts if p is not trunk and p[0][1] != "twig"]
    points = np.concatenate([p[1] for p in foliage])
    centre = np.median(points, axis=0)
    radius = np.quantile(abs(points - centre), .96, axis=0)
    if np.any(radius < .05):
        raise ValueError("Invalid tree crown")
    n = len(root)
    base = root.mean(axis=0)
    top = centre + (0., 0., radius[2] * 1.10)
    wood = (list(root), [])
    wood[0].extend(top + .145 * (root - base))
    for i in range(n):
        j = (i + 1) % n
        wood[1].extend(((i, j, j + n), (i, j + n, i + n)))
    blades, tint = crown(base, top, radius, detail)
    key = (foliage[len(foliage) // 2][0][0], "crown")
    key, p, normal, uv, _, faces = surface(key, blades)
    return [(key, p, normal, uv, tint, faces), surface(trunk[0], wood)]


def folded_leaves(part, pixels):
    """Keep the roots, tips, midribs and chart edges of all 48 foreground leaves on each spray."""
    key, points, normals, uv, tint, faces = part
    if len(points) != 48 * 6 * 3 or len(faces) != 48 * 20 or uv is None or tint is not None:
        raise ValueError(f"Unexpected elm leaf layout on {key}")
    if pixels >= 1024:
        return part
    rows = (0, 2, 3, 5) if pixels >= 512 else (0, 2, 5)
    ids = np.arange(len(points)).reshape(-1, 6, 3)[:, rows].ravel()
    corners = np.arange(len(ids), dtype="I").reshape(-1, len(rows), 3)[:, :-1, :-1].ravel()
    triangles = (corners[:, None] + np.array((0, 3, 4, 0, 4, 1), dtype="I")).reshape(-1, 3)
    return key, points[ids], normals[ids], uv[ids], None, triangles


def grove(parts, role, pixels, distant):
    # A hero tree has two meshes per twig. Neither half is a whole tree.
    if role == "elm_twigs":
        return parts
    if role == "elm_leaves":
        sprig, = parts
        return [folded_leaves(sprig, pixels)]
    if distant:
        return distant_tree(parts, 2 if pixels >= 128 else 1 if pixels >= 64 else 0)
    if role == "leaf_sprays":
        return thin_sprays(parts, pixels)
    if role == "tree_template":
        return parts
    raise ValueError(f"Unexpected grove role {role}")


def verify_roots(stage, placements, basis):
    """Every root corner in the camera's orbit must still be referenced by a USD triangle."""
    from mathutils.kdtree import KDTree
    from pxr import UsdGeom

    templates, rings = {}, []
    for obj, matrix, _ in placements:
        if obj.original.get("asset_role") not in ("tree_template", "leaf_sprays"):
            continue
        key = obj.data.as_pointer()
        if key not in templates:
            points = np.empty((len(obj.data.vertices), 3), dtype="f")
            obj.data.vertices.foreach_get("co", points.ravel())
            templates[key] = root_ring(points)
        rings.append((templates[key] @ matrix[:3, :3].T + matrix[:3, 3]) @ basis.T)
    if len(templates) != 9 or not rings:
        raise ValueError("Missing Pingxi tree prototypes")
    indexed = []
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        material = prim.GetCustomDataByKey("sourceMaterial")
        if not isinstance(material, str):
            raise TypeError(f"Missing material provenance at {prim.GetPath()}")
        if "bark" not in material.lower():
            continue
        mesh = UsdGeom.Mesh(prim)
        ids = np.unique(np.asarray(mesh.GetFaceVertexIndicesAttr().Get()))
        indexed.append(np.asarray(mesh.GetPointsAttr().Get())[ids])
    if not indexed:
        raise ValueError("No timber in the Pingxi atlas")
    data = np.concatenate(indexed)
    tree = KDTree(len(data))
    for i, p in enumerate(data):
        tree.insert(p, i)
    tree.balance()
    # Float32 at the far edge of the 560 m landscape has a spacing of about 0.061 mm.
    wrong = [i for i, ring in enumerate(rings) if any(tree.find(p)[2] > .0001 for p in ring)]
    if wrong:
        raise ValueError(f"Lost root corners on {len(wrong)} of {len(rings)} Pingxi trees")
    print(f"Verified {len(rings)} trees and {sum(map(len, rings))} indexed root corners", flush=True)
