"""Independent checks on the saved Blender surfaces at rest and through the two extremes of a glance."""

from functools import cached_property
from itertools import combinations, product

import numpy as np
from build_wanqing_region_study import ground_height
from landscape import require
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pingxi_layout import road
from pingxi_materials import SURFACE_UV
from pingxi_palms import SPAN, UV

from .forms import smooth
from .palms import DIGITS
from .sight import check_blink

# These counts describe what each hand actually carries. The porter's second arm hangs at his side.
LOADS = {"mender": ("Cloth parcel", 1, 2), "porter": ("Load straps", 1, 1), "dyer": ("Cloth parcel", 3, 2)}


class Surface:
    def __init__(self, obj, turn=0.):
        self.obj = obj
        self.detail = obj.get("detail")
        self.turn = turn
        corners = self.points if turn else [obj.matrix_world @ Vector(v) for v in obj.bound_box]
        self.low, self.high = np.min(corners, axis=0), np.max(corners, axis=0)

    @cached_property
    def points(self):
        obj = self.obj
        local = np.empty((len(obj.data.vertices), 3), np.float32)
        obj.data.vertices.foreach_get("co", local.ravel())
        matrix = np.asarray(obj.matrix_world)
        xyz = local @ matrix[:3, :3].T + matrix[:3, 3]
        if self.turn:
            # Match the Y-up Metal vertex rotation here in Blender's Z-up coordinates.
            pivot = np.asarray(obj.parent.matrix_world @ Vector(obj.parent["neck"]))
            angle = self.turn * smooth(-.006, .052, xyz[:, 2] - pivot[2])
            x, y = (xyz[:, :2] - pivot[:2]).T
            c, s = np.cos(angle), np.sin(angle)
            xyz[:, :2] = pivot[:2] + np.column_stack((x * c - y * s, x * s + y * c))
        return xyz

    @cached_property
    def triangles(self):
        # Match export_pingxi. Retessellating a twisted quad in world space
        # can flip its diagonal and shift the apparent seam by millimetres.
        mesh = self.obj.data
        mesh.calc_loop_triangles()
        triangles = np.empty((len(mesh.loop_triangles), 3), np.int32)
        mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
        return triangles

    @cached_property
    def tree(self):
        return BVHTree.FromPolygons(self.points.tolist(), self.triangles.tolist(), all_triangles=True)

    def separate(self, other):
        if np.all(self.low <= other.high) and np.all(self.high >= other.low):
            require(not self.tree.overlap(other.tree),
                    f"{self.obj.name} meets {other.obj.name} at yaw offset {self.turn}")

    def unfolded(self):
        for a, b in self.tree.overlap(self.tree):
            if a < b:
                require(set(self.triangles[a]).intersection(self.triangles[b]), f"Fold through {self.obj.name}, triangles {a} and {b}")

    def gap(self, other):
        return min(min(b.tree.find_nearest(point)[3] for point in a.points) for a, b in ((self, other), (other, self)))


def family(parts, *names):
    return [p for p in parts if p.detail in names]


def check_wrap(parts):
    ties = family(parts, "Wrapped hair band", "Rolled headband edge", "Running headband stitches")
    hair = family(parts, "Combed hair", "Swept locks and side hair", "Tied hair", "Coiled locks")
    require(len(ties) == 3 and len(hair) == 4, "Missing head wrap or locks")
    for textile, strand in product(ties, hair):
        textile.separate(strand)
    gap = min(b.tree.find_nearest(p)[3] for a in ties for b in hair for p in a.points)
    require(.0005 < gap < .003, "Head wrap is loose or clipping the comb")
    return round(1000 * gap, 3)


def check_weave(parts):
    """Count discontinuities on the saved UVs and test both diagonals of each cloth quad."""
    charts = [p for p in parts if "pattern_seams" in p.obj]
    require(len(family(charts, "Carry sleeve")) == 2 and len(family(charts, "Work coat")) == 1, "Missing cloth patterns")
    sleeves = []
    for surface in charts:
        obj = surface.obj
        mesh = obj.data
        corners = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", corners)
        uv = np.empty((len(corners), 2), np.float32)
        mesh.uv_layers[SURFACE_UV].uv.foreach_get("vector", uv.ravel())
        cuts = obj["pattern_seams"]
        n = len(mesh.vertices)
        duplicates = len(np.unique(np.column_stack((corners, uv)), axis=0)) - n
        # Tubes have one more ring of vertices than rows of quads.
        columns = n - len(mesh.polygons)
        require(cuts in (0, 1, 2) and (not cuts or (columns > 0 and n % columns == 0)), f"Invalid garment cut on {obj.name}")
        expected = cuts * (n // columns) if cuts else 0
        require(duplicates == expected, f"Discontinuous threads on {obj.name}, {duplicates} extra UVs, expected {expected}")
        quads = uv.reshape(-1, 4, 2)
        edges = np.roll(quads, -1, axis=1) - quads
        cross = edges[:, :, 0] * np.roll(edges[:, :, 1], -1, axis=1) - edges[:, :, 1] * np.roll(edges[:, :, 0], -1, axis=1)
        require(cross.min() > 0, f"Inverted or collapsed cloth on {obj.name}")
        if surface.detail == "Carry sleeve":
            shape = surface.points[corners].reshape(-1, 4, 3)
            lengths = np.linalg.norm(shape - np.roll(shape, -1, axis=1), axis=2)
            sleeves.append(np.linalg.norm(edges, axis=2) / lengths)
    ratios = np.stack(sleeves)
    require(.65 < ratios.min() and ratios.max() < 1.7, "Strained sleeve pattern")
    return {"charts": len(charts), "sleeve_length_ratios": [round(float(v), 4) for v in (ratios.min(), ratios.max())]}


def shoulder_straps(parts):
    """Check both rolled edges at each shoulder and prove that every lashing meets a strap."""
    straps, = family(parts, "Load straps")
    bindings, = family(parts, "Strap lashings")
    coat, = family(parts, "Work coat")
    straps.unfolded()
    bindings.unfolded()
    straps.separate(coat)
    for neighbour in family(parts, "Carry sleeve", "Shoulder welt", "Weathered hand", "Work coat"):
        bindings.separate(neighbour)
    require(len(straps.points) == 4 * 89 * 8 and len(bindings.points) == 48 * 24 * 5, "Incomplete basket harness")
    tied = {int(bindings.triangles[a, 0]) // (24 * 5) for a, _ in bindings.tree.overlap(straps.tree)}
    require(tied == set(range(48)), "A strap binding is loose")
    basket = family(parts, "Willow weave", "Willow stakes and rolled rim", "Lined willow pannier")
    require(len(basket) == 3, "Missing wickerwork")
    clearances = []
    for edge in straps.points.reshape(4, 89, 8, 3):
        for end in (edge[0], edge[-1]):
            require(min(part.tree.find_nearest(v)[3] for v in end for part in basket) < .002, "Lost the basket attachment")
        for ring in edge[16:28]:
            clearances.append(min(coat.tree.find_nearest(v)[3] for v in ring))
    require(.0001 < min(clearances) and max(clearances) < .0011, f"The carrier is not taking the weight on both shoulders: {clearances}")
    return [round(1000 * v, 4) for v in (min(clearances), max(clearances))]


def tailoring(parts):
    """Sew trim to its own panel without letting it cut the lining or the other flap."""
    coat, = family(parts, "Work coat")
    inset, = family(parts, "Linen under-jacket")
    inner, = family(parts, "Under-jacket seam")
    lapels = family(parts, "Crossed lapel", "Bound lapel", "Tacking thread")
    require(len(lapels) == 6 and all("front_flap" in p.obj for p in lapels), "Missing lapel assembly")
    layers = []
    for front in (False, True):
        layer = [p for p in lapels if p.obj["front_flap"] == front]
        panel, = family(layer, "Crossed lapel")
        trim, = family(layer, "Bound lapel")
        stitches, = family(layer, "Tacking thread")
        for item in (trim, stitches):
            require(item.tree.overlap(panel.tree), f"Lost the attachment on {item.obj.name}")
        layers.append(layer)
    for a, b in product(*layers):
        a.separate(b)
    for piece in lapels + [inset, inner]:
        piece.unfolded()
        piece.separate(coat)
    for piece, lining in product(lapels, (inset, inner)):
        piece.separate(lining)

    patches = family(parts, "Pieced linen")
    sleeves = family(parts, "Carry sleeve")
    welts = family(parts, "Shoulder welt")
    require(len(welts) == len(sleeves) == 2 and len(patches) >= 5, "Incomplete sleeves or repairs")
    for patch in patches:
        patch.unfolded()
        for other in [coat] + sleeves + welts:
            patch.separate(other)
    # Each section of the rolled seam is centred on both cuts, including the underside.
    gaps = []
    for welt in welts:
        welt.unfolded()
        sleeve, = [p for p in sleeves if p.tree.overlap(welt.tree)]
        require(len(welt.points) == 40 * 6, f"Short welt on {sleeve.obj.name}")
        rings = welt.points.reshape(40, 6, 3).mean(axis=1)
        for mesh in (sleeve, coat):
            gaps.extend(mesh.tree.find_nearest(c)[3] for c in rings)
    require(max(gaps) < .00001, f"Detached sleeve seam, maximum error {max(gaps)} m")
    return {"repairs": len(patches), "max_armhole_gap_mm": round(1000 * max(gaps), 5)}


def collar_fit(parts):
    """Check the folded edge itself at intermediate angles as well as the two stops."""
    face, = family(parts, "Face and neck")
    collar, = family(parts, "Folded inner collar")
    collar.unfolded()
    gaps = []
    for turn in np.linspace(-.23, .23, 9):
        moving = Surface(face.obj, turn) if turn else face
        moving.separate(collar)
        gaps.append(moving.gap(collar))
    require(.001 < min(gaps) and max(gaps) < .004, f"Loose or pinched collar on {face.obj.name}: {gaps}")
    return {"turns": len(gaps), "min_mm": round(1000 * min(gaps), 3), "max_mm": round(1000 * max(gaps), 3)}


def quilt(parts):
    """Each binding is a pair of continuous loops. Capped lengths leave eight open ends."""
    tie, = family(parts, "Quilt bindings")
    roll, = family(parts, "Cloth parcel")
    mesh = tie.obj.data
    neighbours = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        i, j = edge.vertices
        neighbours[i].add(j)
        neighbours[j].add(i)
    require(len(neighbours) == len(mesh.polygons) and all(len(row) == 4 for row in neighbours)
            and all(p.loop_total == 4 for p in mesh.polygons), "Open or capped quilt binding")
    remaining = set(range(len(neighbours)))
    loops = 0
    while remaining:
        queue = [remaining.pop()]
        ring = []
        while queue:
            current = queue.pop()
            ring.append(current)
            next_points = remaining & neighbours[current]
            remaining.difference_update(next_points)
            queue.extend(next_points)
        # Each six-sided cross section must still be seated against the actual roll.
        path = tie.points[sorted(ring)].reshape(-1, 6, 3).mean(axis=1)
        clearance = [roll.tree.find_nearest(v)[3] for v in path]
        require(len(path) >= 48 and .0003 < min(clearance) and max(clearance) < .002,
                f"Loose binding on the quilt, {min(clearance)} to {max(clearance)} m")
        loops += 1
    require(loops == 4, "Missing strand of a double quilt cord")
    tie.unfolded()
    return loops


def fingertips(hand, loads):
    obj = hand.obj
    mesh = obj.data
    require(obj.active_material.name == "Townsfolk hands" and len(mesh.polygons) == 6772 and mesh.uv_layers.get(UV),
            f"Lost the smoothed skin or its chart on {obj.name}")
    chart = np.empty((len(mesh.loops), 2), np.float32)
    mesh.uv_layers[UV].uv.foreach_get("vector", chart.ravel())
    coords = chart / SPAN[:2]
    require(.009 < coords.min() and coords.max() < .991, f"Palm chart left the atlas on {obj.name}")
    gaps = []
    for name in DIGITS:
        index = obj.vertex_groups[name].index
        ids = [v.index for v in mesh.vertices if any(g.group == index and g.weight > .8 for g in v.groups)]
        require(len(ids) >= 40, f"Missing distal phalanx on {obj.name}/{name}")
        gap = min(load.tree.find_nearest(p)[3] for p in hand.points[ids] for load in loads)
        if 0 < gap < .001:
            gaps.append(round(1000 * gap, 3))
    return gaps


def handwork(role, parts):
    loads = family(parts, LOADS[role][0])
    fingers = sorted(fingertips(hand, loads) for hand in family(parts, "Weathered hand"))
    expected = {"mender": [5, 5], "porter": [0, 4], "dyer": [4, 5]}
    require(sorted(map(len, fingers)) == expected[role], f"Lost a supporting finger on {role}: {fingers}")
    linings = family(parts, "Inner wrist binding")
    require(len(linings) == 2 and len(family(parts, "Wrist backstitch")) == 2, "Missing cuff lining or stitches")
    samples = []
    for inner in linings:
        inner.unfolded()
        for sleeve in family(parts, "Carry sleeve"):
            sleeve.separate(inner)
        curves = [v.points[-40:] for v in family(parts, "Turned cuff")]
        gap = min(np.linalg.norm(c - inner.points[:40], axis=1).max() for c in curves)
        require(gap < .00001, f"Unsewn wrist seam on {role}")
        hands = family(parts, "Weathered hand")
        samples.extend(min(hand.tree.find_nearest(v)[3] for hand in hands) for v in inner.points[-40:])
    require(.001 < min(samples) and max(samples) < .003, f"Open wrist on {role}")
    return {"finger_gaps_mm": fingers, "wrist_edge_mm": [round(1000 * v, 3) for v in (min(samples), max(samples))]}


def grips(role, parts):
    label, expected, contacts = LOADS[role]
    hands = family(parts, "Weathered hand")
    items = family(parts, label)
    require(len(hands) == 2 and len(items) == expected, f"Missing hand or load on {role}")
    for a, b in combinations(hands, 2):
        a.separate(b)
    cuffs = family(parts, "Carry sleeve", "Turned cuff", "Cuff stitching", "Inner wrist binding", "Wrist backstitch")
    chest = family(parts, "Work coat", "Twice-wrapped sash", "Under-jacket seam", "Madder-stained apron", "Folded inner collar",
                   "Linen under-jacket", "Frayed sash end", "Crossed lapel", "Sash selvedge", "Bound lapel", "Tacking thread",
                   "Unravelled warp", "Shoulder welt", "Pieced linen", "Uneven running stitches")
    for a, b in product(items, hands + cuffs + chest):
        a.separate(b)
    for a, b in product(hands, cuffs + chest):
        a.separate(b)
    for a, b in product(family(parts, "Quilt bindings", "Rolled fabric edges", "Folded cloth selvedge"), hands + cuffs):
        a.separate(b)
    for part in hands + family(parts, "Carry sleeve", "Turned cuff", "Work coat", "Cloth parcel", "Face and neck"):
        part.unfolded()
    gaps = sorted(min(hand.gap(item) for item in items) for hand in hands)
    touching = [round(1000 * gap, 3) for gap in gaps if 0 < gap < .001]
    require(len(touching) == contacts, f"{role} lost the load, palm gaps {gaps} m")
    return touching


def placement(root, obstacles, support):
    role = root["resident"]
    require("neck" in root and "face_yaw" in root, f"Missing head placement on {role}")
    parts = [Surface(obj) for obj in root.children if obj.type == "MESH"]
    require(all(p.detail and p.obj.get("asset_role") == "townsfolk" for p in parts), f"Unlabelled geometry on {role}")
    shoes = family(parts, "Woven sole")
    require(len(shoes) == 2 and all(p.obj.get("ground_ring") == 40 for p in shoes), f"Missing shoe on {role}")
    gaps = [z - ground_height(support, x, y) for p in shoes for x, y, z in p.points[:p.obj["ground_ring"]]]
    require(min(gaps) >= 0 and max(gaps) < .0006, f"Uneven footing on {role}: {min(gaps)} to {max(gaps)} m")
    portrait = [p for p in parts if p.obj.get("looks_at_road")]
    require(len(family(portrait, "Face and neck")) == 1 and len(family(portrait, "Hazel eye")) == 2,
            f"Broken head on {role}")
    clothes = [p for p in parts if p not in portrait]
    require(not family(clothes, "Combed hair", "Woven sun hat", "Tied hair"), f"Hair or hat left behind on {role}")
    clearance = []
    for turn in (0., -.23, .23):
        head = [Surface(p.obj, turn) for p in portrait] if turn else portrait
        for a, b in product(head, clothes):
            a.separate(b)
        tested = head if turn else parts
        points = np.concatenate([p.points for p in tested])
        left, right, _ = road(points[:, 1])
        across = points[:, 0]
        clearance.append(float(np.maximum(left - across, across - right).min()))
        low, high = points.min(0), points.max(0)
        for obstacle in obstacles:
            if np.all(obstacle.low <= high) and np.all(obstacle.high >= low):
                for p in tested:
                    p.separate(obstacle)
    require(min(clearance) > .03, f"{role} reaches the walk corridor: {clearance} m")
    weave = check_weave(parts)
    weave.update(tailoring(parts))
    if role == "mender":
        weave["closed_cords"] = quilt(parts)
    if role == "porter":
        weave["shoulder_strap_mm"] = shoulder_straps(parts)
    if role != "porter":
        weave["min_headband_vertex_gap_mm"] = check_wrap(portrait)
    return {"sole_probes": len(gaps), "sole_min_mm": round(1000 * float(min(gaps)), 4), "sole_max_mm": round(1000 * float(max(gaps)), 4),
            "textiles": weave, "handwork": handwork(role, parts),
            "corridor_clearance_m": round(min(clearance), 4), "grip_gaps_mm": grips(role, parts),
            "collar_clearance": collar_fit(parts), "visible_eye_samples": check_blink(root)}


def check(scene, meshes, terrain):
    roots = [obj for obj in scene.objects if obj.get("resident")]
    require(sorted(obj["resident"] for obj in roots) == sorted(LOADS), "Incorrect street cast")
    obstacles = [Surface(obj) for obj in meshes if obj.get("asset_role") != "townsfolk"]
    return {root["resident"]: placement(root, obstacles, terrain) for root in roots}
