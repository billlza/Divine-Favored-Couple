"""Check the saved meshes in the outdoor shot. All tolerances are in metres."""

from itertools import combinations

import bpy
import numpy as np
from lib.paths import require
from mathutils import Vector
from wanqing.contacts import evaluated_surface
from wanqing_forest import attached
from wanqing_fur import COUNTS, TAPER
from wanqing_grove import FOREST
from wanqing_mesh import assembly, components
from wanqing_trail import LEVEL
from wanqing_tree_check import pines
from wanqing_wash import HEIGHT, STAVES
from wanqing_woodland import FERNS, FRONDS


def above(ground, p):
    hit = ground.ray_cast((p.x, p.y, 1), (0, 0, -1), 2)[0]
    require(hit is not None, "Missing trail")
    return p.z - hit.z


def washing(stage, ground):
    tub = stage.objects["WashBasin"]
    props = list(tub.children)
    boards = [o for o in props if o.name.startswith("Basin stave")]
    sticks = [o for o in props if o.name.startswith("Rinsed chopstick")]
    supports = [o for o in props if o.name.startswith("Stool foot")]
    require(len(boards) == STAVES and len(sticks) == 2 and len(supports) == 4, "Incomplete washing bench")
    for obj in [*supports, stage.objects["Staved sides"]]:
        gap = min(above(ground, obj.matrix_world @ p.co) for p in obj.data.vertices)
        require(-.003 < gap < .0002, f"Unseated {obj.name} at {gap}")
    _, wall = assembly(boards)
    _, bottom = assembly([stage.objects["Basin floor"]])
    rim = tub.matrix_world.translation.z + HEIGHT
    parts = {}
    for obj in [stage.objects["Washed platter"], stage.objects["Rinsed bowl"], *sticks, stage.objects["Washing cloth"]]:
        points, shape = assembly([obj, *obj.children_recursive])
        parts[obj.name] = shape
        require(not shape.overlap(wall) and not shape.overlap(bottom), f"{obj.name} crossed the tub")
        if obj.name != "Washing cloth":
            gap = min(bottom.find_nearest(p)[-1] for p in points)
            require(.0001 < gap < .00045, f"{obj.name} floats {gap} above the bottom")
        if obj in sticks:
            lip = []
            for edge in obj.data.edges:
                a, b = (points[index] for index in edge.vertices)
                if (a.z - rim) * (b.z - rim) < 0:
                    lip.append(a.lerp(b, (rim - a.z) / (b.z - a.z)))
            require(lip and min(wall.find_nearest(p)[-1] for p in lip) < .00055, f"Unsupported {obj.name}")
        elif obj.name != "Rinsed bowl":
            require(min(wall.find_nearest(p)[-1] for p in points) < .0006, f"No support for {obj.name}")
    for (a, first), (b, second) in combinations(parts.items(), 2):
        require(not first.overlap(second), f"{a} intersects {b}")
    print("Rinsed bowl, platter, two sticks, cloth, pail and stool supported")


def groom(body, count):
    """Recover the underlying skin from the two saved shape keys, independent of the scatter seed."""
    shapes = body.data.shape_keys.key_blocks
    rest, breath = (np.asarray([tuple(v.co) for v in shapes[name].data]) for name in ("Basis", "Inhale"))
    still = (rest[:, 2] <= .31) | (rest[:, 1] < -.42)
    require(np.array_equal(rest[still], breath[still]) and np.max(np.abs(rest - breath)) > .006, f"Bad respiration on {body.name}")
    size = len(rest) - count * 5
    faces = np.asarray([tuple(f.vertices) for f in body.data.polygons])
    skin = faces[:-len(TAPER) * count]
    require(len(skin) > 0 and skin.max() < size and size > 10000, f"Missing coat on {body.name}")
    expected = size + np.arange(count)[:, None, None] * 5 + TAPER
    require(np.array_equal(faces[len(skin):], expected.reshape(-1, 3)), f"Incorrect taper on {body.name}")
    for weight in np.linspace(0, 1, 9):
        pose = rest + weight * (breath - rest)
        hair = pose[size:].reshape(count, 5, 3)
        require(attached(pose[:size], skin, hair).all(), f"Detached or buried guard hairs on {body.name}")
    return rest[:size]


def muzzle(root, graph, coat):
    eyes = [o for o in root.children if o.name.startswith("Wolf limbus")]
    whiskers, = [o for o in root.children if o.name.startswith("Muzzle whiskers")]
    require(len(eyes) == 2 and len([o for o in root.children if o.name.startswith("Glint")]) == 2, "Missing wolf eyes")
    for eye in eyes:
        surface = evaluated_surface(eye, graph)
        gaps = [coat.find_nearest(p)[3] for p in surface.points]
        require(not surface.tree.overlap(coat) and .00044 < min(gaps) and max(gaps) < .008, f"{eye.name} no longer follows the head")
    hairs = evaluated_surface(whiskers, graph).points.reshape(30, 8, 4, 3)
    for path in hairs.mean(axis=2):
        require(coat.find_nearest(path[0])[3] < .0004 and coat.find_nearest(path[-1])[3] > .018, "Unseated whisker")


def boundaries(stage, obstacles, graph):
    """The wash bench and both shells occupy the same ground at different times."""
    for root in ("Leaking", "Mended"):
        parts = (obj.evaluated_get(graph) for obj in stage.objects[root].children_recursive
                 if obj.type == "MESH" and not obj.name.startswith("Contact falloff"))
        _, house = assembly(parts)
        for label, tree in obstacles.items():
            require(not tree.overlap(house), f"{label} cuts through {root}")
    print("Both rooms and the wash bench clear of branches, stones, sedge and litter")


def exterior(stage, ground, litter):
    vegetation = ("Rain cedar", "Drooping cedar sprays", "Bent sedge", "Rain ferns")
    obstacles = {name: assembly([stage.objects[name]])[1] for name in vegetation}
    rocks = [obj for obj in stage.objects if obj.name.startswith("Rain dark stone")]
    require(len(rocks) == 51, "Missing stones")
    shapes = {rock.name: assembly([rock])[1] for rock in rocks}
    for name, tree in shapes.items():
        require(tree.overlap(ground), f"Unseated {name}")
    for (a, first), (b, second) in combinations(shapes.items(), 2):
        require(not first.overlap(second), f"{a} crosses {b}")
    obstacles["Rain dark stone"] = assembly(rocks)[1]
    obstacles["Leaves on the path"] = litter
    for (a, first), (b, second) in combinations(obstacles.items(), 2):
        if {a, b} == {"Rain cedar", "Drooping cedar sprays"}:
            continue
        require(not first.overlap(second), f"{a} cuts through {b}")

    broken = bpy.data.collections["Rain and broken walls"]
    previous = broken.hide_viewport
    try:
        broken.hide_viewport = False
        bpy.context.view_layer.update()
        boundaries(stage, obstacles, bpy.context.evaluated_depsgraph_get())
    finally:
        broken.hide_viewport = previous
        bpy.context.view_layer.update()
    return obstacles


def pack(stage):
    """Check all twenty feet and the actual silhouettes in the clearing."""
    graph = bpy.context.evaluated_depsgraph_get()
    ground = evaluated_surface(stage.objects["Saturated trail"], graph).tree
    pines(stage, [ground], FOREST)
    pool = evaluated_surface(stage.objects["Rain hollows"], graph)
    litter = evaluated_surface(stage.objects["Leaves on the path"], graph)
    require(np.max(np.abs(pool.points[:, 2] - LEVEL)) < 1.e-6 and len(litter.points) >= 158 * 24, "Missing water or leaves")
    require(not litter.tree.overlap(ground) and not litter.tree.overlap(pool.tree), "Leaves cut through the trail")
    obstacles = exterior(stage, ground, litter.tree)
    ferns = stage.objects["Rain ferns"].data
    roots = components(ferns)
    require(len(roots) == len(FERNS) * FRONDS + 1 and ferns.materials[0].name == "Wet alder", "Incomplete fern bank")
    anchored = [ferns.loop_triangles[i].vertices[0] for i, _ in obstacles["Rain ferns"].overlap(ground)]
    require(len(np.unique(np.searchsorted(roots, anchored, side="right"))) == len(roots) - 1, "Unseated fern")
    sedge = obstacles["Bent sedge"]
    blades = stage.objects["Bent sedge"].data
    require(len(blades.uv_layers) == 1 and blades.materials[0].name == "Wet alder", "Missing sedge veins")
    starts = components(blades)
    hit = {blades.loop_triangles[i].vertices[0] for i, _ in sedge.overlap(ground)}
    planted = np.unique(np.searchsorted(starts, list(hit), side="right") - 1)
    require(len(planted) == len(starts) - 1 and len(planted) > 800, "Detached ground cover")
    print(f"Checked {len(planted)} folded grass blades against soil and stones")
    obstacles["water"] = pool.tree
    graph = bpy.context.evaluated_depsgraph_get()
    for i, count in enumerate(COUNTS):
        root = stage.objects[f"Wolf{i}"]
        body, = (child for child in root.children if child.name.startswith("Black-backed wolf"))
        coat = evaluated_surface(body, graph).tree
        for name, tree in obstacles.items():
            require(not coat.overlap(tree), f"{root.name} crosses {name}")
        rest = groom(body, count)
        muzzle(root, graph, coat)
        for side in (-1, 1):
            for pair in (-1, 1):
                pad = rest[(rest[:, 0] * side > 0) & (rest[:, 1] * pair > 0) & (rest[:, 2] < .08)]
                world = [body.matrix_world @ Vector(vertex) for vertex in pad]
                require(world and min(p.z for p in world) > LEVEL, f"Submerged paw on {root.name}")
                require(-.001 < min(above(ground, p) for p in world) < .001, f"Unplanted paw on {root.name}")
    print(f"All 20 paws planted, {sum(COUNTS)} guard hairs, 10 eyes, 150 whiskers, {len(litter.points) // 24} leaves")
    washing(stage, ground)
