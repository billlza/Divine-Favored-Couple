"""The ICT-FaceKit light model as arrays in Blender space.

ICT-FaceKit (MIT, USC Institute for Creative Technologies) stores one OBJ per
shape in centimetres with +Y up and +Z out of the face. Everything here is in
metres with +Z up and the face looking down -Y, which is the convention of the
rest of the character pipeline. The subject's left is +X in both.
"""
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .fit import triangulate
from .paths import require

VERTEX_COUNT = 26719
POLYGON_COUNT = 26384
UV_COUNT = 28911
IDENTITY_COUNT = 100
CENTIMETRE = 0.01

# Half-open vertex ranges, from the table in the ICT-FaceKit README.
REGIONS = {
    "face": (0, 9409),
    "head_neck": (9409, 11248),
    "mouth_socket": (11248, 13294),
    "eye_socket_L": (13294, 13678),
    "eye_socket_R": (13678, 14062),
    "gums_tongue": (14062, 17039),
    "teeth": (17039, 21451),
    "eyeball_L": (21451, 23021),
    "eyeball_R": (23021, 24591),
    "lacrimal_L": (24591, 24795),
    "lacrimal_R": (24795, 24999),
    "eye_blend_L": (24999, 25023),
    "eye_blend_R": (25023, 25047),
    "eye_occlusion_L": (25047, 25199),
    "eye_occlusion_R": (25199, 25351),
    "lashes_L": (25351, 26035),
    "lashes_R": (26035, 26719),
}
SUBREGIONS = {
    "narrow_face": (0, 6706),
    "sclera_L": (21451, 22221),
    "iris_L": (22221, 23021),
    "sclera_R": (23021, 23791),
    "iris_R": (23791, 24591),
}
# Multi-PIE 68 landmark vertices, from the README. Index 0-16 jaw (subject's
# right to left), 17-21 right brow, 22-26 left brow, 27-30 nose bridge,
# 31-35 nose base, 36-41 right eye, 42-47 left eye, 48-59 outer lips,
# 60-67 inner lips.
LANDMARKS_68 = (
    1225, 1888, 1052, 367, 1719, 1722, 2199, 1447, 966, 3661, 4390, 3927, 3924,
    2608, 3272, 4088, 3443, 268, 493, 1914, 2044, 1401, 3615, 4240, 4114, 2734,
    2509, 978, 4527, 4942, 4857, 1140, 2075, 1147, 4269, 3360, 1507, 1542, 1537,
    1528, 1518, 1511, 3742, 3751, 3756, 3721, 3725, 3732, 5708, 5695, 2081, 0,
    4275, 6200, 6213, 6346, 6461, 5518, 5957, 5841, 5702, 5711, 5533, 6216,
    6207, 6470, 5517, 5966,
)

# Widest point of each nose wing: the most lateral skin vertex of the nose whose
# normal points sideways on the neutral mesh. Not part of the published landmarks.
ALARE_LEFT, ALARE_RIGHT = 5214, 4749
# The base's lash cards, six to an eye, three along each lid: each a grid of rows of this many vertices along the lid,
# the row at the top of its texture on the lid's margin and the next this far below it in the texture.
LASH_ROW_LENGTH = 19
LASH_ROW_GAP = 0.014


def to_blender(points):
    """ICT centimetres (+Y up, +Z front) to metres (+Z up, -Y front)."""
    points = np.asarray(points, dtype=np.float64)
    return np.stack([points[..., 0], -points[..., 2], points[..., 1]], axis=-1) * CENTIMETRE


# A coordinate as the head base writes it: digits with an optional sign, point and exponent. Python's float()
# would also take "1_0", "nan" or "infinity".
_NUMBER = re.compile(rb"[-+]?(?:[0-9]+[.]?[0-9]*|[.][0-9]+)(?:[eE][-+]?[0-9]+)?")


def _numbers(path, tokens, what):
    """``tokens`` read as finite numbers; anything else stops the read."""
    strange = [token for token in tokens if _NUMBER.fullmatch(token) is None]
    if strange:
        raise RuntimeError(f"{path} has {what} values that are not plain numbers, such as {strange[0].decode('ascii', 'replace')!r}")
    values = np.array(tokens, dtype=np.float64)
    require(bool(np.isfinite(values).all()), f"{path} contains non-finite {what} values")
    return values


def _rows(lines, tag, size, path, what):
    """The values of every line starting with ``tag``, each of which must hold exactly ``size`` numbers."""
    rows = [line.split()[1:] for line in lines if line.startswith(tag)]
    require(all(len(row) == size for row in rows), f"{path} has malformed {what} rows: each needs exactly {size} numbers")
    return _numbers(path, [token for row in rows for token in row], what).reshape(len(rows), size)


def read_obj_vertices(path):
    """Vertex positions of one OBJ, in file order and file units."""
    rows = _rows(Path(path).read_bytes().split(b"\n"), b"v ", 3, path, "vertex")
    require(len(rows) == VERTEX_COUNT, f"{path} has {len(rows)} vertices, expected {VERTEX_COUNT}")
    return rows


def _corner(path, token):
    """Zero-based vertex and UV index of one face corner written ``v/vt`` or ``v/vt/vn``."""
    parts = token.split(b"/")
    require(len(parts) >= 2 and parts[1] != b"", f"{path} face corner without UV: {token.decode('ascii', 'replace')}")
    positive = all(part.isdigit() and int(part) >= 1 for part in parts[:2])
    require(positive, f"{path} face corner with an index that is not a positive whole number: {token.decode('ascii', 'replace')}")
    return int(parts[0]) - 1, int(parts[1]) - 1


def read_obj_topology(path):
    """Polygons, UVs and per-polygon material names of the neutral OBJ.

    Every polygon has at least three corners, and every index names a vertex of the head base and a UV of the file.
    """
    data = Path(path).read_bytes()
    require(data.isascii(), f"{path} is not an ASCII OBJ file")
    lines = data.split(b"\n")
    uvs = _rows(lines, b"vt ", 2, path, "UV")
    corners, corner_uvs, offsets, materials, names = [], [], [0], [], []
    current = None
    for line in lines:
        if line.startswith(b"usemtl "):
            require(len(line.split()) == 2, f"{path} has a material line without exactly one name")
            name = line.split()[1].decode("ascii")
            if name not in names:
                names.append(name)
            current = names.index(name)
        elif line.startswith(b"f "):
            require(current is not None, f"{path} has a face before any material")
            tokens = line.split()[1:]
            require(len(tokens) >= 3, f"{path} has a face with fewer than three corners")
            for vertex, uv in (_corner(path, token) for token in tokens):
                corners.append(vertex)
                corner_uvs.append(uv)
            offsets.append(len(corners))
            materials.append(current)
    topology = {
        "uv": uvs.astype(np.float32),
        "poly_verts": np.array(corners, dtype=np.int32),
        "poly_uvs": np.array(corner_uvs, dtype=np.int32),
        "poly_offsets": np.array(offsets, dtype=np.int32),
        "poly_material": np.array(materials, dtype=np.uint8),
        "material_names": np.array(names),
    }
    _check_topology(path, topology, VERTEX_COUNT)
    return topology


def _check_topology(path, topology, vertex_count):
    """Polygons of at least three corners whose indices name existing vertices, UVs and materials; finite UVs."""
    corners, uvs, offsets = topology["poly_verts"], topology["poly_uvs"], topology["poly_offsets"]
    require(len(offsets) >= 2, f"{path} has no polygons")
    require(offsets[0] == 0 and offsets[-1] == len(corners) == len(uvs), f"{path}: polygon corners and offsets disagree")
    require(bool((np.diff(offsets) >= 3).all()), f"{path} has a polygon with fewer than three corners")
    require(corners.min() >= 0 and corners.max() < vertex_count, f"{path} has a polygon corner outside the vertices")
    require(uvs.min() >= 0 and uvs.max() < len(topology["uv"]), f"{path} has a polygon corner outside the UVs")
    require(len(topology["poly_material"]) == len(offsets) - 1, f"{path}: polygons and their materials disagree")
    require(bool((topology["poly_material"] < len(topology["material_names"])).all()), f"{path} has a polygon with an unknown material")
    require(bool(np.isfinite(topology["uv"]).all()), f"{path} contains non-finite UVs")


@dataclass(frozen=True)
class IctModel:
    neutral: np.ndarray          # (V, 3) metres
    identity: np.ndarray         # (100, V, 3) deltas
    expression: np.ndarray       # (E, V, 3) deltas
    expression_names: tuple
    uv: np.ndarray               # (T, 2)
    poly_verts: np.ndarray       # (L,)
    poly_uvs: np.ndarray         # (L,)
    poly_offsets: np.ndarray     # (P + 1,)
    poly_material: np.ndarray    # (P,)
    material_names: tuple

    @staticmethod
    def load(path):
        path = Path(path)
        require(path.is_file(), f"Packed ICT model is missing: {path}. Run stages/s00_fetch.py first.")
        with np.load(path, allow_pickle=False) as pack:
            model = IctModel(
                neutral=pack["neutral"].astype(np.float64),
                identity=pack["identity"].astype(np.float64),
                expression=pack["expression"].astype(np.float64),
                expression_names=tuple(str(name) for name in pack["expression_names"]),
                uv=pack["uv"],
                poly_verts=pack["poly_verts"],
                poly_uvs=pack["poly_uvs"],
                poly_offsets=pack["poly_offsets"],
                poly_material=pack["poly_material"],
                material_names=tuple(str(name) for name in pack["material_names"]),
            )
        require(model.neutral.shape == (VERTEX_COUNT, 3), "Packed neutral mesh has the wrong shape")
        require(model.identity.shape == (IDENTITY_COUNT, VERTEX_COUNT, 3), "Packed identity modes have the wrong shape")
        require(model.expression.shape[1:] == (VERTEX_COUNT, 3), "Packed expressions have the wrong shape")
        require(len(model.expression_names) == model.expression.shape[0], "Expression names and shapes disagree")
        require(len(model.poly_offsets) == POLYGON_COUNT + 1, "Packed topology has the wrong polygon count")
        for name in ("neutral", "identity", "expression"):
            require(bool(np.isfinite(getattr(model, name)).all()), f"Packed {name} positions are not all finite numbers")
        topology = {"uv": model.uv, "poly_verts": model.poly_verts, "poly_uvs": model.poly_uvs, "poly_offsets": model.poly_offsets,
                    "poly_material": model.poly_material, "material_names": model.material_names}
        _check_topology(path, topology, VERTEX_COUNT)
        return model

    def shape(self, expression=None):
        """Vertex positions for named expression weights."""
        points = self.neutral.copy()
        for name, weight in (expression or {}).items():
            require(name in self.expression_names, f"Unknown expression: {name}")
            points += weight * self.expression[self.expression_names.index(name)]
        return points

    def polygons(self):
        """Polygons as lists of vertex indices."""
        return [
            self.poly_verts[self.poly_offsets[i]:self.poly_offsets[i + 1]].tolist()
            for i in range(len(self.poly_offsets) - 1)
        ]


# Object name -> materials of the source mesh that make it up.
PARTS = {
    "Skin": ("M_Face", "M_BackHead"),
    "GumsTongue": ("M_GumsTongue",),
    "Teeth": ("M_Teeth",),
    "Sclera_L": ("M_ScleraLeft",),
    "Iris_L": ("M_IrisLeft",),
    "Sclera_R": ("M_ScleraRight",),
    "Iris_R": ("M_IrisRight",),
    "Lacrimal": ("M_LacrimalFluid",),
    "EyeBlend": ("M_EyeBlend",),
    "EyeOcclusion": ("M_EyeOcclusion",),
    "Lashes": ("M_EyeLashes",),
}


def mirrored_parts():
    """Every region's vertex range with the range of its mirror image: a sided region's other side, or itself.

    This is what ``fit.mirror_pairs`` searches, so that no vertex pairs with a vertex of another mesh.
    """
    other = {"L": "R", "R": "L"}
    parts = []
    for name, span in REGIONS.items():
        side = name.rsplit("_", 1)[-1]
        parts.append((span, REGIONS[f"{name[:-1]}{other[side]}"] if side in other else span))
    return parts


def polygon_loops(model, chosen):
    """The loops of the polygons ``chosen`` (indices of the mesh's polygons), one polygon after another, and the loop
    each of them starts at among those."""
    starts, stops = model.poly_offsets[chosen], model.poly_offsets[chosen + 1]
    loops = np.concatenate([np.arange(a, b) for a, b in zip(starts, stops)])
    return loops, np.concatenate([[0], np.cumsum(stops - starts)[:-1]]).astype(np.int32)


def part_arrays(model, materials):
    """Compact polygon arrays of the polygons that use the given materials.

    Returns the source vertex indices used, the per-loop compact vertex index,
    the loop start of each polygon, and the per-loop UV.
    """
    wanted = [model.material_names.index(name) for name in materials]
    chosen = np.nonzero(np.isin(model.poly_material, wanted))[0]
    require(len(chosen) > 0, f"No polygons use {materials}")
    loops, loop_starts = polygon_loops(model, chosen)
    vertices = model.poly_verts[loops]
    used = np.unique(vertices)
    remap = np.full(len(model.neutral), -1, dtype=np.int32)
    remap[used] = np.arange(len(used), dtype=np.int32)
    return used, remap[vertices], loop_starts, model.uv[model.poly_uvs[loops]]


def skin_triangles(model):
    """Triangles of the skin surface, as source vertex indices."""
    used, loop_vertices, loop_starts, _ = part_arrays(model, PARTS["Skin"])
    return used[triangulate(loop_vertices, loop_starts)]


def edges(model):
    """The edges of the whole source mesh, each once: pairs of source vertex indices, the lower first, in order, ``(E, 2)``."""
    starts, stops = model.poly_offsets[:-1], model.poly_offsets[1:]
    pairs = set()
    for start, stop in zip(starts, stops):
        loop = model.poly_verts[start:stop]
        for index in range(len(loop)):
            a, b = int(loop[index]), int(loop[(index + 1) % len(loop)])
            pairs.add((min(a, b), max(a, b)))
    return np.array(sorted(pairs), dtype=np.int64)


def lash_rows(model, side):
    """The roots of the lash cards along the upper and along the lower lid of one eye: for each lid, an array of vertex
    indices with a row for each of its three cards, each row from the inner corner out.

    Which card belongs to which lid is read on the base at rest, where the upper lid's cards stand well above the lower
    lid's, and so is the same in every expression: shut, the upper lid comes down past the lower one, and its cards with it.
    """
    start, stop = REGIONS[f"lashes_{side}"]
    parent = list(range(stop - start))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for polygon in model.polygons():
        if start <= polygon[0] < stop:
            for vertex in polygon[1:]:
                parent[find(vertex - start)] = find(polygon[0] - start)
    height = {}
    for index in range(len(model.poly_offsets) - 1):
        for loop in range(model.poly_offsets[index], model.poly_offsets[index + 1]):
            vertex = int(model.poly_verts[loop])
            if start <= vertex < stop:
                height.setdefault(vertex, float(model.uv[model.poly_uvs[loop], 1]))
    cards = {}
    for vertex in range(start, stop):
        cards.setdefault(find(vertex - start), []).append(vertex)
    require(len(cards) == 6, f"Expected six lash cards for the {side} eye, found {len(cards)}")
    roots = []
    for members in cards.values():
        members = np.array(members)
        heights = np.array([height[int(vertex)] for vertex in members])
        # A card is a grid of rows across its width; the row at the top of its texture lies on the lid margin.
        row = members[heights > heights.max() - LASH_ROW_GAP]
        require(len(row) == LASH_ROW_LENGTH, f"A lash card has {len(row)} root vertices where the head base has {LASH_ROW_LENGTH}")
        roots.append(row[np.argsort(np.abs(model.neutral[row, 0]))])
    roots.sort(key=lambda row: float(model.neutral[row, 2].mean()))
    return np.array(roots[3:]), np.array(roots[:3])
