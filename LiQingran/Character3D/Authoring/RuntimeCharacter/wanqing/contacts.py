"""Check animated contact on the dressed figure and on the close-up hand meshes."""

from typing import NamedTuple

import bpy
import numpy as np
from lib.paths import require
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import expression, rain_locks, temple_fall
from .binding import SHOE_CONTACT, positions
from .geometry import unit


class Surface(NamedTuple):
    points: np.ndarray
    tree: BVHTree

    def gap(self, points):
        return min(self.tree.find_nearest(p)[3] for p in points)


def evaluated_surface(obj, graph, frame=None):
    """Triangulate the actual deformed mesh and put it in the common reference frame."""
    live = obj.evaluated_get(graph)
    matrix = live.matrix_world
    world = np.asarray(matrix if frame is None else frame @ matrix)
    points = positions(live) @ world[:3, :3].T + world[:3, 3]
    live.data.calc_loop_triangles()
    triangles = np.empty((len(live.data.loop_triangles), 3), np.int32)
    live.data.loop_triangles.foreach_get("vertices", triangles.ravel())
    require(len(triangles) and np.isfinite(points).all(), f"Invalid contact surface {obj.name}")
    tree = BVHTree.FromPolygons(points.tolist(), triangles.tolist(), all_triangles=True)
    return Surface(points, tree)


def crossings(obj, graph, tree):
    """Pairs of crossing faces with no shared edge or vertex."""
    overlaps = tree.overlap(tree)
    polygons = obj.evaluated_get(graph).data.polygons
    faces = {index: set(polygons[index].vertices) for pair in overlaps for index in pair}
    return {(min(i, j), max(i, j)) for i, j in overlaps if faces[i].isdisjoint(faces[j])}


def skin(obj, graph):
    tree = BVHTree.FromObject(obj, graph)
    require(not crossings(obj, graph, tree), f"{obj.name} folds into itself")
    return tree


def tailoring(stage, graph, layers):
    """Every facing stitch must catch the inner shirt. No other part may go through it."""
    from . import neckline

    frame = stage.frame_current
    shirt = stage.objects["Tailored shirt"]
    body = BVHTree.FromObject(stage.objects["Qingran complexion"], graph)
    for layer in ("Tailored shirt", "Tailored robe"):
        require(not body.overlap(layers[layer]), f"Skin breaks through {layer} at {frame}")
    intersections = crossings(shirt, graph, layers[shirt.name])
    neckline.check_facing(len(shirt.data.polygons), intersections)
    for name in ("Tailored robe", "Tailored band", "Tailored bow", "Tailored ribbon"):
        obj = stage.objects[name]
        if name not in layers:
            layers[name] = BVHTree.FromObject(obj, graph)
        require(not crossings(obj, graph, layers[name]), f"{name} folds into itself at {frame}")
    for name, neighbours in (
        ("shirt", ("robe", "band")),
        ("robe", ("band",)),
        ("ribbon", ("band", "bow", "tails")),
        ("bow", ("band", "tails")),
        ("tails", ("band",)),
    ):
        for other in neighbours:
            require(not layers["Tailored " + name].overlap(layers["Tailored " + other]),
                    f"Crossed {name} and {other} at {frame}")
    for binding, piece in (("Lapel shirt", "Tailored robe"), ("Lapel robe", "Tailored shirt")):
        require(not layers[binding].overlap(layers[piece]), f"{binding} enters {piece} at {frame}")


def belt_end(stage, graph):
    """The side end starts at the lower edge of the belt, one fabric thickness away."""
    from lib import garments

    from . import side_ribbon
    from .folds import check_panels

    def visible(label):
        return positions(stage.objects["Tailored " + label].evaluated_get(graph))

    rows, width = side_ribbon.PANELS + 1, garments.TAIL_ACROSS
    tails = visible("tails")
    silk = tails[-rows * width:].reshape(rows, width, 3)
    frame = stage.frame_current
    # Each end is an open strip. The keeper and loops close along the
    # second axis. Test both diagonals before either exporter splits a quad.
    front = tails[:-rows * width].reshape(len(garments.TAILS), -1, width, 3)
    for index, strip in enumerate(front):
        check_panels(strip, f"Front ribbon {index} at {frame}", closed=False)
    check_panels(silk, f"Silk end at {frame}", closed=False)
    bow = visible("bow").reshape(1 + len(garments.LOOPS), garments.BOW_ACROSS, garments.LOOP_GRID, 3)
    for index, loop in enumerate(bow):
        check_panels(loop, f"Bow strip {index} at {frame}")
    edge = visible("ribbon")[-garments.DRAWN.band_columns:]
    # Find the seam in the animated pose, without using the rest bearing.
    distance = np.linalg.norm(silk[0, :, None] - edge[None, :], axis=2)
    nearest = np.argmin(distance, axis=1)
    gap = distance[np.arange(width), nearest]
    require(np.all(np.diff(nearest) == 1) and np.allclose(gap, side_ribbon.HEM_CLEARANCE, atol=.00005, rtol=0.),
            f"Loose silk end below the belt at {stage.frame_current}")


def steps(stage, graph, layers):
    """The shoe and the stocking are contiguous; only the sole supports the standing figure."""
    from wanqing_mesh import components

    from .footwear import STITCHES

    frame = stage.frame_current
    belt_end(stage, graph)
    hems = ("Tailored skirt", "Tailored sheer", "Rolled edge sheer", "Tailored tails")
    for name in hems:
        layers[name] = skin(stage.objects[name], graph)
    for a, b in (("Tailored skirt", "Tailored sheer"), ("Tailored skirt", "Rolled edge sheer"),
                 ("Tailored tails", "Tailored skirt"), ("Tailored tails", "Tailored sheer")):
        require(not layers[a].overlap(layers[b]), f"{a} intersects {b} at frame {frame}")
    layers["Tailored ribbon"] = BVHTree.FromObject(stage.objects["Tailored ribbon"], graph)
    for name in ("Pendant", "Pendant_Tassel silk"):
        obj = stage.objects[name]
        drop = BVHTree.FromObject(obj, graph)
        require(not any(drop.overlap(layers[h]) for h in hems), f"{name} enters the skirt at frame {frame}")
        require(not drop.overlap(layers["Tailored band"]), f"{name} cuts through the sash at frame {frame}")
        attached = drop.overlap(layers["Tailored ribbon"])
        if name == "Pendant":
            # Only the first closed link is sewn through the narrow ribbon.
            end = components(obj.data)[1]
            require(attached and all(obj.data.polygons[i].vertices[0] < end for i, _ in attached),
                    f"Pendant hook misses ribbon or chain catches it at frame {frame}")
        else:
            require(not attached, f"Tassel crosses ribbon at frame {frame}")
    bottom = positions(stage.objects["Rolled edge sheer"].evaluated_get(graph))[:, 2].min()
    require(bottom > .006, f"Skirt drags on the ground at {frame}")
    heights, shoes = [], []
    for side in ("L", "R"):
        obj = stage.objects["Tailored shoe_" + side]
        shoe = skin(obj, graph)
        seam = stage.objects[obj.name + " backstitch"]
        thread = skin(seam, graph)
        # Each arch has two spans of three quads. Both ends must pass
        # through the binding, while the middle of the stitch stays proud.
        hits = {i // 3 for i, _ in thread.overlap(shoe)}
        require(hits == set(range(2 * STITCHES)), f"Detached thread on {obj.name} at {frame}")
        if frame == stage.frame_start:
            sample = positions(seam.evaluated_get(graph)).reshape(STITCHES, 3, 4, 3)
            for point in sample[:, 1].mean(axis=1):
                closest, normal, _, _ = shoe.find_nearest(point)
                lift = (Vector(point) - closest).dot(normal)
                require(.00018 < lift < .0011, f"Stitch flattened or floating on {obj.name}")
        points = positions(obj.evaluated_get(graph))
        require(np.ptp(points[:, 2]) > .48, f"Missing leg above {obj.name}")
        for name in hems:
            require(not shoe.overlap(layers[name]), f"{obj.name} through {name} at {frame}")
            require(not thread.overlap(layers[name]), f"Thread through {name} at {frame}")
        heights.append(points[:, 2].min())
        shoes.append(shoe)
    require(not shoes[0].overlap(shoes[1]), f"Crossed legs at {frame}")
    require(abs(min(heights) - SHOE_CONTACT) < .0001, f"Shifted sole at {frame}: {heights}")


def collar_locks(stage, graph, robe, sleeves, lock_name=temple_fall.NAME):
    """The dry wisps share a rig with the head and the two collar layers."""
    obj = stage.objects[lock_name]
    strands = BVHTree.FromObject(obj, graph)
    require(not strands.overlap(robe) and not any(strands.overlap(arm) for arm in sleeves),
            f"{obj.name} crosses the dress at frame {stage.frame_current}")
    for name in (expression.FACE, "Tailored shirt", "Lapel shirt", "Lapel robe", "Earring_L", "Earring_R",
                 "Earring_L_Bead", "Earring_R_Bead", "Earring_L_Tassel silk", "Earring_R_Tassel silk"):
        require(not strands.overlap(BVHTree.FromObject(stage.objects[name], graph)),
                f"{obj.name} meets {name} at frame {stage.frame_current}")
    return obj


def travelling(stage, graph):
    """Test both shoulders, rolled hems, arms and every long hair layer against the moving clothes."""
    from .folds import check_panels
    from .fringe import BACK
    from .sleeve_fit import COLUMNS, TURN

    frame = stage.frame_current
    body = ("Tailored shirt", "Tailored robe", "Lapel shirt", "Lapel robe", "Tailored band")
    dressed = {name: BVHTree.FromObject(stage.objects[name], graph) for name in body}
    steps(stage, graph, dressed)
    tailoring(stage, graph, dressed)

    def clear(name, surface):
        for piece, layer in dressed.items():
            require(not surface.overlap(layer), f"{name} cuts through {piece} at {frame}")

    for side in ("L", "R"):
        label = "sleeve_" + side
        sleeve = stage.objects["Tailored " + label]
        cuff = stage.objects["Rolled edge " + label]
        seam = stage.objects[TURN + label]
        outer = skin(sleeve, graph)
        edge = skin(cuff, graph)
        clear(sleeve.name, outer)
        clear(cuff.name, edge)
        roll = skin(seam, graph)
        # Each segment of the returned edge must meet the robe. Only the shared
        # first ring can touch the sleeve. The far edge stays outside the shirt.
        joined = {i % COLUMNS for i, _ in roll.overlap(dressed["Tailored robe"])}
        require(len(joined) == COLUMNS and not roll.overlap(dressed["Tailored shirt"]), f"Loose {seam.name} at {frame}")
        require(all(i < COLUMNS for i, _ in roll.overlap(outer)), f"Folded {seam.name} at {frame}")
        surface = positions(sleeve.evaluated_get(graph))
        # A single concave panel can shade inside out without crossing any
        # non-adjacent face. Check both diagonals, including the sewn cap.
        check_panels(surface.reshape(-1, COLUMNS, 3), f"{sleeve.name}, frame {frame}")
        roll_start = positions(seam.evaluated_get(graph))[:COLUMNS]
        cuff_axis = positions(cuff.evaluated_get(graph)).reshape(COLUMNS, -1, 3).mean(axis=1)
        require(np.allclose(surface[:COLUMNS], roll_start, rtol=0, atol=1e-6)
                and np.allclose(surface[-COLUMNS:], cuff_axis, rtol=0, atol=1e-6), f"Detached sleeve trim at {frame}")
        dressed.update({sleeve.name: outer, cuff.name: edge, seam.name: roll})
    collar_locks(stage, graph, dressed["Tailored robe"], (dressed["Tailored sleeve_L"], dressed["Tailored sleeve_R"]))
    clear("Forearms", skin(stage.objects["Forearms"], graph))
    for name in BACK:
        obj = stage.objects[name]
        # The lining is continuous. Individual locks may cross each other.
        tree = skin(obj, graph) if name == "Inner cascade" else BVHTree.FromObject(obj, graph)
        clear(name, tree)


def hand(stage, graph, name):
    """All coordinates are local to a common rig and have already undergone subdivision and posing."""
    obj = stage.objects[name]
    palm = skin(obj, graph)
    for index in range(5):
        nail = stage.objects[f"{name} nail {index}"]
        plate = skin(nail, graph)
        require(not palm.overlap(plate), f"Nail cuts into finger on {nail.name} at {stage.frame_current}")
        faces = nail.evaluated_get(graph).data.polygons
        # Include all four corners and the centre of each plate.
        for face in (faces[0], faces[17], faces[len(faces) // 2], faces[-18], faces[-1]):
            point, normal, _, gap = palm.find_nearest(face.center)
            require(point is not None and normal.dot(face.normal) > .4 and 0 < gap < .00094,
                    f"Detached or inverted {nail.name} at {stage.frame_current}, distance {gap}")
    return palm


def cuff(stage, graph, label, side):
    """A sewn edge may touch along its common vertices. No other pair of panels may intersect."""
    from .shelter_sleeve import COLUMNS, RETURN, ROWS

    bag = stage.objects[f"{label} hanging sleeve {side}"]
    lining = stage.objects[f"{label} turned cuff {side}"]
    context = f"{label} {side} at frame {stage.frame_current}"
    outer, inner = skin(bag, graph), skin(lining, graph)
    cloth = positions(bag.evaluated_get(graph)).reshape(ROWS + len(RETURN), COLUMNS, 3)
    seam = positions(lining.evaluated_get(graph))[:COLUMNS]
    require(np.allclose(cloth[-1], seam, rtol=0, atol=1.e-6), f"Open turned cuff on {context}")
    last = len(cloth) - 2
    for i, j in outer.overlap(inner):
        require(i // COLUMNS == last and j < COLUMNS and (i - j) % COLUMNS in (0, 1, COLUMNS - 1),
                f"Inner sleeve crosses exposed cloth on {context}, faces {i}, {j}")
    edge = cloth[ROWS - 1]
    direction = unit(np.roll(edge, -1, axis=0) - edge)
    cosine = np.min(np.sum(direction * np.roll(direction, 1, axis=0), axis=1))
    turn = np.degrees(np.arccos(np.clip(cosine, -1., 1.)))
    require(turn < 35., f"Sawtooth at the folded hem on {context}, {turn:.2f} degrees")
    return outer, inner, turn


def clothing(stage, graph):
    """Inspect the wardrobes separately. Hidden alternatives occupy the same space."""
    robe = BVHTree.FromObject(stage.objects["Tailored robe"], graph)
    head = BVHTree.FromObject(stage.objects["Qingran complexion"], graph)

    def drape(name):
        strands = BVHTree.FromObject(stage.objects[name], graph)
        require(not strands.overlap(robe), f"{name} enters the robe at frame {stage.frame_current}")
        return strands

    upright = drape("Upright Damp wisps")
    wet = {"Storm": (upright, drape(rain_locks.NAME)), "Bed": (drape("Bed Damp wisps"),),
           "Await": (upright,), "Taking": (upright,), "Rinse": (upright,)}
    lap = skin(stage.objects["Supper lap"], graph)
    sharpest = 0.
    for label, hair in wet.items():
        legs = "Storm" if label == "Rinse" else label
        skirt = skin(stage.objects[legs + " gathered skirt"], graph) if legs in ("Storm", "Bed") else lap
        require(not any(skirt.overlap(lock) for lock in hair), f"Hair through {label} skirt at {stage.frame_current}")
        require(not skirt.overlap(head), f"{label} skirt reaches bare skin at {stage.frame_current}")
        sleeves = []
        for side in ("R", "L"):
            palm = hand(stage, graph, f"{label} hand {side}")
            require(not any(palm.overlap(lock) for lock in hair), f"Hair through {label} hand {side} at {stage.frame_current}")
            outer, inner, turn = cuff(stage, graph, label, side)
            sharpest = max(sharpest, turn)
            thread = BVHTree.FromObject(stage.objects[f"{label} mended sleeve {side}"], graph)
            for part, surface in (("sleeve", outer), ("cuff", inner), ("stitches", thread)):
                require(not any(surface.overlap(lock) for lock in hair),
                        f"{label} {side} {part} crosses wet hair at {stage.frame_current}")
                for name, other in (("hand", palm), ("robe", robe), ("skin", head), ("skirt", skirt)):
                    require(not surface.overlap(other), f"{label} {side} {part} crosses {name} at {stage.frame_current}")
            sleeves.append((outer, inner, thread, palm))
        if legs in ("Storm", "Bed"):
            knee = skin(stage.objects[legs + " knee"], graph)
            yarn = BVHTree.FromObject(stage.objects[legs + " patched hem"], graph)
            require(not knee.overlap(skirt) and not knee.overlap(yarn), f"{label} knee through fabric at {stage.frame_current}")
            require(not any(knee.overlap(piece) for arm in sleeves for piece in arm), f"Arm through {label} knee at {stage.frame_current}")
        right, left = sleeves
        require(not any(a.overlap(b) for a in right for b in left), f"Crossed arms in {label} at {stage.frame_current}")
    salute(stage, graph)
    return sharpest


def salute(stage, graph):
    """The left palm just touches the folded right hand, including the nails on both."""
    sides = []
    for side in ("R", "L"):
        parts = [obj for obj in stage.objects if obj.name.startswith(f"Await hand {side}")]
        require(len(parts) == 6, f"Incomplete waiting hand {side}")
        sides.append([BVHTree.FromObject(obj, graph) for obj in parts])
    require(not any(left.overlap(right) for left in sides[0] for right in sides[1]), "Saluting hands intersect")
    fist = BVHTree.FromObject(stage.objects["Await hand R"], graph)
    palm = stage.objects["Await hand L"].evaluated_get(graph)
    gap = min(fist.find_nearest(vertex.co)[3] for vertex in palm.data.vertices)
    require(0 < gap < .0007, f"Parted salute at {stage.frame_current}, gap {gap}")


def rims(tube):
    """Pick the closed tangency ring at each lip, excluding the recessed inner wall."""
    from wanqing_bore import contact_rims

    return contact_rims(positions(tube))


def lip_gap(stage, graph, local, tube, bore):
    """Measure the animated face against the actual rim, windings and tube in the flute's local frame."""
    frame = stage.frame_current
    face = evaluated_surface(stage.objects["Qingran complexion"], graph, local)
    # The playing end is the origin. The hand-facing end and its trim
    # must clear the face too, but cannot stand in for the mouthpiece.
    gap = np.inf
    for part in tube.parent.children:
        surface = bore if part == tube else evaluated_surface(part, graph, local)
        require(not face.tree.overlap(surface.tree), f"{part.name} intersects the face at frame {frame}")
        near = np.linalg.norm(surface.points, axis=1) < .028
        if near.any():
            gap = min(gap, face.gap(surface.points[near]))
    require(0. < gap < .0005, f"Flute mouthpiece lost contact at frame {frame}: {gap} m")
    return gap


def pressure(rings, pipe, hand, side, frame):
    """Real skin against the real bore at every evaluated frame, including changes of note."""
    from .passage import FPS, level

    require(not hand.tree.overlap(pipe.tree), f"{side} fingers inside the bamboo at {frame}")
    local = hand.points
    # Beyond the thumb, the palm stays on the listener's side (+Y) for the near
    # hand and across the pipe for the far hand. Check the skin, not just the rig.
    palm = local[local[:, 0] < -.023, 1]
    facing = 1 if side == "R" else -1
    require(palm.size and facing * np.median(palm) > .02, f"Reversed palm {side} at frame {frame}")
    # Both thumbs are 36 mm towards the mouthpiece from their middle fingers.
    centre = (.158 if side == "R" else .254) - .036
    under = np.flatnonzero((local[:, 0] < 0.) & (np.abs(local[:, 2] - centre) < .006))
    require(under.size, f"Missing supporting thumb {side} at {frame}")
    thumb = under[np.argmin(np.linalg.norm(local[under, :2], axis=1))]
    gap = pipe.tree.find_nearest(local[thumb])[3]
    require(0. < gap < .00024, f"{side} thumb detached at {frame}: {gap} m")
    for i in (range(3) if side == "R" else range(3, 6)):
        amount = level(i, (frame - 1) / FPS)
        distances = [hand.tree.find_nearest(p)[3] for p in pipe.points[rings[i]]]
        if amount < .01:
            require(0. < min(distances) and max(distances) < .0005,
                    f"Open rim {i} at frame {frame}: {max(distances)} m")
        elif amount > .89:
            require(min(distances) > .003, f"Insufficient lift over rim {i} at frame {frame}: {min(distances)} m")


def note(samples, side, frame):
    """Sample the actual finger pads. A held tone and a lifted finger must differ in space."""
    from .passage import FPS, level

    centre = .158 if side == "R" else .254
    radius = np.linalg.norm(samples[:, :2], axis=1)
    for column in range(3):
        stop = column if side == "R" else 3 + column
        position = centre + .021 * (column - 1)
        above = (samples[:, 0] > 0) & (np.abs(samples[:, 2] - position) < .005)
        require(above.any(), f"Missing finger above hole {stop}")
        distance = radius[above].min()
        raised = level(stop, (frame - 1) / FPS)
        if raised > .89:
            require(.0103 < distance < .018, f"Finger {stop} failed to lift at frame {frame}: {distance}")
        elif raised < .01:
            require(.00877 < distance < .00984, f"Finger {stop} missed the tone hole at frame {frame}: {distance}")


class Roots(NamedTuple):
    name: str
    surface: BVHTree
    anchors: np.ndarray
    first_segments: tuple[range, ...]

    def check(self, target, tree, scalp):
        hits = self.surface.overlap(tree)
        if target != scalp:
            require(not hits, f"{self.name} touches {target.name}")
            return
        contacts = {i for i, _ in hits}
        for row in self.first_segments:
            require(not contacts.isdisjoint(row), f"A lock floats at the hairline on {self.name}")
            contacts.difference_update(row)
        require(not contacts, f"{self.name} cuts through the face beyond its roots")
        for start in self.anchors:
            point, normal, _, distance = tree.find_nearest(start)
            require(point is not None and distance < .0005 and (Vector(start) - point).dot(normal) < 0,
                    f"Root of {self.name} is outside the skin or buried too deeply")


def damp_roots(stage, graph):
    """The comb and parting stay fixed when she lies down on her hand."""
    from .damp_hair import ROWS, STRANDS

    paths, layers = [], []
    for group in ("Upright", "Bed"):
        obj = stage.objects[group + " Damp wisps"]
        live = obj.evaluated_get(graph)
        require(len(live.data.polygons) == STRANDS * (ROWS - 1), f"Missing soaked strands in {group}")
        centres = positions(live).reshape(STRANDS, ROWS, 2, 3).mean(axis=2)
        paths.append(centres)
        first = tuple(range(i, i + 1) for i in range(0, len(live.data.polygons), ROWS - 1))
        layers.append(Roots(obj.name, BVHTree.FromObject(obj, graph), centres[:, 0], first))
    require(np.allclose(paths[0][:, 0], paths[1][:, 0], rtol=0, atol=1.e-6), "Hairline moved between poses")
    upright, laid = (np.linalg.norm(np.diff(p, axis=1), axis=2).sum(axis=1) for p in paths)
    require(np.allclose(upright, laid, rtol=.005, atol=0), "Wet locks changed length between poses")
    clumps = stage.objects[rain_locks.NAME]
    live = clumps.evaluated_get(graph)
    count, columns = rain_locks.LOCKS, rain_locks.COLUMNS
    per_lock = (ROWS - 1) * (columns - 1)
    require(len(live.data.polygons) == count * per_lock, "Incomplete wet fringe")
    roots = positions(live).reshape(count, ROWS, columns, 3)[:, 0, columns // 2]
    first = tuple(range(i, i + columns - 1) for i in range(0, len(live.data.polygons), per_lock))
    layers.append(Roots(clumps.name, BVHTree.FromObject(clumps, graph), roots, first))
    return layers


def _check_lock_depth(locks, selected, strips):
    """Test every exposed quad on both diagonals, including mixed triangulations."""
    from .feather import QUAD_TRIANGLES

    polygons = locks.data.polygons
    require(len(polygons) == len(strips) and all(face.loop_total == 4 for face in polygons),
            f"Unexpected ribbon layout on {locks.name}")
    faces = np.asarray([tuple(poly.vertices) for poly in polygons])
    triangles = faces[selected][:, QUAD_TRIANGLES].reshape(-1, 3)
    groups = np.repeat(strips[selected], len(QUAD_TRIANGLES))
    tree = BVHTree.FromPolygons(positions(locks).tolist(), triangles.tolist(), all_triangles=True)
    pairs = [(i, j) for i, j in tree.overlap(tree) if i < j and groups[i] != groups[j]]
    if pairs:
        a, b = pairs[0]
        raise RuntimeError(f"Crossing on {locks.name}, strips {groups[a]} and {groups[b]}: {len(pairs)} triangle pairs")
    print(f"Checked {len(triangles)} triangles on {len(np.unique(groups))} ribbons of {locks.name} (both diagonals)")


def temple_roots(stage, graph):
    from . import sidelocks
    from .temple import STATIONS, SWEEP_ROWS, WISP_ROWS, WISPS

    for name, rows, columns, count in (("Temple sweep", SWEEP_ROWS, 3, 1), ("Temple wisps", WISP_ROWS, 2, WISPS)):
        obj = stage.objects[name]
        parts = len(STATIONS) * 2 * count
        live = obj.evaluated_get(graph)
        require(len(live.data.polygons) == parts * (rows - 1) * (columns - 1), f"Wrong hairline layout on {name}")
        points = positions(live).reshape(parts, rows, columns, 3)
        centres = points[:, 0].mean(axis=1)
        stride = (rows - 1) * (columns - 1)
        if name == "Temple sweep":
            # The first row enters the skin. The last disappears into the knot.
            strip, cell = np.divmod(np.arange(len(live.data.polygons)), stride)
            row = cell // (columns - 1)
            _check_lock_depth(live, (row > 0) & (row < rows - 2), strip)
        first = tuple(range(i * stride, i * stride + columns - 1) for i in range(parts))
        yield Roots(name, BVHTree.FromObject(obj, graph), centres, first)

    # The wider inner sheets and narrower outer locks share one mesh. Test every
    # attached point across each root, including both edges of the inner sheet.
    obj = stage.objects[sidelocks.NAME]
    live = obj.evaluated_get(graph)
    points = positions(live)
    anchors, segments = [], []
    v = f = 0
    for columns in (sidelocks.COLUMNS, *([3] * sidelocks.STRANDS)) * 2:
        anchors.extend(points[v:v + columns])
        segments.append(range(f, f + columns - 1))
        v += sidelocks.ROWS * columns
        f += (sidelocks.ROWS - 1) * (columns - 1)
    require(v == len(points) and f == len(live.data.polygons), "Wrong sidelock layout")
    yield Roots(obj.name, BVHTree.FromObject(obj, graph), np.asarray(anchors), tuple(segments))


def ears(stage, graph):
    """Check the exposed rims, leaving the true scalp roots buried above them.

    The rear cards start on skin, so a collision with the whole head is
    expected. In the opening pose the outer part of each pinna projects
    past the nearby scalp. Use the actual triangles, including
    their full edges, rather than testing only the centres of the locks.
    """
    from .fringe import BACK

    head = stage.objects["Qingran complexion"].evaluated_get(graph)
    world = np.asarray(head.matrix_world)
    points = positions(head) @ world[:3, :3].T + world[:3, 3]
    mesh = head.data
    mesh.calc_loop_triangles()
    triangles = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
    x, _, z = points[triangles].mean(axis=1).T
    rim = (np.abs(x) > .075) & (z > 1.493) & (z < 1.567)
    require(np.any(x[rim] < 0) and np.any(x[rim] > 0), "Missing outer ear surfaces")
    tree = BVHTree.FromPolygons(points.tolist(), triangles[rim].tolist(), all_triangles=True)
    for name in BACK:
        hair = BVHTree.FromObject(stage.objects[name], graph)
        require(not tree.overlap(hair), f"{name} passes through the ear")
    print(f"Checked {len(BACK)} back hair layers against {rim.sum()} outer ear triangles")


def brow_clearance(brow, graph, skin):
    """Measure the fitted base and every strand root as the face frowns and blinks."""
    # The centre of a ribbon can clear the ridge while an edge cuts into the skin.
    require(not skin.overlap(BVHTree.FromObject(brow, graph)), f"{brow.name} intersects the skin")
    points = positions(brow.evaluated_get(graph))
    if brow.name == expression.BROW_HAIRS:
        samples = brow["points_per_hair"]
        require(samples >= 3 and len(points) % (2 * samples) == 0, "Invalid brow ribbons")
        points = points.reshape(-1, samples, 2, 3)[:, 0].mean(axis=1)
    gaps = []
    for point in points:
        hit, normal, _, distance = skin.find_nearest(point)
        require(hit is not None and (Vector(point) - hit).dot(normal) > 0., f"{brow.name} under the skin")
        gaps.append(distance)
    require(.00005 < min(gaps) and max(gaps) < .0008, f"Detached roots on {brow.name}")
    return min(gaps), max(gaps)


def forelock_layers(locks):
    """The opaque arcs above the brows cannot exchange depth partway down a lock.

    The roots converge inside the crown and the transparent tips part freely.
    In between, the full width of each layer must remain clear of its neighbours.
    """
    from .forelocks import BROW_COMB
    from .fringe import COLUMNS, LINING_SPAN, LINING_STATIONS, ROWS, TEMPLE_GRID

    mesh = locks.data
    polygons = np.arange(len(mesh.polygons))
    lining = (LINING_SPAN - 1) * (LINING_STATIONS - 1)
    strip, segment = np.divmod(polygons - lining, (COLUMNS - 1) * (ROWS - 1))
    row = segment // (COLUMNS - 1)
    start, end = 4, 13  # From the emergence of the roots to the split tips
    inner = (strip >= 0) & (strip < len(BROW_COMB)) & (row >= start) & (row < end)
    count = np.bincount(strip[inner], minlength=len(BROW_COMB))
    require(np.all(count == (end - start) * (COLUMNS - 1)), "Incomplete forelock sections")

    # The two forward arcs on either side appear at the edge of the
    # eyebrow. Include their full overlap with the brow and with one
    # another. The sparsely sampled tips return beneath the crown.
    first = lining + len(BROW_COMB) * (COLUMNS - 1) * (ROWS - 1)
    covered = 0
    for columns, stride in TEMPLE_GRID * 2:
        span = columns - 1
        if stride == 1:
            # Root texels are transparent through station 7. The tips
            # may split away from the surface after station 16.
            active = (polygons >= first + 7 * span) & (polygons < first + 16 * span)
            require(np.count_nonzero(active) == 9 * span, "Incomplete temple sections")
            strip[active] = len(BROW_COMB) + covered
            inner |= active
            covered += 1
        first += ((ROWS - 1) // stride) * span
    require(first == len(mesh.polygons) and covered == 4, "Unexpected temple fan layout")
    _check_lock_depth(locks, inner, strip)

    # Include the short tips in the backing check. The root and side
    # overlap tests above compare individual tiers and omit this veil.
    lining_faces = polygons < lining
    brow_faces = polygons < lining + len(BROW_COMB) * (COLUMNS - 1) * (ROWS - 1)
    _check_lock_depth(locks, brow_faces, lining_faces.astype(np.int32))


def dressed_guards(mesh):
    """Recheck the decimated guide axes after the fitted scalp and part.

    The first group of Loose bangs follows the brow comb. Each sample
    has two padded edges. Their midpoint recovers the moving fibre axis.
    The longer cheek arcs have a separate section count.
    """
    from . import hair_frames
    from .forelocks import BROW_COMB
    from .fringe import GUARDS_PER_LOCK, ROWS

    count = GUARDS_PER_LOCK * len(BROW_COMB)
    samples = len(hair_frames.fringe_samples(ROWS))
    total = count * samples * 2
    edges = np.asarray([v.co[:] for v in mesh.data.vertices[:total]])
    require(len(edges) == total, "Incomplete fitted brow guides")
    axes = edges.reshape(count, samples, 2, 3).mean(axis=2)
    segments = np.diff(axes, axis=1)
    lengths = np.linalg.norm(segments, axis=2)
    require(lengths.min() > .002, "Collapsed segment on dressed brow guide")
    tangent = segments / lengths[:, :, None]
    cosine = (tangent[:, 1:] * tangent[:, :-1]).sum(axis=2)
    worst = np.unravel_index(cosine.argmin(), cosine.shape)
    angle = np.degrees(np.arccos(np.clip(cosine[worst], -1., 1.)))
    require(angle < 30., f"Kink on fitted brow fibre {worst[0]}, joint {worst[1]+1}: {angle:.2f} degrees")
    print(f"Fitted fringe: {count} guards, tightest turn {angle:.2f} degrees")


def fringe(stage):
    """Check both layers of the new fringe over the moving eyelids, with neutral and furrowed brows."""
    from . import lid_arc
    from .fringe import CROWN_ROOT, CROWN_ROWS

    face = stage.objects[expression.FACE]
    keys = face.data.shape_keys.key_blocks
    lashes = [stage.objects[name] for name in expression.LASHES]
    lids = [keys["Blink"], *(obj.data.shape_keys.key_blocks["Blink"] for obj in lashes)]
    arcs = [keys["LidArc"], *(obj.data.shape_keys.key_blocks["LidArc"] for obj in lashes)]
    brows = [stage.objects[name] for name in expression.BROWS]
    frown = [keys["Pain"], *(obj.data.shape_keys.key_blocks["Pain"] for obj in brows)]
    channels = (*lids, *arcs, *frown)
    original = [key.value for key in channels]
    targets = [face, *lashes, stage.objects["Living Eye_R"], stage.objects["Living Eye_L"], *brows]
    gaps = []
    try:
        graph = bpy.context.evaluated_depsgraph_get()
        layers = {name: BVHTree.FromObject(stage.objects[name], graph)
                  for name in ("Swept forelocks", "Loose bangs", "Silhouette Locks")}
        forelock_layers(stage.objects["Swept forelocks"].evaluated_get(graph))
        dressed_guards(stage.objects["Loose bangs"].evaluated_get(graph))
        ears(stage, graph)
        temples = tuple(temple_roots(stage, graph))
        # Only the two root rows enter the scalp where the hair grows out
        # above the ears. The rest of the crown must also clear moving brows.
        cap = skin(stage.objects["Combed crown"], graph)
        cards = stage.objects["HairCards_LOD0_crown"]
        crown = BVHTree.FromObject(cards, graph)
        # Each root row is identified by the first V coordinate in its UV lane.
        uv = cards.data.uv_layers.active.uv
        root_faces = {polygon.index for polygon in cards.data.polygons
                      if any(abs(uv[i].vector.y - CROWN_ROOT) < 1.e-6 for i in polygon.loop_indices)}
        require(root_faces, "Missing crown root UVs")
        for pain in (0., 1.):
            for shape in frown:
                shape.value = pain
            for blink in np.linspace(0., 1., 9):
                for lid in lids:
                    lid.value = blink
                for arc in arcs:
                    arc.value = lid_arc.weight(blink)
                graph.update()
                for obj in targets:
                    tree = BVHTree.FromObject(obj, graph)
                    if obj == face:
                        for brow in brows:
                            gaps.extend(brow_clearance(brow, graph, tree))
                    for roots in temples:
                        roots.check(obj, tree, face)
                    outer = crown.overlap(tree)
                    require(not outer or (obj == face and all(i in root_faces for i, _ in outer)),
                            f"Outer crown cuts through {obj.name} at blink {blink}, frown {pain}")
                    scalp = cap.overlap(tree)
                    require(not scalp or (obj == face and all(i % (CROWN_ROWS - 1) < 2 for i, _ in scalp)),
                            f"Crown meets {obj.name} outside the roots at blink {blink}, frown {pain}")
                    for name, layer in layers.items():
                        require(not layer.overlap(tree), f"{name} meets {obj.name}, blink {blink}, frown {pain}")
        print(f"Brow clearance {min(gaps) * 1000:.3f} to {max(gaps) * 1000:.3f} mm")
        print("Checked fringe against skin, eyes, brows and lashes through 18 expressions")
        print(f"Verified {sum(len(part.anchors) for part in temples)} temple and sidelock anchors in the first segment only")
    finally:
        for key, value in zip(channels, original, strict=True):
            key.value = value
        bpy.context.view_layer.update()
